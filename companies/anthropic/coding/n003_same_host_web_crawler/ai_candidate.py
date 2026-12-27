"""Same-hostname web crawler: serial, thread pool, coroutine and raw-thread versions.

Every version discovers pages from a start URL, stays on the start URL's
hostname, and fetches each page exactly once.
"""

from __future__ import annotations

import asyncio
import threading
from collections import deque
from concurrent.futures import ThreadPoolExecutor, as_completed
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


def _get_host(url: str) -> str | None:
    """Return the lower-case hostname of url, or None if it has none."""
    try:
        return urlparse(url).hostname
    except ValueError:
        return None


def _require_host(start_url: str) -> str:
    """Return the hostname of the start URL, or raise ValueError."""
    host = _get_host(start_url)
    if not host:
        raise ValueError(f"start URL has no hostname: {start_url!r}")
    return host


def _require_positive_int(name: str, value: int) -> None:
    """Raise ValueError unless value is a real integer of at least 1."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be an integer >= 1, got {value!r}")


def crawl(startUrl: str, htmlParser: HtmlParser) -> list[str]:
    """Return every URL reachable from startUrl on the same hostname."""
    host = _require_host(startUrl)
    seen = {startUrl}
    queue = deque([startUrl])
    while queue:
        url = queue.popleft()
        for link in htmlParser.getUrls(url):
            if link not in seen and _get_host(link) == host:
                seen.add(link)
                queue.append(link)
    return list(seen)


def crawl_concurrent(
    startUrl: str, htmlParser: HtmlParser, max_workers: int = 8
) -> list[str]:
    """Return the same URLs as crawl, fetching with a pool of max_workers threads.

    Only the calling thread reads or writes `seen`, so no lock is needed.
    An exception from getUrls cancels the queued fetches and is re-raised.
    """
    host = _require_host(startUrl)
    _require_positive_int("max_workers", max_workers)
    seen = {startUrl}
    frontier = [startUrl]

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        try:
            while frontier:
                futures = [pool.submit(htmlParser.getUrls, url) for url in frontier]
                frontier = []
                for future in as_completed(futures):
                    for link in future.result():
                        if link not in seen and _get_host(link) == host:
                            seen.add(link)
                            frontier.append(link)
        except BaseException:
            pool.shutdown(wait=False, cancel_futures=True)
            raise
    return list(seen)


def _strip_fragment(url: str) -> str:
    """Remove the first "#" and everything after it."""
    return url.partition("#")[0]


class _FragmentStrippingParser:
    """Wrap a parser and strip the fragment from every link it returns."""

    def __init__(self, parser: HtmlParser) -> None:
        self._parser = parser

    def getUrls(self, url: str) -> list[str]:
        return [_strip_fragment(link) for link in self._parser.getUrls(url)]


def crawl_ignoring_fragments(
    startUrl: str, htmlParser: HtmlParser, max_workers: int = 8
) -> list[str]:
    """Crawl concurrently, treating URLs that differ only by fragment as one page."""
    return crawl_concurrent(
        startUrl, _FragmentStrippingParser(htmlParser), max_workers
    )


async def crawl_async(
    startUrl: str, htmlParser: AsyncHtmlParser, max_in_flight: int = 8
) -> list[str]:
    """Return the same URLs as crawl, for a parser whose getUrls is a coroutine.

    A fixed group of max_in_flight worker tasks drains a shared queue, which
    bounds the number of fetches in progress. An exception from getUrls stops
    the crawl and is re-raised.
    """
    host = _require_host(startUrl)
    _require_positive_int("max_in_flight", max_in_flight)
    seen = {startUrl}
    queue: asyncio.Queue[str] = asyncio.Queue()
    queue.put_nowait(startUrl)

    async def worker() -> None:
        while True:
            url = await queue.get()
            for link in await htmlParser.getUrls(url):
                if link not in seen and _get_host(link) == host:
                    seen.add(link)
                    queue.put_nowait(link)
            queue.task_done()

    tasks = [asyncio.create_task(worker()) for _ in range(max_in_flight)]
    tasks.append(asyncio.create_task(queue.join()))
    try:
        # Workers loop forever, so the first task to end is either the join
        # (all pages processed) or a worker that raised.
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            task.result()
    finally:
        for task in tasks:
            task.cancel()
    return list(seen)


def crawl_with_own_threads(
    startUrl: str, htmlParser: HtmlParser, max_workers: int = 8
) -> list[str]:
    """Follow the contract of crawl_concurrent using plain threads and a condition."""
    host = _require_host(startUrl)
    _require_positive_int("max_workers", max_workers)
    seen = {startUrl}
    queue = deque([startUrl])
    pending = 1  # Pages that are queued or being fetched.
    errors: list[BaseException] = []
    condition = threading.Condition()

    def worker() -> None:
        nonlocal pending
        while True:
            with condition:
                condition.wait_for(lambda: queue or not pending or errors)
                if errors or not pending:
                    return
                url = queue.popleft()
            try:
                links = [x for x in htmlParser.getUrls(url) if _get_host(x) == host]
            except BaseException as error:
                with condition:
                    errors.append(error)
                    condition.notify_all()
                return
            with condition:
                for link in links:
                    if link not in seen:
                        seen.add(link)
                        queue.append(link)
                        pending += 1
                pending -= 1
                condition.notify_all()

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(max_workers)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    if errors:
        raise errors[0]
    return list(seen)
