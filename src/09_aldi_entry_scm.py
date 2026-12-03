"""Did supermarket prices change when Aldi entered Adelaide (Feb 2016) and Perth (Jun 2016)?

Synthetic control on ABS quarterly CPI by capital city, with each untreated capital re-run
as a placebo. Index numbers are rebuilt from quarterly percentage changes over 2009 to 2019.
"""
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from config import RAW, RESULTS

CITIES = ["Sydney", "Melbourne", "Brisbane", "Adelaide", "Perth", "Hobart", "Darwin", "Canberra"]
DONORS = ["Sydney", "Melbourne", "Brisbane", "Hobart", "Darwin", "Canberra"]
PACKAGED = ["Bread and cereal products", "Meat and seafoods", "Dairy and related products",
            "Food products n.e.c.", "Non-alcoholic beverages"]
FRESH = ["Fruit and vegetables"]
NONFOOD = "All groups CPI excluding Food and non-alcoholic beverages"
T0 = {"Adelaide": pd.Timestamp("2016-03-01"), "Perth": pd.Timestamp("2016-06-01")}
START, END = "2009-03-01", "2019-12-01"


def load():
    """Quarterly percentage changes for each (city, category) from the six data sheets."""
    frames = []
    for sheet in [f"Data{i}" for i in range(1, 7)]:
        d = pd.read_excel(RAW / "cpi_640109.xlsx", sheet_name=sheet, header=None)
        vals = d.iloc[10:].copy()
        vals.columns = ["date"] + d.iloc[0, 1:].astype(str).tolist()
        frames.append(vals.set_index(pd.to_datetime(vals.pop("date"))))
    df = pd.concat(frames, axis=1)
    df = df.loc[:, ~df.columns.duplicated()]
    out = {}
    for col in df.columns:
        parts = [p.strip() for p in col.split(";")]
        if len(parts) > 2 and parts[0] == "Percentage Change from Previous Period" and parts[2] in CITIES:
            out[(parts[2], parts[1])] = pd.to_numeric(df[col], errors="coerce")
    return pd.DataFrame(out)


RAWCPI = load()


def city_index(cats, rel_nonfood=False):
    """Equal-weight average of the categories' quarterly changes, chained into an index (start = 100)."""
    res = {}
    for c in CITIES:
        g = RAWCPI[[(c, k) for k in cats]].loc[START:END].mean(axis=1)
        if rel_nonfood:
            g = g - RAWCPI[(c, NONFOOD)].loc[START:END]
        res[c] = 100 * (1 + g.fillna(0) / 100).cumprod()
    return pd.DataFrame(res)


def scm(Y, treated, t0, donors):
    """Non-negative donor weights summing to one that best match the treated city before t0."""
    pre = Y.index < t0
    y1, Y0 = Y.loc[pre, treated].values, Y.loc[pre, donors].values
    w = minimize(lambda w: np.sum((y1 - Y0 @ w) ** 2), np.ones(len(donors)) / len(donors),
                 bounds=[(0, 1)] * len(donors), constraints={"type": "eq", "fun": lambda w: w.sum() - 1}).x
    gap = pd.Series(Y[treated].values - Y[donors].values @ w, index=Y.index)
    return gap, dict(zip(donors, w.round(3))), np.sqrt(np.mean(gap[pre] ** 2)), np.sqrt(np.mean(gap[~pre] ** 2))


# Treated cities and placebos for packaged groceries, fresh produce, and fresh produce net of non-food prices
summary, gaps = [], {}
for label, cats, rel in [("packaged", PACKAGED, False), ("fresh", FRESH, False), ("fresh_vs_nonfood", FRESH, True)]:
    Y = city_index(cats, rel)
    for city, t0 in T0.items():
        gap, w, pre, post = scm(Y, city, t0, DONORS)
        gaps[(label, city)] = gap
        # Placebo: give each donor city the same entry date and rank the post/pre fit ratios
        placebo = {d: scm(Y, d, t0, [x for x in DONORS if x != d]) for d in DONORS}
        for d, (pg, _, p0, p1) in placebo.items():
            gaps[(label, f"placebo_{city}_{d}")] = pg
        ratios = [p1 / p0 for _, (_, _, p0, p1) in placebo.items()]
        # Leave one donor out at a time
        loo = [scm(Y, city, t0, [x for x in DONORS if x != d])[0].loc["2016-09-01":].mean() for d in DONORS]
        summary.append(dict(series=label, city=city, gap_dec2019=gap.loc["2019-12-01"],
                            mean_gap_after=gap.loc[t0:].iloc[1:].mean(), pre_rmspe=pre,
                            rank_of_7=1 + sum(r >= post / pre for r in ratios),
                            loo_min=min(loo), loo_max=max(loo), weights=w))
pd.DataFrame(summary).to_csv(RESULTS / "aldi_entry_scm.csv", index=False)
pd.DataFrame(gaps).to_csv(RESULTS / "aldi_entry_gaps.csv")
