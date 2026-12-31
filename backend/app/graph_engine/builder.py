"""NetworkX account graph: follows, weighted interactions and shared-URL relations."""
from collections import defaultdict
from itertools import combinations

import networkx as nx

from ..nlp_engine.links import extract_urls

MAX_SHARERS = 50  # very popular links say nothing about a relationship


def build_graph(data: dict) -> nx.MultiDiGraph:
    g = nx.MultiDiGraph()
    for a in data["accounts"]:
        g.add_node(a["id"], username=a.get("username", a["id"]))
    weights = defaultdict(int)
    for i in data.get("interactions", []):
        if i["source"] in g and i["target"] in g and i["source"] != i["target"]:
            weights[(i["source"], i["target"], "follow" if i.get("type") == "follow" else "interaction")] += 1
    for (s, t, kind), w in weights.items():
        g.add_edge(s, t, key=kind, kind=kind, weight=1 if kind == "follow" else w)
    sharers = defaultdict(set)
    for p in data.get("posts", []):
        for u in extract_urls(str(p.get("text", ""))):
            if p["account_id"] in g:
                sharers[u].add(p["account_id"])
    shared = defaultdict(int)
    for members in sharers.values():
        if 2 <= len(members) <= MAX_SHARERS:
            for pair in combinations(sorted(members), 2):
                shared[pair] += 1
    for (s, t), w in shared.items():
        g.add_edge(s, t, key="shared_content", kind="shared_content", weight=w)
    return g


def undirected(g: nx.MultiDiGraph) -> nx.Graph:
    u = nx.Graph()
    u.add_nodes_from(g.nodes)
    for s, t, d in g.edges(data=True):
        w = u[s][t]["weight"] if u.has_edge(s, t) else 0
        u.add_edge(s, t, weight=w + d["weight"])
    return u


def graph_metrics(g: nx.MultiDiGraph) -> dict:
    u = undirected(g)
    if len(u) == 0:
        return {"nodes": {}, "communities": [], "unusual": [], "summary": {"nodes": 0, "edges": 0}}
    pagerank = nx.pagerank(u, weight="weight")
    clustering = nx.clustering(u)
    communities = nx.community.louvain_communities(u, weight="weight", seed=42) if u.number_of_edges() else [{n} for n in u]
    member = {n: i for i, c in enumerate(communities) for n in c}
    nodes = {n: {"degree": u.degree(n), "pagerank": pagerank[n], "clustering": clustering[n],
                 "community": member[n]} for n in u}
    groups, unusual = [], []
    for i, c in enumerate(communities):
        if len(c) < 3:
            continue
        sub = u.subgraph(c)
        density = nx.density(sub)
        internal = sub.number_of_edges()
        boundary = nx.cut_size(u, c)
        isolation = internal / (internal + boundary) if internal + boundary else 0
        groups.append({"id": i, "size": len(c), "density": round(density, 3), "isolation": round(isolation, 3),
                       "members": sorted(c)})
        if density >= 0.5 and len(c) >= 4:
            unusual.append({"type": "dense_cluster", "community": i, "detail": f"{len(c)} accounts, density {density:.2f}"})
    degrees = [d for _, d in u.degree()]
    mean = sum(degrees) / len(degrees)
    std = (sum((d - mean) ** 2 for d in degrees) / len(degrees)) ** 0.5
    for n, d in u.degree():
        if d > mean + 3 * std and d >= 10:
            unusual.append({"type": "hub", "account": n, "detail": f"degree {d} vs mean {mean:.1f}"})
    return {"nodes": nodes, "communities": sorted(groups, key=lambda x: -x["size"]), "unusual": unusual,
            "summary": {"nodes": len(u), "edges": g.number_of_edges(), "density": round(nx.density(u), 4),
                        "components": nx.number_connected_components(u)}}


def to_cytoscape(g, risk: dict, account=None, kinds=None, min_weight=1, limit=300, community=None, metrics=None):
    """Filtered subgraph in Cytoscape element format, highest-risk accounts first."""
    keep = set(g.nodes)
    if account:
        keep = {account} | set(g.successors(account)) | set(g.predecessors(account)) if account in g else set()
    if community is not None and metrics:
        keep = {n for n in keep if metrics[n]["community"] == community}
    order = sorted(keep, key=lambda n: (n != account, -risk.get(n, 0), str(n)))[:limit]
    keep = set(order)
    nodes = [{"data": {"id": n, "label": g.nodes[n]["username"], "risk": round(risk.get(n, 0), 3)}} for n in order]
    edges = [{"data": {"id": f"{s}|{t}|{d['kind']}", "source": s, "target": t, "kind": d["kind"], "weight": d["weight"]}}
             for s, t, d in g.edges(data=True)
             if s in keep and t in keep and d["weight"] >= min_weight and (not kinds or d["kind"] in kinds)]
    return {"nodes": nodes, "edges": edges, "truncated": len(order) == limit}
