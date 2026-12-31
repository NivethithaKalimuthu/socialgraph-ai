"""Random Forest / XGBoost classifiers plus Isolation Forest anomaly detection."""
import joblib
import numpy as np
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline

from .features import FEATURES

try:
    from xgboost import XGBClassifier
except ImportError:  # optional dependency
    XGBClassifier = None

try:
    import shap
except ImportError:  # optional dependency
    shap = None


class BehaviourModel:
    def __init__(self, bundle: dict):
        self.bundle = bundle
        self.clf: Pipeline = bundle["classifier"]
        self.iso: Pipeline = bundle["isolation"]
        self._explainer = None

    @classmethod
    def load(cls, path):
        return cls(joblib.load(path))  # only load artefacts you trained yourself

    def predict(self, X) -> list[dict]:
        if len(X) == 0:
            return []
        X = X[FEATURES]
        proba = self.clf.predict_proba(X)[:, 1]
        # decision_function < 0 is anomalous; squash to 0..1
        anomaly = 1 / (1 + np.exp(12 * self.iso.decision_function(X)))
        contributions, method = self.explain(X, proba)
        out = []
        for i, p in enumerate(proba):
            top = sorted(zip(FEATURES, contributions[i]), key=lambda kv: -abs(kv[1]))[:5]
            out.append({
                "label": "suspicious" if p >= 0.5 else "normal",
                "score": float(p),
                "confidence": float(max(p, 1 - p)),
                "anomaly_score": float(anomaly[i]),
                "missing_features": int(X.iloc[i].isna().sum()),
                "explanation_method": method,
                "top_features": [
                    {"feature": n, "value": None if np.isnan(X.iloc[i][n]) else round(float(X.iloc[i][n]), 3),
                     "contribution": round(float(c), 4)} for n, c in top],
            })
        return out

    def explain(self, X, proba):
        if shap is not None:
            if self._explainer is None:
                self._explainer = shap.TreeExplainer(self.clf.named_steps["model"])
            Z = self.clf.named_steps["impute"].transform(X)
            values = self._explainer.shap_values(Z)
            if isinstance(values, list):
                values = values[1]
            values = np.asarray(values)
            if values.ndim == 3:
                values = values[:, :, 1]
            return values[:, : len(FEATURES)], "shap"
        # Fallback: occlusion. Replace one feature by the training median and measure the change.
        medians = self.bundle["medians"]
        result = np.zeros((len(X), len(FEATURES)))
        for j, name in enumerate(FEATURES):
            changed = X.copy()
            changed[name] = medians[name]
            result[:, j] = proba - self.clf.predict_proba(changed)[:, 1]
        return result, "median-occlusion"


def make_classifier(kind: str, positive_weight: float, **params) -> Pipeline:
    if kind == "xgboost":
        if XGBClassifier is None:
            raise ImportError("xgboost is not installed")
        model = XGBClassifier(eval_metric="logloss", scale_pos_weight=positive_weight, random_state=42, **params)
    else:
        model = RandomForestClassifier(class_weight="balanced", random_state=42, n_jobs=-1, **params)
    return Pipeline([("impute", SimpleImputer(strategy="median", keep_empty_features=True)), ("model", model)])


def make_isolation() -> Pipeline:
    return Pipeline([("impute", SimpleImputer(strategy="median", keep_empty_features=True)),
                     ("model", IsolationForest(n_estimators=200, random_state=42))])
