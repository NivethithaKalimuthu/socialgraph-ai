"""Unified threat intelligence: runs every engine over one dataset."""
from collections import Counter, defaultdict
from pathlib import Path

from ..graph_engine.builder import build_graph, graph_metrics
from ..graph_engine.coordination import detect
from ..ml_engine.behaviour import BehaviourModel
from ..ml_engine.features import extract_features, parse_time
from ..nlp_engine.classifier import BENIGN, TextClassifier
from . import risk


class Engines:
    def __init__(self, model_dir: Path):
        model_dir = Path(model_dir)
        missing = [n for n in ("behaviour.joblib", "text_tfidf.joblib") if not (model_dir / n).exists()]
        if missing:
            raise RuntimeError(f"Missing models {missing}. Run: python -m training.train_all")
        self.behaviour = BehaviourModel.load(model_dir / "behaviour.joblib")
        self.text = TextClassifier.load(model_dir / "text_tfidf.joblib")


def analyse(data: dict, engines: Engines, config=risk.DEFAULT_CONFIG) -> dict:
    features = extract_features(data)
    behaviour = dict(zip(features.index, engines.behaviour.predict(features)))
    graph = build_graph(data)
    metrics = graph_metrics(graph)
    coordination = detect(data)
    posts = defaultdict(list)
    cache = {}
    for p in data.get("posts", []):
        text = str(p.get("text", ""))
        if text not in cache:
            cache[text] = engines.text.predict(text)
        posts[p["account_id"]].append((p, cache[text]))

    # Graph component: how dense and inward-facing is the account's community.
    community_score = {}
    for c in metrics["communities"]:
        value = c["density"] * c["isolation"] if c["size"] >= 4 else 0.0
        community_score.update(dict.fromkeys(c["members"], value))

    accounts = []
    blend = config["anomaly_blend"]
    for a in data["accounts"]:
        aid = a["id"]
        b = behaviour[aid]
        mine = posts.get(aid, [])
        content = None
        if mine:
            scores = sorted((r["threat_score"] for _, r in mine), reverse=True)
            top = scores[: max(3, len(scores) // 4)]
            content = sum(top) / len(top)
        result = risk.assess({
            "behaviour": (1 - blend) * b["score"] + blend * b["anomaly_score"],
            "content": content,
            "graph": community_score.get(aid, 0.0) if metrics["nodes"].get(aid, {}).get("degree") else None,
            "coordination": coordination["account_scores"].get(aid, 0.0) if mine else None,
        }, config)

        evidence = []
        if b["label"] == "suspicious":
            names = ", ".join(t["feature"].replace("_", " ") for t in b["top_features"][:3] if t["contribution"] > 0)
            evidence.append(f"Behaviour model flags the account (score {b['score']:.2f}); main drivers: {names or 'combined features'}")
        labels = Counter(r["label"] for _, r in mine if r["label"] not in BENIGN | {"uncertain"})
        if labels:
            evidence.append("Messages classified as " + ", ".join(f"{k} ({v})" for k, v in labels.most_common()))
        reasons = sorted({x for _, r in mine for u in r["links"] for x in u["reasons"]})
        if reasons:
            evidence.append("Link warnings: " + "; ".join(reasons[:3]))
        group = next((g for g in coordination["groups"] if aid in g["members"]), None)
        if group:
            evidence.append(f"Member of coordination group {group['id']} ({group['size']} accounts): " + "; ".join(group["explanation"][:3]))

        accounts.append({
            "id": aid, "username": a.get("username", aid), **result, "behaviour": b,
            "threat_types": [k for k, _ in labels.most_common()] + (["coordinated_activity"] if group else []),
            "evidence": evidence or ["No strong suspicious indicators found"],
            "group_id": group["id"] if group else None,
            "graph": metrics["nodes"].get(aid, {}),
            "messages": [{"text": p.get("text", ""), "created_at": p.get("created_at"), "label": r["label"],
                          "threat_score": round(r["threat_score"], 3)} for p, r in mine[:30]],
        })
    accounts.sort(key=lambda x: -x["score"])

    by_id = {a["id"]: a for a in accounts}
    for g in coordination["groups"]:
        member_mean = sum(by_id[m]["score"] for m in g["members"]) / g["size"]
        g["risk_score"] = round(0.5 * g["coordination_score"] + 0.5 * member_mean, 4)
        g["level"] = risk.level_for(g["risk_score"], config)
        g["priority"] = risk.PRIORITY[g["level"]]
        g["individually_flagged"] = sum(behaviour[m]["label"] == "suspicious" for m in g["members"])

    timeline = Counter()
    for items in posts.values():
        for p, r in items:
            t = parse_time(p.get("created_at"))
            if t:
                timeline[(t.date().isoformat(), "flagged" if r["threat_score"] >= 0.5 else "other")] += 1
    days = sorted({d for d, _ in timeline})
    label_counts = Counter(r["label"] for items in posts.values() for _, r in items)

    result = {
        "summary": {
            "accounts": len(accounts), "posts": len(data.get("posts", [])), "interactions": len(data.get("interactions", [])),
            "levels": {k: sum(a["level"] == k for a in accounts) for k in risk.PRIORITY},
            "groups": len(coordination["groups"]),
            "individually_flagged": sum(b["label"] == "suspicious" for b in behaviour.values()),
            "group_flagged": len(coordination["account_scores"]),
            "both_flagged": sum(behaviour[m]["label"] == "suspicious" for m in coordination["account_scores"]),
            "message_labels": dict(label_counts),
        },
        "accounts": accounts, "groups": coordination["groups"],
        "timeline": [{"date": d, "flagged": timeline[(d, "flagged")], "other": timeline[(d, "other")]} for d in days],
        "graph": {k: metrics[k] for k in ("summary", "unusual", "communities")},
        "risk_config": config,
    }
    result["evaluation"] = evaluate_against_labels(data, behaviour, coordination)
    return result


def evaluate_against_labels(data, behaviour, coordination):
    """Individual vs group detection, only when the dataset carries ground truth ('label': 0/1)."""
    truth = {a["id"]: int(a["label"]) for a in data["accounts"] if str(a.get("label", "")) in {"0", "1"}}
    if not truth or len(set(truth.values())) < 2:
        return None
    individual = {k for k, b in behaviour.items() if b["label"] == "suspicious"}
    group = set(coordination["account_scores"])

    def score(flagged):
        tp = sum(v == 1 and k in flagged for k, v in truth.items())
        fp = sum(v == 0 and k in flagged for k, v in truth.items())
        fn = sum(v == 1 and k not in flagged for k, v in truth.items())
        tn = len(truth) - tp - fp - fn
        precision, recall = tp / (tp + fp) if tp + fp else 0, tp / (tp + fn) if tp + fn else 0
        return {"precision": round(precision, 3), "recall": round(recall, 3),
                "f1": round(2 * precision * recall / (precision + recall), 3) if precision + recall else 0,
                "false_positive_rate": round(fp / (fp + tn), 3) if fp + tn else 0}

    return {"labelled_accounts": len(truth), "individual": score(individual), "group": score(group),
            "either": score(individual | group)}
