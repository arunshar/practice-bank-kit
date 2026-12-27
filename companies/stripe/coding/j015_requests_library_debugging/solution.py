"""j015: a one-file model of the redirect path of an HTTP client library, with the bugs fixed.

The names follow the requests library: PreparedRequest and Session. The network
is replaced by a `transport`, a callable that takes a PreparedRequest and returns a Response.
Compare this file with buggy_starter.py. The comments marked FIX show the repairs.
"""
from __future__ import annotations

import io
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Callable, Optional
from urllib.parse import urlencode, urljoin, urlsplit, urlunsplit

REDIRECT_CODES = frozenset({301, 302, 303, 307, 308})
KEEP_BODY_CODES = frozenset({307, 308})
DEFAULT_MAX_REDIRECTS = 30
_BODY_HEADERS = ("Content-Length", "Content-Type", "Transfer-Encoding")
DEFAULT_PORTS = {"http": 80, "https": 443}

# Marks a stream whose start is unknown. None means "the body is not a stream".
_UNKNOWN_START = object()


class ReadTimeout(Exception):
    """One side waited for bytes that never came. A transport raises it."""


class TooManyRedirects(Exception):
    """The chain needs more redirects than max_redirects allows."""


class UnrewindableBodyError(Exception):
    """The body has to be sent again, but it cannot be read again."""


def super_len(data: Any) -> Optional[int]:
    """Return the number of bytes that sending `data` will produce, or None when it is unknown."""
    if isinstance(data, (bytes, bytearray)):
        return len(data)
    try:
        here = data.tell()
        data.seek(0, io.SEEK_END)
        end = data.tell()
        data.seek(here)
    except (AttributeError, OSError):
        return None
    # FIX 2: only the unread part is sent. A cursor past the end leaves nothing to send.
    return max(0, end - here)


class PreparedRequest:
    """One request, ready to be sent. Call prepare() before use."""

    def __init__(self) -> None:
        self.method: str = "GET"
        self.url: str = ""
        self.headers: dict[str, str] = {}
        self.body: Any = None
        self._body_start: Any = None

    def prepare(self, method: str, url: str, headers: Optional[Mapping[str, str]] = None,
                data: Any = None, params: Optional[Mapping[str, Any]] = None) -> None:
        """Fill in every field from the caller's arguments."""
        self.method = method.upper()
        parts = urlsplit(url)
        query = "&".join(q for q in (parts.query, urlencode(params or {})) if q)
        self.url = urlunsplit(parts._replace(query=query))
        self.headers = {name.title(): value for name, value in (headers or {}).items()}
        self.prepare_body(data)

    def prepare_body(self, data: Any) -> None:
        """Set body and the headers that describe it."""
        self.body = None
        self._body_start = None
        self.headers.pop("Content-Length", None)
        self.headers.pop("Transfer-Encoding", None)

        if data is None or (isinstance(data, (str, bytes, bytearray, Mapping, list, tuple)) and not data):
            if self.method not in ("GET", "HEAD"):
                self.headers["Content-Length"] = "0"
            return

        if isinstance(data, str):
            self.body = data.encode("utf-8")
        elif isinstance(data, (bytes, bytearray)):
            self.body = bytes(data)
        elif isinstance(data, (Mapping, list, tuple)):
            self.body = urlencode(data, doseq=True).encode("ascii")
            self.headers.setdefault("Content-Type", "application/x-www-form-urlencoded")
        elif isinstance(data, io.TextIOBase):
            raise ValueError("open the file in binary mode, because a text stream has no byte length")
        elif hasattr(data, "read") or hasattr(data, "__iter__"):
            self.body = data
            # FIX 1a: note where the caller left the cursor, before anything reads the stream.
            try:
                self._body_start = data.tell()
            except (AttributeError, OSError):
                self._body_start = _UNKNOWN_START
        else:
            raise TypeError(f"cannot send a body of type {type(data).__name__}")

        length = super_len(self.body)
        if length is None:
            self.headers["Transfer-Encoding"] = "chunked"
        else:
            self.headers["Content-Length"] = str(length)

    def copy(self) -> "PreparedRequest":
        """Return a request with its own headers and the same body object."""
        other = PreparedRequest()
        other.method = self.method
        other.url = self.url
        other.headers = dict(self.headers)
        other.body = self.body
        other._body_start = self._body_start  # FIX 1b: the copy needs the start as well.
        return other


@dataclass
class Response:
    """One answer. history holds the earlier redirect answers, oldest first."""

    status_code: int
    headers: dict[str, str] = field(default_factory=dict)
    content: bytes = b""
    url: str = ""
    request: Optional[PreparedRequest] = None
    history: list["Response"] = field(default_factory=list)

    @property
    def is_redirect(self) -> bool:
        """Return True when the status is a redirect code and a Location header is present."""
        return self.status_code in REDIRECT_CODES and "Location" in self.headers


Transport = Callable[[PreparedRequest], Response]


def _rewind_body(request: PreparedRequest) -> None:
    """Put a stream body back at the position it had when the request was prepared."""
    if request._body_start is None:
        return  # Bytes or no body: nothing was used up.
    if request._body_start is _UNKNOWN_START:
        raise UnrewindableBodyError("the body stream has no readable position")
    try:
        request.body.seek(request._body_start)
    except (AttributeError, OSError) as error:
        raise UnrewindableBodyError("the body stream cannot seek back to its start") from error


def _origin(url: str) -> tuple[str, Optional[str], Optional[int]]:
    parts = urlsplit(url)
    return parts.scheme, parts.hostname, parts.port or DEFAULT_PORTS.get(parts.scheme)


def _redirect_method(method: str, status: int) -> str:
    """The method rules that browsers use and that requests copies."""
    if status in (302, 303) and method != "HEAD":
        return "GET"
    if status == 301 and method == "POST":
        return "GET"
    return method


class Session:
    """Sends requests through a transport and follows redirects."""

    def __init__(self, transport: Transport, max_redirects: int = DEFAULT_MAX_REDIRECTS) -> None:
        if isinstance(max_redirects, bool) or not isinstance(max_redirects, int) or max_redirects < 0:
            raise ValueError("max_redirects must be an integer that is 0 or more")
        self.transport = transport
        self.max_redirects = max_redirects

    def request(self, method: str, url: str, *, data: Any = None,
                headers: Optional[Mapping[str, str]] = None, params: Optional[Mapping[str, Any]] = None,
                allow_redirects: bool = True) -> Response:
        """Return the final response of the call."""
        prepared = PreparedRequest()
        prepared.prepare(method, url, headers=headers, data=data, params=params)
        return self.send(prepared, allow_redirects=allow_redirects)

    def get(self, url: str, **options: Any) -> Response:
        """Return the final response of a GET."""
        return self.request("GET", url, **options)

    def post(self, url: str, data: Any = None, **options: Any) -> Response:
        """Return the final response of a POST."""
        return self.request("POST", url, data=data, **options)

    def send(self, request: PreparedRequest, allow_redirects: bool = True) -> Response:
        """Return the final response for a prepared request."""
        response = self._send_once(request)
        return self._resolve_redirects(response, request) if allow_redirects else response

    def _resolve_redirects(self, response: Response, request: PreparedRequest) -> Response:
        """Return the first response that is not a redirect."""
        history: list[Response] = []
        while response.is_redirect:
            if len(history) >= self.max_redirects:
                raise TooManyRedirects(f"more than {self.max_redirects} redirects")
            history.append(response)  # FIX 3: the list grows over the whole chain.
            request = self._next_request(request, response)
            response = self._send_once(request)
            response.history = list(history)
        return response

    def _send_once(self, request: PreparedRequest) -> Response:
        response = self.transport(request)
        response.request = request
        response.url = request.url
        return response

    def _next_request(self, request: PreparedRequest, response: Response) -> PreparedRequest:
        follow = request.copy()
        follow.url = urljoin(request.url, response.headers["Location"])
        follow.method = _redirect_method(request.method, response.status_code)
        if response.status_code not in KEEP_BODY_CODES:
            follow.body = None
            follow._body_start = None
            for name in _BODY_HEADERS:  # FIX 4: these headers describe a body that is gone.
                follow.headers.pop(name, None)
        if _origin(follow.url) != _origin(request.url):
            follow.headers.pop("Authorization", None)
        _rewind_body(follow)  # FIX 1c: the first send moved the shared cursor.
        return follow
