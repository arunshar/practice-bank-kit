"""j017: Request replay integration.

The reported task needs only the first group:

load_requests         reads the requests from a JSON file
replay_unchanged      sends them as they are and returns the statuses
requests_that_hold    shows which requests contain the old id
response_id           takes the new id out of the first response
replace_in_url        puts the new id into a URL path
replace_in_body       puts the new id into a JSON body
replay_with_new_id    does all of it in order

The second group belongs to the variants:

parse_log, find_failures, replay    a log with recorded responses
http_transport                      a send function for a real HTTP server
replay_template                     requests that mark their ids with placeholders

Every replay function takes a `send` function (Request -> Response), so the
same logic runs against a real server or against a fake one in a test.
"""

from __future__ import annotations

import http.client
import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from string import punctuation
from typing import Any, Callable, Iterator, Mapping, Optional, Sequence
from urllib.parse import quote, unquote

OK = "ok"
FAILED = "failed"
BLOCKED = "blocked"


@dataclass(frozen=True)
class Request:
    """One HTTP request. body is a JSON value, or None for no body."""

    method: str
    path: str
    body: Any = None


@dataclass(frozen=True)
class Response:
    """One HTTP response. body is a JSON value, or None for no body."""

    status: int
    body: Any = None


@dataclass(frozen=True)
class Recorded:
    """One log entry: a request and the response it got when it was recorded."""

    request: Request
    response: Response


@dataclass(frozen=True)
class Step:
    """What happened to one request of a replay.

    request is the request that was sent, or the original one when blocked.
    response is None when blocked, and when the connection broke.
    outcome is OK, FAILED or BLOCKED.
    """

    index: int
    request: Request
    response: Optional[Response]
    outcome: str


@dataclass
class ReplayResult:
    """steps has one Step per log entry. id_map maps a recorded id to its new id."""

    steps: list[Step] = field(default_factory=list)
    id_map: dict[str, str] = field(default_factory=dict)

    def indices(self, outcome: str) -> list[int]:
        """Return the indices of the steps with this outcome, in order."""
        return [step.index for step in self.steps if step.outcome == outcome]


Send = Callable[[Request], Response]


def _map_strings(value: Any, change: Callable[[str], Any]) -> Any:
    """Return a copy of a JSON value with change() applied to each string value.

    Object keys stay as they are, and the input is never modified.
    """
    root = [value]
    stack: list[tuple[Any, Any]] = [(root, 0)]
    while stack:
        container, key = stack.pop()
        item = container[key]
        if isinstance(item, str):
            container[key] = change(item)
        elif isinstance(item, dict):
            container[key] = copy = dict(item)
            stack.extend((copy, child) for child in copy)
        elif isinstance(item, list):
            container[key] = copy = list(item)
            stack.extend((copy, child) for child in range(len(copy)))
    return root[0]


# ---------------------------------------------------------------------------
# The reported task
# ---------------------------------------------------------------------------

# Scheme and host, then the path, then the query string and the fragment.
# Each part may be empty, so the pattern fits every string.
_URL = re.compile(r"((?:[A-Za-z][A-Za-z0-9+.-]*://[^/?#]*)?)([^?#]*)(.*)", re.DOTALL)


def _check_old_id(old: object) -> None:
    if not isinstance(old, str) or not old:  # "" would match the empty piece before a slash
        raise ValueError(f"the old id must be a non-empty string, got {old!r}")


def _segments(url: str) -> list[str]:
    return _URL.fullmatch(url).group(2).split("/")  # type: ignore[union-attr]


def _strings(value: Any) -> Iterator[str]:
    """Yield every string value of a JSON value, in no fixed order."""
    stack = [value]
    while stack:
        item = stack.pop()
        if isinstance(item, str):
            yield item
        elif isinstance(item, dict):
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)


def load_requests(file_name: str) -> list[Request]:
    """Return the requests stored in a JSON file, in order.

    The file holds an array of objects with method, url and an optional body. Raise
    ValueError when it holds anything else, and OSError when it cannot be read.
    """
    with open(file_name, encoding="utf-8") as file:
        try:
            rows = json.load(file)
        except (ValueError, RecursionError) as error:
            raise ValueError(f"the file is not readable JSON: {error}") from error
    if not isinstance(rows, list):
        raise ValueError("the file must hold a JSON array")
    requests = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ValueError(f"request {index} must be an object")
        method, url = row.get("method"), row.get("url")
        if not isinstance(method, str) or not method or not isinstance(url, str) or not url:
            raise ValueError(f"request {index} needs a method and a url")
        requests.append(Request(method, url, row.get("body")))
    return requests


def replay_unchanged(requests: Sequence[Request], send: Send) -> list[int]:
    """Part 1: Return the status of each request when all are sent exactly as given."""
    return [send(request).status for request in requests]


def replace_in_url(url: str, old: str, new: str) -> str:
    """Return the URL with new in place of each path segment that equals old.

    Segments are compared after percent-decoding, and new is percent-encoded. The host,
    the query string and longer segments stay as they are. Raise ValueError for an empty old.
    """
    _check_old_id(old)
    host, _, rest = _URL.fullmatch(url).groups()  # type: ignore[union-attr]
    parts = [quote(new, safe="") if unquote(part) == old else part for part in _segments(url)]
    return host + "/".join(parts) + rest


def replace_in_body(body: Any, old: str, new: str) -> Any:
    """Return a copy of a JSON body with new in place of each string value that equals old.

    Keys, numbers and longer strings stay as they are. Raise ValueError for an empty old.
    """
    _check_old_id(old)
    return _map_strings(body, lambda text: new if text == old else text)


def requests_that_hold(requests: Sequence[Request], old_id: str) -> list[int]:
    """Part 1: Return the indices of the requests with old_id in the URL path or in the body.

    The id must be a whole path segment or a whole string value. Raise ValueError for an
    empty old_id.
    """
    _check_old_id(old_id)
    return [
        index
        for index, request in enumerate(requests)
        if old_id in map(unquote, _segments(request.path)) or old_id in _strings(request.body)
    ]


def response_id(response: Response, id_field: str = "id") -> str:
    """Part 2: Return the id that a successful response holds in its top-level id_field.

    The body can be JSON text or an already parsed value. Raise ValueError when the
    status is not 200 to 299 or the body holds no non-empty string in that field.
    """
    if not 200 <= response.status <= 299:
        raise ValueError(f"the response has status {response.status}, so its body is an error")
    body = response.body
    if isinstance(body, (str, bytes)):
        try:
            body = json.loads(body)
        except (ValueError, RecursionError) as error:
            raise ValueError(f"the response body is not readable JSON: {error}") from error
    value = body.get(id_field) if isinstance(body, dict) else None
    if not isinstance(value, str) or not value:
        raise ValueError(f"the response body has no usable {id_field!r}")
    return value


def replay_with_new_id(
    requests: Sequence[Request], send: Send, old_id: str, id_field: str = "id"
) -> list[int]:
    """Part 3: Return the status of each request when old_id is replaced after the first one.

    The first request is sent as given, and its response supplies the new id. The given
    requests are not modified. Raise ValueError for an empty old_id, and when the first
    response has no usable id.
    """
    _check_old_id(old_id)
    statuses: list[int] = []
    new_id: Optional[str] = None
    for request in requests:
        if new_id is not None:
            request = Request(
                request.method,
                replace_in_url(request.path, old_id, new_id),
                replace_in_body(request.body, old_id, new_id),
            )
        response = send(request)
        statuses.append(response.status)
        if new_id is None:
            new_id = response_id(response, id_field)
    return statuses


# ---------------------------------------------------------------------------
# Variants 1 and 2: a log with recorded responses
# ---------------------------------------------------------------------------


def _read_request(raw: Any, where: str) -> Request:
    if not isinstance(raw, dict):
        raise ValueError(f"{where}: the request must be an object")
    method, path = raw.get("method"), raw.get("path")
    if not isinstance(method, str) or not method:
        raise ValueError(f"{where}: method must be a non-empty string")
    if not isinstance(path, str) or not path.startswith("/"):
        raise ValueError(f"{where}: path must be a string that starts with /")
    return Request(method, path, raw.get("body"))


def parse_log(text: str) -> list[Recorded]:
    """Return the entries of a JSON log, in order.

    Raise ValueError when the text is not JSON or an entry has a bad shape.
    """
    try:
        raw_entries = json.loads(text)
    except (json.JSONDecodeError, RecursionError) as error:
        raise ValueError(f"the log is not readable JSON: {error}") from error
    if not isinstance(raw_entries, list):
        raise ValueError("the log must be a JSON array")

    entries = []
    for index, raw in enumerate(raw_entries):
        where = f"entry {index}"
        if not isinstance(raw, dict) or not isinstance(raw.get("response"), dict):
            raise ValueError(f"{where}: request and response objects are required")
        request = _read_request(raw.get("request"), where)
        status = raw["response"].get("status")
        # bool is a subclass of int, so True must be turned away by name.
        if isinstance(status, bool) or not isinstance(status, int) or not 100 <= status <= 599:
            raise ValueError(f"{where}: status must be an integer from 100 to 599")
        entries.append(Recorded(request, Response(status, raw["response"].get("body"))))
    return entries


def _try_send(send: Send, request: Request) -> Optional[Response]:
    """Send one request. A broken connection or a timeout gives None."""
    try:
        return send(request)
    except OSError:  # covers ConnectionError, TimeoutError and URLError
        return None


def find_failures(log: Sequence[Recorded], send: Send) -> list[int]:
    """Variant 1: Return the indices whose live status differs from the recorded status.

    Every request is sent exactly as recorded, in order.
    """
    failures = []
    for index, entry in enumerate(log):
        live = _try_send(send, entry.request)
        if live is None or live.status != entry.response.status:
            failures.append(index)
    return failures


_ID = re.compile(r"[A-Za-z0-9_-]+")
# In a URL, %20 is one escaped character, so its digits must not join an id.
_PATH_PIECE = re.compile(r"%[0-9A-Fa-f]{2}|[A-Za-z0-9_-]+")


def _is_id(value: Any) -> bool:
    return isinstance(value, str) and _ID.fullmatch(value) is not None


def _pair_ids(
    recorded: Any, live: Any, id_fields: Sequence[str]
) -> Iterator[tuple[str, Optional[str]]]:
    """Walk two bodies side by side and yield (recorded id, live id or None).

    Objects are matched by key and lists by position. The explicit stack keeps
    document order and has no recursion limit.
    """
    stack = [(recorded, live, False)]
    while stack:
        old, new, is_id_field = stack.pop()
        if isinstance(old, dict):
            other = new if isinstance(new, dict) else {}
            stack.extend(
                (old[key], other.get(key), key in id_fields) for key in reversed(old)
            )
        elif isinstance(old, list):
            other = new if isinstance(new, list) else []
            for position in reversed(range(len(old))):
                partner = other[position] if position < len(other) else None
                stack.append((old[position], partner, False))
        elif is_id_field and _is_id(old):
            yield old, (new if _is_id(new) else None)


def _rewrite(
    request: Request, id_map: Mapping[str, str], lost: set[str]
) -> Optional[Request]:
    """Swap recorded ids for new ones. Return None if a lost id is needed."""
    needs_lost_id = False

    def swap(match: re.Match[str]) -> str:
        nonlocal needs_lost_id
        piece = match.group()
        needs_lost_id = needs_lost_id or piece in lost
        # One lookup per piece: a new id is never looked up again, so a new id
        # that equals some other recorded id cannot be swapped twice.
        return id_map.get(piece, piece)

    path = _PATH_PIECE.sub(swap, request.path)
    body = _map_strings(request.body, lambda text: _ID.sub(swap, text))
    return None if needs_lost_id else Request(request.method, path, body)


def replay(
    log: Sequence[Recorded],
    send: Send,
    learn_from: Optional[int] = None,
    id_fields: Sequence[str] = ("id",),
) -> ReplayResult:
    """Variant 1 and 2: Return what happens when new ids replace the recorded ids.

    learn_from is how many leading responses may supply ids (None means all).
    id_fields names the response fields that hold an id.
    A step is OK when the live status equals the recorded status, and FAILED
    otherwise. A step is BLOCKED, and is not sent, when it needs an id that an
    earlier step should have supplied but did not.
    Raise ValueError for a bad learn_from or id_fields.
    """
    if learn_from is None:
        learn_from = len(log)
    if isinstance(learn_from, bool) or not isinstance(learn_from, int) or learn_from < 0:
        raise ValueError("learn_from must be None or an integer of at least 0")
    if isinstance(id_fields, str) or not isinstance(id_fields, Sequence) or not id_fields:
        raise ValueError("id_fields must be a non-empty sequence of names")

    result = ReplayResult()
    lost: set[str] = set()  # recorded ids that never got a new value
    for index, entry in enumerate(log):
        request = _rewrite(entry.request, result.id_map, lost)
        live = None if request is None else _try_send(send, request)
        if request is None:
            outcome = BLOCKED
        elif live is not None and live.status == entry.response.status:
            outcome = OK
        else:
            outcome = FAILED
        result.steps.append(Step(index, request or entry.request, live, outcome))

        if index >= learn_from:
            continue
        # The body of a failed call is an error message, so it supplies nothing.
        live_body = live.body if live is not None and outcome == OK else None
        for old, new in _pair_ids(entry.response.body, live_body, id_fields):
            if old in result.id_map:
                continue  # the first value stays, because later ones are echoes
            if new is None:
                lost.add(old)
            else:
                result.id_map[old] = new
                lost.discard(old)
    return result


# ---------------------------------------------------------------------------
# Variant 4: ids marked with {{step.field}} placeholders
# ---------------------------------------------------------------------------

_PLACEHOLDER = re.compile(r"\{\{([A-Za-z0-9_-]+)\.([A-Za-z0-9_.-]+)\}\}")
_INDEX = re.compile(r"[0-9]+")  # ASCII digits only


class _Unfilled(Exception):
    """A placeholder has no usable value."""


def _lookup(body: Any, dotted: str) -> Any:
    for part in dotted.split("."):
        if isinstance(body, dict) and part in body:
            body = body[part]
        elif isinstance(body, list) and _INDEX.fullmatch(part):
            try:
                body = body[int(part)]
            except (IndexError, ValueError):  # int() refuses thousands of digits
                raise _Unfilled from None
        else:
            raise _Unfilled
    return body


def _as_text(value: Any) -> str:
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise _Unfilled
    return str(value)


def replay_template(steps: Sequence[Mapping[str, Any]], send: Send) -> list[Step]:
    """Variant 4: Return one Step per named request with {{step.field}} placeholders filled in.

    Each step has name, method, path and an optional body. A placeholder takes
    its value from the response of the earlier step with that name.
    A step is OK for a status from 200 to 299 and FAILED otherwise. It is
    BLOCKED, and is not sent, when a placeholder cannot be filled in.
    Raise ValueError, before anything is sent, for a bad step, a repeated name
    or a placeholder that does not name an earlier step.
    """
    requests: dict[str, Request] = {}
    for index, raw in enumerate(steps):
        where = f"step {index}"
        request = _read_request(raw, where)
        name = raw.get("name")
        if not _is_id(name) or name in requests:
            raise ValueError(f"{where}: name must be a new name of letters, digits, _ or -")

        def check(text: str, where: str = where) -> str:
            for source, _ in _PLACEHOLDER.findall(text):
                if source not in requests:
                    raise ValueError(f"{where}: {source!r} is not an earlier step")
            return text

        check(request.path)
        _map_strings(request.body, check)
        requests[name] = request

    bodies: dict[str, Any] = {}  # bodies of the steps that succeeded

    def value_of(match: re.Match[str]) -> Any:
        source, dotted = match.groups()
        if source not in bodies:
            raise _Unfilled
        return _lookup(bodies[source], dotted)

    def fill(text: str) -> Any:
        whole = _PLACEHOLDER.fullmatch(text)
        if whole:
            return value_of(whole)  # a number stays a number
        return _PLACEHOLDER.sub(lambda match: _as_text(value_of(match)), text)

    results = []
    for index, (name, request) in enumerate(requests.items()):
        try:
            path = _PLACEHOLDER.sub(
                lambda match: quote(_as_text(value_of(match)), safe=""), request.path
            )
            filled = Request(request.method, path, _map_strings(request.body, fill))
        except _Unfilled:
            results.append(Step(index, request, None, BLOCKED))
            continue
        live = _try_send(send, filled)
        succeeded = live is not None and 200 <= live.status <= 299
        if live is not None and succeeded:
            bodies[name] = live.body
        results.append(Step(index, filled, live, OK if succeeded else FAILED))
    return results


# ---------------------------------------------------------------------------
# Variant 3: the real network
# ---------------------------------------------------------------------------


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Report a redirect as it is. By default urllib would follow it."""

    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


def http_transport(
    base_url: str,
    headers: Optional[Mapping[str, str]] = None,
    timeout: float = 10.0,
    opener: Optional[Callable[..., Any]] = None,
) -> Send:
    """Variant 3: Return a send function that calls base_url + path with JSON bodies.

    Every status, including 302 and 404, comes back as a Response. A connection
    problem raises OSError. A response body that is not JSON comes back as text.
    opener(request, timeout=...) replaces the network call, for example in a test.
    """
    open_url = opener or urllib.request.build_opener(_NoRedirect).open

    def send(request: Request) -> Response:
        all_headers = {"Accept": "application/json", **(headers or {})}
        data = None
        if request.body is not None:
            data = json.dumps(request.body).encode("utf-8")
            all_headers["Content-Type"] = "application/json"
        outgoing = urllib.request.Request(
            # Encode only spaces and non-ASCII text. Existing escapes stay as they are.
            base_url.rstrip("/") + quote(request.path, safe=punctuation),
            data=data,
            headers=all_headers,
            method=request.method,
        )
        try:
            try:
                reply = open_url(outgoing, timeout=timeout)
            except urllib.error.HTTPError as error:
                reply = error  # urllib raises on 3xx, 4xx and 5xx, but it is still a reply
            with reply:
                status, raw = reply.status, reply.read()
        except http.client.HTTPException as error:
            raise ConnectionError(f"broken HTTP reply: {error!r}") from error
        text = raw.decode("utf-8", errors="replace")
        if not text:
            return Response(status)
        try:
            return Response(status, json.loads(text))
        except (ValueError, RecursionError):  # not JSON, or beyond a limit of the parser
            return Response(status, text)

    return send
