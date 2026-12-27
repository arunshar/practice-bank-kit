"""Tests for a085: Top-K trending products in a time window."""
import random
import unittest

from solution import BoundedTrending, ReadHeavyTrending, TrendingProducts

SALES = [("book", 1), ("lamp", 2), ("book", 3), ("mug", 8), ("lamp", 9), ("mug", 10)]


def brute(events, k, window, now):
    """Recount everything and sort. events is a list of (product, timestamp)."""
    counts = {}
    for product, t in events:
        if now - window < t <= now:
            counts[product] = counts.get(product, 0) + 1
    return sorted(counts, key=lambda p: (-counts[p], p))[:k]


def fill(store, sales):
    for product, t in sales:
        store.record_purchase(product, t)
    return store


def make_all():
    """One empty store of each kind. All of them accept windows of 1 to 20."""
    return [TrendingProducts(), BoundedTrending(20), ReadHeavyTrending(range(1, 21))]


class SharedBehavior(unittest.TestCase):
    def each(self, sales=()):
        for store in make_all():
            with self.subTest(kind=type(store).__name__):
                yield fill(store, sales)

    def test_question_examples(self):
        for store in self.each(SALES):
            self.assertEqual(store.get_top_k(1, 3), ["mug"])
            self.assertEqual(store.get_top_k(5, 3), ["mug", "lamp"])
            self.assertEqual(store.get_top_k(2, 8), ["mug", "book"])
            self.assertEqual(store.get_top_k(3, 9), ["lamp", "mug", "book"])
            self.assertEqual(store.get_top_k(3, 10), ["book", "lamp", "mug"])
            self.assertEqual(store.get_top_k(2, 8, now=17), ["mug"])

    def test_empty_store(self):
        for store in self.each():
            self.assertEqual(store.get_top_k(3, 5), [])
            self.assertEqual(store.get_top_k(3, 5, now=100), [])

    def test_window_edges(self):
        for store in self.each([("a", 10)]):
            self.assertEqual(store.get_top_k(1, 5, now=10), ["a"])
            self.assertEqual(store.get_top_k(1, 5, now=14), ["a"])
            self.assertEqual(store.get_top_k(1, 5, now=15), [])

    def test_window_of_one_second(self):
        for store in self.each([("a", 4), ("a", 4), ("b", 5)]):
            self.assertEqual(store.get_top_k(9, 1), ["b"])

    def test_timestamp_zero_and_window_past_the_start(self):
        for store in self.each([("a", 0), ("b", 0), ("b", 1)]):
            self.assertEqual(store.get_top_k(2, 20), ["b", "a"])
            self.assertEqual(store.get_top_k(2, 1), ["b"])

    def test_ties_use_string_order_and_cut(self):
        sales = [("p9", 5), ("p10", 5), ("Z", 5), ("a", 5)]
        for store in self.each(sales):
            self.assertEqual(store.get_top_k(4, 5), ["Z", "a", "p10", "p9"])
            self.assertEqual(store.get_top_k(2, 5), ["Z", "a"])

    def test_long_gap_clears_the_window(self):
        for store in self.each([("a", 1), ("a", 2), ("b", 1000)]):
            self.assertEqual(store.get_top_k(5, 20), ["b"])

    def test_purchase_after_queries(self):
        for store in self.each([("a", 1)]):
            self.assertEqual(store.get_top_k(1, 10), ["a"])
            store.record_purchase("b", 2)
            store.record_purchase("b", 2)
            self.assertEqual(store.get_top_k(1, 10), ["b"])

    def test_result_is_a_fresh_list(self):
        for store in self.each(SALES):
            store.get_top_k(3, 10).clear()
            self.assertEqual(store.get_top_k(3, 10), ["book", "lamp", "mug"])

    def test_invalid_queries(self):
        for store in self.each(SALES):
            for k in (0, -1, 1.0, "1", None, True):
                with self.assertRaises(ValueError):
                    store.get_top_k(k, 5)
            for window in (0, -1, 2.0, "2", None, True):
                with self.assertRaises(ValueError):
                    store.get_top_k(1, window)
            for now in (-1, 12.0, "12", True):
                with self.assertRaises(ValueError):
                    store.get_top_k(1, 5, now=now)

    def test_invalid_queries_on_empty_store(self):
        for store in self.each():
            with self.assertRaises(ValueError):
                store.get_top_k(0, 5)
            with self.assertRaises(ValueError):
                store.get_top_k(1, 0)

    def test_invalid_purchases_change_nothing(self):
        for store in self.each(SALES):
            for product, t in [("", 11), (None, 11), (7, 11), ("x", -1),
                               ("x", 11.0), ("x", "11"), ("x", None), ("x", True)]:
                with self.assertRaises(ValueError):
                    store.record_purchase(product, t)
            self.assertEqual(store.get_top_k(5, 10), ["book", "lamp", "mug"])

    def test_random_against_brute_force(self):
        rng = random.Random(85)
        products = ["a", "b", "c", "d", "aa", "B"]
        for _ in range(150):
            stores, events, clock = make_all(), [], 0
            for _ in range(60):
                if rng.random() < 0.6:
                    clock += rng.choice([0, 0, 1, 1, 2, 7, 25])
                    event = (rng.choice(products), clock)
                    events.append(event)
                    for store in stores:
                        store.record_purchase(*event)
                else:
                    k, window = rng.randint(1, 7), rng.randint(1, 20)
                    if rng.random() < 0.3:
                        clock += rng.randint(0, 6)
                    # The read-heavy clock can be ahead of the last sale, so name it.
                    want = brute(events, k, window, clock)
                    for store in stores:
                        kind = type(store).__name__
                        got = store.get_top_k(k, window, now=clock)
                        self.assertEqual(got, want, kind)
                    if events:
                        last = events[-1][1]
                        self.assertEqual(stores[0].get_top_k(k, window),
                                         brute(events, k, window, last))
                        self.assertEqual(stores[1].get_top_k(k, window),
                                         brute(events, k, window, last))
                    self.assertEqual(stores[2].get_top_k(k, window), want)


class BaseOnly(unittest.TestCase):
    def test_now_in_the_past(self):
        store = fill(TrendingProducts(), SALES)
        self.assertEqual(store.get_top_k(2, 2, now=3), ["book", "lamp"])
        self.assertEqual(store.get_top_k(2, 5, now=0), [])
        self.assertEqual(store.get_top_k(2, 10, now=8), ["book", "lamp"])

    def test_query_does_not_move_time(self):
        store = fill(TrendingProducts(), SALES)
        store.get_top_k(1, 5, now=500)
        store.record_purchase("mug", 10)
        self.assertEqual(store.get_top_k(1, 10), ["mug"])

    def test_decreasing_timestamp(self):
        store = fill(TrendingProducts(), SALES)
        with self.assertRaises(ValueError):
            store.record_purchase("x", 9)
        self.assertEqual(store.get_top_k(9, 10), ["book", "lamp", "mug"])

    def test_very_large_window(self):
        store = fill(TrendingProducts(), SALES)
        self.assertEqual(store.get_top_k(1, 10 ** 12), ["book"])


class BoundedOnly(unittest.TestCase):
    def test_late_purchases_and_the_cutoff(self):
        store = BoundedTrending(5)
        self.assertIs(store.record_purchase("a", 10), True)
        self.assertIs(store.record_purchase("b", 6), True)
        self.assertIs(store.record_purchase("b", 6), True)
        self.assertIs(store.record_purchase("c", 5), False)
        self.assertEqual(store.get_top_k(9, 5), ["b", "a"])
        self.assertEqual(store.get_top_k(9, 4), ["a"])

    def test_dropped_purchase_does_not_harm_a_newer_second(self):
        store = BoundedTrending(5)
        store.record_purchase("a", 10)
        self.assertIs(store.record_purchase("z", 0), False)
        self.assertEqual(store.get_top_k(9, 5), ["a"])

    def test_limits(self):
        store = fill(BoundedTrending(5), [("a", 10)])
        with self.assertRaises(ValueError):
            store.get_top_k(1, 6)
        with self.assertRaises(ValueError):
            store.get_top_k(1, 5, now=9)
        for bad in (0, -3, 2.5, True, None):
            with self.assertRaises(ValueError):
                BoundedTrending(bad)

    def test_query_does_not_move_time(self):
        store = fill(BoundedTrending(5), [("a", 10)])
        self.assertEqual(store.get_top_k(1, 5, now=100), [])
        self.assertIs(store.record_purchase("b", 9), True)
        self.assertEqual(store.get_top_k(2, 5), ["a", "b"])

    def test_random_late_arrivals(self):
        rng = random.Random(850)
        for _ in range(200):
            size = rng.randint(1, 9)
            store, kept, latest = BoundedTrending(size), [], None
            for _ in range(40):
                center = 0 if latest is None else latest
                t = max(0, center + rng.randint(-size - 2, 4))
                product = rng.choice("abcd")
                fresh = latest is None or t > latest - size
                self.assertIs(store.record_purchase(product, t), fresh)
                if fresh:
                    kept.append((product, t))
                    latest = t if latest is None else max(latest, t)
                k, window = rng.randint(1, 5), rng.randint(1, size)
                now = latest + rng.randint(0, size + 1)
                self.assertEqual(store.get_top_k(k, window, now), brute(kept, k, window, now))


class ReadHeavyOnly(unittest.TestCase):
    def test_windows_expire_separately(self):
        store = fill(ReadHeavyTrending([2, 10, 10]), [("a", 1), ("a", 2), ("b", 5)])
        self.assertEqual(store.get_top_k(2, 2), ["b"])
        self.assertEqual(store.get_top_k(2, 10), ["a", "b"])

    def test_query_moves_the_clock_for_every_window(self):
        store = fill(ReadHeavyTrending([2, 10]), [("a", 5)])
        self.assertEqual(store.get_top_k(1, 10, now=8), ["a"])
        self.assertEqual(store.get_top_k(1, 2), [])
        with self.assertRaises(ValueError):
            store.record_purchase("b", 7)
        with self.assertRaises(ValueError):
            store.get_top_k(1, 10, now=7)
        store.record_purchase("b", 8)
        self.assertEqual(store.get_top_k(2, 10), ["a", "b"])

    def test_bad_windows(self):
        for bad in ([], [0], [5, -1], [2.0], [True]):
            with self.assertRaises(ValueError):
                ReadHeavyTrending(bad)
        store = ReadHeavyTrending([5])
        with self.assertRaises(ValueError):
            store.get_top_k(1, 6)

    def test_rejected_query_does_not_move_the_clock(self):
        store = fill(ReadHeavyTrending([5]), [("a", 1)])
        with self.assertRaises(ValueError):
            store.get_top_k(1, 6, now=50)
        with self.assertRaises(ValueError):
            store.get_top_k(0, 5, now=50)
        store.record_purchase("b", 2)
        self.assertEqual(store.get_top_k(2, 5), ["a", "b"])

    def test_expiry_moves_a_product_down_and_then_out(self):
        sales = [("a", 1), ("a", 1), ("a", 1), ("b", 3), ("b", 4), ("a", 5)]
        store = fill(ReadHeavyTrending([5]), sales)
        self.assertEqual(store.get_top_k(9, 5), ["a", "b"])
        self.assertEqual(store.get_top_k(9, 5, now=6), ["b", "a"])
        self.assertEqual(store.get_top_k(9, 5, now=8), ["a", "b"])  # one sale each
        self.assertEqual(store.get_top_k(9, 5, now=9), ["a"])
        self.assertEqual(store.get_top_k(9, 5, now=10), [])

    def test_many_reads_at_scale(self):
        rng = random.Random(1)
        events = [("p%d" % rng.randint(0, 500), i // 20) for i in range(20000)]
        store = fill(ReadHeavyTrending([300]), events)
        want = brute(events, 10, 300, events[-1][1])
        for _ in range(20000):
            self.assertEqual(store.get_top_k(10, 300), want)


class Adversarial(unittest.TestCase):
    def test_one_future_timestamp_hides_honest_purchases(self):
        # Timestamps are trusted, so one fast clock moves the latest time.
        bounded = fill(BoundedTrending(5), [("a", 10), ("fast", 1000)])
        self.assertIs(bounded.record_purchase("a", 11), False)
        self.assertEqual(bounded.get_top_k(9, 5), ["fast"])
        heavy = fill(ReadHeavyTrending([5]), [("a", 10), ("fast", 1000)])
        with self.assertRaises(ValueError):
            heavy.record_purchase("a", 11)
        self.assertEqual(heavy.get_top_k(9, 5), ["fast"])

    def test_missing_now_after_a_later_query(self):
        stores = [TrendingProducts(), BoundedTrending(5), ReadHeavyTrending([5])]
        for store in stores:
            fill(store, [("a", 10)])
            self.assertEqual(store.get_top_k(1, 5, now=20), [])
        # Only the read-heavy class remembers the later time.
        self.assertEqual([s.get_top_k(1, 5) for s in stores], [["a"], ["a"], []])

    def test_ring_slot_is_reused_exactly_one_window_later(self):
        store = fill(BoundedTrending(5), [("old", 3), ("old", 3), ("mid", 4)])
        self.assertIs(store.record_purchase("new", 8), True)
        self.assertEqual(store.get_top_k(9, 5), ["mid", "new"])
        self.assertIs(store.record_purchase("old", 3), False)
        self.assertEqual(store.get_top_k(9, 5), ["mid", "new"])

    def test_non_ascii_ids_and_digits(self):
        sales = [("\u0663", 1), ("3", 1), ("\u00e9", 1), ("e", 1)]
        for store in make_all():
            fill(store, sales)
            self.assertEqual(store.get_top_k(9, 1), ["3", "e", "\u00e9", "\u0663"])

    def test_tie_at_the_cut_when_the_better_id_arrives_last(self):
        for store in make_all():
            fill(store, [("c", 1), ("b", 2), ("a", 3)])
            self.assertEqual(store.get_top_k(1, 3), ["a"])
            self.assertEqual(store.get_top_k(2, 3), ["a", "b"])

    def test_far_future_query_is_cheap_and_empty(self):
        for store in make_all():
            fill(store, [("a", 5)])
            self.assertEqual(store.get_top_k(1, 20, now=10 ** 15), [])

    def test_oldest_second_that_is_still_accepted(self):
        store = fill(BoundedTrending(5), [("new", 100)])
        self.assertIs(store.record_purchase("old", 96), True)
        self.assertIs(store.record_purchase("gone", 95), False)
        self.assertEqual(store.get_top_k(10 ** 18, 5), ["new", "old"])
        self.assertEqual(store.get_top_k(10 ** 18, 5, now=101), ["new"])

    def test_many_purchases_of_one_second_expire_together(self):
        sales = [("a", 1)] * 500 + [("b", 2)]
        for store in make_all():
            fill(store, sales)
            self.assertEqual(store.get_top_k(2, 2), ["a", "b"])
            self.assertEqual(store.get_top_k(2, 2, now=3), ["b"])


if __name__ == "__main__":
    unittest.main()
