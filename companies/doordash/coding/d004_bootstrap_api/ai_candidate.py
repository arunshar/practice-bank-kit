"""Bootstrap endpoint that merges the consumer, payments and address services.

Every downstream call goes through `safe_call`, which owns the retry rules. The service
class only decides the call order and builds the response body.
"""
from __future__ import annotations

import random
import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor, wait
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Optional

Data = dict[str, Any]
Supplier = Callable[[], "ServiceResponse"]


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

    def delay_after(self, attempt: int, jitter: float) -> float:
        """Return the wait after the given attempt, counted from 1."""
        return jitter * min(self.max_delay, self.first_delay * 2 ** (attempt - 1))


def _is_retryable(status: int) -> bool:
    return status in (408, 429) or 500 <= status < 600


class ServiceGate:
    """Thread-safe circuit breaker for one downstream service."""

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
        self._opened_at: Optional[float] = None
        self._trial_running = False

    def may_call(self) -> bool:
        """Return True when the caller may contact the service now."""
        with self._lock:
            if self._opened_at is None:
                return True
            if self._trial_running:
                return False
            elapsed = self._clock() - self._opened_at
            if elapsed <= self._cooldown:
                return False
            self._trial_running = True
            return True

    def report(self, status: int) -> None:
        """Record the status of a call that may_call allowed."""
        failed = _is_retryable(status)
        with self._lock:
            if self._opened_at is None:
                self._failures = self._failures + 1 if failed else 0
                if self._failures >= self._threshold:
                    self._opened_at = self._clock()
            elif self._trial_running:
                self._trial_running = False
                self._failures = 0
                self._opened_at = self._clock() if failed else None


def safe_call(
    supplier: Supplier,
    policy: RetryPolicy = RetryPolicy(),
    sleep: Callable[[float], None] = time.sleep,
    draw: Callable[[], float] = random.random,
    time_left: Optional[Callable[[], float]] = None,
    gate: Optional[ServiceGate] = None,
) -> Optional[Data]:
    """Return the data of a successful call, or None when the service stays unavailable."""
    for attempt in range(1, policy.max_attempts + 1):
        if gate is not None and not gate.may_call():
            return None

        status = 500
        try:
            response = supplier()
            status = response.status
        finally:
            if gate is not None:
                gate.report(status)

        if status == 200:
            return response.data if isinstance(response.data, dict) else None
        if not _is_retryable(status) or attempt == policy.max_attempts:
            return None

        delay = policy.delay_after(attempt, draw())
        if time_left is not None and delay >= time_left():
            return None
        sleep(delay)
    return None


def available_gift_credit(gift_cards: list[Data]) -> int:
    """Return the total balance in cents over the active gift cards."""
    if not isinstance(gift_cards, list):
        raise ValueError("gift_cards must be a list")
    total = 0
    for card in gift_cards:
        if not isinstance(card, dict):
            raise ValueError("each gift card must be an object")
        active, balance = card.get("active"), card.get("balance_cents")
        if not isinstance(active, bool):
            raise ValueError("active must be a boolean")
        if isinstance(balance, bool) or not isinstance(balance, int) or balance < 0:
            raise ValueError("balance_cents must be a non-negative integer")
        total += balance if active else 0
    return total


_FIELDS: dict[str, tuple[str, ...]] = {
    "consumer": ("consumer_id", "first_name", "last_name", "email", "roles"),
    "payments": ("default_card", "gift_cards"),
    "address": ("address_id", "address", "lat", "lng"),
}

_WORKERS_PER_SERVICE = 4


def _validate_user_id(user_id: str) -> None:
    if not isinstance(user_id, str) or not user_id.strip():
        raise ValueError("user_id must be a non-empty string")


def _extract_consumer_id(consumer: Optional[Data]) -> Any:
    """Return the id that payments and address need, or None when it is unusable."""
    if consumer is None:
        return None
    return consumer.get("consumer_id") or None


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
        self._consumer_failure_is_fatal = consumer_failure_is_fatal
        self._sleep = sleep
        self._draw = draw
        self._gates = dict(gates or {})
        self._pools = {name: ThreadPoolExecutor(max_workers=_WORKERS_PER_SERVICE)
                       for name in _FIELDS}

    def close(self) -> None:
        """Release the worker threads without waiting for running calls."""
        for pool in self._pools.values():
            pool.shutdown(wait=False)

    def bootstrap(self, user_id: str, fail_consumer: bool = False,
                  fail_payments: bool = False, fail_address: bool = False) -> ServiceResponse:
        """Return the combined response for one user."""
        _validate_user_id(user_id)
        consumer = self._fetch(
            "consumer", lambda: self._consumers.getUserById(user_id, fail_consumer))
        consumer_id = _extract_consumer_id(consumer)
        if consumer_id is None:
            return self._without_consumer(user_id, "unavailable")

        payments = self._fetch(
            "payments",
            lambda: self._payments.getPaymentMethodsByConsumerId(consumer_id, fail_payments))
        address = self._fetch(
            "address",
            lambda: self._addresses.getAddressByConsumerId(consumer_id, fail_address))
        return self._build(user_id, consumer, payments, address)

    def bootstrap_within(self, user_id: str, timeout_seconds: float, fail_consumer: bool = False,
                         fail_payments: bool = False, fail_address: bool = False) -> ServiceResponse:
        """Return the combined response within the time limit.

        Payments and address run at the same time. A part that is late is null and is
        marked as a timeout.
        """
        _validate_user_id(user_id)
        if not 0 < timeout_seconds <= threading.TIMEOUT_MAX:
            raise ValueError("timeout_seconds must be positive and finite")
        deadline = time.monotonic() + timeout_seconds
        reasons: dict[str, str] = {}

        def submit(name: str, supplier: Supplier) -> Future:
            remaining = deadline - time.monotonic()
            return self._pools[name].submit(self._fetch, name, supplier, lambda: remaining)

        def collect(name: str, future: Future) -> Optional[Data]:
            wait([future], timeout=max(0.0, deadline - time.monotonic()))
            if future.done():
                return future.result()
            future.cancel()
            reasons[name] = "timeout"
            return None

        consumer = collect("consumer", submit(
            "consumer", lambda: self._consumers.getUserById(user_id, fail_consumer)))
        consumer_id = _extract_consumer_id(consumer)
        if consumer_id is None:
            return self._without_consumer(user_id, reasons.get("consumer", "unavailable"))

        payments_future = submit(
            "payments",
            lambda: self._payments.getPaymentMethodsByConsumerId(consumer_id, fail_payments))
        address_future = submit(
            "address",
            lambda: self._addresses.getAddressByConsumerId(consumer_id, fail_address))
        payments = collect("payments", payments_future)
        address = collect("address", address_future)
        return self._build(user_id, consumer, payments, address, reasons)

    def bootstrap_summary(self, user_id: str, fail_consumer: bool = False,
                          fail_payments: bool = False, fail_address: bool = False) -> ServiceResponse:
        """Return the response with the smaller set of display fields."""
        full = self.bootstrap(user_id, fail_consumer, fail_payments, fail_address)
        if full.status != 200 or full.data is None:
            return full

        consumer = full.data["consumer"] or {}
        address = full.data["address"] or {}
        payments = full.data["payments"]
        errors = dict(full.data["errors"])

        default_card, credit = None, None
        if payments is not None:
            default_card = payments["default_card"]
            try:
                credit = available_gift_credit(payments["gift_cards"])
            except ValueError:
                errors["payments"] = "invalid_data"

        raw_address = address.get("address")
        formatted = " ".join(raw_address.split()) if isinstance(raw_address, str) else None
        return ServiceResponse(200, {
            "user_id": user_id,
            "default_card": default_card,
            "gift_card_credit_cents": credit,
            "address": {
                "first_name": consumer.get("first_name"),
                "last_name": consumer.get("last_name"),
                "formatted_address": formatted,
            },
            "partial": bool(errors),
            "errors": errors,
        })

    def _fetch(self, name: str, supplier: Supplier,
               time_left: Optional[Callable[[], float]] = None) -> Optional[Data]:
        return safe_call(supplier, self._policy, self._sleep, self._draw,
                         time_left, self._gates.get(name))

    def _without_consumer(self, user_id: str, reason: str) -> ServiceResponse:
        if self._consumer_failure_is_fatal:
            return ServiceResponse(500)
        return self._build(user_id, None, None, None,
                           {"consumer": reason, "payments": "skipped", "address": "skipped"})

    @staticmethod
    def _build(user_id: str, consumer: Optional[Data], payments: Optional[Data],
               address: Optional[Data], reasons: Optional[Mapping[str, str]] = None) -> ServiceResponse:
        reasons = reasons or {}
        body: Data = {"user_id": user_id}
        errors: dict[str, str] = {}
        for name, data in (("consumer", consumer), ("payments", payments), ("address", address)):
            if data is None:
                body[name] = None
                errors[name] = reasons.get(name, "unavailable")
            else:
                body[name] = {field: data.get(field) for field in _FIELDS[name]}
        body["partial"] = bool(errors)
        body["errors"] = errors
        return ServiceResponse(200, body)
