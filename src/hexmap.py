"""Shared pieces for the cost-of-leaving maps: data, colour classes and hexagon drawing."""
import geopandas as gpd
import h3
import pandas as pd
from matplotlib.patches import Patch
from shapely.geometry import Polygon
from config import ALBERS, DERIVED, RAW
from style import BG, LAND, LEAVE, LEAVE_L, STAY, STAY_L

mb = pd.read_parquet(DERIVED / "cost_of_leaving.parquet")
aus = gpd.read_file(f"zip://{RAW / 'AUS_2021_AUST_SHP_GDA2020.zip'}").to_crs(ALBERS)
aus = aus[aus.geometry.notna()]
aus["geometry"] = aus.geometry.simplify(2500)

# Four classes of weekly cost, blue where leaving saves money and red where it costs
BINS, COLS = [-1e9, -10, 0, 10, 1e9], [LEAVE, LEAVE_L, STAY_L, STAY]
LABELS = ["Saves more than \\$10 a week", "Saves \\$0 to \\$10", "Costs \\$0 to \\$10", "Costs more than \\$10 a week"]
FOOT = ("Weekly cost of moving your shop from Coles/Woolworths to the cheapest nearby alternative (Aldi or an independent), after travel.\n"
        "Assumes \\$200/week groceries; Aldi 15% cheaper on 70% of the shop, IGA 25% dearer (CHOICE, June 2026); measured road/straight-line\n"
        "distance ratios and speeds; \\$0.30/km and \\$15/hour. Stores: OpenStreetMap (Dec 2026). People: ABS Census 2021 mesh blocks.")
LEGEND = [Patch(color=c, label=l) for c, l in zip(COLS, LABELS)]


def hexes(res):
    """Population-weighted mean cost in each H3 hexagon, as Albers polygons with a class label."""
    d = mb.assign(hex=[h3.latlng_to_cell(a, b, res) for a, b in zip(mb.lat, mb.lon)])
    d["wc"] = d.cost_leave * d["pop"]
    g = d.groupby("hex")[["pop", "wc"]].sum().reset_index()
    g["cost"] = g.wc / g["pop"]
    g["geometry"] = [Polygon([(lo, la) for la, lo in h3.cell_to_boundary(h)]) for h in g.hex]
    g = gpd.GeoDataFrame(g, crs=4326).to_crs(ALBERS)
    g["cls"] = pd.cut(g.cost, BINS, labels=False)
    return g


def draw(ax, g, outline):
    """Land in beige, hexagons coloured by class."""
    outline.plot(ax=ax, color=LAND, edgecolor="none")
    for k, c in enumerate(COLS):
        if (g.cls == k).any():
            g[g.cls == k].plot(ax=ax, color=c, edgecolor=BG, linewidth=0.25)
    ax.set_axis_off()


def to_albers(lonlat):
    """Albers points for a dict of name: (lon, lat)."""
    return gpd.GeoSeries(gpd.points_from_xy(*zip(*lonlat.values())), crs=4326).to_crs(ALBERS)
