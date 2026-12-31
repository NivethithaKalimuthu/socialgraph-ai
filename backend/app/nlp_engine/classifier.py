"""TF-IDF + logistic regression baseline with exact term attributions and abstention."""
import re

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from .links import analyse_url, extract_urls

BENIGN = {"legitimate", "ham"}
MIN_CONFIDENCE = 0.5
MIN_KNOWN_WORDS = 0.5


def preprocess(text: str) -> str:
    text = re.sub(r"(?:https?://|www\.)\S+", " urltoken ", text.lower())
    text = re.sub(r"[₹$£€]\s?\d[\d,.]*", " moneytoken ", text)
    text = re.sub(r"\d+", " numtoken ", text)
    return " ".join(text.split())


def make_pipeline(C: float = 4.0) -> Pipeline:
    return Pipeline([
        ("tfidf", TfidfVectorizer(preprocessor=preprocess, ngram_range=(1, 2), sublinear_tf=True, min_df=1)),
        ("model", LogisticRegression(C=C, max_iter=2000, class_weight="balanced")),
    ])


class TextClassifier:
    def __init__(self, pipeline: Pipeline):
        self.pipe = pipeline

    @classmethod
    def load(cls, path):
        return cls(joblib.load(path))  # only load artefacts you trained yourself

    def predict(self, text: str) -> dict:
        vec, model = self.pipe.named_steps["tfidf"], self.pipe.named_steps["model"]
        X = vec.transform([text])
        proba = model.predict_proba(X)[0]
        best = int(np.argmax(proba))
        label = str(model.classes_[best])
        words = re.findall(r"(?u)\b\w\w+\b", preprocess(text))
        known = sum(w in vec.vocabulary_ for w in words) / len(words) if words else 0.0
        uncertain = bool(proba[best] < MIN_CONFIDENCE or known < MIN_KNOWN_WORDS)

        coef = model.coef_[0] * (1 if best == 1 else -1) if len(model.classes_) == 2 else model.coef_[best]
        names = vec.get_feature_names_out()
        row = X.tocoo()
        terms = sorted(((names[j], float(v * coef[j])) for j, v in zip(row.col, row.data)), key=lambda t: -t[1])
        links = [analyse_url(u) for u in extract_urls(text)]
        benign = sum(float(p) for c, p in zip(model.classes_, proba) if c in BENIGN)
        link_score = max((u["score"] for u in links), default=0.0)
        return {
            "label": "uncertain" if uncertain else label,
            "predicted_label": label,
            "confidence": float(proba[best]),
            "uncertain": uncertain,
            "known_word_ratio": round(known, 3),
            "class_scores": {str(c): round(float(p), 4) for c, p in zip(model.classes_, proba)},
            "threat_score": float(max((1 - benign) * (0.6 if uncertain else 1.0), link_score)),
            "top_terms": [{"term": t, "contribution": round(c, 4)} for t, c in terms[:6] if c > 0],
            "links": links,
        }
