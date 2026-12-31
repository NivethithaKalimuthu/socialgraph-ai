import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")


def test_fastapi_adapter(monkeypatch, tmp_path, model_dir):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("MODEL_DIR", str(model_dir))
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    assert client.get("/api/health").json()["status"] == "ok"
    token = client.post("/api/auth/register", json={"email": "f@example.com", "password": "correct horse 3", "name": "F"}).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/auth/me").status_code == 401
    assert client.post("/api/datasets/demo", headers=headers).status_code == 200
    assert "/api/dashboard" in client.get("/openapi.json").json()["paths"]
