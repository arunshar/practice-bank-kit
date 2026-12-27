"""Multithreaded web crawler that stays on one hostname (p025)."""

from __future__ import annotations

import threading
from collections import deque
from collections.abc import Callable, Iterable
from concurrent.futures import Future, ThreadPoolExecutor
from queue import SimpleQueue
from typing import NamedTuple
from urllib.parse import urlsplit, urlunsplit

GetUrls = Callable[[str], Iterable[str]]


class CrawlResult(NamedTuple):
    """Sorted URLs of the downloaded pages and of the pages that failed."""

    pages: list[str]
    failed: list[str]


def _check_count(name: str, value: int, minimum: int) -> None:
    # bool is a subclass of int, so True would otherwise pass as 1.
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}")


def _hostname_of(url: str) -> str:
    """Return the hostname of an absolute http or https URL in lower case.

    The port is not part of the hostname. Raise ValueError for any other text.
    """
    parts = urlsplit(url)  # Lower-cases the scheme. May raise ValueError.
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError(f"not an absolute http or https URL: {url!r}")
    return parts.hostname


def _is_on_host(url: str, host: str) -> bool:
    try:
        return _hostname_of(url) == host
    except ValueError:
        return False  # A mailto link or a relative link is ignored.


def crawl(start_url: str, get_urls: GetUrls, max_workers: int = 8) -> list[str]:
    """Return the sorted URLs reachable from start_url on its hostname.

    Call get_urls once per returned page, with at most max_workers calls
    running at once. A slow page does not hold up other known pages while a
    worker is free. An exception from get_urls stops the crawl and is raised.
    Raise ValueError for a bad start_url or max_workers.
    """
    host = _hostname_of(start_url)
    _check_count("max_workers", max_workers, 1)
    # Only the calling thread touches `seen` and `in_flight`, so they need no
    # lock. Workers download pages and hand results back through `finished`.
    seen = {start_url}
    finished: SimpleQueue[Future[list[str]]] = SimpleQueue()

    with ThreadPoolExecutor(max_workers=max_workers) as pool:

        def submit(url: str) -> None:
            # list() runs inside the worker in case get_urls is a generator.
            future = pool.submit(lambda: list(get_urls(url)))
            future.add_done_callback(finished.put)

        submit(start_url)
        in_flight = 1  # Pages submitted whose links are not yet processed.
        try:
            while in_flight:
                links = finished.get().result()  # Re-raises a worker's error.
                in_flight -= 1
                for link in links:
                    if link not in seen and _is_on_host(link, host):
                        seen.add(link)  # Mark at discovery, not at download.
                        submit(link)
                        in_flight += 1
        except BaseException:
            # Drop queued downloads. Leaving the with block waits for the rest.
            pool.shutdown(wait=False, cancel_futures=True)
            raise
    return sorted(seen)


def crawl_with_own_threads(
    start_url: str, get_urls: GetUrls, max_workers: int = 8
) -> list[str]:
    """Follow the same contract as crawl, without a ready-made thread pool."""
    host = _hostname_of(start_url)
    _check_count("max_workers", max_workers, 1)
    seen = {start_url}
    frontier = deque([start_url])  # Known pages that no worker has taken.
    unfinished = 1  # Pages waiting in the frontier plus pages being downloaded.
    error: BaseException | None = None
    changed = threading.Condition()  # Guards the four variables above.

    def worker() -> None:
        nonlocal unfinished, error
        while True:
            with changed:
                # An empty frontier is not the end: a running download may
                # still add pages. The end is unfinished == 0.
                while not frontier and unfinished and error is None:
                    changed.wait()
                if error is not None or not unfinished:
                    return
                url = frontier.popleft()
            try:
                # The slow call runs without the lock.
                links = [x for x in get_urls(url) if _is_on_host(x, host)]
            except BaseException as caught:
                with changed:
                    if error is None:
                        error = caught
                    changed.notify_all()
                return
            with changed:
                for link in links:
                    if link not in seen:
                        seen.add(link)
                        frontier.append(link)
                        unfinished += 1
                        changed.notify()
                unfinished -= 1  # Only after the children are counted.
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
    return sorted(seen)


def crawl_to_depth(
    start_url: str, get_urls: GetUrls, max_depth: int, max_workers: int = 8
) -> list[str]:
    """Return the sorted URLs at most max_depth links away from start_url.

    Distance is the smallest number of links, on the start hostname only. Call
    get_urls once for each page closer than max_depth and for no other page.
    An exception from get_urls stops the crawl and is raised. Raise ValueError
    for a bad start_url or max_workers, or for a max_depth below 0.
    """
    host = _hostname_of(start_url)
    _check_count("max_depth", max_depth, 0)
    _check_count("max_workers", max_workers, 1)
    seen = {start_url}
    level = [start_url]
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        for _ in range(max_depth):
            next_level: list[str] = []
            # Finishing a whole level first makes every first sighting a
            # shortest path, whatever order the downloads end in.
            for links in pool.map(lambda url: list(get_urls(url)), level):
                for link in links:
                    if link not in seen and _is_on_host(link, host):
                        seen.add(link)
                        next_level.append(link)
            if not next_level:
                break
            level = next_level
    return sorted(seen)


def crawl_with_retries(
    start_url: str, get_urls: GetUrls, max_attempts: int = 3, max_workers: int = 8
) -> CrawlResult:
    """Crawl like crawl, but survive pages whose download raises Exception.

    Try each page up to max_attempts times in total. Return the downloaded
    pages and the pages that failed every time, each list sorted. Raise
    ValueError for a bad start_url, max_attempts or max_workers.
    """
    _check_count("max_attempts", max_attempts, 1)
    failed: set[str] = set()
    failed_lock = threading.Lock()

    def fetch(url: str) -> list[str]:
        for _ in range(max_attempts):
            try:
                return list(get_urls(url))
            except Exception:
                continue  # Real code would log this and wait before retrying.
        with failed_lock:
            failed.add(url)
        return []

    reached = crawl(start_url, fetch, max_workers)
    return CrawlResult([url for url in reached if url not in failed], sorted(failed))


def _clean_url(url: str) -> str:
    """Return one standard spelling of an absolute http or https URL.

    The scheme and hostname are in lower case. The default port and the
    fragment are gone, and an empty path is "/". The rest stays unchanged.
    Raise ValueError for any other text.
    """
    host = _hostname_of(url)
    parts = urlsplit(url)
    if ":" in host:
        host = f"[{host}]"  # An IPv6 address needs its brackets back.
    user, at, _ = parts.netloc.rpartition("@")
    default_port = 80 if parts.scheme == "http" else 443
    port = "" if parts.port in (None, default_port) else f":{parts.port}"
    netloc = f"{user}{at}{host}{port}"
    return urlunsplit((parts.scheme, netloc, parts.path or "/", parts.query, ""))


def crawl_distinct_pages(
    start_url: str, get_urls: GetUrls, max_workers: int = 8
) -> list[str]:
    """Crawl like crawl, but count different spellings of one URL as one page.

    Return the clean URLs, sorted, and call get_urls with clean URLs only.
    """

    def fetch(url: str) -> list[str]:
        cleaned = []
        for link in get_urls(url):
            try:
                cleaned.append(_clean_url(link))
            except ValueError:
                pass  # Same rule as crawl: a link that is no web URL is ignored.
        return cleaned

    return crawl(_clean_url(start_url), fetch, max_workers)


if __name__ == "__main__":
    # Small live demo: 41 pages at 15 ms each, with 1 worker and then with 8.
    import time

    home = "http://shop.example/"
    site = {home: [f"{home}{i}" for i in range(40)] + ["http://ads.example/x"]}

    def slow_get_urls(url: str) -> list[str]:
        time.sleep(0.015)
        return site.get(url, [])

    for workers in (1, 8):
        began = time.perf_counter()
        found = crawl(home, slow_get_urls, workers)
        elapsed = time.perf_counter() - began
        print(f"{workers} worker(s): {len(found)} pages in {elapsed:.2f} s")
