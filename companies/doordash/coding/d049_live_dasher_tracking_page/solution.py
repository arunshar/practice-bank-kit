"""d049: live dasher tracking. A Python model of the state, wire format, server and client."""
from __future__ import annotations

import json
import re
from collections import OrderedDict
from typing import Any, Callable, Iterable
from urllib.parse import quote

STATUSES = ("assigned", "picked_up", "delivered")
MAX_ID = 1_000_000_000
ASCII_DIGITS = frozenset("0123456789")
LINE_END = re.compile(r"\r\n|\r|\n")


def _check_order_id(order_id: Any) -> None:
    if not isinstance(order_id, str) or not 1 <= len(order_id) <= 100:
        raise ValueError("order_id must be a string of 1 to 100 characters")


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _check_event(event: Any) -> None:
    _check_body(event)
    if type(event["id"]) is not int or not 1 <= event["id"] <= MAX_ID:
        raise ValueError("id must be an integer from 1 to 1000000000")


def _check_body(event: Any) -> None:
    if not isinstance(event, dict):
        raise ValueError("an event must be an object")
    if not {"id", "order_id", "lat", "lng", "status"} <= event.keys():
        raise ValueError("an event is missing a field")
    _check_order_id(event["order_id"])
    for key, limit in (("lat", 90), ("lng", 180)):
        # NaN fails both comparisons, so the range test rejects it too.
        if not _is_number(event[key]) or not -limit <= event[key] <= limit:
            raise ValueError(f"{key} is out of range")
    if event["status"] not in STATUSES:
        raise ValueError("unknown status")


# ---- 1. The state ---------------------------------------------------------

def initial_state(order_id: str) -> dict:
    """Return the state of a page that has received nothing."""
    _check_order_id(order_id)
    return {"order_id": order_id, "last_event_id": 0, "location": None, "status": "waiting"}


def apply_event(state: dict, event: dict) -> dict:
    """Return the next state, or the same state object when the event is ignored."""
    _check_event(event)
    if event["order_id"] != state["order_id"] or event["id"] <= state["last_event_id"]:
        return state
    # A new object, so a UI framework can detect the change by identity.
    return {
        "order_id": state["order_id"],
        "last_event_id": event["id"],
        "location": {"lat": event["lat"], "lng": event["lng"]},
        "status": event["status"],
    }


def reduce_events(order_id: str, events: Iterable[dict]) -> dict:
    """Return the state after all events, taken in the order given."""
    state = initial_state(order_id)
    for event in events:
        state = apply_event(state, event)
    return state


def _load_json(text: str) -> Any:
    try:
        return json.loads(text)  # JSONDecodeError is a ValueError
    except RecursionError:
        raise ValueError("the JSON is nested too deeply") from None


def run(input_text: str) -> str:
    """Return the final state as compact JSON for the JSON request in input_text."""
    request = _load_json(input_text)
    if not isinstance(request, dict) or not isinstance(request.get("events"), list):
        raise ValueError("the input needs order_id and an events array")
    state = reduce_events(request.get("order_id"), request["events"])
    return json.dumps(state, separators=(",", ":"), ensure_ascii=False)


# ---- Variants -------------------------------------------------------------

class OpaqueIdTracker:
    """Variant 1: Return states for a stream whose ids are unordered strings."""

    def __init__(self, order_id: str, capacity: int) -> None:
        if type(capacity) is not int or capacity < 1:
            raise ValueError("capacity must be an integer of at least 1")
        self.state = initial_state(order_id)
        self._capacity = capacity
        self._seen: OrderedDict[str, None] = OrderedDict()  # oldest applied id first

    def apply(self, event: dict) -> dict:
        """Return the state after this event."""
        _check_body(event)
        event_id = event["id"]
        if not isinstance(event_id, str) or not 1 <= len(event_id) <= 100:
            raise ValueError("id must be a string of 1 to 100 characters")
        if event["order_id"] != self.state["order_id"] or event_id in self._seen:
            return self.state
        # Without ordered ids, the status is the only evidence that an event is old.
        current = self.state["status"]
        if current != "waiting" and STATUSES.index(event["status"]) < STATUSES.index(current):
            return self.state
        self._seen[event_id] = None
        if len(self._seen) > self._capacity:
            self._seen.popitem(last=False)
        self.state = {
            "order_id": self.state["order_id"],
            "last_event_id": event_id,
            "location": {"lat": event["lat"], "lng": event["lng"]},
            "status": event["status"],
        }
        return self.state


def reduce_many(order_ids: Iterable[str], events: Iterable[dict]) -> dict[str, dict]:
    """Variant 2: Return the final state of every tracked order."""
    states = {order_id: initial_state(order_id) for order_id in order_ids}
    for event in events:
        _check_event(event)
        state = states.get(event["order_id"])
        if state is not None:
            states[event["order_id"]] = apply_event(state, event)
    return states


# ---- 2. The wire format ---------------------------------------------------

def format_sse(event: dict) -> str:
    """Return the SSE frame for one event, including the closing blank line."""
    _check_event(event)
    data = {key: event[key] for key in ("order_id", "lat", "lng", "status")}
    # json.dumps escapes newlines, so the data always fits on one line.
    body = json.dumps(data, separators=(",", ":"))
    return f"id: {event['id']}\nevent: location\ndata: {body}\n\n"


class SSEParser:
    """Turns pieces of stream text into complete messages."""

    def __init__(self) -> None:
        self._rest = ""  # the unfinished last line
        self._data: list[str] = []
        self._event = ""
        self._id = ""
        self._at_start = True
        self._skip_lf = False  # the last piece ended with CR

    def feed(self, chunk: str) -> list[dict]:
        """Return the messages that this piece of text completes."""
        if not chunk:
            return []
        if self._at_start:
            chunk = chunk.removeprefix("\ufeff")
            self._at_start = False
        if self._skip_lf and chunk.startswith("\n"):
            chunk = chunk[1:]  # second half of a CR LF that was cut in two
        self._skip_lf = chunk.endswith("\r")
        lines = LINE_END.split(self._rest + chunk)
        self._rest = lines.pop()
        messages: list[dict] = []
        for line in lines:
            self._take(line, messages)
        return messages

    def _take(self, line: str, messages: list[dict]) -> None:
        if not line:
            if self._data:
                messages.append({"event": self._event or "message",
                                 "data": "\n".join(self._data), "id": self._id})
            self._data, self._event = [], ""
            return
        if line.startswith(":"):
            return  # a comment, often used as a heartbeat
        field, _, value = line.partition(":")
        value = value.removeprefix(" ")
        if field == "data":
            self._data.append(value)
        elif field == "event":
            self._event = value
        elif field == "id" and "\0" not in value:
            self._id = value


def _parse_id(text: Any) -> int:
    # str.isdigit also accepts non-ASCII digits, so compare against the ten ASCII ones.
    if not isinstance(text, str) or not 1 <= len(text) <= 10 or not set(text) <= ASCII_DIGITS:
        raise ValueError("an id must be ASCII digits")
    number = int(text)
    if number > MAX_ID:
        raise ValueError("id is too large")
    return number


def to_event(message: dict) -> dict | None:
    """Return the event object for a location message, or None for other messages."""
    if message["event"] != "location":
        return None
    data = _load_json(message["data"])
    if not isinstance(data, dict):
        raise ValueError("data must be a JSON object")
    event = {**data, "id": _parse_id(message["id"])}  # the SSE id wins over a data field
    _check_event(event)
    return event


# ---- 3. The server side ---------------------------------------------------

def parse_last_event_id(header: str | None) -> int:
    """Return the id that the Last-Event-ID header names, or 0 when there is none."""
    if header is None or header == "":
        return 0
    return _parse_id(header)


def replay_after(log: Iterable[dict], order_id: str, last_event_id: int) -> list[dict]:
    """Return this order's events with an id above last_event_id, lowest id first."""
    _check_order_id(order_id)
    if type(last_event_id) is not int or not 0 <= last_event_id <= MAX_ID:
        raise ValueError("last_event_id must be an integer from 0 to 1000000000")
    missed = [e for e in log if e["order_id"] == order_id and e["id"] > last_event_id]
    return sorted(missed, key=lambda e: e["id"])


# ---- 4. The client --------------------------------------------------------

class TrackingClient:
    """Keeps the connection state and the delivery state of one tracking page."""

    def __init__(self, order_id: str, connect: Callable[..., Any]) -> None:
        self.state = initial_state(order_id)
        self.connection = "waiting"
        self.rejected = 0
        self._connect = connect
        self._stream: Any = None
        self._generation = 0  # callbacks of older streams carry an older number

    def start(self) -> None:
        """Open the stream, unless one is open or the delivery is finished."""
        if self._stream is None and self.state["status"] != "delivered":
            self.connection = "waiting"
            self._open(resume=self.state["last_event_id"])

    def retry(self) -> None:
        """Open a new stream after the old one failed for good."""
        if self.connection == "failed":
            self.connection = "reconnecting"
            self._open(resume=self.state["last_event_id"])

    def switch_order(self, order_id: str) -> None:
        """Show another order, and drop everything that belongs to the old one."""
        if order_id == self.state["order_id"]:
            return
        fresh = initial_state(order_id)  # validates before anything is torn down
        was_open = self._stream is not None
        self._drop()
        self.state, self.connection, self.rejected = fresh, "waiting", 0
        if was_open:
            self.start()

    def close(self) -> None:
        """Close the stream. Calling it twice is safe."""
        self._drop()
        self.connection = "closed"

    def _drop(self) -> None:
        self._generation += 1
        stream, self._stream = self._stream, None
        if stream is not None:
            stream.close()

    def _open(self, resume: int) -> None:
        self._generation += 1
        mine = self._generation
        url = f"/api/orders/{quote(self.state['order_id'], safe='')}/tracking"
        if resume:
            url += f"?last_event_id={resume}"

        def on_open() -> None:
            if mine == self._generation:
                self.connection = "connected"

        def on_message(message: dict) -> None:
            if mine == self._generation:
                self._receive(message)

        def on_error(closed: bool) -> None:
            if mine != self._generation:
                return
            if closed:
                self._drop()
                self.connection = "failed"
            else:
                self.connection = "reconnecting"  # the same stream retries by itself

        self._stream = self._connect(url, on_open, on_message, on_error)

    def _receive(self, message: dict) -> None:
        try:
            event = to_event(message)
        except ValueError:
            self.rejected += 1
            return
        if event is None:
            return
        self.state = apply_event(self.state, event)
        if self.state["status"] == "delivered":
            self.close()


if __name__ == "__main__":
    import sys

    print(run(sys.stdin.read()))
