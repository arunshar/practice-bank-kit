"""Delayed delivery refund workflow.

Parses a one-line-per-node workflow format, runs an order through the resulting graph, and
issues full or partial refunds with idempotent side effects. The module also provides a rule
engine, a claim resolver, and three small HTTP services (orders, refunds, workflow).
"""
from __future__ import annotations

import json
import re
import threading
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer
from typing import Any, Callable, Iterable, Mapping, Sequence

_NAME = re.compile(r"[A-Za-z0-9_-]+")
_NUMBER = re.compile(r"[0-9]{1,9}")


class WorkflowError(ValueError):
    """The workflow text or its use of actions is not valid."""


class RefundRejected(ValueError):
    """The refund service refused a request, and a retry will not help."""


# --- Data types ---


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


# --- The parser ---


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


# --- The mocks ---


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


# --- Engine ---


@dataclass
class StepContext:
    """State shared by the handlers during one run."""

    order: Order
    refund_api: Any
    notifier: Any
    node_id: str = ""
    refund_cents: int = 0


@dataclass(frozen=True)
class Action:
    """A handler together with its allowed outcomes and the inclusive range of each setting."""

    run: Callable[[StepContext, Mapping[str, int]], str]
    outcomes: tuple[str, ...]
    param_ranges: Mapping[str, tuple[int, int]] = field(default_factory=dict)


def percent_of(cents: int, percent: int) -> int:
    """Return the given percent of an amount, rounded to the nearest cent."""
    return round(cents * percent / 100)


def _idempotency_key(ctx: StepContext, effect: str) -> str:
    """Return a deterministic key, so a retried run repeats the same request."""
    return f"{ctx.order.order_id}:{effect}"


def _run_start(ctx: StepContext, params: Mapping[str, int]) -> str:
    return "next"


def _run_late_over(ctx: StepContext, params: Mapping[str, int]) -> str:
    minutes_late = ctx.order.delivered_minute - ctx.order.promised_minute
    return "yes" if minutes_late > params["minutes"] else "no"


def _run_issue_refund(ctx: StepContext, params: Mapping[str, int]) -> str:
    order = ctx.order
    amount = percent_of(order.paid_cents, params["percent"])
    if amount > 0:
        ctx.refund_api.issue(_idempotency_key(ctx, "refund"), order.order_id, amount, order.paid_cents)
        ctx.refund_cents += amount
    return "done"


def _run_notify(ctx: StepContext, params: Mapping[str, int]) -> str:
    message = f"Order {ctx.order.order_id}: refund of {ctx.refund_cents} cents"
    ctx.notifier.send(_idempotency_key(ctx, "notify"), message)
    return "done"


_ACTIONS: dict[str, Action] = {
    "start": Action(_run_start, ("next",)),
    "late_over": Action(_run_late_over, ("yes", "no"), {"minutes": (0, 999_999_999)}),
    "issue_refund": Action(_run_issue_refund, ("done",), {"percent": (1, 100)}),
    "notify": Action(_run_notify, ("done",)),
}


class WorkflowEngine:
    """Runs orders through one validated workflow."""

    def __init__(self, workflow: Workflow, refund_api: Any, notifier: Any,
                 extra_actions: Mapping[str, Action] | None = None) -> None:
        self._workflow = workflow
        self._refund_api = refund_api
        self._notifier = notifier
        self._actions = _ACTIONS
        if extra_actions:
            self._actions.update(extra_actions)
        for node in workflow.nodes.values():
            self._validate_node(node)

    def _validate_node(self, node: Node) -> None:
        """Raise WorkflowError when a node does not match the contract of its action."""
        if node.action == "end":
            if node.params:
                raise WorkflowError(f"node {node.node_id!r}: end takes no settings")
            return
        action = self._actions.get(node.action)
        if action is None:
            raise WorkflowError(f"node {node.node_id!r}: unknown action {node.action!r}")
        if set(node.edges) != set(action.outcomes):
            raise WorkflowError(f"node {node.node_id!r}: expected outcomes {sorted(action.outcomes)}")
        if set(node.params) != set(action.param_ranges):
            raise WorkflowError(f"node {node.node_id!r}: expected settings {sorted(action.param_ranges)}")
        for name, value in node.params.items():
            low, high = action.param_ranges[name]
            if not low <= value <= high:
                raise WorkflowError(f"node {node.node_id!r}: {name} must be from {low} to {high}")

    def run(self, order: Order) -> RunResult:
        """Run one order. A failing step ends the run with status "failed"."""
        nodes = self._workflow.nodes
        ctx = StepContext(order, self._refund_api, self._notifier)
        node = nodes[self._workflow.start]
        path = [node.node_id]
        while node.action != "end":
            ctx.node_id = node.node_id
            try:
                outcome = self._actions[node.action].run(ctx, node.params)
                if outcome not in node.edges:
                    raise WorkflowError(f"unexpected outcome {outcome!r}")
            except Exception as exc:
                error = f"{node.node_id}: {type(exc).__name__}: {exc}"
                return RunResult(order.order_id, "failed", tuple(path), ctx.refund_cents, error)
            node = nodes[node.edges[outcome]]
            path.append(node.node_id)
        return RunResult(order.order_id, "completed", tuple(path), ctx.refund_cents)


# --- Rules and claims ---


def decide_refund_percent(rules: Sequence[tuple[int, int]], minutes_late: int) -> int:
    """Return the percent of the first rule whose minutes are exceeded, or 0 when none match."""
    rules = list(rules)
    for minutes, percent in rules:
        if minutes < 0 or not 0 <= percent <= 100:
            raise ValueError(f"invalid rule: ({minutes}, {percent})")
    for minutes, percent in rules:
        if minutes_late > minutes:
            return percent
    return 0


def resolve_claim(paid_cents: int, item_cents: Mapping[str, int], kind: str,
                  missing_items: Sequence[str] = (), minutes_late: int = 0,
                  rules: Sequence[tuple[int, int]] = ((30, 100), (0, 50))) -> int:
    """Return the refund in cents for a "never_arrived", "missing_items" or "late" claim."""
    if paid_cents < 0 or any(price < 0 for price in item_cents.values()):
        raise ValueError("amounts must not be negative")
    if kind == "missing_items":
        missing = set(missing_items)
        if not missing:
            raise ValueError("a missing_items claim must list at least one item")
        if len(missing) != len(missing_items):
            raise ValueError("each missing item may be listed only once")
        if not missing <= item_cents.keys():
            raise ValueError("a missing item is not part of the order")
        if missing == item_cents.keys():
            return paid_cents
        return min(paid_cents, sum(item_cents[item] for item in missing))
    if missing_items:
        raise ValueError(f"a {kind} claim must not list items")
    if kind == "never_arrived":
        return paid_cents
    if kind == "late":
        return percent_of(paid_cents, decide_refund_percent(rules, minutes_late))
    raise ValueError(f"unknown claim kind {kind!r}")


# --- Services ---

Reply = tuple[int, dict]
Transport = Callable[[str, str, "dict | None"], Reply]

_NO_ROUTE: Reply = (404, {"error": "no such route"})


class OrdersApp:
    """Serves GET /orders/ID."""

    def __init__(self, orders: Iterable[Order]) -> None:
        self._orders = {order.order_id: order for order in orders}

    def handle(self, method: str, path: str, body: dict | None) -> Reply:
        """Return (status, payload) for one request."""
        parts = path.strip("/").split("/")
        if method == "GET" and len(parts) == 2 and parts[0] == "orders":
            order = self._orders.get(parts[1])
            return (200, asdict(order)) if order else (404, {"error": "no such order"})
        return _NO_ROUTE


class RefundsApp:
    """Serves POST /refunds and GET /refunds/ORDER_ID."""

    _FIELDS = {"key", "order_id", "amount_cents", "limit_cents"}

    def __init__(self) -> None:
        self._api = MockRefundApi()

    def handle(self, method: str, path: str, body: dict | None) -> Reply:
        """Return (status, payload) for one request."""
        parts = path.strip("/").split("/")
        if method == "POST" and parts == ["refunds"]:
            if not isinstance(body, dict) or set(body) != self._FIELDS:
                return 400, {"error": f"the body needs exactly {sorted(self._FIELDS)}"}
            try:
                return 200, asdict(self._api.issue(**body))
            except RefundRejected as exc:
                return 409, {"error": str(exc)}
        if method == "GET" and len(parts) == 2 and parts[0] == "refunds":
            return 200, {"refunds": [asdict(refund) for refund in self._api.refunds_for(parts[1])]}
        return _NO_ROUTE


class _RefundClient:
    """Adapts the refund service to the issue() interface that the engine expects."""

    def __init__(self, send: Transport) -> None:
        self._send = send

    def issue(self, key: str, order_id: str, amount_cents: int, limit_cents: int) -> Refund:
        status, payload = self._send("POST", "/refunds", {
            "key": key, "order_id": order_id, "amount_cents": amount_cents, "limit_cents": limit_cents,
        })
        if status == 200:
            return Refund(**payload)
        if status in (400, 409):
            raise RefundRejected(payload.get("error", "refused"))
        raise ConnectionError(f"refund service answered {status}")


class WorkflowApp:
    """Serves POST /orders/ID/process and GET /orders/ID/status."""

    def __init__(self, workflow: Workflow, orders: Transport, refunds: Transport) -> None:
        self._orders = orders
        self._engine = WorkflowEngine(workflow, _RefundClient(refunds), MockNotifier())
        self._lock = threading.Lock()
        self._results: dict[str, RunResult] = {}

    def handle(self, method: str, path: str, body: dict | None) -> Reply:
        """Return (status, payload) for one request."""
        parts = path.strip("/").split("/")
        if len(parts) == 3 and parts[0] == "orders":
            if method == "POST" and parts[2] == "process":
                return self._process(parts[1])
            if method == "GET" and parts[2] == "status":
                return self._status(parts[1])
        return _NO_ROUTE

    def _status(self, order_id: str) -> Reply:
        with self._lock:
            result = self._results.get(order_id)
        return (200, asdict(result)) if result else (404, {"error": "order was not processed"})

    def _process(self, order_id: str) -> Reply:
        if not _NAME.fullmatch(order_id):
            return 400, {"error": "bad order id"}
        with self._lock:
            previous = self._results.get(order_id)
        if previous and previous.status == "completed":
            return 200, asdict(previous)
        try:
            status, payload = self._orders("GET", f"/orders/{order_id}", None)
        except OSError as exc:
            return 503, {"error": f"order service: {exc}"}
        if status != 200:
            return (404 if status == 404 else 503), payload
        result = self._engine.run(Order(**payload))
        with self._lock:
            stored = self._results.get(order_id)
            if stored is None or stored.status != "completed":
                self._results[order_id] = stored = result
        return (200 if stored.status == "completed" else 502), asdict(stored)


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
