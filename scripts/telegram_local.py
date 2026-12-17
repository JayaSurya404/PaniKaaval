"""Forward only authenticated Telegram webhooks, never the dashboard or database."""

import os
import re
import secrets
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from functions import bot
from scripts.local_db import configure


class Webhook(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        if self.path != "/telegram/webhook":
            return self.send_error(404)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size < 65536:
                return self.send_error(400)
            result = bot.handler(
                dict(
                    headers={k.lower(): v for k, v in self.headers.items()},
                    body=self.rfile.read(size).decode(),
                ),
                None,
            )
            self.send_response(result["statusCode"])
            self.end_headers()
        except Exception:
            self.send_error(500)


def main():
    configure()
    if not Path(".local/token").exists():
        raise SystemExit("Run make connect-bot first.")
    name = bot.request("getMe")["username"]
    secret = secrets.token_urlsafe(32)
    Path(".local/webhook-secret").write_text(secret)
    with HTTPServer(("127.0.0.1", 8372), Webhook) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        exe = (
            ".local/ngrok/ngrok.exe"
            if Path(".local/ngrok/ngrok.exe").is_file()
            else ("ngrok.exe" if os.name == "nt" else "ngrok")
        )
        proc = subprocess.Popen(
            [exe, "http", "http://127.0.0.1:8372", "--inspect=false", "--log=stdout"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf8",
            errors="replace",
        )
        connected = False
        try:
            for line in proc.stdout:
                url = re.search(
                    r"url=(https://[a-zA-Z0-9.-]+\.ngrok-free\.(?:app|dev))\b", line
                )
                error = re.search(r"ERR_NGROK_\d+", line)
                if error:
                    print(error.group(), flush=True)
                if not connected and url:
                    bot.request(
                        "setWebhook",
                        url=url.group(1) + "/telegram/webhook",
                        secret_token=secret,
                        allowed_updates=["message", "callback_query"],
                        max_connections=1,
                    )
                    connected = True
                    print("Webhook registered for @" + name, flush=True)
                    if not Path(".local/test-chat-id").exists():
                        pair = secrets.token_urlsafe(20)
                        Path(".local/pair").write_text(pair)
                        print(
                            "Tap Start at https://t.me/" + name + "?start=" + pair,
                            flush=True,
                        )
            if not connected:
                raise SystemExit(
                    "Free ngrok tunnel unavailable. Check the locally configured agent."
                )
        finally:
            server.shutdown()
            proc.terminate()
            if connected:
                bot.request("deleteWebhook")


if __name__ == "__main__":
    main()
