import json
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import (accuracy_score, confusion_matrix, precision_recall_fscore_support, roc_auc_score)

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "backend/saved_models"
sys.path.insert(0, str(ROOT / "scripts"))


def metrics(y_true, y_pred, scores=None, labels=None) -> dict:
    labels = labels if labels is not None else sorted(set(y_true) | set(y_pred))
    p, r, f, _ = precision_recall_fscore_support(y_true, y_pred, labels=labels, average="macro", zero_division=0)
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    total = cm.sum()
    fpr, fnr = [], []
    for i in range(len(labels)):
        tp = cm[i, i]
        fn, fp = cm[i].sum() - tp, cm[:, i].sum() - tp
        tn = total - tp - fn - fp
        fpr.append(fp / (fp + tn) if fp + tn else 0.0)
        fnr.append(fn / (fn + tp) if fn + tp else 0.0)
    binary = len(labels) == 2  # for binary tasks report the positive (second) class
    if binary:
        p, r, f, _ = precision_recall_fscore_support(y_true, y_pred, labels=labels[1:], average="macro", zero_division=0)
    out = {"accuracy": accuracy_score(y_true, y_pred), "precision": p, "recall": r, "f1": f,
           "false_positive_rate": fpr[1] if binary else float(np.mean(fpr)),
           "false_negative_rate": fnr[1] if binary else float(np.mean(fnr))}
    if scores is not None and len(set(y_true)) > 1:
        out["roc_auc"] = (roc_auc_score(y_true, scores) if binary
                          else roc_auc_score(y_true, scores, multi_class="ovr", labels=labels))
    out = {k: round(float(v), 4) for k, v in out.items()}
    out.update(confusion_matrix=cm.tolist(), labels=[str(x) for x in labels], test_samples=int(total))
    return out


def save_report(name: str, report: dict, out: Path = MODELS):
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{name}_metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
