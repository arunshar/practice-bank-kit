"""Page logic for a Discover-style news feed, modeled in plain Python.

The interview answer is TypeScript and React. That code is in solution.md.
This module holds the same decisions in a form that can be tested without a
browser: paging, the load state, the scroll trigger and the repeating layout.
"""

from __future__ import annotations

import math
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from itertools import accumulate
from typing import Optional, Sequence, Union

Number = Union[int, float]


@dataclass(frozen=True)
class Article:
    """One news story. The id is a non-empty string that names the story."""

    id: str
    title: str


@dataclass(frozen=True)
class Page:
    """One server answer. next_cursor is None when no page follows."""

    articles: tuple[Article, ...]
    next_cursor: Optional[str]


@dataclass(frozen=True)
class LoadRequest:
    """One page request that the caller must send to the server."""

    token: int
    cursor: Optional[str]
    limit: int


@dataclass(frozen=True)
class CardSlot:
    """The place of one card. Rows and columns count from 0."""

    row: int
    column: int
    span: int


def _check_int(name: str, value: object, minimum: int) -> None:
    """Raise ValueError unless value is a real int that is at least minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}")


def _check_number(name: str, value: object, minimum: Optional[int] = None) -> None:
    """Raise ValueError unless value is finite and not below minimum."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    if not math.isfinite(value) or (minimum is not None and value < minimum):
        raise ValueError(f"{name} is out of range")


def page_after(
    articles: Sequence[Article], cursor: Optional[str], limit: int
) -> Page:
    """Return the page of at most limit articles that follows cursor.

    cursor is None for the first page. Otherwise it is the id of the last
    article of the page before. next_cursor is the id of the last returned
    article, or None when nothing follows it. Raise ValueError for a limit
    below 1, for repeated ids in articles, or for a cursor that is not there.
    """
    _check_int("limit", limit, 1)
    position = {article.id: index for index, article in enumerate(articles)}
    if len(position) != len(articles):
        raise ValueError("article ids must be unique")
    if cursor is None:
        start = 0
    elif cursor in position:
        start = position[cursor] + 1
    else:
        raise ValueError("unknown cursor")
    batch = tuple(articles[start : start + limit])
    has_more = start + limit < len(articles)
    return Page(batch, batch[-1].id if has_more else None)


class FeedLoader:
    """The state of one feed.

    status is "idle", "loading", "error" or "done". articles is a list of the
    stories to draw, in order. error is the last message, or None.
    """

    def __init__(self, page_size: int) -> None:
        """Start an empty, idle feed. Raise ValueError if page_size is below 1."""
        _check_int("page_size", page_size, 1)
        self._page_size = page_size
        # Tokens keep growing across resets, so an old answer never matches.
        self._last_token = 0
        self._clear()

    def _clear(self) -> None:
        self._articles: list[Article] = []
        self._seen_ids: set[str] = set()
        self._requested: set[Optional[str]] = set()
        self._cursor: Optional[str] = None
        self._status = "idle"
        self._error: Optional[str] = None

    @property
    def articles(self) -> list[Article]:
        """Return a new list of the loaded articles, in display order."""
        return list(self._articles)

    @property
    def status(self) -> str:
        """Return "idle", "loading", "error" or "done"."""
        return self._status

    @property
    def error(self) -> Optional[str]:
        """Return the message of the last failure, or None if none is active."""
        return self._error

    def start_load(self) -> Optional[LoadRequest]:
        """Begin the next page load and return its request.

        Return None and change nothing unless the status is "idle".
        """
        return self._begin() if self._status == "idle" else None

    def retry(self) -> Optional[LoadRequest]:
        """Ask again for the page that failed and return its request.

        Return None and change nothing unless the status is "error".
        """
        return self._begin() if self._status == "error" else None

    def _begin(self) -> LoadRequest:
        self._last_token += 1
        self._status = "loading"
        self._error = None
        self._requested.add(self._cursor)
        return LoadRequest(self._last_token, self._cursor, self._page_size)

    def _is_current(self, token: int) -> bool:
        return self._status == "loading" and token == self._last_token

    def resolve(self, token: int, page: Page) -> int:
        """Apply the answer to a request and return how many articles it added.

        Return 0 and change nothing if token is not the active request. Skip
        an article whose id is already in the feed. The status becomes "done"
        when next_cursor is None and "idle" otherwise. If next_cursor was
        already requested, add nothing and set the status to "error".
        """
        if not self._is_current(token):
            return 0
        if page.next_cursor is not None and page.next_cursor in self._requested:
            self._status = "error"
            self._error = "the server repeated a cursor"
            return 0
        before = len(self._articles)
        for article in page.articles:
            if article.id not in self._seen_ids:
                self._seen_ids.add(article.id)
                self._articles.append(article)
        self._cursor = page.next_cursor
        # Only None ends the feed. An empty string is a valid opaque cursor.
        self._status = "done" if page.next_cursor is None else "idle"
        return len(self._articles) - before

    def reject(self, token: int, message: str) -> bool:
        """Record that a request failed and set the status to "error".

        Return False and change nothing if token is not the active request.
        """
        if not self._is_current(token):
            return False
        self._status = "error"
        self._error = message
        return True

    def reset(self) -> None:
        """Return to an empty, idle feed. Answers to older requests do nothing."""
        self._clear()


def should_load_more(
    scroll_top: Number,
    viewport_height: Number,
    content_height: Number,
    threshold: Number,
) -> bool:
    """Return True if at most threshold pixels remain below the viewport.

    scroll_top may be negative. Raise ValueError if another value is negative
    or if any value is not finite.
    """
    _check_number("scroll_top", scroll_top)
    _check_number("viewport_height", viewport_height, 0)
    _check_number("content_height", content_height, 0)
    _check_number("threshold", threshold, 0)
    return content_height - (scroll_top + viewport_height) <= threshold


def _check_pattern(name: str, values: Sequence[int]) -> None:
    if not values:
        raise ValueError(f"{name} must not be empty")
    for value in values:
        _check_int(name, value, 1)


def grid_columns(pattern: Sequence[int]) -> int:
    """Return the fewest columns that let every row fill the width with equal cards.

    pattern[i] is the number of cards in row i of the repeating block. Raise
    ValueError if pattern is empty or holds a value below 1.
    """
    _check_pattern("pattern", pattern)
    return math.lcm(*pattern)


def card_slot(index: int, pattern: Sequence[int] = (1, 3)) -> CardSlot:
    """Return the row, first column and column span of card number index.

    Cards fill each row from left to right, and the rows repeat pattern. Raise
    ValueError for a negative index or a bad pattern.
    """
    _check_int("index", index, 0)
    columns = grid_columns(pattern)
    ends = list(accumulate(pattern))  # Cards used up to the end of each row.
    block, offset = divmod(index, ends[-1])
    row_in_block = bisect_right(ends, offset)
    size = pattern[row_in_block]
    place = offset - (ends[row_in_block] - size)
    span = columns // size
    return CardSlot(block * len(pattern) + row_in_block, place * span, span)


def visible_rows(
    row_count: int,
    row_heights: Sequence[int],
    scroll_top: Number,
    viewport_height: Number,
    overscan: int = 0,
) -> tuple[int, int]:
    """Return (first, stop) for the rows to draw, with stop excluded.

    Row i is row_heights[i % len(row_heights)] pixels tall, with no gaps. A row
    is visible if it shares more than a boundary line with the viewport. Add
    overscan rows on each side, within 0 and row_count. Return (0, 0) if no
    row is visible. Raise ValueError for bad numbers.
    """
    _check_int("row_count", row_count, 0)
    _check_pattern("row_heights", row_heights)
    _check_number("scroll_top", scroll_top)
    _check_number("viewport_height", viewport_height, 0)
    _check_int("overscan", overscan, 0)
    if viewport_height == 0:
        return (0, 0)
    bottoms = list(accumulate(row_heights))
    tops = [0] + bottoms[:-1]
    block_height, rows_per_block = bottoms[-1], len(row_heights)

    def rows_before(y: Number, edges: list[int], touching: bool) -> int:
        """Count rows whose edge is above y, or also at y when touching."""
        if y < 0:
            return 0
        block, rest = divmod(y, block_height)
        find = bisect_right if touching else bisect_left
        return int(block) * rows_per_block + find(edges, rest)

    first = rows_before(scroll_top, bottoms, touching=True)
    stop = min(rows_before(scroll_top + viewport_height, tops, False), row_count)
    if first >= stop:
        return (0, 0)
    return (max(0, first - overscan), min(row_count, stop + overscan))
