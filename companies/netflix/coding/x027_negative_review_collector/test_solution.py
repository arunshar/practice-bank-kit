import random
import threading
import unittest

from solution import (
    FetchError,
    KeywordMatcher,
    NegativeReviewCollector,
    Page,
    PhraseMatcher,
    Review,
    RunResult,
)

WORDS = ["awful", "boring", "waste"]


def sample_site():
    return {
        "p1": ([("r1", "Alpha", "Boring from start to end."), ("r2", "Alpha", "I loved it")], "p2"),
        "p2": ([("r3", "Beta", "Never boringly slow")], "p3"),
        "p3": ([("r4", "Beta", "What a WASTE!"), ("r5", "Gamma", "awful, just awful")], None),
    }


class FakeSite:
    """Serve pages from a dict, record every call, and fail on request."""

    def __init__(self, site, failures=None):
        self.site = site
        self.failures = dict(failures or {})
        self.calls = []
        self.lock = threading.Lock()

    def fetch(self, url):
        with self.lock:
            self.calls.append(url)
            if self.failures.get(url, 0) > 0:
                self.failures[url] -= 1
                raise FetchError(url)
        rows, next_url = self.site[url]
        return Page(tuple(Review(*row) for row in rows), next_url)


def build(site, words=None, failures=None):
    fake = FakeSite(site, failures)
    matcher = KeywordMatcher(WORDS if words is None else words)
    return fake, NegativeReviewCollector(fake.fetch, matcher)


def ids(reviews):
    return [review.review_id for review in reviews]


# ----- brute force used by the randomized tests -----

def brute_words(text):
    found, current = [], ""
    for ch in text + " ":
        if ch.isalnum():
            current += ch
        else:
            if current:
                found.append(current.lower())
            current = ""
    return found


def brute_match(text, phrases):
    words = brute_words(text)
    for phrase in phrases:
        need = brute_words(phrase)
        for i in range(len(words)):
            if words[i:i + len(need)] == need:
                return True
    return False


def brute_collect(site, start, phrases):
    order = []
    url = start
    while url is not None and url not in order:
        order.append(url)
        url = site[url][1]
    return [row[0] for u in order for row in site[u][0] if brute_match(row[2], phrases)]


def random_site(rng):
    vocabulary = ["awful", "Awful", "good", "bad", "badly", "plot", "a", "b2", "BAD"]
    glue = [" ", ", ", "-", "_", "! ", "'"]
    names = [f"u{i}" for i in range(rng.randint(1, 7))]
    site = {}
    for name in names:
        rows = []
        for _ in range(rng.randint(0, 4)):
            text = "".join(
                rng.choice(vocabulary) + rng.choice(glue) for _ in range(rng.randint(0, 5))
            )
            rows.append((f"r{rng.randint(0, 9)}", "M", text))
        site[name] = (rows, rng.choice(names + [None]))
    return names, site


class CollectTests(unittest.TestCase):
    def test_sample(self):
        fake, collector = build(sample_site())
        self.assertEqual(ids(collector.collect("p1")), ["r1", "r4", "r5"])
        self.assertEqual(fake.calls, ["p1", "p2", "p3"])

    def test_returns_whole_reviews_in_a_list(self):
        _, collector = build(sample_site())
        self.assertEqual(
            collector.collect("p3"),
            [Review("r4", "Beta", "What a WASTE!"), Review("r5", "Gamma", "awful, just awful")],
        )

    def test_start_in_the_middle(self):
        _, collector = build(sample_site())
        self.assertEqual(ids(collector.collect("p2")), ["r4", "r5"])

    def test_empty_page_does_not_end_the_chain(self):
        site = {"a": ([], "b"), "b": ([("r", "M", "awful")], None)}
        self.assertEqual(ids(build(site)[1].collect("a")), ["r"])

    def test_no_keywords_keeps_nothing_but_reads_all(self):
        fake, collector = build(sample_site(), words=[])
        self.assertEqual(collector.collect("p1"), [])
        self.assertEqual(fake.calls, ["p1", "p2", "p3"])

    def test_loop_back_to_start(self):
        site = {"a": ([("r1", "M", "awful")], "b"), "b": ([("r2", "M", "awful")], "a")}
        fake, collector = build(site)
        self.assertEqual(ids(collector.collect("a")), ["r1", "r2"])
        self.assertEqual(fake.calls, ["a", "b"])

    def test_loop_after_a_tail_and_self_loop(self):
        site = {
            "a": ([("r1", "M", "awful")], "b"),
            "b": ([("r2", "M", "awful")], "c"),
            "c": ([("r3", "M", "awful")], "b"),
            "s": ([("r4", "M", "awful")], "s"),
        }
        fake, collector = build(site)
        self.assertEqual(ids(collector.collect("a")), ["r1", "r2", "r3"])
        self.assertEqual(ids(collector.collect("s")), ["r4"])
        self.assertEqual(fake.calls, ["a", "b", "c", "s"])

    def test_collector_can_be_used_twice(self):
        _, collector = build(sample_site())
        self.assertEqual(collector.collect("p1"), collector.collect("p1"))

    def test_repeated_review_stays_in_base_result(self):
        site = {"a": ([("r", "M", "awful")], "b"), "b": ([("r", "M", "awful")], None)}
        self.assertEqual(ids(build(site)[1].collect("a")), ["r", "r"])

    def test_fetch_error_reaches_caller(self):
        _, collector = build(sample_site(), failures={"p2": 1})
        with self.assertRaises(FetchError):
            collector.collect("p1")

    def test_long_chain(self):
        n = 20_000
        site = {
            f"u{i}": ([(f"r{i}", "M", "awful" if i % 1000 == 0 else "fine")],
                      f"u{i + 1}" if i + 1 < n else None)
            for i in range(n)
        }
        self.assertEqual(ids(build(site)[1].collect("u0")), [f"r{i}" for i in range(0, n, 1000)])

    def test_bad_input(self):
        _, collector = build(sample_site())
        for url in ("", None, 3):
            with self.assertRaises(ValueError):
                collector.collect(url)
        for next_url in ("", 0, 5):
            with self.assertRaises(ValueError):
                Page((), next_url)
        with self.assertRaises(ValueError):
            Page(("not a review",), None)
        with self.assertRaises(ValueError):
            Page("text", None)
        with self.assertRaises(ValueError):
            Review("r", "M", None)
        broken = NegativeReviewCollector(lambda url: {"reviews": []}, KeywordMatcher(WORDS))
        with self.assertRaises(ValueError):
            broken.collect("a")

    def test_page_copies_its_list(self):
        rows = [Review("r", "M", "awful")]
        page = Page(rows, None)
        rows.clear()
        self.assertEqual(ids(page.reviews), ["r"])


class MatcherTests(unittest.TestCase):
    def test_whole_words_only(self):
        for matcher in (KeywordMatcher(["bad"]), PhraseMatcher(["bad"])):
            for text in ("bad", "BAD!", "so-bad", "(bad)", "not_bad", "it's bad", "bad's"):
                self.assertTrue(matcher.matches(text), text)
            for text in ("", "badly", "forbade", "bad2", "2bad", "b ad", "..."):
                self.assertFalse(matcher.matches(text), text)

    def test_keyword_case_and_edges(self):
        matcher = KeywordMatcher([" Awful! ", "AWFUL"])
        self.assertTrue(matcher.matches("aWfUl"))

    def test_other_scripts(self):
        self.assertTrue(KeywordMatcher(["caf\u00e9"]).matches("CAFE\u0301"))
        self.assertTrue(KeywordMatcher(["stra\u00dfe"]).matches("STRASSE"))
        self.assertTrue(KeywordMatcher(["\u043f\u043b\u043e\u0445\u043e"]).matches(
            "\u041f\u043b\u043e\u0445\u043e!"))
        self.assertFalse(KeywordMatcher(["caf"]).matches("caf\u00e9"))

    def test_accents_survive_a_change_of_case(self):
        # The capital form of these letters has no single character.
        for word in ("\u1e97a", "\u01f0a", "\u03bc\u1fc6\u03bd\u03b9\u03c2"):
            for matcher in (KeywordMatcher([word]), PhraseMatcher([word])):
                self.assertTrue(matcher.matches(word.upper()), word)
        self.assertTrue(KeywordMatcher(["\u0130y\u0130"]).matches("\u0130Y\u0130".lower()))
        self.assertFalse(KeywordMatcher(["t"]).matches("T\u0308"))
        # A Japanese voiced sound mark sits outside the usual accent range.
        self.assertTrue(KeywordMatcher(["\u304c"]).matches("\u304b\u3099"))
        self.assertFalse(KeywordMatcher(["bad"]).matches("bad\u0663"))  # a digit

    def test_bad_keywords(self):
        for words in ("awful", [""], ["!!"], [None], ["too long"], ["isn't"]):
            with self.assertRaises(ValueError):
                KeywordMatcher(words)
        for words in ("awful", [""], ["_"], [7]):
            with self.assertRaises(ValueError):
                PhraseMatcher(words)

    def test_phrases(self):
        matcher = PhraseMatcher(["waste of time", "isn't good", "a a b"])
        for text in ("A waste of time.", "waste, of -- TIME", "It isn't good", "a a a b",
                     "waste of waste of time"):
            self.assertTrue(matcher.matches(text), text)
        for text in ("waste of", "waste of my time", "time of waste", "waste of timely", "a b"):
            self.assertFalse(matcher.matches(text), text)
        self.assertFalse(PhraseMatcher([]).matches("awful"))

    def test_phrase_that_starts_another_phrase(self):
        self.assertTrue(PhraseMatcher(["so bad it hurts", "so bad"]).matches("so bad"))
        self.assertTrue(PhraseMatcher(["so bad", "so bad it hurts"]).matches("so bad"))

    def test_phrase_matcher_in_collector(self):
        fake = FakeSite({"a": ([("r1", "M", "not good"), ("r2", "M", "good, not bad")], None)})
        collector = NegativeReviewCollector(fake.fetch, PhraseMatcher(["not good"]))
        self.assertEqual(ids(collector.collect("a")), ["r1"])


class StreamAndUniqueTests(unittest.TestCase):
    def test_iterator_is_lazy(self):
        fake, collector = build(sample_site())
        stream = collector.iter_negative("p1")
        self.assertEqual(fake.calls, [])
        self.assertEqual(next(stream).review_id, "r1")
        self.assertEqual(fake.calls, ["p1"])
        self.assertEqual(ids(stream), ["r4", "r5"])

    def test_iterator_checks_url_at_once(self):
        with self.assertRaises(ValueError):
            build(sample_site())[1].iter_negative("")

    def test_reviews_before_a_failure_are_delivered(self):
        _, collector = build(sample_site(), failures={"p2": 1})
        stream = collector.iter_negative("p1")
        self.assertEqual(next(stream).review_id, "r1")
        with self.assertRaises(FetchError):
            next(stream)

    def test_unique_keeps_first_negative_copy(self):
        site = {
            "a": ([("r1", "M", "fine"), ("r2", "M", "awful")], "b"),
            "b": ([("r2", "M", "awful again"), ("r1", "M", "boring")], None),
        }
        self.assertEqual(
            build(site)[1].collect_unique("a"),
            [Review("r2", "M", "awful"), Review("r1", "M", "boring")],
        )


class RunTests(unittest.TestCase):
    def test_sample_in_two_runs(self):
        fake, collector = build(sample_site())
        first = collector.run("p1", max_pages=2)
        self.assertEqual((ids(first.reviews), first.pages, first.stopped, first.next_url),
                         (["r1"], ("p1", "p2"), "page_limit", "p3"))
        second = collector.resume(first, max_pages=2)
        self.assertEqual((ids(second.reviews), second.pages, second.stopped, second.next_url),
                         (["r1", "r4", "r5"], ("p1", "p2", "p3"), "end", None))
        self.assertEqual(fake.calls, ["p1", "p2", "p3"])
        self.assertEqual(collector.resume(second), second)
        self.assertEqual(len(fake.calls), 3)

    def test_exact_limit_reports_end(self):
        self.assertEqual(build(sample_site())[1].run("p1", max_pages=3).stopped, "end")

    def test_failure_then_resume(self):
        fake, collector = build(sample_site(), failures={"p2": 3})
        first = collector.run("p1", max_attempts=2)
        self.assertEqual((ids(first.reviews), first.pages, first.stopped, first.next_url),
                         (["r1"], ("p1",), "failed", "p2"))
        self.assertEqual(fake.calls, ["p1", "p2", "p2"])
        second = collector.resume(first, max_attempts=2)
        self.assertEqual((ids(second.reviews), second.stopped), (["r1", "r4", "r5"], "end"))

    def test_last_attempt_can_succeed(self):
        _, collector = build(sample_site(), failures={"p1": 2, "p3": 2})
        self.assertEqual(collector.run("p1", max_attempts=3).stopped, "end")

    def test_other_errors_are_not_retried(self):
        fake, collector = build({})
        with self.assertRaises(KeyError):
            collector.run("gone", max_attempts=5)
        self.assertEqual(fake.calls, ["gone"])

    def test_loop_across_runs(self):
        site = {"a": ([("r1", "M", "awful")], "b"), "b": ([], "c"), "c": ([], "a")}
        fake, collector = build(site)
        result = collector.resume(collector.run("a", max_pages=2))
        self.assertEqual((ids(result.reviews), result.stopped, result.next_url),
                         (["r1"], "loop", "a"))
        self.assertEqual(fake.calls, ["a", "b", "c"])
        self.assertEqual(collector.run("a", max_pages=3).stopped, "loop")
        self.assertIsInstance(result, RunResult)

    def test_bad_limits(self):
        _, collector = build(sample_site())
        for value in (0, -1, True, 1.5):
            with self.assertRaises(ValueError):
                collector.run("p1", max_pages=value)
            with self.assertRaises(ValueError):
                collector.run("p1", max_attempts=value)
        with self.assertRaises(ValueError):
            collector.run("")


class ManyTests(unittest.TestCase):
    def test_chains_that_join(self):
        site = sample_site()
        site["q1"] = ([("r9", "Zeta", "awful")], "p2")
        fake, collector = build(site)
        result = collector.collect_many(["q1", "p1", "q1"], workers=3)
        self.assertEqual([ids(part) for part in result],
                         [["r9", "r4", "r5"], ["r1", "r4", "r5"], ["r9", "r4", "r5"]])
        self.assertEqual(sorted(fake.calls), ["p1", "p2", "p3", "q1"])

    def test_two_entries_into_one_loop(self):
        site = {"a": ([("r1", "M", "awful")], "b"), "b": ([("r2", "M", "awful")], "a")}
        _, collector = build(site)
        self.assertEqual([ids(p) for p in collector.collect_many(["a", "b"], 2)],
                         [["r1", "r2"], ["r2", "r1"]])

    def test_chains_overlap_in_time(self):
        barrier = threading.Barrier(2)

        def fetch(url):
            barrier.wait(timeout=5)  # passes only if two calls run together
            return Page((Review(url, "M", "awful"),), None)

        collector = NegativeReviewCollector(fetch, KeywordMatcher(WORDS))
        self.assertEqual([ids(p) for p in collector.collect_many(["a", "b"], 2)], [["a"], ["b"]])

    def test_error_and_bad_input(self):
        _, collector = build(sample_site(), failures={"p2": 1})
        with self.assertRaises(FetchError):
            collector.collect_many(["p3", "p1", "p2"], 2)
        self.assertEqual(collector.collect_many([], 1), [])
        for starts, workers in (("p1", 1), ([""], 1), (["p1"], 0), (["p1"], True)):
            with self.assertRaises(ValueError):
                collector.collect_many(starts, workers)

    def test_every_start_url_is_checked_before_any_read(self):
        fake, collector = build(sample_site())
        for starts in (["p1", ""], ["p1", None]):
            with self.assertRaises(ValueError):
                collector.collect_many(starts, 1)
        self.assertEqual(fake.calls, [])

    def test_shared_page_fails_for_every_chain_after_one_read(self):
        site = {"a": ([], "x"), "b": ([], "x"), "x": ([], None)}
        fake, collector = build(site, failures={"x": 1})
        with self.assertRaises(FetchError):
            collector.collect_many(["a", "b"], 1)
        self.assertEqual(fake.calls.count("x"), 1)

    def test_first_failing_chain_in_input_order_wins(self):
        late_done = threading.Event()

        def fetch(url):
            if url == "first":
                late_done.wait(timeout=5)
            else:
                late_done.set()
            raise FetchError(url)

        collector = NegativeReviewCollector(fetch, KeywordMatcher(WORDS))
        with self.assertRaises(FetchError) as caught:
            collector.collect_many(["first", "second"], 2)
        self.assertEqual(str(caught.exception), "first")


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(27)
        for _ in range(500):
            names, site = random_site(rng)
            words = rng.sample(["awful", "bad", "plot", "b2", "a"], rng.randint(0, 3))
            phrases = words + rng.sample(["bad plot", "a bad plot", "a a", "good-bad"], 2)
            fake, collector = build(site, words)
            expected = {name: brute_collect(site, name, words) for name in names}
            for name in names:
                self.assertEqual(ids(collector.collect(name)), expected[name])
                self.assertEqual(ids(collector.collect_unique(name)),
                                 list(dict.fromkeys(expected[name])))
                result = collector.run(name, max_pages=rng.randint(1, 3))
                while result.stopped == "page_limit":
                    result = collector.resume(result, max_pages=rng.randint(1, 3))
                self.assertEqual(ids(result.reviews), expected[name])
            fake.calls.clear()
            many = collector.collect_many(names, workers=rng.randint(1, 4))
            self.assertEqual([ids(part) for part in many], [expected[name] for name in names])
            self.assertEqual(sorted(fake.calls), sorted(names))
            by_phrase = NegativeReviewCollector(fake.fetch, PhraseMatcher(phrases))
            self.assertEqual(ids(by_phrase.collect(names[0])),
                             brute_collect(site, names[0], phrases))


if __name__ == "__main__":
    unittest.main()
