import random
import unittest
from decimal import Decimal

from solution import (
    ReserveAccount,
    calculate_reserve,
    parse_input,
    reserve_by_source,
    reserve_rounded_per_source,
    single_reserve,
    solve,
)

POLICIES = {
    "subscriptions": (3, 750),
    "advertising": (6, 1200),
    "charity": (0, 0),
    "default": (5, 1000),
}
POLICY_TEXT = (
    "4\nsubscriptions 3 750\nadvertising 6 1200\ncharity 0 0\ndefault 5 1000\n"
)


def text_for(volume_lines, policy_text=POLICY_TEXT):
    body = "".join(line + "\n" for line in volume_lines)
    return f"{len(volume_lines)}\n{body}{policy_text}"


def money(value):
    return Decimal(value)


def brute(volume, policies):
    """Work in ten-thousandths of a cent, using integers only.

    volume: list of (source, amount in cents). policies: source ->
    (rate in basis points, maximum in cents).
    Returns (total rounded once, total rounded per source), both in cents.
    """
    names = sorted({source for source, _ in volume})
    once = 0
    each = 0
    for name in names:
        amount = sum(a for source, a in volume if source == name)
        rate, cap = policies[name] if name in policies else policies["default"]
        held = amount * rate
        if held > cap * 10_000:
            held = cap * 10_000
        once += held
        each += (held + 5_000) // 10_000
    return (once + 5_000) // 10_000, each


def cents_text(cents):
    return f"{cents // 100}.{cents % 100:02d}"


class BaseProblem(unittest.TestCase):
    def test_source_example(self):
        text = text_for(["subscriptions 10000", "charity 2000"])
        self.assertEqual(solve(text), "300.00")

    def test_my_examples(self):
        self.assertEqual(solve(text_for(["sales 1000"])), "50.00")
        self.assertEqual(
            solve(text_for(["subscriptions 100000", "advertising 100000"])), "1950.00"
        )
        self.assertEqual(solve(text_for(["sales 30000", "events 30000"])), "2000.00")

    def test_function_returns_decimal_with_two_places(self):
        result = calculate_reserve({"subscriptions": 10000, "charity": 2000}, POLICIES)
        self.assertEqual(str(result), "300.00")

    def test_maximum_boundary(self):
        self.assertEqual(calculate_reserve({"x": "19999.80"}, POLICIES), money("999.99"))
        self.assertEqual(calculate_reserve({"x": 20000}, POLICIES), money("1000.00"))
        self.assertEqual(calculate_reserve({"x": "20000.20"}, POLICIES), money("1000.00"))

    def test_zero_maximum_is_a_real_limit(self):
        policies = {"a": (10, 0), "default": (5, 1000)}
        self.assertEqual(calculate_reserve({"a": 500}, policies), money("0.00"))

    def test_zero_amount_and_empty_volume(self):
        self.assertEqual(calculate_reserve({}, POLICIES), money("0.00"))
        self.assertEqual(solve(text_for([])), "0.00")
        self.assertEqual(solve(text_for(["sales 0"])), "0.00")
        self.assertEqual(f"{single_reserve(Decimal('-0'), 5, 1):f}", "0.00")

    def test_names_are_case_sensitive(self):
        self.assertEqual(calculate_reserve({"Charity": 100}, POLICIES), money("5.00"))

    def test_volume_source_named_default(self):
        self.assertEqual(calculate_reserve({"default": 100}, POLICIES), money("5.00"))

    def test_half_cent_rounds_up(self):
        self.assertEqual(calculate_reserve({"x": "0.10"}, POLICIES), money("0.01"))
        # Binary floating point prints 2.67 here.
        self.assertEqual(calculate_reserve({"x": 53.5}, POLICIES), money("2.68"))
        # Round-half-even would give 0.02.
        self.assertEqual(calculate_reserve({"x": "0.50"}, POLICIES), money("0.03"))

    def test_round_once_at_the_end(self):
        volume = {"a": "0.10", "b": "0.10"}
        self.assertEqual(calculate_reserve(volume, POLICIES), money("0.01"))
        self.assertEqual(reserve_rounded_per_source(volume, POLICIES), money("0.02"))

    def test_fractional_rate_and_maximum(self):
        policies = {"default": ("2.5", "10.01")}
        self.assertEqual(calculate_reserve({"x": 100}, policies), money("2.50"))
        self.assertEqual(calculate_reserve({"x": 10000}, policies), money("10.01"))

    def test_large_values_stay_exact(self):
        big = "1" + "0" * 40 + "1"
        policies = {"default": (100, big + "0")}
        self.assertEqual(f"{calculate_reserve({'x': big}, policies):f}", big + ".00")

    def test_repeated_volume_source_is_summed_before_the_maximum(self):
        text = text_for(["sales 15000", "sales 15000"])
        self.assertEqual(solve(text), "1000.00")
        volume, _ = parse_input(text)
        self.assertEqual(volume, {"sales": 30000})

    def test_blank_lines_are_ignored(self):
        self.assertEqual(solve("\n1\n\nsales 100\n1\ndefault 5 1000\n\n"), "5.00")


class Validation(unittest.TestCase):
    def test_missing_default(self):
        with self.assertRaises(ValueError):
            calculate_reserve({"a": 1}, {"a": (1, 1)})
        with self.assertRaises(ValueError):
            solve("1\na 1\n1\na 1 1\n")
        with self.assertRaises(ValueError):
            ReserveAccount({})

    def test_bad_values(self):
        for bad in (-1, "-1", "nan", "inf", "1e3", "1_000", "", "1.2.3", ".",
                    "\u0661", float("nan"), float("inf"), Decimal("-0.01"), None, True):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    calculate_reserve({"a": bad}, POLICIES)
                with self.assertRaises(ValueError):
                    calculate_reserve({}, {"default": (bad, 1)})
                with self.assertRaises(ValueError):
                    calculate_reserve({}, {"default": (1, bad)})

    def test_bad_input_text(self):
        bad_inputs = [
            "",
            "-1\n1\ndefault 5 1000\n",
            "\u0661\nsales 1\n1\ndefault 5 1000\n",
            "100001\n",
            "2\nsales 1\n1\ndefault 5 1000\n",
            "1\nsales 1\n2\ndefault 5 1000\n",
            "1\nsales 1\n1\ndefault 5 1000\nextra 1 1\n",
            "1\nsales -5\n1\ndefault 5 1000\n",
            "0\n1\ndefault x 1000\n",
            "0\n2\ndefault 5 1000\ndefault 6 1000\n",
        ]
        for text in bad_inputs:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_input(text)


class Variants(unittest.TestCase):
    def test_single_reserve(self):
        self.assertEqual(single_reserve(10000, 3, 750), money("300.00"))
        self.assertEqual(single_reserve(100000, 3, 750), money("750.00"))
        self.assertEqual(single_reserve("0.10", 5, 1), money("0.01"))

    def test_breakdown(self):
        got = reserve_by_source({"subscriptions": 10000, "sales": 100000}, POLICIES)
        self.assertEqual(got, {"subscriptions": money("300.00"), "sales": money("1000.00")})

    def test_account_updates(self):
        account = ReserveAccount(POLICIES)
        self.assertEqual(account.total(), money("0.00"))
        self.assertEqual(account.add_volume("sales", 15000), money("750.00"))
        self.assertEqual(account.add_volume("sales", 15000), money("1000.00"))
        self.assertEqual(account.refund("sales", 20000), money("500.00"))
        self.assertEqual(account.add_volume("charity", 100), money("500.00"))
        self.assertEqual(account.set_policy("default", 1, 1000), money("100.00"))
        self.assertEqual(account.set_policy("sales", 2, 1000), money("200.00"))
        self.assertEqual(account.set_policy("default", 9, 1000), money("200.00"))
        self.assertEqual(account.set_policy("unused", 9, 1000), money("200.00"))

    def test_account_default_named_source_follows_default(self):
        account = ReserveAccount(POLICIES)
        account.add_volume("default", 100)
        self.assertEqual(account.set_policy("default", 10, 1000), money("10.00"))

    def test_account_bad_refund(self):
        account = ReserveAccount(POLICIES)
        account.add_volume("a", 10)
        for source, amount in (("a", 11), ("b", 1), ("a", -1)):
            with self.assertRaises(ValueError):
                account.refund(source, amount)
        self.assertEqual(account.total(), money("0.50"))
        self.assertEqual(account.refund("b", 0), money("0.50"))
        self.assertEqual(account.refund("a", 10), money("0.00"))


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(63)
        names = ["a", "b", "c", "default", "sales"]
        for _ in range(600):
            policies = {"default": (rng.randint(0, 900), rng.randint(0, 300))}
            for name in rng.sample(["a", "b", "c"], rng.randint(0, 3)):
                policies[name] = (rng.randint(0, 900), rng.randint(0, 300))
            volume = [(rng.choice(names), rng.randint(0, 5000))
                      for _ in range(rng.randint(0, 8))]
            once, each = brute(volume, policies)
            policy_lines = "".join(
                f"{n} {cents_text(r)} {cents_text(c)}\n" for n, (r, c) in policies.items()
            )
            text = text_for([f"{n} {cents_text(a)}" for n, a in volume],
                            f"{len(policies)}\n{policy_lines}")
            self.assertEqual(solve(text), cents_text(once), text)

            summed, parsed = parse_input(text)
            self.assertEqual(reserve_rounded_per_source(summed, parsed),
                             money(cents_text(each)), text)

            account = ReserveAccount({"default": (0, 0)})
            for name, amount in volume:
                account.add_volume(name, cents_text(amount))
            for name, (rate, cap) in policies.items():
                account.set_policy(name, cents_text(rate), cents_text(cap))
            self.assertEqual(account.total(), money(cents_text(once)), text)


class Scale(unittest.TestCase):
    def test_full_size_input(self):
        count = 100_000
        volume = [f"s{i} 100" for i in range(count)]
        policy_text = f"{count}\ndefault 5 1000\n" + "".join(
            f"s{i} 1 1000\n" for i in range(count - 1)
        )
        # 99999 named sources give 1 each, and the last one gives 5.
        self.assertEqual(solve(text_for(volume, policy_text)), "100004.00")


class Adversarial(unittest.TestCase):
    def test_rounding_methods_differ_by_at_most_half_the_source_count(self):
        # Every source lands on an exact half cent, the worst case.
        for count in range(1, 8):
            volume = {f"s{i}": "0.10" for i in range(count)}
            gap = reserve_rounded_per_source(volume, POLICIES) - calculate_reserve(
                volume, POLICIES
            )
            self.assertEqual(gap, money(cents_text(count // 2)))

    def test_bare_decimal_point_forms(self):
        self.assertEqual(solve("1\nx .5\n1\ndefault 100. 9\n"), "0.50")

    def test_non_ascii_and_huge_text(self):
        for bad in ("\uff11\uff10", "9" * 5000):
            with self.subTest(bad=bad[:5]), self.assertRaises(ValueError):
                solve(text_for([f"sales {bad}"]))


if __name__ == "__main__":
    unittest.main()
