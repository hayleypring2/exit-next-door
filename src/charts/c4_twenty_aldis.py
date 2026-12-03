"""Twenty new Aldis placed anywhere versus within reach of Aldi's distribution centres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from scipy.spatial import cKDTree
from config import ALBERS, ALDI_DC, DERIVED, RAW, RESULTS, to_xy
from style import BG, INK, INK2, LAND, LEAVE, HEAD, STAY, note, save, title

aus = gpd.read_file(f"zip://{RAW / 'AUS_2021_AUST_SHP_GDA2020.zip'}").to_crs(ALBERS)
aus = aus[aus.geometry.notna()]
aus["geometry"] = aus.geometry.simplify(3000)
mb = pd.read_parquet(DERIVED / "cost_of_leaving.parquet")
summary = pd.read_csv(RESULTS / "twenty_aldis_summary.csv", index_col=0).value
dc = to_xy(pd.DataFrame(ALDI_DC, columns=["lon", "lat"]))

# SA3 names that are regions rather than towns
RENAME = {"Eyre Peninsula and South West": "Port Lincoln"}

# Name each pick after its SA3 region (the part before any " - ")
tree = cKDTree(mb[["lat", "lon"]].values)
picks = {}
for label in ["anywhere", "near_dc"]:
    p = to_xy(pd.read_csv(RESULTS / f"twenty_aldis_{label}.csv"))
    p["place"] = mb.SA3_NAME21.values[tree.query(p[["lat", "lon"]].values)[1]]
    p["place"] = p.place.str.split(" - ").str[0].str.replace(" Suburbs", "").replace(RENAME)
    picks[label] = p

fig = plt.figure(figsize=(12, 6.6))
PANELS = [("anywhere", "Sites anywhere in Australia", STAY), ("near_dc", "Sites within 400 km of an Aldi distribution centre", LEAVE)]
for i, (label, heading, colour) in enumerate(PANELS):
    ax = fig.add_axes([0.01 + i * 0.5, 0.12, 0.47, 0.62])
    aus.plot(ax=ax, color=LAND, edgecolor="none")
    p = picks[label]
    # Dots sized by people covered, with distribution centres as black squares
    ax.scatter(p.x, p.y, s=p.people_freed / 450, color=colour, alpha=0.85, edgecolor=BG, linewidth=0.8, zorder=3)
    ax.scatter(dc.x, dc.y, marker="s", s=28, color=INK, zorder=4)
    # Name the four biggest picks, merging repeats of the same place
    top = p.groupby("place", sort=False).agg(x=("x", "first"), y=("y", "first"), n=("people_freed", "sum")).nlargest(6, "n")
    placed = []
    for name, r in top.iterrows():
        # Skip a label that would sit within 250 km of one already placed
        if any(abs(r.x - x) < 250000 and abs(r.y - y) < 250000 for x, y in placed) or len(placed) == 4:
            continue
        placed.append((r.x, r.y))
        ax.text(r.x + 70000, r.y, f"{name} {r.n / 1000:.0f}k", fontsize=9.5, color=INK, va="center", zorder=5)
    ax.set_xlim(-1.95e6, 2.30e6)
    ax.set_ylim(-4.95e6, -1.05e6)
    ax.set_axis_off()
    # Panel heading with the total covered in large type
    x0 = 0.03 + i * 0.5
    fig.text(x0, 0.80, heading, fontsize=11.5, color=INK2, va="bottom")
    total = summary[f"people_freed_{label}"]
    big = f"{total / 1e6:.2f} million" if total >= 1e6 else f"{total / 1e3:.0f},000"
    fig.text(x0, 0.745, f"{big} people", fontsize=17, fontfamily=HEAD, fontweight=800, color=colour, va="bottom")

title(fig, "Most captive shoppers live too far from Aldi's warehouses for a new store",
      f"People who would gain a cheaper option from the best 20 new Aldi sites, out of {summary.people_captive / 1e6:.1f} million for whom every "
      "alternative now costs more. Squares: Aldi distribution centres.", y=0.985)
note(fig, "A person gains a cheaper option when moving 70% of a $200 weekly shop to the new Aldi saves money after travel. Sites chosen one at a time from existing "
          "Coles and Woolworths stores, each\nadding the most people not already covered. Right panel: candidate sites within 400 km in a straight line "
          "of a distribution centre, excluding Tasmania. Dot area: people covered.\nStores: OpenStreetMap (Dec 2026). People: ABS Census 2021.", y=0.0)
save(fig, "twenty_aldis.png")
