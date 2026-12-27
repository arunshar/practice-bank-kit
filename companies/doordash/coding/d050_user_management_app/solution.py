"""d050: a model of the JSON API behind a user management screen.

The real task uses Next.js API Routes. This module models the same request and
response rules with the Python standard library, so the rules can be tested.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any
from urllib.parse import parse_qs

COLLECTION_PATH = "/api/users"
DEFAULT_PAGE_SIZE = 10
MAX_PAGE_SIZE = 100
MAX_NUMBER_DIGITS = 18

_ASCII_DIGITS = frozenset("0123456789")

User = dict[str, Any]
Response = dict[str, Any]


def validate_user(data: Any) -> dict[str, str]:
    """Return one message per invalid field, or an empty dict for valid input.

    The keys are "name" and "email". The only key is "body" when the input is
    not a dict at all.
    """
    if not isinstance(data, dict):
        return {"body": "expected a JSON object"}
    errors: dict[str, str] = {}

    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        errors["name"] = "name must be a non-empty string"

    email = data.get("email")
    if not isinstance(email, str) or not _is_email(email.strip()):
        errors["email"] = "email must look like name@domain.tld"

    return errors


def _is_email(text: str) -> bool:
    """A deliberately small format check: local@label.label, with no spaces."""
    if any(char.isspace() for char in text):
        return False
    local, at, domain = text.partition("@")
    if not local or not at or "@" in domain:
        return False
    labels = domain.split(".")
    return len(labels) >= 2 and all(labels)


def _positive_int(text: str) -> int | None:
    """Parse a positive whole number written in ASCII digits with no leading zero."""
    if not text or len(text) > MAX_NUMBER_DIGITS or text[0] == "0":
        return None
    if not _ASCII_DIGITS.issuperset(text):
        return None
    return int(text)


def _clean(data: dict[str, Any]) -> dict[str, str]:
    """Keep only the writable fields, trimmed. A client-sent id is dropped."""
    return {"name": data["name"].strip(), "email": data["email"].strip()}


def _reply(status: int, body: Any) -> Response:
    return {"status": status, "body": body}


def _error(status: int, message: str, fields: dict[str, str] | None = None) -> Response:
    body: dict[str, Any] = {"error": message}
    if fields:
        body["fields"] = fields
    return _reply(status, body)


class UserApi:
    """Handle user requests against data that lives as long as the object."""

    def __init__(self, initial_users: Iterable[User] = ()) -> None:
        """Start with the given users, each a dict with id, name and email.

        Raise ValueError for an invalid or repeated id, or an invalid field.
        """
        seeded: dict[int, User] = {}
        for user in initial_users:
            if not isinstance(user, dict):
                raise ValueError("each initial user must be a dict")
            user_id = user.get("id")
            # type() rather than isinstance(), because True is an int in Python.
            if type(user_id) is not int or not 0 < user_id < 10**MAX_NUMBER_DIGITS:
                # The bad value is left out, because printing a deeply nested one can fail.
                raise ValueError("invalid user id")
            if user_id in seeded:
                raise ValueError(f"repeated user id: {user_id}")
            if errors := validate_user(user):
                raise ValueError(f"invalid initial user {user_id}: {errors}")
            seeded[user_id] = {"id": user_id, **_clean(user)}

        # A dict keeps insertion order. Inserting by ascending id here, and only
        # ever adding larger ids later, means listing never needs to sort.
        self._users: dict[int, User] = {key: seeded[key] for key in sorted(seeded)}
        # A counter, not len() + 1, so a deleted id is never handed out again.
        self._next_id = max(seeded, default=0) + 1

    def handle(self, method: str, path: str, body: Any = None) -> Response:
        """Answer one request with {"status": int, "body": value}.

        The path may carry a query string. The body is already parsed JSON.
        """
        method = method.upper()
        route, _, query = path.partition("?")

        if route == COLLECTION_PATH:
            if method == "GET":
                return self._list(query)
            if method == "POST":
                return self._create(body)
            return _error(405, "method not allowed")

        prefix = COLLECTION_PATH + "/"
        if route.startswith(prefix):
            raw_id = route[len(prefix) :]
            if raw_id and "/" not in raw_id:
                return self._item(method, raw_id, body)

        return _error(404, "no such route")

    def _list(self, query: str) -> Response:
        params = parse_qs(query, keep_blank_values=True)
        needle = params.get("q", [""])[0].strip().casefold()

        # Validate the paging numbers before doing the search work.
        paging: dict[str, int] = {}
        for key in ("page", "page_size"):
            if key in params:
                value = _positive_int(params[key][0])
                if value is None:
                    return _error(400, f"{key} must be a positive whole number")
                paging[key] = value
        if paging.get("page_size", 1) > MAX_PAGE_SIZE:
            return _error(400, f"page_size must be at most {MAX_PAGE_SIZE}")

        # Filter first. The two fields are checked separately, so a match cannot
        # straddle the end of the name and the start of the email.
        matches = [
            user
            for user in self._users.values()
            if needle in user["name"].casefold() or needle in user["email"].casefold()
        ]
        total = len(matches)

        # Then paginate. With neither parameter, the caller gets every match.
        if paging:
            size = paging.get("page_size", DEFAULT_PAGE_SIZE)
            start = (paging.get("page", 1) - 1) * size
            matches = matches[start : start + size]

        return _reply(200, {"items": [dict(user) for user in matches], "total": total})

    def _create(self, body: Any) -> Response:
        if errors := validate_user(body):
            return _error(400, "invalid input", errors)
        user = {"id": self._next_id, **_clean(body)}
        self._users[self._next_id] = user
        self._next_id += 1
        return _reply(201, dict(user))

    def _item(self, method: str, raw_id: str, body: Any) -> Response:
        # Check order: method, then id format, then existence, then body.
        if method not in ("GET", "PUT", "DELETE"):
            return _error(405, "method not allowed")
        user_id = _positive_int(raw_id)
        if user_id is None:
            return _error(400, "id must be a positive whole number")
        if user_id not in self._users:
            return _error(404, "user not found")

        if method == "GET":
            return _reply(200, dict(self._users[user_id]))
        if method == "DELETE":
            del self._users[user_id]
            return _reply(204, None)

        if errors := validate_user(body):
            return _error(400, "invalid input", errors)
        # Assigning to an existing key keeps its position, so order is unchanged.
        self._users[user_id] = {"id": user_id, **_clean(body)}
        return _reply(200, dict(self._users[user_id]))


def run_request(payload: dict[str, Any]) -> Response:
    """Seed a fresh API from payload["initialUsers"] and answer payload["request"]."""
    api = UserApi(payload.get("initialUsers", []))
    request = payload["request"]
    return api.handle(request["method"], request["path"], request.get("body"))
