"""d013: two refund services with full and partial refunds."""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, NamedTuple, Optional, Protocol

Json = dict[str, Any]


# ---------------------------------------------------------------- shared data

class Payment(NamedTuple):
    """One captured payment. All amounts are integers in the smallest currency unit.

    items maps each order item id to the amount charged for that item.
    """
    payment_id: str
    order_id: str
    customer_id: str
    captured: int
    currency: str
    items: Mapping[str, int]


class Balance(NamedTuple):
    """The money position of one payment."""
    captured: int
    refunded: int
    available: int


class RiskLimits(NamedTuple):
    """Limits that decide which refunds a person must review."""
    review_amount: int = 10_000
    max_requests: int = 3
    window_seconds: float = 86_400


class AuditEntry(NamedTuple):
    """One line of a refund's history."""
    at: float
    status: str
    detail: str


class ProviderReply(NamedTuple):
    """The provider's answer: SUCCEEDED, PENDING, DECLINED or UNAVAILABLE."""
    status: str
    reference: Optional[str] = None


class ProviderTimeout(Exception):
    """The provider call ended with no answer, so the result is not known."""


class UnknownResource(LookupError):
    """The payment id or refund id is not known."""


class IdempotencyConflict(Exception):
    """An idempotency key was used again with a different request body."""


class Provider(Protocol):
    """The payment processor. It treats two calls with one key as one refund."""

    def refund(self, key: str, payment_id: str, amount: int, currency: str) -> ProviderReply: ...

    def lookup(self, key: str) -> Optional[ProviderReply]: ...


# States after which nothing about the refund may change.
_TERMINAL = frozenset({"REJECTED", "SUCCEEDED", "FAILED_FINAL"})
# States in which the execution service is working on the refund.
_EXECUTING = frozenset({"PENDING_EXECUTION", "SUBMITTED_TO_PROVIDER",
                        "FAILED_RETRYABLE", "UNKNOWN_PROVIDER_RESULT"})
_REPORTED = (_EXECUTING - {"PENDING_EXECUTION"}) | {"SUCCEEDED", "FAILED_FINAL"}


def _is_int(value: object) -> bool:
    # bool is a subclass of int, so True would otherwise pass as an amount of 1.
    return isinstance(value, int) and not isinstance(value, bool)


def _text(source: Mapping[str, Any], name: str) -> str:
    value = source.get(name)
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string")
    return value


def _positive(value: object, name: str) -> int:
    if not _is_int(value) or value <= 0:  # type: ignore[operator]
        raise ValueError(f"{name} must be a positive integer")
    return value  # type: ignore[return-value]


class _Outbox:
    """Messages saved next to the state change that caused them, until they are delivered."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._pending: dict[str, Json] = {}  # dicts keep insertion order

    def add(self, message_id: str, message: Json) -> None:
        with self._lock:
            self._pending[message_id] = message

    def deliver(self, send: Callable[[Json], object]) -> int:
        with self._lock:
            batch = list(self._pending.items())
        for message_id, message in batch:
            # Send first and forget second. A crash in between causes a repeat, never a loss.
            send(dict(message))
            with self._lock:
                self._pending.pop(message_id, None)
        return len(batch)


# ---------------------------------------------------------------- service 1: policy

@dataclass
class _Capture:
    payment: Payment
    refunded: int = 0
    reserved: int = 0
    # Refunded plus reserved money, per item.
    item_used: dict[str, int] = field(default_factory=lambda: defaultdict(int))

    @property
    def available(self) -> int:
        return self.payment.captured - self.refunded - self.reserved


@dataclass
class _Refund:
    refund_id: str
    payment_id: str
    requested: int
    approved: int
    allocations: dict[str, int]
    reason: str
    status: str = "REQUESTED"
    decision: str = ""
    provider_ref: Optional[str] = None
    last_seq: int = 0
    history: list[AuditEntry] = field(default_factory=list)


class RefundPolicyService:
    """Decides refunds and owns their business state."""

    def __init__(self, limits: Optional[RiskLimits] = None, reduce_to_fit: bool = False,
                 clock: Callable[[], float] = time.time) -> None:
        self._limits = limits
        self._reduce = reduce_to_fit
        self._clock = clock
        # This one lock stands in for a database transaction that locks the capture row.
        self._lock = threading.RLock()
        self._captures: dict[str, _Capture] = {}
        self._refunds: dict[str, _Refund] = {}
        self._by_key: dict[tuple[str, str], tuple[object, str]] = {}
        self._recent: dict[str, deque[float]] = defaultdict(deque)
        self._outbox = _Outbox()

    # ---- commands

    def register_payment(self, payment: Payment) -> None:
        """Return None after storing a payment. Raise ValueError when it is invalid or contradicts a stored one."""
        for amount in (payment.captured, *payment.items.values()):
            if not _is_int(amount) or amount < 0:
                raise ValueError("payment amounts must be non-negative integers")
        with self._lock:
            known = self._captures.get(payment.payment_id)
            if known is None:
                saved = payment._replace(items=dict(payment.items))
                self._captures[payment.payment_id] = _Capture(saved)
            elif known.payment != payment:
                raise ValueError("payment_id is already registered with other data")

    def create_refund(self, caller: str, request: Mapping[str, Any]) -> Json:
        """Return the refund view for a new request, or for the earlier refund when the request is a repeat."""
        if not isinstance(caller, str) or not caller:
            raise ValueError("caller must be a non-empty string")
        key = (caller, _text(request, "idempotency_key"))
        payment_id, order_id = _text(request, "payment_id"), _text(request, "order_id")
        reason = _text(request, "reason")
        amount, items = self._parse_amounts(request)
        body = (payment_id, order_id, reason, amount,
                None if items is None else tuple(sorted(items.items())))

        with self._lock:
            # 1. A repeat gets the first refund back and changes nothing.
            if key in self._by_key:
                earlier_body, refund_id = self._by_key[key]
                if earlier_body != body:
                    raise IdempotencyConflict("the key was used with a different request")
                return self._view(self._refunds[refund_id])

            # 2. Check the references. These errors store nothing, so the key stays free.
            capture = self._capture(payment_id)
            if capture.payment.order_id != order_id:
                raise ValueError("payment_id does not belong to order_id")
            for item_id in items or ():
                if item_id not in capture.payment.items:
                    raise ValueError(f"unknown order_item_id {item_id!r}")

            # 3. Decide, reserve and queue the command, all in this one critical section.
            requested, approved, allocations = self._fit(capture, amount, items)
            refund = _Refund(f"r_{len(self._refunds) + 1}", payment_id, requested,
                             approved, allocations, reason)
            self._refunds[refund.refund_id] = refund
            self._by_key[key] = (body, refund.refund_id)
            self._move(refund, "REQUESTED", f"caller asked, reason {reason}")
            self._move(refund, "POLICY_CHECK", "checking balance and risk")

            if approved == 0 or (approved < requested and not self._reduce):
                refund.approved, refund.allocations = 0, {}
                refund.decision = "EXCEEDS_BALANCE"
                self._move(refund, "REJECTED", refund.decision)
                return self._view(refund)

            risk = self._risk(capture, refund)  # reads item_used before this refund adds to it
            capture.reserved += approved
            for item_id, part in allocations.items():
                capture.item_used[item_id] += part
            if risk:
                refund.decision = risk
                self._move(refund, "RISK_REVIEW", risk)
            else:
                self._approve(refund, "AUTO_APPROVED")
            return self._view(refund)

    def review_refund(self, refund_id: str, approve: bool, reviewer: str) -> Json:
        """Return the refund view after a person accepts or denies a refund that waits in RISK_REVIEW."""
        with self._lock:
            refund = self._refund(refund_id)
            if refund.status != "RISK_REVIEW":
                raise ValueError("the refund is not waiting for review")
            if approve:
                self._approve(refund, f"APPROVED_BY {reviewer}")
            else:
                refund.decision = f"DENIED_BY {reviewer}"
                self._release(refund)
                self._move(refund, "REJECTED", refund.decision)
            return self._view(refund)

    def on_execution_event(self, event: Mapping[str, Any]) -> bool:
        """Return True when the event changed the refund, and False when it is a repeat or arrives late."""
        status, seq = event["status"], event["seq"]
        if status not in _REPORTED:
            raise ValueError(f"unexpected execution status {status!r}")
        with self._lock:
            refund = self._refund(event["refund_id"])
            if refund.status in _TERMINAL or seq <= refund.last_seq:
                return False
            if refund.status not in _EXECUTING:
                raise ValueError("the refund was never sent for execution")
            refund.last_seq = seq
            refund.provider_ref = event.get("provider_ref") or refund.provider_ref
            if status == "SUCCEEDED":
                # The money leaves the reservation and becomes refunded in one step.
                capture = self._captures[refund.payment_id]
                capture.reserved -= refund.approved
                capture.refunded += refund.approved
            elif status == "FAILED_FINAL":
                self._release(refund)
            self._move(refund, status, event.get("detail", ""))
            return True

    def publish_pending(self, send: Callable[[Json], object]) -> int:
        """Return how many commands were handed to send. A command whose send raises stays pending."""
        return self._outbox.deliver(send)

    # ---- queries

    def get_refund(self, refund_id: str) -> Json:
        """Return the current refund view."""
        with self._lock:
            return self._view(self._refund(refund_id))

    def get_history(self, refund_id: str) -> tuple[AuditEntry, ...]:
        """Return every recorded status change of the refund, oldest first."""
        with self._lock:
            return tuple(self._refund(refund_id).history)

    def get_balance(self, payment_id: str) -> Balance:
        """Return the captured, refunded and available amounts of the payment."""
        with self._lock:
            capture = self._capture(payment_id)
            return Balance(capture.payment.captured, capture.refunded, capture.available)

    # ---- helpers (the caller holds the lock)

    @staticmethod
    def _parse_amounts(request: Mapping[str, Any]) -> tuple[Optional[int], Optional[dict[str, int]]]:
        """Read one of the three forms: an amount, a list of items, or neither for a full refund."""
        if "amount" in request and "items" in request:
            raise ValueError("send amount or items, not both")
        if "amount" in request:
            return _positive(request["amount"], "amount"), None
        if "items" not in request:
            return None, None
        rows = request["items"]
        if not isinstance(rows, list) or not rows:
            raise ValueError("items must be a non-empty list")
        items: dict[str, int] = {}
        for row in rows:
            if not isinstance(row, Mapping):
                raise ValueError("each item must be an object")
            item_id = _text(row, "order_item_id")
            if item_id in items:
                raise ValueError(f"order_item_id {item_id!r} is listed twice")
            items[item_id] = _positive(row.get("amount"), "item amount")
        return None, items

    @staticmethod
    def _fit(capture: _Capture, amount: Optional[int],
             items: Optional[dict[str, int]]) -> tuple[int, int, dict[str, int]]:
        """Return (requested, largest amount that fits, split of that amount over items)."""
        left = capture.available
        if items is None:
            requested = left if amount is None else amount
            return requested, min(requested, left), {}
        allocations: dict[str, int] = {}
        for item_id, wanted in items.items():
            item_left = capture.payment.items[item_id] - capture.item_used[item_id]
            part = min(wanted, item_left, left)
            if part > 0:
                allocations[item_id] = part
                left -= part
        return sum(items.values()), sum(allocations.values()), allocations

    def _risk(self, capture: _Capture, refund: _Refund) -> str:
        """Return the reason for a manual review, or an empty string."""
        if self._limits is None:
            return ""
        now, recent = self._clock(), self._recent[capture.payment.customer_id]
        while recent and recent[0] <= now - self._limits.window_seconds:
            recent.popleft()
        too_many = len(recent) >= self._limits.max_requests
        recent.append(now)
        if refund.approved > self._limits.review_amount:
            return "RISK_HIGH_AMOUNT"
        if too_many:
            return "RISK_TOO_MANY_REQUESTS"
        if any(capture.item_used[item_id] > 0 for item_id in refund.allocations):
            return "RISK_REPEATED_ITEM"
        return ""

    def _approve(self, refund: _Refund, decision: str) -> None:
        refund.decision = decision
        self._move(refund, "PENDING_EXECUTION", decision)
        self._outbox.add(refund.refund_id, {
            "refund_id": refund.refund_id, "payment_id": refund.payment_id,
            "amount": refund.approved,
            "currency": self._captures[refund.payment_id].payment.currency})

    def _release(self, refund: _Refund) -> None:
        capture = self._captures[refund.payment_id]
        capture.reserved -= refund.approved
        for item_id, part in refund.allocations.items():
            capture.item_used[item_id] -= part

    def _move(self, refund: _Refund, status: str, detail: str) -> None:
        refund.status = status
        refund.history.append(AuditEntry(self._clock(), status, detail))

    def _capture(self, payment_id: str) -> _Capture:
        if payment_id not in self._captures:
            raise UnknownResource(f"unknown payment {payment_id!r}")
        return self._captures[payment_id]

    def _refund(self, refund_id: str) -> _Refund:
        if refund_id not in self._refunds:
            raise UnknownResource(f"unknown refund {refund_id!r}")
        return self._refunds[refund_id]

    @staticmethod
    def _view(refund: _Refund) -> Json:
        return {"refund_id": refund.refund_id, "payment_id": refund.payment_id,
                "status": refund.status, "requested_amount": refund.requested,
                "approved_amount": refund.approved, "allocations": dict(refund.allocations),
                "reason": refund.reason, "decision": refund.decision,
                "provider_ref": refund.provider_ref}


# ---------------------------------------------------------------- service 2: execution

@dataclass
class _Job:
    command: Json
    status: str = "QUEUED"
    attempts: int = 0
    seq: int = 0
    ambiguous: bool = False  # True once any attempt ended without a clear answer
    provider_ref: Optional[str] = None


class RefundExecutionService:
    """Carries out approved refunds with the provider."""

    def __init__(self, provider: Provider, max_attempts: int = 3) -> None:
        self._provider = provider
        self._max_attempts = _positive(max_attempts, "max_attempts")
        self._lock = threading.RLock()
        self._jobs: dict[str, _Job] = {}
        self._seen_callbacks: set[str] = set()
        self._conflicts: list[str] = []
        self._outbox = _Outbox()

    def on_command(self, command: Mapping[str, Any]) -> bool:
        """Return True when the command is new, and False when it is a repeat."""
        _positive(command["amount"], "amount")
        with self._lock:
            job = self._jobs.get(command["refund_id"])
            if job is None:
                self._jobs[command["refund_id"]] = _Job(dict(command))
                return True
            if job.command != command:
                raise ValueError("refund_id is already used by another command")
            return False

    def execute_due(self) -> int:
        """Return how many provider refund calls were made, at most one per refund."""
        with self._lock:
            due = [rid for rid, job in self._jobs.items()
                   if job.status in ("QUEUED", "FAILED_RETRYABLE")]
        return sum(self._attempt(refund_id) for refund_id in due)

    def reconcile(self) -> int:
        """Return how many open refunds were checked by asking the provider what happened to them."""
        with self._lock:
            open_jobs = [(rid, job.attempts) for rid, job in self._jobs.items()
                         if job.status in ("SUBMITTED_TO_PROVIDER", "UNKNOWN_PROVIDER_RESULT")]
        for refund_id, attempt in open_jobs:
            try:
                reply = self._provider.lookup(refund_id)
            except ProviderTimeout:
                continue  # still not known, so nothing may change
            if reply is not None and reply.status == "UNAVAILABLE":
                continue  # the lookup failed, which says nothing about the refund itself
            self._record(refund_id, attempt, reply)
        return len(open_jobs)

    def on_callback(self, event_id: str, refund_id: str, status: str,
                    reference: Optional[str] = None) -> bool:
        """Return True when the callback changed the refund, and False when it is a repeat or arrives late."""
        if status not in ("SUCCEEDED", "DECLINED"):
            raise ValueError("a callback must report SUCCEEDED or DECLINED")
        with self._lock:
            job = self._jobs.get(refund_id)
            if job is None:
                raise UnknownResource(f"unknown refund {refund_id!r}")
            if job.attempts == 0:
                raise ValueError("the refund was never sent to the provider")
            if event_id in self._seen_callbacks:
                return False
            self._seen_callbacks.add(event_id)
            return self._record(refund_id, job.attempts, ProviderReply(status, reference))

    def publish_pending(self, send: Callable[[Json], object]) -> int:
        """Return how many events were handed to send. An event whose send raises stays pending."""
        return self._outbox.deliver(send)

    def conflicts(self) -> tuple[str, ...]:
        """Return the refund ids whose final result was later contradicted by the provider."""
        with self._lock:
            return tuple(self._conflicts)

    # ---- helpers

    def _attempt(self, refund_id: str) -> bool:
        with self._lock:
            job = self._jobs[refund_id]
            if job.status not in ("QUEUED", "FAILED_RETRYABLE"):
                return False  # another worker claimed it first
            job.attempts += 1
            attempt, command = job.attempts, job.command
            # Save the claim before the call, so a crash leaves a state that reconcile() repairs.
            self._move(job, "SUBMITTED_TO_PROVIDER", f"attempt {attempt}")
        try:
            # The key is the refund id, so every retry names the same refund.
            reply: Optional[ProviderReply] = self._provider.refund(
                refund_id, command["payment_id"], command["amount"], command["currency"])
        except ProviderTimeout:
            reply = ProviderReply("TIMEOUT")
        self._record(refund_id, attempt, reply)
        return True

    def _record(self, refund_id: str, attempt: int, reply: Optional[ProviderReply]) -> bool:
        """Apply one provider answer. None means that the provider has no record of the key."""
        with self._lock:
            job = self._jobs[refund_id]
            final = {"SUCCEEDED": "SUCCEEDED", "DECLINED": "FAILED_FINAL"}.get(
                reply.status if reply else "")
            if job.status in _TERMINAL:
                if final and final != job.status and refund_id not in self._conflicts:
                    self._conflicts.append(refund_id)  # a person must look at this
                return False
            if reply is not None and reply.reference:
                job.provider_ref = reply.reference
            if final:
                self._move(job, final, f"provider said {reply.status}")  # type: ignore[union-attr]
                return True
            if reply is None or reply.status == "TIMEOUT":
                job.ambiguous = True
            if attempt != job.attempts:
                return False  # an unclear answer about an older attempt says nothing new

            tries_left = job.attempts < self._max_attempts
            if reply is None:
                target = "FAILED_RETRYABLE" if tries_left else "UNKNOWN_PROVIDER_RESULT"
            elif reply.status == "TIMEOUT":
                target = "UNKNOWN_PROVIDER_RESULT"
            elif reply.status == "PENDING":
                target = "SUBMITTED_TO_PROVIDER"
            elif reply.status == "UNAVAILABLE":
                if tries_left:
                    target = "FAILED_RETRYABLE"
                else:
                    # Giving up frees the money, so it needs proof that no attempt went through.
                    target = "UNKNOWN_PROVIDER_RESULT" if job.ambiguous else "FAILED_FINAL"
            else:
                raise ValueError(f"unexpected provider status {reply.status!r}")
            if target == job.status:
                return False
            self._move(job, target, f"provider said {reply.status if reply else 'NO_RECORD'}")
            return True

    def _move(self, job: _Job, status: str, detail: str) -> None:
        job.status = status
        job.seq += 1
        refund_id = job.command["refund_id"]
        self._outbox.add(f"{refund_id}:{job.seq}", {
            "refund_id": refund_id, "seq": job.seq, "status": status,
            "provider_ref": job.provider_ref, "detail": detail})


# ---------------------------------------------------------------- wiring and API

def run_cycle(policy: RefundPolicyService, execution: RefundExecutionService) -> None:
    """Return None after one round: deliver commands, check open refunds, try due ones, deliver results."""
    policy.publish_pending(execution.on_command)
    execution.reconcile()
    execution.execute_due()
    execution.publish_pending(policy.on_execution_event)


def handle_http(policy: RefundPolicyService, caller: str, method: str, path: str,
                body: Optional[Mapping[str, Any]] = None) -> tuple[int, Json]:
    """Return the HTTP status code and the JSON body for one call to the policy service."""
    parts = path.strip("/").split("/")
    try:
        if parts == ["refunds"] and method == "POST":
            if not isinstance(body, Mapping):
                raise ValueError("the body must be a JSON object")
            return 201, policy.create_refund(caller, body)
        if len(parts) == 2 and parts[0] == "refunds" and method == "GET":
            return 200, policy.get_refund(parts[1])
        if len(parts) == 3 and parts[0] == "refunds" and parts[2] == "events" and method == "GET":
            return 200, {"events": [entry._asdict() for entry in policy.get_history(parts[1])]}
        return 404, {"error": "no such route"}
    except ValueError as error:
        return 400, {"error": str(error)}
    except UnknownResource as error:
        return 404, {"error": str(error)}
    except IdempotencyConflict as error:
        return 409, {"error": str(error)}
