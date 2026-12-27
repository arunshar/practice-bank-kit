import random
import unittest

from solution import (
    TEXT_HEADER,
    TimedTransaction,
    Transaction,
    balances_with_platform,
    balances_with_repayment,
    balances_without_overdraft,
    final_balances,
    minimum_reserve,
    order_by_time,
    parse_timed_transactions,
)

PLATFORM = "plat"


def txs(*pairs):
    return [Transaction(account, amount) for account, amount in pairs]


LIST_1 = [("ana", 100), ("bo", 50), ("ana", -130), ("bo", -50), ("ana", -100)]
LIST_2 = [
    ("plat", 100), ("ana", 30), ("ana", -80), ("bo", -60),
    ("bo", -50), ("ana", 20), ("plat", -1),
]
LIST_3 = [("plat", 10), ("ana", -10), ("ana", 10), ("bo", -10), ("ana", -10)]


# ----- Brute force: keep every money movement and add them all up each time -----


def total(entries, account):
    return sum(amount for name, amount in entries if name == account)


def brute_run(pairs, platform=None, repay=False):
    """Return (balances, rejected, lent) from a full log of money movements."""
    entries, loans, rejected = [], [], []
    names = {name for name, _ in pairs} | ({platform} if platform else set())
    for i, (name, amount) in enumerate(pairs):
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
        if platform and name != platform and total(entries, platform) >= need:
            entries += [(platform, -need), (name, need), (name, amount)]
            loans.append((name, need))
        else:
            rejected.append(i)
    balances = {name: total(entries, name) for name in names}
    lent = {name: total(loans, name) for name in names if total(loans, name)}
    return balances, rejected, lent


def random_pairs(rng, names):
    return [
        (rng.choice(names), rng.randint(-9, 9)) for _ in range(rng.randint(0, 14))
    ]


class Step1Tests(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(final_balances(txs(*LIST_1)), {"ana": -130, "bo": 0})

    def test_empty(self):
        self.assertEqual(final_balances([]), {})

    def test_zero_amount_lists_the_account(self):
        self.assertEqual(final_balances(txs(("ana", 0))), {"ana": 0})

    def test_ids_are_compared_exactly(self):
        self.assertEqual(
            final_balances(txs(("Ana", 1), ("ana", 2))), {"Ana": 1, "ana": 2}
        )

    def test_large_amounts_stay_exact(self):
        big = 10**12
        self.assertEqual(
            final_balances(txs(*[("a", big)] * 1000, ("a", 1))), {"a": 1000 * big + 1}
        )


class Step2Tests(unittest.TestCase):
    def test_example_1(self):
        result = balances_without_overdraft(txs(*LIST_1))
        self.assertEqual(result.balances, {"ana": 0, "bo": 0})
        self.assertEqual(result.rejected, [2])

    def test_empty(self):
        self.assertEqual(balances_without_overdraft([]), ({}, []))

    def test_exact_balance_is_accepted_and_one_more_is_not(self):
        self.assertEqual(
            balances_without_overdraft(txs(("a", 5), ("a", -5))), ({"a": 0}, [])
        )
        self.assertEqual(
            balances_without_overdraft(txs(("a", 5), ("a", -6))), ({"a": 5}, [1])
        )

    def test_order_matters_and_rejections_are_not_retried(self):
        self.assertEqual(
            balances_without_overdraft(txs(("a", -5), ("a", 5))), ({"a": 5}, [0])
        )

    def test_account_with_only_rejections_is_listed(self):
        self.assertEqual(balances_without_overdraft(txs(("a", -1))), ({"a": 0}, [0]))

    def test_zero_on_an_empty_account_is_accepted(self):
        self.assertEqual(balances_without_overdraft(txs(("a", 0))), ({"a": 0}, []))


class Step3Tests(unittest.TestCase):
    def test_example_2(self):
        result = balances_with_platform(txs(*LIST_2), PLATFORM)
        self.assertEqual(result.balances, {"plat": 0, "ana": 20, "bo": 0})
        self.assertEqual(result.rejected, [3, 6])
        self.assertEqual(result.covered, {"ana": 50, "bo": 50})

    def test_empty(self):
        self.assertEqual(balances_with_platform([], PLATFORM), ({"plat": 0}, [], {}))

    def test_shortfall_equal_to_platform_balance_is_covered(self):
        self.assertEqual(
            balances_with_platform(txs(("plat", 5), ("a", 2), ("a", -7)), PLATFORM),
            ({"plat": 0, "a": 0}, [], {"a": 5}),
        )

    def test_shortfall_one_above_is_rejected_and_changes_nothing(self):
        self.assertEqual(
            balances_with_platform(txs(("plat", 5), ("a", 2), ("a", -8)), PLATFORM),
            ({"plat": 5, "a": 2}, [2], {}),
        )

    def test_platform_is_not_covered_by_itself(self):
        self.assertEqual(
            balances_with_platform(txs(("plat", 5), ("plat", -8)), PLATFORM),
            ({"plat": 5}, [1], {}),
        )

    def test_platform_can_withdraw_all_of_its_money(self):
        self.assertEqual(
            balances_with_platform(txs(("plat", 5), ("plat", -5)), PLATFORM),
            ({"plat": 0}, [], {}),
        )

    def test_covered_adds_up_and_is_not_reduced_by_deposits(self):
        pairs = [("plat", 10), ("a", -3), ("a", 1), ("a", -5)]
        self.assertEqual(
            balances_with_platform(txs(*pairs), PLATFORM),
            ({"plat": 3, "a": 0}, [], {"a": 7}),
        )

    def test_rejection_does_not_stop_a_later_cover(self):
        pairs = [("a", -3), ("plat", 3), ("a", -4), ("a", -3), ("b", 0), ("b", -1)]
        self.assertEqual(
            balances_with_platform(txs(*pairs), PLATFORM),
            ({"plat": 0, "a": 0, "b": 0}, [0, 2, 5], {"a": 3}),
        )

    def test_platform_id_is_compared_exactly(self):
        pairs = [("plat", 5), ("plat ", -5), ("Plat", -1)]
        self.assertEqual(
            balances_with_platform(txs(*pairs), PLATFORM),
            ({"plat": 0, "plat ": 0, "Plat": 0}, [2], {"plat ": 5}),
        )

    def test_withdrawal_that_needs_no_help_is_not_in_covered(self):
        pairs = [("plat", 10), ("a", 3), ("a", -3)]
        self.assertEqual(balances_with_platform(txs(*pairs), PLATFORM).covered, {})


class RepaymentTests(unittest.TestCase):
    def test_variant_example(self):
        self.assertEqual(
            balances_with_repayment(txs(*LIST_3), PLATFORM),
            ({"plat": 0, "ana": 0, "bo": 0}, [4], {"bo": 10}),
        )
        self.assertEqual(
            balances_with_platform(txs(*LIST_3), PLATFORM),
            ({"plat": 0, "ana": 0, "bo": 0}, [3], {"ana": 10}),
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
                    balances_with_repayment(txs(*start, ("a", deposit)), PLATFORM),
                    ({"plat": plat, "a": own}, [], owed),
                )

    def test_debt_grows_while_older_debt_is_open(self):
        pairs = [("plat", 10), ("a", -4), ("a", 3), ("a", -9), ("a", 0), ("plat", 2), ("a", 11)]
        # Debt: 4, then 1, then 10. The last deposit pays 10 and leaves 1.
        self.assertEqual(
            balances_with_repayment(txs(*pairs), PLATFORM), ({"plat": 12, "a": 1}, [], {})
        )
        self.assertEqual(
            balances_with_repayment(txs(*pairs[:-1]), PLATFORM),
            ({"plat": 2, "a": 0}, [], {"a": 10}),
        )

    def test_other_accounts_do_not_pay_the_debt(self):
        pairs = [("plat", 5), ("a", -5), ("b", 7)]
        self.assertEqual(
            balances_with_repayment(txs(*pairs), PLATFORM),
            ({"plat": 0, "a": 0, "b": 7}, [], {"a": 5}),
        )

    def test_empty(self):
        self.assertEqual(balances_with_repayment([], PLATFORM), ({"plat": 0}, [], {}))


class ReserveTests(unittest.TestCase):
    def test_example_2_list(self):
        # The platform holds 100, pays 50, 60 and 50, then loses 1 more.
        self.assertEqual(minimum_reserve(txs(*LIST_2), PLATFORM), 61)

    def test_no_help_needed(self):
        self.assertEqual(minimum_reserve([], PLATFORM), 0)
        self.assertEqual(minimum_reserve(txs(("a", 5), ("a", -5)), PLATFORM), 0)

    def test_later_platform_deposit_does_not_help_earlier(self):
        self.assertEqual(minimum_reserve(txs(("a", -7), ("plat", 100)), PLATFORM), 7)

    def test_platform_withdrawal_counts(self):
        self.assertEqual(minimum_reserve(txs(("plat", -4), ("a", -3)), PLATFORM), 7)


class TimeAndTextTests(unittest.TestCase):
    def test_order_by_time_keeps_ties_in_input_order(self):
        rows = [
            TimedTransaction(5, "z", -4),
            TimedTransaction(1, "z", 4),
            TimedTransaction(5, "a", 1),
            TimedTransaction(5, "a", -9),
        ]
        self.assertEqual(
            order_by_time(rows), txs(("z", 4), ("z", -4), ("a", 1), ("a", -9))
        )

    def test_order_by_time_rejects_bad_timestamps(self):
        self.assertEqual(order_by_time([TimedTransaction(0, "a", 1)]), txs(("a", 1)))
        for bad in (-1, 1.0, True, "3", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                order_by_time([TimedTransaction(bad, "a", 1)])

    def test_text_to_balances(self):
        text = (
            "timestamp,account_id,amount\r\n"
            "20,ana,-70\r\n"
            "\r\n"
            " 10 , ana , 70 \r\n"
            "30,bo,0\r\n"
        )
        rows = parse_timed_transactions(text)
        self.assertEqual(rows, [(20, "ana", -70), (10, "ana", 70), (30, "bo", 0)])
        self.assertEqual(
            balances_without_overdraft(order_by_time(rows)),
            ({"ana": 0, "bo": 0}, []),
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
            final_balances,
            balances_without_overdraft,
            lambda rows: balances_with_platform(rows, PLATFORM),
            lambda rows: balances_with_repayment(rows, PLATFORM),
            lambda rows: minimum_reserve(rows, PLATFORM),
            lambda rows: order_by_time([TimedTransaction(1, *row) for row in rows]),
        )
        bad_rows = [
            ("", 1), ("  ", 1), (None, 1), (7, 1),
            ("a", 1.5), ("a", "1"), ("a", True), ("a", None),
        ]
        for k, run in enumerate(runs):
            for bad in bad_rows:
                with self.subTest(run=k, bad=bad), self.assertRaises(ValueError):
                    run([Transaction("a", 1), Transaction(*bad)])

    def test_bad_platform_id(self):
        for run in (balances_with_platform, balances_with_repayment, minimum_reserve):
            for bad in ("", " ", None):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    run([], bad)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(20)
        for _ in range(1500):
            pairs = random_pairs(rng, ["plat", "plat", "a", "b", "c"])
            rows = txs(*pairs)
            with self.subTest(pairs=pairs):
                self.assertEqual(
                    final_balances(rows),
                    {name: total(pairs, name) for name in dict(pairs)},
                )
                self.assertEqual(
                    balances_without_overdraft(rows), brute_run(pairs)[:2]
                )
                self.assertEqual(
                    balances_with_platform(rows, PLATFORM), brute_run(pairs, PLATFORM)
                )
                self.assertEqual(
                    balances_with_repayment(rows, PLATFORM),
                    brute_run(pairs, PLATFORM, repay=True),
                )

    def test_reserve_against_trying_every_start(self):
        rng = random.Random(21)
        for _ in range(500):
            pairs = random_pairs(rng, ["plat", "a", "b"])
            start = 0
            while brute_run([("plat", start)] + pairs, PLATFORM)[1]:
                start += 1
            with self.subTest(pairs=pairs):
                self.assertEqual(minimum_reserve(txs(*pairs), PLATFORM), start)

    def test_money_is_conserved(self):
        rng = random.Random(22)
        for _ in range(500):
            pairs = random_pairs(rng, ["plat", "a", "b", "c"])
            for run in (balances_with_platform, balances_with_repayment):
                result = run(txs(*pairs), PLATFORM)
                refused = set(result.rejected)
                accepted = sum(x for i, (_, x) in enumerate(pairs) if i not in refused)
                self.assertEqual(sum(result.balances.values()), accepted)
                self.assertGreaterEqual(min(result.balances.values()), 0)

    def test_large_input(self):
        rng = random.Random(23)
        rows = [
            Transaction(f"acct{rng.randrange(1000)}", rng.randint(-(10**12), 10**12))
            for _ in range(100_000)
        ]
        self.assertEqual(sum(final_balances(rows).values()), sum(r.amount for r in rows))
        self.assertGreaterEqual(
            min(balances_with_platform(rows, "acct0").balances.values()), 0
        )


if __name__ == "__main__":
    unittest.main()
