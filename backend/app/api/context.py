import json
import time
from collections import defaultdict
from datetime import datetime, timezone

from ..core.config import Settings
from ..database.repo import make_repo
from ..graph_engine import neo4j_store
from ..graph_engine.builder import build_graph, graph_metrics
from ..nlp_engine.transformer import load_if_available
from ..services.analysis import Engines


class ApiError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Context:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings()
        self.repo = make_repo(self.settings)
        self.engines = Engines(self.settings.model_dir)
        self.transformer = load_if_available(self.settings.model_dir)
        self.neo4j = neo4j_store.connect(self.settings)
        self.failures = defaultdict(list)
        self._graphs = {}
        for sub in ("datasets", "analyses"):
            (self.settings.data_dir / sub).mkdir(parents=True, exist_ok=True)

    def path(self, kind: str, row_id: int):
        return self.settings.data_dir / kind / f"{int(row_id)}.json"

    def load(self, kind: str, row_id: int) -> dict:
        path = self.path(kind, row_id)
        if not path.exists():
            raise ApiError(404, "stored data not found")
        return json.loads(path.read_text(encoding="utf-8"))

    def owned(self, table: str, row_id, user) -> dict:
        rows = self.repo.find(table, id=int(row_id), owner_id=user["id"])
        if not rows:
            raise ApiError(404, "not found")
        return rows[0]

    def graph_for(self, dataset_id: int):
        if dataset_id not in self._graphs:
            graph = build_graph(self.load("datasets", dataset_id))
            self._graphs = {dataset_id: (graph, graph_metrics(graph))}  # keep one, to bound memory
        return self._graphs[dataset_id]

    def forget_graph(self):
        self._graphs = {}

    def throttle(self, key: str, limit: int = 8, window: int = 300):
        recent = [t for t in self.failures[key] if t > time.time() - window]
        self.failures[key] = recent
        if len(recent) >= limit:
            raise ApiError(429, "too many failed attempts, try again later")
