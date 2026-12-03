"""Which Coles/Woolworths sites have an Aldi next door? Gradient boosting with spatial cross-validation.

Unit: a Coles/Woolworths site, with stores within 300 m merged. Folds hold out whole SA3 regions.
"""
import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import GroupKFold
from config import DERIVED, RESULTS, dc_xy, to_xy

st = to_xy(pd.read_csv(DERIVED / "supermarkets.csv"))
mb = pd.read_parquet(DERIVED / "cost_of_leaving.parquet")

# Merge Coles and Woolworths stores within 300 m of each other into one site
duo = st[st.owner.isin(["Coles", "Woolworths"])].reset_index(drop=True)
pairs = cKDTree(duo[["x", "y"]].values).query_pairs(300, output_type="ndarray")
graph = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(duo), len(duo)))
duo["site"] = connected_components(graph, directed=False)[1]
sites = duo.groupby("site").agg(x=("x", "mean"), y=("y", "mean"), lat=("lat", "mean"), lon=("lon", "mean"),
                                state=("state", "first"), size=("owner", "size")).reset_index()
P = sites[["x", "y"]].values

# Outcome: an Aldi within 500 m; spacing: distance to the nearest other Aldi
d, _ = cKDTree(st.loc[st.owner == "Aldi", ["x", "y"]].values).query(P, k=2)
sites["has_aldi"] = (d[:, 0] <= 500).astype(int)
sites["d_aldi_any"] = d[:, 0] / 1000
sites["d_other_aldi"] = np.where(d[:, 0] <= 500, d[:, 1], d[:, 0]) / 1000

# Distance to the nearest distribution centre, with Tasmania pushed out because there is no road link
sites["d_dc"] = cKDTree(dc_xy()).query(P)[0] / 1000
sites["d_dc_tas"] = np.where(sites.state == "TAS", sites.d_dc + 1000, sites.d_dc)

# Population within 3, 5, 10 and 20 km, plus income and car ownership within 5 km
tree = cKDTree(mb[["x", "y"]].values)
popv = mb["pop"].values
inc = mb.Median_tot_hhd_inc_weekly.fillna(mb.Median_tot_hhd_inc_weekly.median()).values
nocar = mb.no_car_share.fillna(0).values
for r in [3, 5, 10, 20]:
    idx = tree.query_ball_point(P, r * 1000)
    sites[f"pop{r}"] = [popv[i].sum() for i in idx]
    if r == 5:
        sites["income5"] = [np.average(inc[i], weights=popv[i]) if popv[i].sum() else np.nan for i in idx]
        sites["nocar5"] = [np.average(nocar[i], weights=popv[i]) if popv[i].sum() else np.nan for i in idx]

# Local competition: independents within 3 km and other Coles/Woolworths sites within 5 km
indep = st.loc[~st.owner.isin(["Coles", "Woolworths", "Aldi"]), ["x", "y"]].values
sites["n_indep3"] = [len(i) for i in cKDTree(indep).query_ball_point(P, 3000)]
sites["n_duo_sites5"] = [len(i) - 1 for i in cKDTree(P).query_ball_point(P, 5000)]

# Region labels from the nearest mesh block
near = tree.query(P)[1]
sites["SA3"], sites["SA2"] = mb.SA3_NAME21.values[near], mb.SA2_NAME21.values[near]

# Out-of-fold predictions: full model versus a population-only logistic baseline
FEATS = ["pop3", "pop5", "pop10", "pop20", "income5", "nocar5", "n_indep3", "n_duo_sites5", "size",
         "d_other_aldi", "d_dc_tas"]
X = sites[FEATS].fillna(sites[FEATS].median()).values
y = sites.has_aldi.values
gbm = lambda: HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_leaf_nodes=15, random_state=0)
oof_gb, oof_lr = np.zeros(len(y)), np.zeros(len(y))
for tr, te in GroupKFold(5).split(X, y, sites.SA3.values):
    oof_gb[te] = gbm().fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]
    base = np.log1p(sites[["pop10"]].values)
    oof_lr[te] = LogisticRegression(max_iter=1000).fit(base[tr], y[tr]).predict_proba(base[te])[:, 1]
sites["p_aldi"] = oof_gb

# Scores: AUC, PR-AUC and the hit rate among the top 50, 100 and 200 predictions
prec = lambda p, k: y[np.argsort(-p)[:k]].mean()
scores = pd.DataFrame({name: {"auc": roc_auc_score(y, p), "pr_auc": average_precision_score(y, p),
                              "precision_at_50": prec(p, 50), "precision_at_100": prec(p, 100),
                              "precision_at_200": prec(p, 200)}
                       for name, p in [("population_only", oof_lr), ("full_model", oof_gb)]})
scores.loc["base_rate"] = y.mean()
scores.loc["n_sites"] = len(y)
scores.to_csv(RESULTS / "site_model_scores.csv")

# Permutation importance on a model fitted to all sites
imp = permutation_importance(gbm().fit(X, y), X, y, n_repeats=5, random_state=0, scoring="roc_auc")
pd.Series(imp.importances_mean, FEATS, name="auc_drop").sort_values(ascending=False).to_csv(
    RESULTS / "site_model_importance.csv")
sites.to_csv(RESULTS / "site_model_predictions.csv", index=False)
