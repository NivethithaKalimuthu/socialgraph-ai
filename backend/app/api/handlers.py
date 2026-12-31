"""Framework-independent request handlers. Each takes (ctx, req) and returns JSON data or a File."""
import json
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from ..core import security
from ..schemas import schemas
from ..services import analysis, datasets, reports, risk
from .context import ApiError, Context, now

ROOT = Path(__file__).resolve().parents[3]


@dataclass
class Request:
    params: dict = field(default_factory=dict)
    query: dict = field(default_factory=dict)
    body: bytes = b""
    user: dict | None = None

    def json(self, model):
        try:
            return model.model_validate_json(self.body or b"{}")
        except ValueError as exc:
            errors = getattr(exc, "errors", lambda: [])()
            raise ApiError(422, errors[0]["msg"] if errors else "invalid request body") from None

    def number(self, key, default, kind=int, low=0, high=10**9):
        try:
            return min(max(kind(self.query.get(key, default)), low), high)
        except ValueError:
            raise ApiError(422, f"{key} must be a number") from None


@dataclass
class File:
    content: bytes
    media_type: str
    filename: str


def _public(user):
    return {k: user[k] for k in ("id", "email", "name")}


def _session(ctx, user):
    return {"token": security.create_token(user["id"], ctx.settings.secret_key, ctx.settings.token_minutes), "user": _public(user)}


# ---- auth ----
def health(ctx: Context, req):
    return {"status": "ok", "database": "postgresql" if ctx.settings.database_url else "sqlite",
            "neo4j": ctx.neo4j is not None, "transformer": ctx.transformer is not None}


def register(ctx, req):
    body = req.json(schemas.Register)
    email = body.email.lower()
    if ctx.repo.find("users", email=email):
        raise ApiError(409, "email already registered")
    uid = ctx.repo.insert("users", {"email": email, "name": body.name, "created_at": now(),
                                    "password_hash": security.hash_password(body.password)})
    return _session(ctx, {"id": uid, "email": email, "name": body.name})


def login(ctx, req):
    body = req.json(schemas.Login)
    email = body.email.lower()
    ctx.throttle(email)
    rows = ctx.repo.find("users", email=email)
    if not rows or not security.verify_password(body.password, rows[0]["password_hash"]):
        ctx.failures[email].append(time.time())
        raise ApiError(401, "incorrect email or password")
    return _session(ctx, rows[0])


def me(ctx, req):
    return _public(req.user)


# ---- datasets and analysis ----
def list_datasets(ctx, req):
    return ctx.repo.find("datasets", owner_id=req.user["id"])


def _store(ctx, user, bundle, name, is_demo):
    row = {"owner_id": user["id"], "name": name, "is_demo": int(is_demo), "accounts": len(bundle["accounts"]),
           "posts": len(bundle.get("posts", [])), "interactions": len(bundle.get("interactions", [])), "created_at": now()}
    row_id = ctx.repo.insert("datasets", row)
    ctx.path("datasets", row_id).write_text(json.dumps(bundle), encoding="utf-8")
    ctx.forget_graph()
    return {"id": row_id, **row}


def upload_dataset(ctx, req):
    name = Path(req.query.get("name", "upload.json")).name[:100]
    try:
        bundle = datasets.parse_upload(req.body, name, ctx.settings.max_accounts)
    except ValueError as exc:
        raise ApiError(422, str(exc)) from None
    return _store(ctx, req.user, bundle, name, bundle.get("synthetic", False))


def demo_dataset(ctx, req):
    path = ROOT / "datasets/sample/demo_bundle.json"
    if not path.exists():
        raise ApiError(503, "demo data missing: run python scripts/generate_demo_data.py")
    return _store(ctx, req.user, json.loads(path.read_text(encoding="utf-8")), "Synthetic demo data", True)


def delete_dataset(ctx, req):
    row = ctx.owned("datasets", req.params["id"], req.user)
    for a in ctx.repo.find("analyses", dataset_id=row["id"], owner_id=req.user["id"]):
        ctx.repo.delete("alerts", analysis_id=a["id"])
        ctx.repo.delete("analyses", id=a["id"])
        ctx.path("analyses", a["id"]).unlink(missing_ok=True)
    ctx.repo.delete("datasets", id=row["id"])
    ctx.path("datasets", row["id"]).unlink(missing_ok=True)
    ctx.forget_graph()
    return {"deleted": row["id"]}


def _risk_config(ctx, user):
    rows = ctx.repo.find("settings", owner_id=user["id"])
    return rows[0]["value"] if rows else risk.DEFAULT_CONFIG


def analyze(ctx, req):
    ds = ctx.owned("datasets", req.params["id"], req.user)
    result = analysis.analyse(ctx.load("datasets", ds["id"]), ctx.engines, _risk_config(ctx, req.user))
    meta = {"owner_id": req.user["id"], "dataset_id": ds["id"], "dataset_name": ds["name"], "is_demo": ds["is_demo"],
            "summary": result["summary"], "created_at": now()}
    aid = ctx.repo.insert("analyses", meta)
    ctx.path("analyses", aid).write_text(json.dumps(result), encoding="utf-8")
    base = {"owner_id": req.user["id"], "analysis_id": aid, "status": "open", "is_demo": ds["is_demo"], "created_at": now()}
    for g in result["groups"]:
        if g["level"] != "low":
            ctx.repo.insert("alerts", {**base, "priority": g["priority"], "level": g["level"], "kind": "group",
                                       "target": str(g["id"]), "title": f"Coordinated pattern: {g['size']} accounts",
                                       "detail": "; ".join(g["explanation"][:3])})
    for a in [a for a in result["accounts"] if a["level"] in ("critical", "high")][:100]:
        ctx.repo.insert("alerts", {**base, "priority": a["priority"], "level": a["level"], "kind": "account",
                                   "target": a["id"], "title": f"{a['level'].title()} risk account {a['username']}",
                                   "detail": a["evidence"][0]})
    if ctx.neo4j:
        ctx.neo4j.sync(ds["id"], ctx.graph_for(ds["id"])[0])
    return {"id": aid, **meta}


def list_analyses(ctx, req):
    return ctx.repo.find("analyses", owner_id=req.user["id"])


def _analysis(ctx, req):
    row = ctx.owned("analyses", req.params["id"], req.user)
    return row, ctx.load("analyses", row["id"])


def _brief(a):
    keys = ("id", "username", "score", "level", "priority", "confidence", "group_id", "threat_types")
    return {**{k: a[k] for k in keys}, "behaviour_score": a["behaviour"]["score"], "components": a["components"]}


def dashboard(ctx, req):
    analyses = ctx.repo.find("analyses", owner_id=req.user["id"])
    wanted = req.query.get("analysis_id")
    if wanted:
        analyses = [a for a in analyses if str(a["id"]) == wanted]
    if not analyses:
        return {"analysis": None}
    row = analyses[0]
    result = ctx.load("analyses", row["id"])
    alerts = ctx.repo.find("alerts", owner_id=req.user["id"], analysis_id=row["id"])
    s = result["summary"]
    return {"analysis": row,
            "cards": {"accounts": s["accounts"], "suspicious": s["levels"]["critical"] + s["levels"]["high"],
                      "scam_messages": s["message_labels"].get("scam", 0),
                      "phishing_messages": s["message_labels"].get("phishing", 0),
                      "groups": s["groups"],
                      "high_alerts": sum(a["status"] == "open" and a["level"] in ("critical", "high") for a in alerts)},
            "risk_distribution": s["levels"], "message_labels": s["message_labels"], "timeline": result["timeline"],
            "top_accounts": [_brief(a) for a in result["accounts"][:10]],
            "alerts": sorted(alerts, key=lambda a: (a["priority"], -a["id"]))[:6],
            "evaluation": result["evaluation"]}


def accounts(ctx, req):
    _, result = _analysis(ctx, req)
    q, level = req.query.get("q", "").lower(), req.query.get("level", "")
    rows = [_brief(a) for a in result["accounts"]
            if (not q or q in a["id"].lower() or q in str(a["username"]).lower()) and (not level or a["level"] == level)]
    sort = req.query.get("sort", "score")
    if sort not in ("score", "username", "confidence", "behaviour_score"):
        raise ApiError(422, "unsupported sort column")
    rows.sort(key=lambda r: r[sort], reverse=req.query.get("order", "desc") == "desc")
    size, page = req.number("size", 25, low=1, high=200), req.number("page", 1, low=1)
    return {"total": len(rows), "page": page, "size": size, "items": rows[(page - 1) * size: page * size]}


def account_detail(ctx, req):
    row, result = _analysis(ctx, req)
    found = next((a for a in result["accounts"] if a["id"] == req.params["account"]), None)
    if not found:
        raise ApiError(404, "account not found")
    return {**found, "is_demo": row["is_demo"]}


def groups(ctx, req):
    _, result = _analysis(ctx, req)
    names = {a["id"]: a["username"] for a in result["accounts"]}
    return {"groups": [{**g, "usernames": [names[m] for m in g["members"]]} for g in result["groups"]],
            "summary": result["summary"], "evaluation": result["evaluation"]}


def graph(ctx, req):
    row, result = _analysis(ctx, req)
    g, metrics = ctx.graph_for(row["dataset_id"])
    scores = {a["id"]: a["score"] for a in result["accounts"]}
    kinds = [k for k in req.query.get("kinds", "").split(",") if k] or None
    from ..graph_engine.builder import to_cytoscape

    group = req.query.get("group")
    if group:
        found = next((x for x in result["groups"] if str(x["id"]) == group), None)
        g = g.subgraph(found["members"] if found else [])
    community = req.number("community", 0) if req.query.get("community") else None
    out = to_cytoscape(g, scores, req.query.get("account") or None, kinds, req.number("min_weight", 1, low=1),
                       req.number("limit", 150, low=10, high=600), community, metrics["nodes"])
    return {**out, "analysis": result["graph"]}


def hunt(ctx, req):
    """Threat hunting: combine filters across behaviour, content and coordination."""
    _, result = _analysis(ctx, req)
    keyword, label = req.query.get("keyword", "").lower(), req.query.get("label", "")
    min_score = req.number("min_score", 0, float, 0, 1)
    min_dup = req.number("min_duplicate", 0, float, 0, 1)
    grouped = req.query.get("grouped") == "true"
    data = ctx.load("datasets", ctx.owned("analyses", req.params["id"], req.user)["dataset_id"])
    texts = {}
    for p in data.get("posts", []):
        texts.setdefault(p["account_id"], []).append(p["text"])
    from ..ml_engine.features import extract_features

    dup = extract_features(data)["duplicate_content_ratio"].fillna(0).to_dict()
    hits = []
    for a in result["accounts"]:
        matched = [t for t in texts.get(a["id"], []) if keyword and keyword in t.lower()]
        if (a["score"] < min_score or dup.get(a["id"], 0) < min_dup or (grouped and not a["group_id"])
                or (label and label not in a["threat_types"]) or (keyword and not matched)):
            continue
        hits.append({**_brief(a), "duplicate_ratio": round(dup.get(a["id"], 0), 3), "matches": matched[:3]})
    return {"total": len(hits), "items": hits[:200]}


def report(ctx, req):
    row, result = _analysis(ctx, req)
    fmt = req.query.get("format", "pdf")
    makers = {"pdf": (lambda: reports.to_pdf(result, row), "application/pdf"),
              "csv": (lambda: reports.to_csv(result), "text/csv"),
              "json": (lambda: reports.to_json(result, row), "application/json")}
    if fmt not in makers:
        raise ApiError(422, "format must be pdf, csv or json")
    make, media = makers[fmt]
    prefix = "DEMO-" if row["is_demo"] else ""
    return File(make(), media, f"{prefix}threat-report-{row['id']}.{fmt}")


# ---- messages, alerts, models, settings ----
def analyze_message(ctx, req):
    body = req.json(schemas.MessageIn)
    result = ctx.engines.text.predict(body.text)
    result["model"] = "tfidf-logistic-regression"
    if ctx.transformer:
        result["transformer"] = ctx.transformer.predict(body.text)
    same = sum(m["text"] == body.text for m in ctx.repo.find("messages", owner_id=req.user["id"], limit=500))
    result["times_seen_before"] = same
    ctx.repo.insert("messages", {"owner_id": req.user["id"], "text": body.text, "label": result["label"],
                                 "confidence": result["confidence"], "result": result, "created_at": now()})
    return result


def message_history(ctx, req):
    return ctx.repo.find("messages", owner_id=req.user["id"], limit=50)


def alerts(ctx, req):
    rows = ctx.repo.find("alerts", owner_id=req.user["id"])
    for key in ("status", "priority", "kind"):
        if req.query.get(key):
            rows = [r for r in rows if r[key] == req.query[key]]
    return sorted(rows, key=lambda a: (a["priority"], -a["id"]))


def update_alert(ctx, req):
    row = ctx.owned("alerts", req.params["id"], req.user)
    status = req.json(schemas.AlertUpdate).status
    ctx.repo.update("alerts", row["id"], {"status": status})
    return {**row, "status": status}


def models(ctx, req):
    reports_ = {}
    for path in sorted(ctx.settings.model_dir.glob("*_metrics.json")):
        reports_[path.stem.replace("_metrics", "")] = json.loads(path.read_text(encoding="utf-8"))
    logged = ctx.repo.find("messages", owner_id=req.user["id"], limit=1000)
    return {"reports": reports_, "monitoring": {
        "predictions": len(logged),
        "uncertain_rate": round(sum(m["label"] == "uncertain" for m in logged) / len(logged), 3) if logged else None,
        "mean_confidence": round(sum(m["confidence"] for m in logged) / len(logged), 3) if logged else None,
        "labels": dict(Counter(m["label"] for m in logged))}}


def get_settings(ctx, req):
    return {"risk": _risk_config(ctx, req.user), "default": risk.DEFAULT_CONFIG, "system": health(ctx, req)}


def put_settings(ctx, req):
    value = req.json(schemas.RiskSettings).model_dump()
    rows = ctx.repo.find("settings", owner_id=req.user["id"])
    if rows:
        ctx.repo.update("settings", rows[0]["id"], {"value": value})
    else:
        ctx.repo.insert("settings", {"owner_id": req.user["id"], "value": value})
    return {"risk": value}
