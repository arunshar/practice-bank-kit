"""Tests for f007. The brute force repeats full passes until nothing improves."""

import random
import threading
import time
import unittest
from collections import Counter

from solution import (
    UNREACHABLE,
    TransientApiError,
    crawl_all,
    crawl_all_parallel,
    make_get_linked_pages,
    shortest_click_path,
    shortest_clicks,
    shortest_clicks_batched,
    shortest_clicks_parallel,
    with_cache,
    with_rate_limit,
    with_retries,
)

SOURCE_WIKI = {"A": ["B", "C"], "B": ["D"], "C": ["D", "E"], "D": []}
SIX_PAGES = {
    "Home": ["Snow", "Ice", "Home"],
    "Snow": ["Water", "Home"],
    "Ice": ["Water", "Glacier"],
    "Water": ["Ocean"],
    "Glacier": ["Ocean", "Ice"],
    "Ocean": [],
}


class FakeWiki:
    """Thread-safe helper over a dict. It counts calls and running calls."""

    def __init__(self, links, delay=0.0):
        self.links = links
        self.delay = delay
        self.calls = Counter()
        self.running = 0
        self.peak = 0
        self.lock = threading.Lock()

    def __call__(self, uri):
        with self.lock:
            self.calls[uri] += 1
            self.running += 1
            self.peak = max(self.peak, self.running)
        try:
            if self.delay:
                time.sleep(self.delay)
            return list(self.links.get(uri, []))
        finally:
            with self.lock:
                self.running -= 1


class FakeBatchWiki:
    """Batch helper over a dict. It records every batch."""

    def __init__(self, links):
        self.links = links
        self.batches = []

    def __call__(self, uris):
        self.batches.append(list(uris))
        return {uri: list(self.links.get(uri, [])) for uri in uris}


def brute_distances(start, links):
    dist = {start: 0}
    changed = True
    while changed:
        changed = False
        for page in list(dist):
            for link in links.get(page, []):
                if dist[page] + 1 < dist.get(link, 10**9):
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


def random_wiki(rng):
    pages = [f"p{i}" for i in range(rng.randint(1, 9))]
    density = rng.choice([0.08, 0.15, 0.25, 0.5])
    links = {}
    for page in pages:
        found = [other for other in pages if rng.random() < density]
        found += [rng.choice(found)] if found and rng.random() < 0.3 else []
        rng.shuffle(found)
        links[page] = found
    return pages, links


class ClickCountTest(unittest.TestCase):
    """Every way of counting clicks must agree on every example."""

    def check(self, links, start, target, expected):
        wiki = FakeWiki(links)
        self.assertEqual(shortest_clicks(start, target, wiki), expected)
        wiki = FakeWiki(links)
        self.assertEqual(
            within(5, shortest_clicks_parallel, start, target, wiki, 3), expected
        )
        for size in (1, 2, 100):
            batch_wiki = FakeBatchWiki(links)
            self.assertEqual(
                shortest_clicks_batched(start, target, batch_wiki, size), expected
            )
        path = shortest_click_path(start, target, FakeWiki(links))
        self.check_path(links, start, target, expected, path)

    def check_path(self, links, start, target, clicks, path):
        if clicks == UNREACHABLE:
            self.assertEqual(path, [])
            return
        self.assertEqual(len(path), clicks + 1)
        self.assertEqual((path[0], path[-1]), (start, target))
        for page, following in zip(path, path[1:]):
            self.assertIn(following, links.get(page, []))

    def test_example_1_from_the_source(self):
        self.check(SOURCE_WIKI, "A", "D", 2)

    def test_examples_2_to_5(self):
        self.check(SIX_PAGES, "Home", "Ocean", 3)
        self.check(SIX_PAGES, "Home", "Home", 0)
        self.check(SIX_PAGES, "Ocean", "Home", -1)
        self.check(SIX_PAGES, "Glacier", "Water", 2)

    def test_unreachable_is_minus_one(self):
        self.assertEqual(UNREACHABLE, -1)

    def test_direct_link_beats_a_longer_route(self):
        self.check({"A": ["B", "T"], "B": ["T"]}, "A", "T", 1)
        self.check({"A": ["B", "C"], "B": ["X"], "X": ["T"], "C": ["T"]}, "A", "T", 2)

    def test_cycles_self_links_and_repeated_links(self):
        self.check({"A": ["A", "B", "B"], "B": ["A", "C"], "C": ["A", "T"]}, "A", "T", 3)
        self.check({"A": ["B"], "B": ["A"]}, "A", "T", -1)
        self.check({"A": ["A"]}, "A", "A", 0)

    def test_uris_are_compared_exactly(self):
        self.check({"/wiki/Snow": ["/wiki/ice"]}, "/wiki/Snow", "/wiki/Ice", -1)

    def test_same_page_needs_no_call(self):
        def fail(_):
            raise AssertionError("the helper must not be called")

        self.assertEqual(shortest_clicks("A", "A", fail), 0)
        self.assertEqual(shortest_click_path("A", "A", fail), ["A"])
        self.assertEqual(shortest_clicks_parallel("A", "A", fail, 2), 0)
        self.assertEqual(shortest_clicks_batched("A", "A", fail, 2), 0)

    def test_bad_uris(self):
        wiki = make_get_linked_pages(SOURCE_WIKI)
        for bad in ("", None, 7, b"A"):
            for start, target in ((bad, "A"), ("A", bad), (bad, bad)):
                with self.subTest(start=start, target=target):
                    with self.assertRaises(ValueError):
                        shortest_clicks(start, target, wiki)
                    with self.assertRaises(ValueError):
                        shortest_click_path(start, target, wiki)
                    with self.assertRaises(ValueError):
                        shortest_clicks_parallel(start, target, wiki, 2)
                    with self.assertRaises(ValueError):
                        shortest_clicks_batched(start, target, FakeBatchWiki({}), 2)

    def test_helper_error_reaches_the_caller(self):
        def broken(uri):
            if uri == "B":
                raise RuntimeError("page B is down")
            return SOURCE_WIKI[uri]

        for function in (shortest_clicks, shortest_click_path, shortest_clicks_parallel):
            with self.subTest(function=function.__name__):
                with self.assertRaises(RuntimeError):
                    within(5, function, "A", "E", broken)

    def test_long_chain(self):
        size = 20_000
        links = {str(i): [str(i + 1)] for i in range(size)}
        wiki = make_get_linked_pages(links)
        self.assertEqual(shortest_clicks("0", str(size), wiki), size)
        path = shortest_click_path("0", str(size), wiki)
        self.assertEqual(path, [str(i) for i in range(size + 1)])
        self.assertEqual(crawl_all("0", wiki), {str(i) for i in range(size + 1)})

    def test_random_wikis_against_brute_force(self):
        rng = random.Random(7)
        seen_unreachable = seen_far = 0
        for _ in range(1500):
            pages, links = random_wiki(rng)
            start, target = rng.choice(pages), rng.choice(pages)
            dist = brute_distances(start, links)
            expected = dist.get(target, -1)
            seen_unreachable += expected == -1
            seen_far += expected >= 3
            self.check(links, start, target, expected)

            # Each page is fetched at most once, and never too far out.
            allowed = {p for p, d in dist.items() if expected == -1 or d < expected}
            for function in (
                shortest_clicks, shortest_click_path, shortest_clicks_parallel
            ):
                wiki = FakeWiki(links)
                function(start, target, wiki)
                self.assertLessEqual(set(wiki.calls), allowed)
                self.assertLessEqual(max(wiki.calls.values(), default=0), 1)
                if expected == -1:
                    self.assertEqual(set(wiki.calls), allowed)
            batch_wiki = FakeBatchWiki(links)
            shortest_clicks_batched(start, target, batch_wiki, 2)
            asked = Counter(uri for batch in batch_wiki.batches for uri in batch)
            self.assertLessEqual(set(asked), allowed)
            self.assertLessEqual(max(asked.values(), default=0), 1)
        self.assertGreater(seen_unreachable, 20)
        self.assertGreater(seen_far, 20)


class ToyHelperTest(unittest.TestCase):
    def test_answers_and_missing_page(self):
        wiki = make_get_linked_pages(SOURCE_WIKI)
        self.assertEqual(wiki("A"), ["B", "C"])
        self.assertEqual(wiki("D"), [])
        self.assertEqual(wiki("E"), [])

    def test_result_is_a_copy(self):
        links = {"A": ["B"]}
        wiki = make_get_linked_pages(links)
        wiki("A").append("X")
        self.assertEqual(wiki("A"), ["B"])
        self.assertEqual(links, {"A": ["B"]})


class CrawlTest(unittest.TestCase):
    def test_cycle_and_diamond_fetch_each_page_once(self):
        links = {"S": ["L", "R"], "L": ["J"], "R": ["J"], "J": ["S", "K"], "Z": ["S"]}
        for function in (crawl_all, crawl_all_parallel):
            with self.subTest(function=function.__name__):
                wiki = FakeWiki(links, delay=0.002)
                self.assertEqual(within(5, function, "S", wiki), set("SLRJK"))
                self.assertEqual(wiki.calls, Counter("SLRJK"))

    def test_single_page(self):
        for function in (crawl_all, crawl_all_parallel):
            self.assertEqual(within(5, function, "A", FakeWiki({})), {"A"})
            self.assertEqual(within(5, function, "A", FakeWiki({"A": ["A"]})), {"A"})

    def test_random_wikis(self):
        rng = random.Random(11)
        for _ in range(200):
            pages, links = random_wiki(rng)
            start = rng.choice(pages)
            expected = set(brute_distances(start, links))
            wiki = FakeWiki(links)
            self.assertEqual(crawl_all(start, wiki), expected)
            self.assertEqual(wiki.calls, Counter(expected))
            wiki = FakeWiki(links)
            workers = rng.randint(1, 5)
            found = within(5, crawl_all_parallel, start, wiki, workers)
            self.assertEqual(found, expected)
            self.assertEqual(wiki.calls, Counter(expected))

    def test_generator_that_fails_half_way(self):
        def helper(uri):
            yield "B"
            raise RuntimeError("the connection broke")

        for function in (crawl_all, crawl_all_parallel):
            with self.assertRaises(RuntimeError):
                within(5, function, "A", helper)
        with self.assertRaises(RuntimeError):
            within(5, shortest_clicks_parallel, "A", "Z", helper, 2)

    def test_long_chain_with_threads(self):
        links = {str(i): [str(i + 1), "0"] for i in range(3000)}
        wiki = FakeWiki(links)
        pages = within(20, crawl_all_parallel, "0", wiki, 4)
        self.assertEqual(pages, {str(i) for i in range(3001)})
        self.assertEqual(max(wiki.calls.values()), 1)
        self.assertEqual(within(20, shortest_clicks_parallel, "0", "3000", wiki, 4), 3000)

    def test_error_stops_the_crawl(self):
        def broken(uri):
            if uri == "B":
                raise RuntimeError("page B is down")
            return SOURCE_WIKI.get(uri, [])

        for function in (crawl_all, crawl_all_parallel):
            with self.assertRaises(RuntimeError):
                within(5, function, "A", broken)

    def test_bad_input(self):
        wiki = FakeWiki({})
        for bad in ("", None, 3):
            with self.assertRaises(ValueError):
                crawl_all(bad, wiki)
            with self.assertRaises(ValueError):
                crawl_all_parallel(bad, wiki)
        for bad in (0, -1, True, 2.0, None):
            with self.assertRaises(ValueError):
                crawl_all_parallel("A", wiki, bad)
            with self.assertRaises(ValueError):
                shortest_clicks_parallel("A", "B", wiki, bad)
        self.assertEqual(wiki.calls, Counter())


class OverlapTest(unittest.TestCase):
    """Check real overlap with barriers and events, not with timing."""

    def meeting_wiki(self, size):
        barrier = threading.Barrier(size)
        names = [f"m{i}" for i in range(size)]

        def helper(uri):
            if uri == "S":
                time.sleep(0.03)  # Idle workers must wait, and must not quit.
                return names
            barrier.wait(timeout=3)  # Breaks unless all run at once.
            return []

        return helper, {"S", *names}

    def test_all_workers_are_used(self):
        helper, pages = self.meeting_wiki(4)
        self.assertEqual(within(8, crawl_all_parallel, "S", helper, 4), pages)
        helper, _ = self.meeting_wiki(4)
        self.assertEqual(within(8, shortest_clicks_parallel, "S", "T", helper, 4), -1)

    def test_worker_limit_holds(self):
        links = {"S": [f"m{i}" for i in range(12)]}
        for function, args in (
            (crawl_all_parallel, ("S",)),
            (shortest_clicks_parallel, ("S", "T")),
        ):
            wiki = FakeWiki(links, delay=0.003)
            within(8, function, *args, wiki, 3)
            self.assertLessEqual(wiki.peak, 3)
            self.assertEqual(sum(wiki.calls.values()), 13)

    def test_slow_page_does_not_hold_up_the_crawl(self):
        last_seen = threading.Event()
        links = {"S": ["slow", "a"], "a": ["b"], "b": ["c"]}

        def helper(uri):
            if uri == "slow" and not last_seen.wait(timeout=3):
                raise AssertionError("the slow page blocked other pages")
            if uri == "c":
                last_seen.set()
            return links.get(uri, [])

        found = within(8, crawl_all_parallel, "S", helper, 2)
        self.assertEqual(found, {"S", "slow", "a", "b", "c"})

    def test_slow_short_route_still_wins(self):
        # The one-click-longer route is made of fast pages.
        links = {"S": ["slow", "a"], "slow": ["T"], "a": ["b"], "b": ["T"]}

        def helper(uri):
            if uri == "slow":
                time.sleep(0.05)
            return links.get(uri, [])

        self.assertEqual(within(5, shortest_clicks_parallel, "S", "T", helper, 4), 2)


class BatchTest(unittest.TestCase):
    def test_batches_are_full_and_within_the_limit(self):
        links = {"S": [f"m{i}" for i in range(5)]}
        wiki = FakeBatchWiki(links)
        self.assertEqual(shortest_clicks_batched("S", "T", wiki, 2), -1)
        self.assertEqual([len(batch) for batch in wiki.batches], [1, 2, 2, 1])

    def test_missing_answer_and_bad_size(self):
        with self.assertRaises(ValueError):
            shortest_clicks_batched("A", "B", lambda uris: {}, 2)
        for bad in (0, -1, True, 1.5):
            with self.assertRaises(ValueError):
                shortest_clicks_batched("A", "B", FakeBatchWiki({}), bad)


class HelperWrapperTest(unittest.TestCase):
    def flaky(self, failures, error=TransientApiError):
        calls = []

        def helper(uri):
            calls.append(uri)
            if len(calls) <= failures:
                raise error(f"failure {len(calls)}")
            return ["B"]

        return helper, calls

    def test_retry_until_success(self):
        helper, calls = self.flaky(2)
        waits = []
        fetch = with_retries(helper, 3, 0.5, waits.append)
        self.assertEqual(fetch("A"), ["B"])
        self.assertEqual((len(calls), waits), (3, [0.5, 1.0]))
        self.assertEqual(shortest_clicks("A", "B", fetch), 1)

    def test_retry_gives_up_with_the_last_error(self):
        helper, calls = self.flaky(9)
        waits = []
        with self.assertRaisesRegex(TransientApiError, "failure 3"):
            with_retries(helper, 3, 0.5, waits.append)("A")
        self.assertEqual((len(calls), waits), (3, [0.5, 1.0]))
        helper, calls = self.flaky(9)
        with self.assertRaises(TransientApiError):
            with_retries(helper, 1, 0.5, waits.append)("A")
        self.assertEqual((len(calls), len(waits)), (1, 2))

    def test_other_errors_are_not_retried(self):
        helper, calls = self.flaky(1, KeyError)
        with self.assertRaises(KeyError):
            with_retries(helper, 3, 0.5, lambda _: None)("A")
        self.assertEqual(len(calls), 1)

    def test_cache_keeps_answers_but_not_errors(self):
        wiki = FakeWiki(SOURCE_WIKI)
        fetch = with_cache(wiki)
        fetch("A").append("X")
        self.assertEqual(fetch("A"), ["B", "C"])
        self.assertEqual((fetch("D"), fetch("D")), ([], []))
        self.assertEqual(wiki.calls, Counter("AD"))

        helper, calls = self.flaky(1)
        fetch = with_cache(helper)
        with self.assertRaises(TransientApiError):
            fetch("A")
        self.assertEqual((fetch("A"), fetch("A"), len(calls)), (["B"], ["B"], 2))

    def test_rate_limit_spaces_the_calls(self):
        now = [100.0]
        starts = []

        def sleep(seconds):
            self.assertGreater(seconds, 0)
            now[0] += seconds

        def helper(uri):
            starts.append(now[0])
            return [uri]

        fetch = with_rate_limit(helper, 2.0, lambda: now[0], sleep)
        self.assertEqual(fetch("A"), ["A"])  # No wait.
        fetch("B")  # Waits the full gap.
        now[0] += 0.5
        fetch("C")  # Waits the rest of the gap.
        now[0] += 2.0
        fetch("D")  # Exactly one gap later, so no wait.
        now[0] += 10.0
        fetch("E")  # A long pause does not save up extra calls.
        fetch("F")
        self.assertEqual(starts, [100.0, 102.0, 104.0, 106.0, 116.0, 118.0])

    def test_rate_limit_keeps_the_gap_after_a_long_sleep(self):
        now = [0.0]
        starts = []

        def late_sleep(seconds):
            now[0] += seconds + 0.75  # The system wakes the thread too late.

        def helper(uri):
            starts.append(now[0])
            return []

        fetch = with_rate_limit(helper, 2.0, lambda: now[0], late_sleep)
        for uri in "ABC":
            fetch(uri)
        self.assertEqual(starts, [0.0, 2.75, 5.5])

    def test_zero_gap_never_sleeps(self):
        def fail(_):
            raise AssertionError("no sleep is needed")

        fetch = with_rate_limit(lambda uri: [], 0, lambda: 5.0, fail)
        self.assertEqual((fetch("A"), fetch("B")), ([], []))

    def test_bad_settings(self):
        wiki = FakeWiki({})
        for bad in (0, -1, True, 2.5):
            with self.assertRaises(ValueError):
                with_retries(wiki, bad)
        for bad in (-0.1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                with_retries(wiki, 3, bad)
            with self.assertRaises(ValueError):
                with_rate_limit(wiki, bad)


if __name__ == "__main__":
    unittest.main()
