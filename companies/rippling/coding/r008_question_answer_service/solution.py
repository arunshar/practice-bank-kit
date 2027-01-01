"""r008: a small REST service for a question and answer site, standard library only.

There are two layers. `QAService.handle` turns one request into one `Response` and
knows nothing about sockets. `make_wsgi_app` turns raw HTTP bytes into calls to it.
Run `python3 solution.py` to serve on http://127.0.0.1:8000.
"""
from __future__ import annotations

import json
import re
import sqlite3
import threading
import traceback
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from urllib.parse import parse_qs, quote

MAX_TITLE_CHARS = 200
MAX_TEXT_CHARS = 10_000
MAX_TAGS = 5
MAX_TAG_CHARS = 30
MAX_USER_CHARS = 64
MAX_KEY_CHARS = 200
DEFAULT_LIMIT = 20
MAX_LIMIT = 100
MAX_BODY_BYTES = 200_000


@dataclass(frozen=True)
class Response:
    """Return value of one request: the status code, the JSON object and extra headers."""

    status: int
    body: dict
    headers: dict[str, str] = field(default_factory=dict)


class _ApiError(Exception):
    """Any expected failure. `handle` turns it into one uniform error response."""

    def __init__(self, status: int, code: str, message: str,
                 headers: dict[str, str] | None = None) -> None:
        super().__init__(message)
        self.response = Response(
            status, {"error": {"code": code, "message": message}}, headers or {})


# Questions and answers share one table, so one votes table can reference both with a
# real foreign key. A question is a post without a parent.
_SCHEMA = """
CREATE TABLE IF NOT EXISTS posts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    parent_id    INTEGER REFERENCES posts(id),
    author       TEXT    NOT NULL,
    title        TEXT,
    body         TEXT    NOT NULL,
    score        INTEGER NOT NULL DEFAULT 0,
    answer_count INTEGER NOT NULL DEFAULT 0,
    accepted_id  INTEGER REFERENCES posts(id),
    CHECK ((parent_id IS NULL) = (title IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS posts_newest ON posts (parent_id, id);
CREATE INDEX IF NOT EXISTS posts_top    ON posts (parent_id, score, id);
CREATE TABLE IF NOT EXISTS votes (
    post_id INTEGER NOT NULL REFERENCES posts(id),
    user    TEXT    NOT NULL,
    value   INTEGER NOT NULL CHECK (value IN (-1, 1)),
    PRIMARY KEY (post_id, user)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS post_tags (
    tag     TEXT    NOT NULL,
    post_id INTEGER NOT NULL REFERENCES posts(id),
    PRIMARY KEY (tag, post_id)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS tags_of_post ON post_tags (post_id, tag);
CREATE TABLE IF NOT EXISTS replays (
    user     TEXT NOT NULL,
    key      TEXT NOT NULL,
    request  TEXT NOT NULL,
    location TEXT NOT NULL,
    response TEXT NOT NULL,
    PRIMARY KEY (user, key)
) WITHOUT ROWID;
"""

# [0-9] is used on purpose: \d and str.isdigit also accept non-ASCII digits. Eighteen
# digits always fit in SQLite's signed 64-bit integer.
_ID = r"([1-9][0-9]{0,17})"
_MAX_ID = 10 ** 18 - 1


class QAService:
    """Questions, answers and votes behind one request method."""

    def __init__(self, path: str = ":memory:") -> None:
        self._lock = threading.Lock()  # one connection, so one request at a time uses it
        self._db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA foreign_keys = ON")
        self._db.executescript(_SCHEMA)
        self._routes: list[tuple[re.Pattern[str], dict[str, Callable[..., Response]]]] = [
            (re.compile(r"/questions"),
             {"GET": self._list_questions, "POST": self._create_question}),
            (re.compile(rf"/questions/{_ID}"), {"GET": self._get_question}),
            (re.compile(rf"/questions/{_ID}/answers"),
             {"GET": self._list_answers, "POST": self._create_answer}),
            (re.compile(rf"/questions/{_ID}/vote"), {"PUT": self._vote_question}),
            (re.compile(rf"/answers/{_ID}/vote"), {"PUT": self._vote_answer}),
            (re.compile(rf"/questions/{_ID}/accepted-answer"), {"PUT": self._accept}),
        ]

    def close(self) -> None:
        """Release the storage. Return nothing."""
        self._db.close()

    def handle(self, method: str, target: str, body: object = None,
               user: str | None = None, idempotency_key: str | None = None) -> Response:
        """Return the response to one request.

        `target` is the path with an optional query string, `body` is the decoded JSON
        value, and `user` is the caller's id or None for an anonymous caller.
        """
        path, _, query = target.partition("?")
        try:
            for pattern, methods in self._routes:
                match = pattern.fullmatch(path)
                if match is None:
                    continue
                if method not in methods:
                    raise _ApiError(405, "method_not_allowed", "This path has other methods.",
                                    {"Allow": ", ".join(sorted(methods))})
                if method != "GET":
                    _require_user(user)
                request = _Request(query, body, user or "", idempotency_key)
                with self._lock:
                    return methods[method](request, *map(int, match.groups()))
            raise _ApiError(404, "not_found", "No such path.")
        except _ApiError as error:
            return error.response

    # ----- questions -----

    def _create_question(self, request: _Request) -> Response:
        data = _object(request.body)
        title = _text(data, "title", MAX_TITLE_CHARS, trim=True)
        text = _text(data, "body", MAX_TEXT_CHARS)
        tags = _tags(data.get("tags", []))

        def insert() -> tuple[str, dict]:
            post_id = self._db.execute(
                "INSERT INTO posts (author, title, body) VALUES (?, ?, ?)",
                (request.user, title, text)).lastrowid
            self._db.executemany("INSERT INTO post_tags (tag, post_id) VALUES (?, ?)",
                                 [(tag, post_id) for tag in tags])
            return f"/questions/{post_id}", self._question_json(self._question(post_id))

        return self._create(request, ["question", title, text, tags], insert)

    def _get_question(self, request: _Request, question_id: int) -> Response:
        return Response(200, self._question_json(self._question(question_id)))

    def _list_questions(self, request: _Request) -> Response:
        params = _query(request.query)
        sort = params.get("sort", "newest")
        if sort not in ("newest", "score"):
            raise _bad("sort must be newest or score.")
        limit = _limit(params.get("limit"))
        where, args = ["p.parent_id IS NULL"], []
        source, id_column = "posts p", "p.id"
        if "tag" in params:
            # Ordering by the tag table's own column lets its key supply the order.
            # CROSS JOIN makes SQLite start from the tag. Without it, a later page in score
            # order walks the score index through questions that do not have the tag.
            source, id_column = "post_tags t CROSS JOIN posts p", "t.post_id"
            where += ["p.id = t.post_id", "t.tag = ?"]
            args.append(_tag(params["tag"]))
        after: list[tuple[str, list[int]]] = [("1", [])]  # no cursor, so no extra condition
        if "cursor" in params:
            # The page starts strictly after the last row of the page before it.
            last_score, last_id = _read_cursor(params["cursor"], sort)
            if sort == "newest":
                after = [(f"{id_column} < ?", [last_id])]
            else:
                # Two ranges of the index: the rest of the tie, then the lower scores. SQLite
                # would use only the score of (score, id) < (?, ?) and walk the whole tie.
                after = [("p.score = ? AND p.id < ?", [last_score, last_id]),
                         ("p.score < ?", [last_score])]
        order = f"{id_column} DESC" if sort == "newest" else "p.score DESC, p.id DESC"
        # Only fixed strings enter the SQL text. Every caller value is a bound parameter.
        parts, values = [], []
        for condition, bounds in after:
            parts.append(f"SELECT p.* FROM {source} WHERE {' AND '.join([*where, condition])} "
                         f"ORDER BY {order} LIMIT ?")
            values += [*args, *bounds, limit + 1]  # one extra row shows whether a page follows
        sql = parts[0]
        if len(parts) == 2:
            sql = (f"SELECT * FROM ({parts[0]}) UNION ALL SELECT * FROM ({parts[1]}) "
                   "ORDER BY score DESC, id DESC LIMIT ?")
            values.append(limit + 1)
        rows = self._db.execute(sql, values).fetchall()
        page = rows[:limit]
        more = len(rows) > limit
        return Response(200, {
            "items": [self._question_json(row) for row in page],
            "next_cursor": _write_cursor(page[-1], sort) if more else None})

    # ----- answers -----

    def _create_answer(self, request: _Request, question_id: int) -> Response:
        text = _text(_object(request.body), "body", MAX_TEXT_CHARS)
        self._question(question_id)

        def insert() -> tuple[str, dict]:
            answer_id = self._db.execute(
                "INSERT INTO posts (parent_id, author, body) VALUES (?, ?, ?)",
                (question_id, request.user, text)).lastrowid
            self._db.execute("UPDATE posts SET answer_count = answer_count + 1 WHERE id = ?",
                             (question_id,))
            row = self._db.execute("SELECT * FROM posts WHERE id = ?", (answer_id,)).fetchone()
            return f"/questions/{question_id}/answers", _answer_json(row, None)

        return self._create(request, ["answer", question_id, text], insert)

    def _list_answers(self, request: _Request, question_id: int) -> Response:
        accepted = self._question(question_id)["accepted_id"]
        rows = self._db.execute(
            "SELECT * FROM posts WHERE parent_id = ? ORDER BY id IS ? DESC, score DESC, id",
            (question_id, accepted)).fetchall()
        return Response(200, {"items": [_answer_json(row, accepted) for row in rows]})

    def _accept(self, request: _Request, question_id: int) -> Response:
        data = _object(request.body)
        answer_id = data.get("answer_id", 0)  # a missing field is an error, null is a clear
        if answer_id is not None and not (type(answer_id) is int and 1 <= answer_id <= _MAX_ID):
            raise _bad("answer_id must be a positive integer or null.")
        with self._write():
            question = self._question(question_id)
            if question["author"] != request.user:
                raise _ApiError(403, "forbidden", "Only the asker can accept an answer.")
            if answer_id is not None and self._db.execute(
                    "SELECT 1 FROM posts WHERE id = ? AND parent_id = ?",
                    (answer_id, question_id)).fetchone() is None:
                raise _bad("answer_id must name an answer to this question.")
            self._db.execute("UPDATE posts SET accepted_id = ? WHERE id = ?",
                             (answer_id, question_id))
            return Response(200, self._question_json(self._question(question_id)))

    # ----- votes -----

    def _vote_question(self, request: _Request, post_id: int) -> Response:
        return self._vote(request, post_id, "parent_id IS NULL")

    def _vote_answer(self, request: _Request, post_id: int) -> Response:
        return self._vote(request, post_id, "parent_id IS NOT NULL")

    def _vote(self, request: _Request, post_id: int, kind: str) -> Response:
        value = _object(request.body).get("value")
        # `True == 1` and `1.0 == 1` in Python, so the type is checked as well.
        if type(value) is not int or value not in (-1, 0, 1):
            raise _bad("value must be -1, 0 or 1.")
        with self._write():
            post = self._db.execute(
                f"SELECT author, score FROM posts WHERE id = ? AND {kind}", (post_id,)).fetchone()
            if post is None:
                raise _ApiError(404, "not_found", "No such post.")
            if post["author"] == request.user:
                raise _ApiError(403, "forbidden", "Authors cannot vote on their own posts.")
            row = self._db.execute("SELECT value FROM votes WHERE post_id = ? AND user = ?",
                                   (post_id, request.user)).fetchone()
            change = value - (row["value"] if row else 0)
            if value == 0:
                self._db.execute("DELETE FROM votes WHERE post_id = ? AND user = ?",
                                 (post_id, request.user))
            else:
                self._db.execute(
                    "INSERT INTO votes (post_id, user, value) VALUES (?, ?, ?) "
                    "ON CONFLICT (post_id, user) DO UPDATE SET value = excluded.value",
                    (post_id, request.user, value))
            if change:
                self._db.execute("UPDATE posts SET score = score + ? WHERE id = ?",
                                 (change, post_id))
            return Response(200, {"score": post["score"] + change, "my_vote": value})

    # ----- storage helpers -----

    @contextmanager
    def _write(self) -> Iterator[None]:
        """Run the block as one transaction. IMMEDIATE takes the write lock before any read,
        so two processes on one file cannot both act on the same old vote."""
        self._db.execute("BEGIN IMMEDIATE")
        try:
            yield
        except BaseException:
            self._db.execute("ROLLBACK")
            raise
        self._db.execute("COMMIT")

    def _create(self, request: _Request, fields: list,
                insert: Callable[[], tuple[str, dict]]) -> Response:
        """Insert once per (user, key). A retry gets the saved first response."""
        key = request.key
        if key is not None and not (key.strip() and len(key) <= MAX_KEY_CHARS and _storable(key)):
            raise _bad(f"The idempotency key must have 1 to {MAX_KEY_CHARS} characters.")
        fingerprint = json.dumps(fields)
        with self._write():
            if key is not None:
                saved = self._db.execute("SELECT * FROM replays WHERE user = ? AND key = ?",
                                         (request.user, key)).fetchone()
                if saved is not None:
                    if saved["request"] != fingerprint:
                        raise _ApiError(409, "conflict", "This key was used for another request.")
                    return Response(201, json.loads(saved["response"]),
                                    {"Location": saved["location"]})
            location, created = insert()
            if key is not None:
                # Saved in the same transaction, so the post and its key commit together.
                self._db.execute("INSERT INTO replays VALUES (?, ?, ?, ?, ?)",
                                 (request.user, key, fingerprint, location, json.dumps(created)))
            return Response(201, created, {"Location": location})

    def _question(self, question_id: int) -> sqlite3.Row:
        row = self._db.execute("SELECT * FROM posts WHERE id = ? AND parent_id IS NULL",
                               (question_id,)).fetchone()
        if row is None:
            raise _ApiError(404, "not_found", "No such question.")
        return row

    def _question_json(self, row: sqlite3.Row) -> dict:
        tags = self._db.execute("SELECT tag FROM post_tags WHERE post_id = ? ORDER BY tag",
                                (row["id"],))
        return {"id": row["id"], "author": row["author"], "title": row["title"],
                "body": row["body"], "tags": [tag["tag"] for tag in tags],
                "score": row["score"], "answer_count": row["answer_count"],
                "accepted_answer_id": row["accepted_id"]}


@dataclass(frozen=True)
class _Request:
    query: str
    body: object
    user: str
    key: str | None


def _answer_json(row: sqlite3.Row, accepted_id: int | None) -> dict:
    return {"id": row["id"], "question_id": row["parent_id"], "author": row["author"],
            "body": row["body"], "score": row["score"], "accepted": row["id"] == accepted_id}


# ----- validation -----

def _bad(message: str) -> _ApiError:
    return _ApiError(400, "invalid_request", message)


def _storable(text: str) -> bool:
    """JSON can carry half of a surrogate pair, which has no UTF-8 form to store."""
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _require_user(user: str | None) -> None:
    if user is None or not user.strip() or len(user) > MAX_USER_CHARS or not _storable(user):
        raise _ApiError(401, "unauthenticated", "A valid user id is required.")


def _object(body: object) -> dict:
    if not isinstance(body, dict):
        raise _bad("The body must be a JSON object.")
    return body


def _text(data: dict, name: str, max_chars: int, trim: bool = False) -> str:
    value = data.get(name)
    if trim and isinstance(value, str):
        value = value.strip()  # before the length check, as for tags
    if (not isinstance(value, str) or not value.strip() or len(value) > max_chars
            or not _storable(value)):
        raise _bad(f"{name} must be a non-blank string of at most {max_chars} characters.")
    return value


def _tag(value: object) -> str:
    if isinstance(value, str):
        tag = value.strip().lower()
        if tag and len(tag) <= MAX_TAG_CHARS and _storable(tag):
            return tag
    raise _bad(f"A tag must be a non-blank string of at most {MAX_TAG_CHARS} characters.")


def _tags(value: object) -> list[str]:
    if not isinstance(value, list) or len(value) > MAX_TAGS:
        raise _bad(f"tags must be a list of at most {MAX_TAGS} strings.")
    return sorted({_tag(item) for item in value})


def _query(query: str) -> dict[str, str]:
    params = parse_qs(query, keep_blank_values=True)
    if any(len(values) > 1 for values in params.values()):
        raise _bad("A query parameter may appear only once.")
    return {name: values[0] for name, values in params.items()}


def _limit(raw: str | None) -> int:
    if raw is None:
        return DEFAULT_LIMIT
    if re.fullmatch(r"[0-9]{1,3}", raw) and 1 <= int(raw) <= MAX_LIMIT:
        return int(raw)
    raise _bad(f"limit must be an integer from 1 to {MAX_LIMIT}.")


def _write_cursor(row: sqlite3.Row, sort: str) -> str:
    return f"{sort}.{row['score']}.{row['id']}"


def _read_cursor(raw: str, sort: str) -> tuple[int, int]:
    match = re.fullmatch(rf"{sort}\.(-?[0-9]{{1,18}})\.{_ID}", raw)
    if match is None:
        raise _bad("The cursor does not belong to this listing.")
    return int(match[1]), int(match[2])


# ----- HTTP adapter -----

_REASONS = {200: "OK", 201: "Created", 400: "Bad Request", 401: "Unauthorized",
            403: "Forbidden", 404: "Not Found", 405: "Method Not Allowed", 409: "Conflict",
            413: "Content Too Large", 500: "Internal Server Error"}


def make_wsgi_app(service: QAService) -> Callable[..., Iterable[bytes]]:
    """Return a WSGI application that serves `service` as JSON over HTTP."""

    def app(environ: dict, start_response: Callable[..., object]) -> list[bytes]:
        try:
            # WSGI hands over the decoded path as Latin-1 text, so it is quoted again.
            target = quote(environ.get("PATH_INFO", "").encode("latin-1"), safe="/")
            target += "?" + environ.get("QUERY_STRING", "")
            method = environ["REQUEST_METHOD"]
            body = _read_json(environ) if method in ("POST", "PUT") else None
            response = service.handle(method, target, body, environ.get("HTTP_X_USER_ID"),
                                      environ.get("HTTP_IDEMPOTENCY_KEY"))
        except _ApiError as error:
            response = error.response
        except Exception:  # the log gets the details, the client gets none of them
            traceback.print_exc(file=environ["wsgi.errors"])
            response = _ApiError(500, "internal", "Unexpected error.").response
        payload = json.dumps(response.body).encode("utf-8")
        headers = {"Content-Type": "application/json", "Content-Length": str(len(payload)),
                   **response.headers}
        start_response(f"{response.status} {_REASONS[response.status]}", list(headers.items()))
        return [payload]

    return app


def _read_json(environ: dict) -> object:
    raw_length = environ.get("CONTENT_LENGTH") or "0"
    if not re.fullmatch(r"[0-9]+", raw_length):
        raise _bad("Content-Length must be a number.")
    # The digit count is checked first, because int() refuses very long digit strings.
    if len(raw_length) > 18 or int(raw_length) > MAX_BODY_BYTES:
        raise _ApiError(413, "too_large", f"The body limit is {MAX_BODY_BYTES} bytes.")
    raw = environ["wsgi.input"].read(int(raw_length))
    if not raw:
        return None
    try:
        return json.loads(raw)
    except (ValueError, RecursionError):  # bad syntax, bad UTF-8 or extreme nesting
        raise _bad("The body must be valid JSON.") from None


if __name__ == "__main__":
    from socketserver import ThreadingMixIn
    from wsgiref.simple_server import WSGIServer, make_server

    class _ThreadingServer(ThreadingMixIn, WSGIServer):
        daemon_threads = True

    with make_server("127.0.0.1", 8000, make_wsgi_app(QAService("qa.db")),
                     server_class=_ThreadingServer) as server:
        print("Serving on http://127.0.0.1:8000")
        server.serve_forever()
