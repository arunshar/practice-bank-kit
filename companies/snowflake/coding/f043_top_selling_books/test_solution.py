"""Tests for K top selling books. Run: practicebank test f043 --target solution"""

import random
import unittest

from solution import (
    RecentTopSellers,
    SalesRanking,
    TopSellers,
    TopSellersWithReturns,
)

BAD_COUNTS = (0, -1, True, 1.0, "2", None)
BAD_TITLES = ("", None, 7)


def brute_top(totals, k):
    """Sort every book with a positive total and keep the first k titles."""
    sold = [title for title in totals if totals[title] > 0]
    return sorted(sold, key=lambda title: (-totals[title], title))[:k]


class TopSellersTest(unittest.TestCase):
    def test_example_1(self):
        store = TopSellers(2)
        self.assertEqual(store.record_sale("Dune", 5), ["Dune"])
        self.assertEqual(store.record_sale("Emma", 3), ["Dune", "Emma"])
        self.assertEqual(store.record_sale("Ulysses", 4), ["Dune", "Ulysses"])
        self.assertEqual(store.record_sale("Emma", 3), ["Emma", "Dune"])
        self.assertEqual(store.total("Emma"), 6)
        self.assertEqual(store.total("Beloved"), 0)

    def test_example_2_tie_for_last_place(self):
        store = TopSellers(1)
        self.assertEqual(store.record_sale("Emma", 2), ["Emma"])
        self.assertEqual(store.record_sale("Dune", 2), ["Dune"])
        self.assertEqual(store.record_sale("Emma", 1), ["Emma"])

    def test_tie_with_later_title_does_not_enter(self):
        store = TopSellers(1)
        store.record_sale("Dune", 2)
        self.assertEqual(store.record_sale("Emma", 2), ["Dune"])

    def test_tie_uses_code_point_order(self):
        store = TopSellers(2)
        store.record_sale("apple", 1)
        self.assertEqual(store.record_sale("Zebra", 1), ["Zebra", "apple"])

    def test_k_larger_than_number_of_books(self):
        store = TopSellers(10)
        store.record_sale("B", 1)
        self.assertEqual(store.record_sale("A", 1), ["A", "B"])
        self.assertEqual(store.record_sale("B", 1), ["B", "A"])

    def test_dropped_book_keeps_its_total(self):
        store = TopSellers(1)
        store.record_sale("A", 5)
        store.record_sale("B", 6)
        self.assertEqual(store.total("A"), 5)
        self.assertEqual(store.record_sale("A", 2), ["A"])

    def test_titles_are_exact_strings(self):
        store = TopSellers(3)
        store.record_sale("Dune", 1)
        self.assertEqual(store.record_sale("dune", 2), ["dune", "Dune"])

    def test_result_is_a_new_list(self):
        store = TopSellers(2)
        store.record_sale("A", 2).clear()
        self.assertEqual(store.record_sale("B", 1), ["A", "B"])

    def test_bad_arguments_change_nothing(self):
        for k in BAD_COUNTS:
            with self.subTest(k=k), self.assertRaises(ValueError):
                TopSellers(k)
        store = TopSellers(2)
        store.record_sale("A", 1)
        for copies in BAD_COUNTS:
            with self.subTest(copies=copies), self.assertRaises(ValueError):
                store.record_sale("A", copies)
        for title in BAD_TITLES:
            with self.subTest(title=title), self.assertRaises(ValueError):
                store.record_sale(title, 1)
        self.assertEqual(store.total("A"), 1)
        self.assertEqual(store.record_sale("B", 1), ["A", "B"])

    def test_bad_title_when_reading(self):
        for title in BAD_TITLES + ([],):
            for read in (
                TopSellers(1).total,
                TopSellersWithReturns(1).total,
                SalesRanking().rank,
            ):
                with self.subTest(title=title, read=read), self.assertRaises(ValueError):
                    read(title)

    def test_random_against_brute_force(self):
        rng = random.Random(43)
        for _ in range(150):
            k = rng.randint(1, 6)
            titles = "abcdefgh"[: rng.randint(1, 8)]
            store, totals = TopSellers(k), {}
            for _ in range(60):
                title, copies = rng.choice(titles), rng.randint(1, 4)
                totals[title] = totals.get(title, 0) + copies
                self.assertEqual(
                    store.record_sale(title, copies), brute_top(totals, k)
                )
                self.assertEqual(store.total(title), totals[title])

    def test_many_sales(self):
        rng = random.Random(7)
        store, totals, result = TopSellers(10), {}, []
        for _ in range(100_000):
            title, copies = f"book{rng.randrange(50_000)}", rng.randint(1, 1000)
            totals[title] = totals.get(title, 0) + copies
            result = store.record_sale(title, copies)
        self.assertEqual(result, brute_top(totals, 10))


class TopSellersWithReturnsTest(unittest.TestCase):
    def test_variant_example(self):
        store = TopSellersWithReturns(1)
        self.assertEqual(store.record_change("Dune", 5), ["Dune"])
        self.assertEqual(store.record_change("Emma", 3), ["Dune"])
        self.assertEqual(store.record_change("Dune", -4), ["Emma"])
        self.assertEqual(store.total("Dune"), 1)

    def test_total_zero_leaves_the_list(self):
        store = TopSellersWithReturns(3)
        store.record_change("A", 2)
        self.assertEqual(store.record_change("A", -2), [])
        self.assertEqual(store.total("A"), 0)
        self.assertEqual(store.record_change("A", 1), ["A"])

    def test_return_that_makes_a_tie(self):
        store = TopSellersWithReturns(1)
        store.record_change("B", 3)
        store.record_change("A", 2)
        self.assertEqual(store.record_change("B", -1), ["A"])

    def test_book_goes_out_and_back_at_the_same_total(self):
        store = TopSellersWithReturns(1)
        store.record_change("A", 5)
        store.record_change("B", 4)
        for _ in range(50):
            self.assertEqual(store.record_change("A", -2), ["B"])
            self.assertEqual(store.record_change("A", 2), ["A"])

    def test_bad_arguments_change_nothing(self):
        for k in BAD_COUNTS:
            with self.subTest(k=k), self.assertRaises(ValueError):
                TopSellersWithReturns(k)
        store = TopSellersWithReturns(2)
        store.record_change("A", 2)
        for change in (0, -3, True, 1.0, None):
            with self.subTest(change=change), self.assertRaises(ValueError):
                store.record_change("A", change)
        with self.assertRaises(ValueError):
            store.record_change("B", -1)
        for title in BAD_TITLES:
            with self.subTest(title=title), self.assertRaises(ValueError):
                store.record_change(title, 1)
        self.assertEqual(store.total("A"), 2)
        self.assertEqual(store.record_change("B", 1), ["A", "B"])

    def test_random_against_brute_force(self):
        rng = random.Random(44)
        for _ in range(150):
            k = rng.randint(1, 5)
            titles = "abcdefgh"[: rng.randint(1, 8)]
            store, totals = TopSellersWithReturns(k), dict.fromkeys(titles, 0)
            for _ in range(150):
                title = rng.choice(titles)
                change = rng.randint(-min(4, totals[title]), 4) or 1
                totals[title] += change
                self.assertEqual(
                    store.record_change(title, change), brute_top(totals, k)
                )
                self.assertEqual(store.total(title), totals[title])


class RecentTopSellersTest(unittest.TestCase):
    def test_variant_example_and_window_edge(self):
        store = RecentTopSellers(1, 10)
        self.assertEqual(store.record_sale(0, "Dune", 5), ["Dune"])
        self.assertEqual(store.record_sale(4, "Emma", 3), ["Dune"])
        self.assertEqual(store.top(9), ["Dune"])
        self.assertEqual(store.top(10), ["Emma"])
        self.assertEqual(store.top(13), ["Emma"])
        self.assertEqual(store.top(14), [])

    def test_one_call_can_expire_the_whole_top_list(self):
        store = RecentTopSellers(2, 5)
        for title, copies in (("A", 9), ("B", 8), ("C", 7)):
            store.record_sale(0, title, copies)
        store.record_sale(1, "E", 1)
        store.record_sale(1, "D", 1)
        self.assertEqual(store.top(4), ["A", "B"])
        self.assertEqual(store.top(5), ["D", "E"])
        self.assertEqual(store.record_sale(10**12, "\u00c9mile", 1), ["\u00c9mile"])

    def test_bad_arguments(self):
        for value in BAD_COUNTS:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    RecentTopSellers(value, 1)
                with self.assertRaises(ValueError):
                    RecentTopSellers(1, value)
        store = RecentTopSellers(1, 5)
        store.record_sale(3, "A", 1)
        for time in (2, True, 3.0, None):
            with self.subTest(time=time):
                with self.assertRaises(ValueError):
                    store.record_sale(time, "B", 9)
                with self.assertRaises(ValueError):
                    store.top(time)
        # A rejected sale must not move the clock.
        with self.assertRaises(ValueError):
            store.record_sale(100, "A", 0)
        with self.assertRaises(ValueError):
            store.record_sale(100, "", 1)
        self.assertEqual(store.top(3), ["A"])

    def test_random_against_brute_force(self):
        rng = random.Random(45)
        for _ in range(100):
            k, window = rng.randint(1, 4), rng.randint(1, 12)
            store, sales, now = RecentTopSellers(k, window), [], 0
            for _ in range(80):
                now += rng.choice((0, 0, 1, 2, 5))
                adding = rng.random() < 0.8
                if adding:
                    sales.append((now, rng.choice("abcdef"), rng.randint(1, 4)))
                totals = {}
                for time, title, copies in sales:
                    if now - time < window:
                        totals[title] = totals.get(title, 0) + copies
                result = store.record_sale(*sales[-1]) if adding else store.top(now)
                self.assertEqual(result, brute_top(totals, k))


class SalesRankingTest(unittest.TestCase):
    def test_top_and_rank(self):
        ranking = SalesRanking()
        self.assertEqual(ranking.top(3), [])
        for title, copies in (("C", 2), ("A", 2), ("B", 5), ("C", 1)):
            self.assertIsNone(ranking.record_sale(title, copies))
        self.assertEqual(ranking.top(1), ["B"])
        self.assertEqual(ranking.top(9), ["B", "C", "A"])
        self.assertEqual([ranking.rank(t) for t in "BCA"], [1, 2, 3])

    def test_bad_arguments(self):
        ranking = SalesRanking()
        ranking.record_sale("A", 1)
        for value in BAD_COUNTS:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    ranking.top(value)
                with self.assertRaises(ValueError):
                    ranking.record_sale("A", value)
        for title in BAD_TITLES:
            with self.subTest(title=title), self.assertRaises(ValueError):
                ranking.record_sale(title, 1)
        with self.assertRaises(ValueError):
            ranking.rank("B")
        self.assertEqual(ranking.top(5), ["A"])

    def test_random_against_brute_force(self):
        rng = random.Random(46)
        ranking, totals = SalesRanking(), {}
        for _ in range(2000):
            title, copies = f"t{rng.randrange(40)}", rng.randint(1, 3)
            ranking.record_sale(title, copies)
            totals[title] = totals.get(title, 0) + copies
            k = rng.randint(1, 45)
            self.assertEqual(ranking.top(k), brute_top(totals, k))
            self.assertEqual(ranking.rank(title), brute_top(totals, 99).index(title) + 1)


if __name__ == "__main__":
    unittest.main()
