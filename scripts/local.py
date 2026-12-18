"""Single-origin operator dashboard and scheduler. Never forward this port publicly."""

import json
import logging
import mimetypes
import secrets
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from functions import api, pipeline, storage
from scripts import local_db, seed

HOST = "127.0.0.1"
PORT = 8371
ORIGIN = f"http://{HOST}:{PORT}"
LOCAL_ORIGINS = {ORIGIN, f"http://localhost:{PORT}"}
DEV_ORIGINS = {"http://127.0.0.1:3000", "http://localhost:3000"}
ROOT = Path("web/out").resolve()
log = logging.getLogger(__name__)


def refresh_loop():
    while True:
        try:
            pipeline.scheduled({}, None)
        except Exception as e:
            log.warning(
                "Weather refresh error (%s). Cached data retained.", type(e).__name__
            )
        time.sleep(10800)


def run_replay(body):
    opts = json.loads(body)
    if not isinstance(opts, dict):
        raise ValueError()
    send = opts.pop("send_to_telegram", False)
    if not isinstance(send, bool) or not isinstance(opts.get("simulate", False), bool):
        raise ValueError("Use boolean flags")
    if send and not Path(".local/test-chat-id").exists():
        return api.respond({"error": "Pair your test chat first."}, 403)
    body = json.dumps(opts)
    result = api.handler(dict(routeKey="POST /replay/run", body=body), None)
    if result["statusCode"] == 200 and (send or opts.get("simulate") is True):
        data = json.loads(result["body"])
        if data["eligible"]:
            if send:
                keys = ("message_en", "message_local", "sources")
                when = pipeline.now()
                bucket = when.replace(second=(when.second // 10) * 10, microsecond=0)
                data["delivery"] = pipeline.deliver(
                    {"farm_id": "demo#ooty"},
                    data["report"],
                    {k: data[k] for k in keys},
                    replay=bucket.isoformat(),
                )
                return api.respond(data)
            data["delivery"] = "simulated"
            r = data["report"]
            row = dict(
                farm_id="demo#ooty",
                night_key=r["night_date"]
                + "#"
                + r["level"]
                + "#"
                + pipeline.now().isoformat()
                + "#"
                + secrets.token_hex(4),
                level=r["level"],
                score=r["score"],
                delivery_status="simulated",
                sent_at=pipeline.now().isoformat(),
                message_en=data["message_en"],
                message_local=data["message_local"],
                sources=data["sources"],
            )
            storage.table("ALERTS").put_item(Item=storage.db(row))
            return api.respond(data)
    return result


class DashboardServer(ThreadingHTTPServer):
    # Chromium can request many JS chunks and fonts before the first paint.
    request_queue_size = 128


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 15

    def log_message(self, *args):
        pass

    def send(self, data, status=200, mime="application/json; charset=utf-8"):
        raw = data if isinstance(data, bytes) else data.encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        self.dispatch("GET")

    def do_POST(self):
        self.close_connection = True
        self.dispatch("POST")

    def dispatch(self, method):
        if self.headers.get("Host") not in (f"{HOST}:{PORT}", f"localhost:{PORT}"):
            return self.send("{}", 403)
        path = urlsplit(self.path).path
        try:
            if method == "POST":
                if (
                    self.headers.get("Origin", ORIGIN)
                    not in LOCAL_ORIGINS | DEV_ORIGINS
                    or self.headers.get_content_type() != "application/json"
                ):
                    return self.send("{}", 403)
                size = int(self.headers.get("Content-Length", 0))
                if not 0 < size <= 4096:
                    return self.send("{}", 400)
                body = self.rfile.read(size).decode()
                payload = json.loads(body)
                if not isinstance(payload, dict):
                    return self.send("{}", 400)
                if (
                    payload.get("send_to_telegram")
                    and self.headers.get("Origin") not in LOCAL_ORIGINS
                ):
                    return self.send("{}", 403)
                if path == "/replay/run":
                    result = run_replay(body)
                else:
                    return self.send("{}", 404)
            elif path == "/health":
                result = api.respond(
                    {
                        "status": "ok",
                        "mode": "local",
                        "paired": all(
                            Path(".local", key).exists()
                            for key in ("token", "test-chat-id")
                        ),
                        "database": "DynamoDB Local",
                        "agent": "Strands direct tools",
                    }
                )
            elif path in ("/farms", "/replay"):
                result = api.handler(dict(routeKey="GET " + path), None)
            elif path.startswith("/farms/"):
                result = api.handler(
                    dict(routeKey="GET /farms/{id}", pathParameters={"id": path[7:]}),
                    None,
                )
            else:
                file = (ROOT / (path.lstrip("/") or "index.html")).resolve()
                if not file.is_relative_to(ROOT) or not file.is_file():
                    return self.send("{}", 404)
                return self.send(
                    file.read_bytes(),
                    200,
                    mimetypes.guess_type(file.name)[0] or "application/octet-stream",
                )
            self.send(result["body"], result["statusCode"])
        except ConnectionError:
            self.close_connection = True
        except (ValueError, KeyError):
            self.send('{"error":"Invalid request"}', 400)
        except Exception as e:
            log.warning("Local request failed: %s", type(e).__name__)
            self.send('{"error":"Local service unavailable"}', 503)


def main():
    logging.basicConfig(level=logging.WARNING)
    with DashboardServer((HOST, PORT), Handler) as http:
        db = local_db.launch()
        try:
            seed.seed(refresh=False)
            threading.Thread(target=refresh_loop, daemon=True).start()
            print("Dashboard", ORIGIN, flush=True)
            if "--open" in sys.argv:
                import webbrowser

                webbrowser.open(ORIGIN)
            http.serve_forever()
        finally:
            db.terminate()
            db.wait(timeout=12)


if __name__ == "__main__":
    main()
