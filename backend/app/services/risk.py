"""Documented, configurable risk aggregation. Scores rank items for review; they are not probabilities of crime."""

DEFAULT_CONFIG = {
    "weights": {"behaviour": 0.30, "content": 0.25, "graph": 0.15, "coordination": 0.30},
    "levels": {"critical": 0.75, "high": 0.55, "medium": 0.35},
    "anomaly_blend": 0.2,
}
PRIORITY = {"critical": "P1", "high": "P2", "medium": "P3", "low": "P4"}


def level_for(score: float, config=DEFAULT_CONFIG) -> str:
    for name, floor in config["levels"].items():
        if score >= floor:
            return name
    return "low"


def assess(components: dict, config=DEFAULT_CONFIG) -> dict:
    """components: name -> score in [0,1] or None when unavailable."""
    weights = config["weights"]
    available = {k: min(max(float(v), 0), 1) for k, v in components.items() if v is not None and k in weights}
    total = sum(weights[k] for k in available)
    if not total:
        return {"score": 0.0, "level": "low", "priority": "P4", "confidence": 0.0, "components": components, "threat_types": []}
    score = sum(weights[k] * v for k, v in available.items()) / total
    spread = sum(weights[k] * abs(v - score) for k, v in available.items()) / total
    confidence = (total / sum(weights.values())) * (1 - min(2 * spread, 1) * 0.5)
    level = level_for(score, config)
    return {"score": round(score, 4), "level": level, "priority": PRIORITY[level],
            "confidence": round(confidence, 3), "components": components}
