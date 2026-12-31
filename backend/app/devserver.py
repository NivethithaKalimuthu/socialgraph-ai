"""Dependency-light local server (standard library). Same handlers as the FastAPI app.

For local development only:  python -m app.devserver
"""
import mimetypes
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlsplit

from .api.context import Context
from .api.routes import dispatch

DIST = Path(os.getenv("STATIC_DIR", Path(__file__).resolve().parents[2] / "frontend/dist")).resolve()


def make_handler(ctx):
    class Handler(BaseHTTPRequestHandler):
        def serve(self):
            url = urlsplit(self.path)
            path = unquote(url.path)
            if not path.startswith("/api/"):
                return self.static(path)
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = -1
            if not 0 <= length <= ctx.settings.max_upload_mb * 1024 * 1024:
                self.close_connection = True
                return self.reply(413, {"Content-Type": "application/json"}, b'{"detail":"request too large"}')
            self.reply(*dispatch(ctx, self.command, path, dict(parse_qsl(url.query)),
                                 self.headers.get("Authorization", ""), self.rfile.read(length)))

        def static(self, path):
            target = (DIST / path.lstrip("/")).resolve()
            if not target.is_relative_to(DIST) or not target.is_file():
                target = DIST / "index.html"  # client-side routing
            if not target.is_file():
                return self.reply(404, {}, b"Frontend not built. See README.")
            self.reply(200, {"Content-Type": mimetypes.guess_type(target.name)[0] or "application/octet-stream"}, target.read_bytes())

        def reply(self, status, headers, content):
            self.send_response(status)
            for key, value in {**headers, "Content-Length": str(len(content)), "X-Content-Type-Options": "nosniff"}.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(content)

        do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = serve

        def log_message(self, fmt, *args):
            pass

    return Handler


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    print(f"SocialGraph AI dev server on http://127.0.0.1:{port}")
    ThreadingHTTPServer((os.getenv("HOST", "127.0.0.1"), port), make_handler(Context())).serve_forever()
