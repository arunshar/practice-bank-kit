"""Reference solution for d007: Dasher pay behind a mock order service.

Layout: pure pay functions first, then the thin classes that do the fetching.
No pay function ever receives a service object.
"""

import json
from decimal import MAX_EMAX, MIN_EMIN, ROUND_HALF_UP, Context, Decimal
from typing import Dict, Iterable, List, Mapping, Protocol, Sequence, Tuple, Union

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


# ---------------------------------------------------------------- validation

def _is_minute(value: object) -> bool:
    # bool is a subclass of int, so True would otherwise pass as minute 1.
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _is_dasher_id(value: object) -> bool:
    return isinstance(value, str) and value.strip() != ""


def _checked_rate(rate: Rate) -> Decimal:
    if isinstance(rate, bool) or not isinstance(rate, (Decimal, int)):
        raise ValueError("a rate must be a Decimal or an int")
    exact = Decimal(rate)
    if not exact.is_finite() or exact < 0:
        raise ValueError("a rate must be finite and at least 0")
    return exact.copy_abs()  # turns -0 into 0, so no pay is ever shown as -0.00


def _records(source: Iterable, label: str) -> Iterable:
    try:
        return iter(source)
    except TypeError:
        raise ValueError(f"{label} must be a list of records: {source!r}") from None


def _context(digits: int) -> Context:
    # The default context keeps 28 digits and would round or reject longer amounts.
    return Context(prec=digits, Emin=MIN_EMIN, Emax=MAX_EMAX)


def _times_rate(minutes: int, rate: Decimal) -> Decimal:
    count = Decimal(minutes)
    digits = len(count.as_tuple().digits) + len(rate.as_tuple().digits)
    return _context(digits).multiply(count, rate)


def _checked_orders(orders: Iterable[Order]) -> List[Order]:
    checked: List[Order] = []
    for order in _records(orders, "orders"):
        if not isinstance(order, (tuple, list)) or len(order) != 2:
            raise ValueError(f"an order must be a (start, end) pair: {order!r}")
        start, end = order
        if not _is_minute(start) or not _is_minute(end) or start > end:
            raise ValueError(f"an order needs 0 <= start <= end: {order!r}")
        checked.append((start, end))
    return checked


# ------------------------------------------------------- pure pay functions

def round_to_cents(amount: Decimal) -> Decimal:
    """Return the amount with two decimals. Half a cent rounds up."""
    # Two decimals, the digits before the point, and one more for a carry.
    digits = max(amount.adjusted(), 0) + 4
    return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP, context=_context(digits))


def elapsed_minutes(orders: Iterable[Order]) -> int:
    """Return the number of minutes during which at least one order is open.

    Raise ValueError for an order that is not a pair of whole minutes with
    0 <= start <= end.
    """
    total = 0
    covered_until = 0  # every minute before this point is already counted
    for start, end in sorted(_checked_orders(orders)):
        if end > covered_until:
            # Count only the part of this order that is new.
            total += end - max(start, covered_until)
            covered_until = end
    return total


def elapsed_time_pay(orders: Iterable[Order], rate_per_minute: Rate) -> Decimal:
    """Return the exact, unrounded pay when each covered minute is paid once.

    Raise ValueError for a bad order, or for a rate that is not a finite
    Decimal or int of at least 0.
    """
    return _times_rate(elapsed_minutes(orders), _checked_rate(rate_per_minute))


def per_order_pay(activities: Iterable[Activity], base_rate: Rate = BASE_RATE) -> Decimal:
    """Return the exact, unrounded pay when every open order earns the base rate.

    Each activity is (minute, order_id, kind). They may come in any order, and
    a start counts as happening before an end in the same minute. Raise
    ValueError for a malformed activity, for an order that does not start once
    and end once with start <= end, and for a bad rate.
    """
    rate = _checked_rate(base_rate)
    checked: List[Activity] = []
    for activity in _records(activities, "activities"):
        if not isinstance(activity, (tuple, list)) or len(activity) != 3:
            raise ValueError(f"an activity must have three fields: {activity!r}")
        minute, order_id, kind = activity
        if not _is_minute(minute) or minute > MINUTES_PER_DAY:
            raise ValueError(f"the minute must be from 0 to 1440: {activity!r}")
        if not isinstance(order_id, str) or not order_id:
            raise ValueError(f"the order id must be a non-empty string: {activity!r}")
        if kind not in (ORDER_STARTED, ORDER_ENDED):
            raise ValueError(f"unknown activity kind: {activity!r}")
        checked.append((minute, order_id, kind))
    # False sorts before True, so starts come before ends in the same minute.
    checked.sort(key=lambda item: (item[0], item[2] == ORDER_ENDED))

    order_minutes = 0
    active_count = 0
    previous_minute = 0
    is_open: Dict[str, bool] = {}  # keeps ended orders too, to catch repeats
    for minute, order_id, kind in checked:
        # Pay for the time behind us at the old count, then change the count.
        order_minutes += (minute - previous_minute) * active_count
        previous_minute = minute
        if kind == ORDER_STARTED:
            if order_id in is_open:
                raise ValueError(f"order {order_id!r} started more than once")
            is_open[order_id] = True
            active_count += 1
        else:
            if not is_open.get(order_id, False):
                raise ValueError(f"order {order_id!r} ended while it was not open")
            is_open[order_id] = False
            active_count -= 1
    if active_count:
        raise ValueError("an order has no end")
    return _times_rate(order_minutes, rate)


# ------------------------------------------------------------- thin adapters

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
    """Answers pay questions for dashers whose orders live in a service."""

    def __init__(self, service: DasherService, rate_per_minute: Rate) -> None:
        """Keep the service and the rate. Raise ValueError for a bad rate."""
        self._service = service
        self._rate = _checked_rate(rate_per_minute)

    def getPay(self, dasher_id: str) -> Decimal:
        """Return this dasher's pay in dollars and cents.

        Each covered minute is paid once. Raise ValueError for a dasher id
        that is not a string or is blank. Errors from the service reach the
        caller unchanged.
        """
        if not _is_dasher_id(dasher_id):
            raise ValueError("a dasher id must be a non-blank string")
        orders = self._service.fetchOrders(dasher_id)
        return round_to_cents(elapsed_time_pay(orders, self._rate))


class PayoutEndpoint:
    """Handles POST /payout without depending on a web framework."""

    def __init__(self, upstream: ActivityService, base_rate: Rate = BASE_RATE) -> None:
        """Keep the upstream and the rate. Raise ValueError for a bad rate."""
        self._upstream = upstream
        self._rate = _checked_rate(base_rate)

    def handle(self, method: str, path: str, body: str) -> Tuple[int, Dict[str, str]]:
        """Return (status, response) for one request.

        Success is 200 with {"dasherId": id, "amount": dollars}, where dollars
        is a string with two decimals and every open order is paid. A failure
        is {"error": message} with 404 for a wrong path or an unknown dasher,
        405 for a wrong method, 400 for a bad body, and 502 when the upstream
        fails or sends bad data. The path is checked first, then the method,
        then the body.
        """
        if path != PAYOUT_PATH:
            return 404, {"error": "no such path"}
        if method != "POST":
            return 405, {"error": "use POST"}
        try:
            request = json.loads(body)
        except (TypeError, ValueError, RecursionError):
            return 400, {"error": "the body must be JSON"}
        dasher_id = request.get("dasherId") if isinstance(request, dict) else None
        if not _is_dasher_id(dasher_id):
            return 400, {"error": "dasherId must be a non-blank string"}

        try:
            activities = self._upstream.fetchActivities(dasher_id)
        except UnknownDasherError:
            return 404, {"error": "unknown dasher"}
        except UpstreamError:
            return 502, {"error": "the order service failed"}
        try:
            amount = round_to_cents(per_order_pay(activities, self._rate))
        except ValueError:
            # The caller did nothing wrong, so this must not be a 400.
            return 502, {"error": "the order service sent bad data"}
        return 200, {"dasherId": dasher_id, "amount": str(amount)}
