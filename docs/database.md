# Database schema

Tables (identical on SQLite and PostgreSQL; definition in `backend/app/models/tables.py`). All have an integer `id`.

```mermaid
erDiagram
  users ||--o{ datasets : owns
  users ||--o{ messages : scans
  users ||--o| settings : configures
  datasets ||--o{ analyses : produces
  analyses ||--o{ alerts : raises
  users { text email UK
          text password_hash }
  datasets { int owner_id
             text name
             int is_demo }
  analyses { int owner_id
             int dataset_id
             text summary }
  alerts { int analysis_id
           text priority
           text status }
```

Full dataset bundles and analysis results are JSON files under `DATA_DIR`; back that volume up with the database.
There are no foreign-key constraints or migrations yet.

## Neo4j

Nodes `(:Account {dataset, id, username})`; relationships `FOLLOWS`, `INTERACTS`, `SHARES_CONTENT`, each with `weight`.
Neo4j is written on each analysis; the UI's graph queries are served by NetworkX.

    MATCH (a:Account {dataset:1})-[r:SHARES_CONTENT]->(b) RETURN a,r,b LIMIT 200
