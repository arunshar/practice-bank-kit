"""In-memory implementations of the a001 services.

The module covers the base loan service and the thirteen variants from question.md. Every
handler returns a Response with an HTTP-style status code and a JSON-like body, and error
bodies carry a short message under the key "error".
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

Record = dict[str, Any]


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


def _success(status: int, **body: Any) -> Response:
    """Build a success response whose body is independent of the stored records."""
    return Response(status, copy.deepcopy(body))


def _failure(status: int, message: str, **extra: Any) -> Response:
    """Build an error response."""
    return Response(status, {"error": message, **extra})


def _has_text(value: object) -> bool:
    return isinstance(value, str) and value.strip() != ""


def _is_int(value: object) -> bool:
    """Return whether the value is an int, with booleans excluded."""
    return isinstance(value, int) and not isinstance(value, bool)


def _is_finite_number(value: object) -> bool:
    return _is_int(value) or (isinstance(value, float) and math.isfinite(value))


def _lookup(table: Mapping[int, Record], record_id: object) -> Record | None:
    """Return the record with this id, or None when the id is unknown or not an integer."""
    if not _is_int(record_id):
        return None
    return table.get(record_id)


# ---------------------------------------------------------------- base problem: loans


class LoanService:
    """Peer-to-peer loans between users who hold integer balances."""

    def __init__(self, balances: Mapping[str, int]) -> None:
        if any(not _is_int(amount) or amount < 0 for amount in balances.values()):
            raise ValueError("starting balances must be non-negative integers")
        self._balances: dict[str, int] = dict(balances)
        self._loans: dict[int, Record] = {}

    def balance(self, user: str) -> int:
        """Return the current balance of a known user."""
        if user not in self._balances:
            raise ValueError(f"unknown user: {user!r}")
        return self._balances[user]

    def create_loan(self, borrower: str, amount: int) -> Response:
        """Open a loan request for the borrower."""
        if borrower not in self._balances:
            return _failure(404, "User not found")
        if not _is_int(amount) or amount <= 0:
            return _failure(400, "Amount must be a positive integer")
        loan_id = len(self._loans) + 1
        loan = {
            "id": loan_id,
            "borrower": borrower,
            "lender": None,
            "amount": amount,
            "status": "open",
        }
        self._loans[loan_id] = loan
        return _success(201, loan=loan)

    def list_loans(self, user: str) -> Response:
        """Return the loans that the user borrowed or funded, by ascending id."""
        if user not in self._balances:
            return _failure(404, "User not found")
        loans = [
            loan for loan in self._loans.values()
            if loan["borrower"] == user or loan["lender"] == user
        ]
        return _success(200, loans=loans)

    def fund_loan(self, lender: str, loan_id: int) -> Response:
        """Move the loan amount from the lender to the borrower."""
        if lender not in self._balances:
            return _failure(404, "User not found")
        loan = _lookup(self._loans, loan_id)
        if loan is None:
            return _failure(404, "Loan not found")
        if loan["borrower"] == lender:
            return _failure(403, "You cannot fund your own loan")
        if loan["status"] != "open":
            return _failure(409, "Loan is not open")
        if self._balances[lender] < loan["amount"]:
            return _failure(400, "Insufficient balance")
        self._transfer(lender, loan["borrower"], loan["amount"])
        loan.update(lender=lender, status="funded")
        return _success(200, loan=loan)

    def repay_loan(self, borrower: str, loan_id: int) -> Response:
        """Move the full loan amount from the borrower back to the lender."""
        if borrower not in self._balances:
            return _failure(404, "User not found")
        loan = _lookup(self._loans, loan_id)
        if loan is None:
            return _failure(404, "Loan not found")
        if loan["borrower"] != borrower:
            return _failure(403, "Only the borrower can repay this loan")
        if loan["status"] != "funded":
            return _failure(409, "Loan is not funded")
        if self._balances[borrower] < loan["amount"]:
            return _failure(400, "Insufficient balance")
        self._transfer(borrower, loan["lender"], loan["amount"])
        loan["status"] = "repaid"
        return _success(200, loan=loan)

    def _transfer(self, payer: str, payee: str, amount: int) -> None:
        self._balances[payer] -= amount
        self._balances[payee] += amount


# ---------------------------------------------------------------- variant 1: password reset


class PasswordResetService:
    """Password reset with a six-digit code that expires after 30 seconds."""

    CODE_LIFETIME_SECONDS = 30
    HASH_ROUNDS = 1000

    def __init__(
        self,
        passwords: Mapping[str, str],
        clock: Callable[[], float] = time.time,
        randint: Callable[[int, int], int] = random.SystemRandom().randint,
    ) -> None:
        self._clock = clock
        self._randint = randint
        self._credentials = {user: self._hash_new(pw) for user, pw in passwords.items()}
        self._pending: dict[str, tuple[str, float]] = {}

    def request_code(self, user: str) -> Response:
        """Generate a code for the user and replace any earlier one."""
        if user not in self._credentials:
            return _failure(404, "User not found")
        code = str(self._randint(100000, 999999))
        self._pending[user] = (code, self._clock())
        return _success(201, code=code)

    def verify_code(self, user: str, code: str) -> Response:
        """Check a code without using it up."""
        problem = self._check_code(user, code)
        if problem is not None:
            return problem
        return _success(200, verified=True)

    def reset_password(self, user: str, code: str, new_password: str) -> Response:
        """Store the new password and use up the code."""
        problem = self._check_code(user, code)
        if problem is not None:
            return problem
        if not _has_text(new_password):
            return _failure(400, "New password must not be blank")
        self._credentials[user] = self._hash_new(new_password)
        self._pending.pop(user)
        return _success(200, reset=True)

    def check_password(self, user: str, password: str) -> bool:
        """Return whether the password is the current one for the user."""
        stored = self._credentials.get(user)
        if stored is None:
            return False
        salt, digest = stored
        return hmac.compare_digest(digest, self._hash(password, salt))

    def _check_code(self, user: str, code: str) -> Response | None:
        if user not in self._credentials:
            return _failure(404, "User not found")
        pending = self._pending.get(user)
        if pending is None:
            return _failure(400, "No code was requested")
        expected, generated_at = pending
        if code != expected:
            return _failure(400, "Wrong code")
        if self._clock() > generated_at + self.CODE_LIFETIME_SECONDS:
            return _failure(400, "Code expired")
        return None

    def _hash_new(self, password: str) -> tuple[bytes, bytes]:
        salt = os.urandom(16)
        return salt, self._hash(password, salt)

    def _hash(self, password: str, salt: bytes) -> bytes:
        raw = password.encode("utf-8", "surrogatepass")
        return hashlib.pbkdf2_hmac("sha256", raw, salt, self.HASH_ROUNDS)


# ---------------------------------------------------------------- variant 2: throttle and blocklist


class RateLimiter:
    """Sliding-window rate limiter that keeps the accepted request times of each user."""

    def __init__(self, limit: int, window_seconds: float) -> None:
        if not _is_int(limit) or limit <= 0:
            raise ValueError("limit must be a positive integer")
        if not _is_finite_number(window_seconds) or window_seconds <= 0:
            raise ValueError("window_seconds must be a positive number")
        self._limit = limit
        self._window = window_seconds
        self._history: defaultdict[str, deque[float]] = defaultdict(deque)
        self._latest = -math.inf

    def allow(self, user: str, now: float) -> bool:
        """Return whether the request is accepted, and record it if so."""
        if not _is_finite_number(now) or now < self._latest:
            raise ValueError("request times must be finite and must not go backwards")
        self._latest = now
        history = self._history[user]
        # Evict requests that have left the window.
        while history and now - history[0] > self._window:
            history.popleft()
        if len(history) >= self._limit:
            return False
        history.append(now)
        return True


def find_banned_words(text: str, banned: Iterable[str]) -> list[str]:
    """Return the banned words that occur in the text as whole words, lowercase and sorted."""
    normalized = [unicodedata.normalize("NFC", word) for word in banned]
    if not all(re.fullmatch(r"\w+", word) for word in normalized):
        raise ValueError("each banned entry must be a single word")
    blocklist = {word.casefold() for word in normalized}
    words = re.findall(r"\w+", unicodedata.normalize("NFC", text))
    return sorted(blocklist.intersection(word.casefold() for word in words))


class PostGuard:
    """Moderation hook that combines the user blocklist, the throttle and the keyword filter."""

    def __init__(
        self,
        limit: int,
        window_seconds: float,
        blocked_words: Iterable[str],
        blocked_users: Iterable[str],
    ) -> None:
        self._limiter = RateLimiter(limit, window_seconds)
        self._blocked_words = list(blocked_words)
        self._blocked_users = set(blocked_users)
        find_banned_words("", self._blocked_words)  # validates the entries early

    def submit(self, user: str, text: str, now: float) -> Response:
        """Accept a post, or reject it with 403 or 429."""
        if user in self._blocked_users:
            return _failure(403, "User is blocked")
        if not self._limiter.allow(user, now):
            return _failure(429, "Too many requests")
        hits = find_banned_words(text, self._blocked_words)
        if hits:
            return _failure(403, "Blocked content", words=hits)
        return _success(201, text=text)


# ---------------------------------------------------------------- variant 3: return risk

LOW_RATING, LOW_RATING_POINTS = 3, 40
HIGH_VALUE, HIGH_VALUE_POINTS = 500, 35
NEW_ACCOUNT_DAYS, NEW_ACCOUNT_POINTS = 30, 25
NON_RETURNABLE_SCORE = 60


def return_risk_score(rating: float, item_value: float, account_age_days: int) -> int:
    """Return the risk points of one return request."""
    if not _is_finite_number(rating) or not 0 <= rating <= 5:
        raise ValueError("rating must be from 0 to 5")
    if not _is_finite_number(item_value) or item_value < 0:
        raise ValueError("item_value must be a non-negative number")
    if not _is_int(account_age_days) or account_age_days < 0:
        raise ValueError("account_age_days must be a non-negative integer")
    score = 0
    if rating < LOW_RATING:
        score += LOW_RATING_POINTS
    if item_value >= HIGH_VALUE:
        score += HIGH_VALUE_POINTS
    if account_age_days < NEW_ACCOUNT_DAYS:
        score += NEW_ACCOUNT_POINTS
    return score


def is_returnable(rating: float, item_value: float, account_age_days: int) -> bool:
    """Return whether the risk score is low enough to allow the return."""
    return return_risk_score(rating, item_value, account_age_days) < NON_RETURNABLE_SCORE


# ---------------------------------------------------------------- variants 4 and 5: issues and comments


class IssueTracker:
    """Issues and the comments that belong to them."""

    def __init__(self) -> None:
        self._issues: dict[int, Record] = {}
        self._comments: dict[int, Record] = {}

    def create_issue(self, payload: Mapping[str, Any]) -> Response:
        """Validate the payload and save a new issue."""
        if not isinstance(payload, Mapping):
            return _failure(400, "The request body must be an object")
        title = payload.get("title")
        description = payload.get("description", "")
        if not _has_text(title):
            return _failure(400, "title is required")
        if not isinstance(description, str):
            return _failure(400, "description must be text")
        issue_id = len(self._issues) + 1
        issue = {"id": issue_id, "title": title, "description": description}
        self._issues[issue_id] = issue
        return _success(201, issue=issue)

    def get_issue(self, issue_id: int) -> Response:
        """Return one issue."""
        issue = _lookup(self._issues, issue_id)
        if issue is None:
            return _failure(404, "Issue not found")
        return _success(200, issue=issue)

    def create_comment(self, user: str | None, issue_id: int, text: str) -> Response:
        """Save a comment and link it to its issue."""
        if not user:
            return _failure(401, "Authentication required")
        if _lookup(self._issues, issue_id) is None:
            return _failure(404, "Issue not found")
        if not _has_text(text):
            return _failure(400, "Comment text is required")
        comment_id = len(self._comments) + 1
        comment = {"id": comment_id, "issue_id": issue_id, "author": user, "text": text}
        self._comments[comment_id] = comment
        return _success(201, comment=comment)

    def update_comment(self, user: str | None, comment_id: int, text: str) -> Response:
        """Change the text of the user's own comment."""
        if not user:
            return _failure(401, "Authentication required")
        comment = _lookup(self._comments, comment_id)
        if comment is None:
            return _failure(404, "Comment not found")
        if comment["author"] != user:
            return _failure(403, "You can edit only your own comments")
        if not _has_text(text):
            return _failure(400, "Comment text is required")
        comment["text"] = text
        return _success(200, comment=comment)

    def list_comments(self, issue_id: int) -> Response:
        """Return the comments of one issue, by ascending id."""
        if _lookup(self._issues, issue_id) is None:
            return _failure(404, "Issue not found")
        comments = [c for c in self._comments.values() if c["issue_id"] == issue_id]
        return _success(200, comments=comments)


# ---------------------------------------------------------------- variant 6: review moderation


class ReviewService:
    """Reviews that pass a bad-word check, with a strike count for each user."""

    MAX_STRIKES = 3

    def __init__(self, bad_words: Iterable[str]) -> None:
        self._bad_words = list(bad_words)
        find_banned_words("", self._bad_words)  # validates the entries early
        self._reviews: dict[int, Record] = {}
        self._strikes: dict[str, int] = {}
        self._words_used: dict[str, list[str]] = {}

    def add_review(self, user: str | None, text: str) -> Response:
        """Save a new review after moderation."""
        if not user:
            return _failure(401, "Authentication required")
        rejection = self._moderate(user, text)
        if rejection is not None:
            return rejection
        review_id = len(self._reviews) + 1
        review = {"id": review_id, "author": user, "text": text}
        self._reviews[review_id] = review
        return _success(201, review=review)

    def edit_review(self, user: str | None, review_id: int, text: str) -> Response:
        """Change the text of the user's own review after moderation."""
        if not user:
            return _failure(401, "Authentication required")
        review = _lookup(self._reviews, review_id)
        if review is None:
            return _failure(404, "Review not found")
        if review["author"] != user:
            return _failure(403, "You can edit only your own reviews")
        rejection = self._moderate(user, text)
        if rejection is not None:
            return rejection
        review["text"] = text
        return _success(200, review=review)

    def get_review(self, review_id: int) -> Response:
        """Return one review."""
        review = _lookup(self._reviews, review_id)
        if review is None:
            return _failure(404, "Review not found")
        return _success(200, review=review)

    def moderation_record(self, user: str) -> dict[str, Any]:
        """Return the violation count, the recorded words and the flag of the user."""
        return {
            "violationCount": self._strikes.get(user, 0),
            "violatedWords": list(self._words_used.get(user, [])),
            "isFlagged": self._is_flagged(user),
        }

    def _is_flagged(self, user: str) -> bool:
        return self._strikes.get(user, 0) >= self.MAX_STRIKES

    def _moderate(self, user: str, text: str) -> Response | None:
        """Return a rejection, or None when the text can be saved."""
        if self._is_flagged(user):
            return _failure(403, "User is flagged")
        if not _has_text(text):
            return _failure(400, "Review text is required")
        hits = find_banned_words(text, self._bad_words)
        if not hits:
            return None
        self._strikes[user] = self._strikes.get(user, 0) + 1
        self._words_used.setdefault(user, []).extend(hits)
        return _failure(403, "Review violates the content policy", words=hits)


# ---------------------------------------------------------------- variant 7: watch lists


class WatchListService:
    """Named movie lists over a fixed catalog of movie ids."""

    def __init__(self, movie_ids: Iterable[int]) -> None:
        self._catalog = set(movie_ids)
        self._lists: dict[int, Record] = {}
        self._next_id = 1

    def create_list(self, name: str) -> Response:
        """Create an empty list."""
        if not _has_text(name):
            return _failure(400, "Name is required")
        record = {"id": self._next_id, "name": name, "movies": []}
        self._lists[self._next_id] = record
        self._next_id += 1
        return _success(201, list=record)

    def get_list(self, list_id: int) -> Response:
        """Return one list."""
        record = _lookup(self._lists, list_id)
        if record is None:
            return _failure(404, "List not found")
        return _success(200, list=record)

    def rename_list(self, list_id: int, name: str) -> Response:
        """Change the name of a list."""
        record = _lookup(self._lists, list_id)
        if record is None:
            return _failure(404, "List not found")
        if not _has_text(name):
            return _failure(400, "Name is required")
        record["name"] = name
        return _success(200, list=record)

    def delete_list(self, list_id: int) -> Response:
        """Delete a list and return its id."""
        if _lookup(self._lists, list_id) is None:
            return _failure(404, "List not found")
        del self._lists[list_id]
        return _success(200, deleted=list_id)

    def add_movies(self, list_id: int, movie_ids: Iterable[int]) -> Response:
        """Add one or more movies to a list, in the given order."""
        record = _lookup(self._lists, list_id)
        if record is None:
            return _failure(404, "List not found")
        requested = list(movie_ids)
        if not all(_is_int(movie_id) and movie_id in self._catalog for movie_id in requested):
            return _failure(404, "Movie not found")
        if not requested:
            return _failure(400, "At least one movie is required")
        present = set(record["movies"])
        for movie_id in requested:
            if movie_id in present:
                return _failure(409, "Movie is already in the list")
            present.add(movie_id)
            record["movies"].append(movie_id)
        return _success(201, list=record)

    def remove_movie(self, list_id: int, movie_id: int) -> Response:
        """Remove one movie from a list."""
        record = _lookup(self._lists, list_id)
        if record is None:
            return _failure(404, "List not found")
        if not _is_int(movie_id) or movie_id not in record["movies"]:
            return _failure(404, "Movie is not in the list")
        record["movies"].remove(movie_id)
        return _success(200, list=record)


# ---------------------------------------------------------------- variants 8 and 9: recommendations, search

MIN_AVERAGE_RATING = 7.0
MAX_RECOMMENDATIONS = 10
GENRE_BOOST = Fraction(6, 5)


def recommend_movies(
    movies: Iterable[Movie], ratings: Mapping[int, float], watched: Iterable[int]
) -> list[int]:
    """Return the ids of up to 10 recommended movies, best first."""
    catalog = {movie.id: movie for movie in movies}
    seen = set(ratings) | set(watched)
    if any(movie_id not in catalog for movie_id in seen):
        raise ValueError("a watched or rated movie is not in the catalog")
    if any(not _is_finite_number(r) or not 0 <= r <= 10 for r in ratings.values()):
        raise ValueError("a rating must be from 0 to 10")

    low_rated = {movie_id for movie_id, rating in ratings.items() if rating <= 5}
    preferred = {genre for movie_id in seen - low_rated for genre in catalog[movie_id].genres}
    avoided = {genre for movie_id in low_rated for genre in catalog[movie_id].genres}

    def rank(movie: Movie) -> tuple[Fraction, Fraction, int]:
        average = Fraction(str(movie.average_rating))
        score = average
        if not preferred.isdisjoint(movie.genres):
            score *= GENRE_BOOST
        if low_rated and avoided.isdisjoint(movie.genres):
            score *= GENRE_BOOST
        return (-score, -average, movie.id)

    candidates = [
        movie for movie in catalog.values()
        if movie.id not in seen and movie.average_rating >= MIN_AVERAGE_RATING
    ]
    candidates.sort(key=rank)
    return [movie.id for movie in candidates[:MAX_RECOMMENDATIONS]]


def search_movies(movies: Iterable[Movie], query: str, field: str = "all") -> list[int]:
    """Return the ids of the published movies that match the query, most popular first."""
    if field not in {"title", "stars", "all"}:
        raise ValueError("field must be title, stars or all")
    needle = query.strip().casefold()
    if not needle:
        return []

    def searchable(movie: Movie) -> list[str]:
        if field == "title":
            return [movie.title]
        if field == "stars":
            return list(movie.stars)
        return [movie.title, *movie.stars]

    hits = [
        movie for movie in movies
        if movie.published and any(needle in value.casefold() for value in searchable(movie))
    ]
    hits.sort(key=lambda movie: (-movie.popularity, movie.title.casefold(), movie.id))
    return [movie.id for movie in hits]


# ---------------------------------------------------------------- variant 10: return routing

RETURN_WINDOW_DAYS = 30
INSPECTION_PRICE = 100


def route_return(raw_request: str) -> str:
    """Return deny, recycle, inspect or restock for one JSON return request."""
    try:
        request = json.loads(raw_request)
    except (ValueError, RecursionError) as exc:
        raise ValueError("the request is not valid JSON") from exc
    if not isinstance(request, dict):
        raise ValueError("the request must be a JSON object")

    days = request.get("days_since_delivery")
    price = request.get("price")
    condition = request.get("condition")
    final_sale = request.get("final_sale")
    if not _is_int(days) or days < 0:
        raise ValueError("days_since_delivery must be a non-negative integer")
    if not _is_finite_number(price) or price < 0:
        raise ValueError("price must be a non-negative number")
    if condition not in ("new", "opened", "damaged"):
        raise ValueError("condition must be new, opened or damaged")
    if not isinstance(final_sale, bool):
        raise ValueError("final_sale must be true or false")

    if final_sale:
        return "deny"
    if condition == "damaged":
        return "recycle"
    if days > RETURN_WINDOW_DAYS:
        return "deny"
    if price >= INSPECTION_PRICE:
        return "inspect"
    return "restock"


# ---------------------------------------------------------------- variant 11: actor notifications


class NotificationService:
    """Tells users about new movies with the actors they follow."""

    def __init__(self, admins: Iterable[str]) -> None:
        self._admins = set(admins)
        self._followers: dict[str, set[str]] = {}
        self._inbox: dict[str, list[str]] = {}

    def follow(self, user: str | None, actor: str) -> Response:
        """Follow an actor. A repeated follow returns 200."""
        if not user:
            return _failure(401, "Authentication required")
        if not _has_text(actor):
            return _failure(400, "Actor is required")
        followers = self._followers.setdefault(actor, set())
        status = 200 if user in followers else 201
        followers.add(user)
        return _success(status, actor=actor)

    def add_movie(self, user: str | None, title: str, cast: Iterable[str]) -> Response:
        """Announce a new movie to the followers of its cast."""
        if not user:
            return _failure(401, "Authentication required")
        if user not in self._admins:
            return _failure(403, "Only an admin can add a movie")
        if not _has_text(title):
            return _failure(400, "Title is required")
        audience = {follower for actor in cast for follower in self._followers.get(actor, ())}
        for follower in audience:
            self._inbox.setdefault(follower, []).append(title)
        return _success(201, title=title, notified=len(audience))

    def notifications(self, user: str) -> list[str]:
        """Return the titles the user was told about, oldest first."""
        return list(self._inbox.get(user, []))


# ---------------------------------------------------------------- variant 12: blog posts


class BlogService:
    """Blog posts that belong to the user named in the X-User-Id header."""

    EXCERPT_LENGTH = 100
    WORDS_PER_MINUTE = 200

    def __init__(self, users: Mapping[str, str]) -> None:
        self._users = dict(users)
        self._posts: list[Record] = []

    def create_post(self, headers: Mapping[str, str], data: Mapping[str, Any]) -> Response:
        """Validate the body, fill the defaults and save the post."""
        user_id = self._authenticate(headers)
        if user_id is None:
            return _failure(401, "A valid X-User-Id header is required")
        if not isinstance(data, Mapping):
            return _failure(400, "The request body must be an object")
        for field in ("title", "content", "category"):
            if not _has_text(data.get(field)):
                return _failure(400, f"{field} is required")

        content = data["content"]
        minutes = math.ceil(len(content.split()) / self.WORDS_PER_MINUTE)
        excerpt = data.get("excerpt", content[: self.EXCERPT_LENGTH])
        tags = data.get("tags", [])
        read_time = data.get("readTime", minutes)
        if not isinstance(excerpt, str):
            return _failure(400, "excerpt must be text")
        if not isinstance(tags, list) or any(not isinstance(tag, str) for tag in tags):
            return _failure(400, "tags must be a list of text")
        if not _is_int(read_time) or read_time <= 0:
            return _failure(400, "readTime must be a positive integer")

        post = {
            "_id": str(len(self._posts) + 1),
            "title": data["title"],
            "content": content,
            "excerpt": excerpt,
            "category": data["category"],
            "tags": list(tags),
            "readTime": read_time,
            "author": {"_id": user_id, "name": self._users[user_id]},
        }
        self._posts.append(post)
        return _success(201, **post)

    def my_posts(self, headers: Mapping[str, str]) -> Response:
        """Return the posts of the calling user, oldest first."""
        user_id = self._authenticate(headers)
        if user_id is None:
            return _failure(401, "A valid X-User-Id header is required")
        posts = [post for post in self._posts if post["author"]["_id"] == user_id]
        return _success(200, posts=posts)

    def _authenticate(self, headers: Mapping[str, str]) -> str | None:
        for name, value in headers.items():
            if name.lower() == "x-user-id":
                return value if value in self._users else None
        return None


# ---------------------------------------------------------------- variant 13: car rental


class CarRentalService:
    """Cars that users offer for rent."""

    def __init__(self) -> None:
        self._cars: dict[int, Record] = {}

    def add_car(self, user: str | None, model: str) -> Response:
        """Save a new car for the user."""
        if not user:
            return _failure(401, "Authentication required")
        if not _has_text(model):
            return _failure(400, "Model is required")
        car_id = len(self._cars) + 1
        car = {"id": car_id, "owner": user, "model": model}
        self._cars[car_id] = car
        return _success(201, car=car)

    def my_cars(self, user: str | None) -> Response:
        """Return the cars that the user owns, by ascending id."""
        if not user:
            return _failure(401, "Authentication required")
        return _success(200, cars=[car for car in self._cars.values() if car["owner"] == user])

    def edit_car(self, user: str | None, car_id: int, model: str) -> Response:
        """Change the model of the user's own car."""
        if not user:
            return _failure(401, "Authentication required")
        car = _lookup(self._cars, car_id)
        if car is None:
            return _failure(404, "Car not found")
        if car["owner"] != user:
            return _failure(403, "You can edit only your own cars")
        if not _has_text(model):
            return _failure(400, "Model is required")
        car["model"] = model
        return _success(200, car=car)
