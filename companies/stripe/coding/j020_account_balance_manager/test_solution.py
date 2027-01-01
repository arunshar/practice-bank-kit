import copy
import random
import unittest

from solution import (
    TEXT_HEADER,
    get_account_balances,
    minimum_reserve,
    order_by_time,
    parse_timed_transactions,
    process_transactions,
    process_with_coverage,
    process_with_limited_platform,
    process_with_repayment,
)

PLATFORM = "plat"


def txs(*pairs):
    return [{"account_id": account, "amount": amount} for account, amount in pairs]


LIST_1 = [
    ("account_A", 100), ("account_B", 50), ("account_A", -30),
    ("account_C", 200), ("account_B", -50),
]
LIST_2 = [
    ("account_A", 100), ("account_A", -150), ("account_B", 50),
    ("account_A", -80), ("account_B", -100),
]
LIST_3 = [
    ("platform", 1000), ("account_A", 100), ("account_A", -150),
    ("account_B", 50), ("account_B", -100), ("account_A", -30),
]
LIMITED = [
    ("plat", 100), ("ana", 30), ("ana", -80), ("bo", -60),
    ("bo", -50), ("ana", 20), ("plat", -1),
]
REPAID = [("plat", 10), ("ana", -10), ("ana", 10), ("bo", -10), ("ana", -10)]


# ----- Brute force: keep every money movement and add them all up each time -----


def total(entries, account):
    return sum(amount for name, amount in entries if name == account)


def brute_step_2(pairs):
    accepted, rejected = [], []
    for name, amount in pairs:
        if total(accepted, name) + amount < 0:
            rejected.append((name, amount))
        else:
            accepted.append((name, amount))
    return {name: total(accepted, name) for name, _ in accepted}, txs(*rejected)


def brute_step_3(pairs, platform):
    """Return the total paid and the platform balance after every transaction."""
    entries, paid, history = [], 0, [0]
    for name, amount in pairs:
        entries.append((name, amount))
        need = -total(entries, name)
        if name != platform and need > 0:
            entries += [(platform, -need), (name, need)]
            paid += need
        history.append(total(entries, platform))
    return paid, history


def brute_limited(pairs, platform, repay=False):
    """Return (balances, rejected, lent) from a full log of money movements."""
    entries, loans, rejected = [], [], []
    names = {name for name, _ in pairs} | {platform}
    for name, amount in pairs:
        if amount >= 0:
            entries.append((name, amount))
            if repay:
                # Move one cent at a time back to the platform.
                for _ in range(amount):
                    if total(loans, name) > 0:
                        entries += [(name, -1), (platform, 1)]
                        loans.append((name, -1))
            continue
        have = total(entries, name)
        if have >= -amount:
            entries.append((name, amount))
            continue
        need = -amount - have
        if name != platform and total(entries, platform) >= need:
            entries += [(platform, -need), (name, need), (name, amount)]
            loans.append((name, need))
        else:
            rejected.append((name, amount))
    balances = {name: total(entries, name) for name in names}
    lent = {name: total(loans, name) for name in names if total(loans, name)}
    return balances, txs(*rejected), lent


def random_pairs(rng, names):
    return [
        (rng.choice(names), rng.randint(-9, 9)) for _ in range(rng.randint(0, 14))
    ]


class Step1Tests(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(
            get_account_balances(txs(*LIST_1)), {"account_A": 70, "account_C": 200}
        )

    def test_empty(self):
        self.assertEqual(get_account_balances([]), {})

    def test_every_account_ends_at_zero(self):
        rows = txs(("a", 5), ("b", 2), ("a", -5), ("b", -2), ("c", 0))
        self.assertEqual(get_account_balances(rows), {})

    def test_negative_total_is_left_out_and_one_cent_is_kept(self):
        self.assertEqual(
            get_account_balances(txs(("a", 5), ("a", -6), ("b", 6), ("b", -5))), {"b": 1}
        )

    def test_balance_may_be_negative_along_the_way(self):
        self.assertEqual(get_account_balances(txs(("a", -5), ("a", 8))), {"a": 3})

    def test_ids_are_compared_exactly(self):
        self.assertEqual(
            get_account_balances(txs(("Ana", 1), ("ana", 2))), {"Ana": 1, "ana": 2}
        )

    def test_large_amounts_stay_exact(self):
        big = 10**12
        self.assertEqual(
            get_account_balances(txs(*[("a", big)] * 1000, ("a", 1))),
            {"a": 1000 * big + 1},
        )


class Step2Tests(unittest.TestCase):
    def test_example_2(self):
        balances, rejected = process_transactions(txs(*LIST_2))
        self.assertEqual(balances, {"account_A": 20, "account_B": 50})
        self.assertEqual(
            rejected,
            [
                {"account_id": "account_A", "amount": -150},
                {"account_id": "account_B", "amount": -100},
            ],
        )

    def test_empty(self):
        self.assertEqual(process_transactions([]), ({}, []))

    def test_exact_balance_is_accepted_and_zero_is_listed(self):
        self.assertEqual(process_transactions(txs(("a", 5), ("a", -5))), ({"a": 0}, []))

    def test_one_cent_more_than_the_balance_is_rejected(self):
        self.assertEqual(
            process_transactions(txs(("a", 5), ("a", -6))), ({"a": 5}, txs(("a", -6)))
        )

    def test_withdrawal_on_an_unseen_account(self):
        # The account has no accepted transaction, so it is not in the balances.
        self.assertEqual(process_transactions(txs(("a", -1))), ({}, txs(("a", -1))))

    def test_order_matters_and_rejections_are_not_retried(self):
        self.assertEqual(
            process_transactions(txs(("a", -5), ("a", 5))), ({"a": 5}, txs(("a", -5)))
        )

    def test_zero_amount_lists_the_account(self):
        self.assertEqual(process_transactions(txs(("a", 0))), ({"a": 0}, []))

    def test_equal_rejections_are_all_kept(self):
        rows = txs(("a", -5), ("b", -1), ("a", -5))
        self.assertEqual(process_transactions(rows), ({}, rows))

    def test_extra_keys_survive_in_the_rejected_list(self):
        row = {"account_id": "a", "amount": -5, "note": "x"}
        self.assertEqual(process_transactions([row]), ({}, [row]))

    def test_rejected_items_are_the_original_dictionaries(self):
        rows = txs(("a", 4), ("a", -5), ("a", -4), ("a", -1))
        for run in (
            process_transactions,
            lambda items: process_with_limited_platform(items, PLATFORM)[:2],
            lambda items: process_with_repayment(items, PLATFORM)[:2],
        ):
            _, rejected = run(rows)
            self.assertEqual(len(rejected), 2)
            self.assertIs(rejected[0], rows[1])
            self.assertIs(rejected[1], rows[3])


class Step3Tests(unittest.TestCase):
    def test_example_3(self):
        self.assertEqual(process_with_coverage(txs(*LIST_3), "platform"), 130)

    def test_empty(self):
        self.assertEqual(process_with_coverage([], PLATFORM), 0)

    def test_unseen_account_is_covered_in_full(self):
        self.assertEqual(process_with_coverage(txs(("a", -7)), PLATFORM), 7)

    def test_exact_balance_needs_no_cover_and_one_more_needs_one(self):
        self.assertEqual(process_with_coverage(txs(("a", 5), ("a", -5)), PLATFORM), 0)
        self.assertEqual(process_with_coverage(txs(("a", 5), ("a", -6)), PLATFORM), 1)

    def test_covered_account_restarts_from_zero(self):
        # Without the reset to 0, the deposit of 4 would not cover the last 4.
        rows = txs(("a", -7), ("a", 4), ("a", -4))
        self.assertEqual(process_with_coverage(rows, PLATFORM), 7)

    def test_later_deposit_does_not_reduce_the_total(self):
        rows = txs(("plat", 10), ("a", -3), ("a", 9), ("a", -10))
        self.assertEqual(process_with_coverage(rows, PLATFORM), 4)

    def test_platform_withdrawals_are_never_cover(self):
        rows = txs(("plat", -50), ("plat", 20), ("plat", -5))
        self.assertEqual(process_with_coverage(rows, PLATFORM), 0)

    def test_nothing_is_rejected_when_the_platform_goes_negative(self):
        rows = txs(("plat", 5), ("a", -8), ("b", -2))
        self.assertEqual(process_with_coverage(rows, PLATFORM), 10)

    def test_platform_id_is_compared_exactly(self):
        rows = txs(("plat", -5), ("Plat", -1), ("plat ", -2))
        self.assertEqual(process_with_coverage(rows, PLATFORM), 3)


class ReserveTests(unittest.TestCase):
    def test_example_lists(self):
        self.assertEqual(minimum_reserve(txs(*LIST_3), "platform"), 0)
        self.assertEqual(minimum_reserve(txs(*LIST_3[1:]), "platform"), 130)
        # The platform holds 100, pays 50, 60 and 50, then loses 1 more.
        self.assertEqual(minimum_reserve(txs(*LIMITED), PLATFORM), 61)

    def test_no_help_needed(self):
        self.assertEqual(minimum_reserve([], PLATFORM), 0)
        self.assertEqual(minimum_reserve(txs(("a", 5), ("a", -5)), PLATFORM), 0)

    def test_later_platform_deposit_does_not_help_earlier(self):
        self.assertEqual(minimum_reserve(txs(("a", -7), ("plat", 100)), PLATFORM), 7)

    def test_platform_withdrawal_counts(self):
        self.assertEqual(minimum_reserve(txs(("plat", -4), ("a", -3)), PLATFORM), 7)


class LimitedPlatformTests(unittest.TestCase):
    def test_example(self):
        result = process_with_limited_platform(txs(*LIMITED), PLATFORM)
        self.assertEqual(result.balances, {"plat": 0, "ana": 20, "bo": 0})
        self.assertEqual(result.rejected, txs(("bo", -60), ("plat", -1)))
        self.assertEqual(result.covered, {"ana": 50, "bo": 50})

    def test_empty(self):
        self.assertEqual(
            process_with_limited_platform([], PLATFORM), ({"plat": 0}, [], {})
        )

    def test_shortfall_equal_to_platform_balance_is_covered(self):
        self.assertEqual(
            process_with_limited_platform(txs(("plat", 5), ("a", 2), ("a", -7)), PLATFORM),
            ({"plat": 0, "a": 0}, [], {"a": 5}),
        )

    def test_shortfall_one_above_is_rejected_and_changes_nothing(self):
        self.assertEqual(
            process_with_limited_platform(txs(("plat", 5), ("a", 2), ("a", -8)), PLATFORM),
            ({"plat": 5, "a": 2}, txs(("a", -8)), {}),
        )

    def test_platform_is_not_covered_by_itself(self):
        self.assertEqual(
            process_with_limited_platform(txs(("plat", 5), ("plat", -8)), PLATFORM),
            ({"plat": 5}, txs(("plat", -8)), {}),
        )

    def test_platform_can_withdraw_all_of_its_money(self):
        self.assertEqual(
            process_with_limited_platform(txs(("plat", 5), ("plat", -5)), PLATFORM),
            ({"plat": 0}, [], {}),
        )

    def test_account_with_only_rejections_is_listed(self):
        self.assertEqual(
            process_with_limited_platform(txs(("a", -1)), PLATFORM),
            ({"plat": 0, "a": 0}, txs(("a", -1)), {}),
        )

    def test_covered_adds_up_and_is_not_reduced_by_deposits(self):
        pairs = [("plat", 10), ("a", -3), ("a", 1), ("a", -5)]
        self.assertEqual(
            process_with_limited_platform(txs(*pairs), PLATFORM),
            ({"plat": 3, "a": 0}, [], {"a": 7}),
        )


class RepaymentTests(unittest.TestCase):
    def test_variant_example(self):
        self.assertEqual(
            process_with_repayment(txs(*REPAID), PLATFORM),
            ({"plat": 0, "ana": 0, "bo": 0}, txs(("ana", -10)), {"bo": 10}),
        )
        self.assertEqual(
            process_with_limited_platform(txs(*REPAID), PLATFORM),
            ({"plat": 0, "ana": 0, "bo": 0}, txs(("bo", -10)), {"ana": 10}),
        )

    def test_partial_exact_and_extra_repayment(self):
        start = [("plat", 10), ("a", -6)]
        for deposit, plat, own, owed in (
            (4, 8, 0, {"a": 2}),
            (6, 10, 0, {}),
            (9, 10, 3, {}),
        ):
            with self.subTest(deposit=deposit):
                self.assertEqual(
                    process_with_repayment(txs(*start, ("a", deposit)), PLATFORM),
                    ({"plat": plat, "a": own}, [], owed),
                )

    def test_debt_grows_while_older_debt_is_open(self):
        pairs = [
            ("plat", 10), ("a", -4), ("a", 3), ("a", -9), ("a", 0), ("plat", 2), ("a", 11),
        ]
        # Debt: 4, then 1, then 10. The last deposit pays 10 and leaves 1.
        self.assertEqual(
            process_with_repayment(txs(*pairs), PLATFORM), ({"plat": 12, "a": 1}, [], {})
        )
        self.assertEqual(
            process_with_repayment(txs(*pairs[:-1]), PLATFORM),
            ({"plat": 2, "a": 0}, [], {"a": 10}),
        )

    def test_other_accounts_do_not_pay_the_debt(self):
        pairs = [("plat", 5), ("a", -5), ("b", 7)]
        self.assertEqual(
            process_with_repayment(txs(*pairs), PLATFORM),
            ({"plat": 0, "a": 0, "b": 7}, [], {"a": 5}),
        )


class TimeAndTextTests(unittest.TestCase):
    def test_order_by_time_keeps_ties_in_input_order(self):
        rows = [
            {"timestamp": 5, "account_id": "z", "amount": -4},
            {"timestamp": 1, "account_id": "z", "amount": 4},
            {"timestamp": 5, "account_id": "a", "amount": 1},
            {"timestamp": 5, "account_id": "a", "amount": -9},
        ]
        self.assertEqual(order_by_time(rows), [rows[1], rows[0], rows[2], rows[3]])

    def test_order_by_time_rejects_bad_timestamps(self):
        good = {"timestamp": 0, "account_id": "a", "amount": 1}
        self.assertEqual(order_by_time([good]), [good])
        for bad in (-1, 1.0, True, "3", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                order_by_time([{**good, "timestamp": bad}])
        with self.assertRaises(ValueError):
            order_by_time(txs(("a", 1)))

    def test_text_to_balances(self):
        text = (
            "timestamp,account_id,amount\r\n"
            "20,ana,-70\r\n"
            "\r\n"
            " 10 , ana , 70 \r\n"
            "30,bo,0\r\n"
        )
        rows = parse_timed_transactions(text)
        self.assertEqual(
            rows,
            [
                {"timestamp": 20, "account_id": "ana", "amount": -70},
                {"timestamp": 10, "account_id": "ana", "amount": 70},
                {"timestamp": 30, "account_id": "bo", "amount": 0},
            ],
        )
        self.assertEqual(process_transactions(rows), ({"ana": 70, "bo": 0}, [rows[0]]))
        self.assertEqual(
            process_transactions(order_by_time(rows)), ({"ana": 0, "bo": 0}, [])
        )

    def test_header_only(self):
        self.assertEqual(parse_timed_transactions(TEXT_HEADER), [])

    def test_bad_text(self):
        for text in ("", "\n", "1,ana,5", "account_id,timestamp,amount\n1,ana,5"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_timed_transactions(text)

    def test_bad_rows(self):
        for row in (
            "1,ana", "1,ana,5,6", "1,,5", "-1,ana,5", ",ana,5", "1,ana,", "1,ana,-",
            "1,ana,+5", "1,ana,--5", "1,ana,5.0", "1,ana,1_000", "1,ana,\u0665",
            "\u00b2,ana,5", "x,ana,5",
        ):
            with self.subTest(row=row), self.assertRaises(ValueError):
                parse_timed_transactions(TEXT_HEADER + "\n" + row)


class ValidationTests(unittest.TestCase):
    def test_bad_transactions(self):
        runs = (
            get_account_balances,
            process_transactions,
            lambda rows: process_with_coverage(rows, PLATFORM),
            lambda rows: process_with_limited_platform(rows, PLATFORM),
            lambda rows: process_with_repayment(rows, PLATFORM),
            lambda rows: minimum_reserve(rows, PLATFORM),
            lambda rows: order_by_time(
                [{**row, "timestamp": 1} if isinstance(row, dict) else row for row in rows]
            ),
        )
        bad_rows = txs(
            ("", 1), ("  ", 1), (None, 1), (7, 1),
            ("a", 1.5), ("a", "1"), ("a", True), ("a", None),
        ) + [{"account_id": "a"}, {"amount": 1}, {}, ("a", 1), None]
        for k, run in enumerate(runs):
            for bad in bad_rows:
                with self.subTest(run=k, bad=bad), self.assertRaises(ValueError):
                    run([*txs(("a", 1)), bad])

    def test_bad_platform_transaction(self):
        with self.assertRaises(ValueError):
            process_with_coverage(txs((PLATFORM, 1.5)), PLATFORM)

    def test_bad_platform_id(self):
        for run in (
            process_with_coverage, process_with_limited_platform,
            process_with_repayment, minimum_reserve,
        ):
            for bad in ("", " ", None):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    run([], bad)


class GeneratorInputTests(unittest.TestCase):
    def test_every_function_reads_its_input_once(self):
        rows = txs(("plat", 3), ("a", -5), ("a", 2), ("a", -2), ("a", -1))
        self.assertEqual(get_account_balances(iter(rows)), {"plat": 3})
        self.assertEqual(
            process_transactions(iter(rows)), ({"plat": 3, "a": 0}, [rows[1], rows[4]])
        )
        self.assertEqual(process_with_coverage(iter(rows), PLATFORM), 6)
        self.assertEqual(minimum_reserve(iter(rows), PLATFORM), 3)
        # A limit of 3 refuses the 5 and later covers the 1.
        self.assertEqual(
            process_with_limited_platform(iter(rows), PLATFORM),
            ({"plat": 2, "a": 0}, [rows[1]], {"a": 1}),
        )


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(20)
        for _ in range(1500):
            pairs = random_pairs(rng, ["plat", "plat", "a", "b", "c"])
            rows = txs(*pairs)
            before = copy.deepcopy(rows)
            with self.subTest(pairs=pairs):
                self.assertEqual(
                    get_account_balances(rows),
                    {name: total(pairs, name) for name, _ in pairs if total(pairs, name) > 0},
                )
                self.assertEqual(process_transactions(rows), brute_step_2(pairs))
                paid, history = brute_step_3(pairs, PLATFORM)
                self.assertEqual(process_with_coverage(rows, PLATFORM), paid)
                self.assertEqual(minimum_reserve(rows, PLATFORM), -min(history))
                self.assertEqual(
                    process_with_limited_platform(rows, PLATFORM),
                    brute_limited(pairs, PLATFORM),
                )
                self.assertEqual(
                    process_with_repayment(rows, PLATFORM),
                    brute_limited(pairs, PLATFORM, repay=True),
                )
                self.assertEqual(rows, before)

    def test_reserve_is_enough_for_the_limited_platform_and_one_less_is_not(self):
        rng = random.Random(21)
        for _ in range(500):
            pairs = random_pairs(rng, ["plat", "a", "b"])
            reserve = minimum_reserve(txs(*pairs), PLATFORM)
            with self.subTest(pairs=pairs):
                start = txs(("plat", reserve), *pairs)
                self.assertEqual(process_with_limited_platform(start, PLATFORM).rejected, [])
                if reserve > 0:
                    start = txs(("plat", reserve - 1), *pairs)
                    self.assertNotEqual(
                        process_with_limited_platform(start, PLATFORM).rejected, []
                    )

    def test_money_is_conserved(self):
        rng = random.Random(22)
        for _ in range(500):
            pairs = random_pairs(rng, ["plat", "a", "b", "c"])
            rows = txs(*pairs)
            results = [process_transactions(rows)]
            results.append(process_with_limited_platform(rows, PLATFORM)[:2])
            results.append(process_with_repayment(rows, PLATFORM)[:2])
            for balances, rejected in results:
                accepted = sum(r["amount"] for r in rows) - sum(r["amount"] for r in rejected)
                self.assertEqual(sum(balances.values()), accepted)
                self.assertTrue(all(value >= 0 for value in balances.values()))

    def test_large_input(self):
        rng = random.Random(23)
        rows = txs(
            *[
                (f"acct{rng.randrange(1000)}", rng.randint(-(10**12), 10**12))
                for _ in range(100_000)
            ]
        )
        balances, rejected = process_transactions(rows)
        self.assertEqual(
            sum(balances.values()),
            sum(r["amount"] for r in rows) - sum(r["amount"] for r in rejected),
        )
        self.assertGreater(process_with_coverage(rows, "acct0"), 0)


if __name__ == "__main__":
    unittest.main()
