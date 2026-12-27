"""Tests for n003. The brute force repeats full passes over a dict of links."""

import asyncio
import random
import threading
import time
import unittest
from collections import Counter

from solution import (
    crawl,
    crawl_async,
    crawl_concurrent,
    crawl_ignoring_fragments,
    crawl_with_own_threads,
)

HOME = "http://shop.example/"
A, B, C = HOME + "a", HOME + "b", HOME + "c"
AD = "http://ads.example/x"
EXAMPLE_1 = {
    HOME: [A, B, AD],
    A: [C, HOME],
    B: [C],
    C: [],
    AD: [HOME + "hidden"],
}


class FakeParser:
    """Thread-safe getUrls over a dict. It counts calls and running calls."""

    def __init__(self, links, delay=0.0):
        self.links = links
        self.delay = delay
        self.calls = Counter()
        self.running = 0
        self.peak = 0
        self.lock = threading.Lock()

    def getUrls(self, url):
        with self.lock:
            self.calls[url] += 1
            self.running += 1
            self.peak = max(self.peak, self.running)
        try:
            if self.delay:
                time.sleep(self.delay)
            return list(self.links.get(url, []))
        finally:
            with self.lock:
                self.running -= 1


class CallParser:
    """Turn a plain function into a parser."""

    def __init__(self, function):
        self.getUrls = function


class ThreadedAsyncParser:
    """Give a blocking parser a coroutine method."""

    def __init__(self, parser):
        self.parser = parser

    async def getUrls(self, url):
        return await asyncio.to_thread(self.parser.getUrls, url)


def async_crawler(start, parser, workers=8):
    return asyncio.run(crawl_async(start, ThreadedAsyncParser(parser), workers))


def serial_crawler(start, parser, workers=1):
    return crawl(start, parser)


POOLS = {
    "crawl_concurrent": crawl_concurrent,
    "crawl_with_own_threads": crawl_with_own_threads,
    "crawl_async": async_crawler,
}
SAME_RULES = {"crawl": serial_crawler, **POOLS}
EVERY = {**SAME_RULES, "crawl_ignoring_fragments": crawl_ignoring_fragments}


def brute_reachable(start, links, host):
    """Grow the answer by full passes over all links until nothing changes."""
    found = {start}
    while True:
        more = {
            link
            for page in found
            for link in links.get(page, [])
            if link.startswith("http://" + host + "/")
        }
        if more <= found:
            return found
        found |= more


def within(seconds, function, *args):
    """Run function in a thread so that a deadlock fails the test."""
    box = {}

    def target():
        try:
            box["value"] = function(*args)
        except BaseException as error:
            box["error"] = error

    thread = threading.Thread(target=target, daemon=True)
    thread.start()
    thread.join(seconds)
    if thread.is_alive():
        raise AssertionError("the call did not return in time")
    if "error" in box:
        raise box["error"]
    return box["value"]


class CrawlCase(unittest.TestCase):
    def each(self, functions):
        for name, function in functions.items():
            with self.subTest(function=name):
                yield function

    def check(self, function, links, expected, start=HOME, workers=4):
        """The result is a list of the expected URLs, each fetched once."""
        parser = FakeParser(links)
        result = within(8, function, start, parser, workers)
        self.assertIsInstance(result, list)
        self.assertCountEqual(result, expected)
        self.assertEqual(parser.calls, Counter(expected))


class SameRulesTest(CrawlCase):
    def test_example_1(self):
        for function in self.each(EVERY):
            self.check(function, EXAMPLE_1, [HOME, A, B, C])

    def test_example_2_only_foreign_links(self):
        solo = "http://solo.example/"
        for function in self.each(EVERY):
            self.check(function, {solo: [AD]}, [solo], start=solo)

    def test_example_3_subdomain_is_foreign(self):
        for function in self.each(EVERY):
            self.check(function, {HOME: ["http://news.shop.example/"]}, [HOME])

    def test_similar_hostnames_are_foreign(self):
        links = ["http://shop.example.evil/", "http://myshop.example/",
                 "http://shop.exampl/", "http://evil.example/shop.example/",
                 "http://shop.example@evil.example/"]
        for function in self.each(EVERY):
            self.check(function, {HOME: links}, [HOME])

    def test_no_links_self_link_and_repeated_link(self):
        for function in self.each(EVERY):
            self.check(function, {}, [HOME])
            self.check(function, {HOME: [HOME, A, A, A], A: [A, HOME]}, [HOME, A])

    def test_long_cycle(self):
        pages = [HOME + str(i) for i in range(1500)]
        links = {p: [q] for p, q in zip(pages, pages[1:] + pages[:1])}
        for function in self.each(EVERY):
            self.check(function, links, pages, start=pages[0], workers=3)

    def test_letter_case_and_port_do_not_change_the_hostname(self):
        links = ["http://SHOP.example/p", "http://shop.example:8080/r"]
        for function in self.each(EVERY):
            self.check(function, {HOME: links}, [HOME, *links])
            upper = "http://Shop.Example/"
            self.check(function, {upper: [A]}, [upper, A], start=upper)

    def test_links_without_a_hostname_are_ignored(self):
        links = ["mailto:me@shop.example", "/a", "", "http://", "http://[bad/", A]
        for function in self.each(EVERY):
            self.check(function, {HOME: links}, [HOME, A])

    def test_base_problem_compares_exact_strings(self):
        one, two = "http://x.com/p#section", "http://x.com/p#section2"
        plain, slash = "http://x.com/p", "http://x.com/p/"
        for function in self.each(SAME_RULES):
            links = {one: [two, plain, slash]}
            self.check(function, links, [one, two, plain, slash], start=one)

    def test_bad_start_url(self):
        for function in self.each(EVERY):
            for start in ("", "/a", "shop.example/a", "http://", "http://[bad/"):
                parser = FakeParser({})
                with self.assertRaises(ValueError):
                    within(5, function, start, parser, 2)
                self.assertEqual(parser.calls, Counter())

    def test_error_reaches_the_caller(self):
        def get_urls(url):
            if url == A:
                raise OSError("page is down")
            return EXAMPLE_1[url]

        for function in self.each(EVERY):
            with self.assertRaisesRegex(OSError, "page is down"):
                within(5, function, HOME, CallParser(get_urls), 3)

    def test_random_sites_match_brute_force(self):
        rng = random.Random(3)
        for _ in range(60):
            count = rng.randint(1, 14)
            pages = [
                f"http://{rng.choice(['x.com', 'x.com', 'www.x.com'])}/{i}"
                for i in range(count)
            ]
            links = {
                p: [rng.choice(pages) for _ in range(rng.randint(0, 3))] for p in pages
            }
            start = rng.choice(pages)
            host = start.split("/")[2]
            expected = brute_reachable(start, links, host)
            for function in self.each(EVERY):
                self.check(function, links, expected, start, rng.randint(1, 5))


    def test_links_that_differ_only_in_digits_or_query(self):
        links = [HOME + "1", HOME + "\u0661", HOME + "1?p=1", HOME + "1?p=2", HOME + "1;v"]
        for function in self.each(EVERY):
            self.check(function, {HOME: links * 2}, [HOME, *links])

    def test_page_reached_only_through_the_last_finisher(self):
        # The queue is empty many times here, because each page shows one new page.
        chain = [HOME + "c" + str(i) for i in range(6)]
        links = dict(zip([HOME] + chain, [[c] for c in chain]))
        for function in self.each(EVERY):
            parser = FakeParser(links, delay=0.01)
            result = within(8, function, HOME, parser, 5)
            self.assertCountEqual(result, [HOME, *chain])
            self.assertEqual(parser.calls, Counter([HOME, *chain]))


class ConcurrencyTest(CrawlCase):
    PARALLEL = {**POOLS, "crawl_ignoring_fragments": crawl_ignoring_fragments}

    def test_fetches_overlap(self):
        # Four pages each wait until all four are being fetched.
        for function in self.each(self.PARALLEL):
            barrier = threading.Barrier(4, timeout=3)
            leaves = [HOME + str(i) for i in range(4)]

            def get_urls(url, barrier=barrier, leaves=leaves):
                if url == HOME:
                    time.sleep(0.05)  # Idle workers must wait, not quit.
                    return leaves
                barrier.wait()
                return []

            result = within(5, function, HOME, CallParser(get_urls), 4)
            self.assertCountEqual(result, [HOME, *leaves])

    def test_slow_page_does_not_hold_up_others(self):
        # Page A ends only after a page three links down the B side starts.
        links = {HOME: [A, B], B: [B + "1"], B + "1": [B + "2"]}
        for function in self.each(self.PARALLEL):
            deep_started = threading.Event()

            def get_urls(url, deep_started=deep_started):
                if url == A and not deep_started.wait(3):
                    raise AssertionError("page A held up the B side")
                if url == B + "2":
                    deep_started.set()
                return links.get(url, [])

            result = within(6, function, HOME, CallParser(get_urls), 2)
            self.assertCountEqual(result, [HOME, A, B, B + "1", B + "2"])

    def test_worker_limit(self):
        leaves = [HOME + str(i) for i in range(30)]
        for function in self.each(self.PARALLEL):
            for workers in (1, 3):
                parser = FakeParser({HOME: leaves}, delay=0.002)
                within(5, function, HOME, parser, workers)
                self.assertEqual(parser.peak, workers)

    def test_same_link_found_by_many_workers_at_once(self):
        # Hashing is slow here, so a gap between check and insert shows up.
        class SlowHash(str):
            def __hash__(self):
                time.sleep(0.001)
                return str.__hash__(self)

        leaves = [HOME + str(i) for i in range(4)]
        shared = [HOME + "s" + str(i) for i in range(6)]
        for function in self.each(self.PARALLEL):
            barrier = threading.Barrier(4, timeout=3)
            calls = Counter()
            lock = threading.Lock()

            def get_urls(url, barrier=barrier, calls=calls, lock=lock):
                with lock:
                    calls[str(url)] += 1
                if url == HOME:
                    return leaves
                if url in leaves:
                    barrier.wait()
                    return [SlowHash(link) for link in shared]
                return []

            result = within(5, function, HOME, CallParser(get_urls), 4)
            self.assertCountEqual(result, [HOME, *leaves, *shared])
            self.assertEqual(calls, Counter([HOME, *leaves, *shared]))

    def test_error_stops_the_crawl_and_leaves_nothing_running(self):
        leaves = [HOME + str(i) for i in range(200)]
        for function in self.each(self.PARALLEL):
            parser = FakeParser({HOME: leaves}, delay=0.002)

            def get_urls(url, parser=parser):
                links = parser.getUrls(url)
                if url == HOME + "0":
                    raise OSError("page is down")
                return links

            with self.assertRaisesRegex(OSError, "page is down"):
                within(5, function, HOME, CallParser(get_urls), 3)
            self.assertEqual(parser.running, 0)
            self.assertLess(sum(parser.calls.values()), 100)

    def test_error_on_the_first_page_wakes_everyone(self):
        def get_urls(url):
            time.sleep(0.05)  # The other workers are waiting by now.
            raise OSError("down")

        for function in self.each(self.PARALLEL):
            with self.assertRaises(OSError):
                within(5, function, HOME, CallParser(get_urls), 3)

    def test_bad_counts(self):
        for function in self.each(self.PARALLEL):
            for workers in (0, -1, 1.5, True, "2"):
                with self.assertRaises(ValueError):
                    within(5, function, HOME, FakeParser({}), workers)


class FragmentTest(CrawlCase):
    def fragments(self, links, expected, start=HOME):
        self.check(crawl_ignoring_fragments, links, expected, start=start)

    def test_source_pair_is_one_page(self):
        page = "http://x.com/p"
        self.fragments({page: [page + "#section2"]}, [page], start=page + "#section")

    def test_only_the_fragment_is_removed(self):
        links = [A + "#", A + "#one", A + "#one#two", A + "?q=1#x", A + "?#x", A + "/#x",
                 "#top", "http://ads.example/#shop.example"]
        expected = [HOME, A, A + "?q=1", A + "?", A + "/"]
        self.fragments({HOME: links}, expected)

    def test_scheme_spelling_does_not_depend_on_the_fragment(self):
        loud = "HTTP://shop.example/z"
        self.fragments({HOME: [loud, loud + "#x"]}, [HOME, loud])

    def test_cycle_through_fragments(self):
        links = {HOME: [A + "#1", AD + "#2"], A: [B + "#3"], B: [HOME + "#4", A + "#5"]}
        self.fragments(links, [HOME, A, B])

    def test_many_fragments_stay_under_the_bound(self):
        pages = [HOME + str(i) for i in range(20)]
        everywhere = [f"{page}#{part}" for page in pages for part in range(10)]
        links = {page: everywhere for page in pages}
        self.fragments(links, pages, start=pages[0])
        # The base rules count each spelling: the start plus 200 marked links.
        self.assertEqual(len(within(5, crawl, pages[0], FakeParser(links))), 201)

    def test_random_sites_with_fragments(self):
        rng = random.Random(30)
        for _ in range(60):
            pages = [HOME + str(i) for i in range(rng.randint(1, 10))] + [AD]
            links = {
                p: [rng.choice(pages) for _ in range(rng.randint(0, 3))] for p in pages
            }
            marked = {
                p: [q + rng.choice(["", "#", "#a", "#b"]) for q in out]
                for p, out in links.items()
            }
            expected = brute_reachable(pages[0], links, "shop.example")
            self.fragments(marked, expected, start=pages[0] + "#start")


class AsyncTest(unittest.TestCase):
    def test_error_cancels_running_fetches(self):
        cancelled = []

        class Parser:
            async def getUrls(self, url):
                if url == HOME:
                    return [A, B]
                if url == A:
                    await asyncio.sleep(0.02)
                    raise OSError("down")
                try:
                    await asyncio.sleep(60)
                except asyncio.CancelledError:
                    cancelled.append(url)
                    raise
                return []

        with self.assertRaisesRegex(OSError, "down"):
            within(5, lambda: asyncio.run(crawl_async(HOME, Parser(), 4)))
        self.assertEqual(cancelled, [B])


if __name__ == "__main__":
    unittest.main()
