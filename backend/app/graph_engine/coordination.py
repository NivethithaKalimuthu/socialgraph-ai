"""Coordinated-activity detection.

A pair of accounts is linked only when at least MIN_SIGNALS independent signals agree, so similar
text alone never creates a link. Results describe suspicious patterns, not verified wrongdoing.
"""
from collections import defaultdict
from itertools import combinations

import networkx as nx
import numpy as np
from sklearn.cluster import DBSCAN
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import NearestNeighbors

from ..ml_engine.features import normalise_text, parse_time
from ..nlp_engine.links import extract_urls

WEIGHTS = {"similar_text": 0.30, "shared_url": 0.25, "synchronised_time": 0.20,
           "shared_targets": 0.15, "similar_profile": 0.10}
THRESHOLDS = {"similar_text": 0.3, "shared_url": 0.3, "synchronised_time": 0.25,
              "shared_targets": 0.4, "similar_profile": 0.5}
MIN_SIGNALS = 2
MIN_PAIR_SCORE = 0.3
WINDOW_SECONDS = 120
TEXT_SIMILARITY = 0.8
MAX_GROUP_KEY = 50


def _pairs(groups):
    """Count, per account pair, the distinct keys they share."""
    shared = defaultdict(set)
    for key, members in groups.items():
        if 2 <= len(members) <= MAX_GROUP_KEY:
            for pair in combinations(sorted(members), 2):
                shared[pair].add(key)
    return shared


def pair_signals(data: dict) -> dict:
    accounts = {a["id"]: a for a in data["accounts"]}
    posts = [p for p in data.get("posts", []) if p["account_id"] in accounts]
    signals = defaultdict(dict)
    per_account = defaultdict(int)
    urls, targets, slots = defaultdict(set), defaultdict(set), defaultdict(set)
    for p in posts:
        per_account[p["account_id"]] += 1
        for u in extract_urls(str(p.get("text", ""))):
            urls[u].add(p["account_id"])

    # similar text: each post's near neighbours from other accounts
    texts = [normalise_text(str(p.get("text", ""))) for p in posts]
    usable = [i for i, t in enumerate(texts) if len(t.split()) >= 4]
    matched = defaultdict(set)
    if len(usable) > 1:
        X = TfidfVectorizer().fit_transform([texts[i] for i in usable])
        nn = NearestNeighbors(metric="cosine").fit(X)
        k = min(30, len(usable))
        dist, idx = nn.kneighbors(X, n_neighbors=k)
        for row, (ds, js) in enumerate(zip(dist, idx)):
            a = posts[usable[row]]["account_id"]
            for d, j in zip(ds, js):
                other = posts[usable[j]]
                if 1 - d >= TEXT_SIMILARITY and other["account_id"] != a:
                    pair = tuple(sorted((a, other["account_id"])))
                    matched[pair].add((a, usable[row]))
    for (a, b), hits in matched.items():
        na = sum(1 for who, _ in hits if who == a)
        nb = len(hits) - na
        signals[(a, b)]["similar_text"] = min(1.0, max(na / per_account[a], nb / per_account[b]))

    for pair, keys in _pairs(urls).items():
        signals[pair]["shared_url"] = min(1.0, len(keys) / 3)

    for p in posts:
        t = parse_time(p.get("created_at"))
        if t:  # two offset grids so that neighbouring timestamps are not split by a boundary
            s = int(t.timestamp())
            slots[("a", s // WINDOW_SECONDS)].add(p["account_id"])
            slots[("b", (s + WINDOW_SECONDS // 2) // WINDOW_SECONDS)].add(p["account_id"])
    for (a, b), keys in _pairs(slots).items():
        hits = max(sum(k[0] == g for k in keys) for g in "ab")
        if hits >= 2:  # a single coincidence is ignored
            signals[(a, b)]["synchronised_time"] = min(1.0, hits / max(min(per_account[a], per_account[b]), 1))

    for i in data.get("interactions", []):
        if i["source"] in accounts:
            targets[i["source"]].add(i["target"])
    by_target = defaultdict(set)
    for source, ts in targets.items():
        for t in ts:
            by_target[t].add(source)
    for (a, b), keys in _pairs(by_target).items():
        if len(keys) >= 2:
            signals[(a, b)]["shared_targets"] = len(keys) / len(targets[a] | targets[b])

    for a, b in list(signals):
        x, y = accounts[a], accounts[b]
        cx, cy = parse_time(x.get("created_at")), parse_time(y.get("created_at"))
        if cx and cy:
            days = abs((cx - cy).total_seconds()) / 86400
            if days < 14:
                signals[(a, b)]["similar_profile"] = 1 - days / 14
    return dict(signals)


def pair_score(sig: dict) -> tuple[float, int]:
    score = sum(WEIGHTS[k] * v for k, v in sig.items())
    strong = sum(v >= THRESHOLDS[k] for k, v in sig.items())
    return score, strong


def detect(data: dict, min_group: int = 3) -> dict:
    signals = pair_signals(data)
    g = nx.Graph()
    for (a, b), sig in signals.items():
        score, strong = pair_score(sig)
        if strong >= MIN_SIGNALS and score >= MIN_PAIR_SCORE:
            g.add_edge(a, b, weight=score, signals=sig)
    if g.number_of_edges() == 0:
        return {"groups": [], "account_scores": {}}

    nodes = sorted(g.nodes)
    index = {n: i for i, n in enumerate(nodes)}
    distance = np.ones((len(nodes), len(nodes)))
    np.fill_diagonal(distance, 0)
    for a, b, d in g.edges(data=True):
        distance[index[a], index[b]] = distance[index[b], index[a]] = 1 - d["weight"]
    density_labels = DBSCAN(eps=1 - MIN_PAIR_SCORE, min_samples=min_group, metric="precomputed").fit_predict(distance)

    groups, account_scores = [], {}
    for members in nx.community.louvain_communities(g, weight="weight", seed=42):
        if len(members) < min_group:
            continue
        sub = g.subgraph(members)
        edges = [d for *_, d in sub.edges(data=True)]
        n = len(members)
        cohesion = sub.number_of_edges() / (n * (n - 1) / 2)
        strength = float(np.mean([e["weight"] for e in edges]))
        patterns = {k: {"pair_share": round(sum(e["signals"].get(k, 0) >= THRESHOLDS[k] for e in edges) / len(edges), 3),
                        "mean_strength": round(float(np.mean([e["signals"].get(k, 0) for e in edges])), 3)}
                    for k in WEIGHTS}
        score = min(1.0, strength * (0.5 + 0.5 * cohesion) * min(1.0, 0.6 + 0.1 * n))
        support = sum(density_labels[index[m]] >= 0 for m in members) / n
        groups.append({"members": sorted(members), "size": n, "coordination_score": round(score, 3),
                       "cohesion": round(cohesion, 3), "dbscan_support": round(float(support), 3),
                       "patterns": patterns,
                       "explanation": [f"{k.replace('_', ' ')}: {v['pair_share']:.0%} of linked pairs"
                                       for k, v in sorted(patterns.items(), key=lambda kv: -kv[1]["pair_share"])
                                       if v["pair_share"] > 0],
                       "status": "suspicious pattern, not verified as malicious"})
        for m in members:
            account_scores[m] = score
    groups.sort(key=lambda x: -x["coordination_score"])
    for i, grp in enumerate(groups):
        grp["id"] = i + 1
    return {"groups": groups, "account_scores": account_scores}
