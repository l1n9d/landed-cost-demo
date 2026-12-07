#!/usr/bin/env bash
# Generate data, build and test the dbt models, then open the app.
set -euo pipefail
cd "$(dirname "$0")"

python data_gen/generate_data.py
(cd landed_cost_dbt && dbt build --profiles-dir .)
streamlit run app/streamlit_app.py
