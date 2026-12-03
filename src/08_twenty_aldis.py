"""Where would 20 more Aldis free the most captive people? Greedy maximum coverage.

A captive household is freed when moving its shop to the new Aldi saves money after travel.
Candidate sites are existing Coles/Woolworths stores, since Aldi usually opens beside one.
"""
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from config import DERIVED, RESULTS, P, dc_xy, to_xy
from travel import trip_cost

mb = pd.read_parquet(DERIVED / "cost_of_leaving.parquet")
st = to_xy(pd.read_csv(DERIVED / "supermarkets.csv"))

# Captive households and what an Aldi trip would have to beat
cap = mb[mb.cost_leave > 0].reset_index(drop=True)
saving = P["aldi_share"] * P["weekly_spend"] * P["aldi_discount"]
base_trip = trip_cost(cap.d_duo.values)
tree = cKDTree(cap[["x", "y"]].values)
popv = cap["pop"].values

# Candidates, with straight-line distance to the nearest distribution centre
cand = st[st.owner.isin(["Coles", "Woolworths"])].reset_index(drop=True)
cand["d_dc"] = cKDTree(dc_xy()).query(cand[["x", "y"]].values)[0] / 1000


def coverage(cands):
    """For each candidate, the captive households it would free (searched within 60 km)."""
    out = []
    for x, y in cands[["x", "y"]].values:
        idx = np.array(tree.query_ball_point([x, y], 60000), dtype=int)
        d = np.hypot(cap.x.values[idx] - x, cap.y.values[idx] - y) / 1000
        out.append(idx[trip_cost(d) - base_trip[idx] < saving])
    return out


def greedy(cands, k=20):
    """Pick k sites one at a time, each freeing the most people not already freed."""
    cover, freed, picks = coverage(cands), np.zeros(len(cap), bool), []
    for _ in range(k):
        gains = np.array([popv[c[~freed[c]]].sum() for c in cover])
        j = int(gains.argmax())
        freed[cover[j]] = True
        picks.append(dict(next_to=cands.owner[j], state=cands.state[j], lat=cands.lat[j], lon=cands.lon[j],
                          people_freed=gains[j]))
    picks = pd.DataFrame(picks)
    picks["area"] = mb.SA2_NAME21.values[cKDTree(mb[["lat", "lon"]].values).query(picks[["lat", "lon"]].values)[1]]
    return picks


# Unrestricted, and limited to 400 km in a straight line from a distribution centre (no Tasmania)
near_dc = cand[(cand.d_dc <= 400) & (cand.state != "TAS")].reset_index(drop=True)
summary = {"people_captive": popv.sum()}
for label, c in [("anywhere", cand), ("near_dc", near_dc)]:
    picks = greedy(c)
    picks.to_csv(RESULTS / f"twenty_aldis_{label}.csv", index=False)
    summary[f"people_freed_{label}"] = picks.people_freed.sum()
pd.Series(summary, name="value").to_csv(RESULTS / "twenty_aldis_summary.csv")
