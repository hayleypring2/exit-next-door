"""Weekly travel cost and driving time as a function of straight-line distance.

Road/straight-line ratios and average speeds come from the routed sample in
data/derived/drive_sample.csv, summarised by distance band and interpolated.
"""
import numpy as np
import pandas as pd
from config import DERIVED, P

# Distance bands for the lookup table, km
EDGES = [0, 1, 2, 5, 10, 25, 50, 200]


def long_sample(path=DERIVED / "drive_sample.csv"):
    """One row per neighbourhood-to-store trip with straight-line km, road km and minutes."""
    ds = pd.read_csv(path)
    trips = pd.concat([pd.DataFrame({"MB_CODE21": ds.MB_CODE21, "dest": k, "sl": ds[f"sl_{k}"],
                                     "km": ds[f"km_{k}"], "mins": ds[f"min_{k}"]})
                       for k in ["duo", "aldi", "indep"]]).dropna()
    # Drop trips under 50 m and failed routes
    return trips[(trips.sl > 0.05) & (trips.mins > 0)].reset_index(drop=True)


def band_table(trips):
    """Median straight-line km, road/straight-line ratio and speed in each distance band."""
    trips = trips.assign(band=pd.cut(trips.sl, EDGES), ratio=trips.km / trips.sl,
                         speed=trips.km / (trips.mins / 60))
    return trips.groupby("band", observed=True)[["sl", "ratio", "speed"]].median()


TABLE = band_table(long_sample())


def _ratio_speed(sl, table):
    """Interpolated road ratio and speed for straight-line distances sl."""
    return (np.interp(sl, table.sl.values, table.ratio.values),
            np.interp(sl, table.sl.values, table.speed.values))


def trip_cost(sl_km, table=TABLE):
    """Weekly round-trip cost (running cost plus time) to a store sl_km away in a straight line."""
    sl = np.asarray(sl_km, float)
    ratio, speed = _ratio_speed(sl, table)
    road_km = sl * ratio * 2 * P["trips_per_week"]
    return road_km * P["cost_per_km"] + road_km / speed * P["value_of_time"]


def trip_minutes(sl_km, table=TABLE):
    """One-way driving minutes to a store sl_km away in a straight line."""
    sl = np.asarray(sl_km, float)
    ratio, speed = _ratio_speed(sl, table)
    return sl * ratio / speed * 60
