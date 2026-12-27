"""c040: route applications to exchanges and alert on overload."""

from collections import OrderedDict, deque
from typing import Deque, Dict, List, NamedTuple, Optional, Set


class Alert(NamedTuple):
    """One alert: the exchange, the time it was raised, and the window count then."""

    exchange: str
    time: int
    count: int


def _check_int(value: int, name: str, minimum: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}")


def _check_name(value: str, name: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string")


class ExchangeRouter:
    """Keep application subscriptions and report exchanges that gain too many.

    The window at time t covers times s with t - window < s <= t.
    With live_only=False, every new subscription in the window counts.
    With live_only=True, an unsubscribe removes that subscription from the count.
    With cooldown=None, an alert is raised when a new subscription moves the count
    from at most limit to above limit.
    With an integer cooldown, an alert is raised when a new subscription leaves the
    count above limit and the last alert for that exchange is at least cooldown old.
    Bad arguments raise ValueError and change nothing.
    """

    def __init__(
        self,
        limit: int,
        window: int,
        live_only: bool = False,
        cooldown: Optional[int] = None,
    ) -> None:
        _check_int(limit, "limit", 1)
        _check_int(window, "window", 1)
        if cooldown is not None:
            _check_int(cooldown, "cooldown", 0)
        self._limit = limit
        self._window = window
        self._live_only = live_only
        self._cooldown = cooldown
        self._now = 0
        # The routing table is stored in both directions.
        self._apps_by_exchange: Dict[str, Set[str]] = {}
        self._exchanges_by_app: Dict[str, Set[str]] = {}
        # Per exchange: entry id -> time, oldest first. The id is the app name when
        # live_only is set, so an unsubscribe can find its entry. Otherwise the id
        # is a serial number, so repeat sign-ups by one app stay separate.
        self._recent: Dict[str, "OrderedDict[object, int]"] = {}
        self._serial = 0
        self._last_alert: Dict[str, int] = {}

    def subscribe(self, app: str, exchange: str, time: int) -> Optional[Alert]:
        """Subscribe app to exchange. Return the alert this raises, or None.

        A pair that is already subscribed stays as it is, and the result is None.
        """
        _check_name(app, "app")
        _check_name(exchange, "exchange")
        self._advance(time)
        apps = self._apps_by_exchange.setdefault(exchange, set())
        if app in apps:
            return None
        apps.add(app)
        self._exchanges_by_app.setdefault(app, set()).add(exchange)

        before = self._drop_expired(exchange)
        self._serial += 1
        key: object = app if self._live_only else self._serial
        self._recent.setdefault(exchange, OrderedDict())[key] = time
        count = before + 1
        if not self._should_alert(exchange, time, count):
            return None
        self._last_alert[exchange] = time
        return Alert(exchange, time, count)

    def unsubscribe(self, app: str, exchange: str, time: int) -> bool:
        """End a subscription. Return False when the pair was not subscribed."""
        _check_name(app, "app")
        _check_name(exchange, "exchange")
        self._advance(time)
        apps = self._apps_by_exchange.get(exchange)
        if apps is None or app not in apps:
            return False
        apps.remove(app)
        if not apps:
            del self._apps_by_exchange[exchange]
        exchanges = self._exchanges_by_app[app]
        exchanges.remove(exchange)
        if not exchanges:
            del self._exchanges_by_app[app]
        if self._live_only and exchange in self._recent:
            # The entry may have expired already, so a missing key is fine.
            self._recent[exchange].pop(app, None)
        return True

    def apps_of(self, exchange: str) -> List[str]:
        """Return the apps now subscribed to exchange, in sorted order."""
        _check_name(exchange, "exchange")
        return sorted(self._apps_by_exchange.get(exchange, ()))

    def exchanges_of(self, app: str) -> List[str]:
        """Return the exchanges that app is now subscribed to, in sorted order."""
        _check_name(app, "app")
        return sorted(self._exchanges_by_app.get(app, ()))

    def recent_count(self, exchange: str, time: int) -> int:
        """Return the window count of exchange at the given time."""
        _check_name(exchange, "exchange")
        self._advance(time)
        return self._drop_expired(exchange)

    def _advance(self, time: int) -> None:
        _check_int(time, "time", 0)
        if time < self._now:
            raise ValueError("time must not go backwards")
        self._now = time

    def _drop_expired(self, exchange: str) -> int:
        """Remove entries outside the window at the current time; return the rest."""
        recent = self._recent.get(exchange)
        if recent is None:
            return 0
        cutoff = self._now - self._window
        while recent and next(iter(recent.values())) <= cutoff:
            recent.popitem(last=False)
        if not recent:
            del self._recent[exchange]
            return 0
        return len(recent)

    def _should_alert(self, exchange: str, time: int, count: int) -> bool:
        if self._cooldown is None:
            # Each call adds one, so the crossing is exactly this value.
            return count == self._limit + 1
        if count <= self._limit:
            return False
        last = self._last_alert.get(exchange)
        return last is None or time - last >= self._cooldown


class BurstDetector:
    """Report overload for one exchange, given only its arrival times.

    The window at time t covers times s with t - window < s <= t.
    """

    def __init__(self, limit: int, window: int) -> None:
        _check_int(limit, "limit", 1)
        _check_int(window, "window", 1)
        self._limit = limit
        self._window = window
        # Only the newest limit + 1 earlier arrivals can affect the answer.
        self._latest: Deque[int] = deque(maxlen=limit + 1)

    def record(self, time: int) -> bool:
        """Record one arrival. Return True when it moves the count above limit.

        The result is False when the count was above limit just before this arrival.
        A negative time or a time before the last arrival raises ValueError.
        """
        _check_int(time, "time", 0)
        latest = self._latest
        if latest and time < latest[-1]:
            raise ValueError("time must not go backwards")
        cutoff = time - self._window
        # The count before this arrival equals limit when the limit-th newest is
        # inside the window and the one before it is absent or outside.
        crossed = (
            len(latest) >= self._limit
            and latest[-self._limit] > cutoff
            and (len(latest) == self._limit or latest[0] <= cutoff)
        )
        latest.append(time)
        return crossed
