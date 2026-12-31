"""FastAPI entry point: uvicorn app.main:app"""
from urllib.parse import unquote

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware

from .api.context import Context
from .api.routes import ROUTES, dispatch

ctx = Context()
app = FastAPI(title="SocialGraph AI", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=ctx.settings.cors_origins.split(","),
                   allow_methods=["*"], allow_headers=["*"])


async def endpoint(request: Request):
    limit = ctx.settings.max_upload_mb * 1024 * 1024
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > limit:
            raise HTTPException(413, "request too large")
    status, headers, content = await run_in_threadpool(
        dispatch, ctx, request.method, unquote(request.url.path), dict(request.query_params),
        request.headers.get("authorization", ""), bytes(body))
    return Response(content, status_code=status, headers=headers)


# Static paths are registered before parameterised ones.
for method, path, handler, auth in sorted(ROUTES, key=lambda r: "{" in r[1]):
    app.add_api_route(path, endpoint, methods=[method], name=handler.__name__,
                      operation_id=f"{handler.__name__}", tags=[path.split("/")[2]],
                      openapi_extra={"security": [{"bearerAuth": []}]} if auth else None)
