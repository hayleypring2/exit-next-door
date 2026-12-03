"""Download the ABS files the analysis needs into data/raw (skips files already there)."""
import urllib.request
import zipfile
from config import RAW

ABS = "https://www.abs.gov.au"
ASGS = ABS + "/statistics/standards/australian-statistical-geography-standard-asgs/edition-3-july-2021-june-2026/access-and-downloads/digital-boundary-files/"
FILES = {
    # Mesh block and national outline boundaries, ASGS Edition 3
    "MB_2021_AUST_SHP_GDA2020.zip": ASGS + "MB_2021_AUST_SHP_GDA2020.zip",
    "AUS_2021_AUST_SHP_GDA2020.zip": ASGS + "AUS_2021_AUST_SHP_GDA2020.zip",
    # Mesh block to postcode and to suburb allocation files, for the postcode tool
    "POA_2021_AUST.xlsx": ASGS.replace("digital-boundary-files/", "allocation-files/") + "POA_2021_AUST.xlsx",
    "SAL_2021_AUST.xlsx": ASGS.replace("digital-boundary-files/", "allocation-files/") + "SAL_2021_AUST.xlsx",
    # Census 2021 dwelling and person counts for every mesh block
    "mesh_block_counts_2021.xlsx": ABS + "/census/guide-census-data/mesh-block-counts/2021/Mesh%20Block%20Counts%2C%202021.xlsx",
    # Census 2021 General Community Profile by SA1 (tables G02 income and G34 cars)
    "gcp_sa1.zip": ABS + "/census/find-census-data/datapacks/download/2021_GCP_SA1_for_AUS_short-header.zip",
    # CPI table 9, index numbers by capital city (quarterly series, final release September quarter 2025)
    "cpi_640109.xlsx": ABS + "/statistics/economy/price-indexes-and-inflation/consumer-price-index-australia/sep-quarter-2025/640109.xlsx",
}

# Census tables already extracted make the DataPack unnecessary
census = RAW / "census"
if (census / "2021Census_G02_AUST_SA1.csv").exists() and (census / "2021Census_G34_AUST_SA1.csv").exists():
    FILES.pop("gcp_sa1.zip")

RAW.mkdir(parents=True, exist_ok=True)
for name, url in FILES.items():
    if not (RAW / name).exists():
        urllib.request.urlretrieve(url, RAW / name)

# Pull the two Census tables out of the DataPack
census.mkdir(exist_ok=True)
if (RAW / "gcp_sa1.zip").exists():
    with zipfile.ZipFile(RAW / "gcp_sa1.zip") as z:
        for member in z.namelist():
            if member.endswith(("G02_AUST_SA1.csv", "G34_AUST_SA1.csv")):
                (census / member.split("/")[-1]).write_bytes(z.read(member))
