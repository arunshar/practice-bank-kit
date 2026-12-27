import random
import tracemalloc
import unittest
from collections import Counter
from fractions import Fraction
from math import sqrt

from solution import (
    FixedWeightPicker,
    TickerPortfolio,
    TickerStreamSampler,
    WeightedPicker,
)


def build(pairs, seed=0):
    picker = WeightedPicker(random.Random(seed))
    for item, weight in pairs:
        picker.insert(item, weight)
    return picker


class CheckMixin:
    def assert_matches(self, picker, model):
        """Compare the picker with a plain dict by asking for every ticket."""
        total = sum(model.values())
        self.assertEqual(picker.total_weight(), total)
        owned = Counter(picker.owner_of_ticket(t) for t in range(total))
        self.assertEqual(dict(owned), model)
        for bad in (-1, total):
            with self.assertRaises(ValueError):
                picker.owner_of_ticket(bad)

    def assert_frequencies(self, counts, chances, draws):
        """Allow six standard deviations, so a correct answer fails very rarely."""
        self.assertLessEqual(set(counts), set(chances))
        for outcome, chance in chances.items():
            spread = sqrt(draws * chance * (1 - chance))
            self.assertLessEqual(
                abs(counts[outcome] - draws * chance), 6 * spread + 1e-9, outcome
            )


class ExampleTests(CheckMixin, unittest.TestCase):
    def test_example_1_insert_delete_reinsert(self):
        picker = build([("A", 1), ("B", 3), ("C", 6)])
        self.assert_matches(picker, {"A": 1, "B": 3, "C": 6})
        picker.delete("B")
        self.assert_matches(picker, {"A": 1, "C": 6})
        picker.insert("B", 7)
        self.assert_matches(picker, {"A": 1, "C": 6, "B": 7})

    def test_example_2_single_item(self):
        picker = build([("X", 5)])
        self.assertEqual([picker.pick() for _ in range(20)], ["X"] * 20)
        picker.delete("X")
        self.assertEqual(picker.total_weight(), 0)
        with self.assertRaises(ValueError):
            picker.pick()

    def test_example_3_rejected_calls(self):
        picker = build([("A", 2)])
        with self.assertRaises(ValueError):
            picker.insert("A", 9)
        with self.assertRaises(ValueError):
            picker.insert("B", 0)
        with self.assertRaises(ValueError):
            picker.delete("Z")
        self.assert_matches(picker, {"A": 2})

    def test_example_4_fixed_tickers(self):
        picker = FixedWeightPicker([("AAA", 2), ("BBB", 1), ("CCC", 1)])
        self.assert_matches(picker, {"AAA": 2, "BBB": 1, "CCC": 1})


class WeightedPickerTests(CheckMixin, unittest.TestCase):
    def test_empty_set(self):
        picker = WeightedPicker()
        self.assertEqual((len(picker), picker.total_weight()), (0, 0))
        self.assertNotIn("A", picker)
        with self.assertRaises(ValueError):
            picker.pick()
        with self.assertRaises(ValueError):
            picker.owner_of_ticket(0)

    def test_bad_weights_leave_the_set_unchanged(self):
        picker = build([("A", 2), ("B", 1)])
        for bad in (0, -1, 1.5, 2.0, True, "3", None, float("nan"), float("inf")):
            with self.subTest(weight=bad):
                with self.assertRaises(ValueError):
                    picker.insert("N", bad)
                with self.assertRaises(ValueError):
                    picker.update_weight("A", bad)
        self.assertNotIn("N", picker)
        self.assertEqual(len(picker), 2)
        self.assert_matches(picker, {"A": 2, "B": 1})

    def test_absent_items(self):
        picker = build([("A", 2)])
        for call in (
            lambda: picker.delete("Z"),
            lambda: picker.weight_of("Z"),
            lambda: picker.update_weight("Z", 4),
        ):
            with self.assertRaises(ValueError):
                call()
        picker.delete("A")
        with self.assertRaises(ValueError):
            picker.delete("A")

    def test_negative_integer_items_are_names_not_positions(self):
        picker = build([(-1, 2), (0, 3), (5, 1)])
        picker.delete(-1)
        self.assert_matches(picker, {0: 3, 5: 1})
        with self.assertRaises(ValueError):
            picker.delete(-1)

    def test_bad_tickets(self):
        picker = build([("A", 2), ("B", 2)])
        for bad in (-1, 4, 5, 1.0, True, None):
            with self.subTest(ticket=bad), self.assertRaises(ValueError):
                picker.owner_of_ticket(bad)

    def test_delete_first_middle_and_last_at_every_size(self):
        for size in range(1, 20):
            for victim in range(size):
                model = {i: i % 4 + 1 for i in range(size)}
                picker = build(model.items())
                picker.delete(victim)
                del model[victim]
                self.assert_matches(picker, model)

    def test_update_weight(self):
        model = {i: 2 for i in range(9)}
        picker = build(model.items())
        for item, weight in ((0, 5), (8, 1), (4, 2), (7, 9)):
            picker.update_weight(item, weight)
            model[item] = weight
            self.assertEqual(picker.weight_of(item), weight)
            self.assert_matches(picker, model)

    def test_huge_weights_stay_exact(self):
        big = 2**80
        picker = build([("big", big), ("one", 1), ("next", big)])
        total = 2 * big + 1
        self.assertEqual(picker.total_weight(), total)
        picker.delete("big")
        self.assertEqual(picker.total_weight(), big + 1)
        # "one" owns a single ticket, which sits at one end of the range.
        ends = [picker.owner_of_ticket(0), picker.owner_of_ticket(big)]
        self.assertEqual(sorted(ends), ["next", "one"])

    def test_random_operations_match_a_dict(self):
        rng = random.Random(20261221)
        for trial in range(60):
            picker, model = WeightedPicker(random.Random(trial)), {}
            for _ in range(80):
                item, weight = rng.randrange(-6, 14), rng.randint(1, 6)
                action = rng.choice(("insert", "insert", "delete", "update", "draw"))
                if action == "draw":
                    count = rng.randint(0, len(model))
                    drawn = picker.pick_distinct(count)
                    self.assertEqual(len(set(drawn)), count)
                    self.assertLessEqual(set(drawn), set(model))
                elif (action == "insert") == (item in model):
                    with self.assertRaises(ValueError):
                        if action == "insert":
                            picker.insert(item, weight)
                        elif action == "delete":
                            picker.delete(item)
                        else:
                            picker.update_weight(item, weight)
                elif action == "insert":
                    picker.insert(item, weight)
                    model[item] = weight
                elif action == "delete":
                    picker.delete(item)
                    del model[item]
                else:
                    picker.update_weight(item, weight)
                    model[item] = weight
                self.assertEqual(len(picker), len(model))
                self.assert_matches(picker, model)

    def test_many_items(self):
        size = 20_000
        picker = build((i, i % 7 + 1) for i in range(size))
        for i in range(0, size, 2):
            picker.delete(i)
        model = {i: i % 7 + 1 for i in range(1, size, 2)}
        self.assert_matches(picker, model)

    def test_pick_frequencies(self):
        draws = 20_000
        for model in ({"A": 1, "B": 1}, {"A": 1, "B": 2, "C": 7}):
            picker = build(model.items(), seed=5)
            counts = Counter(picker.pick() for _ in range(draws))
            total = sum(model.values())
            chances = {item: w / total for item, w in model.items()}
            self.assert_frequencies(counts, chances, draws)
            self.assert_matches(picker, model)

    def test_pick_frequencies_after_delete(self):
        draws = 20_000
        picker = build([("A", 8), ("B", 1), ("C", 3)], seed=6)
        picker.delete("A")
        counts = Counter(picker.pick() for _ in range(draws))
        self.assert_frequencies(counts, {"B": 0.25, "C": 0.75}, draws)

    def test_same_seed_gives_same_picks(self):
        pairs = [(i, i + 1) for i in range(10)]
        first, second = build(pairs, seed=3), build(pairs, seed=3)
        self.assertEqual(
            [first.pick() for _ in range(50)], [second.pick() for _ in range(50)]
        )

    def test_pick_distinct_limits(self):
        picker = build([("A", 1), ("B", 2)])
        for bad in (-1, 3, 1.0, True):
            with self.subTest(count=bad), self.assertRaises(ValueError):
                picker.pick_distinct(bad)
        self.assertEqual(picker.pick_distinct(0), [])
        self.assertEqual(sorted(picker.pick_distinct(2)), ["A", "B"])
        self.assert_matches(picker, {"A": 1, "B": 2})
        self.assertEqual(WeightedPicker().pick_distinct(0), [])

    def test_pick_distinct_frequencies(self):
        draws = 20_000
        model = {"A": 1, "B": 2, "C": 5}
        picker = build(model.items(), seed=8)
        counts = Counter(tuple(picker.pick_distinct(2)) for _ in range(draws))
        chances = {
            (a, b): model[a] / 8 * model[b] / (8 - model[a])
            for a in model
            for b in model
            if a != b
        }
        self.assert_frequencies(counts, chances, draws)

    def test_failed_draw_puts_the_items_back(self):
        class FailingRandom(random.Random):
            calls = 0

            def fail_later(self):
                self.calls += 1
                if self.calls > 40:
                    raise ValueError("no more randomness")

            def random(self):
                self.fail_later()
                return super().random()

            def getrandbits(self, k):
                self.fail_later()
                return super().getrandbits(k)

        model = {i: i % 5 + 1 for i in range(100)}
        picker = WeightedPicker(FailingRandom(1))
        for item, weight in model.items():
            picker.insert(item, weight)
        with self.assertRaises(ValueError):
            picker.pick_distinct(100)
        self.assertEqual(len(picker), 100)
        self.assert_matches(picker, model)

    def test_equal_values_are_one_item(self):
        picker = build([(1, 4)])
        with self.assertRaises(ValueError):
            picker.insert(1.0, 2)
        self.assertIn(1.0, picker)
        picker.delete(1.0)
        self.assertEqual(len(picker), 0)

    def test_none_is_an_ordinary_item(self):
        picker = build([(None, 2), ("A", 1)])
        self.assert_matches(picker, {None: 2, "A": 1})
        picker.delete(None)
        self.assert_matches(picker, {"A": 1})

    def test_memory_follows_the_live_items(self):
        picker = build([("A", 1), ("B", 2)])
        tracemalloc.start()
        try:
            before = tracemalloc.get_traced_memory()[0]
            for i in range(20_000):
                picker.insert(i, 3)
                picker.delete(i)
            grown = tracemalloc.get_traced_memory()[0] - before
        finally:
            tracemalloc.stop()
        self.assertLess(grown, 50_000)
        self.assert_matches(picker, {"A": 1, "B": 2})


class FixedWeightPickerTests(CheckMixin, unittest.TestCase):
    def test_bad_input(self):
        for pairs in ([], [("A", 0)], [("A", -2)], [("A", 1.5)], [("A", True)],
                      [("A", 1), ("A", 2)]):
            with self.subTest(pairs=pairs), self.assertRaises(ValueError):
                FixedWeightPicker(pairs)

    def test_bad_tickets(self):
        picker = FixedWeightPicker([("A", 2)])
        for bad in (-1, 2, 0.5, True):
            with self.subTest(ticket=bad), self.assertRaises(ValueError):
                picker.owner_of_ticket(bad)

    def test_random_sets(self):
        rng = random.Random(77)
        for _ in range(200):
            model = {i: rng.randint(1, 9) for i in range(rng.randint(1, 20))}
            self.assert_matches(FixedWeightPicker(iter(model.items())), model)

    def test_pick_frequencies(self):
        draws = 20_000
        picker = FixedWeightPicker([("A", 1), ("B", 2), ("C", 7)], random.Random(4))
        counts = Counter(picker.pick() for _ in range(draws))
        self.assert_frequencies(counts, {"A": 0.1, "B": 0.2, "C": 0.7}, draws)


class ScriptedRandom:
    """Replays chosen outcomes, and records the size of every draw."""

    def __init__(self, script):
        self.script = list(script)
        self.sizes = []

    def randrange(self, start, stop=None):
        low, high = (0, start) if stop is None else (start, stop)
        step = len(self.sizes)
        self.sizes.append(high - low)
        if step == len(self.script):
            self.script.append(0)
        return low + self.script[step]

    def randint(self, low, high):
        return self.randrange(low, high + 1)


def exact_stream_chances(arrivals):
    """Try every possible draw and add up the exact chance of each answer."""
    chances, script = Counter(), []
    while True:
        rng = ScriptedRandom(script)
        sampler = TickerStreamSampler(rng)
        for symbol, weight in arrivals:
            sampler.add(symbol, weight)
        chance = Fraction(1)
        for size in rng.sizes:
            chance /= size
        chances[sampler.current()] += chance
        # Advance to the next script, like an odometer.
        script = rng.script
        while script and script[-1] == rng.sizes[len(script) - 1] - 1:
            script.pop()
        if not script:
            return dict(chances)
        script[-1] += 1


class SourceNameTests(CheckMixin, unittest.TestCase):
    def test_remove_is_delete(self):
        picker = build([("A", 1), ("B", 3), ("C", 6)])
        picker.remove("B")
        self.assert_matches(picker, {"A": 1, "C": 6})
        with self.assertRaises(ValueError):
            picker.remove("B")
        self.assert_matches(picker, {"A": 1, "C": 6})

    def test_sample_reads_the_current_total(self):
        draws = 20_000
        picker = build([("A", 1), ("B", 1)], seed=11)
        picker.sample()
        picker.insert("C", 6)
        counts = Counter(picker.sample() for _ in range(draws))
        self.assert_frequencies(counts, {"A": 0.125, "B": 0.125, "C": 0.75}, draws)
        picker.remove("C")
        counts = Counter(picker.sample() for _ in range(draws))
        self.assert_frequencies(counts, {"A": 0.5, "B": 0.5}, draws)

    def test_sample_on_an_empty_set(self):
        with self.assertRaises(ValueError):
            WeightedPicker().sample()


class TickerPortfolioTests(CheckMixin, unittest.TestCase):
    def assert_holds(self, portfolio, model):
        self.assertEqual(len(portfolio), len(model))
        owners = [portfolio.owner_of_number(n) for n in range(len(model))]
        self.assertEqual(sorted(owners), sorted(model))
        for ticker in model:
            self.assertIn(ticker, portfolio)
        for bad in (-1, len(model), 0.0, True):
            with self.assertRaises(ValueError):
                portfolio.owner_of_number(bad)

    def test_example_5_portfolio(self):
        portfolio = TickerPortfolio(random.Random(0))
        self.assertTrue(portfolio.add("AAA"))
        self.assertTrue(portfolio.add("BBB"))
        self.assertTrue(portfolio.add("CCC"))
        self.assertFalse(portfolio.add("AAA"))
        self.assert_holds(portfolio, {"AAA", "BBB", "CCC"})
        self.assertTrue(portfolio.remove("AAA"))
        self.assertFalse(portfolio.remove("AAA"))
        self.assertNotIn("AAA", portfolio)
        self.assert_holds(portfolio, {"BBB", "CCC"})

    def test_empty_and_bad_tickers(self):
        portfolio = TickerPortfolio()
        with self.assertRaises(ValueError):
            portfolio.random_ticker()
        for bad in ("", None, 3, b"A", ["A"]):
            with self.subTest(ticker=bad):
                self.assertNotIn(bad, portfolio)
                with self.assertRaises(ValueError):
                    portfolio.add(bad)
                with self.assertRaises(ValueError):
                    portfolio.remove(bad)
        self.assert_holds(portfolio, set())

    def test_random_operations_match_a_set(self):
        rng = random.Random(31)
        names = ["T%d" % i for i in range(9)]
        for _ in range(100):
            portfolio, model = TickerPortfolio(random.Random(1)), set()
            for _ in range(60):
                ticker = rng.choice(names)
                if rng.random() < 0.55:
                    self.assertEqual(portfolio.add(ticker), ticker not in model)
                    model.add(ticker)
                else:
                    self.assertEqual(portfolio.remove(ticker), ticker in model)
                    model.discard(ticker)
                self.assert_holds(portfolio, model)

    def test_frequencies(self):
        draws = 20_000
        portfolio = TickerPortfolio(random.Random(12))
        for ticker in ("A", "B", "C", "D"):
            portfolio.add(ticker)
        portfolio.remove("B")
        counts = Counter(portfolio.random_ticker() for _ in range(draws))
        self.assert_frequencies(counts, dict.fromkeys("ACD", 1 / 3), draws)


class TickerStreamSamplerTests(unittest.TestCase):
    def test_example_6_weighted_stream(self):
        self.assertEqual(
            exact_stream_chances([("AAA", 2), ("BBB", 1), ("CCC", 3)]),
            {"AAA": Fraction(1, 3), "BBB": Fraction(1, 6), "CCC": Fraction(1, 2)},
        )

    def test_default_weight_is_one(self):
        rng = ScriptedRandom([])
        sampler = TickerStreamSampler(rng)
        for symbol in "ABA":
            sampler.add(symbol)
        self.assertEqual(sampler.total_weight(), 3)

    def test_random_streams_have_exact_chances(self):
        rng = random.Random(41)
        for _ in range(40):
            arrivals = [
                (rng.choice("ABCD"), rng.randint(1, 3))
                for _ in range(rng.randint(1, 4))
            ]
            total = sum(weight for _, weight in arrivals)
            expected = Counter()
            for symbol, weight in arrivals:
                expected[symbol] += Fraction(weight, total)
            self.assertEqual(exact_stream_chances(arrivals), dict(expected))

    def test_empty_bad_weights_and_none(self):
        sampler = TickerStreamSampler(random.Random(2))
        with self.assertRaises(ValueError):
            sampler.current()
        for bad in (0, -1, 1.5, True, None):
            with self.subTest(weight=bad), self.assertRaises(ValueError):
                sampler.add("A", bad)
        self.assertEqual(sampler.total_weight(), 0)
        with self.assertRaises(ValueError):
            sampler.current()
        sampler.add(None)
        self.assertIsNone(sampler.current())
        self.assertEqual(sampler.current(), sampler.current())

    def test_huge_weight(self):
        sampler = TickerStreamSampler(random.Random(3))
        sampler.add("A", 2**1100)
        self.assertEqual(sampler.current(), "A")
        self.assertEqual(sampler.total_weight(), 2**1100)


class AdversarialTests(CheckMixin, unittest.TestCase):
    def test_non_ascii_digit_strings_are_not_numbers(self):
        picker = build([("A", 2)])
        for digit in ("\u0661", "\uff11", "\u00b2"):
            with self.subTest(digit=ascii(digit)):
                for call in (
                    lambda: picker.insert("N", digit),
                    lambda: picker.update_weight("A", digit),
                    lambda: picker.owner_of_ticket(digit),
                    lambda: picker.pick_distinct(digit),
                ):
                    with self.assertRaises(ValueError):
                        call()
        self.assert_matches(picker, {"A": 2})

    def test_last_slot_update_remove_and_reuse(self):
        model = {i: 1 for i in range(8)}
        picker = build(model.items())
        picker.update_weight(7, 50)
        picker.remove(7)
        del model[7]
        self.assert_matches(picker, model)
        picker.insert("new", 3)
        model["new"] = 3
        self.assert_matches(picker, model)

    def test_random_ticker_draws_exactly_over_the_present_tickers(self):
        owners = []
        for number in range(3):
            rng = ScriptedRandom([number])
            portfolio = TickerPortfolio(rng)
            for ticker in ("\u0661", "1", "B", "C"):
                portfolio.add(ticker)
            portfolio.remove("B")
            owners.append(portfolio.random_ticker())
            self.assertEqual(rng.sizes, [3])
        self.assertEqual(sorted(owners), sorted(["\u0661", "1", "C"]))


if __name__ == "__main__":
    unittest.main()
