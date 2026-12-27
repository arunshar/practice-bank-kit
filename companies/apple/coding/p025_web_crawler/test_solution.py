"""Tests for p025. The brute force is a plain one-thread search."""

import random
import threading
import time
import unittest
from collections import Counter

from solution import (
    crawl,
    crawl_distinct_pages,
    crawl_to_depth,
    crawl_with_own_threads,
    crawl_with_retries,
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
BASE_CRAWLERS = (crawl, crawl_with_own_threads)


class FakeWeb:
    """Thread-safe get_urls over a dict. It counts calls and running calls."""

    def __init__(self, links, delay=0.0):
        self.links = links
        self.delay = delay
        self.calls = Counter()
        self.running = 0
        self.peak = 0
        self.lock = threading.Lock()

    def __call__(self, url):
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


def brute_distances(start, links, host):
    """Shortest link counts, found by repeating full passes until stable."""
    dist = {start: 0}
    changed = True
    while changed:
        changed = False
        for page in list(dist):
            for link in links.get(page, []):
                on_host = link.startswith("http://" + host + "/")
                if on_host and dist[page] + 1 < dist.get(link, 10**9):
                    dist[link] = dist[page] + 1
                    changed = True
    return dist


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


class BaseCrawlTest(unittest.TestCase):
    def each(self):
        for function in BASE_CRAWLERS:
            with self.subTest(function=function.__name__):
                yield function

    def test_example_1(self):
        for function in self.each():
            web = FakeWeb(EXAMPLE_1)
            self.assertEqual(within(5, function, HOME, web, 4), [HOME, A, B, C])
            self.assertEqual(web.calls, Counter([HOME, A, B, C]))

    def test_example_2_only_foreign_links(self):
        solo = "http://solo.example/"
        for function in self.each():
            web = FakeWeb({solo: [AD]})
            self.assertEqual(within(5, function, solo, web, 4), [solo])
            self.assertEqual(web.calls, Counter([solo]))

    def test_example_3_subdomain_is_foreign(self):
        for function in self.each():
            web = FakeWeb({HOME: ["http://news.shop.example/"]})
            self.assertEqual(within(5, function, HOME, web, 4), [HOME])

    def test_similar_hostnames_are_foreign(self):
        links = ["http://shop.example.evil/", "http://myshop.example/",
                 "http://shop.exampl/", "http://evil.example/shop.example/"]
        for function in self.each():
            web = FakeWeb({HOME: links})
            self.assertEqual(within(5, function, HOME, web, 2), [HOME])

    def test_no_links_self_link_and_repeated_link(self):
        for function in self.each():
            self.assertEqual(within(5, function, HOME, FakeWeb({}), 3), [HOME])
            web = FakeWeb({HOME: [HOME, A, A, A], A: [A, HOME]})
            self.assertEqual(within(5, function, HOME, web, 3), [HOME, A])
            self.assertEqual(web.calls, Counter([HOME, A]))

    def test_case_port_and_scheme_do_not_change_the_hostname(self):
        links = ["http://SHOP.example/p", "https://shop.example/q",
                 "http://shop.example:8080/r"]
        for function in self.each():
            web = FakeWeb({HOME: links})
            self.assertEqual(
                within(5, function, HOME, web, 3), sorted([HOME] + links)
            )

    def test_urls_are_exact_strings(self):
        bare = "http://shop.example"
        for function in self.each():
            web = FakeWeb({HOME: [bare, HOME + "#top"]})
            self.assertEqual(
                within(5, function, HOME, web, 3), [bare, HOME, HOME + "#top"]
            )

    def test_links_that_are_not_web_urls_are_ignored(self):
        links = ["mailto:me@shop.example", "/a", "", "ftp://shop.example/f",
                 "http://", "http://[bad/", A]
        for function in self.each():
            web = FakeWeb({HOME: links})
            self.assertEqual(within(5, function, HOME, web, 3), [HOME, A])

    def test_generator_helper(self):
        for function in self.each():
            result = within(
                5, function, HOME, lambda url: (x for x in EXAMPLE_1[url]), 3
            )
            self.assertEqual(result, [HOME, A, B, C])

    def test_long_chain(self):
        pages = [HOME + str(i) for i in range(3000)]
        links = {p: [q] for p, q in zip(pages, pages[1:])}
        for function in self.each():
            web = FakeWeb(links)
            self.assertEqual(within(8, function, pages[0], web, 3), sorted(pages))

    def test_downloads_overlap(self):
        # Four pages each wait until all four are being downloaded.
        for function in self.each():
            barrier = threading.Barrier(4, timeout=3)
            leaves = [HOME + str(i) for i in range(4)]

            def get_urls(url):
                if url == HOME:
                    time.sleep(0.05)  # Idle workers must wait, not quit.
                    return leaves
                barrier.wait()
                return []

            self.assertEqual(
                within(5, function, HOME, get_urls, 4), [HOME] + leaves
            )

    def test_slow_page_does_not_hold_up_others(self):
        # Page A ends only after a page three links down the B side starts.
        for function in self.each():
            deep_started = threading.Event()
            links = {HOME: [A, B], B: [B + "1"], B + "1": [B + "2"]}

            def get_urls(url):
                if url == A and not deep_started.wait(3):
                    raise AssertionError("page A held up the B side")
                if url == B + "2":
                    deep_started.set()
                return links.get(url, [])

            self.assertEqual(
                within(6, function, HOME, get_urls, 2),
                [HOME, A, B, B + "1", B + "2"],
            )

    def test_worker_limit(self):
        leaves = [HOME + str(i) for i in range(30)]
        for function in self.each():
            for workers in (1, 3):
                web = FakeWeb({HOME: leaves}, delay=0.002)
                within(5, function, HOME, web, workers)
                self.assertLessEqual(web.peak, workers)

    def test_error_reaches_the_caller_and_nothing_is_left_running(self):
        for function in self.each():
            web = FakeWeb({HOME: [HOME + str(i) for i in range(200)]}, delay=0.002)

            def get_urls(url):
                links = web(url)
                if url == HOME + "0":
                    raise OSError("page is down")
                return links

            with self.assertRaisesRegex(OSError, "page is down"):
                within(5, function, HOME, get_urls, 3)
            self.assertEqual(web.running, 0)
            self.assertLess(sum(web.calls.values()), 100)

    def test_error_on_the_first_page(self):
        def get_urls(url):
            time.sleep(0.05)  # The other workers are asleep by now.
            raise OSError("down")

        for function in self.each():
            with self.assertRaises(OSError):
                within(5, function, HOME, get_urls, 3)

    def test_bad_arguments(self):
        for function in self.each():
            for workers in (0, -1, 1.5, True, "2"):
                with self.assertRaises(ValueError):
                    function(HOME, FakeWeb({}), workers)
            for start in ("", "/a", "shop.example/a", "ftp://shop.example/", "http://"):
                with self.assertRaises(ValueError):
                    function(start, FakeWeb({}), 2)


class DepthTest(unittest.TestCase):
    def test_example_1_by_depth(self):
        expected = {0: [HOME], 1: [HOME, A, B], 2: [HOME, A, B, C], 9: [HOME, A, B, C]}
        for depth, pages in expected.items():
            web = FakeWeb(EXAMPLE_1)
            self.assertEqual(within(5, crawl_to_depth, HOME, web, depth, 3), pages)

    def test_last_level_is_not_downloaded(self):
        web = FakeWeb(EXAMPLE_1)
        within(5, crawl_to_depth, HOME, web, 0, 3)
        self.assertEqual(web.calls, Counter())
        within(5, crawl_to_depth, HOME, web, 1, 3)
        self.assertEqual(web.calls, Counter([HOME]))

    def test_slow_short_path_still_counts(self):
        # C is 2 links away through slow A and 3 links away through fast B.
        d = HOME + "d"
        links = {HOME: [A, B], A: [C], B: [B + "1"], B + "1": [C], C: [d]}

        def get_urls(url):
            if url == A:
                time.sleep(0.05)
            return links.get(url, [])

        self.assertEqual(
            within(5, crawl_to_depth, HOME, get_urls, 3, 4),
            [HOME, A, B, B + "1", C, d],
        )

    def test_downloads_overlap_and_errors_are_raised(self):
        barrier = threading.Barrier(3, timeout=3)

        def get_urls(url):
            if url == HOME:
                return [A, B, C]
            barrier.wait()
            raise OSError("down")

        with self.assertRaises(OSError):
            within(5, crawl_to_depth, HOME, get_urls, 2, 3)

    def test_bad_arguments(self):
        for depth in (-1, 1.0, True):
            with self.assertRaises(ValueError):
                crawl_to_depth(HOME, FakeWeb({}), depth, 2)
        with self.assertRaises(ValueError):
            crawl_to_depth(HOME, FakeWeb({}), 1, 0)
        with self.assertRaises(ValueError):
            crawl_to_depth("/a", FakeWeb({}), 1, 2)


class RetryTest(unittest.TestCase):
    def flaky(self, failures):
        """Fail the first failures[url] calls for each url."""
        web = FakeWeb(EXAMPLE_1)

        def get_urls(url):
            links = web(url)
            with web.lock:
                count = web.calls[url]
            if count <= failures.get(url, 0):
                raise OSError("down")
            return links

        return web, get_urls

    def test_success_on_the_last_attempt(self):
        web, get_urls = self.flaky({A: 2})
        result = within(5, crawl_with_retries, HOME, get_urls, 3, 4)
        self.assertEqual(result.pages, [HOME, A, B, C])
        self.assertEqual(result.failed, [])
        self.assertEqual(web.calls, Counter({HOME: 1, A: 3, B: 1, C: 1}))

    def test_page_that_fails_every_time(self):
        web, get_urls = self.flaky({A: 3, B: 99})
        result = within(5, crawl_with_retries, HOME, get_urls, 3, 4)
        self.assertEqual(result.pages, [HOME])
        self.assertEqual(result.failed, [A, B])
        self.assertEqual(web.calls, Counter({HOME: 1, A: 3, B: 3}))

    def test_start_page_fails(self):
        _, get_urls = self.flaky({HOME: 1})
        result = within(5, crawl_with_retries, HOME, get_urls, 1, 2)
        self.assertEqual((result.pages, result.failed), ([], [HOME]))

    def test_bad_arguments(self):
        for attempts in (0, -1, True, 2.0):
            with self.assertRaises(ValueError):
                crawl_with_retries(HOME, FakeWeb({}), attempts, 2)
        with self.assertRaises(ValueError):
            crawl_with_retries(HOME, FakeWeb({}), 1, 0)


class UrlTest(unittest.TestCase):
    def test_hostname_rule(self):
        start = "HTTP://Shop.Example:81/A?b#c"
        same = "https://SHOP.example/z"
        bad_urls = ["", "shop.example", "//shop.example/", "mailto:a@b.example",
                    "http:///a", "http://[bad/"]
        links = {start: [same, "http://a.shop.example/", *bad_urls]}
        for function in (crawl, crawl_with_own_threads):
            web = FakeWeb(links)
            self.assertEqual(within(5, function, start, web, 2), sorted([start, same]))
        for bad in bad_urls:
            with self.assertRaises(ValueError):
                crawl(bad, FakeWeb({}), 2)

    def test_one_spelling(self):
        cases = {
            "HTTP://Shop.Example": "http://shop.example/",
            "http://shop.example/#top": "http://shop.example/",
            "http://shop.example:80/a": "http://shop.example/a",
            "https://shop.example:443/a": "https://shop.example/a",
            "https://shop.example:80/a": "https://shop.example:80/a",
            "http://shop.example:8080/Ab?Q=1#x": "http://shop.example:8080/Ab?Q=1",
            "http://shop.example/a/": "http://shop.example/a/",
            "http://[::1]:81/a": "http://[::1]:81/a",
            "http://Me@Shop.example/": "http://Me@shop.example/",
        }
        for url, expected in cases.items():
            for start in (url, expected):
                found = within(5, crawl_distinct_pages, start, lambda _: [], 1)
                self.assertEqual(found, [expected])
        for bad in ("/a", "http://shop.example:port/"):
            with self.assertRaises(ValueError):
                crawl_distinct_pages(bad, lambda _: [], 1)

    def test_crawl_distinct_pages(self):
        links = {
            HOME: ["http://SHOP.example", HOME + "#top", A + "#one", A + "#two",
                   "mailto:x@shop.example", "http://shop.example:port/", AD],
            A: [HOME + "A", "http://shop.example:80/a"],
        }
        web = FakeWeb(links)
        result = within(5, crawl_distinct_pages, "HTTP://Shop.example#x", web, 3)
        self.assertEqual(result, [HOME, HOME + "A", A])
        self.assertEqual(web.calls, Counter([HOME, HOME + "A", A]))


class RandomTest(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(25)
        for _ in range(150):
            hosts = ["shop.example", "ads.example"]
            pages = [
                f"http://{rng.choice(hosts)}/{i}" for i in range(rng.randint(1, 14))
            ]
            start = pages[0]
            host = start.split("/")[2]
            links = {p: rng.choices(pages, k=rng.randint(0, 3)) for p in pages}
            dist = brute_distances(start, links, host)
            workers = rng.randint(1, 5)
            for function in BASE_CRAWLERS:
                web = FakeWeb(links, delay=rng.choice([0, 0, 0.0002]))
                self.assertEqual(
                    within(5, function, start, web, workers), sorted(dist)
                )
                self.assertEqual(web.calls, Counter(dist.keys()))
            depth = rng.randint(0, 5)
            web = FakeWeb(links)
            self.assertEqual(
                within(5, crawl_to_depth, start, web, depth, workers),
                sorted(p for p, d in dist.items() if d <= depth),
            )
            self.assertEqual(
                web.calls, Counter(p for p, d in dist.items() if d < depth)
            )


class AdversarialTest(unittest.TestCase):
    def test_error_waits_for_slow_downloads_and_starts_no_new_ones(self):
        for function in BASE_CRAWLERS:
            both_running = threading.Barrier(2, timeout=3)
            done = []

            def get_urls(url):
                if url == HOME:
                    return [A, B]
                both_running.wait()
                if url == A:
                    raise OSError("down")
                time.sleep(0.1)
                done.append(url)
                return [C]  # The crawl has already failed, so C must stay untouched.

            with self.subTest(function=function.__name__):
                with self.assertRaises(OSError):
                    within(5, function, HOME, get_urls, 2)
                self.assertEqual(done, [B])

    def test_every_page_fails_at_the_same_time(self):
        for function in BASE_CRAWLERS:
            together = threading.Barrier(4, timeout=3)

            def get_urls(url):
                if url == HOME:
                    return [HOME + str(i) for i in range(4)]
                together.wait()
                raise OSError("down")

            with self.subTest(function=function.__name__):
                with self.assertRaises(OSError):
                    within(5, function, HOME, get_urls, 4)

    def test_start_url_with_capitals_port_and_many_more_workers_than_pages(self):
        start = "HTTP://SHOP.Example:8080/"
        for function in BASE_CRAWLERS:
            web = FakeWeb({start: [A, AD], A: [start]})
            with self.subTest(function=function.__name__):
                self.assertEqual(within(5, function, start, web, 64), sorted([start, A]))
                self.assertEqual(web.calls, Counter([start, A]))

    def test_retries_do_not_hide_exceptions_that_are_not_ordinary(self):
        calls = []

        def get_urls(url):
            calls.append(url)
            raise SystemExit("stop")

        with self.assertRaises(SystemExit):
            within(5, crawl_with_retries, HOME, get_urls, 3, 2)
        self.assertEqual(calls, [HOME])

    def test_dense_graph_downloads_each_page_once(self):
        pages = [HOME + str(i) for i in range(60)]
        for function in BASE_CRAWLERS:
            web = FakeWeb({page: pages for page in pages}, delay=0.0005)
            with self.subTest(function=function.__name__):
                self.assertEqual(within(8, function, pages[0], web, 8), sorted(pages))
                self.assertEqual(web.calls, Counter(pages))


if __name__ == "__main__":
    unittest.main()
