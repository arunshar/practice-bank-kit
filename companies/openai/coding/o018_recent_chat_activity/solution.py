"""Recent message counts and active chats from an event stream."""
from __future__ import annotations

import heapq
import json
from collections import deque
from typing import Any, Callable

DEFAULT_WINDOW_MINUTES = 15
INTERACT = "interact"
END = "end"

_Pair = tuple[int, int]  # (user_id, chat_id)
_Key = tuple[int, int]   # (minute, arrival number)


def _check_whole(name: str, value: Any) -> None:
    """Raise ValueError unless value is an integer of at least 0."""
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be an integer of at least 0, got {value!r}")


def _check_event(user_id: int, chat_id: int, timestamp: int) -> None:
    _check_whole("user_id", user_id)
    _check_whole("chat_id", chat_id)
    _check_whole("timestamp", timestamp)


def _check_type(event_type: str) -> None:
    if event_type not in (INTERACT, END):
        raise ValueError(f"unknown event type: {event_type!r}")


def _check_order(timestamp: int, latest: int | None) -> None:
    if latest is not None and timestamp < latest:
        raise ValueError(f"timestamp {timestamp} is earlier than {latest}")


def _subtract(totals: dict[Any, int], key: Any, amount: int) -> None:
    """Lower one total, and delete the key when nothing is left."""
    left = totals[key] - amount
    if left:
        totals[key] = left
    else:
        del totals[key]  # a zero entry would keep a dead chat in memory


class RecentMessageCounter:
    """Part 1: recent message counts for events that arrive in time order."""

    def __init__(self, window_minutes: int = DEFAULT_WINDOW_MINUTES) -> None:
        _check_whole("window_minutes", window_minutes)
        self._window = window_minutes
        self._latest: int | None = None
        self._totals: dict[_Pair, int] = {}  # messages of each pair inside the window
        # One (minute, {pair: count}) bucket per minute that had messages, oldest first.
        self._buckets: deque[tuple[int, dict[_Pair, int]]] = deque()

    def process_event(self, user_id: int, chat_id: int, timestamp: int) -> None:
        """Record one message. Raise ValueError for bad input or an earlier timestamp."""
        _check_event(user_id, chat_id, timestamp)
        _check_order(timestamp, self._latest)
        self._latest = timestamp
        while self._buckets and self._buckets[0][0] < timestamp - self._window:
            _, expired = self._buckets.popleft()
            for pair, count in expired.items():
                _subtract(self._totals, pair, count)
        if not self._buckets or self._buckets[-1][0] != timestamp:
            self._buckets.append((timestamp, {}))
        bucket = self._buckets[-1][1]
        pair = (user_id, chat_id)
        bucket[pair] = bucket.get(pair, 0) + 1
        self._totals[pair] = self._totals.get(pair, 0) + 1

    def get_count(self, user_id: int, chat_id: int) -> int:
        """Return the number of recent messages of this user in this chat, or 0."""
        _check_whole("user_id", user_id)
        _check_whole("chat_id", chat_id)
        return self._totals.get((user_id, chat_id), 0)


class ActiveChatTracker:
    """Part 2: active chats per user for events that arrive in time order.

    With allow_reopen=True, an "interact" after an "end" makes the chat active again.
    With allow_reopen=False, a chat that has ended is never active again.
    """

    def __init__(self, window_minutes: int = DEFAULT_WINDOW_MINUTES,
                 allow_reopen: bool = True) -> None:
        _check_whole("window_minutes", window_minutes)
        self._window = window_minutes
        self._allow_reopen = allow_reopen
        self._latest: int | None = None
        self._last_interact: dict[_Pair, int] = {}  # active pairs only
        self._active: dict[int, int] = {}           # user -> number of active chats
        self._buckets: deque[tuple[int, set[_Pair]]] = deque()
        self._ended: set[_Pair] = set()             # used only when reopening is off

    def _deactivate(self, pair: _Pair) -> None:
        del self._last_interact[pair]
        _subtract(self._active, pair[0], 1)

    def process_event(self, user_id: int, chat_id: int, timestamp: int, event_type: str) -> None:
        """Record one event. Raise ValueError for bad input or an earlier timestamp."""
        _check_event(user_id, chat_id, timestamp)
        _check_type(event_type)
        _check_order(timestamp, self._latest)
        self._latest = timestamp
        while self._buckets and self._buckets[0][0] < timestamp - self._window:
            minute, pairs = self._buckets.popleft()
            for old_pair in pairs:
                # A different minute means that the chat was refreshed, closed or reopened.
                if self._last_interact.get(old_pair) == minute:
                    self._deactivate(old_pair)

        pair = (user_id, chat_id)
        if event_type == END:
            if pair in self._last_interact:
                self._deactivate(pair)
            if not self._allow_reopen:
                self._ended.add(pair)
            return
        if pair in self._ended:
            return
        if pair not in self._last_interact:
            self._active[user_id] = self._active.get(user_id, 0) + 1
        self._last_interact[pair] = timestamp
        if not self._buckets or self._buckets[-1][0] != timestamp:
            self._buckets.append((timestamp, set()))
        self._buckets[-1][1].add(pair)

    def get_active_chat_cnt(self, user_id: int) -> int:
        """Return the number of active chats of this user, or 0 for an unknown user."""
        _check_whole("user_id", user_id)
        return self._active.get(user_id, 0)


class _MinuteBuckets:
    """Buckets keyed by minute for events in any order, with the newest time seen."""

    def __init__(self, window_minutes: int, new_bucket: Callable[[], Any]) -> None:
        _check_whole("window_minutes", window_minutes)
        self._window = window_minutes
        self._new_bucket = new_bucket
        self._latest = 0  # minutes start at 0, so this start value expires nothing
        self._by_minute: dict[int, Any] = {}
        self._minutes: list[int] = []  # min-heap of the keys of _by_minute

    def advance(self, minute: int) -> list[tuple[int, Any]]:
        """Move the newest time forward if needed, and return the expired buckets."""
        self._latest = max(self._latest, minute)
        expired = []
        while self._minutes and self._minutes[0] < self._latest - self._window:
            oldest = heapq.heappop(self._minutes)
            expired.append((oldest, self._by_minute.pop(oldest)))
        return expired

    def bucket(self, minute: int) -> Any | None:
        """Return the bucket of a minute, or None when the minute is already too old."""
        if minute < self._latest - self._window:
            return None
        if minute not in self._by_minute:
            self._by_minute[minute] = self._new_bucket()
            heapq.heappush(self._minutes, minute)
        return self._by_minute[minute]


class LateMessageCounter:
    """Part 3: the same answers as Part 1 when events may arrive in any time order."""

    def __init__(self, window_minutes: int = DEFAULT_WINDOW_MINUTES) -> None:
        self._buckets = _MinuteBuckets(window_minutes, dict)
        self._totals: dict[_Pair, int] = {}

    def process_event(self, user_id: int, chat_id: int, timestamp: int) -> None:
        """Record one message with any timestamp of at least 0."""
        _check_event(user_id, chat_id, timestamp)
        for _, expired in self._buckets.advance(timestamp):
            for pair, count in expired.items():
                _subtract(self._totals, pair, count)
        bucket = self._buckets.bucket(timestamp)
        if bucket is None:
            return  # the newest time never falls, so this message can never become recent
        pair = (user_id, chat_id)
        bucket[pair] = bucket.get(pair, 0) + 1
        self._totals[pair] = self._totals.get(pair, 0) + 1

    def get_count(self, user_id: int, chat_id: int) -> int:
        """Return the number of recent messages of this user in this chat, or 0."""
        _check_whole("user_id", user_id)
        _check_whole("chat_id", chat_id)
        return self._totals.get((user_id, chat_id), 0)


class LateActiveChatTracker:
    """Part 3: active chats per user when events may arrive in any time order.

    Events of one chat take effect in timestamp order. Events with equal timestamps
    take effect in arrival order.
    """

    def __init__(self, window_minutes: int = DEFAULT_WINDOW_MINUTES) -> None:
        self._buckets = _MinuteBuckets(window_minutes, set)
        self._arrivals = 0
        # The newest event of each type for each pair, by (minute, arrival number).
        self._newest: dict[str, dict[_Pair, _Key]] = {INTERACT: {}, END: {}}
        self._active: dict[int, int] = {}

    def _is_active(self, pair: _Pair) -> bool:
        interact = self._newest[INTERACT].get(pair)
        end = self._newest[END].get(pair)
        return interact is not None and (end is None or interact > end)

    def _refresh(self, pair: _Pair, was_active: bool) -> None:
        """Adjust the total of the user after the state of one pair has changed."""
        is_active = self._is_active(pair)
        if is_active and not was_active:
            self._active[pair[0]] = self._active.get(pair[0], 0) + 1
        elif was_active and not is_active:
            _subtract(self._active, pair[0], 1)

    def process_event(self, user_id: int, chat_id: int, timestamp: int, event_type: str) -> None:
        """Record one event with any timestamp of at least 0."""
        _check_event(user_id, chat_id, timestamp)
        _check_type(event_type)
        for minute, pairs in self._buckets.advance(timestamp):
            for old_pair in pairs:
                was_active = self._is_active(old_pair)
                for newest in self._newest.values():
                    if old_pair in newest and newest[old_pair][0] == minute:
                        del newest[old_pair]
                self._refresh(old_pair, was_active)
        bucket = self._buckets.bucket(timestamp)
        if bucket is None:
            return  # an expired "end" could only cancel interactions that expired too
        pair = (user_id, chat_id)
        bucket.add(pair)
        self._arrivals += 1
        key = (timestamp, self._arrivals)
        newest = self._newest[event_type]
        if pair not in newest or key > newest[pair]:
            was_active = self._is_active(pair)
            newest[pair] = key
            self._refresh(pair, was_active)

    def get_active_chat_cnt(self, user_id: int) -> int:
        """Return the number of active chats of this user, or 0 for an unknown user."""
        _check_whole("user_id", user_id)
        return self._active.get(user_id, 0)


class PairAnchoredCounter:
    """Variant: the window ends at the newest message of the same (user, chat) pair."""

    def __init__(self, window_minutes: int = DEFAULT_WINDOW_MINUTES) -> None:
        _check_whole("window_minutes", window_minutes)
        self._window = window_minutes
        self._groups: dict[_Pair, deque[list[int]]] = {}  # pair -> [minute, count] groups
        self._totals: dict[_Pair, int] = {}

    def process_event(self, user_id: int, chat_id: int, timestamp: int) -> None:
        """Record one message. Raise ValueError when it is earlier than the pair's last one."""
        _check_event(user_id, chat_id, timestamp)
        pair = (user_id, chat_id)
        groups = self._groups.get(pair)
        if groups is None:
            groups = self._groups[pair] = deque()
        else:
            _check_order(timestamp, groups[-1][0])
        while groups and groups[0][0] < timestamp - self._window:
            self._totals[pair] -= groups.popleft()[1]
        if groups and groups[-1][0] == timestamp:
            groups[-1][1] += 1
        else:
            groups.append([timestamp, 1])
        self._totals[pair] = self._totals.get(pair, 0) + 1

    def get_count(self, user_id: int, chat_id: int) -> int:
        """Return the pair's messages in the window that ends at its own newest message."""
        _check_whole("user_id", user_id)
        _check_whole("chat_id", chat_id)
        return self._totals.get((user_id, chat_id), 0)


def _run(text: str, handlers: dict[str, tuple[int, Callable[..., int | None]]]) -> list[int]:
    """Run each operation through its handler and collect the results that are not None."""
    try:
        data = json.loads(text)  # a JSONDecodeError is already a ValueError
    except RecursionError as error:
        raise ValueError("the document is nested too deeply") from error
    if not isinstance(data, dict) or not isinstance(data.get("operations"), list):
        raise ValueError('expected an object with an "operations" array')
    results: list[int] = []
    for operation in data["operations"]:
        if not isinstance(operation, list) or not operation or not isinstance(operation[0], str):
            raise ValueError(f"bad operation: {operation!r}")
        name, *arguments = operation
        if name not in handlers or len(arguments) != handlers[name][0]:
            raise ValueError(f"bad operation: {operation!r}")
        result = handlers[name][1](*arguments)
        if result is not None:
            results.append(result)
    return results


def run_message_operations(text: str) -> list[int]:
    """Return the query results, in order, for a Part 1 JSON document.

    The operations are ["process", user_id, chat_id, timestamp] and
    ["get_recent_message", user_id, chat_id].
    """
    counter = RecentMessageCounter()
    return _run(text, {"process": (3, counter.process_event),
                       "get_recent_message": (2, counter.get_count)})


def run_chat_operations(text: str) -> list[int]:
    """Return the query results, in order, for a Part 2 JSON document.

    The operations are ["process_event", user_id, chat_id, timestamp, event_type] and
    ["get_active_chat_cnt", user_id].
    """
    tracker = ActiveChatTracker()
    return _run(text, {"process_event": (4, tracker.process_event),
                       "get_active_chat_cnt": (1, tracker.get_active_chat_cnt)})


if __name__ == "__main__":
    import sys

    # Usage: python3 solution.py messages|chats < input.json
    chosen = {"messages": run_message_operations, "chats": run_chat_operations}[sys.argv[1]]
    print(json.dumps(chosen(sys.stdin.read()), separators=(",", ":")))
