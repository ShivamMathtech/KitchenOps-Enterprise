#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
(cd backend && ../.venv/bin/python -m uvicorn app.main:app --reload --port 8000) &
cd frontend
[ -d node_modules ] || npm install
npm run dev
