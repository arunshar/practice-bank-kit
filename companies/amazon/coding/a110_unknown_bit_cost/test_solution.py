import random
import unittest
from itertools import combinations, product

from solution import (
    min_total_cost,
    min_total_cost_mod,
    resolve_unknowns,
    total_cost,
)


def pair_cost(bits, x, y):
    """Cost straight from the definition, over all pairs of positions."""
    total = 0
    for a, b in combinations(bits, 2):
        if a + b == "01":
            total += x
        elif a + b == "10":
            total += y
    return total


def brute(text, x, y):
    """Return (cost, first string in dictionary order) over all fillings."""
    options = [c if c != "!" else "01" for c in text]
    return min((pair_cost(p, x, y), "".join(p)) for p in product(*options))


def quadratic(text, x, y):
    """Best cost by position and number of ones, for medium inputs."""
    best = {0: 0}
    for i, char in enumerate(text):
        after = {}
        for ones, cost in best.items():
            if char != "1":
                c = cost + ones * y
                after[ones] = min(after.get(ones, c), c)
            if char != "0":
                c = cost + (i - ones) * x
                after[ones + 1] = min(after.get(ones + 1, c), c)
        best = after
    return min(best.values())


EXAMPLES = [
    # text, cost_01, cost_10, minimum cost, chosen string
    ("0!1!", 2, 3, 6, "0111"),
    ("!01!", 1, 10, 4, "0011"),
    ("!10!", 5, 1, 4, "1100"),
    ("!!!", 4, 7, 0, "000"),
]


class ExampleTests(unittest.TestCase):
    def test_examples(self):
        for text, x, y, cost, chosen in EXAMPLES:
            with self.subTest(text=text):
                self.assertEqual(min_total_cost(text, x, y), cost)
                self.assertEqual(resolve_unknowns(text, x, y), chosen)
                self.assertEqual(brute(text, x, y), (cost, chosen))

    def test_modulus_example(self):
        self.assertEqual(min_total_cost("0011", 10, 1), 40)
        self.assertEqual(min_total_cost_mod("0011", 10, 1, 7), 5)


class EdgeTests(unittest.TestCase):
    def test_empty_and_single(self):
        self.assertEqual(min_total_cost("", 3, 4), 0)
        self.assertEqual(resolve_unknowns("", 3, 4), "")
        self.assertEqual(total_cost("", 3, 4), 0)
        for text, chosen in (("0", "0"), ("1", "1"), ("!", "0")):
            self.assertEqual(min_total_cost(text, 3, 4), 0)
            self.assertEqual(resolve_unknowns(text, 3, 4), chosen)

    def test_no_unknowns(self):
        # 01 pairs: 2 + 1 = 3, and 10 pairs: 1.
        self.assertEqual(total_cost("0101", 5, 7), 22)
        self.assertEqual(min_total_cost("0101", 5, 7), 22)
        self.assertEqual(resolve_unknowns("0101", 5, 7), "0101")

    def test_zero_costs(self):
        self.assertEqual(min_total_cost("!1!0!", 0, 0), 0)
        self.assertEqual(resolve_unknowns("!1!0!", 0, 0), "01000")
        self.assertEqual(resolve_unknowns("!01!", 0, 5), "0011")
        self.assertEqual(resolve_unknowns("!10!", 5, 0), "1100")

    def test_equal_costs_tie(self):
        # 001 and 011 both cost 2 * 3.
        self.assertEqual(min_total_cost("0!1", 3, 3), 6)
        self.assertEqual(resolve_unknowns("0!1", 3, 3), "001")

    def test_tie_when_10_is_cheaper(self):
        # 100 and 110 both cost 2.
        self.assertEqual(min_total_cost("1!0", 9, 1), 2)
        self.assertEqual(resolve_unknowns("1!0", 9, 1), "100")

    def test_modulus_is_applied_after_the_minimum(self):
        # The four fillings cost 12, 4, 31 and 12, and 12 % 6 is 0.
        self.assertEqual(min_total_cost_mod("!01!", 1, 10, 6), 4)
        for text in ("0!10", "10!01!", "!0!110"):
            cost, _ = brute(text, 4, 9)
            self.assertEqual(min_total_cost_mod(text, 4, 9, 11), cost % 11)
        self.assertEqual(min_total_cost_mod("0011", 1, 1, 1), 0)


class ValidationTests(unittest.TestCase):
    def test_bad_characters(self):
        # The last two are a full-width digit one and an Arabic-Indic zero.
        for text in ("01?", "2", " 0", "0-1", "\uff11", "\u0660"):
            with self.subTest(text=text):
                for call in (min_total_cost, resolve_unknowns, total_cost):
                    with self.assertRaises(ValueError):
                        call(text, 1, 1)

    def test_total_cost_rejects_unknown(self):
        with self.assertRaises(ValueError):
            total_cost("0!", 1, 1)

    def test_text_must_be_a_string(self):
        for text in (None, 10, ["0", "1"]):
            with self.assertRaises(ValueError):
                min_total_cost(text, 1, 1)

    def test_bad_costs(self):
        for x, y in ((-1, 1), (1, -1), (1.5, 1), (1, "2"), (True, 1)):
            with self.subTest(x=x, y=y):
                for call in (min_total_cost, resolve_unknowns, total_cost):
                    with self.assertRaises(ValueError):
                        call("01", x, y)

    def test_bad_modulus(self):
        for modulus in (0, -5, 2.0, True):
            with self.assertRaises(ValueError):
                min_total_cost_mod("01", 1, 1, modulus)


class RandomTests(unittest.TestCase):
    def test_each_unknown_alone_is_not_enough(self):
        # Judging each unknown only against the fixed characters gives 00111.
        self.assertEqual(pair_cost("00111", 1, 2), 6)
        self.assertEqual(min_total_cost("!01!!", 1, 2), 5)
        self.assertEqual(resolve_unknowns("!01!!", 1, 2), "10111")

    def test_every_short_string(self):
        for n in range(6):
            for chars in product("01!", repeat=n):
                text = "".join(chars)
                for x, y in ((1, 2), (2, 1), (1, 1), (0, 1), (1, 0)):
                    cost, chosen = brute(text, x, y)
                    self.assertEqual(min_total_cost(text, x, y), cost, text)
                    self.assertEqual(resolve_unknowns(text, x, y), chosen, text)

    def test_random_against_brute_force(self):
        rng = random.Random(110)
        for _ in range(500):
            text = "".join(rng.choice("01!") for _ in range(rng.randint(6, 11)))
            x, y = rng.randint(0, 9), rng.randint(0, 9)
            cost, chosen = brute(text, x, y)
            self.assertEqual(min_total_cost(text, x, y), cost, (text, x, y))
            self.assertEqual(resolve_unknowns(text, x, y), chosen, (text, x, y))
            self.assertEqual(total_cost(chosen, x, y), cost)

    def test_medium_against_quadratic(self):
        rng = random.Random(111)
        for _ in range(60):
            text = "".join(rng.choice("01!!") for _ in range(rng.randint(40, 90)))
            x, y = rng.randint(0, 1000), rng.randint(0, 1000)
            cost = quadratic(text, x, y)
            self.assertEqual(min_total_cost(text, x, y), cost)
            self.assertEqual(total_cost(resolve_unknowns(text, x, y), x, y), cost)


class LargeTests(unittest.TestCase):
    def test_large_input(self):
        half = 50_000
        big = 10**9
        self.assertEqual(min_total_cost("!" * (2 * half), big, big), 0)
        text = "0" * half + "1" * half
        self.assertEqual(min_total_cost(text, big, 1), half * half * big)
        mixed = "!" * half + "01" + "!" * half
        # All zeros on the left and all ones on the right leaves only 01 pairs.
        self.assertEqual(min_total_cost(mixed, 0, big), 0)
        self.assertEqual(
            resolve_unknowns(mixed, 0, big), "0" * (half + 1) + "1" * (half + 1)
        )


class AdversarialTests(unittest.TestCase):
    def test_cost_rises_before_it_falls(self):
        # By split point, the costs are 5, 6, 7, 6 with these prices.
        fillings = ("10111", "00111", "00101", "00100")
        self.assertEqual([pair_cost(f, 1, 2) for f in fillings], [5, 6, 7, 6])
        self.assertEqual(min_total_cost("!01!!", 1, 2), 5)

    def test_swapping_symbols_and_prices_keeps_the_cost(self):
        rng = random.Random(1101)
        for _ in range(200):
            text = "".join(rng.choice("01!!") for _ in range(rng.randint(0, 40)))
            x, y = rng.randint(0, 20), rng.randint(0, 20)
            swapped = text.translate(str.maketrans("01", "10"))
            expected = min_total_cost(text, x, y)
            self.assertEqual(min_total_cost(swapped, y, x), expected)
            self.assertEqual(min_total_cost(text[::-1], y, x), expected)

    def test_ties_on_medium_strings(self):
        # Small prices give many ties, so check the dictionary order too.
        rng = random.Random(1102)
        for _ in range(200):
            text = "".join(rng.choice("01!!!") for _ in range(rng.randint(5, 10)))
            for x, y in ((1, 1), (1, 2), (2, 1), (0, 0), (3, 0)):
                with self.subTest(text=text, x=x, y=y):
                    self.assertEqual(resolve_unknowns(text, x, y), brute(text, x, y)[1])

    def test_prices_beyond_64_bits(self):
        big = 10**30
        self.assertEqual(min_total_cost("0!1!", big, big + 1), 3 * big)
        self.assertEqual(min_total_cost_mod("0!1!", big, big + 1, 7), 3 * big % 7)


if __name__ == "__main__":
    unittest.main()
