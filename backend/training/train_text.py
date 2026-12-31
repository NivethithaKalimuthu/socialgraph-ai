"""TF-IDF baseline. Synthetic data is split by template, so test wording is unseen."""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.model_selection import GridSearchCV, GroupKFold, StratifiedKFold, train_test_split

from app.nlp_engine.classifier import make_pipeline
from .adapters import text_file
from .common import MODELS, metrics, save_report
from generate_demo_data import text_corpus


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", help="SMSSpamCollection file or CSV with text,label; default synthetic")
    parser.add_argument("--out", type=Path, default=MODELS)
    args = parser.parse_args(argv)
    if args.data:
        texts, labels = text_file(args.data)
        train_t, test_t, train_y, test_y = train_test_split(texts, labels, test_size=0.2, stratify=labels, random_state=42)
        cv, groups, source = StratifiedKFold(5, shuffle=True, random_state=42), None, args.data
    else:
        rows = text_corpus()
        held = {r[2] for r in rows if int(r[2].split("-")[1]) % 4 == 3}
        train = [r for r in rows if r[2] not in held]
        test = [r for r in rows if r[2] in held]
        train_t, train_y, groups = [r[0] for r in train], [r[1] for r in train], [r[2] for r in train]
        test_t, test_y = [r[0] for r in test], [r[1] for r in test]
        cv, source = GroupKFold(3), "synthetic templates, held-out templates as test set"
    search = GridSearchCV(make_pipeline(), {"model__C": [1.0, 4.0, 16.0]}, cv=cv, scoring="f1_macro")
    search.fit(train_t, train_y, groups=groups)
    classes = list(search.classes_)
    proba = search.predict_proba(test_t)
    scores = proba[:, 1] if len(classes) == 2 else proba
    dummy = DummyClassifier(strategy="most_frequent").fit(train_t, train_y)
    report = {"data_source": source, "selected_model": "tfidf_logreg", "models": {
        "majority_class": metrics(test_y, dummy.predict(test_t), None, classes),
        "tfidf_logreg": {**metrics(test_y, search.predict(test_t), scores, classes),
                         "best_params": search.best_params_, "cv_f1": round(float(search.best_score_), 4),
                         "share_below_confidence_0.5": round(float(np.mean(proba.max(1) < 0.5)), 4)},
        "distilbert": {"status": "not trained: run python -m training.train_transformer"},
        "bert": {"status": "not trained: run python -m training.train_transformer --model bert-base-uncased"}}}
    args.out.mkdir(parents=True, exist_ok=True)
    joblib.dump(search.best_estimator_, args.out / "text_tfidf.joblib", compress=3)
    save_report("text", report, args.out)
    return report


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
