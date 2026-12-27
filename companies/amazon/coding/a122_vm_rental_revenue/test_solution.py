import random
import unittest

from solution import (
    RentalDesk, rental_revenue, rental_revenue_bulk,
    rental_revenue_empty_counts, rental_revenue_small_stock, rental_schedule,
)

SAME_RULE = [rental_revenue, rental_revenue_bulk, rental_revenue_small_stock]
ALL = SAME_RULE + [rental_revenue_empty_counts, rental_schedule]


def brute(stock, customers, empty_counts=False):
    """Rescan the whole list for each person and return [(index, price)]."""
    units = list(stock)
    out = []
    for _ in range(customers):
        if not any(units):
            break
        top = max(units)
        low = min(units) if empty_counts else min(u for u in units if u > 0)
        index = units.index(top)
        out.append((index, top + low))
        units[index] -= 1
    return out


def brute_total(stock, customers, empty_counts=False):
    return sum(price for _, price in brute(stock, customers, empty_counts))


class BaseRule(unittest.TestCase):
    def check(self, stock, customers, want):
        for solve in SAME_RULE:
            with self.subTest(solve=solve.__name__):
                self.assertEqual(solve(stock, customers), want)

    def test_source_example(self):
        self.check([3, 5], 4, 26)
        self.assertEqual(rental_schedule([3, 5], 4), [(1, 8), (1, 7), (0, 6), (1, 5)])

    def test_question_examples(self):
        self.check([3, 1, 2], 4, 12)
        self.check([1, 2], 3, 7)
        self.check([4], 3, 18)
        self.check([2, 2], 2, 7)
        self.check([0, 3], 2, 10)
        self.check([1, 1], 5, 4)

    def test_no_people_or_no_units(self):
        self.check([], 3, 0)
        self.check([], 0, 0)
        self.check([5, 2], 0, 0)
        self.check([0, 0], 4, 0)

    def test_price_is_read_before_the_unit_leaves(self):
        self.check([5], 1, 10)
        self.check([5, 2], 1, 7)

    def test_exactly_sold_out_then_one_more(self):
        self.check([2, 3], 5, brute_total([2, 3], 5))
        self.check([2, 3], 6, brute_total([2, 3], 5))

    def test_tied_types_do_not_all_pay_the_same(self):
        self.check([2, 2], 2, 4 + 3)
        self.check([3, 3, 3], 3, 6 + 5 + 5)
        self.check([3, 3, 3], 2, 6 + 5)

    def test_input_is_unchanged(self):
        for solve in ALL:
            stock = [3, 0, 2]
            solve(stock, 4)
            self.assertEqual(stock, [3, 0, 2])

    def test_every_small_case(self):
        for a in range(6):
            for b in range(6):
                for c in range(6):
                    for people in range(a + b + c + 2):
                        want = brute_total([a, b, c], people)
                        self.check([a, b, c], people, want)

    def test_random_against_brute(self):
        rng = random.Random(122)
        for _ in range(1500):
            stock = [rng.randint(0, 15) for _ in range(rng.randint(0, 7))]
            people = rng.randint(0, sum(stock) + 3)
            self.check(stock, people, brute_total(stock, people))

    def test_far_more_people_than_units(self):
        for solve in ALL:
            self.assertEqual(solve([2, 0, 1], 10 ** 18), solve([2, 0, 1], 3))
        self.check([2, 0, 1], 10 ** 18, 3 + 2 + 2)

    def test_every_case_with_four_types(self):
        for code in range(4 ** 4):
            stock = [code >> shift & 3 for shift in (0, 2, 4, 6)]
            for people in range(sum(stock) + 2):
                self.check(stock, people, brute_total(stock, people))

    def test_long_line(self):
        rng = random.Random(7)
        stock = [rng.randint(0, 1000) for _ in range(50_000)]
        want = rental_revenue(stock, 100_000)
        self.assertEqual(rental_revenue_bulk(stock, 100_000), want)
        self.assertEqual(rental_revenue_small_stock(stock, 100_000), want)

    def test_bad_input(self):
        for solve in ALL:
            for stock, people in [([1, -1], 1), ([1], -1), ([1.5], 1), ([True], 1),
                                  (["2"], 1), ([1], 1.0), ([1], True), ([-1], 0)]:
                with self.subTest(solve=solve.__name__, stock=stock, people=people):
                    with self.assertRaises(ValueError):
                        solve(stock, people)


class Adversarial(unittest.TestCase):
    def test_every_stop_point_with_repeated_stock_values(self):
        stock = [9, 4, 0, 9, 1, 4, 9]
        for people in range(sum(stock) + 3):
            want = brute_total(stock, people)
            for solve in SAME_RULE:
                self.assertEqual(solve(stock, people), want, (solve.__name__, people))

    def test_digits_in_strings_are_not_numbers(self):
        for solve in ALL:
            for stock, people in [(["\u0663"], 1), ([3], "\u0663"), ([None], 1)]:
                with self.assertRaises(ValueError):
                    solve(stock, people)


class Bulk(unittest.TestCase):
    def test_huge_single_type(self):
        big = 10 ** 18
        self.assertEqual(rental_revenue_bulk([big], big), big * (big + 1))
        self.assertEqual(rental_revenue_bulk([big], big + 5), big * (big + 1))

    def test_huge_two_types(self):
        # The first type falls from big to 1 at prices v + 1, then 2 + 2.
        big = 10 ** 18
        want = big * (big + 1) // 2 - 1 + (big - 1) + 4
        self.assertEqual(rental_revenue_bulk([1, big], 2 * big), want)

    def test_huge_equal_types_one_round(self):
        big = 10 ** 18
        self.assertEqual(rental_revenue_bulk([big] * 3, 3), 2 * big + 2 * (2 * big - 1))
        self.assertEqual(rental_revenue_bulk([big] * 3, 4),
                         2 * big + 2 * (2 * big - 1) + 2 * (big - 1))


class SmallStock(unittest.TestCase):
    def test_limit(self):
        top = 10 ** 6
        self.assertEqual(rental_revenue_small_stock([top], 10 ** 18), top * (top + 1))
        with self.assertRaises(ValueError):
            rental_revenue_small_stock([1, top + 1], 1)

    def test_agrees_with_the_bulk_total(self):
        rng = random.Random(11)
        for _ in range(100):
            stock = [rng.randint(0, 300) for _ in range(rng.randint(1, 8))]
            people = rng.randint(0, sum(stock) + 3)
            self.assertEqual(rental_revenue_small_stock(stock, people),
                             rental_revenue_bulk(stock, people))


class EmptyCounts(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(rental_revenue_empty_counts([1, 2], 3), 6)
        self.assertEqual(rental_revenue_empty_counts([0, 3], 2), 5)
        self.assertEqual(rental_revenue_empty_counts([1, 1], 5), 3)
        self.assertEqual(rental_revenue_empty_counts([], 5), 0)
        self.assertEqual(rental_revenue_empty_counts([0], 5), 0)

    def test_random_against_brute(self):
        rng = random.Random(5)
        for _ in range(1500):
            stock = [rng.randint(0, 8) for _ in range(rng.randint(0, 6))]
            people = rng.randint(0, sum(stock) + 3)
            self.assertEqual(rental_revenue_empty_counts(stock, people),
                             brute_total(stock, people, empty_counts=True))


class Schedule(unittest.TestCase):
    def test_example_and_ties(self):
        self.assertEqual(rental_schedule([3, 1, 2], 4), [(0, 4), (0, 3), (2, 3), (0, 2)])
        self.assertEqual(rental_schedule([0, 1, 1], 9), [(1, 2), (2, 2)])
        self.assertEqual(rental_schedule([], 2), [])

    def test_random_against_brute(self):
        rng = random.Random(6)
        for _ in range(1000):
            stock = [rng.randint(0, 8) for _ in range(rng.randint(0, 6))]
            people = rng.randint(0, sum(stock) + 3)
            self.assertEqual(rental_schedule(stock, people), brute(stock, people))


class Desk(unittest.TestCase):
    def test_example(self):
        desk = RentalDesk([2, 0])
        self.assertEqual(desk.rent(), (0, 4))
        desk.restock(1, 3)
        self.assertEqual(desk.rent(), (1, 4))
        self.assertEqual(desk.revenue, 8)

    def test_empty_then_restocked(self):
        desk = RentalDesk([1])
        self.assertEqual(desk.rent(), (0, 2))
        self.assertIsNone(desk.rent())
        self.assertEqual(desk.revenue, 2)
        desk.restock(0, 2)
        self.assertEqual(desk.rent(), (0, 4))

    def test_restock_can_raise_the_smallest_stock(self):
        desk = RentalDesk([5, 1])
        desk.restock(1, 3)
        self.assertEqual(desk.rent(), (0, 9))

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            RentalDesk([1, -2])
        desk = RentalDesk([1, 2])
        for index, units in [(-1, 1), (2, 1), (0, 0), (0, -1), (True, 1), (0, 1.5)]:
            with self.subTest(index=index, units=units):
                with self.assertRaises(ValueError):
                    desk.restock(index, units)
        self.assertEqual(desk.rent(), (1, 3))

    def test_source_list_is_unchanged(self):
        stock = [2, 1]
        desk = RentalDesk(stock)
        desk.rent()
        desk.restock(1, 4)
        self.assertEqual(stock, [2, 1])

    def test_random_against_rescan(self):
        rng = random.Random(9)
        for _ in range(300):
            units = [rng.randint(0, 5) for _ in range(rng.randint(1, 5))]
            desk = RentalDesk(units)
            paid = 0
            for _ in range(40):
                if rng.random() < 0.3:
                    index, extra = rng.randrange(len(units)), rng.randint(1, 4)
                    units[index] += extra
                    desk.restock(index, extra)
                    continue
                step = brute(units, 1)
                self.assertEqual(desk.rent(), step[0] if step else None)
                if step:
                    units[step[0][0]] -= 1
                    paid += step[0][1]
                self.assertEqual(desk.revenue, paid)


if __name__ == "__main__":
    unittest.main()
