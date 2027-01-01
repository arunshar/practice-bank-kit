"""Fewest clicks between wiki pages that are visible only through a helper (f007)."""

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


def _check_uri(name: str, uri: str) -> None:
    if not isinstance(uri, str) or not uri:
        raise ValueError(f"{name} must be a non-empty string")


def _check_count(name: str, value: int) -> None:
    # bool is a subclass of int, so True would otherwise pass as 1.
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1")


# ---------------------------------------------------------------- base problem


def shortest_clicks(
    start_uri: str, target_uri: str, get_linked_pages: GetLinkedPages
) -> int:
    """Return the fewest clicks from start_uri to target_uri, or UNREACHABLE.

    Return 0 when both are the same page. Call get_linked_pages at most once
    per page, and only for pages that are fewer clicks from start_uri than
    target_uri is. Raise ValueError for a URI that is not a non-empty string.
    """
    _check_uri("start_uri", start_uri)
    _check_uri("target_uri", target_uri)
    if start_uri == target_uri:
        return 0
    visited = {start_uri}
    queue = deque([(start_uri, 0)])
    while queue:
        uri, clicks = queue.popleft()
        for link in get_linked_pages(uri):
            if link == target_uri:
                # Checking here, and not when the page leaves the queue, saves
                # the calls for other pages at the same distance.
                return clicks + 1
            if link not in visited:
                visited.add(link)  # Mark at discovery, so it is queued once.
                queue.append((link, clicks + 1))
    return UNREACHABLE


# -------------------------------------------------------------------- variants


def make_get_linked_pages(
    links: Mapping[str, Sequence[str]],
) -> Callable[[str], list[str]]:
    """Return a get_linked_pages function that answers from links.

    A page that links does not contain has no links. Each call returns a new
    list, so a caller cannot change the wiki by changing a result.
    """

    def get_linked_pages(uri: str) -> list[str]:
        return list(links.get(uri, ()))

    return get_linked_pages


def shortest_click_path(
    start_uri: str, target_uri: str, get_linked_pages: GetLinkedPages
) -> list[str]:
    """Return the pages on one shortest route, with both ends included.

    Return [start_uri] when both are the same page, and an empty list when
    target_uri cannot be reached. Any shortest route is accepted. The rules
    for helper calls and for bad input are the same as in shortest_clicks.
    """
    _check_uri("start_uri", start_uri)
    _check_uri("target_uri", target_uri)
    if start_uri == target_uri:
        return [start_uri]
    # One dictionary is both the visited set and the map used to walk back.
    came_from: dict[str, str | None] = {start_uri: None}
    queue = deque([start_uri])
    while queue:
        uri = queue.popleft()
        for link in get_linked_pages(uri):
            if link in came_from:
                continue
            came_from[link] = uri
            if link == target_uri:
                return _walk_back(target_uri, came_from)
            queue.append(link)
    return []


def _walk_back(uri: str, came_from: Mapping[str, str | None]) -> list[str]:
    path = []
    step: str | None = uri
    while step is not None:
        path.append(step)
        step = came_from[step]
    path.reverse()
    return path


def crawl_all(start_uri: str, get_linked_pages: GetLinkedPages) -> set[str]:
    """Return every page reachable from start_uri, with start_uri included.

    Call get_linked_pages exactly once per returned page. Raise ValueError
    for a start_uri that is not a non-empty string.
    """
    _check_uri("start_uri", start_uri)
    visited = {start_uri}
    queue = deque([start_uri])
    while queue:
        for link in get_linked_pages(queue.popleft()):
            if link not in visited:
                visited.add(link)
                queue.append(link)
    return visited


def crawl_all_parallel(
    start_uri: str, get_linked_pages: GetLinkedPages, max_workers: int = 8
) -> set[str]:
    """Return the same set as crawl_all, with helper calls that overlap.

    Call get_linked_pages exactly once per returned page, with at most
    max_workers calls running at once. A slow page does not hold up other
    known pages while a worker is free. An exception from the helper stops the
    crawl and is raised. All workers have ended when this function returns.
    Raise ValueError for a bad start_uri or max_workers.
    """
    _check_uri("start_uri", start_uri)
    _check_count("max_workers", max_workers)
    visited = {start_uri}
    frontier = deque([start_uri])  # Known pages that no worker has taken.
    unfinished = 1  # Pages in the frontier plus pages being fetched.
    error: BaseException | None = None
    changed = threading.Condition()  # Guards the four variables above.

    def worker() -> None:
        nonlocal unfinished, error
        while True:
            with changed:
                # An empty frontier is not the end, because a running call may
                # still find pages. The end is unfinished == 0.
                while not frontier and unfinished and error is None:
                    changed.wait()
                if error is not None or not unfinished:
                    return
                uri = frontier.popleft()
            try:
                links = list(get_linked_pages(uri))  # Slow, so no lock here.
            except BaseException as caught:
                with changed:
                    if error is None:
                        error = caught
                    changed.notify_all()
                return
            with changed:
                for link in links:
                    # The check and the add are one step under the lock.
                    if link not in visited:
                        visited.add(link)
                        frontier.append(link)
                        unfinished += 1
                        changed.notify()
                unfinished -= 1  # Only after the new pages are counted.
                if not unfinished:
                    changed.notify_all()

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


def _clicks_by_level(
    start_uri: str,
    target_uri: str,
    links_of_level: Callable[[list[str]], Iterable[Iterable[str]]],
) -> int:
    """Search one whole distance level at a time.

    links_of_level gets all pages of a level and yields one group of links per
    page. A level ends before the next one starts, so the order in which calls
    finish inside a level cannot change any distance.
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

    At most max_workers helper calls run at once. The rules for helper calls
    and for bad URIs are the same as in shortest_clicks. An exception from the
    helper is raised, unless it comes from a page that shortest_clicks would
    not ask for. Raise ValueError for a bad max_workers.
    """
    _check_uri("start_uri", start_uri)
    _check_uri("target_uri", target_uri)
    _check_count("max_workers", max_workers)
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        try:
            # Only this thread touches the visited set, so it needs no lock.
            return _clicks_by_level(
                start_uri,
                target_uri,
                lambda level: pool.map(lambda uri: list(get_linked_pages(uri)), level),
            )
        finally:
            # Drop calls that have not started. The with block waits for the rest.
            pool.shutdown(wait=False, cancel_futures=True)


# --------------------------------------------- failing and rate-limited helpers


def shortest_clicks_batched(
    start_uri: str,
    target_uri: str,
    get_links_of_many: GetLinksOfMany,
    batch_size: int,
) -> int:
    """Return the same answer as shortest_clicks, using a helper for many pages.

    get_links_of_many takes a list of 1 to batch_size URIs and returns a
    mapping from each URI to its links. Each page is asked for at most once,
    and only when it is fewer clicks from start_uri than target_uri is. Pages
    that are the same number of clicks away share as few calls as possible.
    Raise ValueError for a bad URI or batch_size, or when an answer leaves out
    a page.
    """
    _check_uri("start_uri", start_uri)
    _check_uri("target_uri", target_uri)
    _check_count("batch_size", batch_size)

    def links_of_level(level: list[str]) -> Iterator[Iterable[str]]:
        for first in range(0, len(level), batch_size):
            batch = level[first : first + batch_size]
            answer = get_links_of_many(batch)
            for uri in batch:
                if uri not in answer:
                    raise ValueError(f"the batch answer has no entry for {uri!r}")
                yield answer[uri]

    return _clicks_by_level(start_uri, target_uri, links_of_level)


def with_retries(
    get_linked_pages: GetLinkedPages,
    max_attempts: int = 3,
    first_wait: float = 0.1,
    sleep: Callable[[float], None] = time.sleep,
) -> Callable[[str], list[str]]:
    """Return a helper that tries again after a TransientApiError.

    Make at most max_attempts calls per request. Call sleep(first_wait) after
    the first failure and double the wait after each later one. Raise the
    error of the last attempt without a wait. Any other exception is raised at
    once. Raise ValueError for a bad max_attempts or a negative or non-finite
    first_wait.
    """
    _check_count("max_attempts", max_attempts)
    if not math.isfinite(first_wait) or first_wait < 0:
        raise ValueError("first_wait must be a finite number of at least 0")

    def fetch(uri: str) -> list[str]:
        wait = first_wait
        for _ in range(max_attempts - 1):
            try:
                return list(get_linked_pages(uri))
            except TransientApiError:
                sleep(wait)  # Real code also adds a random part to the wait.
                wait *= 2
        return list(get_linked_pages(uri))  # The last try may raise.

    return fetch


def with_cache(get_linked_pages: GetLinkedPages) -> Callable[[str], list[str]]:
    """Return a helper that remembers each successful answer.

    A failed call is not remembered. Each request returns a new list. Two
    threads that ask for the same new page at once may both reach the API.
    """
    answers: dict[str, tuple[str, ...]] = {}
    lock = threading.Lock()

    def fetch(uri: str) -> list[str]:
        with lock:
            known = answers.get(uri)
        if known is None:
            known = tuple(get_linked_pages(uri))  # Slow, so no lock here.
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

    The first call does not wait. The limit is shared by all threads that use
    the returned helper. Raise ValueError for a negative or non-finite min_gap.
    """
    if not math.isfinite(min_gap) or min_gap < 0:
        raise ValueError("min_gap must be a finite number of at least 0")
    lock = threading.Lock()
    next_start: float | None = None

    def fetch(uri: str) -> list[str]:
        nonlocal next_start
        # Sleeping under the lock is fine here, because every other caller
        # has to wait for a later turn anyway.
        with lock:
            now = clock()
            while next_start is not None and now < next_start:
                sleep(next_start - now)
                now = clock()  # A sleep can last too long, so read the real time.
            next_start = now + min_gap
        return list(get_linked_pages(uri))

    return fetch
