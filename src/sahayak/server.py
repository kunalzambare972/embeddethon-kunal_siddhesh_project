"""Run the original web UI and the extension's JSON endpoint."""

import json
import os
from pathlib import Path
import re
import sys

from flask import Flask, Response, request
from waitress import create_server

# Direct execution from sahayak/ only adds that directory to the import path.
if __name__ == "__main__" and not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from src.sahayak.common import ROOT
from src.sahayak.search import Search

REGION = re.compile(r"(?:[A-Z]{2}(?:/[A-Za-z]+)?|/Village)?")


def js_length(text):
    return len(text.encode("utf-16-le", errors="surrogatepass")) // 2


def create_app(engine=None):
    engine = engine or Search()
    app = Flask(__name__, static_folder=None)
    app.json.ensure_ascii = False

    @app.before_request
    def allow_routes():
        # Flask enables HEAD and OPTIONS by default. Keep the original JSON-only policy.
        if request.query_string or (request.method, request.path) not in {
            ("GET", "/"), ("GET", "/widget.js"), ("POST", "/api/search")
        }:
            return {"error": "Not found"}, 404

    @app.get("/")
    def index():
        return Response((ROOT / "public/index.html").read_bytes(), mimetype="text/html")

    @app.get("/widget.js")
    def widget():
        return Response((ROOT / "extension/widget.js").read_bytes(), mimetype="text/javascript")

    @app.post("/api/search")
    def search():
        if not (request.content_type or "").startswith("application/json"):
            return {"error": "Not found"}, 404
        try:
            raw = request.stream.read(6001).decode("utf-8", errors="replace")
            if js_length(raw) > 2000:
                return {"error": "Too large"}, 413
            body = json.loads(raw)
            if body is None:
                raise ValueError("Missing body")
            if not isinstance(body, dict):
                body = {}
            question, region = body.get("q"), body.get("region")
            if not isinstance(region, str) or not REGION.fullmatch(region):
                region = ""
            if not isinstance(question, str) or not question.strip() or js_length(question) > 300:
                return {"error": "Type a question (up to 300 characters)"}, 400
            result = engine.search(question.strip(), region)
            return {key: value for key, value in result.items() if key != "ranked"}
        except Exception as exc:
            app.logger.error("Search failed (%s)", type(exc).__name__)
            return {"error": "Search failed. Please try again."}, 500

    return app


if __name__ == "__main__":
    app = create_app()
    port = int(os.getenv("PORT") or 3000)
    host = os.getenv("HOST") or "127.0.0.1"
    try:
        server = create_server(app, host=host, port=port, threads=2, max_request_body_size=8192)
    except OSError as exc:
        raise SystemExit(f"Cannot listen on {host}:{port}. Check HOST and PORT, "
                         f"or stop the other server using this port. {exc}") from exc
    print(f"Open http://localhost:{port}", flush=True)
    server.run()
