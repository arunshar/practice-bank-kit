"""Tests for c021. They import only from the module `solution`."""

import decimal
import random
import unittest
from decimal import Decimal
from fractions import Fraction

from solution import (
    BUY,
    BY_NOTIONAL,
    BY_PRICE,
    BY_QUANTITY,
    SELL,
    OrderTotal,
    TopTrades,
    TopTradeTracker,
    Trade,
    combine_top_trades,
    parse_fills,
    parse_trade,
    parse_trades,
    top_orders,
    top_trades,
)

EXAMPLE_1 = """\
b1 1000 AAPL BUY 100 175.25
s1 1001 AAPL SELL 200 175.20
b2 1002 MSFT BUY 50 400.00
b3 1003 XYZ BUY 9000 1.10
s2 1004 MSFT SELL 10 401.50
"""

EXAMPLE_2 = """\
b9 2000 AAA BUY 10 30.00
b2 2000 BBB BUY 20 15.0
b1 2001 CCC BUY 30 10
b4 1999 DDD BUY 300 1.00
"""

EXAMPLE_3 = """\
o1 10 AAPL BUY 100 10.10
o2 11 AAPL BUY 150 10.00
o1 12 AAPL BUY 100 10.20
o3 13 AAPL SELL 5 10.15
"""


def make(trade_id, amount, side=BUY, timestamp=0, quantity=1):
    return Trade(trade_id, timestamp, "X", side, quantity, Decimal(amount))


def ids(trades):
    return [t.trade_id for t in trades]


def exact_amount(trade, rank_by):
    """The ranking amount as a Fraction, computed without Decimal arithmetic."""
    if rank_by == BY_QUANTITY:
        return Fraction(trade.quantity)
    if rank_by == BY_PRICE:
        return Fraction(trade.price)
    return Fraction(trade.price) * trade.quantity


def brute_top(trades, k, rank_by=BY_NOTIONAL):
    """Repeatedly pick the best remaining trade by comparing pairs."""

    def better(a, b):
        amount_a, amount_b = exact_amount(a, rank_by), exact_amount(b, rank_by)
        if amount_a != amount_b:
            return amount_a > amount_b
        if a.timestamp != b.timestamp:
            return a.timestamp < b.timestamp
        return a.trade_id < b.trade_id

    answer = []
    for side in (BUY, SELL):
        left = [t for t in trades if t.side == side]
        chosen = []
        while left and len(chosen) < k:
            best = left[0]
            for t in left[1:]:
                if better(t, best):
                    best = t
            left.remove(best)
            chosen.append(best)
        answer.append(ids(chosen))
    return answer


def random_trades(rng, n):
    prices = ["0", "0.1", "0.10", "0.2", "0.3", "1", "1.5", "2.00", "3"]
    return [
        Trade(
            f"t{i}", rng.randint(0, 4), rng.choice("AB"),
            rng.choice((BUY, SELL)), rng.randint(1, 6), Decimal(rng.choice(prices)),
        )
        for i in range(n)
    ]


class ExampleTests(unittest.TestCase):
    def test_example_1_two_sides(self):
        result = top_trades(parse_trades(EXAMPLE_1.splitlines()), k=2)
        self.assertEqual(ids(result.buys), ["b2", "b1"])
        self.assertEqual(ids(result.sells), ["s1", "s2"])
        self.assertEqual(
            [t.notional for t in result.buys], [Decimal("20000"), Decimal("17525")]
        )

    def test_example_2_ties(self):
        result = top_trades(parse_trades(EXAMPLE_2.splitlines()), k=3)
        self.assertEqual(ids(result.buys), ["b4", "b2", "b9"])
        self.assertEqual(result.sells, [])

    def test_example_3_partial_fills(self):
        fills = parse_fills(EXAMPLE_3.splitlines())
        result = top_orders(fills, k=1)
        self.assertEqual(
            result.buys,
            [OrderTotal("o1", "AAPL", BUY, 10, 200, Decimal("2030"))],
        )
        self.assertEqual([o.order_id for o in result.sells], ["o3"])


class TopTradesTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(top_trades([]), TopTrades([], []))

    def test_default_k_is_ten(self):
        trades = [make(f"b{i}", i) for i in range(1, 12)]
        trades += [make(f"s{i}", i, SELL) for i in range(1, 11)]
        result = top_trades(trades)
        self.assertEqual(ids(result.buys), [f"b{i}" for i in range(11, 1, -1)])
        self.assertEqual(ids(result.sells), [f"s{i}" for i in range(10, 0, -1)])

    def test_long_tie_keeps_the_ten_earliest_when_they_arrive_last(self):
        # 2.50, 2.5 and 2.500 are one price, so only the time may decide.
        prices = ["2.50", "2.5", "2.500"]
        trades = [make(f"t{i}", prices[i % 3], timestamp=i) for i in range(30, 0, -1)]
        self.assertEqual(ids(top_trades(trades).buys), [f"t{i}" for i in range(1, 11)])

    def test_sides_do_not_compete_for_places(self):
        trades = [make(f"b{i}", 1000 + i) for i in range(5)] + [make("s", 0, SELL)]
        result = top_trades(trades, k=2)
        self.assertEqual((ids(result.buys), ids(result.sells)), (["b4", "b3"], ["s"]))

    def test_amount_that_would_need_rounding_raises(self):
        long_price = "3" * 1001
        with self.assertRaises(decimal.Inexact):
            top_trades([make("a", long_price, quantity=7)])

    def test_fewer_than_k(self):
        result = top_trades([make("a", 1), make("b", 2)], k=5)
        self.assertEqual(ids(result.buys), ["b", "a"])

    def test_k_zero_and_invalid_k(self):
        self.assertEqual(top_trades([make("a", 1)], k=0), TopTrades([], []))
        for bad in (-1, 1.0, "3", None, True):
            with self.subTest(k=bad), self.assertRaises(ValueError):
                top_trades([], k=bad)

    def test_other_ranking_amounts(self):
        trades = [
            make("wide", "1", quantity=50),
            make("high", "40", quantity=1),
            make("big", "30", quantity=2),
        ]
        self.assertEqual(ids(top_trades(trades, 1).buys), ["big"])
        self.assertEqual(ids(top_trades(trades, 1, BY_QUANTITY).buys), ["wide"])
        self.assertEqual(ids(top_trades(trades, 1, BY_PRICE).buys), ["high"])

    def test_invalid_ranking(self):
        with self.assertRaises(ValueError):
            top_trades([], 1, "size")

    def test_tie_at_the_cut_prefers_earlier_time_in_any_input_order(self):
        early, late = make("z", 5, timestamp=1), make("a", 5, timestamp=2)
        for trades in ([early, late], [late, early]):
            self.assertEqual(ids(top_trades(trades, 1).buys), ["z"])

    def test_tie_on_time_prefers_smaller_id_as_text(self):
        for order in (["t2", "t10"], ["t10", "t2"]):
            trades = [make(i, 5) for i in order]
            self.assertEqual(ids(top_trades(trades, 1).buys), ["t10"])

    def test_decimal_amounts_that_floats_get_wrong(self):
        # 3 * 0.1 is greater than 1 * 0.3 in floats, but the values are equal.
        tenth = make("later", "0.1", quantity=3, timestamp=2)
        third = make("earlier", "0.3", quantity=1, timestamp=1)
        self.assertEqual(ids(top_trades([tenth, third], 1).buys), ["earlier"])

    def test_more_than_28_digits_stay_exact(self):
        low = make("low", "1234567890123456789012345.00001", quantity=7, timestamp=1)
        high = make("high", "1234567890123456789012345.00002", quantity=7, timestamp=2)
        self.assertEqual(high.notional, Decimal("8641975230864197523086415.00014"))
        self.assertEqual(ids(top_trades([low, high], 1).buys), ["high"])
        self.assertEqual(ids(top_trades([low, high], 1, BY_PRICE).buys), ["high"])

    def test_result_ignores_the_callers_decimal_precision(self):
        with decimal.localcontext() as context:
            context.prec = 3
            low = make("low", "1000.1", timestamp=1)
            high = make("high", "1000.2", timestamp=2)
            self.assertEqual(ids(top_trades([low, high], 1).buys), ["high"])

    def test_zero_price_is_ranked_last(self):
        result = top_trades([make("free", "0"), make("cent", "0.01")])
        self.assertEqual(ids(result.buys), ["cent", "free"])

    def test_accepts_a_generator(self):
        result = top_trades((make(str(i), i) for i in range(1, 5)), k=1)
        self.assertEqual(ids(result.buys), ["4"])

    def test_random_against_brute_force(self):
        rng = random.Random(21)
        for _ in range(400):
            trades = random_trades(rng, rng.randint(0, 25))
            k = rng.randint(0, 8)
            rank_by = rng.choice((BY_NOTIONAL, BY_QUANTITY, BY_PRICE))
            result = top_trades(trades, k, rank_by)
            self.assertEqual(
                [ids(result.buys), ids(result.sells)], brute_top(trades, k, rank_by)
            )

    def test_large_input(self):
        amounts = list(range(1, 100_001))
        random.Random(5).shuffle(amounts)
        result = top_trades(make(f"t{a}", a) for a in amounts)
        self.assertEqual(ids(result.buys), [f"t{a}" for a in range(100_000, 99_990, -1)])


class StreamTests(unittest.TestCase):
    def test_answer_after_every_trade(self):
        rng = random.Random(8)
        for _ in range(30):
            trades = random_trades(rng, 20)
            tracker = TopTradeTracker(3)
            for count, trade in enumerate(trades, start=1):
                tracker.add(trade)
                now = tracker.top()
                self.assertEqual(
                    [ids(now.buys), ids(now.sells)], brute_top(trades[:count], 3)
                )

    def test_reading_and_changing_the_answer_does_not_affect_the_tracker(self):
        tracker = TopTradeTracker(2)
        tracker.add(make("a", 1))
        tracker.top().buys.clear()
        self.assertEqual(ids(tracker.top().buys), ["a"])

    def test_invalid_arguments(self):
        with self.assertRaises(ValueError):
            TopTradeTracker(-1)
        with self.assertRaises(ValueError):
            TopTradeTracker(1, "size")


class ManyFilesTests(unittest.TestCase):
    def test_equals_one_file(self):
        rng = random.Random(13)
        for _ in range(100):
            trades = random_trades(rng, 40)
            files = [trades[0:9], trades[9:9], trades[9:30], trades[30:]]
            parts = [top_trades(f, 4) for f in files]
            self.assertEqual(combine_top_trades(parts, 4), top_trades(trades, 4))

    def test_no_parts(self):
        self.assertEqual(combine_top_trades([]), TopTrades([], []))

    def test_same_id_in_two_parts(self):
        part = top_trades([make("a", 1)])
        with self.assertRaises(ValueError):
            combine_top_trades([part, part])


class PartialFillTests(unittest.TestCase):
    def test_many_small_fills_add_up_exactly(self):
        fills = [make("many", "0.1", timestamp=5) for _ in range(10)]
        fills.append(make("one", "1", timestamp=6))
        result = top_orders(fills, 2)
        self.assertEqual([o.notional for o in result.buys], [Decimal(1), Decimal(1)])
        self.assertEqual([o.order_id for o in result.buys], ["many", "one"])

    def test_long_totals_are_not_rounded(self):
        fills = [
            make("a", "10000000000000000000000000000"),
            make("a", "0.001"),
            make("b", "10000000000000000000000000000.0005"),
        ]
        self.assertEqual([o.order_id for o in top_orders(fills, 1).buys], ["a"])

    def test_earliest_fill_sets_the_time(self):
        fills = [make("a", 1, timestamp=9), make("b", 2, timestamp=5),
                 make("a", 1, timestamp=4)]
        result = top_orders(fills)
        self.assertEqual([o.order_id for o in result.buys], ["a", "b"])
        self.assertEqual(result.buys[0].first_timestamp, 4)

    def test_fills_that_disagree(self):
        first = Trade("a", 0, "X", BUY, 1, Decimal(1))
        for other in (
            Trade("a", 0, "X", SELL, 1, Decimal(1)),
            Trade("a", 0, "Y", BUY, 1, Decimal(1)),
        ):
            with self.subTest(other=other), self.assertRaises(ValueError):
                top_orders([first, other])

    def test_empty_and_invalid_k(self):
        self.assertEqual(top_orders([]), ([], []))
        with self.assertRaises(ValueError):
            top_orders([], -1)


class ParsingTests(unittest.TestCase):
    def test_fields(self):
        self.assertEqual(
            parse_trade("  t1 5  AAPL\tSELL 007 0.10\n"),
            Trade("t1", 5, "AAPL", SELL, 7, Decimal("0.1")),
        )

    def test_smallest_valid_values(self):
        trade = parse_trade("t 0 A BUY 1 0")
        self.assertEqual((trade.timestamp, trade.quantity, trade.notional), (0, 1, 0))

    def test_bad_lines(self):
        bad = [
            "t1 5 AAPL BUY 1",
            "t1 5 AAPL BUY 1 2 3",
            "t1 -5 AAPL BUY 1 2",
            "t1 5.0 AAPL BUY 1 2",
            "t1 5 AAPL buy 1 2",
            "t1 5 AAPL HOLD 1 2",
            "t1 5 AAPL BUY 0 2",
            "t1 5 AAPL BUY -1 2",
            "t1 5 AAPL BUY 1_0 2",
            "t1 5 AAPL BUY \u0663 2",
            "t1 5 AAPL BUY \u00b2 2",
            "t1 5 AAPL BUY 1 \u0663",
            "t1 5 AAPL BUY 1 -2",
            "t1 5 AAPL BUY 1 +2",
            "t1 5 AAPL BUY 1 1e5",
            "t1 5 AAPL BUY 1 NaN",
            "t1 5 AAPL BUY 1 Infinity",
            "t1 5 AAPL BUY 1 1,000",
            "t1 5 AAPL BUY 1 .5",
            "t1 5 AAPL BUY 1 5.",
            "t1 5 AAPL BUY 1 1.2.3",
        ]
        for line in bad:
            with self.subTest(line=line), self.assertRaises(ValueError):
                parse_trade(line)

    def test_blank_lines_and_input_order(self):
        trades = parse_trades(["", "b 1 A BUY 1 1", "   ", "a 0 A BUY 1 9"])
        self.assertEqual(ids(trades), ["b", "a"])

    def test_error_names_the_line(self):
        for lines in (
            ["a 1 A BUY 1 1", "", "broken"],
            ["a 1 A BUY 1 1", "", "a 2 A SELL 1 1"],
        ):
            with self.subTest(lines=lines):
                with self.assertRaisesRegex(ValueError, "line 3"):
                    parse_trades(lines)

    def test_fills_may_repeat_an_id(self):
        self.assertEqual(ids(parse_fills(EXAMPLE_3.splitlines())), ["o1", "o2", "o1", "o3"])
        with self.assertRaisesRegex(ValueError, "line 2"):
            parse_fills(["a 1 A BUY 1 1", "broken"])

    def test_trade_built_directly_is_checked(self):
        good = ("t", 0, "X", BUY, 1, Decimal(1))
        Trade(*good)
        for index, value in [
            (0, ""), (0, 7), (1, -1), (1, 1.5), (1, True), (2, ""), (3, "buy"),
            (3, None), (4, 0), (4, -1), (4, 1.0), (4, True), (5, 1.5), (5, 1),
            (5, Decimal("-0.01")), (5, Decimal("NaN")), (5, Decimal("Infinity")),
        ]:
            fields = list(good)
            fields[index] = value
            with self.subTest(index=index, value=value), self.assertRaises(ValueError):
                Trade(*fields)


if __name__ == "__main__":
    unittest.main()
