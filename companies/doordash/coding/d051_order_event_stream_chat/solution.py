"""d051: server and client logic of a live event page, modeled in Python.

The Next.js code that uses the same rules is in solution.md.
"""
from __future__ import annotations

import json
import threading
from bisect import insort
from collections import deque
from itertools import islice
from typing import Any

RELOAD_FRAME = "event: reload\ndata: {}\n\n"
"""SSE block that tells a client to drop the events it shows. The retained ones follow it."""

_DIGITS = "0123456789"

Event = dict[str, Any]


def format_frame(event: Event) -> str:
    """Return one event as an SSE block: an id line, one data line with JSON, a blank line."""
    # The block has no "event:" line, so a browser delivers it to EventSource.onmessage.
    # json.dumps escapes CR and LF, so the JSON always fits on one data line.
    data = json.dumps(event, separators=(",", ":"))
    return f"id: {event['id']}\ndata: {data}\n\n"


def parse_last_event_id(value: str | None) -> int | None:
    """Return the id in a Last-Event-ID value, or None unless it is 1 to 18 ASCII digits."""
    # str.isdigit would also accept other digit characters. int() would accept "+1" and " 1".
    # The length cap keeps a huge header from reaching int(), which rejects very long input.
    if not value or len(value) > 18 or any(ch not in _DIGITS for ch in value):
        return None
    return int(value)


class Connection:
    """One open stream. Create it with EventStore.connect."""

    def __init__(self, store: EventStore, pending: list[str]) -> None:
        self._store = store
        self._pending = pending

    def frames(self) -> list[str]:
        """Return the SSE blocks to write now, in order. Each block is returned once."""
        with self._store._lock:
            out, self._pending = self._pending, []
        return out

    def close(self) -> None:
        """Stop receiving events and drop unwritten blocks. Calling twice is allowed."""
        with self._store._lock:
            self._store._connections.discard(self)
            self._pending = []


class EventStore:
    """Events in memory for one server process."""

    def __init__(self, retention: int | None = None) -> None:
        """Keep at most `retention` newest events, or all of them when it is None."""
        if retention is not None and retention < 1:
            raise ValueError("retention must be at least 1")
        self._events: deque[Event] = deque(maxlen=retention)
        self._newest_id = 0
        self._connections: set[Connection] = set()
        # One lock covers both "create" and "connect". Without it, an event created while a
        # client connects could be missed or sent twice.
        self._lock = threading.Lock()

    @property
    def connection_count(self) -> int:
        """Return the number of connections that are still open."""
        with self._lock:
            return len(self._connections)

    def create(self, event_type: str, message: str) -> Event:
        """Store a new event, send it to open connections and return a copy of it."""
        for name, value in (("type", event_type), ("message", message)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        with self._lock:
            self._newest_id += 1
            event = {"id": self._newest_id, "type": event_type, "message": message}
            self._events.append(event)
            frame = format_frame(event)
            for connection in self._connections:
                connection._pending.append(frame)
            return dict(event)

    def history(self) -> list[Event]:
        """Return copies of the retained events, oldest first."""
        with self._lock:
            return [dict(event) for event in self._events]

    def connect(self, last_event_id: int | None = None) -> Connection:
        """Open a connection that first holds what a client with this last id lacks.

        None means a new client, which gets every retained event. RELOAD_FRAME comes first
        when the store cannot continue from last_event_id.
        """
        if last_event_id is not None and last_event_id < 0:
            raise ValueError("last_event_id must not be negative")
        with self._lock:
            pending: list[str] = []
            missing = len(self._events)
            if last_event_id is not None:
                oldest_id = self._newest_id - len(self._events) + 1
                if last_event_id > self._newest_id or last_event_id + 1 < oldest_id:
                    pending.append(RELOAD_FRAME)
                else:
                    # Ids are consecutive, so this is the number of events after the last id.
                    missing = self._newest_id - last_event_id
            # Read from the newest end, so a short gap costs little on a long history.
            newest_first = list(islice(reversed(self._events), missing))
            pending.extend(format_frame(event) for event in reversed(newest_first))
            connection = Connection(self, pending)
            self._connections.add(connection)
            return connection


def handle_request(store: EventStore, method: str, path: str, body: Any = None) -> dict[str, Any]:
    """Serve the two REST calls on /api/events and return {"status": ..., "body": ...}.

    `body` is the parsed JSON of the request.
    """
    if path != "/api/events":
        return {"status": 404, "body": {"error": "not found"}}
    if method == "GET":
        return {"status": 200, "body": store.history()}
    if method != "POST":
        return {"status": 405, "body": {"error": "method not allowed"}}
    if not isinstance(body, dict):
        return {"status": 400, "body": {"error": "body must be a JSON object"}}
    try:
        event = store.create(body.get("type"), body.get("message"))
    except ValueError as error:
        return {"status": 400, "body": {"error": str(error)}}
    return {"status": 201, "body": event}


class Feed:
    """What the event page shows: the events and the connection status."""

    def __init__(self) -> None:
        self.status = "connecting"
        self._ids: list[int] = []
        self._by_id: dict[int, Event] = {}

    @property
    def last_id(self) -> int | None:
        """Return the greatest id shown, or None when nothing is shown."""
        return self._ids[-1] if self._ids else None

    def add(self, event: Event) -> bool:
        """Show an event unless its id is already shown. Return True if it was new."""
        event_id = event["id"]
        if type(event_id) is not int or event_id < 1:
            raise ValueError("event id must be a positive integer")
        if event_id in self._by_id:
            return False
        self._by_id[event_id] = dict(event)
        insort(self._ids, event_id)  # an append at the end in the usual case
        return True

    def events(self) -> list[Event]:
        """Return the shown events, smallest id first."""
        return [dict(self._by_id[event_id]) for event_id in self._ids]

    def clear(self) -> None:
        """Drop every shown event. Call this when the server asks for a reload."""
        self._ids.clear()
        self._by_id.clear()

    def opened(self) -> None:
        """Record that the stream is open."""
        self.status = "live"

    def failed(self, permanent: bool = False) -> None:
        """Record a stream error. `permanent` means that no automatic retry will happen."""
        self.status = "closed" if permanent else "reconnecting"


class ChatState:
    """What the chat component shows: messages, a sending flag and an error."""

    def __init__(self) -> None:
        self.messages: list[dict[str, str]] = []
        self.sending = False
        self.error: str | None = None
        self._request_id = 0

    def _start(self) -> int:
        self._request_id += 1
        self.sending = True
        self.error = None
        return self._request_id

    def submit(self, text: str) -> int | None:
        """Add the user's message. Return a request id, or None if the send is refused."""
        text = text.strip()
        if not text or self.sending:
            return None
        self.messages.append({"role": "user", "text": text})
        return self._start()

    def retry(self) -> int | None:
        """Ask again after a failure. Return a new request id, or None if nothing failed."""
        if self.error is None or self.sending:
            return None
        return self._start()

    def _is_current(self, request_id: int) -> bool:
        return self.sending and request_id == self._request_id

    def resolve(self, request_id: int, reply: str) -> None:
        """Show the reply of the current request. Ignore any other request."""
        if self._is_current(request_id):
            self.messages.append({"role": "assistant", "text": reply})
            self.sending = False

    def reject(self, request_id: int, reason: str) -> None:
        """Show the failure of the current request. Ignore any other request."""
        if self._is_current(request_id):
            self.error = reason
            self.sending = False


def mock_reply(messages: list[dict[str, str]]) -> str:
    """Return a reply labeled "[mock]" that repeats the newest user message."""
    for message in reversed(messages):
        if message["role"] == "user":
            return f"[mock] You said: {message['text']}"
    raise ValueError("there is no user message to answer")
