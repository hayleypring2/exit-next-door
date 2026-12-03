"""Every supermarket in Australia from OpenStreetMap, labelled by owner."""
import json
import re
import time
import urllib.parse
import urllib.request
import pandas as pd
from config import RAW, DERIVED

# State bounding boxes (south, west, north, east)
BBOX = {"NSW": (-37.6, 140.9, -28.1, 153.7), "VIC": (-39.2, 140.9, -33.9, 150.0),
        "QLD": (-29.2, 137.9, -9.1, 153.6), "WA": (-35.2, 112.9, -13.6, 129.0),
        "SA": (-38.1, 129.0, -25.9, 141.0), "TAS": (-43.7, 143.8, -39.5, 148.5),
        "ACT": (-35.95, 148.75, -35.1, 149.4), "NT": (-26.0, 129.0, -10.9, 138.0)}
MIRRORS = ["https://maps.mail.ru/osm/tools/overpass/api/interpreter",
           "https://overpass.private.coffee/api/interpreter",
           "https://overpass-api.de/api/interpreter"]
OUT = RAW / "osm_supermarkets.json"


def fetch(bbox):
    """Query Overpass mirrors in turn until one returns the supermarkets in a box."""
    q = f'[out:json][timeout:300];nwr["shop"="supermarket"]{bbox};out center tags;'
    for url in MIRRORS:
        try:
            req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": q}).encode(),
                                         headers={"User-Agent": "exit-next-door"})
            return json.loads(urllib.request.urlopen(req, timeout=360).read())["elements"]
        except Exception:
            time.sleep(10)
    raise RuntimeError(f"all Overpass mirrors failed for {bbox}")


# Download once per state (boxes overlap, so the same store can appear twice)
if not OUT.exists():
    OUT.write_text(json.dumps({s: fetch(b) for s, b in BBOX.items()}))
raw = json.loads(OUT.read_text())

# Flatten to one row per store, taking the centre of ways and relations
rows = []
for state, elements in raw.items():
    for e in elements:
        t = e.get("tags", {})
        c = e.get("center", e)
        rows.append(dict(osm=f"{e['type']}/{e['id']}", state=state, lat=c.get("lat"), lon=c.get("lon"),
                         name=t.get("name"), brand=t.get("brand"), operator=t.get("operator")))
st = pd.DataFrame(rows).drop_duplicates("osm").dropna(subset=["lat", "lon"])

# Owner rules, applied in order to brand, name and operator (whole words, so "Barcaldine" is not Aldi)
RULES = [("Aldi", r"\baldi\b"), ("Coles", r"\bcoles\b"), ("Woolworths", r"\bwoolworths\b"),
         ("Harris Farm", r"\bharris farms?\b|\bharris market"),
         ("IGA/Metcash & SA/WA independents", r"\biga\b|foodworks|foodland|drakes|ritchies|friendly grocer|metcash")]


def owner(row):
    """First owner rule that matches the store's tags."""
    text = " ".join(str(v) for v in row[["brand", "name", "operator"]] if pd.notna(v)).lower()
    return next((o for o, pat in RULES if re.search(pat, text)), "Other/independent")


st["owner"] = st.apply(owner, axis=1)
DERIVED.mkdir(parents=True, exist_ok=True)
st.to_csv(DERIVED / "supermarkets.csv", index=False)
