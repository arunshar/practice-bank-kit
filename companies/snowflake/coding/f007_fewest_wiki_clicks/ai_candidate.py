"""Click distances and crawls over a wiki that is visible only through a helper.

The module covers the base question (fewest clicks), the route itself, full
crawls with one or many threads, a batched search, and wrappers that add
retries, a cache and a rate limit to the link helper.
"""

from __future__ import annotations

import math
import threading
import time
from collections import deque
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor

GetLinkedPages = Callable[[str], Iterable[str]]
GetLinksOfMany = Callable[[list[str]], Mapping[str, Iterable[str]]]

UNREACHABLE = -1


class TransientApiError(Exception):
    """The link API failed in a way that may work on another try."""


def _require_uri(name: str, uri: str) -> None:
    if not isinstance(uri, str) or not uri:
        raise ValueError(f"{name} must be a non-empty string")


def _require_count(name: str, value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1")


def _require_seconds(name: str, value: float) -> None:
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be a finite number of at least 0")


def shortest_clicks(
    start_uri: str, target_uri: str, get_linked_pages: GetLinkedPages
) -> int:
    """Return the fewest clicks from start_uri to target_uri, or UNREACHABLE.

    Breadth-first search visits pages in order of distance, so the first time
    the target is reached is along a shortest route.
    """
    _require_uri("start_uri", start_uri)
    _require_uri("target_uri", target_uri)

    visited = {start_uri}
    queue = deque([(start_uri, 0)])
    while queue:
        uri, clicks = queue.popleft()
        if uri == target_uri:
            return clicks
        for link in get_linked_pages(uri):
            if link not in visited:
                visited.add(link)
                queue.append((link, clicks + 1))
    return UNREACHABLE


def make_get_linked_pages(
    links: Mapping[str, Sequence[str]],
) -> Callable[[str], list[str]]:
    """Return a get_linked_pages function that answers from a mapping.

    A page without an entry has no links. Each call returns a new list.
    """

    def get_linked_pages(uri: str) -> list[str]:
        return list(links.get(uri, ()))

    return get_linked_pages


def shortest_click_path(
    start_uri: str, target_uri: str, get_linked_pages: GetLinkedPages
) -> list[str]:
    """Return the pages on one shortest route, with both ends included.

    Return [start_uri] when both are the same page, and an empty list when the
    target cannot be reached.
    """
    _require_uri("start_uri", start_uri)
    _require_uri("target_uri", target_uri)
    if start_uri == target_uri:
        return [start_uri]

    visited = {start_uri}
    queue = deque([[start_uri]])
    while queue:
        path = queue.popleft()
        for link in get_linked_pages(path[-1]):
            if link in visited:
                continue
            if link == target_uri:
                return path + [link]
            visited.add(link)
            queue.append(path + [link])
    return []


def crawl_all(start_uri: str, get_linked_pages: GetLinkedPages) -> set[str]:
    """Return every page reachable from start_uri, with start_uri included."""
    _require_uri("start_uri", start_uri)
    visited = {start_uri}
    queue = deque([start_uri])
    while queue:
        uri = queue.popleft()
        for link in get_linked_pages(uri):
            if link not in visited:
                visited.add(link)
                queue.append(link)
    return visited


def crawl_all_parallel(
    start_uri: str, get_linked_pages: GetLinkedPages, max_workers: int = 8
) -> set[str]:
    """Return the same set as crawl_all, using up to max_workers threads.

    The workers share one frontier and one visited set, and a lock guards
    both. The helper runs outside the lock so that calls can overlap. The
    first exception from the helper stops the crawl and is raised.
    """
    _require_uri("start_uri", start_uri)
    _require_count("max_workers", max_workers)

    visited = {start_uri}
    frontier = deque([start_uri])
    error: BaseException | None = None
    lock = threading.Lock()

    def worker() -> None:
        nonlocal error
        while True:
            with lock:
                if error is not None or not frontier:
                    return
                uri = frontier.popleft()
            try:
                links = list(get_linked_pages(uri))
            except BaseException as caught:
                with lock:
                    if error is None:
                        error = caught
                return
            with lock:
                for link in links:
                    if link not in visited:
                        visited.add(link)
                        frontier.append(link)

    threads = [
        threading.Thread(target=worker, daemon=True) for _ in range(max_workers)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    if error is not None:
        raise error
    return visited


def _search_by_level(
    start_uri: str,
    target_uri: str,
    links_of_level: Callable[[list[str]], Iterable[Iterable[str]]],
) -> int:
    """Run a breadth-first search that expands one distance level at a time.

    links_of_level receives all pages of a level and yields one group of links
    per page.
    """
    if start_uri == target_uri:
        return 0
    visited = {start_uri}
    level = [start_uri]
    clicks = 0
    while level:
        clicks += 1
        next_level: list[str] = []
        for links in links_of_level(level):
            for link in links:
                if link == target_uri:
                    return clicks
                if link not in visited:
                    visited.add(link)
                    next_level.append(link)
        level = next_level
    return UNREACHABLE


def shortest_clicks_parallel(
    start_uri: str,
    target_uri: str,
    get_linked_pages: GetLinkedPages,
    max_workers: int = 8,
) -> int:
    """Return the same answer as shortest_clicks, with calls that overlap.

    Each level is fetched by a thread pool and finishes before the next one
    starts, so the order in which calls finish does not affect the answer.
    """
    _require_uri("start_uri", start_uri)
    _require_uri("target_uri", target_uri)
    _require_count("max_workers", max_workers)

    def fetch(uri: str) -> list[str]:
        return list(get_linked_pages(uri))

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        try:
            return _search_by_level(
                start_uri, target_uri, lambda level: pool.map(fetch, level)
            )
        finally:
            pool.shutdown(wait=False, cancel_futures=True)


def shortest_clicks_batched(
    start_uri: str,
    target_uri: str,
    get_links_of_many: GetLinksOfMany,
    batch_size: int,
) -> int:
    """Return the same answer as shortest_clicks, using a helper for many pages.

    get_links_of_many takes a list of 1 to batch_size URIs and returns a
    mapping from each URI to its links. Raise ValueError when an answer leaves
    out a page.
    """
    _require_uri("start_uri", start_uri)
    _require_uri("target_uri", target_uri)
    _require_count("batch_size", batch_size)

    def links_of_level(level: list[str]) -> Iterator[Iterable[str]]:
        for first in range(0, len(level), batch_size):
            batch = level[first : first + batch_size]
            answer = get_links_of_many(batch)
            for uri in batch:
                if uri not in answer:
                    raise ValueError(f"the batch answer has no entry for {uri!r}")
                yield answer[uri]

    return _search_by_level(start_uri, target_uri, links_of_level)


def with_retries(
    get_linked_pages: GetLinkedPages,
    max_attempts: int = 3,
    first_wait: float = 0.1,
    sleep: Callable[[float], None] = time.sleep,
) -> Callable[[str], list[str]]:
    """Return a helper that tries again after a TransientApiError.

    At most max_attempts calls are made per request, and the wait doubles
    after each failure. Any other exception is raised at once.
    """
    _require_count("max_attempts", max_attempts)
    _require_seconds("first_wait", first_wait)

    def fetch(uri: str) -> list[str]:
        wait = first_wait
        attempt = 1
        while True:
            try:
                return list(get_linked_pages(uri))
            except TransientApiError:
                if attempt == max_attempts:
                    raise
            sleep(wait)
            wait *= 2
            attempt += 1

    return fetch


def with_cache(get_linked_pages: GetLinkedPages) -> Callable[[str], list[str]]:
    """Return a helper that remembers each successful answer.

    A failed call is not remembered. Each request returns a new list.
    """
    answers: dict[str, tuple[str, ...]] = {}
    lock = threading.Lock()

    def fetch(uri: str) -> list[str]:
        with lock:
            known = answers.get(uri)
        if known is None:
            known = tuple(get_linked_pages(uri))
            with lock:
                answers[uri] = known
        return list(known)

    return fetch


def with_rate_limit(
    get_linked_pages: GetLinkedPages,
    min_gap: float,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> Callable[[str], list[str]]:
    """Return a helper that releases calls at least min_gap seconds apart.

    The first call does not wait. All threads that use the returned helper
    share the limit.
    """
    _require_seconds("min_gap", min_gap)
    lock = threading.Lock()
    next_start: float | None = None

    def fetch(uri: str) -> list[str]:
        nonlocal next_start
        with lock:
            now = clock()
            while next_start is not None and now < next_start:
                sleep(next_start - now)
                now = clock()
            next_start = now + min_gap
        return list(get_linked_pages(uri))

    return fetch
