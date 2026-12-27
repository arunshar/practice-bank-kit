"""Tests for c020: find trades with no matching counterpart."""
import random
import time
import tracemalloc
import unittest

from solution import (StreamingReconciler, Trade, normalize_price, parse_trades, reconcile_text,
                      unfilled_quantities, unmatched_trade_ids)

SOURCE_TEXT = """5 1000
t1 1000000 AAPL BUY 100 175.25
t2 1000500 AAPL SELL 100 175.25
t3 2000000 MSFT BUY 50 400.00
t4 2002000 MSFT SELL 50 400.00
t5 3000000 AAPL BUY 10 176.00
"""


def rec(trade_id, timestamp, side, quantity=1, price="10", symbol="X"):
    return Trade(trade_id, timestamp, symbol, side, quantity, price)


def matchings(buys, sells, tolerance):
    """Yield every set of (buy position, sell position) pairs that the time rule allows."""
    if not buys:
        yield []
        return
    (position, timestamp), rest = buys[0], buys[1:]
    yield from matchings(rest, sells, tolerance)
    for k, (other, other_time) in enumerate(sells):
        if abs(timestamp - other_time) <= tolerance:
            for tail in matchings(rest, sells[:k] + sells[k + 1:], tolerance):
                yield [(position, other)] + tail


def brute_unmatched_positions(rows, tolerance):
    """rows: (key, timestamp, side). Try every matching, take the most pairs, older rows first."""
    left_out = set()
    for key in {row[0] for row in rows}:
        sides = []
        for side in ("BUY", "SELL"):
            members = [(p, r[1]) for p, r in enumerate(rows) if r[0] == key and r[2] == side]
            sides.append(sorted(members, key=lambda m: (m[1], m[0])))
        buys, sells = sides
        everything = list(matchings(buys, sells, tolerance))
        most = max(len(m) for m in everything)
        flags = []
        for m in everything:
            if len(m) == most:
                used_buys, used_sells = {b for b, _ in m}, {s for _, s in m}
                flags.append((tuple(p in used_buys for p, _ in buys),
                              tuple(p in used_sells for p, _ in sells)))
        best = (max(f[0] for f in flags), max(f[1] for f in flags))
        assert best in flags, "both sides can put their older rows first in one matching"
        for members, kept in zip(sides, best):
            left_out.update(p for (p, _), keep in zip(members, kept) if not keep)
    return left_out


class TestExamples(unittest.TestCase):
    def test_source_example_text(self):
        self.assertEqual(reconcile_text(SOURCE_TEXT), "t3 t4 t5")

    def test_source_example_records(self):
        trades = [
            Trade("t1", 1000000, "AAPL", "BUY", 100, "175.25"),
            Trade("t2", 1000500, "AAPL", "SELL", 100, "175.25"),
            Trade("t3", 2000000, "MSFT", "BUY", 50, "400.00"),
            Trade("t4", 2002000, "MSFT", "SELL", 50, "400.00"),
            Trade("t5", 3000000, "AAPL", "BUY", 10, "176.00"),
        ]
        self.assertEqual(unmatched_trade_ids(trades, 1000), ["t3", "t4", "t5"])
        self.assertEqual(parse_trades(SOURCE_TEXT), (trades, 1000))

    def test_example_2_choice_of_buy(self):
        text = "3 5\na 0 X BUY 1 10\nb 4 X BUY 1 10.0\nc 5 X SELL 1 10.00\n"
        self.assertEqual(reconcile_text(text), "b")

    def test_example_3_everything_matches(self):
        text = "4 6\na 6 X BUY 7 0.5\nb 0 X BUY 7 0.50\nc 12 X SELL 7 00.5\nd 5 X SELL 7 0.500\n"
        self.assertEqual(reconcile_text(text), "")

    def test_example_4_partial_fills(self):
        trades = [rec("a", 0, "BUY", 100), rec("b", 2, "SELL", 60), rec("c", 3, "SELL", 30),
                  rec("d", 20, "SELL", 10)]
        self.assertEqual(unfilled_quantities(trades, 5), [("a", 10), ("d", 10)])

    def test_example_5_stream(self):
        stream = StreamingReconciler(5)
        self.assertEqual(stream.add(rec("a", 0, "BUY")), [])
        self.assertEqual(stream.add(rec("b", 4, "BUY")), [])
        self.assertEqual(stream.add(rec("c", 5, "SELL")), [])
        self.assertEqual(stream.add(rec("d", 9, "BUY", symbol="Y")), [])
        self.assertEqual(stream.add(rec("e", 10, "BUY", symbol="Z")), ["b"])
        self.assertEqual(stream.finish(), ["d", "e"])


class TestMatchingRules(unittest.TestCase):
    def test_empty_and_single(self):
        self.assertEqual(unmatched_trade_ids([], 0), [])
        self.assertEqual(unmatched_trade_ids([rec("a", 0, "SELL")], 10**12), ["a"])

    def test_gap_equal_to_tolerance_matches_and_one_more_does_not(self):
        for first, second in (("BUY", "SELL"), ("SELL", "BUY")):
            trades = [rec("a", 100, first), rec("b", 110, second)]
            self.assertEqual(unmatched_trade_ids(trades, 10), [])
            self.assertEqual(unmatched_trade_ids(trades, 9), ["a", "b"])

    def test_zero_tolerance_needs_equal_timestamps(self):
        self.assertEqual(unmatched_trade_ids([rec("a", 7, "BUY"), rec("b", 7, "SELL")], 0), [])
        self.assertEqual(unmatched_trade_ids([rec("a", 7, "BUY"), rec("b", 8, "SELL")], 0),
                         ["a", "b"])

    def test_same_side_never_matches(self):
        self.assertEqual(unmatched_trade_ids([rec("a", 1, "BUY"), rec("b", 1, "BUY")], 5),
                         ["a", "b"])

    def test_each_field_of_the_key_matters(self):
        buy = Trade("a", 1, "X", "BUY", 5, "10")
        for sell in (Trade("b", 1, "x", "SELL", 5, "10"), Trade("b", 1, "X", "SELL", 6, "10"),
                     Trade("b", 1, "X", "SELL", 5, "10.01")):
            self.assertEqual(unmatched_trade_ids([buy, sell], 5), ["a", "b"])

    def test_equal_timestamps_keep_the_earlier_row(self):
        trades = [rec("z", 3, "BUY"), rec("a", 3, "BUY"), rec("s", 3, "SELL")]
        self.assertEqual(unmatched_trade_ids(trades, 0), ["a"])

    def test_older_record_wins_even_when_it_comes_later_in_the_input(self):
        trades = [rec("late", 4, "BUY"), rec("early", 0, "BUY"), rec("s", 4, "SELL")]
        self.assertEqual(unmatched_trade_ids(trades, 4), ["late"])

    def test_output_is_in_input_order(self):
        trades = [rec("c", 900, "SELL"), rec("a", 500, "BUY", symbol="Y"), rec("b", 1, "BUY")]
        self.assertEqual(unmatched_trade_ids(trades, 3), ["c", "a", "b"])

    def test_nearest_partner_choice_would_lose_a_pair(self):
        trades = [rec("b1", 0, "BUY"), rec("b2", 6, "BUY"), rec("s1", 5, "SELL"),
                  rec("s2", 12, "SELL")]
        self.assertEqual(unmatched_trade_ids(trades, 6), [])

    def test_chain_where_every_gap_equals_the_tolerance(self):
        trades = [rec(f"r{k}", 10 * k, "BUY" if k % 2 == 0 else "SELL") for k in range(7)]
        self.assertEqual(unmatched_trade_ids(trades, 10), ["r6"])
        self.assertEqual(unmatched_trade_ids(trades[::-1], 10), ["r6"])
        self.assertEqual(len(unmatched_trade_ids(trades, 9)), 7)

    def test_only_whole_records_pair(self):
        # Two sells of 5 do not cover a buy of 10 in the base problem.
        trades = [rec("b", 1, "BUY", 10), rec("s1", 1, "SELL", 5), rec("s2", 1, "SELL", 5)]
        self.assertEqual(unmatched_trade_ids(trades, 0), ["b", "s1", "s2"])
        self.assertEqual(unfilled_quantities(trades, 0), [])

    def test_large_timestamps_stay_exact(self):
        trades = [rec("a", 10**18 - 1, "BUY"), rec("b", 10**18, "SELL")]
        self.assertEqual(unmatched_trade_ids(trades, 0), ["a", "b"])
        self.assertEqual(unmatched_trade_ids(trades, 1), [])

    def test_prices_that_floats_would_merge_stay_apart(self):
        low, high = "0.1", "0.10000000000000000001"
        self.assertEqual(float(low), float(high))
        trades = [rec("a", 1, "BUY", price=low), rec("b", 1, "SELL", price=high)]
        self.assertEqual(unmatched_trade_ids(trades, 0), ["a", "b"])

    def test_input_is_not_changed(self):
        trades = [rec("b", 9, "BUY"), rec("a", 1, "SELL")]
        copy = list(trades)
        unmatched_trade_ids(trades, 1)
        unfilled_quantities(trades, 1)
        self.assertEqual(trades, copy)


class TestPrices(unittest.TestCase):
    def test_equal_amounts_share_one_spelling(self):
        cases = {"400.00": "400", "400.0": "400", "400": "400", "0400": "400", "0": "0",
                 "000.000": "0", "0.50": "0.5", "00.05": "0.05", "10": "10", "100.010": "100.01"}
        for price, expected in cases.items():
            self.assertEqual(normalize_price(price), expected, price)

    def test_bad_prices(self):
        for bad in ("", ".", ".5", "5.", "-1", "+1", "1e3", "1,000", "1.2.3", " 1", "1\n", "nan",
                    "\u0661", "1.\u0662", "\u00b2", None, 1, 1.5):
            with self.assertRaises(ValueError, msg=repr(bad)):
                normalize_price(bad)


class TestValidation(unittest.TestCase):
    BAD = [
        Trade("", 1, "X", "BUY", 1, "1"), Trade("a b", 1, "X", "BUY", 1, "1"),
        Trade("a", -1, "X", "BUY", 1, "1"), Trade("a", 1.0, "X", "BUY", 1, "1"),
        Trade("a", True, "X", "BUY", 1, "1"), Trade("a", 1, "", "BUY", 1, "1"),
        Trade("a", 1, "X", "buy", 1, "1"), Trade("a", 1, "X", "HOLD", 1, "1"),
        Trade("a", 1, "X", "BUY", 0, "1"), Trade("a", 1, "X", "BUY", -5, "1"),
        Trade("a", 1, "X", "BUY", 1, "-1"), Trade("a", 1, "X", "BUY", 1, "abc"),
    ]

    def test_bad_fields(self):
        for bad in self.BAD:
            for function in (unmatched_trade_ids, unfilled_quantities):
                with self.assertRaises(ValueError, msg=repr(bad)):
                    function([bad], 1)
            stream = StreamingReconciler(1)
            with self.assertRaises(ValueError, msg=repr(bad)):
                stream.add(bad)

    def test_smallest_legal_values(self):
        trades = [Trade("a", 0, "X", "BUY", 1, "0"), Trade("b", 0, "X", "SELL", 1, "0.0")]
        self.assertEqual(unmatched_trade_ids(trades, 0), [])

    def test_bad_tolerance(self):
        for bad in (-1, 1.5, True, "3", None):
            for call in (lambda: unmatched_trade_ids([], bad), lambda: unfilled_quantities([], bad),
                         lambda: StreamingReconciler(bad)):
                with self.assertRaises(ValueError, msg=repr(bad)):
                    call()

    def test_duplicate_id(self):
        trades = [rec("a", 1, "BUY"), rec("a", 900, "SELL", symbol="Y")]
        for function in (unmatched_trade_ids, unfilled_quantities):
            with self.assertRaises(ValueError):
                function(trades, 1)


class TestText(unittest.TestCase):
    def test_blank_lines_and_zero_rows(self):
        self.assertEqual(reconcile_text("\n0 5\n\n"), "")
        self.assertEqual(parse_trades("1 0\n\n a  1 X BUY 2 3.0 \n"),
                         ([Trade("a", 1, "X", "BUY", 2, "3.0")], 0))

    def test_malformed_text(self):
        row = "a 1 X BUY 1 1"
        for bad in ("", "1\n" + row, "2 0\n" + row, "0 0\n" + row, "1 -1\n" + row,
                    "1 0\na 1 X BUY 1", "1 0\n" + row + " extra", "1 0\na 1_0 X BUY 1 1",
                    "1 0\na +1 X BUY 1 1", "1 0\na 1 X BUY 1.0 1", "1 0\na \u0661 X BUY 1 1"):
            with self.assertRaises(ValueError, msg=repr(bad)):
                parse_trades(bad)


class TestPartialFills(unittest.TestCase):
    def test_one_against_many(self):
        trades = [rec("a", 5, "SELL", 10), rec("b", 1, "BUY", 4), rec("c", 2, "BUY", 6)]
        self.assertEqual(unfilled_quantities(trades, 4), [])
        self.assertEqual(unfilled_quantities(trades, 3), [("a", 4), ("b", 4)])

    def test_older_record_is_filled_first(self):
        trades = [rec("late", 2, "BUY", 5), rec("early", 1, "BUY", 5), rec("s", 3, "SELL", 7)]
        self.assertEqual(unfilled_quantities(trades, 5), [("late", 3)])

    def test_huge_quantities_are_not_expanded(self):
        trades = [rec("a", 1, "BUY", 10**9), rec("b", 1, "SELL", 10**9 - 1)]
        self.assertEqual(unfilled_quantities(trades, 0), [("a", 1)])


class TestStream(unittest.TestCase):
    def test_trade_at_exact_tolerance_is_still_open(self):
        stream = StreamingReconciler(10)
        stream.add(rec("a", 0, "SELL"))
        self.assertEqual(stream.add(rec("b", 10, "BUY")), [])
        self.assertEqual(stream.finish(), [])

    def test_expired_trade_is_reported_once_and_not_matched(self):
        stream = StreamingReconciler(10)
        stream.add(rec("a", 0, "SELL"))
        self.assertEqual(stream.add(rec("b", 11, "BUY")), ["a"])
        self.assertEqual(stream.finish(), ["b"])
        self.assertEqual(stream.finish(), [])

    def test_errors_change_nothing(self):
        stream = StreamingReconciler(5)
        stream.add(rec("a", 10, "BUY"))
        for bad in (rec("b", 9, "SELL"), rec("a", 99, "SELL"), rec("c", 99, "SELL", price="x")):
            with self.assertRaises(ValueError):
                stream.add(bad)
        self.assertEqual(stream.add(rec("d", 15, "SELL")), [])
        self.assertEqual(stream.finish(), [])
        with self.assertRaises(ValueError):
            stream.add(rec("e", 20, "BUY"))

    def test_open_id_is_rejected_even_when_the_arrival_would_close_it(self):
        stream = StreamingReconciler(5)
        stream.add(rec("a", 0, "BUY"))
        with self.assertRaises(ValueError):
            stream.add(rec("a", 100, "BUY"))
        self.assertEqual(stream.add(rec("b", 100, "BUY")), ["a"])

    def test_memory_covers_one_window_only(self):
        stream = StreamingReconciler(10)
        reported = 0
        tracemalloc.start()
        try:
            for k in range(20_000):
                reported += len(stream.add(rec(f"t{k}", k, "BUY", symbol=f"S{k}")))
            current, _ = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual(reported, 20_000 - 11)
        self.assertLess(current, 200_000)

    def test_id_of_a_closed_trade_may_come_back(self):
        stream = StreamingReconciler(5)
        stream.add(rec("a", 0, "BUY"))
        stream.add(rec("b", 1, "SELL"))
        stream.add(rec("a", 2, "BUY"))
        self.assertEqual(stream.add(rec("c", 6, "BUY", symbol="Y")), [])
        self.assertEqual(stream.add(rec("d", 8, "BUY", symbol="Y")), ["a"])


class TestRandomized(unittest.TestCase):
    def random_trades(self, rng, most, quantities):
        prices = ["1", "1.0", "01.00", "1.01"]
        return [Trade(f"t{k}", rng.randint(0, 12), rng.choice("XXXY"), rng.choice(["BUY", "SELL"]),
                      rng.choice(quantities), rng.choice(prices))
                for k in range(rng.randint(0, most))]

    @staticmethod
    def amount(price):
        """Hundredths, enough for the prices used here."""
        whole, _, fraction = price.partition(".")
        return int(whole) * 100 + int((fraction + "00")[:2])

    def test_batch_against_every_matching(self):
        rng = random.Random(20)
        for _ in range(3000):
            trades = self.random_trades(rng, 9, [1, 1, 1, 2])
            tolerance = rng.randint(0, 6)
            rows = [((t.symbol, t.quantity, self.amount(t.price)), t.timestamp, t.side)
                    for t in trades]
            out = brute_unmatched_positions(rows, tolerance)
            self.assertEqual(unmatched_trade_ids(trades, tolerance),
                             [t.trade_id for p, t in enumerate(trades) if p in out],
                             (trades, tolerance))

    def test_partial_fills_against_single_units(self):
        rng = random.Random(21)
        for _ in range(1500):
            trades = self.random_trades(rng, 5, [1, 2, 3])
            if sum(t.quantity for t in trades) > 9:
                continue
            tolerance = rng.randint(0, 6)
            owners, rows = [], []
            for t in trades:
                for _ in range(t.quantity):
                    owners.append(t.trade_id)
                    rows.append(((t.symbol, self.amount(t.price)), t.timestamp, t.side))
            out = [owners[p] for p in brute_unmatched_positions(rows, tolerance)]
            self.assertEqual(unfilled_quantities(trades, tolerance),
                             [(t.trade_id, out.count(t.trade_id)) for t in trades
                              if t.trade_id in out], (trades, tolerance))

    def test_stream_agrees_with_every_matching(self):
        rng = random.Random(22)
        for _ in range(2000):
            trades = sorted(self.random_trades(rng, 9, [1, 1, 2]), key=lambda t: t.timestamp)
            tolerance = rng.randint(0, 6)
            rows = [((t.symbol, t.quantity, self.amount(t.price)), t.timestamp, t.side)
                    for t in trades]
            missing = [trades[p] for p in sorted(brute_unmatched_positions(rows, tolerance))]
            stream, reported = StreamingReconciler(tolerance), set()
            for trade in trades:
                due = [t.trade_id for t in missing if t.trade_id not in reported
                       and t.timestamp < trade.timestamp - tolerance]
                self.assertEqual(stream.add(trade), due, (trades, tolerance))
                reported.update(due)
            self.assertEqual(stream.finish(),
                             [t.trade_id for t in missing if t.trade_id not in reported])

    def test_full_size_input(self):
        rng = random.Random(23)
        trades = [rec(f"t{k}", rng.randint(0, 10**18), rng.choice(["BUY", "SELL"]))
                  for k in range(200_000)]
        start = time.perf_counter()
        result = unmatched_trade_ids(trades, 10**12)
        self.assertLess(time.perf_counter() - start, 5.0)
        self.assertEqual((len(trades) - len(result)) % 2, 0)
        self.assertGreater(len(result), 0)


if __name__ == "__main__":
    unittest.main()
