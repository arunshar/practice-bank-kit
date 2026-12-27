"""d003: a small workflow engine that turns a late delivery into a refund.

The file has five parts:
  1. the parser: text -> Workflow, with every structural check done before any run
  2. the mocks: a refund ledger and a notifier, both safe to call twice with one key
  3. the engine: walk the nodes, call one handler per node, follow the outcome's edge
  4. the variants: an ordered rule list and an order-problem claim resolver
  5. the live version: three HTTP services on separate local ports

Run `python3 solution.py demo` to see the three services talk to each other.
"""
from __future__ import annotations

import argparse
import json
import re
import threading
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer
from typing import Any, Callable, Iterable, Mapping, Sequence

# The workflow that the source supplies, written in this bank's text format.
SOURCE_WORKFLOW = """
node start  start                     -> next:late
node late   late_over minutes=0       -> yes:refund no:end
node refund issue_refund percent=100  -> done:end
node end    end
"""

# A bank-made workflow with a full refund, a partial refund and a message.
TIERED_WORKFLOW = """
# More than 30 minutes late pays everything back. Any smaller delay pays half.
node start   start                    -> next:late
node late    late_over minutes=0      -> yes:very no:end
node very    late_over minutes=30     -> yes:full no:half
node full    issue_refund percent=100 -> done:tell
node half    issue_refund percent=50  -> done:tell
node tell    notify                   -> done:end
node end     end
"""

_NAME = re.compile(r"[A-Za-z0-9_-]+")
_NUMBER = re.compile(r"[0-9]{1,9}")  # ASCII digits only, and a sane length


class WorkflowError(ValueError):
    """The workflow text or its use of actions is not valid."""


class RefundRejected(ValueError):
    """The refund service refused a request, and a retry will not help."""


# ---------------------------------------------------------------- data types


@dataclass(frozen=True)
class Order:
    """A delivered order. Times are whole minutes on one shared clock. Money is in cents."""

    order_id: str
    paid_cents: int
    promised_minute: int
    delivered_minute: int

    def __post_init__(self) -> None:
        if not isinstance(self.order_id, str) or not _NAME.fullmatch(self.order_id):
            raise ValueError("order_id must use ASCII letters, digits, _ or -")
        for name in ("paid_cents", "promised_minute", "delivered_minute"):
            if type(getattr(self, name)) is not int:  # this also refuses True and 1.5
                raise ValueError(f"{name} must be an int")
        if self.paid_cents < 0:
            raise ValueError("paid_cents must not be negative")


@dataclass(frozen=True)
class Node:
    """One step: its id, its action, the action's settings, and outcome -> next node id."""

    node_id: str
    action: str
    params: Mapping[str, int]
    edges: Mapping[str, str]


@dataclass(frozen=True)
class Workflow:
    """A checked workflow: the start node's id and every node by id."""

    start: str
    nodes: Mapping[str, Node]


@dataclass(frozen=True)
class Refund:
    """One refund that the refund service accepted."""

    refund_id: str
    key: str
    order_id: str
    amount_cents: int


@dataclass(frozen=True)
class RunResult:
    """What one run did. status is "completed" or "failed"."""

    order_id: str
    status: str
    path: tuple[str, ...]
    refund_cents: int
    error: str | None = None


# ------------------------------------------------------------- 1. the parser


def parse_workflow(text: str) -> Workflow:
    """Return the Workflow that the text describes. Raise WorkflowError when it is not valid."""
    nodes: dict[str, Node] = {}
    for number, raw in enumerate(text.split("\n"), start=1):
        tokens = raw.split("#", 1)[0].split()
        if not tokens:
            continue
        node = _parse_line(tokens, number)
        if node.node_id in nodes:
            raise WorkflowError(f"line {number}: node {node.node_id!r} is defined twice")
        nodes[node.node_id] = node
    return _check_shape(nodes)


def _parse_line(tokens: Sequence[str], number: int) -> Node:
    """Read `node ID ACTION [name=number ...] [-> outcome:target ...]`."""
    if len(tokens) < 3 or tokens[0] != "node":
        raise WorkflowError(f"line {number}: expected `node ID ACTION ...`")
    node_id, action = tokens[1], tokens[2]
    for name in (node_id, action):
        if not _NAME.fullmatch(name):
            raise WorkflowError(f"line {number}: {name!r} is not a valid name")
    rest = list(tokens[3:])
    if "->" in rest:
        cut = rest.index("->")
        settings, links = rest[:cut], rest[cut + 1:]
        if not links:
            raise WorkflowError(f"line {number}: `->` needs at least one outcome:target")
    else:
        settings, links = rest, []
    params: dict[str, int] = {}
    for name, value in _pairs(settings, "=", number):
        if not _NUMBER.fullmatch(value):
            raise WorkflowError(f"line {number}: {name} needs a whole number, not {value!r}")
        params[name] = int(value)
    return Node(node_id, action, params, dict(_pairs(links, ":", number)))


def _pairs(tokens: Iterable[str], mark: str, number: int) -> list[tuple[str, str]]:
    """Split `left<mark>right` tokens and refuse bad names and repeated left sides."""
    pairs: list[tuple[str, str]] = []
    seen: set[str] = set()
    for token in tokens:
        left, found, right = token.partition(mark)
        if not found or not _NAME.fullmatch(left) or not _NAME.fullmatch(right):
            raise WorkflowError(f"line {number}: cannot read {token!r}")
        if left in seen:
            raise WorkflowError(f"line {number}: {left!r} appears twice")
        seen.add(left)
        pairs.append((left, right))
    return pairs


def _check_shape(nodes: dict[str, Node]) -> Workflow:
    """Check start, ends, targets, cycles and reachability, so that every run must finish."""
    starts = [n.node_id for n in nodes.values() if n.action == "start"]
    if len(starts) != 1:
        raise WorkflowError(f"expected exactly one start node, found {len(starts)}")
    for node in nodes.values():
        if (node.action == "end") == bool(node.edges):
            raise WorkflowError(f"node {node.node_id!r}: only an end node has no outgoing edge")
        for target in node.edges.values():
            if target not in nodes:
                raise WorkflowError(f"node {node.node_id!r} points to unknown node {target!r}")

    # Depth-first search with an explicit stack, because a long chain would pass
    # Python's recursion limit. An edge back to an open node closes a cycle.
    is_open = {starts[0]: True}
    stack = [(starts[0], iter(nodes[starts[0]].edges.values()))]
    while stack:
        node_id, targets = stack[-1]
        target = next(targets, None)
        if target is None:
            is_open[node_id] = False
            stack.pop()
        elif target not in is_open:
            is_open[target] = True
            stack.append((target, iter(nodes[target].edges.values())))
        elif is_open[target]:
            raise WorkflowError(f"cycle through node {target!r}")
    unreached = sorted(set(nodes) - set(is_open))
    if unreached:
        raise WorkflowError(f"nodes cannot be reached from start: {', '.join(unreached)}")
    return Workflow(starts[0], nodes)


# -------------------------------------------------------------- 2. the mocks


class MockRefundApi:
    """An in-memory refund service. No real money moves."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._by_key: dict[str, tuple[Refund, int]] = {}
        self._total: dict[str, int] = {}

    def issue(self, key: str, order_id: str, amount_cents: int, limit_cents: int) -> Refund:
        """Return the Refund for this key. A repeated key with the same request returns the first Refund.

        Raise RefundRejected when a key returns with a different request, when the amount is
        not positive, or when the order's refunds would pass limit_cents.
        """
        for name, value in (("key", key), ("order_id", order_id)):
            if not isinstance(value, str) or not value:
                raise RefundRejected(f"{name} must be a non-empty string")
        for name, value in (("amount_cents", amount_cents), ("limit_cents", limit_cents)):
            if type(value) is not int:
                raise RefundRejected(f"{name} must be an int")
        if amount_cents <= 0:
            raise RefundRejected("amount_cents must be positive")
        with self._lock:  # the key check, the limit check and the write are one step
            if key in self._by_key:
                first, first_limit = self._by_key[key]
                if (first.order_id, first.amount_cents, first_limit) != (order_id, amount_cents, limit_cents):
                    raise RefundRejected(f"key {key!r} was already used for a different request")
                return first
            total = self._total.get(order_id, 0) + amount_cents
            if total > limit_cents:
                raise RefundRejected(f"refunds of {total} cents would pass the limit of {limit_cents}")
            refund = Refund(f"r{len(self._by_key) + 1}", key, order_id, amount_cents)
            self._by_key[key] = (refund, limit_cents)
            self._total[order_id] = total
            return refund

    def refunds_for(self, order_id: str) -> list[Refund]:
        """Return the accepted refunds of one order, oldest first."""
        with self._lock:
            return [r for r, _ in self._by_key.values() if r.order_id == order_id]


class MockNotifier:
    """Keeps the messages that a customer would receive."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._by_key: dict[str, str] = {}

    def send(self, key: str, message: str) -> None:
        """Keep the message, unless a message with this key was already sent."""
        with self._lock:
            self._by_key.setdefault(key, message)

    def messages(self) -> list[str]:
        """Return the sent messages, oldest first."""
        with self._lock:
            return list(self._by_key.values())


# ------------------------------------------------------------- 3. the engine


@dataclass
class StepContext:
    """What a handler may read and change during one run."""

    order: Order
    refund_api: Any
    notifier: Any
    node_id: str = ""
    refund_cents: int = 0


@dataclass(frozen=True)
class Action:
    """A handler plus its contract: the outcomes it may return and the range of each setting."""

    run: Callable[[StepContext, Mapping[str, int]], str]
    outcomes: tuple[str, ...]
    param_ranges: Mapping[str, tuple[int, int]] = field(default_factory=dict)


def percent_of(cents: int, percent: int) -> int:
    """Return percent of cents, rounded to the nearest cent, with half a cent rounded up."""
    return (cents * percent + 50) // 100


def _step_key(ctx: StepContext) -> str:
    """Return the text that names this step of this order. It is the same on every retry."""
    return f"{ctx.order.order_id}:{ctx.node_id}"


def _start(ctx: StepContext, params: Mapping[str, int]) -> str:
    return "next"


def _late_over(ctx: StepContext, params: Mapping[str, int]) -> str:
    late_by = ctx.order.delivered_minute - ctx.order.promised_minute
    return "yes" if late_by > params["minutes"] else "no"


def _issue_refund(ctx: StepContext, params: Mapping[str, int]) -> str:
    paid = ctx.order.paid_cents
    amount = percent_of(paid, params["percent"])
    if amount > 0:  # a free order has nothing to pay back
        ctx.refund_api.issue(_step_key(ctx), ctx.order.order_id, amount, paid)
        ctx.refund_cents += amount
    return "done"


def _notify(ctx: StepContext, params: Mapping[str, int]) -> str:
    ctx.notifier.send(_step_key(ctx), f"Order {ctx.order.order_id}: refund of {ctx.refund_cents} cents")
    return "done"


_BUILT_IN: Mapping[str, Action] = {
    "start": Action(_start, ("next",)),
    "late_over": Action(_late_over, ("yes", "no"), {"minutes": (0, 999_999_999)}),
    "issue_refund": Action(_issue_refund, ("done",), {"percent": (1, 100)}),
    "notify": Action(_notify, ("done",)),
}


class WorkflowEngine:
    """Runs orders through one workflow.

    extra_actions adds handlers by name. Raise WorkflowError when a node uses an unknown
    action, a wrong setting, or edges that differ from the action's outcomes.
    """

    def __init__(self, workflow: Workflow, refund_api: Any, notifier: Any,
                 extra_actions: Mapping[str, Action] | None = None) -> None:
        self._workflow = workflow
        self._refund_api = refund_api
        self._notifier = notifier
        self._actions = {**_BUILT_IN, **(extra_actions or {})}
        for node in workflow.nodes.values():
            self._check_node(node)

    def _check_node(self, node: Node) -> None:
        """Compare one node with its action's contract, before any money can move."""
        where = f"node {node.node_id!r}"
        if node.action == "end":
            if node.params:
                raise WorkflowError(f"{where}: end takes no settings")
            return
        action = self._actions.get(node.action)
        if action is None:
            raise WorkflowError(f"{where}: unknown action {node.action!r}")
        if set(node.edges) != set(action.outcomes):
            raise WorkflowError(f"{where}: edges must be exactly {', '.join(action.outcomes)}")
        if set(node.params) != set(action.param_ranges):
            raise WorkflowError(f"{where}: settings must be exactly {sorted(action.param_ranges)}")
        for name, (low, high) in action.param_ranges.items():
            if not low <= node.params[name] <= high:
                raise WorkflowError(f"{where}: {name} must be from {low} to {high}")

    def run(self, order: Order) -> RunResult:
        """Return the RunResult for one order. A step that raises gives status "failed"."""
        ctx = StepContext(order, self._refund_api, self._notifier)
        path: list[str] = []
        node = self._workflow.nodes[self._workflow.start]
        while True:
            path.append(node.node_id)
            if node.action == "end":
                return RunResult(order.order_id, "completed", tuple(path), ctx.refund_cents)
            ctx.node_id = node.node_id
            try:
                outcome = self._actions[node.action].run(ctx, node.params)
                if outcome not in node.edges:
                    raise WorkflowError(f"unexpected outcome {outcome!r}")
            except Exception as exc:  # one place turns every handler error into one shape
                error = f"{node.node_id}: {type(exc).__name__}: {exc}"
                return RunResult(order.order_id, "failed", tuple(path), ctx.refund_cents, error)
            node = self._workflow.nodes[node.edges[outcome]]


# ------------------------------------------------------------ 4. the variants


def decide_refund_percent(rules: Sequence[tuple[int, int]], minutes_late: int) -> int:
    """Return the percent of the first (minutes, percent) rule with minutes_late > minutes, or 0."""
    rules = list(rules)  # the rules are read twice
    for minutes, percent in rules:
        if minutes < 0 or not 0 <= percent <= 100:
            raise ValueError(f"bad rule ({minutes}, {percent})")
    return next((percent for minutes, percent in rules if minutes_late > minutes), 0)


def resolve_claim(paid_cents: int, item_cents: Mapping[str, int], kind: str,
                  missing_items: Sequence[str] = (), minutes_late: int = 0,
                  rules: Sequence[tuple[int, int]] = ((30, 100), (0, 50))) -> int:
    """Return the refund in cents for a claim of kind "never_arrived", "missing_items" or "late"."""
    if paid_cents < 0 or any(cents < 0 for cents in item_cents.values()):
        raise ValueError("money must not be negative")
    if kind != "missing_items" and missing_items:
        raise ValueError("only a missing_items claim may list items")
    if kind == "never_arrived":
        return paid_cents
    if kind == "late":
        return percent_of(paid_cents, decide_refund_percent(rules, minutes_late))
    if kind != "missing_items":
        raise ValueError(f"unknown claim kind {kind!r}")
    missing = set(missing_items)
    if not missing or len(missing) != len(missing_items) or not missing <= set(item_cents):
        raise ValueError("missing_items must list known items, each once")
    if missing == set(item_cents):
        return paid_cents  # nothing arrived, so fees go back too
    return min(paid_cents, sum(item_cents[item] for item in missing))


# --------------------------------------------------- 5. three live services

Reply = tuple[int, dict]
# A transport sends one request to another service: (method, path, body) -> (status, payload).
Transport = Callable[[str, str, "dict | None"], Reply]


class OrdersApp:
    """Owns the orders. GET /orders/ID returns one order."""

    def __init__(self, orders: Iterable[Order]) -> None:
        self._orders = {order.order_id: order for order in orders}

    def handle(self, method: str, path: str, body: dict | None) -> Reply:
        """Return (status, payload) for one request."""
        match path.strip("/").split("/"):
            case ["orders", order_id] if method == "GET":
                if order_id in self._orders:
                    return 200, asdict(self._orders[order_id])
                return 404, {"error": "no such order"}
        return 404, {"error": "no such route"}


class RefundsApp:
    """Owns the refunds. POST /refunds issues one, and GET /refunds/ORDER_ID lists them."""

    def __init__(self) -> None:
        self._api = MockRefundApi()

    def handle(self, method: str, path: str, body: dict | None) -> Reply:
        """Return (status, payload) for one request."""
        match path.strip("/").split("/"):
            case ["refunds"] if method == "POST":
                fields = ("key", "order_id", "amount_cents", "limit_cents")
                if not isinstance(body, dict) or set(body) != set(fields):
                    return 400, {"error": f"the body needs exactly {', '.join(fields)}"}
                try:
                    return 200, asdict(self._api.issue(**body))
                except RefundRejected as exc:
                    return 409, {"error": str(exc)}
            case ["refunds", order_id] if method == "GET":
                return 200, {"refunds": [asdict(r) for r in self._api.refunds_for(order_id)]}
        return 404, {"error": "no such route"}


class _RemoteRefundApi:
    """Gives the engine the same issue() call, but sends it to the refund service."""

    def __init__(self, send: Transport) -> None:
        self._send = send

    def issue(self, key: str, order_id: str, amount_cents: int, limit_cents: int) -> Refund:
        body = {"key": key, "order_id": order_id, "amount_cents": amount_cents, "limit_cents": limit_cents}
        status, payload = self._send("POST", "/refunds", body)
        if status == 200:
            return Refund(**payload)
        if status in (400, 409):
            raise RefundRejected(payload.get("error", "refused"))
        raise ConnectionError(f"refund service answered {status}")


class WorkflowApp:
    """Owns the runs. POST /orders/ID/process runs an order, and GET /orders/ID/status reports it."""

    def __init__(self, workflow: Workflow, orders: Transport, refunds: Transport) -> None:
        self._orders = orders
        self._engine = WorkflowEngine(workflow, _RemoteRefundApi(refunds), MockNotifier())
        self._lock = threading.Lock()
        self._results: dict[str, RunResult] = {}

    def handle(self, method: str, path: str, body: dict | None) -> Reply:
        """Return (status, payload) for one request."""
        match path.strip("/").split("/"):
            case ["orders", order_id, "process"] if method == "POST":
                return self._process(order_id)
            case ["orders", order_id, "status"] if method == "GET":
                with self._lock:
                    result = self._results.get(order_id)
                return (200, asdict(result)) if result else (404, {"error": "order was not processed"})
        return 404, {"error": "no such route"}

    def _process(self, order_id: str) -> Reply:
        if not _NAME.fullmatch(order_id):
            return 400, {"error": "bad order id"}
        with self._lock:
            done = self._results.get(order_id)
        if done and done.status == "completed":
            return 200, asdict(done)
        try:
            status, payload = self._orders("GET", f"/orders/{order_id}", None)
        except OSError as exc:
            return 503, {"error": f"order service: {exc}"}
        if status != 200:
            return (404 if status == 404 else 503), payload
        # The lock is free during the run, so one slow order does not block the others. Two
        # runs of one order may overlap, and the refund service's key check keeps that safe.
        result = self._engine.run(Order(**payload))
        with self._lock:
            kept = self._results.get(order_id)
            if kept is None or kept.status != "completed":  # never hide a completed run
                self._results[order_id] = kept = result
        return (200 if kept.status == "completed" else 502), asdict(kept)


def http_transport(base_url: str, timeout: float = 2.0) -> Transport:
    """Return a Transport that sends JSON over HTTP to base_url. It raises OSError when no reply comes."""
    # An empty ProxyHandler keeps local calls away from any proxy in the environment.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def send(method: str, path: str, body: dict | None) -> Reply:
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(base_url + path, data=data, method=method,
                                         headers={"Content-Type": "application/json"})
        try:
            with opener.open(request, timeout=timeout) as reply:
                return reply.status, json.load(reply)
        except urllib.error.HTTPError as reply:  # a 4xx or 5xx is still an answer
            with reply:
                return reply.code, json.load(reply)

    return send


def make_server(app: Any, port: int = 0) -> HTTPServer:
    """Return an HTTP server for the app on 127.0.0.1. Port 0 picks a free port."""

    class Handler(BaseHTTPRequestHandler):
        def _answer(self) -> None:
            try:
                length = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(length)) if length > 0 else None
            except (ValueError, RecursionError):  # very deep nesting raises RecursionError
                status, payload = 400, {"error": "the body is not JSON"}
            else:
                try:
                    status, payload = app.handle(self.command, self.path, body)
                except Exception as exc:  # a bug must still give the caller an answer
                    status, payload = 500, {"error": type(exc).__name__}
            data = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        do_GET = do_POST = _answer

        def log_message(self, *args: Any) -> None:
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def _demo_orders() -> list[Order]:
    return [Order("ontime", 2000, 100, 100), Order("late10", 2000, 100, 110), Order("late45", 2000, 100, 145)]


def _demo() -> None:
    """Start the three services on free ports and run three orders, two of them twice."""
    servers = []

    def launch(app: Any) -> str:
        server = make_server(app)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
        return f"http://127.0.0.1:{server.server_port}"

    orders_url, refunds_url = launch(OrdersApp(_demo_orders())), launch(RefundsApp())
    app = WorkflowApp(parse_workflow(TIERED_WORKFLOW), http_transport(orders_url), http_transport(refunds_url))
    workflow_url = launch(app)
    call, refunds = http_transport(workflow_url), http_transport(refunds_url)
    print("orders", orders_url, "refunds", refunds_url, "workflow", workflow_url)
    for order_id in ("ontime", "late10", "late10", "late45"):
        print("process", call("POST", f"/orders/{order_id}/process", None))
    print("status ", call("GET", "/orders/late10/status", None))
    print("refunds", refunds("GET", "/refunds/late10", None))
    for server in servers:
        server.shutdown()
        server.server_close()


def _main() -> None:
    parser = argparse.ArgumentParser(description="Refund workflow services")
    parser.add_argument("role", choices=["demo", "orders", "refunds", "workflow"])
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--orders-url", default="http://127.0.0.1:8001")
    parser.add_argument("--refunds-url", default="http://127.0.0.1:8002")
    args = parser.parse_args()
    if args.role == "demo":
        return _demo()
    if args.role == "orders":
        app: Any = OrdersApp(_demo_orders())
    elif args.role == "refunds":
        app = RefundsApp()
    else:
        app = WorkflowApp(parse_workflow(TIERED_WORKFLOW), http_transport(args.orders_url),
                          http_transport(args.refunds_url))
    server = make_server(app, args.port)
    print(f"{args.role} on http://127.0.0.1:{server.server_port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    _main()
