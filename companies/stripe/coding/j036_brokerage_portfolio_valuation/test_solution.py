import random
import unittest

from solution import (
    CheckedValuation,
    Gain,
    Transaction,
    Valuation,
    position_gains,
    total_on_days,
    value_portfolio,
    value_with_rejections,
)


def buy(symbol, price, quantity, day=1):
    return Transaction("buy", symbol, price, quantity, day)


def sell(symbol, price, quantity, day=1):
    return Transaction("sell", symbol, price, quantity, day)


def example_trades():
    return [buy("ACME", 5000, 10, 1), buy("BOLT", 2000, 5, 2), sell("ACME", 6000, 4, 3)]


EXAMPLE_PRICES = {"ACME": 5500, "BOLT": 1800}
EXAMPLE_HISTORY = {
    "ACME": [(1, 5000), (3, 6000), (5, 5500)],
    "BOLT": [(2, 2000), (4, 1800)],
}


def brute_state(initial_cash, trades):
    """Rebuild cash and shares from nothing with separate sums."""
    cash = initial_cash
    cash -= sum(t.price * t.quantity for t in trades if t.side == "buy")
    cash += sum(t.price * t.quantity for t in trades if t.side == "sell")
    shares = {}
    for symbol in {t.symbol for t in trades}:
        bought = sum(t.quantity for t in trades if (t.symbol, t.side) == (symbol, "buy"))
        sold = sum(t.quantity for t in trades if (t.symbol, t.side) == (symbol, "sell"))
        shares[symbol] = bought - sold
    return cash, shares


def brute_filter(initial_cash, trades):
    """Keep a trade only when the rebuilt state has nothing below zero."""
    kept, rejected = [], []
    for position, trade in enumerate(trades):
        cash, shares = brute_state(initial_cash, kept + [trade])
        if cash < 0 or min(shares.values()) < 0:
            rejected.append(position)
        else:
            kept.append(trade)
    return kept, rejected


def brute_total(initial_cash, trades, prices):
    cash, shares = brute_state(initial_cash, trades)
    return cash + sum(n * prices[s] for s, n in shares.items() if n)


def brute_gains(trades, prices):
    """Track every single share on its own."""
    result = {}
    for symbol in {t.symbol for t in trades}:
        units, realized = [], 0
        for t in trades:
            if t.symbol != symbol:
                continue
            if t.side == "buy":
                units += [t.price] * t.quantity
            else:
                realized += sum(t.price - paid for paid in units[: t.quantity])
                units = units[t.quantity :]
        result[symbol] = Gain(realized, sum(prices[symbol] - paid for paid in units))
    return result


def random_trades(rng):
    day, trades = 0, []
    for _ in range(rng.randint(0, 14)):
        day += rng.randint(0, 2)
        make = rng.choice([buy, buy, sell])
        trades.append(make(rng.choice("ABC"), rng.randint(1, 9), rng.randint(1, 5), day))
    return trades


class ValuePortfolioTests(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(
            value_portfolio(100000, example_trades(), EXAMPLE_PRICES),
            Valuation(106000, 64000, {"ACME": 33000, "BOLT": 9000}),
        )

    def test_example_2_exact_cash_and_exact_shares(self):
        trades = [buy("ACME", 1000, 10, 1), sell("ACME", 1200, 10, 1)]
        self.assertEqual(value_portfolio(10000, trades, {}), Valuation(12000, 12000, {}))

    def test_example_3_buy_above_cash(self):
        with self.assertRaises(ValueError):
            value_portfolio(10000, [buy("ACME", 3000, 4)], {"ACME": 3000})

    def test_example_4_no_trades(self):
        self.assertEqual(value_portfolio(700, [], {"ACME": 5}), Valuation(700, 700, {}))
        self.assertEqual(value_portfolio(0, [], {}), Valuation(0, 0, {}))

    def test_one_cent_short(self):
        self.assertEqual(value_portfolio(10, [buy("A", 5, 2)], {"A": 5}).cash, 0)
        with self.assertRaises(ValueError):
            value_portfolio(9, [buy("A", 5, 2)], {"A": 5})

    def test_overdraft_in_the_middle_is_caught(self):
        trades = [buy("A", 5, 2), buy("A", 5, 1), sell("A", 50, 3)]
        with self.assertRaises(ValueError):
            value_portfolio(10, trades, {"A": 5})

    def test_sell_above_holding(self):
        for trades in ([sell("A", 5, 1)], [buy("A", 5, 1), sell("A", 5, 2)],
                       [sell("A", 5, 1), buy("A", 5, 1)], [buy("A", 5, 1), sell("a", 5, 1)]):
            with self.subTest(trades=trades), self.assertRaises(ValueError):
                value_portfolio(100, trades, {"A": 5, "a": 5})

    def test_missing_and_zero_current_price(self):
        with self.assertRaises(ValueError):
            value_portfolio(100, [buy("A", 5, 1)], {"B": 5})
        self.assertEqual(value_portfolio(100, [buy("A", 5, 1)], {"A": 0}),
                         Valuation(95, 95, {"A": 0}))

    def test_reopened_position(self):
        trades = [buy("A", 5, 2), sell("A", 6, 2), buy("A", 7, 1)]
        self.assertEqual(value_portfolio(10, trades, {"A": 8}), Valuation(13, 5, {"A": 8}))

    def test_malformed_input(self):
        good = buy("A", 5, 1)
        bad_rows = [
            good._replace(side="BUY"), good._replace(symbol=""), good._replace(symbol="  "),
            good._replace(symbol=7), good._replace(price=0), good._replace(price=-1),
            good._replace(price=1.5), good._replace(quantity=0), good._replace(quantity=-1),
            good._replace(quantity=True), good._replace(day=-1), good._replace(day="1"),
        ]
        for row in bad_rows:
            for function in (value_portfolio, value_with_rejections, position_gains):
                with self.subTest(row=row, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(100, [row], {"A": 5})
        for cash in (-1, 1.0, True, "5"):
            with self.subTest(cash=cash), self.assertRaises(ValueError):
                value_portfolio(cash, [], {})
        for prices in ({"A": -1}, {"A": 1.5}, {"": 1}):
            with self.subTest(prices=prices), self.assertRaises(ValueError):
                value_portfolio(100, [], prices)

    def test_days_must_not_go_backwards(self):
        with self.assertRaises(ValueError):
            value_portfolio(100, [buy("A", 5, 1, 2), buy("A", 5, 1, 1)], {"A": 5})
        same_day = [buy("A", 5, 1, 2), buy("A", 5, 1, 2)]
        self.assertEqual(value_portfolio(100, same_day, {"A": 5}).total, 100)

    def test_inputs_are_not_changed(self):
        trades, prices = example_trades(), dict(EXAMPLE_PRICES)
        value_portfolio(100000, trades, prices)
        self.assertEqual((trades, prices), (example_trades(), EXAMPLE_PRICES))

    def test_large_input(self):
        trades = [make("A", 10**6, 10**3, day)
                  for day in range(50000) for make in (buy, sell)]
        self.assertEqual(value_portfolio(10**9, trades, {}), Valuation(10**9, 10**9, {}))


class RejectionTests(unittest.TestCase):
    def test_variant_1_example(self):
        trades = [buy("ACME", 3000, 3, 1), buy("BOLT", 1000, 2, 1), sell("ACME", 3500, 4, 2),
                  sell("ACME", 3500, 1, 2), buy("BOLT", 1000, 2, 3)]
        self.assertEqual(
            value_with_rejections(10000, trades, {"ACME": 4000, "BOLT": 900}),
            CheckedValuation(12300, 2500, {"ACME": 8000, "BOLT": 1800}, [1, 2]),
        )

    def test_refused_symbol_needs_no_price(self):
        self.assertEqual(value_with_rejections(4, [buy("A", 5, 1), sell("B", 1, 1)], {}),
                         CheckedValuation(4, 4, {}, [0, 1]))

    def test_open_position_still_needs_a_price(self):
        with self.assertRaises(ValueError):
            value_with_rejections(5, [buy("A", 5, 1)], {})


class DayTests(unittest.TestCase):
    def test_variant_2_example(self):
        self.assertEqual(
            total_on_days(100000, example_trades(), EXAMPLE_HISTORY, [5, 0, 2, 3, 1]),
            [106000, 100000, 100000, 110000, 100000],
        )

    def test_no_days_and_repeated_days(self):
        self.assertEqual(total_on_days(100000, example_trades(), EXAMPLE_HISTORY, []), [])
        self.assertEqual(
            total_on_days(100000, example_trades(), EXAMPLE_HISTORY, [3, 3, 99]),
            [110000, 110000, 106000],
        )

    def test_price_arrives_after_the_buy(self):
        trades, history = [buy("A", 5, 2, 1)], {"A": [(3, 7)]}
        self.assertEqual(total_on_days(10, trades, history, [0, 3]), [10, 14])
        for day in (1, 2):
            with self.subTest(day=day), self.assertRaises(ValueError):
                total_on_days(10, trades, history, [day])

    def test_closed_before_any_price(self):
        trades = [buy("A", 5, 2, 1), sell("A", 6, 2, 1)]
        self.assertEqual(total_on_days(10, trades, {}, [1]), [12])

    def test_unpriced_symbol_sold_before_its_first_price(self):
        trades = [buy("A", 5, 2, 1), sell("A", 6, 2, 2), buy("A", 7, 1, 4)]
        history = {"A": [(3, 9), (4, 0)], "B": []}
        self.assertEqual(total_on_days(10, trades, history, [4, 3, 2, 0]), [5, 12, 12, 10])
        with self.assertRaises(ValueError):  # One bad day spoils the whole call.
            total_on_days(10, trades, history, [4, 1])

    def test_bad_input(self):
        for history in ({"A": [(1, 5), (1, 6)]}, {"A": [(2, 5), (1, 6)]},
                        {"A": [(-1, 5)]}, {"A": [(1, -5)]}, {" ": [(1, 5)]}):
            with self.subTest(history=history), self.assertRaises(ValueError):
                total_on_days(10, [], history, [1])
        with self.assertRaises(ValueError):
            total_on_days(10, [], {}, [-1])
        with self.assertRaises(ValueError):  # The bad trade is after the day.
            total_on_days(10, [sell("A", 5, 1, 9)], {}, [1])


class GainTests(unittest.TestCase):
    def test_variant_3_example(self):
        self.assertEqual(position_gains(100000, example_trades(), EXAMPLE_PRICES),
                         {"ACME": Gain(4000, 3000), "BOLT": Gain(0, -1000)})

    def test_sale_across_two_purchases(self):
        trades = [buy("A", 10, 2), buy("A", 20, 3), sell("A", 30, 4)]
        self.assertEqual(position_gains(100, trades, {"A": 25}), {"A": Gain(60, 5)})

    def test_reopened_position_and_worthless_shares(self):
        trades = [buy("A", 10, 2), sell("A", 4, 2), buy("A", 3, 2), sell("A", 3, 1)]
        self.assertEqual(position_gains(20, trades, {"A": 0}), {"A": Gain(-12, -3)})

    def test_closed_symbol_needs_no_price(self):
        trades = [buy("A", 10, 2), sell("A", 9, 2)]
        self.assertEqual(position_gains(100, trades, {}), {"A": Gain(-2, 0)})
        self.assertEqual(position_gains(100, [], {}), {})

    def test_errors(self):
        with self.assertRaises(ValueError):
            position_gains(100, [buy("A", 10, 2)], {})
        with self.assertRaises(ValueError):
            position_gains(100, [sell("A", 10, 2)], {"A": 1})


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(36)
        refused_lists = 0
        for _ in range(3000):
            cash, trades = rng.randint(0, 80), random_trades(rng)
            prices = {symbol: rng.randint(0, 12) for symbol in "ABC"}
            kept, rejected = brute_filter(cash, trades)
            left, shares = brute_state(cash, kept)
            holdings = {s: n * prices[s] for s, n in shares.items() if n}
            total = left + sum(holdings.values())
            self.assertEqual(value_with_rejections(cash, trades, prices),
                             CheckedValuation(total, left, holdings, rejected))
            if rejected:
                refused_lists += 1
                with self.assertRaises(ValueError):
                    value_portfolio(cash, trades, prices)
            self.assertEqual(value_portfolio(cash, kept, prices),
                             Valuation(total, left, holdings))

            gains = position_gains(cash, kept, prices)
            self.assertEqual(gains, brute_gains(kept, prices))
            self.assertEqual(sum(g.realized + g.unrealized for g in gains.values()),
                             total - cash)

            history = {s: [(0, rng.randint(0, 9))] + [
                (d, rng.randint(0, 9)) for d in range(1, 30) if rng.random() < 0.2]
                for s in "ABC"}
            days = [rng.randint(0, 32) for _ in range(6)]
            expected = []
            for day in days:
                known = {s: [p for d, p in points if d <= day][-1]
                         for s, points in history.items()}
                expected.append(brute_total(cash, [t for t in kept if t.day <= day], known))
            self.assertEqual(total_on_days(cash, kept, history, days), expected)
        self.assertGreater(refused_lists, 300)
        self.assertLess(refused_lists, 2900)


if __name__ == "__main__":
    unittest.main()
