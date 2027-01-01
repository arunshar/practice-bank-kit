import math
import random
import unittest
from decimal import Decimal
from fractions import Fraction

from solution import (
    MAX_CURRENCIES_WITH_GAIN,
    CurrencyConverter,
    convert_minor_units,
    parse_rates,
)

SHOP = [("USD", "EUR", 0.9), ("EUR", "GBP", 0.8), ("USD", "GBP", 0.7), ("GBP", "CHF", 1.25)]


# ---- brute force on exact fractions, written without the solution's helpers
def exact_quotes(records, inverse):
    """Map (from, to) to the exact rate of one exchange."""
    quotes = {}
    for a, b, rate in records:
        quotes[(a, b)] = Fraction(rate)
    if inverse:
        for (a, b), rate in list(quotes.items()):
            if (b, a) not in quotes:
                quotes[(b, a)] = 1 / rate
    return quotes


def brute_simple(quotes, source, target, max_middle=99):
    """Best product over every chain without a repeated currency, or None."""
    if source == target:
        return Fraction(1)
    best = None

    def walk(node, seen, product):
        nonlocal best
        if node == target:
            best = product if best is None else max(best, product)
            return
        if len(seen) > max_middle + 1:
            return
        for (a, b), rate in quotes.items():
            if a == node and b not in seen:
                walk(b, seen | {b}, product * rate)

    walk(source, {source}, Fraction(1))
    return best


def brute_walks(quotes, source, target, limit):
    """Best product over every chain of at most limit exchanges, or None."""
    best = Fraction(1) if source == target else None
    front = [(source, Fraction(1))]
    for _ in range(limit):
        front = [(b, p * r) for node, p in front for (a, b), r in quotes.items() if a == node]
        for node, product in front:
            if node == target and (best is None or product > best):
                best = product
    return best


def simple_loops(quotes):
    """Yield (first node, exact product) for every loop that repeats no currency."""

    def walk(start, node, seen, product):
        for (a, b), rate in quotes.items():
            if a != node:
                continue
            if b == start:
                yield start, product * rate
            elif b not in seen and b > start:
                yield from walk(start, b, seen | {b}, product * rate)

    for start in sorted({a for a, _ in quotes}):
        yield from walk(start, start, {start}, Fraction(1))


def reach(quotes, start):
    seen, grew = {start}, True
    while grew:
        grew = False
        for a, b in quotes:
            if a in seen and b not in seen:
                seen.add(b)
                grew = True
    return seen


def brute_with_repeats(quotes, source, target):
    if target not in reach(quotes, source):
        return None
    from_source = reach(quotes, source)
    for node, product in simple_loops(quotes):
        if product > 1 and node in from_source and target in reach(quotes, node):
            return math.inf
    return brute_simple(quotes, source, target)


def random_records(rng, rates, max_nodes=6, max_records=9):
    codes = "ABCDEF"[: rng.randint(2, max_nodes)]
    records = []
    for _ in range(rng.randint(1, max_records)):
        a, b = rng.sample(codes, 2)
        records.append((a, b, rng.choice(rates)))
    return codes, records


class Base(unittest.TestCase):
    def close(self, got, want, msg=None):
        if want is None or want == math.inf:
            self.assertEqual(got, want, msg)
        else:
            self.assertIsNotNone(got, msg)
            self.assertTrue(math.isclose(got, want, rel_tol=1e-9), msg or (got, want))


class TestSourceExamples(Base):
    BASIC = "USD:EUR:0.85,EUR:GBP:0.88,USD:JPY:110"
    SEVERAL = "USD:EUR:0.85,USD:GBP:0.75,EUR:GBP:0.88,GBP:CAD:1.7,EUR:CAD:1.45"
    CHAIN = "USD:EUR:0.85,EUR:GBP:0.88,GBP:JPY:150,JPY:AUD:0.012"

    def test_phase_1(self):
        bank = CurrencyConverter(self.BASIC, phase=1)
        self.assertEqual(bank.getRate("USD", "EUR"), 0.85)
        self.close(bank.getRate("EUR", "USD"), 1 / 0.85)
        self.assertIsNone(bank.getRate("USD", "GBP"))

    def test_phase_2(self):
        bank = CurrencyConverter(self.BASIC, phase=2)
        self.close(bank.getRate("USD", "GBP"), 0.748)
        self.assertIsNone(bank.getRate("GBP", "JPY"))
        self.assertEqual(bank.getRate("USD", "EUR"), 0.85)
        self.close(bank.getRate("GBP", "USD"), 1 / 0.748)

    def test_phase_3(self):
        bank = CurrencyConverter(self.SEVERAL, phase=3)
        self.close(bank.getRate("USD", "CAD"), 1.275)
        self.assertEqual(bank.best_route("USD", "CAD")[1], ["USD", "GBP", "CAD"])
        # Without the record USD:GBP, the chain with two middle currencies wins.
        fewer = CurrencyConverter(self.SEVERAL.replace("USD:GBP:0.75,", ""), phase=3)
        self.close(fewer.getRate("USD", "CAD"), 1.2716)

    def test_phase_3_example_has_a_profitable_loop(self):
        bank = CurrencyConverter(self.SEVERAL)
        self.assertEqual(bank.best_rate_with_repeats("USD", "CAD"), math.inf)
        loop = CurrencyConverter("USD:EUR:0.85,USD:GBP:0.75,EUR:GBP:0.88").find_gain_loop()
        self.assertEqual(sorted(loop[1:]), ["EUR", "GBP", "USD"])

    def test_phase_4(self):
        bank = CurrencyConverter(self.CHAIN)
        self.close(bank.getRate("USD", "AUD"), 1.3464)
        self.close(bank.getRate("AUD", "USD"), 1 / 1.3464)
        self.assertIsNone(CurrencyConverter(self.CHAIN, phase=2).getRate("USD", "AUD"))


class TestExamples(Base):
    def test_table(self):
        rows = [
            # source, target, phase 1, phase 2, phases 3 and 4
            ("USD", "GBP", 0.7, 0.7, 0.72),
            ("EUR", "USD", 1 / 0.9, 1 / 0.9, 0.8 / 0.7),
            ("USD", "CHF", None, 0.875, 0.9),
            ("CHF", "USD", None, 1 / 1.25 / 0.7, 1 / 1.25 / 0.7),
            ("USD", "USD", 1.0, 1.0, 1.0),
            ("USD", "JPY", None, None, None),
        ]
        for phase in (1, 2, 3, 4):
            bank = CurrencyConverter(SHOP, phase=phase)
            for row in rows:
                with self.subTest(phase=phase, pair=row[:2]):
                    self.close(bank.getRate(*row[:2]), row[min(phase, 3) + 1])

    def test_route_and_convert(self):
        bank = CurrencyConverter(SHOP)
        rate, route = bank.best_route("USD", "CHF")
        self.close(rate, 0.9)
        self.assertEqual(route, ["USD", "EUR", "GBP", "CHF"])
        self.close(bank.convert(200, "USD", "CHF"), 180.0)

    def test_phase_2_takes_the_best_middle_currency(self):
        for records in (
            [("A", "M", 1), ("M", "B", 2), ("A", "N", 1), ("N", "B", 3)],
            [("A", "N", 1), ("N", "B", 3), ("A", "M", 1), ("M", "B", 2)],
        ):
            self.close(CurrencyConverter(records, phase=2).getRate("A", "B"), 3.0)

    def test_phase(self):
        for phase in (0, 5, -1, 1.0, True, "1", None):
            with self.subTest(phase=phase), self.assertRaises(ValueError):
                CurrencyConverter(SHOP, phase=phase)

    def test_poor_first_exchange(self):
        bank = CurrencyConverter([("A", "B", 0.9), ("A", "C", 0.5), ("C", "B", 3.0)])
        self.close(bank.getRate("A", "B"), 1.5)

    def test_gain_loop(self):
        bank = CurrencyConverter([("A", "B", 2), ("B", "A", 0.6), ("B", "C", 1)])
        self.close(bank.getRate("A", "C"), 2.0)
        self.assertEqual(bank.best_rate_with_repeats("A", "C"), math.inf)
        self.close(bank.best_rate_limited("A", "C", 4), 2.4)


class TestSinglePair(Base):
    def test_recorded_rate_wins_over_inverse(self):
        for phase in (1, 2, 3, 4):
            bank = CurrencyConverter([("A", "B", 0.5), ("B", "A", 1.6)], phase=phase)
            self.close(bank.getRate("A", "B"), 0.5)
            self.close(bank.getRate("B", "A"), 1.6)

    def test_later_record_replaces_earlier(self):
        for phase in (1, 4):
            bank = CurrencyConverter("A:B:0.7,A:B:0.5", phase=phase)
            self.close(bank.getRate("A", "B"), 0.5)

    def test_set_rate_changes_every_phase(self):
        for phase in (2, 4):
            bank = CurrencyConverter([("A", "B", 0.5), ("B", "C", 0.5)], phase=phase)
            self.close(bank.getRate("A", "C"), 0.25)
            bank.set_rate("A", "B", 0.8)
            self.close(bank.getRate("A", "C"), 0.4)
            bank.set_rate("A", "C", 0.9)
            self.close(bank.getRate("A", "C"), 0.9)

    def test_same_currency(self):
        records = [("A", "B", 2), ("B", "A", 2)]
        for code in ("A", "ZZZ"):
            for phase in (1, 2, 3, 4):
                bank = CurrencyConverter(records, phase=phase)
                self.assertEqual(bank.getRate(code, code), 1.0)
                self.assertEqual(bank.best_route(code, code), (1.0, [code]))
        self.assertEqual(bank.best_rate_with_repeats("A", "A"), math.inf)
        self.assertEqual(bank.best_rate_with_repeats("ZZZ", "ZZZ"), 1.0)

    def test_empty_and_unknown(self):
        for phase in (1, 2, 3, 4):
            for rates in ("", " ", [], [("A", "B", 1)]):
                bank = CurrencyConverter(rates, phase=phase)
                self.assertIsNone(bank.getRate("A", "Z"))
                self.assertIsNone(bank.getRate("Z", "A"))
                self.assertEqual(bank.best_route("Z", "A"), (None, []))
                self.assertIsNone(bank.best_rate_limited("A", "Z", 5))
                self.assertIsNone(bank.best_rate_with_repeats("A", "Z"))
                self.assertIsNone(bank.convert(5, "A", "Z"))

    def test_disconnected_pair(self):
        for phase in (1, 2, 3, 4):
            self.assertIsNone(CurrencyConverter("A:B:2,C:D:3", phase=phase).getRate("A", "D"))

    def test_codes_are_case_sensitive(self):
        self.assertIsNone(CurrencyConverter("usd:EUR:0.5").getRate("USD", "EUR"))

    def test_queries_do_not_add_currencies(self):
        bank = CurrencyConverter([("A", "B", 0.5)])
        bank.getRate("Z", "A")
        self.assertIsNone(bank.getRate("A", "Z"))
        self.assertIsNone(bank.find_gain_loop())


class TestNoInverse(Base):
    def test_direction(self):
        for phase in (1, 2, 3, 4):
            bank = CurrencyConverter("A:B:0.5,B:C:0.5", phase=phase, allow_inverse=False)
            self.close(bank.getRate("A", "C"), 0.25 if phase > 1 else None)
            self.assertIsNone(bank.getRate("C", "A"))
            self.assertIsNone(bank.getRate("B", "A"))
            self.assertIsNone(bank.best_rate_limited("B", "A", 3))
            self.assertIsNone(bank.best_rate_with_repeats("B", "A"))


class TestLongChains(Base):
    def test_exactly_one_stop(self):
        bank = CurrencyConverter([("A", "B", 1), ("B", "C", 1), ("C", "D", 1)])
        self.assertIsNone(bank.best_rate_limited("A", "D", 2))
        self.close(bank.best_rate_limited("A", "D", 3), 1.0)
        bank = CurrencyConverter("A:B:1,B:C:1,C:D:1", phase=2)
        self.close(bank.getRate("A", "C"), 1.0)
        self.assertIsNone(bank.getRate("A", "D"))

    def test_long_chain(self):
        n = 5000
        records = [(f"N{i}", f"N{i + 1}", 2.0 if i % 2 else 0.5) for i in range(n)]
        records.reverse()
        rate, route = CurrencyConverter(records).best_route("N0", f"N{n}")
        self.close(rate, 1.0)
        self.assertEqual(route, [f"N{i}" for i in range(n + 1)])

    def test_consistent_market_has_no_gain(self):
        rng = random.Random(41)
        value = [rng.uniform(0.01, 100) for _ in range(60)]
        records = []
        for _ in range(1000):
            i, j = rng.sample(range(60), 2)
            records.append((f"C{i}", f"C{j}", value[i] / value[j]))
        records.append(("C0", "C1", value[0] / value[1]))
        bank = CurrencyConverter(records)
        self.assertIsNone(bank.find_gain_loop())
        self.close(bank.getRate("C0", "C1"), value[0] / value[1])
        self.close(bank.best_rate_with_repeats("C0", "C1"), value[0] / value[1])

    def test_number_range(self):
        up = [("A", "B", 1e200), ("B", "C", 1e200)]
        with self.assertRaises(OverflowError):
            CurrencyConverter(up).getRate("A", "C")
        self.assertEqual(CurrencyConverter(up).getRate("C", "A"), 0.0)
        middle = up + [("C", "D", 1e-200), ("D", "E", 1e-200)]
        self.close(CurrencyConverter(middle).getRate("A", "E"), 1.0)

    def test_break_even_loops_after_a_huge_running_amount(self):
        rng = random.Random(7)
        for _ in range(20):
            n = 40
            ups = [rng.uniform(1, 9) * 1e285 for _ in range(n)]
            value = [rng.uniform(0.01, 100) for _ in range(5)]
            loop = [f"U{n}", "L1", "L2", "L3", "L4"]
            records = [(f"U{i}", f"U{i + 1}", up) for i, up in enumerate(ups)]
            records += [
                (loop[i], loop[j], value[i] / value[j])
                for i in range(5) for j in range(5) if i != j
            ]
            down = [f"U{n}"] + [f"D{i}" for i in range(1, n + 1)]
            records += [(down[i], down[i + 1], 1 / up) for i, up in enumerate(ups)]
            got = CurrencyConverter(records).getRate("U0", f"D{n}")
            self.assertTrue(math.isclose(got, 1.0, rel_tol=1e-7), got)


class TestGainLoops(Base):
    @staticmethod
    def complete(n):
        """Every pair trades at 1, except that the ring 0, 1, ..., n - 1 trades at 1.5."""
        return [
            (f"C{i}", f"C{j}", 1.5 if j == i + 1 else 1.0)
            for i in range(n) for j in range(n) if i != j
        ]

    def test_largest_supported_size(self):
        n = MAX_CURRENCIES_WITH_GAIN
        self.assertEqual(n, 15)
        rate, route = CurrencyConverter(self.complete(n)).best_route("C0", f"C{n - 1}")
        self.assertEqual(route, [f"C{i}" for i in range(n)])
        self.close(rate, 1.5 ** (n - 1))

    def test_one_more_is_refused(self):
        n = MAX_CURRENCIES_WITH_GAIN + 1
        bank = CurrencyConverter(self.complete(n))
        with self.assertRaises(ValueError):
            bank.getRate("C0", "C1")
        # The other methods still work.
        self.close(bank.best_rate_limited("C0", "C2", 2), 2.25)
        self.close(CurrencyConverter(self.complete(n), phase=2).getRate("C0", "C2"), 1.0)
        self.assertEqual(bank.best_rate_with_repeats("C0", "C1"), math.inf)

    def test_only_currencies_on_the_way_count(self):
        n = MAX_CURRENCIES_WITH_GAIN + 1
        records = self.complete(n) + [("C0", "END", 0.5)]
        bank = CurrencyConverter(records)
        # END has one neighbor, so chains from END still enter the big group.
        with self.assertRaises(ValueError):
            bank.getRate("END", "C1")
        self.close(bank.getRate("END", "C0"), 2.0)
        self.close(bank.getRate("C0", "END"), 0.5)

    def test_loop_through_the_ends_does_not_count(self):
        n = MAX_CURRENCIES_WITH_GAIN + 5
        records = [(f"N{i}", f"N{i + 1}", 1.0) for i in range(n)] + [(f"N{n}", "N0", 2.0)]
        self.close(CurrencyConverter(records).getRate("N0", f"N{n}"), 1.0)

    def check_loop(self, quotes, loop):
        self.assertGreaterEqual(len(loop), 3)
        self.assertEqual(loop[0], loop[-1])
        product = Fraction(1)
        for pair in zip(loop, loop[1:]):
            product *= quotes[pair]
        self.assertGreater(product, 1)

    def test_find_gain_loop(self):
        self.assertIsNone(CurrencyConverter().find_gain_loop())
        self.assertIsNone(CurrencyConverter([("A", "B", 5)]).find_gain_loop())
        records = [("A", "B", 2), ("B", "C", 2), ("C", "A", 2), ("Z", "A", 1)]
        for inverse in (True, False):
            loop = CurrencyConverter(records, allow_inverse=inverse).find_gain_loop()
            self.check_loop(exact_quotes(records, inverse), loop)
        # Read backward, this ring multiplies to 1 / 0.125, so it gains only with inverses.
        ring = [("A", "B", 0.5), ("B", "C", 0.5), ("C", "A", 0.5)]
        self.assertIsNone(CurrencyConverter(ring, allow_inverse=False).find_gain_loop())
        self.check_loop(exact_quotes(ring, True), CurrencyConverter(ring).find_gain_loop())

    def test_small_real_gain_is_found(self):
        bank = CurrencyConverter([("A", "B", 1.0000001), ("B", "A", 1.0)])
        self.assertEqual(bank.best_rate_with_repeats("A", "B"), math.inf)


class TestRandom(Base):
    RATES = [0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0]

    def test_all_phases(self):
        rng = random.Random(1)
        seen = {"none": 0, "value": 0, "inf": 0}
        for trial in range(1500):
            codes, records = random_records(rng, self.RATES)
            source, target = rng.choice(codes), rng.choice(codes)
            inverse = trial % 2 == 0
            quotes = exact_quotes(records, inverse)
            bank = CurrencyConverter(records, allow_inverse=inverse)
            note = (records, source, target, inverse)
            direct = Fraction(1) if source == target else quotes.get((source, target))
            middle = direct if direct is not None else brute_simple(quotes, source, target, 1)
            for phase, want in ((1, direct), (2, middle), (3, brute_simple(quotes, source, target))):
                small = CurrencyConverter(records, phase=phase, allow_inverse=inverse)
                self.close(small.getRate(source, target), want, (phase, note))
            want = brute_simple(quotes, source, target)
            rate, route = bank.best_route(source, target)
            self.close(rate, want, note)
            if want is None:
                self.assertEqual(route, [])
            else:
                self.assertEqual((route[0], route[-1]), (source, target))
                self.assertEqual(len(set(route)), len(route))
                product = Fraction(1)
                for pair in zip(route, route[1:]):
                    product *= quotes[pair]
                self.close(rate, product, note)
            repeats = brute_with_repeats(quotes, source, target)
            seen["none" if repeats is None else "inf" if repeats == math.inf else "value"] += 1
            self.close(bank.best_rate_with_repeats(source, target), repeats, note)
            loop = bank.find_gain_loop()
            if any(product > 1 for _, product in simple_loops(quotes)):
                self.assertIsNotNone(loop, note)
                self.check_gain(quotes, loop)
            else:
                self.assertIsNone(loop, note)
        self.assertGreater(min(seen.values()), 100)

    def check_gain(self, quotes, loop):
        product = Fraction(1)
        for pair in zip(loop, loop[1:]):
            product *= quotes[pair]
        self.assertEqual(loop[0], loop[-1])
        self.assertGreater(product, 1)

    def test_limited(self):
        rng = random.Random(4)
        for trial in range(400):
            codes, records = random_records(rng, self.RATES, max_nodes=5, max_records=5)
            source, target, limit = rng.choice(codes), rng.choice(codes), rng.randint(0, 4)
            quotes = exact_quotes(records, trial % 2 == 0)
            bank = CurrencyConverter(records, allow_inverse=trial % 2 == 0)
            want = brute_walks(quotes, source, target, limit)
            self.close(bank.best_rate_limited(source, target, limit), want)
            if source != target:
                want = brute_simple(quotes, source, target, 1)
                self.close(bank.best_rate_limited(source, target, 2), want)


class TestLimited(Base):
    def test_limits(self):
        bank = CurrencyConverter([("B", "C", 0.8), ("A", "B", 0.9), ("A", "C", 0.7)])
        self.assertIsNone(bank.best_rate_limited("A", "C", 0))
        self.assertEqual(bank.best_rate_limited("A", "A", 0), 1.0)
        self.close(bank.best_rate_limited("A", "C", 1), 0.7)
        self.close(bank.best_rate_limited("A", "C", 2), 0.72)

    def test_bad_limit(self):
        for limit in (-1, 1.0, True, None):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                CurrencyConverter([("A", "B", 1)]).best_rate_limited("A", "B", limit)


class TestValidation(Base):
    def test_bad_records(self):
        bad = [
            ("A", "B", 0), ("A", "B", -0.0), ("A", "B", -1.0), ("A", "B", math.nan),
            ("A", "B", math.inf), ("A", "B", True), ("A", "B", "0.5"), ("A", "B", 10**400),
            ("A", "B", 1e-310), ("", "B", 1.0), ("A", "B C", 1.0), ("A", "B:C", 1.0),
            ("A,", "B", 1.0), (1, "B", 1.0), ("A", "A", 1.0), ("A", "B"), "AB1",
        ]
        for record in bad:
            with self.subTest(record=str(record)[:30]), self.assertRaises(ValueError):
                CurrencyConverter([record])

    def test_failed_set_rate_changes_nothing(self):
        bank = CurrencyConverter([("A", "B", 0.5)])
        with self.assertRaises(ValueError):
            bank.set_rate("A", "B", -1)
        self.close(bank.getRate("A", "B"), 0.5)

    def test_bad_query_codes(self):
        bank = CurrencyConverter([("A", "B", 1.0)])
        for method in (
            bank.getRate, CurrencyConverter("A:B:1", phase=1).getRate,
            bank.best_route, bank.best_rate_with_repeats,
        ):
            for pair in (("", "B"), ("A", None), ("", "")):
                with self.subTest(method=method.__name__, pair=pair), self.assertRaises(ValueError):
                    method(*pair)

    def test_convert(self):
        bank = CurrencyConverter([("A", "B", 0.5)])
        self.assertEqual(bank.convert(0, "A", "B"), 0.0)
        self.assertEqual(bank.convert(3, "B", "A"), 6.0)
        self.assertEqual(bank.convert(7, "A", "A"), 7.0)
        for amount in (-1, math.nan, math.inf, True, "5"):
            with self.subTest(amount=amount), self.assertRaises(ValueError):
                bank.convert(amount, "A", "B")


class TestText(Base):
    def test_good(self):
        self.assertEqual(
            parse_rates("USD:EUR:0.9,EUR:GBP:0.8"), [("USD", "EUR", 0.9), ("EUR", "GBP", 0.8)]
        )
        self.assertEqual(parse_rates(" USD : JPY : 1.5e2 "), [("USD", "JPY", 150.0)])
        self.assertEqual(parse_rates("  "), [])

    def test_bad(self):
        bad = [
            "USD:EUR", "USD:EUR:0.9,", "USD:EUR:0.9:1", ":EUR:0.9", "USD:EUR:x", "USD:EUR:nan",
            "USD:EUR:1_0", "USD:EUR:0", "USD:EUR:-1", "USD:EUR:\u0661", "USD:EUR:1e999", "U D:EUR:1",
        ]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_rates(text)
            with self.subTest(text=text), self.assertRaises(ValueError):
                CurrencyConverter(text)


class TestMinorUnits(Base):
    def test_values(self):
        cases = [
            (1099, "149.5", 2, 0, 1643),  # 10.99 USD is 1643.005 JPY
            (1643, "0.0067", 0, 2, 1101),  # 1643 JPY is 11.0081 USD
            (1, "0.5", 2, 2, 1),  # an exact half rounds up
            (5, "0.5", 2, 2, 3),
            (1, "0.49", 2, 2, 0),
            (0, "2", 2, 2, 0),
            (10**18 + 1, "1", 2, 2, 10**18 + 1),  # a float would lose the last digit
            (100, "1.5", 2, 3, 1500),
        ]
        for amount, rate, a, b, want in cases:
            with self.subTest(amount=amount, rate=rate):
                got = convert_minor_units(amount, Decimal(rate), a, b)
                self.assertEqual(got, want)
                self.assertIsInstance(got, int)

    def test_bad(self):
        one = Decimal(1)
        bad = [
            (-1, one, 2, 2), (1.0, one, 2, 2), (True, one, 2, 2), (1, 1.0, 2, 2),
            (1, Decimal(0), 2, 2), (1, Decimal(-1), 2, 2), (1, Decimal("NaN"), 2, 2),
            (1, Decimal("Infinity"), 2, 2), (1, one, -1, 2), (1, one, 2, -1), (1, one, 2, True),
        ]
        for args in bad:
            with self.subTest(args=args), self.assertRaises(ValueError):
                convert_minor_units(*args)



class TestAdversarial(Base):
    def test_convert_overflow_is_not_silent(self):
        bank = CurrencyConverter([("A", "B", 1e200), ("B", "C", 1e200)])
        with self.assertRaises(OverflowError):
            bank.convert(1e300, "A", "B")
        for amount in (10**400, -(10**400)):
            with self.assertRaises(ValueError):
                bank.convert(amount, "A", "B")

    def test_convert_needs_only_the_final_amount_in_range(self):
        bank = CurrencyConverter([("A", "B", 1e200), ("B", "C", 1e200)])
        self.close(bank.convert(1e-200, "A", "C"), 1e200)   # the rate alone is 1e400
        self.close(bank.convert(1e300, "C", "A"), 1e-100)   # the rate alone is 1e-400
        self.assertEqual(bank.convert(0, "A", "C"), 0.0)

    def test_visited_set_belongs_to_one_chain(self):
        # The direct step to M is poor. A search that marks M as done would miss 4.0.
        records = [("S", "M", 0.1), ("S", "X", 1), ("X", "M", 4), ("M", "T", 1)]
        bank = CurrencyConverter(records, allow_inverse=False)
        self.assertEqual(bank.best_route("S", "T"), (4.0, ["S", "X", "M", "T"]))

    def test_gaining_loop_that_cannot_reach_the_target(self):
        n = MAX_CURRENCIES_WITH_GAIN + 3
        records = [("S", "T", 0.5), ("S", "G0", 1.0)]
        records += [(f"G{i}", f"G{(i + 1) % n}", 2.0) for i in range(n)]
        bank = CurrencyConverter(records, allow_inverse=False)
        self.close(bank.getRate("S", "T"), 0.5)
        self.close(bank.best_rate_with_repeats("S", "T"), 0.5)
        self.assertEqual(len(bank.find_gain_loop()), n + 1)

    def test_both_exchanges_read_backward(self):
        for phase in (1, 2, 3, 4):
            bank = CurrencyConverter("M:A:2,B:M:4", phase=phase)
            self.close(bank.getRate("A", "B"), 0.125 if phase > 1 else None)
            self.close(bank.getRate("B", "A"), 8.0 if phase > 1 else None)
            one_way = CurrencyConverter("M:A:2,B:M:4", phase=phase, allow_inverse=False)
            self.assertIsNone(one_way.getRate("A", "B"))

    def test_opposite_entry_that_arrives_later_replaces_the_inverse(self):
        for phase in (2, 3, 4):
            bank = CurrencyConverter("A:B:0.5,B:C:1", phase=phase)
            self.close(bank.getRate("C", "A"), 2.0)
            bank.set_rate("B", "A", 1.5)
            self.close(bank.getRate("B", "A"), 1.5)
            self.close(bank.getRate("C", "A"), 1.5)
            self.close(bank.getRate("A", "C"), 0.5)

    def test_composed_and_decomposed_codes_differ(self):
        bank = CurrencyConverter([("\u00e9", "B", 2.0)])
        self.assertIsNone(bank.getRate("e\u0301", "B"))


if __name__ == "__main__":
    unittest.main()
