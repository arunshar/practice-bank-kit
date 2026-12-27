"""Reference stand-ins for the services that the reported repositories contain.

The real repositories are not available. Each class below is a small in-memory version of
one reported variant, written so that every planted defect in the report has a correct
counterpart here. question.md states the contract of each public name.
"""
from __future__ import annotations

import copy
import hashlib
import hmac
import json
import math
import os
import random
import re
import time
import unicodedata
from collections import defaultdict, deque
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from fractions import Fraction
from typing import Any, NamedTuple


class Response(NamedTuple):
    """The status code and JSON-like body that a handler sends back."""

    status: int
    body: dict[str, Any]


@dataclass(frozen=True)
class Movie:
    """One catalog entry, as the movie variants store it."""

    id: int
    title: str
    genres: tuple[str, ...] = ()
    average_rating: float = 0.0
    stars: tuple[str, ...] = ()
    popularity: int = 0
    published: bool = True


# ---------------------------------------------------------------- shared helpers


def _ok(status: int, **body: Any) -> Response:
    # A deep copy keeps the caller from changing stored records through the response.
    return Response(status, copy.deepcopy(body))


def _error(status: int, message: str) -> Response:
    return Response(status, {"error": message})


def _is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_positive_int(value: object) -> bool:
    # bool is a subclass of int, so True would pass a plain isinstance check.
    return type(value) is int and value > 0


def _is_number(value: object) -> bool:
    if type(value) is int:
        return True
    return type(value) is float and math.isfinite(value)


def _find(table: dict[int, dict[str, Any]], key: object) -> dict[str, Any] | None:
    # The type check stops True from matching the record with id 1.
    return table.get(key) if type(key) is int else None


# ---------------------------------------------------------------- base problem: loans


class LoanService:
    """Base problem: the loan repository."""

    def __init__(self, balances: Mapping[str, int]) -> None:
        for amount in balances.values():
            if type(amount) is not int or amount < 0:
                raise ValueError("a starting balance must be a non-negative integer")
        self._balances = dict(balances)
        self._loans: dict[int, dict[str, Any]] = {}

    def balance(self, user: str) -> int:
        """Return the current balance of a known user."""
        if user not in self._balances:
            raise ValueError("unknown user")
        return self._balances[user]

    def create_loan(self, borrower: str, amount: int) -> Response:
        """Return 201 with the new open loan under the key loan."""
        if borrower not in self._balances:
            return _error(404, "User not found")
        if not _is_positive_int(amount):
            return _error(400, "Amount must be a positive integer")
        loan = {"id": len(self._loans) + 1, "borrower": borrower, "lender": None,
                "amount": amount, "status": "open"}
        self._loans[loan["id"]] = loan  # the listed bug: the record was built and never saved
        return _ok(201, loan=loan)

    def list_loans(self, user: str) -> Response:
        """Return 200 with every loan that the user borrowed or funded, by ascending id."""
        if user not in self._balances:
            return _error(404, "User not found")
        mine = [loan for loan in self._loans.values() if user in (loan["borrower"], loan["lender"])]
        return _ok(200, loans=mine)

    def fund_loan(self, lender: str, loan_id: int) -> Response:
        """Return 200 with the funded loan after the money reaches the borrower."""
        loan = _find(self._loans, loan_id)
        if lender not in self._balances or loan is None:
            return _error(404, "User or loan not found")
        if lender == loan["borrower"]:
            return _error(403, "A borrower cannot fund their own loan")
        if loan["status"] != "open":
            return _error(409, "Loan is not open")
        if self._balances[lender] < loan["amount"]:  # an equal balance is enough
            return _error(400, "Insufficient balance")
        self._move(lender, loan["borrower"], loan["amount"])
        loan["lender"] = lender
        loan["status"] = "funded"
        return _ok(200, loan=loan)

    def repay_loan(self, borrower: str, loan_id: int) -> Response:
        """Return 200 with the repaid loan after the full amount goes back to the lender."""
        loan = _find(self._loans, loan_id)
        if borrower not in self._balances or loan is None:
            return _error(404, "User or loan not found")
        if borrower != loan["borrower"]:
            return _error(403, "Only the borrower can repay this loan")
        if loan["status"] != "funded":
            return _error(409, "Loan is not funded")
        if self._balances[borrower] < loan["amount"]:  # the bug that the prompt leaves out
            return _error(400, "Insufficient balance")
        self._move(borrower, loan["lender"], loan["amount"])
        loan["status"] = "repaid"
        return _ok(200, loan=loan)

    def _move(self, payer: str, payee: str, amount: int) -> None:
        self._balances[payer] -= amount
        self._balances[payee] += amount


# ---------------------------------------------------------------- variant 1: password reset


class PasswordResetService:
    """Variant 1: the password reset repository."""

    def __init__(self, passwords: Mapping[str, str],
                 clock: Callable[[], float] = time.time,
                 randint: Callable[[int, int], int] = random.SystemRandom().randint) -> None:
        self._clock = clock
        self._randint = randint
        self._profiles = {user: self._protect(password) for user, password in passwords.items()}
        self._codes: dict[str, tuple[str, float]] = {}  # user -> (code, generated_at)

    def request_code(self, user: str) -> Response:
        """Return 201 with the six-digit code under the key code."""
        if user not in self._profiles:
            return _error(404, "User not found")
        code = str(self._randint(100000, 999999))
        self._codes[user] = (code, self._clock())
        return _ok(201, code=code)

    def verify_code(self, user: str, code: str) -> Response:
        """Return 200 when the code is the newest one for the user and has not expired."""
        return self._code_problem(user, code) or _ok(200, verified=True)

    def reset_password(self, user: str, code: str, new_password: str) -> Response:
        """Return 200 after the new password is stored and the code is used up."""
        problem = self._code_problem(user, code)
        if problem:
            return problem
        if not _is_text(new_password):
            return _error(400, "New password must not be blank")
        self._profiles[user] = self._protect(new_password)
        del self._codes[user]
        return _ok(200, reset=True)

    def check_password(self, user: str, password: str) -> bool:
        """Return whether the password is the current one for the user."""
        if user not in self._profiles:
            return False
        salt, digest = self._profiles[user]
        return hmac.compare_digest(digest, self._digest(password, salt))

    def _code_problem(self, user: str, code: str) -> Response | None:
        if user not in self._profiles:
            return _error(404, "User not found")
        if user not in self._codes:
            return _error(400, "No code was requested")
        expected, generated_at = self._codes[user]
        if code != expected:
            return _error(400, "Wrong code")
        if self._clock() > generated_at + 30:  # valid while now <= generated_at + 30
            return _error(400, "Code expired")
        return None

    def _protect(self, password: str) -> tuple[bytes, bytes]:
        salt = os.urandom(16)
        return salt, self._digest(password, salt)

    @staticmethod
    def _digest(password: str, salt: bytes) -> bytes:
        # 1,000 rounds keeps the tests fast. A real service needs a far higher count.
        return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8", "surrogatepass"), salt, 1000)


# ---------------------------------------------------------------- variant 2: throttle and blocklist


class RateLimiter:
    """Variant 2: the throttle."""

    def __init__(self, limit: int, window_seconds: float) -> None:
        if not _is_positive_int(limit):
            raise ValueError("limit must be a positive integer")
        if not _is_number(window_seconds) or window_seconds <= 0:
            raise ValueError("window_seconds must be a positive number")
        self._limit = limit
        self._window = window_seconds
        self._accepted: defaultdict[str, deque[float]] = defaultdict(deque)
        self._last = -math.inf

    def allow(self, user: str, now: float) -> bool:
        """Return whether this request is accepted."""
        if not _is_number(now) or now < self._last:
            raise ValueError("request times must be finite and must not go backwards")
        self._last = now
        recent = self._accepted[user]
        while recent and now - recent[0] >= self._window:
            recent.popleft()
        if len(recent) >= self._limit:
            return False
        recent.append(now)
        return True


def find_banned_words(text: str, banned: Iterable[str]) -> list[str]:
    """Return the distinct banned words that appear in the text as whole words, in alphabetical order."""
    # NFC joins a letter and its separate accent mark, so both spellings of one word agree.
    entries = [unicodedata.normalize("NFC", word) for word in banned]
    # Check before casefold, because casefold can add a mark that is not a word character.
    if any(not re.fullmatch(r"\w+", word) for word in entries):
        raise ValueError("each banned entry must be one non-empty word")
    tokens = re.findall(r"\w+", unicodedata.normalize("NFC", text))
    return sorted({token.casefold() for token in tokens} & {word.casefold() for word in entries})


class PostGuard:
    """Variant 2: the throttle together with the keyword and user blocklist."""

    def __init__(self, limit: int, window_seconds: float,
                 blocked_words: Iterable[str], blocked_users: Iterable[str]) -> None:
        self._limiter = RateLimiter(limit, window_seconds)
        self._words = list(blocked_words)
        self._users = set(blocked_users)
        find_banned_words("", self._words)  # reject a bad blocklist at start-up

    def submit(self, user: str, text: str, now: float) -> Response:
        """Return 201 for an accepted post, 403 for blocked content or users, and 429 when throttled."""
        if user in self._users:
            return _error(403, "User is blocked")
        if not self._limiter.allow(user, now):
            return _error(429, "Too many requests")
        words = find_banned_words(text, self._words)
        if words:
            return Response(403, {"error": "Blocked content", "words": words})
        return _ok(201, text=text)


# ---------------------------------------------------------------- variant 3: return risk


def return_risk_score(rating: float, item_value: float, account_age_days: int) -> int:
    """Variant 3: Return the risk points of one return request."""
    if not _is_number(rating) or not 0 <= rating <= 5:
        raise ValueError("rating must be from 0 to 5")
    if not _is_number(item_value) or item_value < 0:
        raise ValueError("item_value must be a non-negative number")
    if type(account_age_days) is not int or account_age_days < 0:
        raise ValueError("account_age_days must be a non-negative integer")
    score = 0
    if rating < 3:
        score += 40
    if item_value >= 500:
        score += 35
    if account_age_days < 30:
        score += 25
    return score


def is_returnable(rating: float, item_value: float, account_age_days: int) -> bool:
    """Variant 3: Return whether the item can be returned."""
    return return_risk_score(rating, item_value, account_age_days) < 60


# ---------------------------------------------------------------- variants 4 and 5: issues and comments


class IssueTracker:
    """Variants 4 and 5: issue creation, and comments on issues."""

    def __init__(self) -> None:
        self._issues: dict[int, dict[str, Any]] = {}
        self._comments: dict[int, dict[str, Any]] = {}

    def create_issue(self, payload: Mapping[str, Any]) -> Response:
        """Return 201 with the saved issue under the key issue."""
        if not isinstance(payload, Mapping) or not _is_text(payload.get("title")):
            return _error(400, "title is required")
        description = payload.get("description", "")
        if not isinstance(description, str):
            return _error(400, "description must be text")
        issue = {"id": len(self._issues) + 1, "title": payload["title"], "description": description}
        self._issues[issue["id"]] = issue
        return _ok(201, issue=issue)

    def get_issue(self, issue_id: int) -> Response:
        """Return 200 with the issue under the key issue."""
        issue = _find(self._issues, issue_id)
        return _ok(200, issue=issue) if issue else _error(404, "Issue not found")

    def create_comment(self, user: str | None, issue_id: int, text: str) -> Response:
        """Return 201 with the saved comment under the key comment."""
        if not user:
            return _error(401, "Authentication required")
        if _find(self._issues, issue_id) is None:
            return _error(404, "Issue not found")
        if not _is_text(text):
            return _error(400, "Comment text is required")
        comment = {"id": len(self._comments) + 1, "issue_id": issue_id, "author": user, "text": text}
        self._comments[comment["id"]] = comment
        return _ok(201, comment=comment)

    def update_comment(self, user: str | None, comment_id: int, text: str) -> Response:
        """Return 200 with the changed comment under the key comment."""
        if not user:
            return _error(401, "Authentication required")
        comment = _find(self._comments, comment_id)
        if comment is None:
            return _error(404, "Comment not found")
        if comment["author"] != user:
            return _error(403, "You can edit only your own comment")
        if not _is_text(text):
            return _error(400, "Comment text is required")
        comment["text"] = text
        return _ok(200, comment=comment)

    def list_comments(self, issue_id: int) -> Response:
        """Return 200 with the comments of one issue, by ascending id."""
        if _find(self._issues, issue_id) is None:
            return _error(404, "Issue not found")
        return _ok(200, comments=[c for c in self._comments.values() if c["issue_id"] == issue_id])


# ---------------------------------------------------------------- variant 6: review moderation


class ReviewService:
    """Variant 6: reviews with content moderation."""

    def __init__(self, bad_words: Iterable[str]) -> None:
        self._bad_words = list(bad_words)
        find_banned_words("", self._bad_words)
        self._reviews: dict[int, dict[str, Any]] = {}
        self._violations: defaultdict[str, int] = defaultdict(int)
        self._violated_words: defaultdict[str, list[str]] = defaultdict(list)

    def add_review(self, user: str | None, text: str) -> Response:
        """Return 201 with the saved review under the key review."""
        if not user:
            return _error(401, "Authentication required")
        problem = self._moderate(user, text)
        if problem:
            return problem
        review = {"id": len(self._reviews) + 1, "author": user, "text": text}
        self._reviews[review["id"]] = review
        return _ok(201, review=review)

    def edit_review(self, user: str | None, review_id: int, text: str) -> Response:
        """Return 200 with the changed review under the key review."""
        if not user:
            return _error(401, "Authentication required")
        review = _find(self._reviews, review_id)
        if review is None:
            return _error(404, "Review not found")
        if review["author"] != user:
            return _error(403, "You can edit only your own review")
        problem = self._moderate(user, text)
        if problem:
            return problem
        review["text"] = text
        return _ok(200, review=review)

    def get_review(self, review_id: int) -> Response:
        """Return 200 with the review under the key review."""
        review = _find(self._reviews, review_id)
        return _ok(200, review=review) if review else _error(404, "Review not found")

    def moderation_record(self, user: str) -> dict[str, Any]:
        """Return the keys violationCount, violatedWords and isFlagged for the user."""
        count = self._violations.get(user, 0)
        return {"violationCount": count, "violatedWords": list(self._violated_words.get(user, [])),
                "isFlagged": count >= 3}

    def _moderate(self, user: str, text: str) -> Response | None:
        """Both write paths call this one function, so they cannot drift apart."""
        if self._violations.get(user, 0) >= 3:
            return _error(403, "User is flagged")
        if not _is_text(text):
            return _error(400, "Review text is required")
        words = find_banned_words(text, self._bad_words)
        if not words:
            return None
        self._violations[user] += 1
        self._violated_words[user].extend(words)
        return Response(403, {"error": "Review violates the content policy", "words": words})


# ---------------------------------------------------------------- variant 7: watch lists


class WatchListService:
    """Variant 7: movie watch lists."""

    def __init__(self, movie_ids: Iterable[int]) -> None:
        self._movie_ids = set(movie_ids)
        self._lists: dict[int, dict[str, Any]] = {}
        self._next_id = 1  # a counter, because deleted ids must not come back

    def create_list(self, name: str) -> Response:
        """Return 201 with the new list under the key list."""
        if not _is_text(name):
            return _error(400, "Name is required")
        record = {"id": self._next_id, "name": name, "movies": []}
        self._next_id += 1
        self._lists[record["id"]] = record
        return _ok(201, list=record)

    def get_list(self, list_id: int) -> Response:
        """Return 200 with the list under the key list."""
        record = _find(self._lists, list_id)
        return _ok(200, list=record) if record else _error(404, "List not found")

    def rename_list(self, list_id: int, name: str) -> Response:
        """Return 200 with the renamed list under the key list."""
        record = _find(self._lists, list_id)
        if record is None:
            return _error(404, "List not found")
        if not _is_text(name):
            return _error(400, "Name is required")
        record["name"] = name
        return _ok(200, list=record)

    def delete_list(self, list_id: int) -> Response:
        """Return 200 after the list is gone."""
        if _find(self._lists, list_id) is None:
            return _error(404, "List not found")
        del self._lists[list_id]
        return _ok(200, deleted=list_id)

    def add_movies(self, list_id: int, movie_ids: Iterable[int]) -> Response:
        """Return 201 with the list after every given movie is added."""
        record = _find(self._lists, list_id)
        if record is None:
            return _error(404, "List not found")
        new_ids = list(movie_ids)
        # Every check runs before the first write, so a rejected call changes nothing.
        if any(type(m) is not int or m not in self._movie_ids for m in new_ids):
            return _error(404, "Movie not found")
        if len(set(new_ids)) != len(new_ids) or set(new_ids) & set(record["movies"]):
            return _error(409, "Movie is already in the list")
        if not new_ids:
            return _error(400, "At least one movie is required")
        record["movies"].extend(new_ids)
        return _ok(201, list=record)

    def remove_movie(self, list_id: int, movie_id: int) -> Response:
        """Return 200 with the list after the movie is removed."""
        record = _find(self._lists, list_id)
        if record is None:
            return _error(404, "List not found")
        if type(movie_id) is not int or movie_id not in record["movies"]:
            return _error(404, "Movie is not in the list")
        record["movies"].remove(movie_id)
        return _ok(200, list=record)


# ---------------------------------------------------------------- variants 8 and 9: recommendations, search


def recommend_movies(movies: Iterable[Movie], ratings: Mapping[int, float],
                     watched: Iterable[int]) -> list[int]:
    """Variant 8: Return the ids of at most 10 recommended movies, best first."""
    catalog = {movie.id: movie for movie in movies}
    seen = set(watched) | set(ratings)
    if not seen <= set(catalog):
        raise ValueError("a watched or rated movie is not in the catalog")
    if any(not _is_number(r) or not 0 <= r <= 10 for r in ratings.values()):
        raise ValueError("a rating must be from 0 to 10")

    liked: set[str] = set()
    disliked: set[str] = set()
    for movie_id in seen:
        # A watched movie with no rating counts as liked.
        target = disliked if movie_id in ratings and ratings[movie_id] <= 5 else liked
        target.update(catalog[movie_id].genres)
    any_low_rating = any(rating <= 5 for rating in ratings.values())

    boost = Fraction(6, 5)  # an exact 1.2, so equal scores really compare as equal
    ranked: list[tuple[Fraction, Fraction, int]] = []
    for movie in catalog.values():
        if movie.id in seen or movie.average_rating < 7.0:
            continue
        average = Fraction(str(movie.average_rating))
        score = average
        if liked & set(movie.genres):
            score *= boost
        if any_low_rating and not disliked & set(movie.genres):
            score *= boost
        ranked.append((-score, -average, movie.id))
    return [movie_id for _, _, movie_id in sorted(ranked)[:10]]


def search_movies(movies: Iterable[Movie], query: str, field: str = "all") -> list[int]:
    """Variant 9: Return the ids of the published movies that match, most popular first."""
    if field not in ("title", "stars", "all"):
        raise ValueError("field must be title, stars or all")
    needle = query.strip().casefold()
    if not needle:
        return []

    def matches(movie: Movie) -> bool:
        values: list[str] = []
        if field in ("title", "all"):
            values.append(movie.title)
        if field in ("stars", "all"):
            values.extend(movie.stars)
        return any(needle in value.casefold() for value in values)

    found = [movie for movie in movies if movie.published and matches(movie)]
    found.sort(key=lambda m: (-m.popularity, m.title.casefold(), m.id))
    return [movie.id for movie in found]


# ---------------------------------------------------------------- variant 10: return routing


def route_return(raw_request: str) -> str:
    """Variant 10: Return deny, recycle, inspect or restock for one JSON return request."""
    try:
        data = json.loads(raw_request)
    except (ValueError, RecursionError) as exc:
        raise ValueError("the request is not valid JSON") from exc
    if not isinstance(data, dict):
        raise ValueError("the request must be a JSON object")
    days, price = data.get("days_since_delivery"), data.get("price")
    condition, final_sale = data.get("condition"), data.get("final_sale")
    if type(days) is not int or days < 0:
        raise ValueError("days_since_delivery must be a non-negative integer")
    if not _is_number(price) or price < 0:
        raise ValueError("price must be a non-negative number")
    if condition not in ("new", "opened", "damaged"):
        raise ValueError("condition must be new, opened or damaged")
    if type(final_sale) is not bool:
        raise ValueError("final_sale must be true or false")

    if final_sale or days > 30:
        return "deny"
    if condition == "damaged":
        return "recycle"
    if price >= 100:
        return "inspect"
    return "restock"


# ---------------------------------------------------------------- variant 11: actor notifications


class NotificationService:
    """Variant 11: notifications about followed actors."""

    def __init__(self, admins: Iterable[str]) -> None:
        self._admins = set(admins)
        self._followers: defaultdict[str, set[str]] = defaultdict(set)
        self._inbox: defaultdict[str, list[str]] = defaultdict(list)

    def follow(self, user: str | None, actor: str) -> Response:
        """Return 201 for a new follow and 200 for a repeated one."""
        if not user:
            return _error(401, "Authentication required")
        if not _is_text(actor):
            return _error(400, "Actor is required")
        status = 200 if user in self._followers[actor] else 201
        self._followers[actor].add(user)
        return _ok(status, actor=actor)

    def add_movie(self, user: str | None, title: str, cast: Iterable[str]) -> Response:
        """Return 201 with the number of notified users under the key notified."""
        if not user:
            return _error(401, "Authentication required")
        if user not in self._admins:
            return _error(403, "Only an admin can add a movie")
        if not _is_text(title):
            return _error(400, "Title is required")
        # The set union gives one message to a user who follows several cast members.
        receivers: set[str] = set()
        for actor in cast:
            receivers |= self._followers.get(actor, set())
        for receiver in receivers:
            self._inbox[receiver].append(title)
        return _ok(201, title=title, notified=len(receivers))

    def notifications(self, user: str) -> list[str]:
        """Return the titles the user was told about, oldest first."""
        return list(self._inbox.get(user, []))


# ---------------------------------------------------------------- variant 12: blog posts


class BlogService:
    """Variant 12: the blogging API."""

    def __init__(self, users: Mapping[str, str]) -> None:
        self._users = dict(users)  # user id -> display name
        self._posts: list[dict[str, Any]] = []

    def create_post(self, headers: Mapping[str, str], data: Mapping[str, Any]) -> Response:
        """Return 201 with the saved post as the whole body."""
        user_id = self._user_id(headers)
        if user_id is None:
            return _error(401, "A valid X-User-Id header is required")
        if not isinstance(data, Mapping):
            return _error(400, "The request body must be an object")
        for name in ("title", "content", "category"):
            if not _is_text(data.get(name)):
                return _error(400, f"{name} is required")
        content = data["content"]
        excerpt = data.get("excerpt", content[:100])
        tags = data.get("tags", [])
        read_time = data.get("readTime", max(1, math.ceil(len(content.split()) / 200)))
        if not isinstance(excerpt, str):
            return _error(400, "excerpt must be text")
        if not isinstance(tags, list) or not all(isinstance(tag, str) for tag in tags):
            return _error(400, "tags must be a list of text")
        if not _is_positive_int(read_time):
            return _error(400, "readTime must be a positive integer")
        post = {"_id": str(len(self._posts) + 1), "title": data["title"], "content": content,
                "excerpt": excerpt, "category": data["category"], "tags": list(tags),
                "readTime": read_time, "author": {"_id": user_id, "name": self._users[user_id]}}
        self._posts.append(post)
        return _ok(201, **post)

    def my_posts(self, headers: Mapping[str, str]) -> Response:
        """Return 200 with the posts of the calling user under the key posts, oldest first."""
        user_id = self._user_id(headers)
        if user_id is None:
            return _error(401, "A valid X-User-Id header is required")
        return _ok(200, posts=[p for p in self._posts if p["author"]["_id"] == user_id])

    def _user_id(self, headers: Mapping[str, str]) -> str | None:
        for name, value in headers.items():
            if name.lower() == "x-user-id":  # HTTP header names ignore case
                return value if value in self._users else None
        return None


# ---------------------------------------------------------------- variant 13: car rental


class CarRentalService:
    """Variant 13: the car rental backend."""

    def __init__(self) -> None:
        self._cars: dict[int, dict[str, Any]] = {}

    def add_car(self, user: str | None, model: str) -> Response:
        """Return 201 with the saved car under the key car."""
        if not user:
            return _error(401, "Authentication required")
        if not _is_text(model):
            return _error(400, "Model is required")
        car = {"id": len(self._cars) + 1, "owner": user, "model": model}
        self._cars[car["id"]] = car
        return _ok(201, car=car)

    def my_cars(self, user: str | None) -> Response:
        """Return 200 with only the cars that the user owns, by ascending id."""
        if not user:
            return _error(401, "Authentication required")
        return _ok(200, cars=[car for car in self._cars.values() if car["owner"] == user])

    def edit_car(self, user: str | None, car_id: int, model: str) -> Response:
        """Return 200 with the changed car under the key car."""
        if not user:
            return _error(401, "Authentication required")
        car = _find(self._cars, car_id)
        if car is None:
            return _error(404, "Car not found")
        if car["owner"] != user:
            return _error(403, "You can edit only your own car")
        if not _is_text(model):
            return _error(400, "Model is required")
        car["model"] = model
        return _ok(200, car=car)
