"""Weekly cost of moving your shop from Coles/Woolworths to the cheapest alternative, for every neighbourhood.

cost(Aldi)  = extra travel - saving on the share of the shop Aldi can cover
cost(indep) = extra travel + IGA price premium on the whole shop
A negative cost means leaving saves money.
"""
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from config import DERIVED, RESULTS, P, store_groups, to_xy
from travel import trip_cost

# Inputs
mb = pd.read_parquet(DERIVED / "mesh_blocks.parquet")
st = to_xy(pd.read_csv(DERIVED / "supermarkets.csv"))

# Straight-line km to the nearest store in each group
for k, m in store_groups(st).items():
    mb[f"d_{k}"] = cKDTree(st.loc[m, ["x", "y"]].values).query(mb[["x", "y"]].values)[0] / 1000

# Extra travel over the trip to Coles/Woolworths, never negative
extra = lambda d: np.clip(trip_cost(d) - trip_cost(mb.d_duo), 0, None)
S = P["weekly_spend"]
mb["cost_aldi"] = extra(mb.d_aldi) - P["aldi_share"] * S * P["aldi_discount"]
mb["cost_indep"] = extra(mb.d_indep) + S * P["iga_premium"]
mb["cost_leave"] = mb[["cost_aldi", "cost_indep"]].min(axis=1)
mb.to_parquet(DERIVED / "cost_of_leaving.parquet", index=False)

# Headline shares of the population
pop, total = mb["pop"], mb["pop"].sum()
RESULTS.mkdir(exist_ok=True)
pd.Series({
    "population": total,
    "share_save_by_aldi": pop[mb.cost_aldi < 0].sum() / total,
    "people_captive": pop[mb.cost_leave > 0].sum(),
    "share_captive": pop[mb.cost_leave > 0].sum() / total,
    "people_no_aldi_10km": pop[mb.d_aldi > 10].sum(),
}, name="value").to_csv(RESULTS / "cost_of_leaving_headline.csv")

# Weekly saving and share better off by how much of the shop Aldi can cover
rows = []
for share in [0.1, 0.2, 0.3, 0.5, 0.7]:
    cost = extra(mb.d_aldi) - share * S * P["aldi_discount"]
    rows.append(dict(aldi_share=share, weekly_saving=share * S * P["aldi_discount"],
                     share_better_off=pop[cost < 0].sum() / total))
pd.DataFrame(rows).to_csv(RESULTS / "narrow_door_table.csv", index=False)
