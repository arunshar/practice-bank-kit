import math
import random
import unittest
from fractions import Fraction

from solution import (
    RateBook,
    convert_queries,
    find_conflict,
    max_amount,
    max_amount_with_reuse,
    solve,
)

SOURCE_TEXT = "2\nUSD EUR 0.9\nEUR JPY 160\n3\n10 USD JPY\n320 JPY USD\n5 USD GBP\n"
TRIANGLE = [("A", "B", 2), ("B", "C", 3), ("A", "C", 5)]


# ---------- exact reference answers, by plain enumeration ----------

def expand(rates, two_way):
    """Return directed exact rates."""
    result = [(a, b, Fraction(r)) for a, b, r in rates]
    if two_way:
        result += [(b, a, 1 / Fraction(r)) for a, b, r in rates]
    return result


def linked(edges, start):
    seen, grew = {start}, True
    while grew:
        grew = False
        for a, b, _ in edges:
            if a in seen and b not in seen:
                seen.add(b)
                grew = True
    return seen


def chains(edges, node, target, seen, product):
    """Yield the product of every chain that never repeats a currency."""
    if node == target:
        yield product
        return
    for a, b, rate in edges:
        if a == node and b not in seen:
            yield from chains(edges, b, target, seen | {b}, product * rate)


def brute_max(rates, amount, source, target, two_way):
    edges = expand(rates, two_way)
    known = {code for a, b, _ in edges for code in (a, b)}
    if source not in known or target not in known:
        return -1.0
    found = list(chains(edges, source, target, {source}, Fraction(1)))
    return float(max(found) * Fraction(amount)) if found else -1.0


def brute_reuse(rates, amount, source, target, two_way):
    single = brute_max(rates, amount, source, target, two_way)
    if single == -1.0:
        return single
    edges = expand(rates, two_way)
    for start in linked(edges, source):
        if target not in linked(edges, start):
            continue
        for a, b, rate in edges:
            if a == start and any(p > 1 for p in chains(edges, b, start, {b}, rate)):
                return math.inf
    return single


def random_rates(rng, pool):
    codes = "ABCDE"[: rng.randint(2, 5)]
    count = rng.randint(1, 7)
    return codes, [(rng.choice(codes), rng.choice(codes), rng.choice(pool)) for _ in range(count)]


def agreeing_rates(rng):
    """Return hidden unit values and rates that all follow from them."""
    codes = [f"C{i}" for i in range(rng.randint(2, 9))]
    value = {code: rng.uniform(0.01, 100) for code in codes}
    rates = []
    for _ in range(rng.randint(1, 10)):
        a, b = rng.choice(codes), rng.choice(codes)
        rates.append((a, b, value[a] / value[b]))
    return codes, value, rates


def with_book(rates, queries):
    book = RateBook()
    for a, b, rate in rates:
        book.add_rate(a, b, rate)
    return [book.convert(*query) for query in queries]


class Base(unittest.TestCase):
    def close(self, got, want, msg=None):
        if want in (-1.0, math.inf):
            self.assertEqual(got, want, msg)
        else:
            self.assertTrue(math.isclose(got, want, rel_tol=1e-9), (got, want, msg))

    def check_both(self, rates, queries, expected):
        for way in (convert_queries, with_book):
            got = way(rates, queries)
            self.assertEqual(len(got), len(expected))
            for g, w in zip(got, expected):
                self.close(g, w, way.__name__)


class TestBase(Base):
    def test_source_example(self):
        self.assertEqual(solve(SOURCE_TEXT), "1440.0\n2.2222222222\n-1")
        self.check_both(
            [("USD", "EUR", 0.9), ("EUR", "JPY", 160)],
            [(10, "USD", "JPY"), (320, "JPY", "USD"), (5, "USD", "GBP"), (1, "USD", "JPY")],
            [1440.0, 20 / 9, -1.0, 144.0],
        )

    def test_bank_examples(self):
        self.check_both([("A", "B", 2), ("C", "D", 5)], [(3, "A", "D")], [-1.0])
        self.check_both([("A", "B", 2)], [(7, "A", "A"), (7, "Z", "Z")], [7.0, -1.0])
        self.check_both([("A", "B", 4), ("C", "B", 8)], [(6, "A", "C")], [3.0])

    def test_unknown_on_either_side(self):
        self.check_both([("A", "B", 2)], [(1, "Z", "A"), (1, "A", "Z"), (1, "a", "B")], [-1.0] * 3)

    def test_empty_lists(self):
        self.assertEqual(convert_queries([], []), [])
        self.assertEqual(convert_queries([], [(1, "A", "A")]), [-1.0])
        self.assertEqual(convert_queries([("A", "B", 1)], []), [])

    def test_repeated_reversed_and_self_rates(self):
        rates = [("A", "B", 4), ("A", "B", 4), ("B", "A", 0.25), ("A", "A", 1), ("S", "S", 1)]
        self.check_both(rates, [(2, "A", "B"), (2, "B", "A"), (3, "S", "S")], [8.0, 0.5, 3.0])

    def test_long_chain_with_huge_running_total(self):
        half = 5000
        rates = [(f"N{i}", f"N{i + 1}", 1e9) for i in range(half)]
        rates += [(f"N{i + 1}", f"N{i}", 1e9) for i in range(half, 2 * half)]
        ends = [(5, "N0", f"N{2 * half}"), (5, f"N{2 * half}", "N0"), (1, "N0", "N1")]
        self.check_both(rates, ends, [5.0, 5.0, 1e9])

    def test_answer_outside_the_double_range(self):
        rates = [(f"N{i}", f"N{i + 1}", 1e9) for i in range(40)]
        for way in (convert_queries, with_book):
            with self.assertRaises(OverflowError):
                way(rates, [(1, "N0", "N40")])
            self.assertEqual(way(rates, [(1, "N40", "N0")]), [0.0])

    def test_full_size_input(self):
        n = 10_000
        rates = [(f"N{i}", f"N{i + 1}", 2.0 if i % 2 else 0.5) for i in range(n)]
        queries = [(i + 1, f"N{i}", f"N{n - i}") for i in range(n)]
        # An even index has value 1 and an odd index has value 2, in units of N0.
        for got, (amount, a, b) in zip(convert_queries(rates, queries), queries):
            worth = [2.0 if int(code[1:]) % 2 else 1.0 for code in (a, b)]
            self.close(got, amount * worth[0] / worth[1])

    def test_random_agreeing_rates(self):
        rng = random.Random(14)
        linked_count = 0
        for _ in range(500):
            codes, value, rates = agreeing_rates(rng)
            edges = expand(rates, True)
            known = {code for a, b, _ in edges for code in (a, b)}
            queries, expected = [], []
            for a in codes:
                reachable = linked(edges, a) if a in known else set()
                for b in codes:
                    amount = rng.uniform(0.1, 1000)
                    queries.append((amount, a, b))
                    ok = b in reachable
                    linked_count += ok
                    expected.append(amount * value[a] / value[b] if ok else -1.0)
            self.check_both(rates, queries, expected)
        self.assertGreater(linked_count, 1000)

    def test_bad_input(self):
        good = ("A", "B", 1.0)
        for bad in (0, -1, math.nan, math.inf, True, "1", None, 10**400):
            with self.subTest(number=str(bad)[:20]):
                with self.assertRaises(ValueError):
                    convert_queries([("A", "B", bad)], [])
                with self.assertRaises(ValueError):
                    convert_queries([good], [(bad, "A", "B")])
        for bad in ("", "A B", " ", None, 3):
            with self.subTest(code=bad):
                with self.assertRaises(ValueError):
                    convert_queries([(bad, "B", 1.0)], [])
                with self.assertRaises(ValueError):
                    convert_queries([good], [(1, "A", bad)])
        for bad in (("A", "B"), "AB1", ("A", "B", 1, 1), None):
            with self.subTest(triple=bad), self.assertRaises(ValueError):
                convert_queries([bad], [])


class TestText(Base):
    def test_blank_lines_and_number_forms(self):
        self.assertEqual(solve("\n1\n\n A  B 5e-1 \n1\n.5 A B\n\n"), "0.25")

    def test_output_forms(self):
        self.assertEqual(solve("1\nA B 3\n2\n1 A A\n1 B A"), "1.0\n0.3333333333")
        self.assertEqual(solve("1\nA B 100\n1\n10 A B"), "1000.0")
        self.assertEqual(solve("1\nA B 1e-12\n1\n1 A B"), "0.0")

    def test_bad_text(self):
        bad = [
            "", "0\n1\n1 A B", "1\nA B 1", "1\nA B 1\n0", "1\nA B 1\n2\n1 A B",
            "1\nA B 1\n1\n1 A B\n1 A B", "2\nA B 1\n1\n1 A B", "1\nA B\n1\n1 A B",
            "-1\nA B 1\n1\n1 A B", "1\nA B nan\n1\n1 A B", "1\nA B 1_0\n1\n1 A B",
            "\u0661\nA B 1\n1\n1 A B", "1\nA B \u0661\n1\n1 A B", "1\nA B 1\n1\n0 A B",
            "1\nA B 1\n1\nA B 1", "1 1\nA B 1\n1\n1 A B",
        ]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)


class TestRateBook(Base):
    def test_answers_change_as_rates_arrive(self):
        book = RateBook()
        self.assertEqual(book.convert(1, "A", "A"), -1.0)
        self.assertIs(book.add_rate("A", "B", 2), True)
        self.assertIs(book.add_rate("C", "D", 5), True)
        self.assertEqual(book.convert(1, "A", "D"), -1.0)
        self.assertIs(book.add_rate("D", "B", 4), True)
        self.close(book.convert(6, "A", "D"), 3.0)
        self.close(book.convert(1, "C", "A"), 10.0)
        self.assertIs(book.add_rate("C", "A", 10), False)

    def test_conflict_changes_nothing(self):
        book = RateBook()
        book.add_rate("A", "B", 2)
        with self.assertRaises(ValueError):
            book.add_rate("B", "A", 2)
        with self.assertRaises(ValueError):
            book.add_rate("Z", "Z", 2)
        self.close(book.convert(1, "A", "B"), 2.0)
        self.assertEqual(book.convert(1, "Z", "Z"), -1.0)
        self.assertIs(book.add_rate("Z", "Z", 1), True)
        self.assertIs(book.add_rate("Z", "Z", 1), False)

    def test_bad_input(self):
        book = RateBook()
        for args in (("", "B", 1), ("A", "B", 0), ("A", "B", True)):
            with self.assertRaises(ValueError):
                book.add_rate(*args)
        for args in ((0, "A", "B"), (1, "", "B"), (1, "A", None)):
            with self.assertRaises(ValueError):
                book.convert(*args)


class TestConflict(Base):
    def test_cases(self):
        self.assertIsNone(find_conflict([]))
        self.assertEqual(find_conflict(TRIANGLE), 2)
        self.assertIsNone(find_conflict(TRIANGLE[:2] + [("C", "A", 1 / 6)]))
        self.assertEqual(find_conflict([("X", "Y", 1), ("A", "A", 2), ("Y", "X", 3)]), 1)

    def test_tolerance(self):
        self.assertIsNone(find_conflict([("A", "B", 1.0), ("A", "B", 1 + 1e-10)]))
        self.assertEqual(find_conflict([("A", "B", 1.0), ("A", "B", 1 + 1e-8)]), 1)

    def test_very_different_rates(self):
        self.assertEqual(find_conflict([("A", "B", 1e-300), ("A", "B", 1e300)]), 1)

    def test_malformed_rate_after_a_conflict_still_raises(self):
        with self.assertRaises(ValueError):
            find_conflict(TRIANGLE + [("A", "B", 0)])

    def test_random_against_loops(self):
        rng = random.Random(15)
        hits = 0
        for _ in range(600):
            _, rates = random_rates(rng, [0.5, 1.0, 2.0])
            want = None
            for i in range(len(rates)):
                edges = expand(rates[: i + 1], True)
                if any(p != 1 for a, b, r in edges for p in chains(edges, b, a, {b}, r)):
                    want = i
                    break
            hits += want is not None
            self.assertEqual(find_conflict(rates), want, rates)
        self.assertGreater(hits, 100)


class TestMaximum(Base):
    def both(self, rates, source, target, two_way, once, reuse, amount=1):
        self.close(max_amount(rates, amount, source, target, two_way), once)
        self.close(max_amount_with_reuse(rates, amount, source, target, two_way), reuse)

    def test_bank_examples(self):
        self.both(TRIANGLE, "A", "C", True, 6, math.inf)
        self.both(TRIANGLE[:2] + [("A", "C", 6)], "A", "C", True, 6, 6)
        self.both(TRIANGLE, "A", "C", False, 6, 6)
        self.both([("A", "B", 2), ("B", "A", 0.6), ("B", "C", 1)], "A", "C", False, 2, math.inf)

    def test_two_way_is_the_default(self):
        self.assertEqual(max_amount([("A", "B", 2)], 6, "B", "A"), 3.0)
        self.assertEqual(max_amount_with_reuse([("A", "B", 2)], 6, "B", "A"), 3.0)
        self.both([("A", "B", 2)], "B", "A", False, -1.0, -1.0)

    def test_amount_scales_the_answer(self):
        self.both(TRIANGLE, "A", "C", False, 60, 60, amount=10)

    def test_poor_first_exchange_can_win(self):
        self.both([("A", "B", 0.9), ("A", "C", 0.5), ("C", "B", 3)], "A", "B", False, 1.5, 1.5)

    def test_same_and_unknown_currency(self):
        self.both([("A", "B", 2)], "A", "A", True, 1, 1)
        self.both([("A", "B", 2)], "Z", "Z", True, -1.0, -1.0)
        self.both([("A", "B", 2)], "A", "Z", True, -1.0, -1.0)
        self.both([("A", "B", 2)], "Z", "A", True, -1.0, -1.0)
        self.both([("A", "B", 2), ("B", "A", 1)], "A", "A", False, 1, math.inf)

    def test_gain_loop_that_does_not_matter(self):
        self.both([("A", "B", 2), ("X", "X", 3)], "A", "B", True, 2, 2)
        # The loop X, Y can be reached from A, but it never leads to B.
        rates = [("A", "B", 2), ("A", "X", 1), ("X", "Y", 2), ("Y", "X", 1)]
        self.both(rates, "A", "B", False, 2, 2)
        self.both(rates, "B", "Y", False, -1.0, -1.0)

    def test_break_even_loops(self):
        for r in (0.1, 0.3, 7.0, 1234.567):
            self.both([("A", "B", r), ("B", "A", 1 / r), ("B", "C", 1)], "A", "C", False, r, r)

    def test_rounded_break_even_loops(self):
        # A rounded 1 / r can make a loop look slightly better than 1.
        rng = random.Random(19)
        for _ in range(300):
            values = [rng.uniform(0.01, 100) for _ in range(4)]
            rates = [(f"N{i}", f"N{(i + 1) % 4}", values[i] / values[(i + 1) % 4]) for i in range(4)]
            want = values[0] / values[2]
            self.both(rates, "N0", "N2", False, want, want)

    def test_small_gain_is_found(self):
        rates = [("A", "B", 1.00001), ("B", "A", 1.0)]
        self.both(rates, "A", "B", False, 1.00001, math.inf)

    def test_long_break_even_ring(self):
        # The powers of 2 are exact, so the whole ring multiplies to exactly 1.
        rng = random.Random(18)
        for half in (500, 5000):
            up = [2.0 ** rng.randint(0, 29) for _ in range(half)]
            down = [1 / rate for rate in up]
            rng.shuffle(down)
            n = 2 * half
            steps = up + down
            ring = [(f"N{i}", f"N{(i + 1) % n}", rate) for i, rate in enumerate(steps)]
            self.both(ring, "N0", f"N{n - 1}", False, 1 / steps[-1], 1 / steps[-1])
            # One part in a million more on a single exchange makes the ring gain.
            ring[half] = (*ring[half][:2], ring[half][2] * (1 + 1e-6))
            self.assertEqual(max_amount_with_reuse(ring, 1, "N0", "N1", False), math.inf)

    def test_choices_near_a_power_of_two(self):
        # A comparison that reads only the exponent or only the fraction fails here.
        below, above = math.nextafter(2.0, 0.0), math.nextafter(2.0, 3.0)
        for low, high in ((below, 2.0), (2.0, above), (1.9, 2.1), (3.9, 16.0), (0.9, 1.0)):
            for pair in ((low, high), (high, low)):
                rates = [("A", "B", rate) for rate in pair]
                self.assertEqual(max_amount(rates, 1, "A", "B", False), high)
        # A gain across a power of two must also be found.
        self.both([("A", "B", 1.5), ("B", "A", 1.0)], "A", "B", False, 1.5, math.inf)
        # A loss across a power of two is not a gain.
        self.both([("A", "B", 1.5), ("B", "A", 0.5)], "A", "B", False, 1.5, 1.5)

    def test_long_chains(self):
        n = 5000
        rates = [(f"N{i}", f"N{i + 1}", 1e9 if i < n // 2 else 1e-9) for i in range(n)]
        self.both(rates, "N0", f"N{n}", False, 1, 1)
        self.both(rates, "N0", f"N{n}", True, 1, 1)
        rates.append(("N0", "N1", 3e9))  # a second quote, so the chain search runs
        self.both(rates, "N0", f"N{n}", True, 3, math.inf)

    def test_agreeing_rates_stay_fast(self):
        rng = random.Random(16)
        value = [rng.uniform(0.1, 10) for _ in range(300)]
        rates = []
        for _ in range(3000):
            i, j = rng.randrange(300), rng.randrange(300)
            rates.append((f"C{i}", f"C{j}", value[i] / value[j]))
        rates.append(("C0", "C1", value[0] / value[1]))
        self.both(rates, "C0", "C1", True, value[0] / value[1], value[0] / value[1])

    def test_random_against_enumeration(self):
        rng = random.Random(17)
        seen = {"none": 0, "limit": 0, "inf": 0, "better": 0}
        for trial in range(2500):
            two_way = trial % 2 == 0
            pool = [0.25, 0.5, 1.0, 1.25] if trial % 4 < 3 else [0.5, 0.75, 1.0, 3.0]
            codes, rates = random_rates(rng, pool)
            source, target = rng.choice(codes), rng.choice(codes)
            amount = rng.choice([1, 2.5, 100])
            args = (rates, amount, source, target, two_way)
            once, reuse = brute_max(*args), brute_reuse(*args)
            self.close(max_amount(*args), once, args)
            self.close(max_amount_with_reuse(*args), reuse, args)
            seen["none" if once == -1 else "inf" if reuse == math.inf else "limit"] += 1
            direct = [Fraction(r) for a, b, r in rates if (a, b) == (source, target)]
            seen["better"] += bool(direct) and once > float(max(direct) * Fraction(amount))
        self.assertGreater(min(seen.values()), 50, seen)

    def test_bad_input(self):
        for function in (max_amount, max_amount_with_reuse):
            for args in (
                ([("A", "B", 0)], 1, "A", "B"),
                ([("A", "B", 1)], 0, "A", "B"),
                ([("A", "B", 1)], 0, "Z", "Z"),
                ([("A", "B", 1)], 1, "", "B"),
                ([("A", "B", 1)], 1, "A", None),
            ):
                with self.subTest(args=args), self.assertRaises(ValueError):
                    function(*args)


if __name__ == "__main__":
    unittest.main()
