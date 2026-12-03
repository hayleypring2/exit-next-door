# The exit next door

Code and data for *Exit, Voice and Loyalty Cards*, a post about why Australians distrust Coles and Woolworths but rarely leave them. The framing comes from Albert Hirschman's *Exit, Voice, and Loyalty* (1970).

These are my own views and not those of my employer.

## What's in it

| Step | Script | Output |
|---|---|---|
| Download ABS boundaries, Census counts and CPI | `src/01_download_abs.py` | `data/raw/` |
| Every supermarket in OpenStreetMap, labelled by owner | `src/02_supermarkets.py` | `data/derived/supermarkets.csv` |
| One population-weighted point per 2021 mesh block, with Census income and car ownership | `src/03_mesh_blocks.py` | `data/derived/mesh_blocks.parquet` |
| Route 2,000 neighbourhoods to their nearest stores (OSRM) | `src/04_drive_sample.py` | `data/derived/drive_sample.csv` |
| Weekly cost of leaving Coles/Woolworths for every neighbourhood | `src/05_cost_of_leaving.py` | `results/cost_of_leaving_headline.csv`, `results/narrow_door_table.csv` |
| Assumption grid (72 scenarios) and region fixed effects in travel | `src/06_robustness.py` | `results/sensitivity_grid.csv`, `results/robustness_region_fe.csv` |
| Where does Aldi open? Gradient boosting with spatial cross-validation | `src/07_site_model.py` | `results/site_model_*.csv` |
| Where would 20 more Aldis free the most captive people? | `src/08_twenty_aldis.py` | `results/twenty_aldis_*.csv` |
| Did prices change when Aldi entered Adelaide and Perth? Synthetic control | `src/09_aldi_entry_scm.py` | `results/aldi_entry_*.csv` |
| Per-postcode summaries for the postcode tool | `src/10_postcode_tool.py` | `tool/postcodes.json` |
| Charts, including a 1080 x 1350 LinkedIn image | `src/charts/c1` to `c6` | `charts/*.png` |

Shared pieces: `src/config.py` (paths, assumptions, store groups), `src/travel.py` (travel cost from straight-line distance), `src/style.py` (chart style), `src/hexmap.py` (shared map code).

## Postcode tool

`tool/index.html` is a single page that reads `tool/postcodes.json`. Serve the folder (`python -m http.server` inside `tool/`) and open it. It recomputes the weekly cost for a typical household in each postcode from your spend, the share of your shop Aldi could supply, and the value of your time.

## Running it

```bash
pip install -r requirements.txt
./run_all.sh
```

`run_all.sh` skips the OSRM routing step: the routed sample is committed as `data/derived/drive_sample.csv`, because re-routing 2,000 neighbourhoods on the public OSRM server takes around 40 minutes. Run `src/04_drive_sample.py` yourself to re-route; it resumes from the existing file.

The OpenStreetMap extract used in the post (December 2026) is committed as `data/raw/osm_supermarkets.json`. Delete it to pull a fresh copy from Overpass.

ABS download links change from time to time. If one fails, the file names in `src/01_download_abs.py` say what to fetch from the ABS website.

## Method in brief

**Cost of leaving.** For each of 280,000 populated mesh blocks, the model finds the nearest Coles or Woolworths, the nearest Aldi and the nearest full-range independent (IGA, Foodworks, Foodland, Drakes, Ritchies, Harris Farm and a few others). Leaving for Aldi costs the extra weekly travel minus the saving on the share of the shop Aldi can cover. Leaving for an independent costs the extra travel plus the IGA price premium on the whole shop. The cost of leaving is the cheaper of the two. A neighbourhood is "captive" when both cost money.

**Assumptions** (all in `src/config.py`): $200 a week of groceries; Aldi 15% cheaper on 70% of the shop; IGA 25% dearer (both from CHOICE's June 2026 basket survey); one trip a week; $0.30 a km, the marginal cost of fuel, tyres and servicing (the ATO's 88 cents a km also covers insurance, registration and depreciation, which don't change with one extra trip); $15 an hour, the ATAP value of private travel time in June 2013 dollars, left un-indexed so the estimate errs towards leaving.

**Travel.** Straight-line distance is converted to road distance and driving time with ratios and speeds measured on a stratified sample of 2,000 neighbourhoods (1,000 in capital cities, 1,000 elsewhere, drawn in proportion to population), routed with OSRM. The ratios are summarised in seven distance bands and interpolated.

**Robustness.** Across 72 combinations of spend, Aldi share, Aldi discount, running cost and value of time, between 84% and 93% of Australians would save by moving part of their shop to Aldi. Allowing the road ratio and speed to differ across 16 regions (capital city and rest of each state) changes the captive population from 2.17 million to 2.15 million.

**Site model.** The unit is a Coles/Woolworths site, with stores within 300 m merged (1,658 sites). The outcome is an Aldi within 500 m. Features: population within 3, 5, 10 and 20 km, local income and car ownership, nearby independents and other sites, site size, distance to the nearest other Aldi, and distance to the nearest Aldi distribution centre (Tasmania treated as unreachable). Folds hold out whole SA3 regions. The gradient-boosting model reaches an AUC of 0.78, against 0.52 for population alone; its top 50 predictions are right 84% of the time against a base rate of 29%.

**Twenty more Aldis.** Candidate sites are existing Coles and Woolworths stores. Sites are picked one at a time, each freeing the most captive people not already freed. The restricted run keeps candidates within 400 km in a straight line of a distribution centre and drops Tasmania.

**Aldi entry.** Synthetic control on ABS quarterly CPI by capital city, 2009 to 2019. Treated cities: Adelaide (Aldi from February 2016) and Perth (June 2016). Donors: the six other capitals. Each donor is re-run as a placebo, and each donor is dropped in turn.

## Limits

OpenStreetMap misses some stores. The model uses shelf-price averages, so it says nothing about personalised loyalty offers. Every neighbourhood is assumed to drive. The trip to Aldi is treated as replacing the trip to Coles or Woolworths; a household that splits its shop makes both trips, so the real cost of leaving is a little higher and the captive count is a lower bound. Any single neighbourhood's estimate is rough; national totals move little with the assumptions.

## Data and licences

- Supermarkets: © OpenStreetMap contributors, ODbL.
- Mesh blocks, Census 2021 and CPI: Australian Bureau of Statistics, CC BY 4.0.
- Routing: OSRM demo server, on OpenStreetMap data.
- Basket prices: CHOICE supermarket price survey, June 2026.

Code: MIT licence.
