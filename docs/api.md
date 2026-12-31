# API

Send `Authorization: Bearer <token>`. Errors are `{"detail": "..."}`. With FastAPI, interactive docs are at `/docs` (request bodies are described here, not in the schema).

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/health` | no | Service status |
| POST | `/api/auth/register` | no | Create user; body email, password (10+), name |
| POST | `/api/auth/login` | no | Body email, password; returns token |
| GET | `/api/auth/me` | yes | Current user |
| GET | `/api/datasets` | yes | Your datasets |
| POST | `/api/datasets` | yes | Raw file body; query name=file.json|zip |
| POST | `/api/datasets/demo` | yes | Load synthetic demo data |
| DELETE | `/api/datasets/{id}` | yes | Delete with analyses and alerts |
| POST | `/api/datasets/{id}/analyze` | yes | Run all engines |
| GET | `/api/dashboard` | yes | Cards, charts, alerts; query analysis_id |
| GET | `/api/analyses` | yes | History |
| GET | `/api/analyses/{id}/accounts` | yes | query q, level, sort, order, page, size |
| GET | `/api/analyses/{id}/accounts/{account}` | yes | Scores, evidence, messages |
| GET | `/api/analyses/{id}/groups` | yes | Coordinated groups and comparison |
| GET | `/api/analyses/{id}/graph` | yes | Cytoscape elements; query account, group, community, kinds, min_weight, limit |
| GET | `/api/analyses/{id}/hunt` | yes | query keyword, label, min_score, min_duplicate, grouped |
| GET | `/api/analyses/{id}/report` | yes | query format=pdf|csv|json |
| POST | `/api/messages/analyze` | yes | Body text |
| GET | `/api/messages/history` | yes | Last 50 scans |
| GET | `/api/alerts` | yes | query status, priority, kind |
| PATCH | `/api/alerts/{id}` | yes | Body status |
| GET | `/api/models` | yes | Evaluation reports and monitoring |
| GET | `/api/settings` | yes | Risk configuration |
| PUT | `/api/settings` | yes | Body weights, levels, anomaly_blend |
