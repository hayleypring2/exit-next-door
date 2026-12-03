"""Per-postcode summaries for the postcode tool, written to tool/postcodes.json."""
import json
import numpy as np
import pandas as pd
from config import RAW, ROOT, DERIVED, P
from travel import TABLE, trip_minutes

mb = pd.read_parquet(DERIVED / "cost_of_leaving.parquet")

# Postcode and suburb for every mesh block
poa = pd.read_excel(RAW / "POA_2021_AUST.xlsx", dtype=str, usecols=["MB_CODE_2021", "POA_CODE_2021"])
sal = pd.read_excel(RAW / "SAL_2021_AUST.xlsx", dtype=str, usecols=["MB_CODE_2021", "SAL_NAME_2021", "STATE_NAME_2021"])
mb = mb.merge(poa.rename(columns={"MB_CODE_2021": "MB_CODE21", "POA_CODE_2021": "postcode"}), on="MB_CODE21")
mb = mb.merge(sal.rename(columns={"MB_CODE_2021": "MB_CODE21"}), on="MB_CODE21", how="left")
mb = mb[mb.postcode.str.fullmatch(r"\d{4}")]
mb["extra_min"] = np.clip(trip_minutes(mb.d_aldi.values) - trip_minutes(mb.d_duo.values), 0, None)

STATE = {"New South Wales": "NSW", "Victoria": "Vic", "Queensland": "Qld", "South Australia": "SA",
         "Western Australia": "WA", "Tasmania": "Tas", "Northern Territory": "NT", "Australian Capital Territory": "ACT"}


def wmedian(values, weights):
    """Position of the population-weighted median."""
    order = np.argsort(values)
    cum = np.cumsum(weights[order])
    return order[np.searchsorted(cum, cum[-1] / 2)]


# One record per postcode: population, shares at the base assumptions, and the typical household's distances
records = {}
for pc, g in mb.groupby("postcode"):
    pop = g["pop"].values
    i = wmedian(g.cost_aldi.values, pop)
    top_sal = g.groupby("SAL_NAME_2021")["pop"].sum().sort_values(ascending=False)
    records[pc] = {
        "pop": int(pop.sum()),
        "state": STATE.get(g.STE_NAME21.iloc[0], ""),
        "places": [s.split(" (")[0] for s in top_sal.index[:3]],
        "save": round(float(pop[g.cost_aldi.values < 0].sum() / pop.sum()), 3),
        "captive": round(float(pop[g.cost_leave.values > 0].sum() / pop.sum()), 3),
        "within2": round(float(pop[g.extra_min.values <= 2].sum() / pop.sum()), 3),
        "d": [round(float(g.d_duo.values[i]), 2), round(float(g.d_aldi.values[i]), 2), round(float(g.d_indep.values[i]), 2)],
    }

# Suburb search list: each suburb points to the postcode holding most of its people
sub = (mb.dropna(subset=["SAL_NAME_2021"]).groupby(["SAL_NAME_2021", "STATE_NAME_2021", "postcode"])["pop"].sum()
       .reset_index().sort_values("pop", ascending=False).drop_duplicates(["SAL_NAME_2021", "STATE_NAME_2021"]))
suburbs = sorted([f"{n.split(' (')[0]} {STATE.get(s, '')} {pc}" for n, s, pc in
                  sub[["SAL_NAME_2021", "STATE_NAME_2021", "postcode"]].values])

# National reference figures and the travel table the page uses to recompute costs
pop, total = mb["pop"].values, mb["pop"].sum()
out = {
    "postcodes": records,
    "suburbs": suburbs,
    "national": {"save": round(float(pop[mb.cost_aldi.values < 0].sum() / total), 3),
                 "captive_people": int(pop[mb.cost_leave.values > 0].sum()),
                 "within2": round(float(pop[mb.extra_min.values <= 2].sum() / total), 3)},
    "travel": {"sl": TABLE.sl.round(3).tolist(), "ratio": TABLE.ratio.round(3).tolist(), "speed": TABLE.speed.round(2).tolist()},
    "params": P,
}
(ROOT / "tool").mkdir(exist_ok=True)
(ROOT / "tool" / "postcodes.json").write_text(json.dumps(out, separators=(",", ":")))
