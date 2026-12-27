"""Reference solution for k009: state logic of a reorderable list and a post feed."""
from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import date
from typing import Any, Optional, TypeVar

T = TypeVar("T")
Post = dict[str, Any]

SORT_FIELDS = ("title", "author", "published_at")

# [0-9] matches ASCII digits only, while \d also matches other scripts.
_DATE_SHAPE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def _check_position(value: object, limit: int, name: str) -> None:
    """Raise ValueError unless value is a plain int with 0 <= value < limit."""
    # bool is a subclass of int, so compare the exact type.
    if type(value) is not int or not 0 <= value < limit:
        raise ValueError(f"{name} must be an integer from 0 to {limit - 1}, got {value!r}")


# ---------------------------------------------------------------- Part A: list


def move_item(items: Sequence[T], from_index: int, to_index: int) -> list[T]:
    """Return a new list in which the item at from_index sits at to_index.

    The other items keep their relative order. The input is not changed.
    Raise ValueError for a position that is not a valid index of items.
    """
    _check_position(from_index, len(items), "from_index")
    _check_position(to_index, len(items), "to_index")
    result = list(items)
    moved = result.pop(from_index)
    # After the pop, inserting at to_index makes to_index the final position.
    result.insert(to_index, moved)
    return result


def move_up(items: Sequence[T], index: int) -> list[T]:
    """Return a new list with the item at index one place nearer the front.

    The first item stays where it is. Raise ValueError for a bad index.
    """
    _check_position(index, len(items), "index")
    return move_item(items, index, max(index - 1, 0))


def move_down(items: Sequence[T], index: int) -> list[T]:
    """Return a new list with the item at index one place nearer the back.

    The last item stays where it is. Raise ValueError for a bad index.
    """
    _check_position(index, len(items), "index")
    return move_item(items, index, min(index + 1, len(items) - 1))


def button_states(items: Sequence[T]) -> list[tuple[bool, bool]]:
    """Return (can_move_up, can_move_down) for each row, in row order."""
    last = len(items) - 1
    return [(index > 0, index < last) for index in range(len(items))]


def drop_in_gap(items: Sequence[T], from_index: int, gap: int) -> list[T]:
    """Return a new list after the item at from_index is dropped into a gap.

    Gap g is just before the row that has index g before the drag, and gap
    len(items) is after the last row. Raise ValueError for a bad index or gap.
    """
    _check_position(from_index, len(items), "from_index")
    _check_position(gap, len(items) + 1, "gap")
    # Lifting the row shifts every later gap one place to the left.
    to_index = gap - 1 if gap > from_index else gap
    return move_item(items, from_index, to_index)


# --------------------------------------------------------------- Part B: posts


def parse_posts(payload: object) -> list[Post]:
    """Return clean posts, in payload order, from a decoded API response.

    Each result has exactly the keys id, title, author and published_at.
    Raise ValueError when the payload breaks a rule in the question.
    """
    if not isinstance(payload, list):
        raise ValueError("the response must be a list of posts")
    posts: list[Post] = []
    seen: set[int] = set()
    for position, raw in enumerate(payload):
        if not isinstance(raw, dict):
            raise ValueError(f"post {position} is not an object")
        post_id = raw.get("id")
        if type(post_id) is not int or post_id < 1:
            raise ValueError(f"post {position} needs a positive integer id")
        if post_id in seen:
            raise ValueError(f"post id {post_id} appears twice")
        seen.add(post_id)
        for key in SORT_FIELDS:
            if not isinstance(raw.get(key), str):
                raise ValueError(f"post {post_id} needs a text value for {key}")
        published = raw["published_at"]
        if not _DATE_SHAPE.fullmatch(published):
            raise ValueError(f"post {post_id} needs a YYYY-MM-DD date")
        date.fromisoformat(published)  # raises ValueError for 2026-02-30
        posts.append({key: raw[key] for key in ("id", *SORT_FIELDS)})
    return posts


def _check_field(field: object) -> None:
    if field not in SORT_FIELDS:
        raise ValueError(f"unknown sort field {field!r}")


def sort_posts(posts: Sequence[Post], field: str, descending: bool = False) -> list[Post]:
    """Return a new list of the posts ordered by field.

    Text ignores case. Equal values appear by ascending id in both directions.
    The input is not changed. Raise ValueError for an unknown field.
    """
    _check_field(field)
    # Two stable passes: the tie-break first, then the main key. Python keeps
    # equal items in place even with reverse=True, so ids stay ascending.
    by_id = sorted(posts, key=lambda post: post["id"])
    # A YYYY-MM-DD string sorts in date order, and casefold leaves it alone.
    return sorted(by_id, key=lambda post: post[field].casefold(), reverse=descending)


def next_sort(field: str, descending: bool, clicked: str) -> tuple[str, bool]:
    """Return (field, descending) after a click on the header named clicked.

    The active column flips its direction, and another column starts ascending.
    Raise ValueError for an unknown field.
    """
    _check_field(field)
    _check_field(clicked)
    if clicked == field:
        return field, not descending
    return clicked, False


class PostFeed:
    """State of the blog post component.

    Read-only facts: status is "idle", "loading", "ready" or "error", error is
    the message or None, and sort is the current (field, descending) pair.
    """

    def __init__(self) -> None:
        """Start idle, with no posts and the newest posts first."""
        self.status: str = "idle"
        self.error: Optional[str] = None
        self.sort: tuple[str, bool] = ("published_at", True)
        self._posts: list[Post] = []
        self._latest_request = 0

    def start_request(self) -> int:
        """Begin a load and return its request id, which is 1, 2, 3 and so on."""
        self._latest_request += 1
        self.status = "loading"
        self.error = None
        return self._latest_request

    def _is_current(self, request_id: int) -> bool:
        """Say whether this request may still change the feed."""
        if type(request_id) is not int or not 1 <= request_id <= self._latest_request:
            raise ValueError(f"unknown request id {request_id!r}")
        return request_id == self._latest_request and self.status == "loading"

    def receive(self, request_id: int, payload: object) -> bool:
        """Handle an API answer and return whether it changed the feed.

        A malformed payload for the current request gives status "error".
        Raise ValueError for a request id that was never handed out.
        """
        if not self._is_current(request_id):
            return False
        try:
            posts = parse_posts(payload)
        except ValueError as problem:
            return self.fail(request_id, str(problem))
        self._posts = posts
        self.status = "ready"
        return True

    def fail(self, request_id: int, message: str) -> bool:
        """Record a failed request and return whether it changed the feed.

        Raise ValueError for a request id that was never handed out.
        """
        if not self._is_current(request_id):
            return False
        self.status = "error"
        self.error = message
        return True

    def click_header(self, field: str) -> None:
        """Apply a click on a column header. Raise ValueError if it is unknown."""
        self.sort = next_sort(*self.sort, field)

    def visible_posts(self) -> list[Post]:
        """Return copies of the loaded posts in the order that the screen shows."""
        # Copies keep a caller from changing the stored posts by accident.
        return [dict(post) for post in sort_posts(self._posts, *self.sort)]
