import random
import unittest

from solution import (
    final_prices,
    final_prices_in_a_circle,
    sale_report,
    totals_after_each_item,
)


def brute(prices, circle=False):
    """Return (final prices, full-price indices) by looking ahead from each item."""
    n = len(prices)
    final, full = [], []
    for i in range(n):
        later = list(prices[i + 1:])
        if circle:
            later += prices[:i]
        discount = next((p for p in later if p <= prices[i]), None)
        if discount is None:
            full.append(i)
            final.append(prices[i])
        else:
            final.append(prices[i] - discount)
    return final, full


class Examples(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(sale_report([8, 4, 6, 2, 3]), (15, "3 4"))
        self.assertEqual(final_prices([8, 4, 6, 2, 3]), [4, 2, 4, 2, 3])
        self.assertEqual(sale_report([10, 1, 1, 6]), (16, "2 3"))
        self.assertEqual(final_prices([10, 1, 1, 6]), [9, 0, 1, 6])

    def test_own_examples(self):
        self.assertEqual(sale_report([5]), (5, "0"))
        self.assertEqual(sale_report([1, 2, 3]), (6, "0 1 2"))
        self.assertEqual(sale_report([7, 7, 7]), (7, "2"))
        self.assertEqual(sale_report([9, 10, 4, 8]), (23, "2 3"))

    def test_follow_up_examples(self):
        self.assertEqual(totals_after_each_item([8, 4, 6, 2, 3]), [8, 8, 14, 12, 15])
        self.assertEqual(final_prices_in_a_circle([8, 4, 6, 2, 3]), [4, 2, 4, 2, 1])
        self.assertEqual(final_prices_in_a_circle([3, 5, 3]), [0, 2, 0])


class Edges(unittest.TestCase):
    def test_first_match_is_used_and_not_the_lowest(self):
        self.assertEqual(final_prices([9, 8, 1]), [1, 7, 1])
        self.assertEqual(final_prices([9, 10, 8, 1]), [1, 2, 7, 1])

    def test_price_one_above_does_not_count(self):
        self.assertEqual(sale_report([5, 6]), (11, "0 1"))
        self.assertEqual(sale_report([5, 5]), (5, "1"))
        self.assertEqual(sale_report([5, 4]), (5, "1"))

    def test_equal_price_after_a_long_run_of_higher_ones(self):
        # Item 0 waits under four higher prices until the last item, which costs the same.
        self.assertEqual(final_prices([5, 9, 8, 7, 6, 5]), [0, 1, 1, 1, 1, 5])
        self.assertEqual(sale_report([5, 9, 8, 7, 6, 5]), (9, "5"))

    def test_lowest_price_in_a_circle(self):
        # A single lowest price keeps its full price, and a repeated one does not.
        self.assertEqual(final_prices_in_a_circle([3, 1, 2, 1]), [2, 0, 1, 0])
        self.assertEqual(final_prices_in_a_circle([2, 3, 1]), [1, 2, 1])

    def test_index_with_two_digits(self):
        self.assertEqual(
            sale_report(list(range(1, 13))),
            (78, "0 1 2 3 4 5 6 7 8 9 10 11"))

    def test_last_item_has_full_price(self):
        rng = random.Random(5)
        for _ in range(50):
            n = rng.randint(1, 15)
            prices = [rng.randint(1, 9) for _ in range(n)]
            self.assertEqual(sale_report(prices)[1].split()[-1], str(n - 1))

    def test_circle_never_uses_the_item_itself(self):
        self.assertEqual(final_prices_in_a_circle([4]), [4])
        self.assertEqual(final_prices_in_a_circle([2, 9]), [2, 7])
        self.assertEqual(final_prices_in_a_circle([5, 5]), [0, 0])
        self.assertEqual(final_prices_in_a_circle([1, 2, 3]), [1, 1, 2])

    def test_source_limits(self):
        down = list(range(1000, 500, -1))
        self.assertEqual(sale_report(down), (499 + 501, "499"))
        self.assertEqual(sale_report([1000] * 500), (1000, "499"))

    def test_long_input(self):
        n = 100_000
        down = list(range(n, 0, -1))
        self.assertEqual(sale_report(down), (n, str(n - 1)))
        self.assertEqual(final_prices_in_a_circle(down)[-1], 1)
        self.assertEqual(totals_after_each_item(down)[0], n)

    def test_input_is_not_changed(self):
        prices = [8, 4, 6, 2, 3]
        sale_report(prices)
        final_prices(prices)
        final_prices_in_a_circle(prices)
        totals_after_each_item(prices)
        self.assertEqual(prices, [8, 4, 6, 2, 3])

    def test_bad_input(self):
        for bad in ([], [0], [3, -1], [3, True], [2.0], ["3"], [None]):
            for function in (
                sale_report,
                final_prices,
                final_prices_in_a_circle,
                totals_after_each_item,
            ):
                with self.subTest(bad=bad, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(bad)


class Randomized(unittest.TestCase):
    def test_against_looking_ahead(self):
        rng = random.Random(1475)
        for _ in range(2000):
            top = rng.choice([2, 4, 1000])
            prices = [rng.randint(1, top) for _ in range(rng.randint(1, 12))]
            final, full = brute(prices)
            with self.subTest(prices=prices):
                self.assertEqual(
                    sale_report(prices), (sum(final), " ".join(map(str, full))))
                self.assertEqual(final_prices(prices), final)
                self.assertEqual(
                    final_prices_in_a_circle(prices), brute(prices, circle=True)[0])
                self.assertEqual(
                    totals_after_each_item(prices),
                    [sum(brute(prices[:k + 1])[0]) for k in range(len(prices))])


if __name__ == "__main__":
    unittest.main()
