"""Paths, assumptions and store groupings shared by every script."""
from pathlib import Path
import numpy as np
from pyproj import Transformer

# Folders
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DERIVED = ROOT / "data" / "derived"
RESULTS = ROOT / "results"
CHARTS = ROOT / "charts"

# Equal-area projection in metres (GDA94 / Australian Albers)
ALBERS = 3577
TO_ALBERS = Transformer.from_crs(4326, ALBERS, always_xy=True)

# Household assumptions for the cost-of-leaving model
P = dict(
    weekly_spend=200.0,   # weekly grocery spend, AUD
    aldi_discount=0.15,   # Aldi basket vs Coles/Woolworths average (CHOICE, June 2026: $28.79 vs $33.89)
    aldi_share=0.70,      # share of the weekly shop Aldi's range can cover
    iga_premium=0.25,     # IGA basket vs Coles/Woolworths average (CHOICE, June 2026: $42.27 vs $33.89)
    trips_per_week=1.0,   # one main shop a week
    cost_per_km=0.30,     # marginal running cost (fuel, tyres, servicing), AUD per km
    value_of_time=15.0,   # ATAP private travel time value, $14.99/hour in June 2013 dollars, not indexed
)

# Approximate locations of Aldi's eight Australian distribution centres (lon, lat)
ALDI_DC = [(150.83, -33.79), (150.87, -33.94), (144.77, -37.80), (145.21, -38.02),
           (153.25, -27.73), (152.98, -27.32), (138.57, -34.87), (115.87, -32.10)]

# Independents that carry a full supermarket range, matched on store name
FULL_RANGE_INDEP = "spar|romeo|supabarn|farmer jack|kfl|psarakos|bernardi|salamanca fresh"


def to_xy(df):
    """Add Albers x and y columns from lon and lat."""
    df["x"], df["y"] = TO_ALBERS.transform(df.lon.values, df.lat.values)
    return df


def dc_xy():
    """Distribution centres in Albers metres."""
    return np.array(TO_ALBERS.transform(*zip(*ALDI_DC))).T


def store_groups(st):
    """Boolean masks for the three store groups used throughout."""
    full = st.name.fillna("").str.lower().str.contains(FULL_RANGE_INDEP)
    return {
        "duo": st.owner.isin(["Coles", "Woolworths"]),
        "aldi": st.owner.eq("Aldi"),
        "indep": st.owner.isin(["IGA/Metcash & SA/WA independents", "Harris Farm"]) | full,
    }
