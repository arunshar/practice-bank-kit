import random
import threading
import unittest
from fractions import Fraction

from solution import (
    costliest_product,
    costliest_product_concurrent,
    costliest_product_decimal,
    costliest_products,
    with_retries,
)


def product(number, *variants):
    return {"productNumber": number,
            "variants": [{"price": p, "weight": w} for p, w in variants]}


class FakeApi:
    """Serves fixed pages (1-based) and records every call."""

    def __init__(self, *pages):
        self.pages = [list(p) for p in pages]
        self.calls = []

    def __call__(self, brand, page):
        self.calls.append((brand, page))
        if page < 1 or page > max(1, len(self.pages)):
            raise AssertionError(f"page {page} is out of range")
        data = self.pages[page - 1] if self.pages else []
        return {"total_pages": len(self.pages), "data": data}


def example_one():
    return FakeApi([product(7, (300, 100), (500, 200)), product(9, (250, 100))],
                   [product(4, (600, 200))])


ALL_SEARCHES = (
    costliest_product,
    costliest_product_concurrent,
    costliest_product_decimal,
    lambda brand, api: (costliest_products(brand, api, 1) or [None])[0],
)


class BaseTests(unittest.TestCase):
    def test_example_one_reads_each_page_once(self):
        api = example_one()
        self.assertEqual(costliest_product("Acme", api), 4)
        self.assertEqual(api.calls, [("Acme", 1), ("Acme", 2)])

    def test_example_two_no_products(self):
        api = FakeApi()
        self.assertIsNone(costliest_product("Acme", api))
        self.assertEqual(api.calls, [("Acme", 1)])

    def test_winner_on_last_page(self):
        api = FakeApi([product(1, (1, 1))], [product(2, (1, 1))], [product(3, (2, 1))])
        self.assertEqual(costliest_product("b", api), 3)

    def test_winner_is_a_later_variant(self):
        api = FakeApi([product(5, (1, 1)), product(8, (1, 1), (9, 1))])
        self.assertEqual(costliest_product("b", api), 8)

    def test_ratio_not_price_decides(self):
        api = FakeApi([product(1, (1000, 1000)), product(2, (3, 2))])
        self.assertEqual(costliest_product("b", api), 2)

    def test_tie_takes_smaller_number_in_both_orders(self):
        for order in ([(12, 1, 3), (3, 2, 6)], [(3, 2, 6), (12, 1, 3)]):
            api = FakeApi([product(n, (p, w)) for n, p, w in order])
            self.assertEqual(costliest_product("b", api), 3)

    def test_tie_compares_numbers_not_text(self):
        api = FakeApi([product(10, (1, 1)), product(9, (1, 1))])
        self.assertEqual(costliest_product("b", api), 9)

    def test_ratios_that_floats_cannot_separate(self):
        big = 10**18
        api = FakeApi([product(1, (big, big)), product(2, (big + 1, big))])
        for search in ALL_SEARCHES:
            self.assertEqual(search("b", api), 2)

    def test_zero_prices(self):
        api = FakeApi([product(6, (0, 5)), product(2, (0, 9))])
        for search in ALL_SEARCHES:
            self.assertEqual(search("b", api), 2)

    def test_empty_variants_and_empty_pages(self):
        api = FakeApi([product(1)], [], [product(2, (1, 1))])
        self.assertEqual(costliest_product("b", api), 2)
        self.assertIsNone(costliest_product("b", FakeApi([product(1)])))

    def test_bad_data(self):
        bad_products = [
            product(1, (1, 0)), product(1, (1, -1)), product(1, (-1, 1)),
            product(1, (True, 1)), product(1, (1, True)), product(1, (1.5, 1)),
            product(1, (None, 1)), product(0, (1, 1)), product(-3, (1, 1)),
            product("5", (1, 1)), product(True, (1, 1)),
            {"productNumber": 1}, {"variants": []},
            {"productNumber": 1, "variants": None},
            {"productNumber": 1, "variants": [{"price": 1}]},
            {"productNumber": 1, "variants": [{"weight": 1}]},
        ]
        for bad in bad_products:
            for search in ALL_SEARCHES:
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    search("b", FakeApi([product(2, (1, 1))], [bad]))

    def test_bad_page_envelope(self):
        for reply in ({}, {"data": []}, {"total_pages": -1, "data": []},
                      {"total_pages": "1", "data": []}, {"total_pages": 1}, None):
            for search in ALL_SEARCHES:
                with self.subTest(reply=reply), self.assertRaises(ValueError):
                    search("b", lambda brand, page, reply=reply: reply)

    def test_fetch_error_reaches_caller(self):
        def broken(brand, page):
            raise ConnectionError("down")

        with self.assertRaises(ConnectionError):
            costliest_product("b", broken)


class AdversarialTests(unittest.TestCase):
    def test_huge_equal_ratios_with_different_scales_across_pages(self):
        big = 10**40
        api = FakeApi([product(11, (big, 3 * big))], [product(5, (1, 3))])
        for search in ALL_SEARCHES:
            self.assertEqual(search("b", api), 5)

    def test_page_one_is_read_even_when_it_reports_no_pages(self):
        reply = {"total_pages": 0, "data": [product(3, (1, 1))]}
        for search in ALL_SEARCHES:
            self.assertEqual(search("b", lambda brand, page: reply), 3)

    def test_an_error_on_a_later_page_is_never_hidden(self):
        def fetch(brand, page):
            if page == 3:
                raise TimeoutError("slow")
            return {"total_pages": 4, "data": [product(page, (page, 1))]}

        for search in ALL_SEARCHES:
            with self.assertRaises(TimeoutError):
                search("b", fetch)

    def test_fullwidth_digits_are_rejected(self):
        for value in ("\uff11", "\u00b2"):
            with self.assertRaises(ValueError):
                costliest_product_decimal("b", FakeApi([product(1, (value, 1))]))


class TopKTests(unittest.TestCase):
    def test_order_and_bounds(self):
        api = example_one()
        self.assertEqual(costliest_products("b", api, 0), [])
        self.assertEqual(costliest_products("b", api, 2), [4, 7])
        self.assertEqual(costliest_products("b", api, 99), [4, 7, 9])

    def test_repeated_product_counts_once_with_its_best_variant(self):
        for first, second in (((1, 1), (9, 1)), ((9, 1), (1, 1))):
            api = FakeApi([product(1, first), product(2, (5, 1))], [product(1, second)])
            self.assertEqual(costliest_products("b", api, 5), [1, 2])

    def test_bad_k(self):
        for k in (-1, True, 1.0):
            with self.assertRaises(ValueError):
                costliest_products("b", example_one(), k)


class ConcurrentTests(unittest.TestCase):
    def test_two_calls_are_in_flight_together(self):
        barrier = threading.Barrier(2, timeout=3)
        api = FakeApi([], [product(5, (1, 1))], [product(6, (2, 1))])

        def fetch(brand, page):
            if page > 1:
                barrier.wait()
            return api(brand, page)

        self.assertEqual(costliest_product_concurrent("b", fetch, 2), 6)
        self.assertEqual(sorted(page for _, page in api.calls), [1, 2, 3])

    def test_worker_limit_holds(self):
        lock, gate = threading.Lock(), threading.Event()
        running, peak = [0], [0]
        api = FakeApi(*[[product(n, (1, 1))] for n in range(1, 8)])

        def fetch(brand, page):
            with lock:
                running[0] += 1
                peak[0] = max(peak[0], running[0])
            gate.wait(0.02)
            with lock:
                running[0] -= 1
            return api(brand, page)

        self.assertEqual(costliest_product_concurrent("b", fetch, 2), 1)
        self.assertLessEqual(peak[0], 2)

    def test_one_worker_and_bad_worker_count(self):
        self.assertEqual(costliest_product_concurrent("b", example_one(), 1), 4)
        for workers in (0, -1, True):
            with self.assertRaises(ValueError):
                costliest_product_concurrent("b", example_one(), workers)


class RetryTests(unittest.TestCase):
    @staticmethod
    def flaky(failures, error=ConnectionError):
        calls = []

        def fetch(brand, page):
            calls.append(page)
            if len(calls) <= failures:
                raise error("try again")
            return {"total_pages": 1, "data": [product(3, (1, 1))]}

        return fetch, calls

    def test_succeeds_on_the_last_attempt(self):
        for error in (ConnectionError, TimeoutError):
            fetch, calls = self.flaky(2, error)
            waits = []
            wrapped = with_retries(fetch, attempts=3, base_delay=1, sleep=waits.append)
            self.assertEqual(costliest_product("b", wrapped), 3)
            self.assertEqual((len(calls), waits), (3, [1, 2]))

    def test_gives_up_after_the_limit_without_a_last_wait(self):
        fetch, calls = self.flaky(3)
        waits = []
        wrapped = with_retries(fetch, attempts=3, base_delay=1, sleep=waits.append)
        with self.assertRaises(ConnectionError):
            wrapped("b", 1)
        self.assertEqual((len(calls), waits), (3, [1, 2]))

    def test_other_errors_are_not_retried(self):
        fetch, calls = self.flaky(1, KeyError)
        with self.assertRaises(KeyError):
            with_retries(fetch, sleep=lambda s: None)("b", 1)
        self.assertEqual(len(calls), 1)

    def test_bad_arguments(self):
        fetch, _ = self.flaky(0)
        for kwargs in ({"attempts": 0}, {"attempts": True}, {"base_delay": -1}):
            with self.assertRaises(ValueError):
                with_retries(fetch, **kwargs)


class DecimalTests(unittest.TestCase):
    def test_decimal_strings(self):
        api = FakeApi([product(8, ("12.50", "5")), product(2, ("0.3", "0.12")),
                       product(9, (2, "1"))])
        self.assertEqual(costliest_product_decimal("b", api), 2)

    def test_rejected_values(self):
        arabic_one = "\u0661"
        for value in (1.5, "-1", "+1", "1e3", " 1", "1.", ".5", "", "1/2", "1\n",
                      arabic_one, True, -1, None):
            for pair in ((value, 1), (1, value)):
                with self.subTest(pair=pair), self.assertRaises(ValueError):
                    costliest_product_decimal("b", FakeApi([product(1, pair)]))
        for zero in (0, "0", "0.0"):
            with self.assertRaises(ValueError):
                costliest_product_decimal("b", FakeApi([product(1, (1, zero))]))


def brute(pages):
    ratios = {}
    for page in pages:
        for item in page:
            for v in item["variants"]:
                ratios.setdefault(item["productNumber"], []).append(
                    Fraction(v["price"], v["weight"]))
    return sorted(ratios, key=lambda n: (-max(ratios[n]), n))


class RandomizedTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(29)
        for _ in range(600):
            pages = [
                [product(rng.randint(1, 12),
                         *[(rng.randint(0, 6), rng.randint(1, 6))
                           for _ in range(rng.randint(0, 3))])
                 for _ in range(rng.randint(0, 3))]
                for _ in range(rng.randint(0, 4))
            ]
            expected = brute(pages)
            first = expected[0] if expected else None
            self.assertEqual(costliest_product("b", FakeApi(*pages)), first, pages)
            self.assertEqual(costliest_product_decimal("b", FakeApi(*pages)), first)
            self.assertEqual(costliest_product_concurrent("b", FakeApi(*pages), 3), first)
            k = rng.randint(0, 5)
            self.assertEqual(costliest_products("b", FakeApi(*pages), k), expected[:k])


if __name__ == "__main__":
    unittest.main()
