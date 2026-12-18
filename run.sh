#!/usr/bin/env bash
# One-command start (Mac/Linux).  Windows: see README.
set -e
python3 -m venv .venv 2>/dev/null || true
source .venv/bin/activate
pip install -q -r requirements.txt
[ -f data/processed/demand_history.csv ] || python -m data_pipeline.generate_sample_data
echo "Open http://127.0.0.1:8000"
uvicorn backend.main:app --port 8000
