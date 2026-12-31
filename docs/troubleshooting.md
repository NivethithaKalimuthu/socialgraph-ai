# Troubleshooting

| Symptom | Fix |
|---|---|
| `Missing models ... train_all` | `cd backend && python -m training.train_all` |
| joblib version warning or load error | Retrain; artefacts are tied to the scikit-learn version |
| `No module named app` | Run backend commands from `backend/` |
| "Frontend not built" on :8000 | `cd frontend && npm install && npm run build`, or use `npm run dev` |
| Signed out after restart | Set a fixed `SECRET_KEY` |
| 401 on every call | Token expired (default 120 min) |
| 429 on login | Wait 5 minutes |
| Upload 413 / 422 | Raise `MAX_UPLOAD_MB` / read the message, which names the invalid field |
| Backend container waits | Neo4j first start can take a minute: `docker compose logs neo4j` |
| Changed DB password has no effect | The volume keeps the first password; `docker compose down -v` deletes all data |
