import io
import json
import zipfile

import numpy as np
import pytest

from app.core import security
from app.database.repo import SqliteRepo
from app.graph_engine.builder import build_graph, graph_metrics, to_cytoscape
from app.graph_engine.coordination import detect
from app.graph_engine.gnn import NumpySAGE
from app.ml_engine.features import extract_features
from app.nlp_engine.links import analyse_url
from app.services import datasets, risk
from app.services.analysis import analyse


def test_features_keep_missing_values():
    X = extract_features({"accounts": [{"id": "a"}]})
    assert np.isnan(X.loc["a", "posts_per_day"]) and np.isnan(X.loc["a", "followers"])


def test_behaviour_prediction_handles_missing(engines):
    out = engines.behaviour.predict(extract_features({"accounts": [{"id": "a"}]}))[0]
    assert 0 <= out["score"] <= 1 and out["missing_features"] == 15 and out["top_features"]


def test_message_classification_contract(engines):
    out = engines.text.predict("Your account is suspended verify your password here http://192.168.0.1/x")
    assert 0 <= out["confidence"] <= 1 and out["links"][0]["reasons"]
    assert abs(sum(out["class_scores"].values()) - 1) < 0.01


def test_gibberish_is_uncertain(engines):
    assert engines.text.predict("zxqv blorf quuxle wibbled")["uncertain"]


def test_link_rules():
    assert analyse_url("http://paypal-secure-login.example.xyz")["score"] > 0.5
    assert analyse_url("https://www.paypal.com/")["score"] == 0


def test_graph_construction(demo):
    g = build_graph(demo)
    assert g.number_of_nodes() == len(demo["accounts"])
    assert {d["kind"] for *_, d in g.edges(data=True)} == {"follow", "interaction", "shared_content"}
    view = to_cytoscape(g, {}, limit=20)
    ids = {n["data"]["id"] for n in view["nodes"]}
    assert len(ids) == 20 and all(e["data"]["source"] in ids and e["data"]["target"] in ids for e in view["edges"])
    assert graph_metrics(g)["communities"]


def test_coordination_finds_campaigns(demo):
    found = detect(demo)
    for campaign in range(3):
        members = {a["id"] for a in demo["accounts"] if a["campaign"] == campaign}
        assert any(members <= set(g["members"]) for g in found["groups"])


def test_similar_text_alone_is_not_coordination():
    data = {"accounts": [{"id": str(i)} for i in range(5)],
            "posts": [{"account_id": str(i), "text": "we all love this lovely sunny day", "created_at": f"2026-01-0{i + 1}T10:00:00"}
                      for i in range(5)]}
    assert detect(data)["groups"] == []


def test_risk_scoring():
    high = risk.assess({"behaviour": 0.9, "content": 0.9, "graph": 0.8, "coordination": 0.9})
    assert high["level"] == "critical" and high["priority"] == "P1"
    partial = risk.assess({"behaviour": 0.9, "content": None})
    assert partial["score"] == 0.9 and partial["confidence"] < high["confidence"]
    assert risk.assess({})["score"] == 0


def test_end_to_end_analysis(demo, engines):
    result = analyse(demo, engines)
    assert len(result["accounts"]) == len(demo["accounts"]) and result["evaluation"]["individual"]
    json.dumps(result, allow_nan=False)


def test_gnn_learns_toy_problem():
    X = np.array([[1.0], [1.0], [-1.0], [-1.0]])
    y = np.array([1, 1, 0, 0])
    A = np.eye(4)
    p = NumpySAGE(1, 4).fit(X, A, y, epochs=200).predict_proba(X, A)
    assert ((p > 0.5) == y).all()


def test_password_and_token():
    stored = security.hash_password("secret-password", iterations=1000)
    assert security.verify_password("secret-password", stored) and not security.verify_password("nope", stored)
    assert not security.verify_password("x", "garbage")
    token = security.create_token(3, "k" * 40, 5)
    assert security.decode_token(token, "k" * 40) == 3 and security.decode_token(token, "z" * 40) is None
    assert security.decode_token(security.create_token(3, "k" * 40, -5), "k" * 40) is None


def test_database_operations(tmp_path):
    repo = SqliteRepo(tmp_path / "t.db")
    rid = repo.insert("settings", {"owner_id": 1, "value": {"a": 1}})
    repo.update("settings", rid, {"value": {"a": 2}})
    assert repo.find("settings", owner_id=1)[0]["value"] == {"a": 2}
    repo.delete("settings", id=rid)
    assert repo.find("settings") == []
    with pytest.raises(ValueError):
        repo.find("settings", bogus=1)


def test_upload_parsing():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("accounts.csv", "id,followers\na,3\nb,\n")
    assert datasets.parse_upload(buf.getvalue(), "d.zip", 10)["accounts"][1]["followers"] is None
    for bad, name in [(b"{}", "d.json"), (b"nope", "d.zip"), (b"x", "d.exe"), (b'{"accounts":[{"id":"a"},{"id":"a"}]}', "d.json")]:
        with pytest.raises(ValueError):
            datasets.parse_upload(bad, name, 10)
