#!/usr/bin/env bash
# Run the full pipeline from the repository root
set -euo pipefail
cd "$(dirname "$0")/src"
python 01_download_abs.py
python 02_supermarkets.py
python 03_mesh_blocks.py
python 05_cost_of_leaving.py
python 06_robustness.py
python 07_site_model.py
python 08_twenty_aldis.py
python 09_aldi_entry_scm.py
python 10_postcode_tool.py
for f in charts/c*.py; do python "$f"; done
