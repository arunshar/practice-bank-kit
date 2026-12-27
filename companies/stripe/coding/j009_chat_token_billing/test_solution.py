import random
import unittest
from fractions import Fraction

from solution import (
    calculate_monthly_billing,
    calculate_payg_billing,
    calculate_unprorated_billing,
)

ALL_FUNCTIONS = (
    calculate_payg_billing,
    calculate_unprorated_billing,
    calculate_monthly_billing,
)


def sessions_for(user, payg_sessions, fixed_sessions, fixed_input=0, fixed_output=0):
    """Sessions where one fixed session carries every token and the rest are empty."""
    rows = [f"{user},0,0,payg"] * payg_sessions
    rows += [f"{user},0,0,fixed"] * (fixed_sessions - 1)
    return rows + [f"{user},{fixed_input},{fixed_output},fixed"]


def slow_blocks(tokens):
    """Count whole blocks by taking 100 tokens away at a time."""
    blocks = 0
    while tokens >= 100:
        tokens -= 100
        blocks += 1
    return blocks


def brute_force(sessions, prorate):
    """Rescan every session for every user, with exact fractions of a dollar."""
    rows = [row.split(",") for row in sessions]
    result = []
    for user in sorted({row[0] for row in rows}):
        mine = [row for row in rows if row[0] == user]
        fixed_rows = [row for row in mine if row[3] == "fixed"]
        dollars = Fraction(0)
        for plan in ("payg", "fixed"):
            used_in = sum(int(row[1]) for row in mine if row[3] == plan)
            used_out = sum(int(row[2]) for row in mine if row[3] == plan)
            free_in = free_out = Fraction(0)
            if plan == "fixed" and fixed_rows:
                ratio = Fraction(len(fixed_rows), len(mine)) if prorate else Fraction(1)
                dollars += 15 * ratio
                free_in, free_out = 40000 * ratio, 20000 * ratio
            dollars += Fraction(3, 100) * slow_blocks(used_in - free_in)
            dollars += Fraction(4, 100) * slow_blocks(used_out - free_out)
        cents = int(dollars * 100 + Fraction(1, 2))  # half a cent goes up
        result.append(f"{user}: ${cents // 100}.{cents % 100:02d}")
    return result


class TestExamples(unittest.TestCase):
    def test_source_payg_example(self):
        sessions = ["userA,100,120,payg", "userB,150,100,payg", "userB,100,130,payg"]
        for function in ALL_FUNCTIONS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(sessions), ["userA: $0.07", "userB: $0.14"])

    def test_source_fixed_totals(self):
        sessions = ["userC,25000,12000,fixed", "userC,20000,10000,fixed"]
        self.assertEqual(calculate_unprorated_billing(sessions), ["userC: $17.30"])
        self.assertEqual(calculate_monthly_billing(sessions), ["userC: $17.30"])

    def test_source_mixed_totals(self):
        sessions = [
            "userD,100,100,payg",
            "userD,100,100,payg",
            "userD,15000,10000,fixed",
            "userD,5100,100,fixed",
        ]
        self.assertEqual(calculate_monthly_billing(sessions), ["userD: $7.71"])
        # Level 2 alone charges the full fee, and nothing is above the allowance.
        self.assertEqual(calculate_unprorated_billing(sessions), ["userD: $15.14"])

    def test_zero_usage(self):
        sessions = ["zed,99,99,payg", "amy,0,0,fixed"]
        self.assertEqual(
            calculate_monthly_billing(sessions), ["amy: $15.00", "zed: $0.00"]
        )


class TestBlocks(unittest.TestCase):
    def test_block_edges(self):
        for tokens, blocks in ((0, 0), (99, 0), (100, 1), (199, 1), (200, 2), (299, 2)):
            with self.subTest(tokens=tokens):
                self.assertEqual(
                    calculate_payg_billing([f"u,{tokens},0,payg"]),
                    [f"u: $0.{3 * blocks:02d}"],
                )
                self.assertEqual(
                    calculate_payg_billing([f"u,0,{tokens},payg"]),
                    [f"u: $0.{4 * blocks:02d}"],
                )

    def test_tokens_are_summed_before_blocks(self):
        self.assertEqual(
            calculate_payg_billing(["u,60,0,payg", "u,60,0,payg"]), ["u: $0.03"]
        )

    def test_input_and_output_do_not_combine(self):
        self.assertEqual(calculate_payg_billing(["u,50,50,payg"]), ["u: $0.00"])

    def test_plans_do_not_combine(self):
        # Neither plan fills a block by itself. The allowance is 20,000 here.
        sessions = ["u,60,0,payg", "u,20060,0,fixed"]
        self.assertEqual(calculate_monthly_billing(sessions), ["u: $7.50"])

    def test_large_amount_has_no_separator(self):
        self.assertEqual(
            calculate_payg_billing(["u,10000000,0,payg"]), ["u: $3000.00"]
        )

    def test_very_large_count_is_exact(self):
        self.assertEqual(
            calculate_payg_billing([f"u,{10**20},0,payg"]), [f"u: ${3 * 10**16}.00"]
        )


class TestAllowance(unittest.TestCase):
    def test_overage_edges(self):
        cases = (
            (40000, 20000, "15.00"),
            (40099, 20099, "15.00"),
            (40100, 20000, "15.03"),
            (40000, 20100, "15.04"),
            (39999, 20100, "15.04"),
        )
        for used_in, used_out, dollars in cases:
            with self.subTest(used_in=used_in, used_out=used_out):
                sessions = [f"u,{used_in},{used_out},fixed"]
                self.assertEqual(calculate_monthly_billing(sessions), [f"u: ${dollars}"])
                self.assertEqual(
                    calculate_unprorated_billing(sessions), [f"u: ${dollars}"]
                )

    def test_allowance_never_covers_payg_tokens(self):
        self.assertEqual(
            calculate_unprorated_billing(["u,1000,0,payg", "u,0,0,fixed"]),
            ["u: $15.30"],
        )

    def test_unused_allowance_is_not_a_credit(self):
        # Unused input must not reduce the output overage.
        self.assertEqual(calculate_monthly_billing(["u,0,20100,fixed"]), ["u: $15.04"])


class TestProration(unittest.TestCase):
    def test_empty_sessions_count_in_the_ratio(self):
        self.assertEqual(
            calculate_monthly_billing(["u,0,0,payg", "u,0,0,fixed"]), ["u: $7.50"]
        )

    def test_fractional_allowance(self):
        # The ratio is 1/3, so 13,333 and 1/3 input tokens are included.
        for used, dollars in ((13433, "5.00"), (13434, "5.03")):
            with self.subTest(used=used):
                self.assertEqual(
                    calculate_monthly_billing(sessions_for("u", 2, 1, used)),
                    [f"u: ${dollars}"],
                )

    def test_exact_block_at_an_inexact_decimal_ratio(self):
        # 7 of 25 sessions: exactly 11,200 tokens are included, the fee is $4.20.
        self.assertEqual(
            calculate_monthly_billing(sessions_for("u", 18, 7, 11300)), ["u: $4.23"]
        )

    def test_half_cent_goes_up(self):
        # The fee is $1.875, $5.625, $9.375 and $13.125.
        for fixed, dollars in ((1, "1.88"), (3, "5.63"), (5, "9.38"), (7, "13.13")):
            with self.subTest(fixed=fixed):
                self.assertEqual(
                    calculate_monthly_billing(sessions_for("u", 8 - fixed, fixed)),
                    [f"u: ${dollars}"],
                )

    def test_below_half_a_cent_goes_down(self):
        # 1 of 7 sessions gives 214.28 cents, and 6 of 7 gives 1285.71 cents.
        self.assertEqual(
            calculate_monthly_billing(sessions_for("u", 6, 1)), ["u: $2.14"]
        )
        self.assertEqual(
            calculate_monthly_billing(sessions_for("u", 1, 6)), ["u: $12.86"]
        )

    def test_ratio_is_per_user(self):
        sessions = ["a,0,0,fixed", "b,0,0,payg", "b,0,0,fixed", "c,0,0,payg"]
        self.assertEqual(
            calculate_monthly_billing(sessions), ["a: $15.00", "b: $7.50", "c: $0.00"]
        )


class TestInputHandling(unittest.TestCase):
    def test_empty_list(self):
        for function in ALL_FUNCTIONS:
            self.assertEqual(function([]), [])

    def test_order(self):
        sessions = [f"{user},0,0,payg" for user in ("user2", "bob", "Zoe", "user10")]
        self.assertEqual(
            calculate_monthly_billing(sessions),
            ["Zoe: $0.00", "bob: $0.00", "user10: $0.00", "user2: $0.00"],
        )

    def test_prefix_ids_are_sorted_by_id(self):
        # "a!" sorts before "a:" as a finished line, so sorting the lines is wrong.
        self.assertEqual(
            calculate_monthly_billing(["a!,0,0,payg", "a,0,0,payg"]),
            ["a: $0.00", "a!: $0.00"],
        )

    def test_spaces_around_fields(self):
        self.assertEqual(
            calculate_monthly_billing(["u, 100, 100, payg", " u ,100,100,payg"]),
            ["u: $0.14"],
        )

    def test_bad_records(self):
        bad = (
            "",
            "u,1,2",
            "u,1,2,payg,extra",
            ",1,2,payg",
            "u,1,2,gold",
            "u,1,2,PAYG",
            "u,-1,2,payg",
            "u,1,-2,fixed",
            "u,+1,2,payg",
            "u,1.5,2,payg",
            "u,1_000,2,payg",
            "u,,2,payg",
            "u,\u0661\u0662,2,payg",
            "u,1\u00b2,2,payg",
        )
        for record in bad:
            for function in ALL_FUNCTIONS:
                with self.subTest(record=record, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(["ok,1,1,payg", record])

    def test_level_one_rejects_fixed(self):
        with self.assertRaises(ValueError):
            calculate_payg_billing(["u,1,1,payg", "u,1,1,fixed"])

    def test_input_is_not_changed(self):
        sessions = ["b,100,0,payg", "a,0,0,fixed"]
        calculate_monthly_billing(sessions)
        self.assertEqual(sessions, ["b,100,0,payg", "a,0,0,fixed"])


class TestRandom(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(9)
        for trial in range(400):
            limit = rng.choice((150, 5000, 30000))
            plans = rng.choice((("payg",), ("fixed",), ("payg", "fixed")))
            users = ["ann", "bo", "cy", "Dee"][: rng.randint(1, 4)]
            sessions = [
                f"{rng.choice(users)},{rng.randint(0, limit)},"
                f"{rng.randint(0, limit)},{rng.choice(plans)}"
                for _ in range(rng.randint(0, 25))
            ]
            with self.subTest(trial=trial):
                self.assertEqual(
                    calculate_monthly_billing(sessions), brute_force(sessions, True)
                )
                self.assertEqual(
                    calculate_unprorated_billing(sessions), brute_force(sessions, False)
                )
                if plans == ("payg",):
                    self.assertEqual(
                        calculate_payg_billing(sessions), brute_force(sessions, True)
                    )


class TestAdversarial(unittest.TestCase):
    def test_tiny_ratios_around_half_a_cent(self):
        # The fee is 1500 / n cents: exactly half a cent at n = 3000, and less at n = 3001.
        self.assertEqual(calculate_monthly_billing(sessions_for("u", 2999, 1)), ["u: $0.01"])
        self.assertEqual(calculate_monthly_billing(sessions_for("u", 3000, 1)), ["u: $0.00"])

    def test_numeric_and_accented_ids_use_string_order(self):
        sessions = [f"{name},100,0,payg" for name in ("9", "\u00e9ve", "10", "zoe")]
        self.assertEqual(calculate_monthly_billing(sessions),
                         ["10: $0.03", "9: $0.03", "zoe: $0.03", "\u00e9ve: $0.03"])

    def test_same_record_twice_is_two_sessions(self):
        sessions = ["u,20000,0,fixed"] * 2 + ["u,0,0,payg"] * 2
        self.assertEqual(calculate_monthly_billing(sessions), ["u: $13.50"])


if __name__ == "__main__":
    unittest.main()
