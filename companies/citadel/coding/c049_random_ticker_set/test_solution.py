import itertools
import math
import random
import time
import tracemalloc
import unittest
from collections import Counter
from fractions import Fraction

from solution import LotPortfolio, Portfolio, StreamPicker, WeightedPortfolio

BAD_TICKERS = ["", None, 7, b"AAPL", ["AAPL"]]


class FirstToLast(random.Random):
    """Returns 0, 1, 2 and so on for one range, and starts again when the range changes."""

    def __init__(self):
        super().__init__(0)
        self.width, self.following = None, 0

    def randrange(self, start, stop=None, step=1):
        low, high = (0, start) if stop is None else (start, stop)
        if high - low != self.width:
            self.width, self.following = high - low, 0
        value = low + self.following % self.width
        self.following += 1
        return value


def build(tickers, seed=1):
    portfolio = Portfolio(random.Random(seed))
    for ticker in tickers:
        portfolio.add(ticker)
    return portfolio


class ChanceMixin:
    def assert_chances(self, draw, chances, draws=20000):
        """Check each observed count against its chance within 6 standard deviations."""
        counts = Counter(draw() for _ in range(draws))
        self.assertLessEqual(set(counts), set(chances))
        for item, chance in chances.items():
            spread = math.sqrt(draws * chance * (1 - chance))
            self.assertLessEqual(abs(counts[item] - draws * chance), 6 * spread, item)


class PortfolioExamples(ChanceMixin, unittest.TestCase):
    def test_example_1(self):
        p = Portfolio(random.Random(3))
        self.assertIs(p.add("AAPL"), True)
        self.assertIs(p.add("MSFT"), True)
        self.assertIs(p.add("AAPL"), False)
        self.assertIs(p.remove("NVDA"), False)
        self.assertEqual(len(p), 2)
        self.assert_chances(p.random_ticker, {"AAPL": 1 / 2, "MSFT": 1 / 2})
        self.assertIs(p.remove("AAPL"), True)
        self.assertEqual({p.random_ticker() for _ in range(50)}, {"MSFT"})
        self.assertEqual(len(p), 1)

    def test_example_2(self):
        p = build(["TSLA"])
        self.assertIs(p.remove("TSLA"), True)
        self.assertEqual(len(p), 0)
        self.assertNotIn("TSLA", p)
        with self.assertRaises(ValueError):
            p.random_ticker()
        self.assertIs(p.add("TSLA"), True)
        self.assertEqual(p.random_ticker(), "TSLA")

    def test_example_3_remove_from_the_middle(self):
        p = build("ABCD")
        self.assertIs(p.remove("B"), True)
        self.assert_chances(p.random_ticker, {"A": 1 / 3, "C": 1 / 3, "D": 1 / 3})

    def test_example_4_remove_the_newest(self):
        p = build("ABC")
        self.assertIs(p.remove("C"), True)
        self.assertNotIn("C", p)
        self.assert_chances(p.random_ticker, {"A": 1 / 2, "B": 1 / 2})
        self.assertIs(p.add("C"), True)
        self.assert_chances(p.random_ticker, {"A": 1 / 3, "B": 1 / 3, "C": 1 / 3})


class PortfolioEdges(ChanceMixin, unittest.TestCase):
    def test_new_portfolio_is_empty(self):
        p = Portfolio()
        self.assertEqual(len(p), 0)
        self.assertIs(p.remove("A"), False)
        with self.assertRaises(ValueError):
            p.random_ticker()

    def test_works_without_a_generator(self):
        p = Portfolio()
        p.add("A")
        self.assertEqual(p.random_ticker(), "A")

    def test_portfolios_do_not_share_state(self):
        first, second = Portfolio(), Portfolio()
        first.add("A")
        self.assertEqual(len(second), 0)
        self.assertNotIn("A", second)

    def test_second_remove_returns_false(self):
        p = build("AB")
        self.assertIs(p.remove("A"), True)
        self.assertIs(p.remove("A"), False)
        self.assertEqual(len(p), 1)

    def test_bad_tickers(self):
        p = build("A")
        for bad in BAD_TICKERS:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    p.add(bad)
                with self.assertRaises(ValueError):
                    p.remove(bad)
                self.assertNotIn(bad, p)
        self.assertEqual(len(p), 1)

    def test_exact_match(self):
        p = build(["AAPL"])
        self.assertNotIn("aapl", p)
        self.assertIs(p.add("aapl"), True)
        self.assertIs(p.add(" AAPL"), True)
        self.assertEqual(len(p), 3)

    def test_same_seed_repeats_the_run(self):
        runs = []
        for _ in range(2):
            p = build([f"T{i}" for i in range(50)], seed=9)
            runs.append([p.random_ticker() for _ in range(30)] + p.sample(10))
        self.assertEqual(runs[0], runs[1])

    def test_draws_are_independent(self):
        p = build("ABC", seed=5)
        pairs = {(a, b): 1 / 9 for a in "ABC" for b in "ABC"}
        self.assert_chances(lambda: (p.random_ticker(), p.random_ticker()), pairs)


class SampleTests(ChanceMixin, unittest.TestCase):
    def test_sizes(self):
        p = build("ABCDE")
        for count in range(6):
            chosen = p.sample(count)
            self.assertEqual(len(chosen), count)
            self.assertEqual(len(set(chosen)), count)
            self.assertLessEqual(set(chosen), set("ABCDE"))
        self.assertEqual(len(p), 5)
        self.assertEqual(Portfolio().sample(0), [])

    def test_result_is_a_separate_list(self):
        p = build("ABC")
        p.sample(3).clear()
        self.assertEqual(sorted(p.sample(3)), ["A", "B", "C"])

    def test_bad_counts(self):
        p = build("ABC")
        for bad in (-1, 4, 1.0, "1", None, True, False):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                p.sample(bad)
        with self.assertRaises(ValueError):
            Portfolio().sample(1)

    def test_every_ordered_pair_has_the_same_chance(self):
        p = build("ABXC", seed=8)
        p.remove("X")
        pairs = {(a, b): 1 / 6 for a in "ABC" for b in "ABC" if a != b}
        self.assert_chances(lambda: tuple(p.sample(2)), pairs)


class LotTests(ChanceMixin, unittest.TestCase):
    def test_example(self):
        p = LotPortfolio(random.Random(2))
        self.assertIs(p.add_lot("A"), True)
        self.assertIs(p.add_lot("A"), False)
        self.assertIs(p.add_lot("B"), True)
        self.assertEqual((p.lots_of("A"), p.lots_of("B"), len(p)), (2, 1, 3))
        self.assert_chances(p.random_ticker, {"A": 2 / 3, "B": 1 / 3})

    def test_remove_one_lot_at_a_time(self):
        p = LotPortfolio(random.Random(4))
        for ticker in "AABA":
            p.add_lot(ticker)
        self.assertIs(p.remove_lot("A"), True)
        self.assertEqual((p.lots_of("A"), len(p)), (2, 3))
        self.assert_chances(p.random_ticker, {"A": 2 / 3, "B": 1 / 3})
        self.assertIs(p.remove_lot("A"), True)
        self.assertIs(p.remove_lot("A"), True)
        self.assertIs(p.remove_lot("A"), False)
        self.assertEqual({p.random_ticker() for _ in range(50)}, {"B"})
        self.assertIs(p.add_lot("A"), True)

    def test_every_removal_order_keeps_exact_contents(self):
        # Remove lots until nothing is left, for each arrangement and order.
        for arrangement in itertools.product("AB", repeat=5):
            for order in set(itertools.permutations(arrangement)):
                p, plain = LotPortfolio(FirstToLast()), list(arrangement)
                for ticker in arrangement:
                    p.add_lot(ticker)
                for ticker in order:
                    self.assertIs(p.remove_lot(ticker), True)
                    plain.remove(ticker)
                    # Drawing every index once shows the exact chances.
                    drawn = [p.random_ticker() for _ in plain]
                    self.assertEqual(sorted(drawn), sorted(plain))

    def test_empty_and_bad_input(self):
        p = LotPortfolio()
        self.assertEqual((len(p), p.lots_of("A")), (0, 0))
        self.assertIs(p.remove_lot("A"), False)
        with self.assertRaises(ValueError):
            p.random_ticker()
        for bad in BAD_TICKERS:
            for call in (p.add_lot, p.remove_lot, p.lots_of):
                with self.subTest(bad=bad, call=call.__name__), self.assertRaises(ValueError):
                    call(bad)


class RandomizedAgainstBruteForce(ChanceMixin, unittest.TestCase):
    NAMES = [f"T{i}" for i in range(9)]

    def test_portfolio_matches_a_plain_list(self):
        rng = random.Random(49)
        for case in range(150):
            p, plain = Portfolio(random.Random(case)), []
            for _ in range(80):
                ticker = rng.choice(self.NAMES)
                if rng.random() < 0.5:
                    self.assertIs(p.add(ticker), ticker not in plain)
                    if ticker not in plain:
                        plain.append(ticker)
                else:
                    self.assertIs(p.remove(ticker), ticker in plain)
                    if ticker in plain:
                        plain.remove(ticker)
                self.assertEqual(len(p), len(plain))
                for name in self.NAMES:
                    self.assertEqual(name in p, name in plain)
                # A full sample shows exactly what a random choice can return.
                self.assertEqual(sorted(p.sample(len(plain))), sorted(plain))
                if plain:
                    self.assertIn(p.random_ticker(), plain)
            if plain and case % 10 == 0:
                chances = {name: 1 / len(plain) for name in plain}
                self.assert_chances(p.random_ticker, chances, draws=4000)

    def test_lots_match_a_plain_list(self):
        rng = random.Random(50)
        for case in range(150):
            p, plain = LotPortfolio(random.Random(case)), []
            for _ in range(80):
                ticker = rng.choice(self.NAMES[:4])
                if rng.random() < 0.55:
                    self.assertIs(p.add_lot(ticker), ticker not in plain)
                    plain.append(ticker)
                else:
                    self.assertIs(p.remove_lot(ticker), ticker in plain)
                    if ticker in plain:
                        plain.remove(ticker)
                self.assertEqual(len(p), len(plain))
                for name in self.NAMES[:4]:
                    self.assertEqual(p.lots_of(name), plain.count(name))
                if plain:
                    self.assertIn(p.random_ticker(), plain)
            if plain and case % 10 == 0:
                chances = {name: plain.count(name) / len(plain) for name in set(plain)}
                self.assert_chances(p.random_ticker, chances, draws=4000)


def ticket_counts(portfolio, rng):
    """Draw once per ticket. FirstToLast then shows the exact share of each ticker."""
    rng.width = None
    return Counter(portfolio.random_ticker() for _ in range(portfolio.total_weight()))


class WeightedTests(ChanceMixin, unittest.TestCase):
    def test_example(self):
        p = WeightedPortfolio(random.Random(6))
        self.assertIs(p.add("A", 1), True)
        self.assertIs(p.add("B", 3), True)
        self.assertEqual((len(p), p.total_weight()), (2, 4))
        self.assert_chances(p.random_ticker, {"A": 1 / 4, "B": 3 / 4})

    def test_repeated_add_keeps_the_old_weight(self):
        p = WeightedPortfolio()
        p.add("A", 2)
        self.assertIs(p.add("A", 9), False)
        self.assertEqual((p.weight_of("A"), p.total_weight(), len(p)), (2, 2, 1))

    def test_set_weight(self):
        rng = FirstToLast()
        p = WeightedPortfolio(rng)
        for ticker, weight in zip("ABC", (5, 1, 2)):
            p.add(ticker, weight)
        self.assertIs(p.set_weight("A", 1), True)
        self.assertIs(p.set_weight("C", 7), True)
        self.assertIs(p.set_weight("Z", 4), False)
        self.assertNotIn("Z", p)
        self.assertEqual(p.total_weight(), 9)
        self.assertEqual(ticket_counts(p, rng), {"A": 1, "B": 1, "C": 7})

    def test_remove_from_the_middle_and_the_end(self):
        rng = FirstToLast()
        p = WeightedPortfolio(rng)
        for ticker, weight in zip("ABCDE", (1, 2, 3, 4, 5)):
            p.add(ticker, weight)
        self.assertIs(p.remove("B"), True)
        self.assertEqual(ticket_counts(p, rng), {"A": 1, "C": 3, "D": 4, "E": 5})
        self.assertIs(p.remove("D"), True)
        self.assertEqual(ticket_counts(p, rng), {"A": 1, "C": 3, "E": 5})
        self.assertIs(p.remove("D"), False)
        self.assertEqual((p.weight_of("D"), p.total_weight()), (0, 9))
        self.assertIs(p.add("D", 2), True)
        self.assertEqual(ticket_counts(p, rng), {"A": 1, "C": 3, "D": 2, "E": 5})

    def test_empty(self):
        p = WeightedPortfolio()
        self.assertEqual((len(p), p.total_weight()), (0, 0))
        self.assertIs(p.remove("A"), False)
        with self.assertRaises(ValueError):
            p.random_ticker()
        p.add("A", 4)
        self.assertEqual(p.random_ticker(), "A")
        p.remove("A")
        self.assertEqual(p.total_weight(), 0)
        with self.assertRaises(ValueError):
            p.random_ticker()

    def test_huge_weights(self):
        p = WeightedPortfolio(random.Random(1))
        p.add("A", 10**30)
        p.add("B", 3 * 10**30)
        self.assertEqual(p.total_weight(), 4 * 10**30)
        self.assert_chances(p.random_ticker, {"A": 1 / 4, "B": 3 / 4})

    def test_bad_input(self):
        p = WeightedPortfolio()
        p.add("A", 2)
        for bad in BAD_TICKERS:
            with self.subTest(bad=bad):
                self.assertNotIn(bad, p)
                for call in (lambda: p.add(bad, 1), lambda: p.set_weight(bad, 1),
                             lambda: p.remove(bad), lambda: p.weight_of(bad)):
                    with self.assertRaises(ValueError):
                        call()
        for bad in (0, -1, 1.5, 2.0, "3", None, True, False):
            for ticker in ("A", "new"):
                with self.subTest(weight=bad, ticker=ticker):
                    with self.assertRaises(ValueError):
                        p.add(ticker, bad)
                    with self.assertRaises(ValueError):
                        p.set_weight(ticker, bad)
        self.assertEqual((len(p), p.total_weight()), (1, 2))

    def test_matches_a_plain_dictionary(self):
        rng = random.Random(51)
        names = [f"T{i}" for i in range(12)]
        for _ in range(120):
            tickets = FirstToLast()
            p, plain = WeightedPortfolio(tickets), {}
            for _ in range(80):
                ticker, weight, kind = rng.choice(names), rng.randint(1, 6), rng.random()
                if kind < 0.45:
                    self.assertIs(p.add(ticker, weight), ticker not in plain)
                    plain.setdefault(ticker, weight)
                elif kind < 0.65:
                    self.assertIs(p.set_weight(ticker, weight), ticker in plain)
                    if ticker in plain:
                        plain[ticker] = weight
                else:
                    self.assertIs(p.remove(ticker), plain.pop(ticker, None) is not None)
                self.assertEqual((len(p), p.total_weight()), (len(plain), sum(plain.values())))
                self.assertEqual({n: p.weight_of(n) for n in plain}, plain)
                self.assertEqual(ticket_counts(p, tickets), plain)


def exact_chances(arrivals):
    """Follow every random outcome of a StreamPicker and add up the chance of each answer."""

    class Scripted(random.Random):
        def __init__(self, script):
            super().__init__(0)
            self.script, self.widths = script, []

        def randrange(self, start, stop=None, step=1):
            low, high = (0, start) if stop is None else (start, stop)
            index = len(self.widths)
            self.widths.append(high - low)
            return low + (self.script[index] if index < len(self.script) else 0)

    totals, todo = Counter(), [[]]
    while todo:
        script = todo.pop()
        rng = Scripted(script)
        picker = StreamPicker(rng)
        for ticker in arrivals:
            picker.add(ticker)
        # Branch on each choice that was taken by default in this run.
        for index in range(len(script), len(rng.widths)):
            for value in range(1, rng.widths[index]):
                todo.append(script + [0] * (index - len(script)) + [value])
        totals[picker.current()] += Fraction(1, math.prod(rng.widths))
    return totals


class StreamTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(exact_chances("ABA"), {"A": Fraction(2, 3), "B": Fraction(1, 3)})

    def test_every_short_stream_exactly(self):
        for length in range(1, 6):
            for arrivals in itertools.product("ABC", repeat=length):
                plain = {t: Fraction(c, length) for t, c in Counter(arrivals).items()}
                self.assertEqual(exact_chances(arrivals), plain, arrivals)

    def test_count_and_stable_choice(self):
        p = StreamPicker(random.Random(2))
        self.assertEqual(p.seen, 0)
        with self.assertRaises(ValueError):
            p.current()
        for i in range(20):
            p.add(f"T{i}")
            self.assertEqual(p.seen, i + 1)
            self.assertEqual(len({p.current() for _ in range(10)}), 1)

    def test_bad_tickers_are_not_counted(self):
        p = StreamPicker()
        p.add("A")
        for bad in BAD_TICKERS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                p.add(bad)
        self.assertEqual((p.seen, p.current()), (1, "A"))

    def test_does_not_keep_the_stream(self):
        p = StreamPicker(random.Random(3))
        tracemalloc.start()
        try:
            before = tracemalloc.get_traced_memory()[0]
            for i in range(30000):
                p.add("x" * 100 + str(i))
            grown = tracemalloc.get_traced_memory()[0] - before
        finally:
            tracemalloc.stop()
        self.assertLess(grown, 500_000)


class AdversarialTests(unittest.TestCase):
    def test_look_alike_symbols_stay_different(self):
        # Fullwidth and Arabic-Indic digits, and two spellings of an accented letter.
        names = ["1", "\uff11", "\u0661", "\u00e9", "e\u0301", " ", "0"]
        p, w = Portfolio(), WeightedPortfolio()
        for name in names:
            self.assertIs(p.add(name), True)
            self.assertIs(w.add(name, 1), True)
        self.assertEqual((len(p), len(w), w.total_weight()), (7, 7, 7))
        self.assertEqual(sorted(p.sample(7)), sorted(names))

    def test_weighted_sizes_around_powers_of_two(self):
        # Every ticket at each size up to 40, while growing and while shrinking.
        rng = FirstToLast()
        p, plain = WeightedPortfolio(rng), {}
        for i in range(40):
            p.add(f"T{i}", 1 + i % 3)
            plain[f"T{i}"] = 1 + i % 3
            self.assertEqual(ticket_counts(p, rng), plain)
        while plain:
            for ticker in (list(plain)[-1], next(iter(plain))):
                if ticker in plain:
                    self.assertIs(p.remove(ticker), True)
                    del plain[ticker]
                    if plain:
                        self.assertEqual(ticket_counts(p, rng), plain)
        self.assertEqual((len(p), p.total_weight()), (0, 0))


class SpeedTests(unittest.TestCase):
    LIMIT_SECONDS = 4.0

    def run_mixed_calls(self, portfolio, add, remove):
        """Mix 50000 rounds of calls at size 100000, and stop early when too slow."""
        start = time.perf_counter()
        size = 100000
        for i in range(size):
            add(f"T{i}")
        for i in range(size // 2):
            self.assertTrue(remove(f"T{i}"))
            self.assertTrue(add(f"N{i}"))
            portfolio.random_ticker()
            if i % 100 == 0 and time.perf_counter() - start > self.LIMIT_SECONDS:
                self.fail("the calls are too slow at 100000 tickers")
        self.assertEqual(len(portfolio), size)

    def test_portfolio_speed(self):
        p = Portfolio(random.Random(0))
        self.run_mixed_calls(p, p.add, p.remove)

    def test_weighted_speed(self):
        p = WeightedPortfolio(random.Random(0))
        self.run_mixed_calls(p, lambda ticker: p.add(ticker, 3), p.remove)
        start = time.perf_counter()
        for i in range(20000):
            self.assertTrue(p.set_weight(f"N{i}", 1 + i % 7))
            p.random_ticker()
            if i % 100 == 0 and time.perf_counter() - start > self.LIMIT_SECONDS:
                self.fail("weight changes are too slow")

    def test_lot_speed(self):
        p = LotPortfolio(random.Random(0))
        self.run_mixed_calls(p, p.add_lot, p.remove_lot)

    def test_lot_speed_after_a_ticker_shrinks(self):
        # A ticker that once had many lots must not stay slow when few are left.
        p = LotPortfolio(random.Random(0))
        for _ in range(100000):
            p.add_lot("A")
        for _ in range(99998):
            p.remove_lot("A")
        start = time.perf_counter()
        for i in range(100000):
            self.assertTrue(p.remove_lot("A"))
            self.assertFalse(p.add_lot("A"))
            if i % 100 == 0 and time.perf_counter() - start > self.LIMIT_SECONDS:
                self.fail("the calls are slow after a ticker lost most of its lots")
        self.assertEqual(p.lots_of("A"), 2)

    def test_lot_speed_with_one_heavy_ticker(self):
        p = LotPortfolio(random.Random(0))
        start = time.perf_counter()
        for _ in range(100000):
            p.add_lot("A")
        for i in range(100000):
            self.assertTrue(p.remove_lot("A"))
            if i % 100 == 0 and time.perf_counter() - start > self.LIMIT_SECONDS:
                self.fail("removing lots of one ticker is too slow")
        self.assertEqual(len(p), 0)


if __name__ == "__main__":
    unittest.main()
