"""Inductive node classification: train graph, validation graph, unseen test graph."""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import normalized_mutual_info_score

from app.graph_engine.builder import build_graph, undirected
from app.graph_engine.coordination import detect
from app.graph_engine.gnn import NumpySAGE, mean_adjacency
from app.ml_engine.features import extract_features
from .common import MODELS, metrics, save_report
from generate_demo_data import generate


def prepare(data, mean=None, std=None):
    X = extract_features(data)
    nodes = list(X.index)
    A = mean_adjacency(undirected(build_graph(data)), nodes)
    Z = X.to_numpy(float)
    if mean is None:
        mean, std = np.nanmean(Z, 0), np.nanstd(Z, 0) + 1e-9
    Z = np.nan_to_num((Z - mean) / std)
    y = np.array([a["label"] for a in data["accounts"]])
    return Z, A, y, mean, std


def group_metrics(seeds):
    """Pair-level precision/recall and NMI of detected groups against synthetic campaigns."""
    rows = []
    for seed in seeds:
        data = generate(seed)
        truth = {a["id"]: a["campaign"] for a in data["accounts"]}
        found = {m: g["id"] for g in detect(data)["groups"] for m in g["members"]}
        ids = list(truth)
        same_t = {(a, b) for i, a in enumerate(ids) for b in ids[i + 1:] if truth[a] is not None and truth[a] == truth[b]}
        same_f = {(a, b) for i, a in enumerate(ids) for b in ids[i + 1:] if a in found and found[a] == found.get(b)}
        hit = len(same_t & same_f)
        club = [a["id"] for a in data["accounts"] if a["synthetic_type"] == "benign_fan_club"]
        rows.append({
            "pair_precision": hit / len(same_f) if same_f else 0.0,
            "pair_recall": hit / len(same_t) if same_t else 0.0,
            "nmi": normalized_mutual_info_score([str(truth[i]) if truth[i] is not None else f"s{i}" for i in ids],
                                                [str(found[i]) if i in found else f"s{i}" for i in ids]),
            "benign_club_false_positive_rate": sum(m in found for m in club) / len(club)})
    return {k: round(float(np.mean([r[k] for r in rows])), 4) for k in rows[0]} | {"graphs": len(rows)}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=MODELS)
    args = parser.parse_args(argv)
    X, A, y, mean, std = prepare(generate(200))
    Xv, Av, yv, *_ = prepare(generate(201), mean, std)
    best = max((NumpySAGE(X.shape[1], h).fit(X, A, y) for h in (8, 16, 32)),
               key=lambda m: metrics(yv, (m.predict_proba(Xv, Av) >= .5).astype(int), None, [0, 1])["f1"])
    Xt, At, yt, *_ = prepare(generate(202), mean, std)
    p = best.predict_proba(Xt, At)
    base = LogisticRegression(max_iter=1000, class_weight="balanced").fit(X, y).predict_proba(Xt)[:, 1]
    report = {"data_source": "synthetic graphs: train seed 200, validation 201, test 202",
              "selected_model": "numpy_graphsage", "models": {
                  "features_only_logreg": metrics(yt, (base >= .5).astype(int), base, [0, 1]),
                  "numpy_graphsage": metrics(yt, (p >= .5).astype(int), p, [0, 1]),
                  "pyg_graphsage": {"status": "not trained: requires torch-geometric, run python -m training.train_pyg"}},
              "group_level": group_metrics(range(300, 305))}
    args.out.mkdir(parents=True, exist_ok=True)
    joblib.dump({"W1": best.W1, "W2": best.W2, "b": best.b, "mean": mean, "std": std}, args.out / "graphsage_numpy.joblib")
    save_report("graph", report, args.out)
    return report


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
