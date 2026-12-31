# SocialGraph AI

Graph-based detection of suspicious accounts, scam messages and coordinated social media activity.

## Read this first: what has been verified

| Area | State |
|---|---|
| ML, NLP, graph, coordination, risk, reports, API handlers, auth, SQLite | Tested with pytest |
| All dashboard pages against the real backend | Tested in headless Chromium, **with stand-ins for React Router and Recharts** (not installable in the build environment) |
| `npm install`, `npm run build`, TypeScript check, frontend unit tests | **Not run** |
| FastAPI app (`app/main.py`), SQLAlchemy/PostgreSQL, Neo4j | Written, **not run** |
| Docker images and Compose | Written, **not run** |
| XGBoost, SHAP, BERT/DistilBERT, PyTorch Geometric | Code provided, **not installed, not trained** |
| Real research datasets | **Not used.** Every metric is from synthetic data |

## Problem and objectives
Single-account classifiers miss campaigns in which many ordinary-looking accounts act together. The system analyses
behaviour, message content, relationships and group patterns, explains each score, and compares individual with
group detection. It only analyses data you supply; it does not scrape or access any social network.

## Features
- Random Forest (and XGBoost if installed) plus Isolation Forest, with per-account feature attributions
- TF-IDF text classifier with uncertainty handling, offline link heuristics, optional DistilBERT/BERT
- NetworkX account graph, communities, unusual structures, optional Neo4j sync
- Coordination detection needing at least two independent signals; Louvain and DBSCAN; GraphSAGE experiment
- Configurable risk scoring, alerts, threat hunting, PDF/CSV/JSON reports, monitoring
- 11-page dark dashboard with search, sort, filters, clickable graphs, loading/empty/error states, labelled demo mode

## Stack
React, TypeScript, Tailwind, Recharts, Cytoscape.js, React Router · Python, FastAPI, Pydantic, SQLAlchemy ·
scikit-learn, NetworkX · PostgreSQL, Neo4j. Details: [architecture](research/architecture.md).

## Install and run locally
Needs Python 3.11+ and Node 20+. No database server is needed (SQLite is used).

    cd backend
    python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    python -m training.train_all
    uvicorn app.main:app --reload --port 8000

In a second terminal:

    cd frontend
    npm install
    npm run dev                                       # http://localhost:5173

Create an account, open **Dataset Manager**, click **Load synthetic demo data**, then **Analyse**.
`python -m app.devserver` is a standard-library fallback for the API (development only).

## Model training
- `python -m training.train_all` trains behaviour, text and GraphSAGE on synthetic data.
- Real data and adapters: [docs/datasets.md](docs/datasets.md).
- Deep models: `pip install -r requirements-ml.txt`, then `python -m training.train_transformer --data FILE`
  (add `--model bert-base-uncased` for BERT) or `python -m training.train_pyg --conv sage|gcn`.
  A transformer saved in `saved_models/transformer` is returned by the message API alongside the baseline;
  account risk scoring still uses the baseline.

## Database setup
SQLite by default. For PostgreSQL set `DATABASE_URL=postgresql+psycopg://user:pass@host:5432/db`; tables are created
on start. Neo4j: set `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`. See [schema](docs/database.md).

## API
[docs/api.md](docs/api.md), or `/docs` on the FastAPI server.

## Testing

    cd backend && python -m pytest -q
    cd frontend && npm run typecheck && npm test

`test_fastapi.py` is skipped when FastAPI or httpx are missing.

## Deployment

    cp .env.example .env     # fill in the three secrets
    docker compose up --build   # http://localhost:8080

Production: put a TLS reverse proxy in front (the port is bound to localhost), back up the three volumes, pin image and
package versions, generate a frontend lock file and use `npm ci`, run one backend replica (login throttling and graph
cache are in memory), and decide who may self-register, since registration is open.

## Limitations
- Models are trained on synthetic data and are not fit for decisions about real people.
- The text baseline generalises poorly on unseen wording (see [evaluation](research/evaluation.md)).
- Coordination flags benign synchronised communities; weights are hand-set.
- GraphSAGE does not feed the live score. Neo4j is write-only from the UI's point of view.
- Analysis is synchronous and pairwise text matching grows quickly; expect trouble on very large datasets.
- English only, no images, no live data stream (the dashboard graph shows the latest analysis).
- No roles, password reset, audit log, token revocation or database migrations. The token is kept in localStorage.

## Future work
Background job queue, learned coordination weights, real-data benchmarks, multilingual models, roles and audit log.

## More
[Methodology](research/methodology.md) · [Evaluation](research/evaluation.md) · [Troubleshooting](docs/troubleshooting.md)
