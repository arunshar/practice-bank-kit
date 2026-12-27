"""w020: core logic of an autocomplete search box with a debounce."""
from __future__ import annotations

import sys
from collections.abc import Iterable, Iterator, Sequence
from typing import Optional

Event = tuple[int, str]  # (time in ms, full text in the box)
Search = tuple[int, str]  # (time in ms, text that was searched)

_ASCII_DIGITS = frozenset("0123456789")


def _check_int(name: str, value: int, minimum: int) -> None:
    """Raise ValueError unless value is a real integer of at least minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}, got {value!r}")


def _check_query(query: str) -> None:
    if not isinstance(query, str) or any(char.isspace() for char in query):
        raise ValueError(f"query must be a string without whitespace, got {query!r}")


def _checked(events: Iterable[Event]) -> Iterator[Event]:
    """Yield the events and reject bad times, bad order and bad queries."""
    previous = -1
    for time, query in events:
        _check_int("time", time, 0)
        if time <= previous:
            raise ValueError(f"times must strictly increase: {time} follows {previous}")
        _check_query(query)
        previous = time
        yield time, query


def debounce_searches(delay: int, events: Iterable[Event]) -> list[Search]:
    """Return the (trigger_time, query) pair of every search that runs, in order.

    An event at exactly the planned time of a search cancels that search.
    Raise ValueError for a delay below 1, for times that are negative or do
    not strictly increase, and for a query that contains whitespace.
    """
    _check_int("delay", delay, 1)
    searches: list[Search] = []
    pending: Optional[Search] = None  # at most one search is planned at a time
    for time, query in _checked(events):
        # Strictly less: on a tie the new input is handled first and cancels.
        if pending is not None and pending[0] < time:
            searches.append(pending)
        pending = (time + delay, query)
    if pending is not None:
        searches.append(pending)  # nothing can cancel the last one
    return searches


def _parse_number(token: str) -> int:
    # str.isdigit and int() accept digits of other scripts, so check by hand.
    if not token or any(char not in _ASCII_DIGITS for char in token):
        raise ValueError(f"expected a non-negative number, got {token!r}")
    return int(token)


def run_simulation(text: str) -> str:
    """Return the output text for an input in the text form of the question.

    The input holds delay, then n, then n lines "time query". The result has
    one line "trigger_time query" per search and no newline at the end. A line
    for an empty query holds only the time. Raise ValueError for bad input.
    """
    lines = [line.rstrip("\r") for line in text.split("\n")]
    while lines and not lines[-1].strip():
        lines.pop()
    if len(lines) < 2:
        raise ValueError("the input needs a delay line and a count line")
    delay = _parse_number(lines[0].strip())
    count = _parse_number(lines[1].strip())
    if len(lines) != 2 + count:
        raise ValueError(f"expected {count} event lines, got {len(lines) - 2}")

    events: list[Event] = []
    for line in lines[2:]:
        time_token, _, query = line.partition(" ")
        events.append((_parse_number(time_token), query))
    return "\n".join(
        f"{time} {query}" if query else str(time)
        for time, query in debounce_searches(delay, events)
    )


def searches_with_max_wait(
    delay: int, max_wait: int, events: Iterable[Event]
) -> list[Search]:
    """Return the searches when no input may wait longer than max_wait.

    A search runs delay ms after the latest input or max_wait ms after the
    first input that no search has covered, whichever comes first. An event at
    exactly that time is handled before the search. Raise ValueError for bad
    events, for a delay below 1 and for a max_wait below delay.
    """
    _check_int("delay", delay, 1)
    _check_int("max_wait", max_wait, delay)
    searches: list[Search] = []
    forced_time: Optional[int] = None  # None means that no input is uncovered
    pending: Search = (0, "")
    for time, query in _checked(events):
        if forced_time is not None and pending[0] < time:
            searches.append(pending)
            forced_time = None
        if forced_time is None:
            forced_time = time + max_wait
        pending = (min(time + delay, forced_time), query)
    if forced_time is not None:
        searches.append(pending)
    return searches


def displayed_results(
    delay: int, events: Iterable[Event], latencies: Sequence[int]
) -> list[Search]:
    """Return the (arrival_time, query) pair of every response that is shown.

    latencies[i] is the response time of search i in ms. A response is dropped
    when a newer search has run before its arrival or at the same time. Raise
    ValueError for bad events, for a negative latency, or when the number of
    latencies differs from the number of searches.
    """
    searches = debounce_searches(delay, events)
    if len(latencies) != len(searches):
        raise ValueError(f"expected {len(searches)} latencies, got {len(latencies)}")
    shown: list[Search] = []
    for index, ((sent, query), latency) in enumerate(zip(searches, latencies)):
        _check_int("latency", latency, 0)
        arrival = sent + latency
        is_last = index + 1 == len(searches)
        if is_last or arrival < searches[index + 1][0]:
            shown.append((arrival, query))
    return shown


class DebouncedSearchBox:
    """A search box that receives its input one event at a time.

    Raise ValueError for a delay below 1.
    """

    def __init__(self, delay: int) -> None:
        _check_int("delay", delay, 1)
        self._delay = delay
        self._now = -1
        self._pending: Optional[Search] = None

    def _check_time(self, time: int) -> None:
        _check_int("time", time, 0)
        if time <= self._now:
            raise ValueError(f"time must be larger than {self._now}, got {time}")

    def on_input(self, time: int, query: str) -> Optional[Search]:
        """Record new text and return the search that ran before time, or None.

        A search planned for exactly this time is canceled. Raise ValueError,
        and change nothing, for a bad query or a time that is not larger than
        the time of the previous call.
        """
        self._check_time(time)
        _check_query(query)
        fired = self._pending  # the old plan either ran already or is canceled
        if fired is not None and fired[0] >= time:
            fired = None
        self._pending = (time + self._delay, query)
        self._now = time
        return fired

    def advance_to(self, time: int) -> Optional[Search]:
        """Return the search that ran up to and including time, or None.

        The caller promises that all input up to time was delivered. Raise
        ValueError, and change nothing, for a time that is not larger than the
        time of the previous call.
        """
        self._check_time(time)
        self._now = time
        fired = self._pending
        if fired is None or fired[0] > time:
            return None
        self._pending = None
        return fired


if __name__ == "__main__":
    print(run_simulation(sys.stdin.read()))
