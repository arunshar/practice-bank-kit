"""Customer refunds built as two cooperating services.

RefundPolicyService decides whether a refund is allowed and tracks the money on each payment.
RefundExecutionService carries out approved refunds with the outside payment provider.
The services exchange plain dictionaries through outboxes, so either side can be restarted or
receive a message twice. Creating a refund costs O(k log k) for k items, and applying an
execution event costs O(k) at most.
"""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, NamedTuple, Optional, Protocol

Json = dict[str, Any]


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


FINAL_STATUSES = frozenset({"REJECTED", "SUCCEEDED", "FAILED_FINAL"})
IN_FLIGHT_STATUSES = frozenset({
    "PENDING_EXECUTION", "SUBMITTED_TO_PROVIDER", "FAILED_RETRYABLE", "UNKNOWN_PROVIDER_RESULT"})
EVENT_STATUSES = frozenset({
    "SUBMITTED_TO_PROVIDER", "FAILED_RETRYABLE", "UNKNOWN_PROVIDER_RESULT",
    "SUCCEEDED", "FAILED_FINAL"})


def _require_text(source: Mapping[str, Any], name: str) -> str:
    value = source.get(name)
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string")
    return value


def _require_int(value: Any, name: str, minimum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}")
    return value


class Outbox:
    """Holds messages until they are delivered. Delivery is at least once."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._messages: dict[str, Json] = {}

    def put(self, message_id: str, message: Json) -> None:
        with self._lock:
            self._messages[message_id] = message

    def flush(self, send: Callable[[Json], object]) -> int:
        with self._lock:
            waiting = list(self._messages.items())
        for message_id, message in waiting:
            send(dict(message))
            with self._lock:
                self._messages.pop(message_id, None)
        return len(waiting)


# ---------------------------------------------------------------- policy service

@dataclass
class PaymentAccount:
    """The running totals of one payment. item_used counts reserved and refunded money per item."""
    payment: Payment
    refunded: int = 0
    reserved: int = 0
    item_used: dict[str, int] = field(default_factory=lambda: defaultdict(int))

    @property
    def available(self) -> int:
        return self.payment.captured - self.refunded - self.reserved


@dataclass
class RefundRecord:
    """Everything the policy service stores about one refund."""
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

    def view(self) -> Json:
        return {
            "refund_id": self.refund_id,
            "payment_id": self.payment_id,
            "status": self.status,
            "requested_amount": self.requested,
            "approved_amount": self.approved,
            "allocations": dict(self.allocations),
            "reason": self.reason,
            "decision": self.decision,
            "provider_ref": self.provider_ref,
        }


class RefundPolicyService:
    """Decides which refunds are allowed and keeps the balance of each payment."""

    def __init__(self, limits: Optional[RiskLimits] = None, reduce_to_fit: bool = False,
                 clock: Callable[[], float] = time.time) -> None:
        self._limits = limits
        self._reduce_to_fit = reduce_to_fit
        self._clock = clock
        self._lock = threading.RLock()
        self._accounts: dict[str, PaymentAccount] = {}
        self._refunds: dict[str, RefundRecord] = {}
        self._requests: dict[tuple[str, str], tuple[tuple, str]] = {}
        self._request_times: dict[str, deque[float]] = defaultdict(deque)
        self._outbox = Outbox()

    def register_payment(self, payment: Payment) -> None:
        """Store a captured payment. Registering the same payment again is allowed."""
        _require_int(payment.captured, "captured", 0)
        for price in payment.items.values():
            _require_int(price, "item price", 0)
        with self._lock:
            account = self._accounts.get(payment.payment_id)
            if account is None:
                stored = payment._replace(items=dict(payment.items))
                self._accounts[payment.payment_id] = PaymentAccount(stored)
            elif account.payment != payment:
                raise ValueError("payment_id is already registered with other data")

    def create_refund(self, caller: str, request: Mapping[str, Any]) -> Json:
        """Create a refund, or return the existing one when the request is a repeat."""
        if not isinstance(caller, str) or not caller:
            raise ValueError("caller must be a non-empty string")
        request_key = (caller, _require_text(request, "idempotency_key"))
        payment_id = _require_text(request, "payment_id")
        order_id = _require_text(request, "order_id")
        reason = _require_text(request, "reason")
        amount, items = self._read_amounts(request)
        fingerprint = (payment_id, order_id, reason, amount,
                       tuple(sorted(items.items())) if items is not None else None)

        with self._lock:
            if request_key in self._requests:
                stored_fingerprint, refund_id = self._requests[request_key]
                if stored_fingerprint != fingerprint:
                    raise IdempotencyConflict("the key was used with a different request")
                return self._refunds[refund_id].view()

            account = self._account(payment_id)
            if account.payment.order_id != order_id:
                raise ValueError("payment_id does not belong to order_id")
            for item_id in items or {}:
                if item_id not in account.payment.items:
                    raise ValueError(f"unknown order_item_id {item_id!r}")

            requested, approved, allocations = self._fit(account, amount, items)
            refund = RefundRecord(f"r_{len(self._refunds) + 1}", payment_id, requested,
                                  approved, allocations, reason)
            self._refunds[refund.refund_id] = refund
            self._requests[request_key] = (fingerprint, refund.refund_id)
            self._set_status(refund, "REQUESTED", f"requested by {caller}: {reason}")
            self._set_status(refund, "POLICY_CHECK", "checking balance and risk")

            fits = approved == requested or self._reduce_to_fit
            if approved == 0 or not fits:
                refund.approved = 0
                refund.allocations = {}
                refund.decision = "EXCEEDS_BALANCE"
                self._set_status(refund, "REJECTED", refund.decision)
                return refund.view()

            risk = self._find_risk(account, refund)
            account.reserved += refund.approved
            for item_id, part in refund.allocations.items():
                account.item_used[item_id] += part
            if risk is not None:
                refund.decision = risk
                self._set_status(refund, "RISK_REVIEW", risk)
            else:
                self._send_for_execution(refund, "AUTO_APPROVED")
            return refund.view()

    def review_refund(self, refund_id: str, approve: bool, reviewer: str) -> Json:
        """Record a person's decision on a refund that waits in RISK_REVIEW."""
        with self._lock:
            refund = self._refund(refund_id)
            if refund.status != "RISK_REVIEW":
                raise ValueError("the refund is not waiting for review")
            if approve:
                self._send_for_execution(refund, f"APPROVED_BY {reviewer}")
            else:
                account = self._accounts[refund.payment_id]
                account.reserved -= refund.approved
                refund.decision = f"DENIED_BY {reviewer}"
                self._set_status(refund, "REJECTED", refund.decision)
            return refund.view()

    def on_execution_event(self, event: Mapping[str, Any]) -> bool:
        """Apply one event from the execution service. Return whether anything changed."""
        status, seq = event["status"], event["seq"]
        if status not in EVENT_STATUSES:
            raise ValueError(f"unexpected execution status {status!r}")
        with self._lock:
            refund = self._refund(event["refund_id"])
            if refund.status in FINAL_STATUSES or seq <= refund.last_seq:
                return False
            if refund.status not in IN_FLIGHT_STATUSES:
                raise ValueError("the refund was never sent for execution")

            account = self._accounts[refund.payment_id]
            if status == "SUCCEEDED":
                account.reserved -= refund.approved
                account.refunded += refund.approved
            elif status == "FAILED_FINAL":
                account.reserved -= refund.approved
                for item_id, part in refund.allocations.items():
                    account.item_used[item_id] -= part

            refund.last_seq = seq
            if event.get("provider_ref"):
                refund.provider_ref = event["provider_ref"]
            self._set_status(refund, status, event.get("detail", ""))
            return True

    def publish_pending(self, send: Callable[[Json], object]) -> int:
        """Pass each waiting command to send and return the count."""
        return self._outbox.flush(send)

    def get_refund(self, refund_id: str) -> Json:
        """Return the current view of a refund."""
        with self._lock:
            return self._refund(refund_id).view()

    def get_history(self, refund_id: str) -> tuple[AuditEntry, ...]:
        """Return the status changes of a refund, oldest first."""
        with self._lock:
            return tuple(self._refund(refund_id).history)

    def get_balance(self, payment_id: str) -> Balance:
        """Return the captured, refunded and available amounts of a payment."""
        with self._lock:
            account = self._account(payment_id)
            return Balance(account.payment.captured, account.refunded, account.available)

    @staticmethod
    def _read_amounts(
            request: Mapping[str, Any]) -> tuple[Optional[int], Optional[dict[str, int]]]:
        """Return (amount, items). Both are None for a full refund."""
        if "amount" in request and "items" in request:
            raise ValueError("send amount or items, not both")
        if "amount" in request:
            return _require_int(request["amount"], "amount", 1), None
        if "items" not in request:
            return None, None
        rows = request["items"]
        if not isinstance(rows, list) or not rows:
            raise ValueError("items must be a non-empty list")
        items: dict[str, int] = {}
        for row in rows:
            if not isinstance(row, Mapping):
                raise ValueError("each item must be an object")
            item_id = _require_text(row, "order_item_id")
            if item_id in items:
                raise ValueError(f"order_item_id {item_id!r} is listed twice")
            items[item_id] = _require_int(row.get("amount"), "item amount", 1)
        return None, items

    @staticmethod
    def _fit(account: PaymentAccount, amount: Optional[int],
             items: Optional[dict[str, int]]) -> tuple[int, int, dict[str, int]]:
        """Return the requested amount, the largest amount that fits, and its split over items."""
        available = account.available
        if items is None:
            requested = available if amount is None else amount
            return requested, min(requested, available), {}
        allocations: dict[str, int] = {}
        for item_id, wanted in items.items():
            item_left = account.payment.items[item_id] - account.item_used[item_id]
            part = min(wanted, item_left, available)
            if part > 0:
                allocations[item_id] = part
                available -= part
        return sum(items.values()), sum(allocations.values()), allocations

    def _find_risk(self, account: PaymentAccount, refund: RefundRecord) -> Optional[str]:
        """Return the first risk rule that matches, or None when the refund looks safe."""
        if self._limits is None:
            return None
        now = self._clock()
        window_start = now - self._limits.window_seconds
        times = self._request_times[account.payment.customer_id]
        while times and times[0] < window_start:
            times.popleft()
        earlier_requests = len(times)
        times.append(now)

        if refund.approved > self._limits.review_amount:
            return "RISK_HIGH_AMOUNT"
        if earlier_requests >= self._limits.max_requests:
            return "RISK_TOO_MANY_REQUESTS"
        if any(account.item_used[item_id] > 0 for item_id in refund.allocations):
            return "RISK_REPEATED_ITEM"
        return None

    def _send_for_execution(self, refund: RefundRecord, decision: str) -> None:
        refund.decision = decision
        self._set_status(refund, "PENDING_EXECUTION", decision)
        self._outbox.put(refund.refund_id, {
            "refund_id": refund.refund_id,
            "payment_id": refund.payment_id,
            "amount": refund.approved,
            "currency": self._accounts[refund.payment_id].payment.currency,
        })

    def _set_status(self, refund: RefundRecord, status: str, detail: str) -> None:
        refund.status = status
        refund.history.append(AuditEntry(self._clock(), status, detail))

    def _account(self, payment_id: str) -> PaymentAccount:
        if payment_id not in self._accounts:
            raise UnknownResource(f"unknown payment {payment_id!r}")
        return self._accounts[payment_id]

    def _refund(self, refund_id: str) -> RefundRecord:
        if refund_id not in self._refunds:
            raise UnknownResource(f"unknown refund {refund_id!r}")
        return self._refunds[refund_id]


# ---------------------------------------------------------------- execution service

@dataclass
class RefundJob:
    """The execution state of one approved refund."""
    command: Json
    status: str = "QUEUED"
    attempts: int = 0
    seq: int = 0
    provider_ref: Optional[str] = None


class RefundExecutionService:
    """Carries out approved refunds. The refund id is the provider key on every attempt."""

    def __init__(self, provider: Provider, max_attempts: int = 3) -> None:
        self._provider = provider
        self._max_attempts = _require_int(max_attempts, "max_attempts", 1)
        self._lock = threading.RLock()
        self._jobs: dict[str, RefundJob] = {}
        self._callback_ids: set[str] = set()
        self._conflicts: list[str] = []
        self._outbox = Outbox()

    def on_command(self, command: Mapping[str, Any]) -> bool:
        """Accept one command. Return False when it was already accepted."""
        _require_int(command["amount"], "amount", 1)
        refund_id = command["refund_id"]
        with self._lock:
            job = self._jobs.get(refund_id)
            if job is None:
                self._jobs[refund_id] = RefundJob(dict(command))
                return True
            if job.command != command:
                raise ValueError("refund_id is already used by another command")
            return False

    def execute_due(self) -> int:
        """Call the provider once for each new or retryable refund. Return the number of calls."""
        with self._lock:
            due = [refund_id for refund_id, job in self._jobs.items()
                   if job.status in ("QUEUED", "FAILED_RETRYABLE")]
        return sum(1 for refund_id in due if self._attempt(refund_id))

    def reconcile(self) -> int:
        """Look up each refund whose result is open. Return the number of lookups."""
        with self._lock:
            unresolved = [(refund_id, job.attempts) for refund_id, job in self._jobs.items()
                          if job.status in ("SUBMITTED_TO_PROVIDER", "UNKNOWN_PROVIDER_RESULT")]
        for refund_id, attempt in unresolved:
            try:
                reply = self._provider.lookup(refund_id)
            except ProviderTimeout:
                continue
            if reply is None:
                self._apply(refund_id, attempt, "NO_RECORD")
            elif reply.status != "UNAVAILABLE":
                self._apply(refund_id, attempt, reply.status, reply.reference)
        return len(unresolved)

    def on_callback(self, event_id: str, refund_id: str, status: str,
                    reference: Optional[str] = None) -> bool:
        """Apply one provider callback. Return whether anything changed."""
        if status not in ("SUCCEEDED", "DECLINED"):
            raise ValueError("a callback must report SUCCEEDED or DECLINED")
        with self._lock:
            job = self._jobs.get(refund_id)
            if job is None:
                raise UnknownResource(f"unknown refund {refund_id!r}")
            if job.attempts == 0:
                raise ValueError("the refund was never sent to the provider")
            if event_id in self._callback_ids:
                return False
            self._callback_ids.add(event_id)
            return self._apply(refund_id, job.attempts, status, reference)

    def publish_pending(self, send: Callable[[Json], object]) -> int:
        """Pass each waiting event to send and return the count."""
        return self._outbox.flush(send)

    def conflicts(self) -> tuple[str, ...]:
        """Return the refund ids whose final result the provider later contradicted."""
        with self._lock:
            return tuple(self._conflicts)

    def _attempt(self, refund_id: str) -> bool:
        """Claim the refund, call the provider without holding the lock, and apply the answer."""
        with self._lock:
            job = self._jobs[refund_id]
            if job.status not in ("QUEUED", "FAILED_RETRYABLE"):
                return False
            job.attempts += 1
            attempt, command = job.attempts, job.command
            self._set_status(job, "SUBMITTED_TO_PROVIDER", f"attempt {attempt}")
        try:
            reply = self._provider.refund(
                refund_id, command["payment_id"], command["amount"], command["currency"])
        except ProviderTimeout:
            self._apply(refund_id, attempt, "TIMEOUT")
        else:
            self._apply(refund_id, attempt, reply.status, reply.reference)
        return True

    def _apply(self, refund_id: str, attempt: int, outcome: str,
               reference: Optional[str] = None) -> bool:
        """Move the job to the state that follows from one provider answer."""
        with self._lock:
            job = self._jobs[refund_id]
            final = {"SUCCEEDED": "SUCCEEDED", "DECLINED": "FAILED_FINAL"}.get(outcome)
            if job.status in FINAL_STATUSES:
                if final and final != job.status and refund_id not in self._conflicts:
                    self._conflicts.append(refund_id)
                return False
            if reference:
                job.provider_ref = reference
            if final:
                self._set_status(job, final, f"provider said {outcome}")
                return True
            if attempt != job.attempts:
                return False

            can_retry = job.attempts < self._max_attempts
            if outcome == "PENDING":
                status = "SUBMITTED_TO_PROVIDER"
            elif outcome == "TIMEOUT":
                status = "UNKNOWN_PROVIDER_RESULT"
            elif outcome == "NO_RECORD":
                status = "FAILED_RETRYABLE" if can_retry else "UNKNOWN_PROVIDER_RESULT"
            elif outcome == "UNAVAILABLE":
                status = "FAILED_RETRYABLE" if can_retry else "FAILED_FINAL"
            else:
                raise ValueError(f"unexpected provider status {outcome!r}")
            if status == job.status:
                return False
            self._set_status(job, status, f"provider said {outcome}")
            return True

    def _set_status(self, job: RefundJob, status: str, detail: str) -> None:
        job.status = status
        job.seq += 1
        refund_id = job.command["refund_id"]
        self._outbox.put(f"{refund_id}:{job.seq}", {
            "refund_id": refund_id,
            "seq": job.seq,
            "status": status,
            "provider_ref": job.provider_ref,
            "detail": detail,
        })


# ---------------------------------------------------------------- wiring and HTTP

def run_cycle(policy: RefundPolicyService, execution: RefundExecutionService) -> None:
    """Deliver commands, reconcile open refunds, execute due refunds, then deliver events."""
    policy.publish_pending(execution.on_command)
    execution.reconcile()
    execution.execute_due()
    execution.publish_pending(policy.on_execution_event)


def handle_http(policy: RefundPolicyService, caller: str, method: str, path: str,
                body: Optional[Mapping[str, Any]] = None) -> tuple[int, Json]:
    """Route one HTTP call and return the status code and the JSON body."""
    parts = path.strip("/").split("/")
    try:
        if method == "POST" and parts == ["refunds"]:
            if not isinstance(body, Mapping):
                raise ValueError("the body must be a JSON object")
            return 201, policy.create_refund(caller, body)
        if method == "GET" and parts[0] == "refunds":
            if len(parts) == 2:
                return 200, policy.get_refund(parts[1])
            if len(parts) == 3 and parts[2] == "events":
                history = policy.get_history(parts[1])
                return 200, {"events": [entry._asdict() for entry in history]}
        return 404, {"error": "no such route"}
    except ValueError as error:
        return 400, {"error": str(error)}
    except UnknownResource as error:
        return 404, {"error": str(error)}
    except IdempotencyConflict as error:
        return 409, {"error": str(error)}
