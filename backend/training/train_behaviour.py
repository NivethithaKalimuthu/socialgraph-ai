"""Train and compare Random Forest, XGBoost and Isolation Forest. Split: train / test, CV tuning on train only."""
import argparse
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split

from app.ml_engine import behaviour as bm
from app.ml_engine.features import extract_features
from .common import MODELS, metrics, save_report
from generate_demo_data import generate


def load(path):
    if path:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        X = extract_features(data)
        y = pd.Series({a["id"]: int(a["label"]) for a in data["accounts"] if str(a.get("label")) in ("0", "1")})
        return X.loc[y.index], y, str(path)
    parts, labels = [], []
    for seed in range(100, 106):  # seed 7 (the demo bundle) is never used for training
        data = generate(seed)
        X = extract_features(data)
        X.index = [f"{seed}-{i}" for i in X.index]
        parts.append(X)
        labels.append(pd.Series([a["label"] for a in data["accounts"]], index=X.index))
    return pd.concat(parts), pd.concat(labels), "synthetic (seeds 100-105)"


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", help="labelled bundle JSON; default is synthetic data")
    parser.add_argument("--out", type=Path, default=MODELS)
    args = parser.parse_args(argv)
    X, y, source = load(args.data)
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, stratify=y, random_state=42)
    weight = (y_train == 0).sum() / max((y_train == 1).sum(), 1)
    cv = StratifiedKFold(3, shuffle=True, random_state=42)

    grids = {"random_forest": {"model__n_estimators": [100, 200], "model__max_depth": [6, None], "model__min_samples_leaf": [1, 3]},
             "xgboost": {"model__n_estimators": [100, 300], "model__max_depth": [3, 6], "model__learning_rate": [0.05, 0.2]}}
    results, fitted, cv_scores = {}, {}, {}
    for kind, grid in grids.items():
        try:
            pipe = bm.make_classifier(kind, weight)
        except ImportError as exc:
            results[kind] = {"status": f"not trained: {exc}"}
            continue
        search = GridSearchCV(pipe, grid, cv=cv, scoring="f1").fit(X_train, y_train)
        fitted[kind], cv_scores[kind] = search.best_estimator_, search.best_score_
        p = search.predict_proba(X_test)[:, 1]
        results[kind] = {**metrics(y_test, (p >= 0.5).astype(int), p, [0, 1]),
                         "cv_f1": round(float(search.best_score_), 4), "best_params": search.best_params_}

    iso = bm.make_isolation().fit(X_train[y_train == 0])
    flagged = (iso.predict(X_test) == -1).astype(int)
    results["isolation_forest"] = metrics(y_test, flagged, -iso.decision_function(X_test), [0, 1])

    best = max(cv_scores, key=cv_scores.get)  # model choice uses CV, not the test set
    bundle = {"classifier": fitted[best], "isolation": iso, "medians": X_train.median().to_dict(), "kind": best}
    args.out.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, args.out / "behaviour.joblib", compress=3)
    importance = dict(sorted(zip(X.columns, fitted[best].named_steps["model"].feature_importances_.round(4).tolist()),
                             key=lambda kv: -kv[1]))
    report = {"data_source": source, "selected_model": best, "models": results, "feature_importance": importance}
    save_report("behaviour", report, args.out)
    return report


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
