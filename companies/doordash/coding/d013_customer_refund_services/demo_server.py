"""d013 live demo: the two services as real HTTP servers on two local ports.

Run `python3 demo_server.py` in this folder. It starts both services, sends one refund twice
over HTTP, waits for the result and prints it. The provider is a stub, so no money moves.
"""
from __future__ import annotations

import json
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable, Optional

from solution import (Payment, ProviderReply, RefundExecutionService, RefundPolicyService,
                      handle_http)

Route = Callable[[str, str, str, Any], tuple[int, Any]]


class StubProvider:
    """A payment processor that accepts everything once per key."""

    def __init__(self) -> None:
        self.settled: dict[str, ProviderReply] = {}

    def refund(self, key: str, payment_id: str, amount: int, currency: str) -> ProviderReply:
        return self.settled.setdefault(key, ProviderReply("SUCCEEDED", "stub-" + key))

    def lookup(self, key: str) -> Optional[ProviderReply]:
        return self.settled.get(key)


def serve(route: Route) -> tuple[ThreadingHTTPServer, str]:
    """Start one server on a free local port and return it with its base URL."""

    class Handler(BaseHTTPRequestHandler):
        def _reply(self) -> None:
            try:
                raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                # X-Caller stands in for an identity that real authentication would supply.
                code, body = route(self.headers.get("X-Caller", ""), self.command, self.path,
                                   json.loads(raw) if raw else None)
            except (ValueError, KeyError, TypeError, LookupError) as error:
                code, body = 400, {"error": str(error)}
            data = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        do_GET = do_POST = _reply

        def log_message(self, *args: object) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}"


def call(method: str, url: str, body: Any = None) -> Any:
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data, {"X-Caller": "demo-app"}, method=method)
    with urllib.request.urlopen(request, timeout=2) as response:
        return json.load(response)


def main() -> None:
    policy = RefundPolicyService()
    policy.register_payment(Payment("p_456", "o_123", "c_1", 2000, "USD", {"i_1": 500}))
    execution = RefundExecutionService(StubProvider())

    def policy_route(caller: str, method: str, path: str, body: Any) -> tuple[int, Any]:
        if (method, path) == ("POST", "/execution-events"):
            return 200, {"applied": policy.on_execution_event(body)}
        return handle_http(policy, caller, method, path, body)

    def execution_route(caller: str, method: str, path: str, body: Any) -> tuple[int, Any]:
        if (method, path) == ("POST", "/commands"):
            return 202, {"new": execution.on_command(body)}
        if (method, path) == ("POST", "/provider-callbacks"):
            return 200, {"applied": execution.on_callback(
                body["event_id"], body["refund_id"], body["status"], body.get("reference"))}
        return 404, {"error": "no such route"}

    policy_server, policy_url = serve(policy_route)
    execution_server, execution_url = serve(execution_route)
    stop = threading.Event()

    def worker(step: Callable[[], object]) -> None:
        while not stop.wait(0.05):
            try:
                step()
            except OSError:
                pass  # the other service is down, so the message waits for the next round

    def execution_step() -> None:
        execution.reconcile()
        execution.execute_due()
        execution.publish_pending(lambda m: call("POST", policy_url + "/execution-events", m))

    for step in (lambda: policy.publish_pending(
            lambda m: call("POST", execution_url + "/commands", m)), execution_step):
        threading.Thread(target=worker, args=(step,), daemon=True).start()

    body = {"order_id": "o_123", "payment_id": "p_456", "reason": "MISSING_ITEM",
            "items": [{"order_item_id": "i_1", "amount": 500}],
            "idempotency_key": "client-request-uuid"}
    first = call("POST", policy_url + "/refunds", body)
    second = call("POST", policy_url + "/refunds", body)
    print("same refund twice:", first["refund_id"], second["refund_id"])
    deadline = time.monotonic() + 5
    view = first
    while view["status"] != "SUCCEEDED" and time.monotonic() < deadline:
        time.sleep(0.05)
        view = call("GET", f"{policy_url}/refunds/{first['refund_id']}")
    print("status:", view["status"], "reference:", view["provider_ref"])
    print("balance:", policy.get_balance("p_456"))
    stop.set()
    policy_server.shutdown()
    execution_server.shutdown()


if __name__ == "__main__":
    main()
