"""Collect the negative reviews from a chain of pages."""

from __future__ import annotations

import re
import threading
import unicodedata
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass

# A run of letters and digits in any script. The underscore is excluded.
# An accent (U+0300 to U+036F) after a letter stays part of the word.
_WORD = re.compile(r"[^\W_](?:[^\W_]|[\u0300-\u036f])*")


class FetchError(Exception):
    """A page could not be read. The caller's fetch function raises it."""


@dataclass(frozen=True)
class Review:
    """One movie review. A field that is not a string raises ValueError."""

    review_id: str
    movie: str
    text: str

    def __post_init__(self) -> None:
        for value in (self.review_id, self.movie, self.text):
            if not isinstance(value, str):
                raise ValueError("every review field must be a string")


@dataclass(frozen=True)
class Page:
    """The reviews of one page and the URL of the next page.

    next_url is None on the last page. An empty or non-string next_url, or an
    item that is not a Review, raises ValueError.
    """

    reviews: tuple[Review, ...]
    next_url: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.reviews, (list, tuple)):
            raise ValueError("reviews must be a list or a tuple")
        if not all(isinstance(review, Review) for review in self.reviews):
            raise ValueError("every item on a page must be a Review")
        # Take a private copy, so a later change to the caller's list is harmless.
        object.__setattr__(self, "reviews", tuple(self.reviews))
        if self.next_url is not None:
            if not isinstance(self.next_url, str) or not self.next_url:
                raise ValueError("next_url must be None or a non-empty string")


@dataclass(frozen=True)
class RunResult:
    """What a run has collected so far.

    reviews holds the negative reviews in reading order. pages holds the URLs
    read, in order. stopped is "end", "loop", "page_limit" or "failed".
    next_url is the URL that was not read, or None when stopped is "end".
    """

    reviews: tuple[Review, ...]
    pages: tuple[str, ...]
    stopped: str
    next_url: str | None


Fetch = Callable[[str], Page]


def _check_url(url: object) -> None:
    if not isinstance(url, str) or not url:
        raise ValueError("a URL must be a non-empty string")


def _check_count(name: str, value: object) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1")


def _words(text: str) -> Iterator[str]:
    """Yield the words of text one at a time, ready for comparison."""
    # NFC joins a letter and its accent, so both spellings of "é" are equal.
    for match in _WORD.finditer(unicodedata.normalize("NFC", text)):
        # Case folding can split a letter from its accent, so compose again.
        yield unicodedata.normalize("NFC", match.group().casefold())


def _keyword_words(keywords: Iterable[str]) -> list[tuple[str, ...]]:
    """Split each keyword into words, and reject unusable keywords."""
    if isinstance(keywords, str):
        raise ValueError("keywords must be a collection, not one string")
    result = []
    for keyword in keywords:
        if not isinstance(keyword, str):
            raise ValueError("every keyword must be a string")
        parts = tuple(_words(keyword))
        if not parts:
            raise ValueError("a keyword must contain a letter or a digit")
        result.append(parts)
    return result


class KeywordMatcher:
    """Decide whether a text contains at least one keyword as a whole word."""

    def __init__(self, keywords: Iterable[str]) -> None:
        """Store the keywords. Raise ValueError unless each is one word."""
        split = _keyword_words(keywords)
        if any(len(parts) != 1 for parts in split):
            raise ValueError("each keyword must be exactly one word")
        self._keywords = frozenset(parts[0] for parts in split)

    def matches(self, text: str) -> bool:
        """Return True when some word of text equals a keyword."""
        return any(word in self._keywords for word in _words(text))


class PhraseMatcher:
    """Decide whether a text contains a keyword of one or more words."""

    def __init__(self, phrases: Iterable[str]) -> None:
        """Store the phrases. Raise ValueError for a phrase with no word."""
        # Each trie node maps a word to a child. The key None marks an end.
        self._root: dict = {}
        for parts in _keyword_words(phrases):
            node = self._root
            for word in parts:
                node = node.setdefault(word, {})
            node[None] = True

    def matches(self, text: str) -> bool:
        """Return True when all words of a phrase appear in a row in text."""
        active: list[dict] = []  # phrases that the previous words began
        for word in _words(text):
            following = []
            for node in (*active, self._root):
                child = node.get(word)
                if child is None:
                    continue
                if None in child:
                    return True
                following.append(child)
            active = following
        return False


class NegativeReviewCollector:
    """Follow a chain of pages and keep the reviews that the matcher accepts.

    fetch takes a URL and returns its Page, or raises FetchError. matcher has a
    method matches(text) that returns a bool.
    """

    def __init__(self, fetch: Fetch, matcher: KeywordMatcher | PhraseMatcher) -> None:
        self._fetch = fetch
        self._matcher = matcher

    # ----- base problem -----

    def collect(self, start_url: str) -> list[Review]:
        """Return every negative review of the chain in reading order.

        The chain ends at a page with no next URL, or just before a URL that
        was already read. An error from fetch reaches the caller.
        """
        return list(self.iter_negative(start_url))

    # ----- variant 1 -----

    def iter_negative(self, start_url: str) -> Iterator[Review]:
        """Return an iterator over the reviews that collect would return.

        A page is fetched only when the caller asks for a review that the
        earlier pages do not hold.
        """
        _check_url(start_url)  # checked now, before the first next() call
        return self._walk(start_url)

    def _walk(self, start_url: str) -> Iterator[Review]:
        seen: set[str] = set()
        url: str | None = start_url
        while url is not None and url not in seen:
            seen.add(url)
            page = self._read(url)
            yield from self._negative(page)
            url = page.next_url

    # ----- variant 2 -----

    def collect_unique(self, start_url: str) -> list[Review]:
        """Return the reviews of collect with one review per review_id.

        The first negative copy of each review_id is the one that stays.
        """
        first: dict[str, Review] = {}
        for review in self.iter_negative(start_url):
            first.setdefault(review.review_id, review)
        return list(first.values())

    # ----- variant 4 -----

    def run(
        self, start_url: str, *, max_pages: int | None = None, max_attempts: int = 1
    ) -> RunResult:
        """Read at most max_pages pages and report the progress.

        Each page gets up to max_attempts calls to fetch. When all of them
        raise FetchError, the result has stopped == "failed". Other errors
        reach the caller. None for max_pages means no limit.
        """
        _check_url(start_url)
        fresh = RunResult((), (), "page_limit", start_url)
        return self._advance(fresh, max_pages, max_attempts)

    def resume(
        self, result: RunResult, *, max_pages: int | None = None, max_attempts: int = 1
    ) -> RunResult:
        """Continue an earlier result and return the combined result.

        max_pages counts only the pages of this call. A result that stopped at
        "end" or "loop" is returned unchanged.
        """
        return self._advance(result, max_pages, max_attempts)

    def _advance(
        self, before: RunResult, max_pages: int | None, max_attempts: int
    ) -> RunResult:
        if max_pages is not None:
            _check_count("max_pages", max_pages)
        _check_count("max_attempts", max_attempts)
        reviews, pages = list(before.reviews), list(before.pages)
        seen = set(pages)
        url = before.next_url
        read_now = 0
        while True:
            # The order of these checks decides which reason is reported.
            if url is None:
                stopped = "end"
            elif url in seen:
                stopped = "loop"
            elif read_now == max_pages:
                stopped = "page_limit"
            else:
                page = self._read_with_retries(url, max_attempts)
                if page is not None:
                    seen.add(url)
                    pages.append(url)
                    reviews.extend(self._negative(page))
                    read_now += 1
                    url = page.next_url
                    continue
                stopped = "failed"
            return RunResult(tuple(reviews), tuple(pages), stopped, url)

    def _read_with_retries(self, url: str, max_attempts: int) -> Page | None:
        for _ in range(max_attempts):
            try:
                return self._read(url)
            except FetchError:
                continue  # production code waits here before the next attempt
        return None

    # ----- variant 5 -----

    def collect_many(self, start_urls: Iterable[str], workers: int) -> list[list[Review]]:
        """Return collect(url) for each start URL, in the order given.

        Up to workers chains are read at the same time, and no URL is fetched
        twice in one call. When chains fail, the error of the first failing
        chain in the order given reaches the caller. fetch and the matcher
        must be safe to call from several threads.
        """
        if isinstance(start_urls, str):
            raise ValueError("start_urls must be a collection, not one string")
        starts = list(start_urls)
        for url in starts:
            _check_url(url)
        _check_count("workers", workers)

        # One entry per URL: a promise of (negative reviews, next URL).
        slots: dict[str, Future] = {}
        lock = threading.Lock()

        def load(url: str) -> tuple[list[Review], str | None]:
            with lock:
                slot = slots.get(url)
                owner = slot is None
                if slot is None:
                    slot = slots[url] = Future()
            if owner:
                # The owner never waits for another slot before it fills this
                # one, so two chains cannot wait for each other.
                try:
                    page = self._read(url)
                    slot.set_result((self._negative(page), page.next_url))
                except BaseException as error:
                    slot.set_exception(error)
            return slot.result()

        def follow(start: str) -> list[Review]:
            found: list[Review] = []
            seen: set[str] = set()
            url: str | None = start
            while url is not None and url not in seen:
                seen.add(url)
                reviews, url = load(url)
                found.extend(reviews)
            return found

        with ThreadPoolExecutor(max_workers=workers) as pool:
            return list(pool.map(follow, starts))

    # ----- shared helpers -----

    def _read(self, url: str) -> Page:
        page = self._fetch(url)
        if not isinstance(page, Page):
            raise ValueError("fetch must return a Page")
        return page

    def _negative(self, page: Page) -> list[Review]:
        return [r for r in page.reviews if self._matcher.matches(r.text)]
