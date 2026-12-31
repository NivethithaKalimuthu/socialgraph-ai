#!/usr/bin/env sh
# Backend for local development. Run the frontend separately: cd frontend && npm install && npm run dev
set -e
cd "$(dirname "$0")/../backend"
python -m training.train_all
if python -c "import fastapi" 2>/dev/null; then exec uvicorn app.main:app --port 8000; else exec python -m app.devserver; fi
