"""Bootstrap API over three downstream services.

The three services are passed in, so tests and the interviewer's starter mocks plug in alike.
Service method names stay in camelCase because the starter file supplies them that way.
"""
from __future__ import annotations

import random
import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Optional

Data = dict[str, Any]


@dataclass(frozen=True)
class ServiceResponse:
    """One reply from a service or from the endpoint. Only status 200 means success."""

    status: int
    data: Optional[Data] = None


@dataclass(frozen=True)
class RetryPolicy:
    """Limits on repeated attempts. Delays are in seconds."""

    max_attempts: int = 3
    first_delay: float = 0.05
    max_delay: float = 0.5

    def __post_init__(self) -> None:
        if self.max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")
        if self.first_delay < 0 or self.max_delay < 0:
            raise ValueError("delays must not be negative")


def _is_transient(status: int) -> bool:
    """True for statuses where the same request may succeed a moment later."""
    return status in (408, 429) or 500 <= status <= 599


class ServiceGate:
    """Follow-up 5. Decides whether a service that keeps failing may be called."""

    def __init__(self, failure_threshold: int, cooldown: float,
                 clock: Callable[[], float] = time.monotonic) -> None:
        if failure_threshold < 1:
            raise ValueError("failure_threshold must be at least 1")
        if cooldown < 0:
            raise ValueError("cooldown must not be negative")
        self._threshold = failure_threshold
        self._cooldown = cooldown
        self._clock = clock
        self._lock = threading.Lock()
        self._failures = 0
        self._opened_at: Optional[float] = None  # None means the circuit is closed
        self._probing = False

    def may_call(self) -> bool:
        """Return True when the caller may contact the service now."""
        with self._lock:
            if self._opened_at is None:
                return True
            if self._probing or self._clock() - self._opened_at < self._cooldown:
                return False
            self._probing = True  # half-open: exactly one trial call goes through
            return True

    def report(self, status: int) -> None:
        """Record the status of a call that may_call allowed."""
        with self._lock:
            failed = _is_transient(status)
            if self._opened_at is not None:
                if not self._probing:
                    return  # a late reply from before the circuit opened
                self._probing = False
                self._opened_at = self._clock() if failed else None
                self._failures = 0
                return
            self._failures = self._failures + 1 if failed else 0
            if self._failures >= self._threshold:
                self._opened_at = self._clock()


def safe_call(
    supplier: Callable[[], ServiceResponse],
    policy: RetryPolicy = RetryPolicy(),
    sleep: Callable[[float], None] = time.sleep,
    draw: Callable[[], float] = random.random,
    time_left: Optional[Callable[[], float]] = None,
    gate: Optional[ServiceGate] = None,
) -> Optional[Data]:
    """Return the data of a successful call, or None when no attempt succeeds."""
    for attempt in range(1, policy.max_attempts + 1):
        if gate is not None and not gate.may_call():
            return None
        try:
            response = supplier()
        except BaseException:
            # An exception is a bug, not a service failure. Free the trial slot and re-raise.
            if gate is not None:
                gate.report(500)
            raise
        if gate is not None:
            gate.report(response.status)

        if response.status == 200:
            return response.data if isinstance(response.data, dict) else None
        if not _is_transient(response.status) or attempt == policy.max_attempts:
            return None

        # Exponential backoff with full jitter: the cap doubles, and draw() scales it.
        delay = draw() * min(policy.max_delay, policy.first_delay * 2 ** (attempt - 1))
        if time_left is not None and delay >= time_left():
            return None  # the retry could not start before the deadline
        sleep(delay)
    return None


def available_gift_credit(gift_cards: list[Data]) -> int:
    """Variant 2: Return the total balance in cents over the active gift cards."""
    if not isinstance(gift_cards, list):
        raise ValueError("gift_cards must be a list")
    total = 0
    for card in gift_cards:
        if not isinstance(card, dict) or not isinstance(card.get("active"), bool):
            raise ValueError("each gift card needs a boolean active flag")
        balance = card.get("balance_cents")
        if not isinstance(balance, int) or isinstance(balance, bool) or balance < 0:
            raise ValueError("balance_cents must be a non-negative integer")
        if card["active"]:
            total += balance
    return total


_FIELDS = {
    "consumer": ("consumer_id", "first_name", "last_name", "email", "roles"),
    "payments": ("default_card", "gift_cards"),
    "address": ("address_id", "address", "lat", "lng"),
}


_WORKERS_PER_SERVICE = 4


def _pick(service: str, data: Optional[Data]) -> Optional[Data]:
    """Copy only the agreed fields, so a new downstream field cannot leak out."""
    if data is None:
        return None
    return {field: data.get(field) for field in _FIELDS[service]}


def _consumer_id(consumer: Optional[Data]) -> Any:
    value = None if consumer is None else consumer.get("consumer_id")
    return None if value == "" else value


def _check_user_id(user_id: str) -> None:
    if not isinstance(user_id, str) or not user_id.strip():
        raise ValueError("user_id must be a non-empty string")


class BootstrapService:
    """Builds one response from the consumer, payments and address services."""

    def __init__(
        self,
        consumers: Any,
        payments: Any,
        addresses: Any,
        policy: RetryPolicy = RetryPolicy(),
        consumer_failure_is_fatal: bool = False,
        sleep: Callable[[float], None] = time.sleep,
        draw: Callable[[], float] = random.random,
        gates: Optional[Mapping[str, ServiceGate]] = None,
    ) -> None:
        self._consumers = consumers
        self._payments = payments
        self._addresses = addresses
        self._policy = policy
        self._fatal = consumer_failure_is_fatal
        self._sleep = sleep
        self._draw = draw
        self._gates = dict(gates or {})
        # One pool per service is a bulkhead: a slow service can fill only its own pool.
        self._pools = {name: ThreadPoolExecutor(max_workers=_WORKERS_PER_SERVICE) for name in _FIELDS}

    def close(self) -> None:
        """Release resources without waiting for calls that are still running."""
        for pool in self._pools.values():
            pool.shutdown(wait=False)

    # Base problem, and variant 1 through consumer_failure_is_fatal.
    def bootstrap(self, user_id: str, fail_consumer: bool = False,
                  fail_payments: bool = False, fail_address: bool = False) -> ServiceResponse:
        """Return the combined response for one user."""
        _check_user_id(user_id)
        consumer = self._fetch("consumer", lambda: self._consumers.getUserById(user_id, fail_consumer))
        consumer_id = _consumer_id(consumer)
        if consumer_id is None:
            return self._consumer_failed(user_id, "unavailable")

        payments = self._fetch(
            "payments", lambda: self._payments.getPaymentMethodsByConsumerId(consumer_id, fail_payments))
        address = self._fetch(
            "address", lambda: self._addresses.getAddressByConsumerId(consumer_id, fail_address))
        return self._respond(user_id, consumer, payments, address, {})

    # Follow-ups on latency: the same response, but with a time limit.
    def bootstrap_within(self, user_id: str, timeout_seconds: float, fail_consumer: bool = False,
                         fail_payments: bool = False, fail_address: bool = False) -> ServiceResponse:
        """Return the combined response by the time limit, with late parts marked as timeouts."""
        _check_user_id(user_id)
        if not 0 < timeout_seconds <= threading.TIMEOUT_MAX:  # NaN and infinity fail here too
            raise ValueError("timeout_seconds must be positive and finite")
        deadline = time.monotonic() + timeout_seconds
        reasons: dict[str, str] = {}

        def start(name: str, supplier: Callable[[], ServiceResponse]) -> Future:
            return self._pools[name].submit(
                self._fetch, name, supplier, lambda: deadline - time.monotonic())

        def finish(name: str, future: Future) -> Optional[Data]:
            try:
                return future.result(timeout=max(0.0, deadline - time.monotonic()))
            except FutureTimeout:
                # A service bug can raise the same type. Only a call that is not done is late.
                if future.done() and not future.cancelled() and future.exception() is not None:
                    raise future.exception()
                future.cancel()  # drops the call if it is still queued
                reasons[name] = "timeout"
                return None

        consumer = finish("consumer", start(
            "consumer", lambda: self._consumers.getUserById(user_id, fail_consumer)))
        consumer_id = _consumer_id(consumer)
        if consumer_id is None:
            return self._consumer_failed(user_id, reasons.get("consumer", "unavailable"))

        # Both calls start before either result is awaited, so they overlap in time.
        payments_future = start(
            "payments", lambda: self._payments.getPaymentMethodsByConsumerId(consumer_id, fail_payments))
        address_future = start(
            "address", lambda: self._addresses.getAddressByConsumerId(consumer_id, fail_address))
        payments = finish("payments", payments_future)
        address = finish("address", address_future)
        return self._respond(user_id, consumer, payments, address, reasons)

    def bootstrap_summary(self, user_id: str, fail_consumer: bool = False,
                          fail_payments: bool = False, fail_address: bool = False) -> ServiceResponse:
        """Variant 2: Return the response with the smaller set of display fields."""
        full = self.bootstrap(user_id, fail_consumer, fail_payments, fail_address)
        if full.status != 200:
            return full
        body = full.data or {}
        consumer = body["consumer"] or {}
        payments = body["payments"] or {}
        address = body["address"] or {}
        errors = dict(body["errors"])

        credit: Optional[int] = None
        if body["payments"] is not None:
            try:
                credit = available_gift_credit(payments["gift_cards"])
            except ValueError:
                errors["payments"] = "invalid_data"  # the default card is still usable

        raw = address.get("address")
        return ServiceResponse(200, {
            "user_id": user_id,
            "default_card": payments.get("default_card"),
            "gift_card_credit_cents": credit,
            "address": {
                "first_name": consumer.get("first_name"),
                "last_name": consumer.get("last_name"),
                "formatted_address": " ".join(raw.split()) if isinstance(raw, str) else None,
            },
            "partial": bool(errors),
            "errors": errors,
        })

    def _fetch(self, name: str, supplier: Callable[[], ServiceResponse],
               time_left: Optional[Callable[[], float]] = None) -> Optional[Data]:
        return safe_call(supplier, self._policy, self._sleep, self._draw, time_left,
                         self._gates.get(name))

    def _consumer_failed(self, user_id: str, reason: str) -> ServiceResponse:
        if self._fatal:
            return ServiceResponse(500)
        # Without a consumer_id the other two calls cannot be made, so they are skipped.
        return self._respond(user_id, None, None, None,
                             {"consumer": reason, "payments": "skipped", "address": "skipped"})

    @staticmethod
    def _respond(user_id: str, consumer: Optional[Data], payments: Optional[Data],
                 address: Optional[Data], reasons: Mapping[str, str]) -> ServiceResponse:
        parts = {"consumer": consumer, "payments": payments, "address": address}
        errors = {name: reasons.get(name, "unavailable") for name, data in parts.items() if data is None}
        body: Data = {"user_id": user_id}
        body.update({name: _pick(name, data) for name, data in parts.items()})
        body["partial"] = bool(errors)
        body["errors"] = errors
        return ServiceResponse(200, body)
