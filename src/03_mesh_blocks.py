"""Population-weighted points: one per populated 2021 mesh block, with Census income and car ownership."""
import numpy as np
import pandas as pd
import pyogrio
from config import RAW, DERIVED, ALBERS

# Mesh block boundaries: keep codes and region names, then reduce each polygon to an interior point
COLS = ["MB_CODE21", "MB_CAT21", "SA1_CODE21", "SA2_NAME21", "SA3_NAME21", "GCC_NAME21", "STE_NAME21"]
mb = pyogrio.read_dataframe(f"zip://{RAW / 'MB_2021_AUST_SHP_GDA2020.zip'}", columns=COLS)
mb = mb[mb.geometry.notna()].to_crs(ALBERS)
pt = mb.geometry.representative_point()
mb["x"], mb["y"] = pt.x.values, pt.y.values
ll = pt.to_crs(4326)
mb["lon"], mb["lat"] = ll.x.values, ll.y.values
mb = pd.DataFrame(mb.drop(columns="geometry"))

# Census counts sit in one sheet per state; the header row starts with MB_CODE_2021
book = pd.read_excel(RAW / "mesh_block_counts_2021.xlsx", sheet_name=None, header=None, dtype=str)
parts = []
for name, sheet in book.items():
    if not name.startswith("Table"):
        continue
    head = sheet.index[sheet[0] == "MB_CODE_2021"][0]
    part = sheet.iloc[head + 1:, :5].copy()
    part.columns = ["MB_CODE21", "mb_cat", "area", "dwell", "pop"]
    parts.append(part[part.MB_CODE21.str.fullmatch(r"\d{11}", na=False)])
counts = pd.concat(parts)
counts[["dwell", "pop"]] = counts[["dwell", "pop"]].astype(float)

# Join counts to points and keep blocks where someone lives
mb = mb.merge(counts[["MB_CODE21", "mb_cat", "dwell", "pop"]], on="MB_CODE21")
mb = mb[(mb["pop"] > 0) & (mb.STE_NAME21 != "Other Territories")]

# Car ownership and median household income by SA1
cars = pd.read_csv(RAW / "census" / "2021Census_G34_AUST_SA1.csv", dtype={"SA1_CODE_2021": str})
cars["no_car_share"] = cars.Num_MVs_per_dweling_0_MVs / cars.Total_dwelings.replace(0, np.nan)
inc = pd.read_csv(RAW / "census" / "2021Census_G02_AUST_SA1.csv", dtype={"SA1_CODE_2021": str})
sa1 = cars[["SA1_CODE_2021", "no_car_share"]].merge(inc[["SA1_CODE_2021", "Median_tot_hhd_inc_weekly"]])
mb = mb.merge(sa1.rename(columns={"SA1_CODE_2021": "SA1_CODE21"}), on="SA1_CODE21", how="left")

# Flag the eight Greater Capital City areas (the ACT counts as one)
mb["capital"] = mb.GCC_NAME21.str.startswith(("Greater", "Australian Capital"))
mb.drop(columns="MB_CAT21").to_parquet(DERIVED / "mesh_blocks.parquet", index=False)
