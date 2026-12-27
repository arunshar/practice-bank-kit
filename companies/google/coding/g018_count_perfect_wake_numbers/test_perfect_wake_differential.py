"""Try every ordered choice of distinct nonzero digits, keep those that pass a direct neighbor check, and count from that list."""
from __future__ import annotations

import bisect
import random
import unittest
from itertools import permutations

SEED = 20261211

NO_VALLEY = "no_valley"
PEAKS_ONLY = "peaks_only"


def digits_pass(rule, digits):
    """Check every interior digit of a digit sequence against its two neighbors.

    Under the no-valley rule an interior digit may not be below both neighbors.
    Under the peaks-only rule an interior digit must be above both neighbors.
    """
    for i in range(1, len(digits) - 1):
        a, b, c = digits[i - 1], digits[i], digits[i + 1]
        if rule == NO_VALLEY:
            if b < a and b < c:
                return False
        elif not (b > a and b > c):
            return False
    return True


def oracle_is(n, rule=NO_VALLEY):
    """Read the decimal digits of n and apply the three rules from question.md directly."""
    if n <= 0:
        return False
    digits = [int(ch) for ch in str(n)]
    if 0 in digits or len(set(digits)) != len(digits):
        return False
    return digits_pass(rule, digits)


_TABLES = {}


def oracle_table(rule):
    """List every perfect number under the rule, sorted.

    A perfect number has distinct nonzero digits, so it is an ordered choice of
    one to nine digits from 1 to 9. The loop tries every such choice.
    """
    if rule not in _TABLES:
        found = []
        for k in range(1, 10):
            for p in permutations(range(1, 10), k):
                if digits_pass(rule, p):
                    found.append(int("".join(map(str, p))))
        found.sort()
        _TABLES[rule] = found
    return _TABLES[rule]


def oracle_count(n, rule):
    return bisect.bisect_right(oracle_table(rule), n)


def oracle_range(lo, hi, rule):
    if hi < lo:
        return 0
    table = oracle_table(rule)
    return bisect.bisect_right(table, hi) - bisect.bisect_left(table, lo)


def oracle_exact_k(k, rule):
    if k <= 0:
        return 0
    return sum(1 for x in oracle_table(rule) if len(str(x)) == k)


def oracle_generate(limit, rule):
    return [x for x in oracle_table(rule) if x <= limit]


def random_any_n(rng, table):
    """Any integer, from negative to far above the largest perfect number."""
    kind = rng.randrange(6)
    if kind == 0:
        return rng.randint(-5, 400)
    if kind == 1:
        return rng.randint(1, 10**6)
    if kind == 2:
        return rng.choice(table) + rng.randint(-1, 1)
    if kind == 3:
        width = rng.randint(1, 12)
        return rng.randint(10 ** (width - 1), 10**width - 1)
    if kind == 4:
        return int("".join(map(str, rng.sample(range(1, 10), rng.randint(1, 9)))))
    return rng.randint(10**9, 10**19)


def random_small_n(rng, table):
    """An integer with at most five digits, which keeps the counting calls fast."""
    kind = rng.randrange(4)
    if kind == 0:
        return rng.randint(-5, 150)
    if kind == 1:
        return rng.randint(1, 99999)
    if kind == 2:
        small = [x for x in table if x < 100000]
        return rng.choice(small) + rng.randint(-1, 1)
    return int("".join(map(str, rng.sample(range(1, 10), rng.randint(1, 5)))))


class PerfectWakeDifferential(unittest.TestCase):
    def same(self, label, got, want, inp):
        if got != want:
            if isinstance(want, list) and isinstance(got, list):
                first = next(
                    (i for i, (g, w) in enumerate(zip(got, want)) if g != w),
                    min(len(got), len(want)),
                )
                self.fail(
                    f"{label} seed {SEED} {inp!r}: got {len(got)} items, want {len(want)}, "
                    f"first difference at index {first}"
                )
            self.fail(f"{label} seed {SEED} {inp!r}: got {got!r}, want {want!r}")

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        rules = [
            (NO_VALLEY, solution.RULE_NO_VALLEY),
            (PEAKS_ONLY, solution.RULE_PEAKS_ONLY),
        ]
        self.same("rule name", solution.RULE_NO_VALLEY, NO_VALLEY, "RULE_NO_VALLEY")
        self.same("rule name", solution.RULE_PEAKS_ONLY, PEAKS_ONLY, "RULE_PEAKS_ONLY")
        checked += 2

        # Hand-picked checker samples, including every example in question.md.
        checker_samples = [
            -5, 0, 1, 7, 9, 10, 11, 12, 21, 23, 98, 99, 100, 101, 121, 123, 135, 196,
            212, 315, 320, 321, 531, 914, 919, 1546, 1234, 4321, 12463, 34321,
            123498765, 123456789, 987654321, 198765432, 1234567891, 9876543210, 10**18,
        ]
        for n in checker_samples:
            self.same("is_perfect_wake default", solution.is_perfect_wake(n), oracle_is(n), n)
            checked += 1
            for name, sol_rule in rules:
                got = solution.is_perfect_wake(n, sol_rule)
                self.same(f"is_perfect_wake {name}", got, oracle_is(n, name), n)
                checked += 1
        with self.assertRaises(ValueError):
            solution.is_perfect_wake(12, "nope")
        checked += 1

        no_valley_table = oracle_table(NO_VALLEY)
        tables = {NO_VALLEY: no_valley_table, PEAKS_ONLY: oracle_table(PEAKS_ONLY)}
        self.same("TOTAL_NO_VALLEY", solution.TOTAL_NO_VALLEY, len(no_valley_table), "TOTAL_NO_VALLEY")
        checked += 1

        # Hand-picked counting samples. The record fixes [1, 9999] at 1425.
        self.same("count 9999", solution.count_perfect_wake(9999), 1425, 9999)
        checked += 1
        small_counts = [-3, 0, 1, 2, 9, 10, 11, 12, 99, 100, 123, 999, 1000, 4321, 9999, 10000, 98764, 98765]
        large_counts = [123456788, 123456789, 987654320, 987654321, 987654322, 10**9, 10**18]
        for n in small_counts:
            self.same("count default", solution.count_perfect_wake(n), oracle_count(n, NO_VALLEY), n)
            checked += 1
        for name, sol_rule in rules:
            for n in small_counts + large_counts:
                got = solution.count_perfect_wake(n, sol_rule)
                self.same(f"count {name}", got, oracle_count(n, name), n)
                checked += 1

        range_samples = [(10, 5), (0, 9), (-5, 3), (-5, -1), (1, 1), (196, 196), (1546, 1546),
                         (5, 5), (10, 99), (100, 999), (987654321, 987654321), (1, 10**18)]
        for lo, hi in range_samples:
            self.same("range default", solution.count_perfect_wake_range(lo, hi),
                      oracle_range(lo, hi, NO_VALLEY), (lo, hi))
            checked += 1
            for name, sol_rule in rules:
                got = solution.count_perfect_wake_range(lo, hi, sol_rule)
                self.same(f"range {name}", got, oracle_range(lo, hi, name), (lo, hi))
                checked += 1

        for k in range(-2, 12):
            self.same("exactly k default", solution.count_exactly_k_digits(k),
                      oracle_exact_k(k, NO_VALLEY), k)
            self.same("exactly k closed", solution.count_exactly_k_digits_closed(k),
                      oracle_exact_k(k, NO_VALLEY), k)
            got = solution.count_exactly_k_digits(k, solution.RULE_PEAKS_ONLY)
            self.same(f"exactly k {PEAKS_ONLY}", got, oracle_exact_k(k, PEAKS_ONLY), k)
            checked += 3

        for limit in (-1, 0, 1, 9, 10, 99, 100, 5000, 987654320, 987654321, 10**18):
            self.same("generate default", solution.generate_perfect_wake(limit),
                      oracle_generate(limit, NO_VALLEY), limit)
            checked += 1
            for name, sol_rule in rules:
                got = solution.generate_perfect_wake(limit, sol_rule)
                self.same(f"generate {name}", got, oracle_generate(limit, name), limit)
                checked += 1

        # Random cases. The counting calls mostly use n with at most five digits,
        # and every eighth round uses an n of any size. The loop runs at least
        # 80 rounds so the random part is not crowded out by the samples above.
        rounds = 0
        while checked < 500 or rounds < 80:
            rounds += 1
            name, sol_rule = rng.choice(rules)
            use_default = name == NO_VALLEY and rng.random() < 0.5
            table = tables[name]

            def call(fn, *args):
                return fn(*args) if use_default else fn(*args, sol_rule)

            for _ in range(3):
                n = random_any_n(rng, table)
                self.same(f"is_perfect_wake {name}", call(solution.is_perfect_wake, n),
                          oracle_is(n, name), n)
                checked += 1

            n = random_any_n(rng, table) if rounds % 8 == 0 else random_small_n(rng, table)
            self.same(f"count {name}", call(solution.count_perfect_wake, n),
                      oracle_count(n, name), n)
            checked += 1

            lo = random_small_n(rng, table)
            hi = lo + rng.randint(-3, 5000)
            self.same(f"range {name}", call(solution.count_perfect_wake_range, lo, hi),
                      oracle_range(lo, hi, name), (lo, hi))
            checked += 1

            limit = random_any_n(rng, table) if rounds % 8 == 4 else random_small_n(rng, table)
            self.same(f"generate {name}", call(solution.generate_perfect_wake, limit),
                      oracle_generate(limit, name), limit)
            checked += 1

            k = rng.randint(-2, 6)
            self.same(f"exactly k {name}", call(solution.count_exactly_k_digits, k),
                      oracle_exact_k(k, name), k)
            checked += 1
            k = rng.randint(-3, 12)
            self.same("exactly k closed", solution.count_exactly_k_digits_closed(k),
                      oracle_exact_k(k, NO_VALLEY), k)
            checked += 1


if __name__ == "__main__":
    unittest.main()
