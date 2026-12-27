"""Run the practice app on this machine: python3 serve.py exercise

The first argument names the backend module in this folder. --lose-every N carries out every
Nth transfer request but answers 504, as when a reply is lost. --read-delay S makes each
balance read take S seconds. The server listens on 127.0.0.1 only.
"""

import argparse
import importlib
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
FILES = {"/": ("page.html", "text/html"), "/client.js": ("broken_client.js", "text/javascript")}


def make_server(module_name: str, port: int, lose_every: int = 0, read_delay: float = 0.0,
                client: str = "broken_client.js") -> ThreadingHTTPServer:
    sys.path.insert(0, str(FOLDER))
    app = importlib.import_module(module_name)

    class DelayedStore(app.MemoryStore):
        def read(self, account_id):
            balance = super().read(account_id)
            time.sleep(read_delay)
            return balance

    ledger = app.Ledger(DelayedStore())
    for account_id in ("ana", "bo", "cy"):
        ledger.open_account(account_id, 100_00)
    count_lock = threading.Lock()
    posts = 0

    class Handler(BaseHTTPRequestHandler):
        def send(self, status: int, content_type: str, data: bytes) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def answer(self, body=None) -> tuple[int, dict]:
            try:
                return app.handle_request(ledger, self.command, self.path, body)
            except Exception as error:  # a crash becomes a 500, with the trace in the terminal
                self.log_error("%r", error)
                return 500, {"error": "internal error"}

        def do_GET(self) -> None:
            if self.path in FILES:
                name, content_type = FILES[self.path]
                name = client if self.path == "/client.js" else name
                self.send(200, content_type, (FOLDER / name).read_bytes())
                return
            status, reply = self.answer()
            self.send(status, "application/json", json.dumps(reply).encode())

        def do_POST(self) -> None:
            nonlocal posts
            raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            try:
                body = json.loads(raw)
            except ValueError:
                body = None
            status, reply = self.answer(body)
            with count_lock:
                posts += 1
                lost = lose_every > 0 and posts % lose_every == 0
            if lost:
                status, reply = 504, {"error": "the reply was lost"}
            self.send(status, "application/json", json.dumps(reply).encode())

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("module", help="exercise, broken_app or solution")
    parser.add_argument("--port", type=int, default=8058)
    parser.add_argument("--lose-every", type=int, default=0)
    parser.add_argument("--read-delay", type=float, default=0.0)
    options = parser.parse_args()
    server = make_server(options.module, options.port, options.lose_every, options.read_delay)
    print(f"open http://127.0.0.1:{options.port}/ and stop with Ctrl-C")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
