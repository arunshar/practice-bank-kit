import random
import unittest

from solution import TaxCalculator, calculate_tax, calculate_tax_cents

SCHEDULE = [[3, 50], [7, 10], [12, 25]]


def unit_by_unit_cents(brackets, income, top_rate=None):
    """Tax every single unit on its own, at the rate of the layer it is in."""
    total = 0
    for unit in range(1, income + 1):
        rate = top_rate
        for upper, layer_rate in brackets:
            if unit <= upper:
                rate = layer_rate
                break
        total += rate
    return total


def random_schedule(rng, max_layers, max_bound):
    count = rng.randint(1, min(max_layers, max_bound))
    bounds = sorted(rng.sample(range(1, max_bound + 1), count))
    return [[bound, rng.randint(0, 100)] for bound in bounds]


BAD_SCHEDULES = [
    [],
    [[0, 10]],
    [[-1, 10]],
    [[3, 10], [3, 20]],
    [[5, 10], [3, 20]],
    [[3, -1]],
    [[3, 101]],
    [[3]],
    [3],
    [None],
    [[]],
    [[3, 10, 5]],
    [[3.0, 10]],
    [[3, 10.5]],
    [[True, 10]],
    [[3, True]],
    [["3", 10]],
    [[3, None]],
    [[3, 10], [9, 101]],  # the bad layer is above the income used below
]
BAD_INCOMES = [-1, 2.0, "2", None, True]


class CalculateTaxTests(unittest.TestCase):
    def test_source_example_1(self):
        self.assertEqual(calculate_tax([[3, 50], [7, 10], [12, 25]], 10), 2.65)

    def test_source_example_2(self):
        self.assertEqual(calculate_tax([[1, 0], [4, 25], [5, 50]], 2), 0.25)

    def test_zero_income(self):
        self.assertEqual(calculate_tax([[2, 50]], 0), 0.0)

    def test_result_is_a_float(self):
        self.assertIsInstance(calculate_tax([[2, 50]], 2), float)
        self.assertIsInstance(calculate_tax([[2, 50]], 0), float)

    def test_income_at_and_around_each_bound(self):
        expected = {2: 100, 3: 150, 4: 160, 6: 180, 7: 190, 8: 215, 11: 290, 12: 315}
        for income, cents in expected.items():
            with self.subTest(income=income):
                self.assertEqual(calculate_tax_cents(SCHEDULE, income), cents)
                self.assertEqual(calculate_tax(SCHEDULE, income), cents / 100)

    def test_income_above_last_bound(self):
        for function in (calculate_tax, calculate_tax_cents):
            with self.assertRaises(ValueError):
                function(SCHEDULE, 13)

    def test_rates_zero_and_one_hundred(self):
        self.assertEqual(calculate_tax([[1000, 0]], 1000), 0.0)
        self.assertEqual(calculate_tax([[1000, 100]], 1000), 1000.0)

    def test_float_is_closest_to_exact_value(self):
        # Adding 0.07 ten times in floating point does not give 0.7.
        brackets = [[bound, 7] for bound in range(1, 11)]
        self.assertEqual(calculate_tax(brackets, 10), 0.7)

    def test_bad_schedules(self):
        for brackets in BAD_SCHEDULES:
            for function in (calculate_tax, calculate_tax_cents):
                with self.subTest(brackets=brackets, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(brackets, 1)

    def test_bad_incomes(self):
        for income in BAD_INCOMES:
            for function in (calculate_tax, calculate_tax_cents):
                with self.subTest(income=income, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(SCHEDULE, income)

    def test_input_is_not_changed(self):
        brackets = [[3, 50], [7, 10]]
        calculate_tax(brackets, 5)
        self.assertEqual(brackets, [[3, 50], [7, 10]])


class TaxCalculatorTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(TaxCalculator(SCHEDULE).tax(10), 2.65)
        self.assertEqual(TaxCalculator([[1, 0], [4, 25], [5, 50]]).tax(2), 0.25)

    def test_every_income_of_one_schedule(self):
        calculator = TaxCalculator(SCHEDULE)
        expected = [0, 50, 100, 150, 160, 170, 180, 190, 215, 240, 265, 290, 315]
        self.assertEqual([calculator.tax_cents(i) for i in range(13)], expected)
        self.assertEqual([calculator.tax(i) for i in range(13)], [c / 100 for c in expected])

    def test_above_last_bound_without_top_rate(self):
        calculator = TaxCalculator(SCHEDULE)
        for method in (calculator.tax, calculator.tax_cents, calculator.breakdown):
            with self.assertRaises(ValueError):
                method(13)

    def test_top_rate(self):
        calculator = TaxCalculator(SCHEDULE, top_rate=40)
        self.assertEqual(calculator.tax_cents(12), 315)
        self.assertEqual(calculator.tax_cents(13), 355)
        self.assertEqual(calculator.tax(1012), 403.15)

    def test_top_rate_zero_is_not_missing(self):
        self.assertEqual(TaxCalculator(SCHEDULE, top_rate=0).tax_cents(500), 315)

    def test_bad_top_rate(self):
        for rate in (-1, 101, 10.0, "10", True):
            with self.subTest(rate=rate), self.assertRaises(ValueError):
                TaxCalculator(SCHEDULE, top_rate=rate)

    def test_breakdown(self):
        calculator = TaxCalculator(SCHEDULE, top_rate=40)
        self.assertEqual(calculator.breakdown(0), [])
        self.assertEqual(calculator.breakdown(2), [(2, 50, 100)])
        self.assertEqual(calculator.breakdown(7), [(3, 50, 150), (4, 10, 40)])
        self.assertEqual(
            calculator.breakdown(14),
            [(3, 50, 150), (4, 10, 40), (5, 25, 125), (2, 40, 80)],
        )

    def test_breakdown_keeps_layers_with_rate_zero(self):
        calculator = TaxCalculator([[1, 0], [4, 25]])
        self.assertEqual(calculator.breakdown(2), [(1, 0, 0), (1, 25, 25)])

    def test_later_edits_have_no_effect(self):
        brackets = [[3, 50], [7, 10]]
        calculator = TaxCalculator(brackets)
        brackets[0][1] = 99
        brackets.append([9, 99])
        self.assertEqual(calculator.tax_cents(7), 190)
        with self.assertRaises(ValueError):
            calculator.tax(8)

    def test_bad_input(self):
        for brackets in BAD_SCHEDULES:
            with self.subTest(brackets=brackets), self.assertRaises(ValueError):
                TaxCalculator(brackets)
        calculator = TaxCalculator(SCHEDULE, top_rate=40)
        for income in BAD_INCOMES:
            for method in (calculator.tax, calculator.tax_cents, calculator.breakdown):
                with self.subTest(income=income, method=method.__name__):
                    with self.assertRaises(ValueError):
                        method(income)

    def test_very_large_amounts_stay_exact(self):
        # The cents are above 2**53, so a float sum would lose the last digits.
        big = 10**18
        brackets = [[1, 7], [big, 33], [big + 1, 100]]
        expected = 7 + (big - 1) * 33 + 100
        self.assertEqual(calculate_tax_cents(brackets, big + 1), expected)
        self.assertEqual(TaxCalculator(brackets).tax_cents(big + 1), expected)

    def test_open_top_layer_starts_after_the_last_bound(self):
        calculator = TaxCalculator([[5, 0]], top_rate=100)
        self.assertEqual([calculator.tax_cents(i) for i in (0, 4, 5, 6)], [0, 0, 0, 100])
        self.assertEqual(calculator.breakdown(5), [(5, 0, 0)])
        self.assertEqual(calculator.breakdown(6), [(5, 0, 0), (1, 100, 100)])


class RandomizedTests(unittest.TestCase):
    def test_all_incomes_against_brute_force(self):
        rng = random.Random(18)
        for _ in range(150):
            brackets = random_schedule(rng, 8, 25)
            top_rate = rng.randint(0, 100)
            closed = TaxCalculator(brackets)
            opened = TaxCalculator(brackets, top_rate=top_rate)
            last = brackets[-1][0]
            for income in range(last + 4):
                cents = unit_by_unit_cents(brackets, income, top_rate)
                self.assertEqual(opened.tax_cents(income), cents)
                rows = opened.breakdown(income)
                self.assertEqual(sum(row[0] for row in rows), income)
                self.assertEqual(sum(row[2] for row in rows), cents)
                if income <= last:
                    self.assertEqual(calculate_tax_cents(brackets, income), cents)
                    self.assertEqual(calculate_tax(brackets, income), cents / 100)
                    self.assertEqual(closed.tax_cents(income), cents)

    def test_largest_stated_size(self):
        rng = random.Random(2026)
        bounds = sorted(rng.sample(range(1, 1000), 99)) + [1000]
        brackets = [[bound, rng.randint(0, 100)] for bound in bounds]
        calculator = TaxCalculator(brackets)
        running = 0
        for income in range(1, 1001):
            running += next(rate for upper, rate in brackets if income <= upper)
            self.assertEqual(calculator.tax_cents(income), running)
            self.assertEqual(calculate_tax_cents(brackets, income), running)


if __name__ == "__main__":
    unittest.main()
