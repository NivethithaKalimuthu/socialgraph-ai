"""Schema shared by both repository back ends."""
import json

TEXT, INT, REAL = "TEXT", "INTEGER", "REAL"

TABLES = {
    "users": {"email": "TEXT UNIQUE", "name": TEXT, "password_hash": TEXT, "created_at": TEXT},
    "datasets": {"owner_id": INT, "name": TEXT, "is_demo": INT, "accounts": INT, "posts": INT,
                 "interactions": INT, "created_at": TEXT},
    "analyses": {"owner_id": INT, "dataset_id": INT, "dataset_name": TEXT, "is_demo": INT, "summary": TEXT, "created_at": TEXT},
    "alerts": {"owner_id": INT, "analysis_id": INT, "priority": TEXT, "level": TEXT, "kind": TEXT, "target": TEXT,
               "title": TEXT, "detail": TEXT, "status": TEXT, "is_demo": INT, "created_at": TEXT},
    "messages": {"owner_id": INT, "text": TEXT, "label": TEXT, "confidence": REAL, "result": TEXT, "created_at": TEXT},
    "settings": {"owner_id": INT, "value": TEXT},
}
JSON_COLUMNS = {"summary", "result", "value"}


def encode(row: dict) -> dict:
    return {k: json.dumps(v) if k in JSON_COLUMNS else v for k, v in row.items()}


def decode(row: dict, json_columns) -> dict:
    return {k: json.loads(v) if k in json_columns and v is not None else v for k, v in row.items()}
