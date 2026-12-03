"""Two checks on the cost-of-leaving headline: assumption sensitivity, and region-specific travel."""
import itertools
import numpy as np
import pandas as pd
from config import DERIVED, RESULTS, P
import travel

mb = pd.read_parquet(DERIVED / "cost_of_leaving.parquet")
pop, total = mb["pop"].values, mb["pop"].sum()
BASE = dict(P)

# ---- 1. Every combination of the household assumptions (72 scenarios)
GRID = dict(weekly_spend=[150, 200, 250], aldi_share=[0.5, 0.7], aldi_discount=[0.10, 0.15, 0.20],
            cost_per_km=[0.20, 0.30], value_of_time=[15, 25])
rows = []
for combo in itertools.product(*GRID.values()):
    P.update(dict(zip(GRID, combo)))
    extra = np.clip(travel.trip_cost(mb.d_aldi) - travel.trip_cost(mb.d_duo), 0, None)
    saving = P["aldi_share"] * P["weekly_spend"] * P["aldi_discount"]
    rows.append({**dict(zip(GRID, combo)), "share_save_by_aldi": pop[np.asarray(extra) - saving < 0].sum() / total,
                 "median_saving": np.median(saving - extra)})
P.update(BASE)
pd.DataFrame(rows).to_csv(RESULTS / "sensitivity_grid.csv", index=False)

# ---- 2. Region fixed effects in the road ratio and speed (16 areas: capital or rest of each state)
trips = travel.long_sample()
ds = pd.read_csv(DERIVED / "drive_sample.csv")
trips = trips.merge(ds[["MB_CODE21", "state", "capital"]], on="MB_CODE21")
trips["region"] = trips.state + np.where(trips.capital, " capital", " rest")
trips = trips[trips.sl <= travel.EDGES[-1]].reset_index(drop=True)
trips["band"] = pd.cut(trips.sl, travel.EDGES).astype(str)
BANDS = sorted(trips.band.unique())


def design(df, regions):
    """Distance-band dummies plus region dummies (first region is the reference)."""
    X = pd.get_dummies(pd.Categorical(df.band, categories=BANDS), dtype=float)
    R = pd.get_dummies(pd.Categorical(df.region, categories=regions), dtype=float).iloc[:, 1:]
    return pd.concat([X, R], axis=1).values


def oos_r2(y, with_region, folds=5, seed=0):
    """Out-of-sample R squared from random folds of neighbourhoods."""
    ids = trips.MB_CODE21.unique()
    fold = dict(zip(ids, np.random.default_rng(seed).integers(0, folds, len(ids))))
    f = trips.MB_CODE21.map(fold).values
    regions = sorted(trips.region.unique()) if with_region else ["all"]
    df = trips if with_region else trips.assign(region="all")
    pred = np.zeros(len(y))
    for k in range(folds):
        tr, te = f != k, f == k
        beta = np.linalg.lstsq(design(df[tr], regions), y[tr], rcond=None)[0]
        pred[te] = design(df[te], regions) @ beta
    return 1 - np.sum((y - pred) ** 2) / np.sum((y - y.mean()) ** 2)


# Log ratio and log speed, pooled versus with region effects
out = {}
for name, y in [("ratio", np.log(trips.km / trips.sl).values), ("speed", np.log(trips.km / (trips.mins / 60)).values)]:
    out[f"oos_r2_{name}_pooled"] = oos_r2(y, False)
    out[f"oos_r2_{name}_region"] = oos_r2(y, True)

# Region multipliers on the pooled lookup table, applied area by area
regions = sorted(trips.region.unique())
mult = {}
for name, y in [("ratio", np.log(trips.km / trips.sl).values), ("speed", np.log(trips.km / (trips.mins / 60)).values)]:
    beta = np.linalg.lstsq(design(trips, regions), y, rcond=None)[0]
    effects = np.r_[0, beta[-(len(regions) - 1):]]
    effects -= np.average(effects, weights=trips.region.value_counts().reindex(regions).values)
    mult[name] = dict(zip(regions, np.exp(effects)))

mb["region"] = mb.STE_NAME21 + np.where(mb.capital, " capital", " rest")
cost = {k: np.zeros(len(mb)) for k in ["duo", "aldi", "indep"]}
for region, idx in mb.groupby("region").groups.items():
    t = travel.TABLE.copy()
    t["ratio"] *= mult["ratio"].get(region, 1.0)
    t["speed"] *= mult["speed"].get(region, 1.0)
    for k in cost:
        cost[k][mb.index.get_indexer(idx)] = travel.trip_cost(mb.loc[idx, f"d_{k}"], table=t)
S = P["weekly_spend"]
c_aldi = np.clip(cost["aldi"] - cost["duo"], 0, None) - P["aldi_share"] * S * P["aldi_discount"]
c_indep = np.clip(cost["indep"] - cost["duo"], 0, None) + S * P["iga_premium"]
out["people_captive_region_fe"] = pop[np.minimum(c_aldi, c_indep) > 0].sum()
out["people_captive_pooled"] = pop[mb.cost_leave.values > 0].sum()
pd.Series(out, name="value").to_csv(RESULTS / "robustness_region_fe.csv")
