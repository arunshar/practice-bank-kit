"""f011: Rate limiter that reports dropped requests."""
from __future__ import annotations

import heapq
import math
import threading
import time
from collections import OrderedDict, deque
from concurrent.futures import Future
from fractions import Fraction
from numbers import Real
from typing import Any, Callable, Iterable, NamedTuple, Optional, Sequence, Union

Number = Real


class Rule(NamedTuple):
    """At most `limit` requests in any window of `window` seconds."""

    limit: int
    window: Number


DEFAULT_RULES = (Rule(3, 1), Rule(20, 10))


# ---------------------------------------------------------------- input checks

def _exact(name: str, value: object) -> Union[int, Fraction]:
    """Turn a finite number into an exact one. A float means the decimal it prints."""
    if isinstance(value, bool) or not isinstance(value, (int, float, Fraction)):
        raise ValueError(f"{name} must be a number, got {value!r}")
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{name} must be finite, got {value!r}")
        # In floats, 4.1 - 1 is a little less than 3.1, so an edge test would fail.
        return Fraction(repr(float(value)))
    return value


def _check_rules(rules: Iterable[Rule], minimum: int = 0) -> list[Rule]:
    checked = []
    for limit, window in rules:
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < minimum:
            raise ValueError(f"limit must be an integer of at least {minimum}, got {limit!r}")
        if _exact("window", window) <= 0:
            raise ValueError(f"window must be positive, got {window!r}")
        checked.append(Rule(limit, window))
    return checked


def _exact_sorted(times: Iterable[Number]) -> list[Union[int, Fraction]]:
    exact = [_exact("time", t) for t in times]
    for before, after in zip(exact, exact[1:]):
        if after < before:
            raise ValueError("request times must not decrease")
    return exact


# ---------------------------------------------------------------- base problem

class RuleLimiter:
    """Decides one request at a time. Only accepted requests count toward the rules."""

    def __init__(self, rules: Iterable[Rule] = DEFAULT_RULES) -> None:
        # Each rule keeps the accepted times that are still inside its own window.
        self._logs = [(limit, _exact("window", window), deque())
                      for limit, window in _check_rules(rules)]
        self._latest: Optional[Number] = None

    def allow(self, arrival: Number) -> bool:
        """Return True when the request is accepted, and False when it is dropped."""
        now = _exact("time", arrival)
        if self._latest is not None and now < self._latest:
            raise ValueError("request times must not decrease")
        self._latest = now
        for _, window, log in self._logs:
            while log and log[0] <= now - window:  # outside (now - window, now]
                log.popleft()
        # Check every rule before changing any log.
        if any(len(log) >= limit for limit, _, log in self._logs):
            return False
        for _, _, log in self._logs:
            log.append(now)
        return True


def dropped_requests(requests: Iterable[Number],
                     rules: Iterable[Rule] = DEFAULT_RULES) -> list[Number]:
    """Return the times of the dropped requests, in arrival order."""
    limiter = RuleLimiter(rules)
    return [arrival for arrival in requests if not limiter.allow(arrival)]


# ---------------------------------------------------------------- variant 1: count all arrivals

def dropped_counting_all(request_times: Sequence[Number],
                         rules: Iterable[Rule] = DEFAULT_RULES) -> list[Number]:
    """Return the dropped times when dropped requests also count toward the rules."""
    checked = [(limit, _exact("window", window)) for limit, window in _check_rules(rules)]
    exact = _exact_sorted(request_times)
    dropped = []
    for i, now in enumerate(exact):
        # The input is sorted, so the request `limit` places back decides the rule.
        if any(i >= limit and exact[i - limit] > now - window for limit, window in checked):
            dropped.append(request_times[i])  # one append, even if both rules break
    return dropped


# ---------------------------------------------------------------- variant 2: online limiter

class OnlineLimiter:
    """Runs handlers under several rules, from many threads, and keeps throttled ones.

    Requests take quota in the order of submission. A handler that raises uses no quota.
    """

    def __init__(self, rules: Iterable[Rule] = DEFAULT_RULES,
                 clock: Callable[[], Number] = time.monotonic) -> None:
        # Per rule: reservation id -> start time, oldest first. An OrderedDict can
        # drop the oldest entry and refund any entry in O(1).
        self._logs = [(limit, window, OrderedDict())
                      for limit, window in _check_rules(rules, minimum=1)]
        self._clock = clock
        self._latest: Optional[Number] = None
        self._next_id = 0
        self._waiting: deque[tuple[Callable[[], Any], Future]] = deque()
        self._lock = threading.Lock()

    def submit(self, handler: Callable[[], Any]) -> Future:
        """Queue the handler, start whatever may start now, and return its Future."""
        if not callable(handler):
            raise ValueError("handler must be callable")
        future: Future = Future()
        with self._lock:
            self._waiting.append((handler, future))
        self.run_ready()
        return future

    def run_ready(self) -> int:
        """Run waiting handlers while the rules allow it, and return how many ran."""
        ran = 0
        while True:
            with self._lock:  # check and reserve are one step
                if not self._waiting or self._blocked_until(self._now()):
                    return ran
                handler, future = self._waiting.popleft()
                if not future.set_running_or_notify_cancel():
                    continue  # the caller cancelled it while it waited
                ticket = self._reserve()
            # The handler runs outside the lock, so a slow one blocks nobody.
            ran += 1
            try:
                result = handler()
            except BaseException as error:
                self._refund(ticket)
                future.set_exception(error)
                if not isinstance(error, Exception):
                    raise  # for example KeyboardInterrupt
            else:
                future.set_result(result)
            # The loop checks the queue again, and so it sees any refund.

    def next_wakeup(self) -> Optional[Number]:
        """Return when the first waiting request may start, or None if none waits."""
        with self._lock:
            if not self._waiting:
                return None
            now = self._now()
            return max(self._blocked_until(now), default=now)

    def run_until_idle(self, sleep: Callable[[Number], None] = time.sleep) -> None:
        """Sleep and run handlers until no request waits."""
        while (wakeup := self.next_wakeup()) is not None:
            sleep(max(0, wakeup - self._clock()))
            self.run_ready()

    # The caller holds the lock for the next three helpers.

    def _now(self) -> Number:
        now = self._clock()
        if self._latest is None or now > self._latest:
            self._latest = now
        return self._latest  # never goes back, so the logs stay in order

    def _blocked_until(self, now: Number) -> list[Number]:
        """Drop expired entries and return one release time for each full rule."""
        releases = []
        for limit, window, log in self._logs:
            while log and next(iter(log.values())) + window <= now:
                log.popitem(last=False)
            if len(log) >= limit:
                releases.append(next(iter(log.values())) + window)
        return releases

    def _reserve(self) -> int:
        self._next_id += 1
        for _, _, log in self._logs:
            log[self._next_id] = self._latest
        return self._next_id

    def _refund(self, ticket: int) -> None:
        with self._lock:
            for _, _, log in self._logs:
                log.pop(ticket, None)  # it may have expired already


# ---------------------------------------------------------------- out-of-order arrivals

def dropped_with_reordering(arrivals: Iterable[Number], max_delay: Number,
                            rules: Iterable[Rule] = DEFAULT_RULES
                            ) -> tuple[list[Number], list[Number]]:
    """Return (dropped, late) for event times that can come out of order.

    A request is late when its time is more than `max_delay` below the largest time
    seen so far. Late requests are refused and use no quota. The rules see the other
    requests in time order, and `dropped` is in time order too.
    """
    delay = _exact("max_delay", max_delay)
    if delay < 0:
        raise ValueError(f"max_delay must not be negative, got {max_delay!r}")
    limiter = RuleLimiter(rules)
    dropped: list[Number] = []
    late: list[Number] = []
    buffer: list[tuple[Union[int, Fraction], int, Number]] = []
    largest: Optional[Number] = None

    def release(watermark: Optional[Number]) -> None:
        while buffer and (watermark is None or buffer[0][0] <= watermark):
            arrival = heapq.heappop(buffer)[2]
            if not limiter.allow(arrival):
                dropped.append(arrival)

    for order, arrival in enumerate(arrivals):
        now = _exact("time", arrival)
        largest = now if largest is None else max(largest, now)
        if now < largest - delay:
            late.append(arrival)
            continue
        heapq.heappush(buffer, (now, order, arrival))
        release(largest - delay)  # nothing older than this can still be accepted
    release(None)
    return dropped, late


# ---------------------------------------------------------------- follow-up: smoothed rate

def dropped_by_token_bucket(requests: Iterable[Number], capacity: int,
                            refill_rate: Number) -> list[Number]:
    """Return the dropped times for a bucket that is full at the first request.

    Tokens return at `refill_rate` per second, up to `capacity`. An accepted request
    takes one whole token.
    """
    if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 1:
        raise ValueError(f"capacity must be an integer of at least 1, got {capacity!r}")
    rate = _exact("refill_rate", refill_rate)
    if rate <= 0:
        raise ValueError(f"refill_rate must be positive, got {refill_rate!r}")
    originals = list(requests)
    exact = _exact_sorted(originals)
    dropped = []
    tokens: Number = capacity
    previous = exact[0] if exact else 0
    for original, now in zip(originals, exact):
        tokens = min(capacity, tokens + (now - previous) * rate)
        previous = now
        if tokens >= 1:
            tokens -= 1
        else:
            dropped.append(original)
    return dropped
