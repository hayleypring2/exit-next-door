"""Route a stratified sample of 2,000 neighbourhoods to their nearest Coles/Woolworths, Aldi and independent.

Uses the public OSRM demo server at about one request a second, so a full run takes around 40 minutes.
The routed sample used in the post is committed as data/derived/drive_sample.csv; this script resumes
from that file and only routes neighbourhoods missing from it.
"""
import json
import time
import urllib.request
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from config import DERIVED, store_groups, to_xy

OUT = DERIVED / "drive_sample.csv"
OSRM = "https://router.project-osrm.org/table/v1/driving/{}?sources=0&annotations=duration,distance"

# Inputs
mb = pd.read_parquet(DERIVED / "mesh_blocks.parquet")
st = to_xy(pd.read_csv(DERIVED / "supermarkets.csv"))
groups = {k: st[m] for k, m in store_groups(st).items()}

# 1,000 capital-city and 1,000 other neighbourhoods, drawn in proportion to population
rng = np.random.default_rng(1)
parts = []
for cap in [True, False]:
    sub = mb[mb.capital == cap]
    parts.append(sub.iloc[rng.choice(len(sub), 1000, replace=False, p=(sub["pop"] / sub["pop"].sum()).values)])
s = pd.concat(parts).reset_index(drop=True)

# Nearest store of each group by straight line, which is the trip we then route
for k, g in groups.items():
    d, i = cKDTree(g[["x", "y"]].values).query(s[["x", "y"]].values)
    s[f"sl_{k}"], s[f"{k}_lon"], s[f"{k}_lat"] = d / 1000, g.lon.values[i], g.lat.values[i]

# Route each neighbourhood not already in the output file, appending as we go
done = set(pd.read_csv(OUT).MB_CODE21.astype(str)) if OUT.exists() else set()
for _, r in s[~s.MB_CODE21.astype(str).isin(done)].iterrows():
    coords = ";".join(f"{lon},{lat}" for lon, lat in [(r.lon, r.lat), (r.duo_lon, r.duo_lat),
                                                       (r.aldi_lon, r.aldi_lat), (r.indep_lon, r.indep_lat)])
    row = dict(MB_CODE21=r.MB_CODE21, capital=r.capital, state=r.STE_NAME21, pop=r["pop"],
               sl_duo=r.sl_duo, sl_aldi=r.sl_aldi, sl_indep=r.sl_indep)
    for attempt in range(3):
        try:
            req = urllib.request.Request(OSRM.format(coords), headers={"User-Agent": "exit-next-door"})
            res = json.loads(urllib.request.urlopen(req, timeout=30).read())
            if res.get("code") == "Ok":
                for j, k in enumerate(["duo", "aldi", "indep"], start=1):
                    row[f"km_{k}"] = (res["distances"][0][j] or np.nan) / 1000
                    row[f"min_{k}"] = (res["durations"][0][j] or np.nan) / 60
                break
        except Exception:
            time.sleep(5)
    pd.DataFrame([row]).to_csv(OUT, mode="a", header=not OUT.exists(), index=False)
    time.sleep(1.1)
