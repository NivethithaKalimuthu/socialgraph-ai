# Architecture

```mermaid
flowchart LR
  UI[React dashboard] -->|REST + JWT| API[FastAPI / dev server]
  API --> D[Route dispatch and handlers]
  D --> F[Feature engineering] --> B[RF or XGBoost + Isolation Forest]
  D --> N[TF-IDF or DistilBERT + link rules]
  D --> G[NetworkX graph] --> C[Coordination: pair signals, Louvain, DBSCAN]
  B & N & G & C --> R[Risk aggregation and evidence]
  R --> DB[(PostgreSQL / SQLite)]
  G --> NEO[(Neo4j, optional)]
```

Both servers call the same `dispatch()` (`app/api/routes.py`), so authentication, validation and authorisation
behave identically. Analysis runs synchronously inside the request.
