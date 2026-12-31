"""One route table used by both the FastAPI app and the standard-library dev server."""
import json
import logging
import re

from ..core import security
from . import handlers as h
from .context import ApiError

A = "/api/analyses/{id}"
ROUTES = [  # method, path, handler, requires authentication
    ("GET", "/api/health", h.health, False),
    ("POST", "/api/auth/register", h.register, False),
    ("POST", "/api/auth/login", h.login, False),
    ("GET", "/api/auth/me", h.me, True),
    ("GET", "/api/datasets", h.list_datasets, True),
    ("POST", "/api/datasets", h.upload_dataset, True),
    ("POST", "/api/datasets/demo", h.demo_dataset, True),
    ("DELETE", "/api/datasets/{id}", h.delete_dataset, True),
    ("POST", "/api/datasets/{id}/analyze", h.analyze, True),
    ("GET", "/api/dashboard", h.dashboard, True),
    ("GET", "/api/analyses", h.list_analyses, True),
    ("GET", A + "/accounts", h.accounts, True),
    ("GET", A + "/accounts/{account}", h.account_detail, True),
    ("GET", A + "/groups", h.groups, True),
    ("GET", A + "/graph", h.graph, True),
    ("GET", A + "/hunt", h.hunt, True),
    ("GET", A + "/report", h.report, True),
    ("POST", "/api/messages/analyze", h.analyze_message, True),
    ("GET", "/api/messages/history", h.message_history, True),
    ("GET", "/api/alerts", h.alerts, True),
    ("PATCH", "/api/alerts/{id}", h.update_alert, True),
    ("GET", "/api/models", h.models, True),
    ("GET", "/api/settings", h.get_settings, True),
    ("PUT", "/api/settings", h.put_settings, True),
]
PATTERNS = [(m, re.compile("^" + re.sub(r"{(\w+)}", r"(?P<\1>[^/]+)", p) + "$"), fn, auth) for m, p, fn, auth in ROUTES]


def dispatch(ctx, method, path, query, authorization, body: bytes):
    """Return (status, headers, bytes)."""
    try:
        for verb, pattern, handler, needs_auth in PATTERNS:
            match = pattern.match(path)
            if not match or verb != method:
                continue
            if len(body) > ctx.settings.max_upload_mb * 1024 * 1024:
                raise ApiError(413, "request too large")
            params = match.groupdict()
            if "id" in params and not re.fullmatch(r"\d{1,12}", params["id"]):
                raise ApiError(404, "not found")
            user = None
            if needs_auth:
                token = authorization.removeprefix("Bearer ").strip()
                uid = security.decode_token(token, ctx.settings.secret_key) if token else None
                rows = ctx.repo.find("users", id=uid) if uid else []
                if not rows:
                    raise ApiError(401, "authentication required")
                user = rows[0]
            out = handler(ctx, h.Request(params, query, body, user))
            if isinstance(out, h.File):
                return 200, {"Content-Type": out.media_type,
                             "Content-Disposition": f'attachment; filename="{out.filename}"'}, out.content
            return 200, {"Content-Type": "application/json"}, json.dumps(out, allow_nan=False).encode()
        raise ApiError(404, "not found")
    except ApiError as exc:
        return exc.status, {"Content-Type": "application/json"}, json.dumps({"detail": exc.message}).encode()
    except Exception:
        logging.exception("unhandled error on %s %s", method, path)
        return 500, {"Content-Type": "application/json"}, b'{"detail":"internal server error"}'
