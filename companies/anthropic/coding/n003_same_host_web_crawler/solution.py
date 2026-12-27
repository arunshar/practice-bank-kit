"""Crawl every page on one hostname, serially and concurrently (n003)."""

from __future__ import annotations

import asyncio
import threading
from collections import deque
from concurrent.futures import Future, ThreadPoolExecutor
from queue import SimpleQueue
from typing import Protocol
from urllib.parse import urlparse


class HtmlParser(Protocol):
    """The parser that the interviewer supplies."""

    def getUrls(self, url: str) -> list[str]:
        """Fetch one page and return the URLs that it links to."""
        ...


class AsyncHtmlParser(Protocol):
    """The same parser with a coroutine method."""

    async def getUrls(self, url: str) -> list[str]:
        """Fetch one page and return the URLs that it links to."""
        ...


def _hostname(url: str) -> str | None:
    """Return the lower-case hostname, or None when the URL has none."""
    try:
        return urlparse(url).hostname
    except ValueError:  # For example "http://[bad/".
        return None


def _start_host(start_url: str) -> str:
    host = _hostname(start_url)
    if not host:
        raise ValueError(f"the start URL has no hostname: {start_url!r}")
    return host


def _check_count(name: str, value: int) -> None:
    # bool is a subclass of int, so True would otherwise pass as 1.
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1")


# ---------------------------------------------------------------- Part 1


def crawl(startUrl: str, htmlParser: HtmlParser) -> list[str]:
    """Return every URL reachable from startUrl on its hostname, in any order.

    Fetch each returned URL exactly once and no other URL. Raise ValueError
    when startUrl has no hostname. An exception from getUrls is passed on.
    """
    host = _start_host(startUrl)
    seen = {startUrl}
    frontier = deque([startUrl])
    while frontier:
        for link in htmlParser.getUrls(frontier.popleft()):
            if link not in seen and _hostname(link) == host:
                seen.add(link)  # Mark at discovery, not at fetch.
                frontier.append(link)
    return list(seen)


# ---------------------------------------------------------------- Part 2


def crawl_concurrent(
    startUrl: str, htmlParser: HtmlParser, max_workers: int = 8
) -> list[str]:
    """Return the same URLs as crawl, with up to max_workers fetches at once.

    Fetch each returned URL exactly once. A slow page does not hold up other
    known pages while a worker is free. An exception from getUrls stops the
    crawl and is raised. Raise ValueError for a bad startUrl or max_workers.
    """
    host = _start_host(startUrl)
    _check_count("max_workers", max_workers)
    # Only the calling thread touches `seen` and `in_flight`, so they need no
    # lock. Workers fetch pages and hand results back through `finished`.
    seen = {startUrl}
    finished: SimpleQueue[Future[list[str]]] = SimpleQueue()

    with ThreadPoolExecutor(max_workers=max_workers) as pool:

        def submit(url: str) -> None:
            pool.submit(htmlParser.getUrls, url).add_done_callback(finished.put)

        submit(startUrl)
        in_flight = 1  # Pages submitted whose links are not yet processed.
        try:
            while in_flight:
                links = finished.get().result()  # Re-raises a worker's error.
                in_flight -= 1
                for link in links:
                    if link not in seen and _hostname(link) == host:
                        seen.add(link)
                        submit(link)
                        in_flight += 1
        except BaseException:
            # Drop queued fetches. Leaving the with block waits for the rest.
            pool.shutdown(wait=False, cancel_futures=True)
            raise
    return list(seen)


# ---------------------------------------------------------------- Variants


class _FragmentFreeParser:
    """Wrap a parser so that every link it returns has no fragment."""

    def __init__(self, parser: HtmlParser) -> None:
        self._parser = parser

    def getUrls(self, url: str) -> list[str]:
        return [_without_fragment(link) for link in self._parser.getUrls(url)]


def _without_fragment(url: str) -> str:
    # urldefrag would also change "HTTP://" to "http://", but only when the
    # URL has a fragment.
    return url.partition("#")[0]


def crawl_ignoring_fragments(
    startUrl: str, htmlParser: HtmlParser, max_workers: int = 8
) -> list[str]:
    """Crawl like crawl_concurrent, but drop "#" and all that follows it.

    URLs that differ only after the "#" are one page. Return URLs without
    fragments, and call getUrls only with such URLs.
    """
    return crawl_concurrent(
        _without_fragment(startUrl), _FragmentFreeParser(htmlParser), max_workers
    )


async def crawl_async(
    startUrl: str, htmlParser: AsyncHtmlParser, max_in_flight: int = 8
) -> list[str]:
    """Return the same URLs as crawl, awaiting a parser with coroutine methods.

    Run at most max_in_flight fetches at once, and fetch each returned URL
    exactly once. An exception from getUrls cancels the running fetches and is
    raised. Raise ValueError for a bad startUrl or max_in_flight.
    """
    host = _start_host(startUrl)
    _check_count("max_in_flight", max_in_flight)
    seen = {startUrl}
    slots = asyncio.Semaphore(max_in_flight)

    async def visit(url: str) -> None:
        async with slots:
            links = await htmlParser.getUrls(url)
        # There is no await below, so no other task can run between the check
        # and the insert. That is why this version needs no lock.
        for link in links:
            if link not in seen and _hostname(link) == host:
                seen.add(link)
                group.create_task(visit(link))

    try:
        # The group ends when every task has ended, including tasks that were
        # added while it was waiting. TaskGroup needs Python 3.11 or later.
        async with asyncio.TaskGroup() as group:
            group.create_task(visit(startUrl))
    except BaseExceptionGroup as errors:
        raise errors.exceptions[0] from None
    return list(seen)


def crawl_with_own_threads(
    startUrl: str, htmlParser: HtmlParser, max_workers: int = 8
) -> list[str]:
    """Follow the same contract as crawl_concurrent, without a thread pool."""
    host = _start_host(startUrl)
    _check_count("max_workers", max_workers)
    seen = {startUrl}
    frontier = deque([startUrl])  # Known pages that no worker has taken.
    unfinished = 1  # Pages in the frontier plus pages being fetched.
    error: BaseException | None = None
    changed = threading.Condition()  # A lock that guards the four names above.

    def worker() -> None:
        nonlocal unfinished, error
        while True:
            with changed:
                # An empty frontier is not the end, because a running fetch
                # may still add pages. The end is unfinished == 0.
                while not frontier and unfinished and error is None:
                    changed.wait()
                if error is not None or not unfinished:
                    return
                url = frontier.popleft()
            try:
                # The slow call runs without the lock.
                links = [x for x in htmlParser.getUrls(url) if _hostname(x) == host]
            except BaseException as caught:
                with changed:
                    if error is None:
                        error = caught
                    changed.notify_all()
                return
            with changed:
                for link in links:
                    if link not in seen:  # Check and insert under one lock hold.
                        seen.add(link)
                        frontier.append(link)
                        unfinished += 1
                        changed.notify()
                unfinished -= 1  # In the same lock hold as the children.
                if not unfinished:
                    changed.notify_all()

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(max_workers)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    if error is not None:
        raise error
    return list(seen)


if __name__ == "__main__":
    # Small live demo: 41 pages at 15 ms each, serially and with 8 workers.
    import time

    HOME = "http://shop.example/"

    class SlowParser:
        def getUrls(self, url: str) -> list[str]:
            time.sleep(0.015)
            if url != HOME:
                return [HOME]
            return [f"{HOME}{i}" for i in range(40)] + ["http://ads.example/x"]

    for function in (crawl, crawl_concurrent):
        began = time.perf_counter()
        found = function(HOME, SlowParser())
        elapsed = time.perf_counter() - began
        print(f"{function.__name__}: {len(found)} pages in {elapsed:.2f} s")
