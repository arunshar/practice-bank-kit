import itertools
import random
import unittest

from solution import (
    CANNOT_MAKE_CHANGE,
    denominations_examined,
    make_change,
    min_pieces,
    min_pieces_any,
    min_pieces_limited,
    parse_cents,
    pieces_used,
)

VALUES = (2000, 1000, 500, 100, 25, 10, 5, 1)
BAD_AMOUNTS = [
    "", " ", ".", ".35", "6.", "6.355", "6.350", "-1", "-0.01", "+1", "$6.35",
    "1,000", " 6.35", "6.35 ", "6.35\n", "6.3.5", "1e2", "abc", "nan",
    "\u0666.35", "6.\u0663\u0665", "\u00b2", 6.35, 6, None, True, b"6.35",
]


def text(cents):
    return f"{cents // 100}.{cents % 100:02d}"


def brute_table(limit, values):
    """Fewest pieces for every total up to limit, one more piece per wave."""
    fewest = {0: 0}
    wave = {0}
    pieces = 0
    while wave:
        pieces += 1
        wave = {t + v for t in wave for v in values if t + v <= limit}
        wave -= fewest.keys()
        for total in wave:
            fewest[total] = pieces
    return fewest


def brute_limited(cents, drawer):
    """Try every combination of counts."""
    values = list(drawer)
    totals = [
        sum(counts)
        for counts in itertools.product(*(range(drawer[v] + 1) for v in values))
        if sum(c * v for c, v in zip(counts, values)) == cents
    ]
    return min(totals, default=None)


def take_largest_first(cents, drawer):
    """The method the source suggests for a drawer. It is not correct."""
    used = {}
    for value in VALUES:
        count = min(cents // value, drawer.get(value, 0))
        if count:
            used[value] = count
            cents -= count * value
    return used if cents == 0 else None


def brute_drawer(cents, drawer):
    """Try every count of the eight values and keep the preferred smallest set."""
    ranges = [range(drawer.get(v, 0) + 1) for v in VALUES]
    fits = [
        counts
        for counts in itertools.product(*ranges)
        if sum(c * v for c, v in zip(counts, VALUES)) == cents
    ]
    if not fits:
        return CANNOT_MAKE_CHANGE
    best = min(fits, key=lambda counts: (sum(counts), [-c for c in counts]))
    return {v: c for v, c in zip(VALUES, best) if c}


class ParseTests(unittest.TestCase):
    def test_valid(self):
        cases = {"6.35": 635, "6": 600, "6.3": 630, "6.30": 630, "6.03": 603,
                 "0": 0, "0.00": 0, "0.01": 1, "007.05": 705, "4.35": 435}
        for amount, cents in cases.items():
            with self.subTest(amount=amount):
                self.assertEqual(parse_cents(amount), cents)

    def test_invalid(self):
        for function in (parse_cents, min_pieces, pieces_used, denominations_examined):
            for amount in BAD_AMOUNTS:
                with self.subTest(function=function.__name__, amount=amount):
                    with self.assertRaises(ValueError):
                        function(amount)


class BaseTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(min_pieces("6.35"), 4)
        self.assertEqual(pieces_used("6.35"), {500: 1, 100: 1, 25: 1, 10: 1})

    def test_other_examples(self):
        self.assertEqual(min_pieces("0.00"), 0)
        self.assertEqual(pieces_used("0.00"), {})
        self.assertEqual(min_pieces("19.99"), 15)
        self.assertEqual(
            pieces_used("19.99"), {1000: 1, 500: 1, 100: 4, 25: 3, 10: 2, 1: 4}
        )
        self.assertEqual(min_pieces("60.05"), 4)
        self.assertEqual(pieces_used("60.05"), {2000: 3, 5: 1})

    def test_each_single_value(self):
        for value in VALUES:
            with self.subTest(value=value):
                self.assertEqual(pieces_used(text(value)), {value: 1})

    def test_order_is_largest_first(self):
        self.assertEqual(list(pieces_used("36.41")), [2000, 1000, 500, 100, 25, 10, 5, 1])

    def test_every_amount_up_to_45_dollars(self):
        fewest = brute_table(4500, VALUES)
        for cents in range(4501):
            used = pieces_used(text(cents))
            self.assertEqual(sum(v * c for v, c in used.items()), cents)
            self.assertTrue(all(c > 0 for c in used.values()))
            self.assertEqual(sum(used.values()), fewest[cents], cents)
            self.assertEqual(min_pieces(text(cents)), fewest[cents], cents)

    def test_smallest_set_is_unique(self):
        # ways[t] counts the different sets that reach the smallest total.
        limit = 2500
        best = [(0, 1)] + [(limit + 1, 0)] * limit
        for value in VALUES:
            for total in range(value, limit + 1):
                pieces, ways = best[total - value]
                here, here_ways = best[total]
                if pieces + 1 < here:
                    best[total] = (pieces + 1, ways)
                elif pieces + 1 == here:
                    best[total] = (here, here_ways + ways)
        self.assertEqual({ways for _, ways in best}, {1})

    def test_huge_amount(self):
        self.assertEqual(min_pieces("20000000000000000000.01"), 10**18 + 1)


class EarlyStopTests(unittest.TestCase):
    def test_examined(self):
        cases = {"0": 0, "20": 1, "40.00": 1, "10": 2, "30": 2, "5": 3, "1": 4,
                 "0.25": 5, "6.35": 6, "0.05": 7, "0.01": 8, "19.99": 8}
        for amount, examined in cases.items():
            with self.subTest(amount=amount):
                self.assertEqual(denominations_examined(amount), examined)

    def test_stops_at_the_smallest_value_used(self):
        for cents in range(1, 4001):
            last = min(pieces_used(text(cents)))
            self.assertEqual(denominations_examined(text(cents)), VALUES.index(last) + 1)


class AnyValuesTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(min_pieces_any(30, [25, 10, 1]), 3)
        self.assertEqual(min_pieces_any(6, [4, 3, 1]), 2)
        self.assertIsNone(min_pieces_any(7, [5, 3]))

    def test_edges(self):
        self.assertEqual(min_pieces_any(0, []), 0)
        self.assertEqual(min_pieces_any(0, [5]), 0)
        self.assertIsNone(min_pieces_any(1, []))
        self.assertIsNone(min_pieces_any(4, [5]))
        self.assertEqual(min_pieces_any(5, [5]), 1)
        self.assertEqual(min_pieces_any(5, [1]), 5)
        self.assertEqual(min_pieces_any(6, [3, 3, 4, 1, 4]), 2)
        self.assertEqual(min_pieces_any(6, iter([1, 3, 4])), 2)

    def test_invalid(self):
        for cents, values in [(-1, [1]), (1.0, [1]), (True, [1]), ("1", [1]),
                              (5, [0]), (5, [1, -5]), (5, [1.0]), (5, [True]),
                              (0, [0])]:
            with self.subTest(cents=cents, values=values):
                with self.assertRaises(ValueError):
                    min_pieces_any(cents, values)

    def test_random(self):
        rng = random.Random(102)
        for _ in range(150):
            values = [rng.randint(1, 25) for _ in range(rng.randint(1, 4))]
            fewest = brute_table(60, values)
            for cents in range(61):
                self.assertEqual(
                    min_pieces_any(cents, values), fewest.get(cents), (cents, values)
                )

    def test_agrees_with_base_problem(self):
        for cents in (0, 1, 99, 635, 1999, 6005):
            self.assertEqual(min_pieces_any(cents, VALUES), min_pieces(text(cents)))


class LimitedTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(min_pieces_limited(30, {25: 1, 10: 3}), 3)
        self.assertIsNone(min_pieces_limited(30, {25: 1, 10: 2}))
        self.assertEqual(min_pieces_limited(30, {25: 1, 10: 2, 1: 5}), 6)

    def test_edges(self):
        self.assertEqual(min_pieces_limited(0, {}), 0)
        self.assertEqual(min_pieces_limited(0, {5: 2}), 0)
        self.assertIsNone(min_pieces_limited(5, {}))
        self.assertIsNone(min_pieces_limited(5, {5: 0}))
        self.assertEqual(min_pieces_limited(5, {5: 1}), 1)
        self.assertIsNone(min_pieces_limited(10, {5: 1}))

    def test_every_count_of_one_value(self):
        for available in range(20):
            for wanted in range(22):
                expected = wanted if wanted <= available else None
                self.assertEqual(min_pieces_limited(3 * wanted, {3: available}), expected)

    def test_invalid(self):
        for cents, drawer in [(-1, {1: 1}), (1.5, {1: 1}), (True, {1: 1}),
                              (5, {0: 1}), (5, {-5: 1}), (5, {5: -1}),
                              (5, {5: 1.0}), (5, {5: True}), (0, {5: -1})]:
            with self.subTest(cents=cents, drawer=drawer):
                with self.assertRaises(ValueError):
                    min_pieces_limited(cents, drawer)

    def test_input_is_not_changed(self):
        drawer = {25: 1, 10: 3}
        min_pieces_limited(30, drawer)
        self.assertEqual(drawer, {25: 1, 10: 3})

    def test_random(self):
        rng = random.Random(2012)
        for _ in range(600):
            values = rng.sample(range(1, 16), rng.randint(1, 4))
            drawer = {value: rng.randint(0, 5) for value in values}
            cents = rng.randint(0, 60)
            self.assertEqual(
                min_pieces_limited(cents, drawer), brute_limited(cents, drawer),
                (cents, drawer),
            )

    def test_large_stock_agrees_with_base_problem(self):
        drawer = {value: 10**9 for value in VALUES}
        for cents in (1, 99, 635, 1999, 6005):
            self.assertEqual(min_pieces_limited(cents, drawer), min_pieces(text(cents)))


class MakeChangeTests(unittest.TestCase):
    def test_source_amount_with_a_full_drawer(self):
        drawer = {value: 10 for value in VALUES}
        self.assertEqual(make_change("6.35", drawer), {500: 1, 100: 1, 25: 1, 10: 1})

    def test_message(self):
        self.assertEqual(CANNOT_MAKE_CHANGE, "cannot make change")
        self.assertEqual(make_change("0.30", {25: 1, 10: 2}), "cannot make change")
        self.assertEqual(make_change("0.01", {}), CANNOT_MAKE_CHANGE)
        self.assertEqual(make_change("0.02", {1: 1}), CANNOT_MAKE_CHANGE)
        self.assertEqual(make_change("99999999999999.99", {2000: 3}), CANNOT_MAKE_CHANGE)

    def test_zero_and_exact_stock(self):
        self.assertEqual(make_change("0", {}), {})
        self.assertEqual(make_change("0.00", {5: 3}), {})
        self.assertEqual(make_change("0.02", {1: 2}), {1: 2})
        self.assertEqual(make_change("40", {2000: 2}), {2000: 2})
        self.assertEqual(make_change("40", {2000: 1, 1000: 2}), {2000: 1, 1000: 2})
        self.assertEqual(make_change("0.05", {5: 0, 1: 5}), {1: 5})

    def test_greedy_reports_a_false_failure(self):
        drawer = {25: 1, 10: 3}
        self.assertIsNone(take_largest_first(30, drawer))
        self.assertEqual(make_change("0.30", drawer), {10: 3})

    def test_greedy_returns_too_many_pieces(self):
        drawer = {25: 1, 10: 4, 1: 15}
        self.assertEqual(take_largest_first(40, drawer), {25: 1, 10: 1, 1: 5})
        self.assertEqual(make_change("0.40", drawer), {10: 4})

    def test_tie_takes_more_of_the_largest_value(self):
        drawer = {100: 1, 25: 3, 10: 4, 1: 5}
        self.assertEqual(make_change("1.05", drawer), {100: 1, 1: 5})

    def test_order_is_largest_first(self):
        drawer = {value: 1 for value in reversed(VALUES)}
        self.assertEqual(list(make_change("36.41", drawer)), list(VALUES))

    def test_input_is_not_changed(self):
        drawer = {25: 1, 10: 3}
        make_change("0.30", drawer)
        self.assertEqual(drawer, {25: 1, 10: 3})

    def test_invalid(self):
        for amount, drawer in [("-1", {}), (6.35, {}), ("1", {50: 2}), ("1", {0: 1}),
                               ("1", {100: -1}), ("1", {100: 1.0}), ("1", {100: True}),
                               ("1", {True: 1}), ("1", {100.0: 1}), ("0", {7: 0})]:
            with self.subTest(amount=amount, drawer=drawer):
                with self.assertRaises(ValueError):
                    make_change(amount, drawer)

    def test_random(self):
        rng = random.Random(635)
        for _ in range(250):
            drawer = {value: rng.randint(0, 2) for value in VALUES[4:]}
            drawer[rng.choice(VALUES[:4])] = rng.randint(1, 2)
            drawer[10] = rng.randint(0, 4)
            drawer[1] = rng.choice((0, 2, 5))
            if rng.random() < 0.7:  # An amount that the drawer can pay.
                cents = sum(v * rng.randint(0, c) for v, c in drawer.items())
            else:
                cents = rng.randint(0, 200)
            self.assertEqual(
                make_change(text(cents), drawer), brute_drawer(cents, drawer),
                (cents, drawer),
            )


class AdversarialTests(unittest.TestCase):
    def test_other_scripts_and_long_fractions(self):
        for amount in ("\uff16.35", "6\uff0e35", "6.\u0967", "\u00bd", "6.3\u00b2", "6.000", "00.", "0x10", "1_0"):
            with self.subTest(amount=amount), self.assertRaises(ValueError):
                min_pieces(amount)

    def test_just_around_each_value(self):
        # Large multiples of 20 dollars add one bill each and change nothing else.
        fewest = brute_table(1999, VALUES)
        for value in VALUES:
            for rest in {value - 1, value, min(value + 1, 1999)} - {2000}:
                cents = 2000 * 123_456_789 + rest
                self.assertEqual(min_pieces(text(cents)), 123_456_789 + fewest[rest], rest)

    def test_ten_does_not_divide_twenty_five(self):
        self.assertEqual(pieces_used("0.30"), {25: 1, 5: 1})
        self.assertEqual(pieces_used("0.45"), {25: 1, 10: 2})
        self.assertEqual(pieces_used("0.40"), {25: 1, 10: 1, 5: 1})

    def test_without_the_nickel(self):
        self.assertEqual(min_pieces_any(30, [2000, 1000, 500, 100, 25, 10, 1]), 3)
        self.assertEqual(min_pieces_any(31, [25, 10, 1]), 4)

    def test_limited_stock_must_not_reuse_a_piece(self):
        self.assertIsNone(min_pieces_limited(12, {4: 2, 5: 1}))
        self.assertEqual(min_pieces_limited(13, {4: 2, 5: 1}), 3)
        self.assertEqual(min_pieces_limited(7, {1: 7}), 7)
        self.assertIsNone(min_pieces_limited(8, {1: 7}))


class ReviewTests(unittest.TestCase):
    def test_drawer_that_holds_exactly_the_amount(self):
        self.assertEqual(make_change("0.35", {25: 1, 10: 1}), {25: 1, 10: 1})
        self.assertEqual(make_change("25", {2000: 1, 500: 1}), {2000: 1, 500: 1})

    def test_every_stock_size_around_the_bundles(self):
        for stock in range(1, 18):
            drawer = {7: stock}
            self.assertEqual(min_pieces_limited(7 * stock, drawer), stock)
            self.assertIsNone(min_pieces_limited(7 * stock + 7, drawer))


if __name__ == "__main__":
    unittest.main()
