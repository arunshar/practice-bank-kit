"""Dasher pay: pure pay calculations, an order-service client and a payout endpoint.

The pay functions take plain records and a rate, so they run without any
service. The classes at the bottom fetch the data and format the result.
"""

import json
from decimal import MAX_EMAX, MIN_EMIN, ROUND_HALF_UP, Context, Decimal
from typing import Dict, Iterable, List, Mapping, Protocol, Sequence, Set, Tuple, Union

Order = Tuple[int, int]             # (start minute, end minute)
Activity = Tuple[int, str, str]     # (minute, order id, kind)
Rate = Union[Decimal, int]

ORDER_STARTED = "started"
ORDER_ENDED = "ended"
MINUTES_PER_DAY = 1440
BASE_RATE = Decimal("0.3")
PAYOUT_PATH = "/payout"


class UnknownDasherError(Exception):
    """Raised by a service that has no record of the dasher."""


class UpstreamError(Exception):
    """Raised by a service that could not answer."""


class DasherService(Protocol):
    """What DasherPayClient needs from an order service."""

    def fetchOrders(self, dasher_id: str) -> Sequence[Order]:
        """Return the finished orders of this dasher as (start, end) pairs."""
        ...


class ActivityService(Protocol):
    """What PayoutEndpoint needs from the upstream endpoint."""

    def fetchActivities(self, dasher_id: str) -> Sequence[Activity]:
        """Return one day of (minute, order_id, kind) records for this dasher."""
        ...


# ------------------------------------------------------------------ helpers

def _is_minute(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _is_dasher_id(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _validate_rate(rate: Rate) -> Decimal:
    if isinstance(rate, bool) or not isinstance(rate, (Decimal, int)):
        raise ValueError("rate must be a Decimal or an int")
    value = Decimal(rate)
    if not value.is_finite() or value < 0:
        raise ValueError("rate must be finite and non-negative")
    return value.copy_abs()


def _to_list(records: Iterable, name: str) -> List:
    try:
        return list(records)
    except TypeError:
        raise ValueError(f"{name} must be iterable, got {records!r}") from None


def _exact_context(digits: int) -> Context:
    return Context(prec=digits, Emin=MIN_EMIN, Emax=MAX_EMAX)


def _multiply(minutes: int, rate: Decimal) -> Decimal:
    """Multiply with enough precision to keep every digit."""
    count = Decimal(minutes)
    digits = len(count.as_tuple().digits) + len(rate.as_tuple().digits)
    return _exact_context(digits).multiply(count, rate)


def _validate_orders(orders: Iterable[Order]) -> List[Order]:
    valid: List[Order] = []
    for order in _to_list(orders, "orders"):
        if not isinstance(order, (tuple, list)) or len(order) != 2:
            raise ValueError(f"expected a (start, end) pair, got {order!r}")
        start, end = order
        if not (_is_minute(start) and _is_minute(end)) or end < start:
            raise ValueError(f"expected 0 <= start <= end, got {order!r}")
        valid.append((start, end))
    return valid


def _validate_activities(activities: Iterable[Activity]) -> List[Activity]:
    valid: List[Activity] = []
    for activity in _to_list(activities, "activities"):
        if not isinstance(activity, (tuple, list)) or len(activity) != 3:
            raise ValueError(f"expected (minute, order_id, kind), got {activity!r}")
        minute, order_id, kind = activity
        if not _is_minute(minute) or minute > MINUTES_PER_DAY:
            raise ValueError(f"minute out of range: {activity!r}")
        if not isinstance(order_id, str) or not order_id:
            raise ValueError(f"order id must be a non-empty string: {activity!r}")
        if kind not in (ORDER_STARTED, ORDER_ENDED):
            raise ValueError(f"unknown kind: {activity!r}")
        valid.append((minute, order_id, kind))
    return valid


# ---------------------------------------------------------------- pay rules

def round_to_cents(amount: Decimal) -> Decimal:
    """Round to two decimals, with half a cent rounding up."""
    digits = max(amount.adjusted(), 0) + 4
    return amount.quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP, context=_exact_context(digits)
    )


def elapsed_minutes(orders: Iterable[Order]) -> int:
    """Return the number of minutes with at least one open order.

    Orders are swept by start time, and each one adds the minutes that the
    sweep has not covered yet. Runs in O(n log n).
    """
    total = 0
    covered_until = 0
    for start, end in sorted(_validate_orders(orders)):
        total += max(0, end - max(start, covered_until))
        covered_until = end
    return total


def elapsed_time_pay(orders: Iterable[Order], rate_per_minute: Rate) -> Decimal:
    """Return the exact pay when each covered minute is paid once."""
    rate = _validate_rate(rate_per_minute)
    return _multiply(elapsed_minutes(orders), rate)


def per_order_pay(activities: Iterable[Activity], base_rate: Rate = BASE_RATE) -> Decimal:
    """Return the exact pay when every open order earns the base rate.

    Sweeps the activities in time order and charges each stretch of time at
    the number of orders open during it. Runs in O(n log n).
    """
    rate = _validate_rate(base_rate)
    events = sorted(_validate_activities(activities), key=lambda a: (a[0], a[2]))

    order_minutes = 0
    previous_minute = 0
    seen: Set[str] = set()
    open_orders: Set[str] = set()
    for minute, order_id, kind in events:
        order_minutes += (minute - previous_minute) * len(open_orders)
        previous_minute = minute
        if kind == ORDER_STARTED:
            if order_id in seen:
                raise ValueError(f"order {order_id!r} started more than once")
            seen.add(order_id)
            open_orders.add(order_id)
        else:
            if order_id not in open_orders:
                raise ValueError(f"order {order_id!r} ended but was not open")
            open_orders.remove(order_id)
    if open_orders:
        raise ValueError(f"orders without an end: {sorted(open_orders)}")
    return _multiply(order_minutes, rate)


# ----------------------------------------------------- services and adapters

class MockDasherService:
    """An in-memory stand-in for the real order service."""

    def __init__(self, orders_by_dasher: Mapping[str, Sequence[Order]]) -> None:
        """Keep a copy of the orders of each known dasher."""
        self._orders = {key: list(value) for key, value in orders_by_dasher.items()}

    def fetchOrders(self, dasher_id: str) -> List[Order]:
        """Return a new list of this dasher's orders.

        Raise UnknownDasherError when the dasher is not known.
        """
        if dasher_id not in self._orders:
            raise UnknownDasherError(dasher_id)
        return list(self._orders[dasher_id])


class DasherPayClient:
    """Computes a dasher's pay from the orders held by a service."""

    def __init__(self, service: DasherService, rate_per_minute: Rate) -> None:
        self._service = service
        self._rate = _validate_rate(rate_per_minute)

    def getPay(self, dasher_id: str) -> Decimal:
        """Return the pay in dollars and cents. Service errors propagate."""
        if not _is_dasher_id(dasher_id):
            raise ValueError("dasher id must be a non-blank string")
        orders = self._service.fetchOrders(dasher_id)
        return round_to_cents(elapsed_time_pay(orders, self._rate))


class PayoutEndpoint:
    """Framework-free handler for POST /payout."""

    def __init__(self, upstream: ActivityService, base_rate: Rate = BASE_RATE) -> None:
        self._upstream = upstream
        self._rate = _validate_rate(base_rate)
        self._amounts: Dict[str, str] = {}

    def handle(self, method: str, path: str, body: str) -> Tuple[int, Dict[str, str]]:
        """Return (status, response) for one request."""
        if path != PAYOUT_PATH:
            return 404, {"error": "not found"}
        if method != "POST":
            return 405, {"error": "method not allowed"}
        try:
            payload = json.loads(body)
        except (TypeError, ValueError, RecursionError):
            return 400, {"error": "body must be valid JSON"}
        dasher_id = payload.get("dasherId") if isinstance(payload, dict) else None
        if not _is_dasher_id(dasher_id):
            return 400, {"error": "dasherId must be a non-blank string"}

        if dasher_id not in self._amounts:
            try:
                activities = self._upstream.fetchActivities(dasher_id)
            except UnknownDasherError:
                return 404, {"error": "unknown dasher"}
            except UpstreamError:
                return 502, {"error": "upstream request failed"}
            try:
                amount = round_to_cents(per_order_pay(activities, self._rate))
            except ValueError:
                return 502, {"error": "upstream returned invalid data"}
            self._amounts[dasher_id] = str(amount)
        return 200, {"dasherId": dasher_id, "amount": self._amounts[dasher_id]}
