import json
import shutil
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BACKEND), str(BACKEND.parent / "scripts")]

from app.core.config import Settings  # noqa: E402
from generate_demo_data import generate  # noqa: E402


@pytest.fixture(scope="session")
def model_dir(tmp_path_factory):
    """Train small real models once per session, independent of saved_models/."""
    from training import train_behaviour, train_text

    out = tmp_path_factory.mktemp("models")
    train_behaviour.main(["--out", str(out)])
    train_text.main(["--out", str(out)])
    return out


@pytest.fixture(scope="session")
def demo():
    return generate(7)


@pytest.fixture(scope="session")
def engines(model_dir):
    from app.services.analysis import Engines

    return Engines(model_dir)


@pytest.fixture()
def ctx(tmp_path, model_dir):
    from app.api.context import Context

    return Context(Settings(secret_key="t" * 40, data_dir=tmp_path, model_dir=model_dir, database_url="", neo4j_uri=""))


@pytest.fixture()
def api(ctx):
    from app.api.routes import dispatch

    def call(method, path, body=None, token="", query=None):
        raw = body if isinstance(body, bytes) else json.dumps(body).encode() if body is not None else b""
        status, headers, content = dispatch(ctx, method, path, query or {}, f"Bearer {token}" if token else "", raw)
        is_json = headers["Content-Type"] == "application/json" and "Content-Disposition" not in headers
        return status, json.loads(content) if is_json else content

    return call


@pytest.fixture()
def token(api):
    return api("POST", "/api/auth/register", {"email": "a@example.com", "password": "correct horse 1", "name": "A"})[1]["token"]
