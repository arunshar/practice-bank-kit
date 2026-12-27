"""Tests for f041. Run with: practicebank test f041 --target solution"""
import random
import sqlite3
import sys
import threading
import time
import unittest

from solution import (
    ConcurrentSearchTerms,
    RecentSearchTerms,
    TrendingTerms,
    top_search_terms,
    top_search_terms_normalized,
    top_search_terms_sorted_input,
    top_search_terms_sql,
)

BASIC = [("u1", "snow"), ("u2", "snow"), ("u1", "rain"), ("u3", "snow"), ("u2", "rain"), ("u3", "wind")]
REPEATS = [("u1", "cats"), ("u1", "cats"), ("u1", "cats"), ("u2", "dogs"), ("u3", "dogs")]
TIES = [("u1", "pear"), ("u2", "fig"), ("u3", "kiwi")]
BAD_K = (0, -1, True, 1.5, "2", None)


def brute(searches, k):
    """Rescan the whole list for each term, then sort all the terms."""
    terms = []
    for _, term in searches:
        if term not in terms:
            terms.append(term)
    scored = []
    for term in terms:
        users = []
        for user, other in searches:
            if other == term and user not in users:
                users.append(user)
        scored.append((-len(users), term))
    return [term for _, term in sorted(scored)][:k]


def random_searches(rng, longest=40):
    users = rng.randint(1, 6)
    terms = rng.sample(["a", "b", "ab", "ba", "B", "", "é", "a b", "zz"], rng.randint(1, 9))
    return [(rng.randrange(users), rng.choice(terms)) for _ in range(rng.randint(0, longest))]


def make_table(rows):
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE searches (user_id, term TEXT)")
    connection.executemany("INSERT INTO searches VALUES (?, ?)", rows)
    return connection


class BaseTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(top_search_terms(BASIC, 2), ["snow", "rain"])
        self.assertEqual(top_search_terms(REPEATS, 1), ["dogs"])
        self.assertEqual(top_search_terms(TIES, 2), ["fig", "kiwi"])
        self.assertEqual(top_search_terms(BASIC, 10), ["snow", "rain", "wind"])
        self.assertEqual(top_search_terms([], 3), [])

    def test_tie_at_the_cut_after_a_clear_winner(self):
        searches = [(1, "z"), (2, "z"), (1, "c"), (1, "b"), (1, "a")]
        self.assertEqual(top_search_terms(searches, 2), ["z", "a"])

    def test_terms_are_compared_exactly(self):
        searches = [(1, "Snow"), (2, "snow"), (3, "snow ")]
        self.assertEqual(top_search_terms(searches, 5), ["Snow", "snow", "snow "])

    def test_user_ids_of_different_types_are_different_users(self):
        searches = [(1, "b"), ("1", "b"), (1, "a")]
        self.assertEqual(top_search_terms(searches, 1), ["b"])

    def test_accepts_an_iterator_and_leaves_a_list_alone(self):
        self.assertEqual(top_search_terms(iter(BASIC), 1), ["snow"])
        copy = list(BASIC)
        top_search_terms(copy, 1)
        self.assertEqual(copy, BASIC)

    def test_bad_k(self):
        for k in BAD_K:
            with self.subTest(k=k), self.assertRaises(ValueError):
                top_search_terms(BASIC, k)

    def test_random(self):
        rng = random.Random(41)
        for _ in range(1500):
            searches, k = random_searches(rng), rng.randint(1, 10)
            self.assertEqual(top_search_terms(searches, k), brute(searches, k))


class NormalizedTest(unittest.TestCase):
    def test_example(self):
        searches = [("u1", "Snow  Day"), ("u1", "snow day"), ("u2", " SNOW DAY "), ("u3", "rain"), ("u4", "   ")]
        self.assertEqual(top_search_terms_normalized(searches, 5), ["snow day", "rain"])

    def test_forms_of_one_user_count_once(self):
        searches = [(1, "CAT"), (1, "cat"), (1, "Cat"), (2, "dog"), (3, "DOG")]
        self.assertEqual(top_search_terms_normalized(searches, 1), ["dog"])

    def test_case_folding_and_other_white_space(self):
        self.assertEqual(top_search_terms_normalized([(1, "Stra\u00dfe\tNord"), (2, "STRASSE nord")], 5), ["strasse nord"])

    def test_accent_forms_stay_different(self):
        composed, decomposed = "caf\u00e9", "cafe\u0301"
        self.assertEqual(
            top_search_terms_normalized([(1, composed), (2, decomposed)], 5), [decomposed, composed]
        )

    def test_bad_k(self):
        for k in BAD_K:
            with self.subTest(k=k), self.assertRaises(ValueError):
                top_search_terms_normalized(BASIC, k)


class SortedInputTest(unittest.TestCase):
    def test_example(self):
        items = [("cats", "u1"), ("cats", "u1"), ("dogs", "u2"), ("dogs", "u3")]
        self.assertEqual(top_search_terms_sorted_input(items, 1), ["dogs"])
        self.assertEqual(top_search_terms_sorted_input(iter(items), 5), ["dogs", "cats"])
        self.assertEqual(top_search_terms_sorted_input([], 2), [])

    def test_one_user_across_two_terms(self):
        self.assertEqual(top_search_terms_sorted_input([("a", "u"), ("b", "u"), ("b", "v")], 2), ["b", "a"])

    def test_rejects_wrong_order(self):
        for items in ([("b", "u1"), ("a", "u1")], [("a", "u2"), ("a", "u1")]):
            with self.subTest(items=items), self.assertRaises(ValueError):
                top_search_terms_sorted_input(items, 1)

    def test_bad_k(self):
        for k in BAD_K:
            with self.subTest(k=k), self.assertRaises(ValueError):
                top_search_terms_sorted_input([("a", "u")], k)

    def test_random(self):
        rng = random.Random(42)
        for _ in range(1000):
            searches, k = random_searches(rng), rng.randint(1, 10)
            items = sorted((term, str(user)) for user, term in searches)
            self.assertEqual(top_search_terms_sorted_input(items, k), brute(searches, k))


class TrendingTest(unittest.TestCase):
    def test_example(self):
        trending = TrendingTerms(2)
        self.assertEqual(trending.top(), [])
        steps = [
            ("u1", "rain", ["rain"]),
            ("u1", "rain", ["rain"]),
            ("u1", "snow", ["rain", "snow"]),
            ("u2", "snow", ["snow", "rain"]),
            ("u2", "hail", ["snow", "hail"]),
            ("u3", "rain", ["rain", "snow"]),
        ]
        for user, term, expected in steps:
            trending.record(user, term)
            self.assertEqual(trending.top(), expected)

    def test_result_is_a_copy(self):
        trending = TrendingTerms(1)
        trending.record(1, "a")
        trending.top().clear()
        self.assertEqual(trending.top(), ["a"])

    def test_bad_k(self):
        for k in BAD_K:
            with self.subTest(k=k), self.assertRaises(ValueError):
                TrendingTerms(k)

    def test_random_after_every_search(self):
        rng = random.Random(43)
        for _ in range(250):
            searches, k = random_searches(rng), rng.randint(1, 6)
            trending = TrendingTerms(k)
            for end, (user, term) in enumerate(searches, 1):
                trending.record(user, term)
                self.assertEqual(trending.top(), brute(searches[:end], k))


class RecentTest(unittest.TestCase):
    def test_example(self):
        recent = RecentSearchTerms(10)
        recent.record(0, "u1", "rain")
        recent.record(1, "u2", "rain")
        recent.record(5, "u3", "snow")
        self.assertEqual(recent.top(2, 9), ["rain", "snow"])
        self.assertEqual(recent.top(2, 10), ["rain", "snow"])
        self.assertEqual(recent.top(2, 11), ["snow"])
        self.assertEqual(recent.top(2, 14), ["snow"])
        self.assertEqual(recent.top(2, 15), [])

    def test_a_repeat_keeps_the_user_counted_but_not_twice(self):
        recent = RecentSearchTerms(10)
        recent.record(0, "u1", "rain")
        recent.record(0, "u2", "snow")
        recent.record(0, "u3", "snow")
        recent.record(6, "u1", "rain")
        self.assertEqual(recent.top(5, 9), ["snow", "rain"])
        self.assertEqual(recent.top(5, 15), ["rain"])
        self.assertEqual(recent.top(5, 16), [])

    def test_bad_arguments(self):
        for window in BAD_K:
            with self.subTest(window=window), self.assertRaises(ValueError):
                RecentSearchTerms(window)
        recent = RecentSearchTerms(5)
        recent.record(3, "u1", "a")
        recent.record(3, "u2", "a")
        for k in BAD_K:
            with self.subTest(k=k), self.assertRaises(ValueError):
                recent.top(k, 3)
        with self.assertRaises(ValueError):
            recent.record(2, "u1", "a")
        with self.assertRaises(ValueError):
            recent.top(1, 2)
        for bad in (True, 4.0, None):
            with self.subTest(time=bad), self.assertRaises(ValueError):
                recent.record(bad, "u1", "a")

    def test_a_query_also_moves_the_clock(self):
        recent = RecentSearchTerms(5)
        recent.top(1, 8)
        with self.assertRaises(ValueError):
            recent.record(7, "u1", "a")

    def test_random(self):
        rng = random.Random(44)
        for _ in range(300):
            window, now, log = rng.randint(1, 12), rng.randint(-5, 5), []
            recent = RecentSearchTerms(window)
            for user, term in random_searches(rng):
                now += rng.choice([0, 0, 1, 2, 7])
                recent.record(now, user, term)
                log.append((now, user, term))
                now += rng.choice([0, 0, 1, 4])
                k = rng.randint(1, 6)
                live = [(u, t) for made, u, t in log if now - made < window]
                self.assertEqual(recent.top(k, now), brute(live, k))


class ConcurrentTest(unittest.TestCase):
    def test_one_thread(self):
        terms = ConcurrentSearchTerms()
        self.assertEqual(terms.top(3), [])
        for user, term in BASIC + REPEATS:
            terms.record(user, term)
        self.assertEqual(terms.top(3), brute(BASIC + REPEATS, 3))
        for k in BAD_K:
            with self.subTest(k=k), self.assertRaises(ValueError):
                terms.top(k)

    def test_random(self):
        rng = random.Random(45)
        for _ in range(200):
            searches, k = random_searches(rng), rng.randint(1, 10)
            terms = ConcurrentSearchTerms()
            for user, term in searches:
                terms.record(user, term)
            self.assertEqual(terms.top(k), brute(searches, k))

    def test_many_threads_send_the_same_searches(self):
        # Term t<i> has i + 1 users. Every thread sends every search in its own order.
        searches = [(user, f"t{i}") for i in range(30) for user in range(i + 1)]
        terms = ConcurrentSearchTerms()
        errors = []

        def work(seed):
            try:
                mine = list(searches)
                random.Random(seed).shuffle(mine)
                for number, (user, term) in enumerate(mine):
                    terms.record(user, term)
                    if number % 100 == 0:
                        terms.top(3)
            except Exception as error:  # reported by the main thread below
                errors.append(error)

        interval = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)
        try:
            threads = [threading.Thread(target=work, args=(seed,)) for seed in range(8)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
        finally:
            sys.setswitchinterval(interval)
        self.assertEqual(errors, [])
        self.assertEqual(terms.top(30), [f"t{i}" for i in reversed(range(30))])

    def test_repeat_by_several_threads_at_the_same_moment(self):
        class SlowUser:
            """A user id that pauses inside each hash call, so other threads run in between."""

            def __hash__(self):
                time.sleep(0.002)
                return 7

        terms = ConcurrentSearchTerms()
        for user in range(2):
            terms.record(user, "winner")
        user = SlowUser()
        start = threading.Barrier(6)

        def work():
            start.wait()
            terms.record(user, "repeat")

        threads = [threading.Thread(target=work) for _ in range(6)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(terms.top(2), ["winner", "repeat"])


class SqlTest(unittest.TestCase):
    def test_examples(self):
        for searches, k in ((BASIC, 2), (REPEATS, 1), (TIES, 2), (BASIC, 10), ([], 3)):
            with self.subTest(searches=searches, k=k):
                connection = make_table(searches)
                self.addCleanup(connection.close)
                self.assertEqual(top_search_terms_sql(connection, k), brute(searches, k))

    def test_null_rows_are_ignored(self):
        connection = make_table([(None, "a"), (1, None), (2, None), (1, "b")])
        self.addCleanup(connection.close)
        self.assertEqual(top_search_terms_sql(connection, 5), ["b"])

    def test_bad_k(self):
        connection = make_table(BASIC)
        self.addCleanup(connection.close)
        for k in BAD_K:
            with self.subTest(k=k), self.assertRaises(ValueError):
                top_search_terms_sql(connection, k)

    def test_huge_k(self):
        connection = make_table(BASIC)
        self.addCleanup(connection.close)
        self.assertEqual(top_search_terms_sql(connection, 10**30), ["snow", "rain", "wind"])

    def test_order_of_non_ascii_terms_matches_python(self):
        searches = [(1, "\U0001f600"), (1, "\uffee"), (1, "\u00e9"), (1, "z"), (1, "")]
        connection = make_table(searches)
        self.addCleanup(connection.close)
        expected = ["", "z", "\u00e9", "\uffee", "\U0001f600"]
        self.assertEqual(top_search_terms_sql(connection, 5), expected)
        self.assertEqual(top_search_terms(searches, 5), expected)

    def test_random(self):
        rng = random.Random(46)
        for _ in range(200):
            searches, k = random_searches(rng), rng.randint(1, 10)
            connection = make_table(searches)
            self.assertEqual(top_search_terms_sql(connection, k), brute(searches, k))
            connection.close()


if __name__ == "__main__":
    unittest.main()
