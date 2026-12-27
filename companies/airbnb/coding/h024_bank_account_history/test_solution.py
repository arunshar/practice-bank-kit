"""Tests for h024: Bank account with time-range history."""

import random
import time
import unittest

from solution import BankAccount, LateEntryBankAccount, Transaction


class SlowAccount:
    """Reference that keeps a plain list and scans all of it every time."""

    def __init__(self):
        self.rows = []

    def add(self, timestamp, kind, amount):
        """Record the row, unless some balance would become negative."""
        # sorted() is stable, so equal timestamps keep their arrival order.
        rows = sorted(self.rows + [(timestamp, kind, amount)], key=lambda r: r[0])
        if kind == "withdraw":
            seen_new = False
            running = 0
            new_index = max(i for i, r in enumerate(rows) if r[0] == timestamp)
            for i, (_, row_kind, row_amount) in enumerate(rows):
                running += row_amount if row_kind == "deposit" else -row_amount
                seen_new = seen_new or i == new_index
                if seen_new and running < 0:
                    return False
        self.rows = rows
        return True

    def history(self, start, end):
        return [r for r in self.rows if start <= r[0] <= end]

    def balance(self, timestamp):
        return sum(
            amount if kind == "deposit" else -amount
            for when, kind, amount in self.rows
            if when <= timestamp
        )

    def totals(self, start, end):
        rows = self.history(start, end)
        return (
            sum(a for _, k, a in rows if k == "deposit"),
            sum(a for _, k, a in rows if k == "withdraw"),
        )


def example_one():
    account = BankAccount()
    account.deposit(1, 100)
    account.deposit(3, 50)
    account.withdraw(3, 30)
    account.withdraw(5, 500)
    account.deposit(8, 20)
    return account


class ExampleTests(unittest.TestCase):
    def test_example_one_writes(self):
        account = BankAccount()
        self.assertIsNone(account.deposit(1, 100))
        self.assertIsNone(account.deposit(3, 50))
        self.assertIs(account.withdraw(3, 30), True)
        self.assertIs(account.withdraw(5, 500), False)
        self.assertIsNone(account.deposit(8, 20))

    def test_example_one_balances(self):
        account = example_one()
        expected = {0: 0, 1: 100, 2: 100, 3: 120, 7: 120, 8: 140, 99: 140}
        for when, value in expected.items():
            self.assertEqual(account.balance(when), value, when)

    def test_example_one_history(self):
        account = example_one()
        self.assertEqual(
            account.transaction_history(3, 5),
            [(3, "deposit", 50), (3, "withdraw", 30)],
        )
        self.assertEqual(account.transaction_history(4, 7), [])

    def test_example_one_totals(self):
        self.assertEqual(example_one().totals(1, 5), (150, 30))

    def test_example_two(self):
        account = LateEntryBankAccount()
        self.assertIsNone(account.deposit(10, 100))
        self.assertIs(account.withdraw(20, 80), True)
        self.assertIsNone(account.deposit(5, 10))
        self.assertEqual(account.balance(5), 10)
        self.assertEqual(account.balance(20), 30)
        self.assertIs(account.withdraw(12, 40), False)
        self.assertIs(account.withdraw(12, 30), True)
        self.assertEqual(account.balance(12), 80)
        self.assertEqual(account.balance(20), 0)


class SharedRules:
    """Rules that both classes must follow. Subclasses set account_type."""

    def test_empty_account(self):
        account = self.account_type()
        self.assertEqual(account.balance(0), 0)
        self.assertEqual(account.balance(10), 0)
        self.assertEqual(account.transaction_history(0, 10), [])
        self.assertEqual(account.totals(0, 10), (0, 0))
        self.assertIs(account.withdraw(0, 1), False)

    def test_both_range_ends_are_included(self):
        account = self.account_type()
        for when in (2, 4, 6):
            account.deposit(when, when)
        times = lambda a, b: [r.timestamp for r in account.transaction_history(a, b)]
        self.assertEqual(times(2, 6), [2, 4, 6])
        self.assertEqual(times(3, 5), [4])
        self.assertEqual(times(4, 4), [4])
        self.assertEqual(times(5, 5), [])
        self.assertEqual(account.totals(4, 4), (4, 0))

    def test_reversed_range_is_empty(self):
        account = self.account_type()
        account.deposit(4, 7)
        account.deposit(5, 7)
        self.assertEqual(account.transaction_history(5, 4), [])
        self.assertEqual(account.totals(5, 4), (0, 0))
        self.assertEqual(account.totals(9, 1), (0, 0))

    def test_time_zero_and_negative_query_times(self):
        account = self.account_type()
        account.deposit(0, 9)
        self.assertEqual(account.balance(-1), 0)
        self.assertEqual(account.balance(0), 9)
        self.assertEqual(account.transaction_history(-5, -1), [])
        self.assertEqual(account.transaction_history(-5, 0), [(0, "deposit", 9)])

    def test_exact_balance_can_be_withdrawn(self):
        account = self.account_type()
        account.deposit(1, 10)
        self.assertIs(account.withdraw(1, 11), False)
        self.assertIs(account.withdraw(1, 10), True)
        self.assertEqual(account.balance(1), 0)
        self.assertIs(account.withdraw(2, 1), False)

    def test_equal_times_keep_arrival_order(self):
        account = self.account_type()
        account.deposit(5, 3)
        account.deposit(5, 1)
        account.withdraw(5, 2)
        account.deposit(5, 1)
        self.assertEqual(
            account.transaction_history(5, 5),
            [
                (5, "deposit", 3),
                (5, "deposit", 1),
                (5, "withdraw", 2),
                (5, "deposit", 1),
            ],
        )
        self.assertEqual(account.balance(4), 0)
        self.assertEqual(account.balance(5), 3)

    def test_records_have_named_fields(self):
        account = self.account_type()
        account.deposit(2, 8)
        record = account.transaction_history(0, 9)[0]
        self.assertIsInstance(record, Transaction)
        self.assertEqual(
            (record.timestamp, record.kind, record.amount), (2, "deposit", 8)
        )

    def test_returned_list_is_a_copy(self):
        account = self.account_type()
        account.deposit(1, 5)
        account.transaction_history(0, 9).clear()
        self.assertEqual(account.transaction_history(0, 9), [(1, "deposit", 5)])

    def test_bad_entries_raise_and_change_nothing(self):
        account = self.account_type()
        account.deposit(1, 50)
        bad = [(-1, 5), (2, 0), (2, -5), (2, 1.5), (2.0, 5), (True, 5),
               (2, True), ("2", 5), (2, "5"), (None, 5), (2, None)]
        for args in bad:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    account.deposit(*args)
                with self.assertRaises(ValueError):
                    account.withdraw(*args)
        self.assertEqual(account.transaction_history(0, 99), [(1, "deposit", 50)])

    def test_bad_query_times_raise(self):
        account = self.account_type()
        for bad in (1.0, "1", None, False):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    account.balance(bad)
                for method in (account.transaction_history, account.totals):
                    with self.assertRaises(ValueError):
                        method(bad, 3)
                    with self.assertRaises(ValueError):
                        method(0, bad)

    def test_non_ascii_digits_and_very_large_amounts(self):
        account = self.account_type()
        with self.assertRaises(ValueError):
            account.deposit("\u0663", 5)  # an Arabic-Indic three
        big = 10**30
        account.deposit(1, big)
        account.deposit(2, 1)
        self.assertIs(account.withdraw(2, big), True)
        self.assertEqual(account.balance(2), 1)
        self.assertEqual(account.totals(0, 9), (big + 1, big))

    def test_refusal_at_a_shared_time_changes_nothing(self):
        account = self.account_type()
        account.deposit(5, 4)
        self.assertIs(account.withdraw(5, 5), False)
        account.deposit(5, 1)
        self.assertIs(account.withdraw(5, 5), True)
        self.assertEqual(account.totals(5, 5), (5, 5))
        self.assertEqual([r.kind for r in account.transaction_history(5, 5)],
                         ["deposit", "deposit", "withdraw"])

    def check_against_scan(self, fast, slow, limit):
        for start in range(-1, limit + 2):
            self.assertEqual(fast.balance(start), slow.balance(start))
            for end in range(-1, limit + 2):
                self.assertEqual(
                    fast.transaction_history(start, end), slow.history(start, end)
                )
                self.assertEqual(fast.totals(start, end), slow.totals(start, end))

    def test_random_against_scan(self):
        rng = random.Random(24)
        refused = 0
        for _ in range(250):
            fast, slow = self.account_type(), SlowAccount()
            limit = rng.randint(0, 9)
            count = rng.randint(0, 14)
            times = [rng.randint(0, limit) for _ in range(count)]
            if self.in_order:
                times.sort()
            for when in times:
                amount = rng.randint(1, 6)
                if rng.random() < 0.5:
                    fast.deposit(when, amount)
                    slow.add(when, "deposit", amount)
                else:
                    accepted = slow.add(when, "withdraw", amount)
                    refused += not accepted
                    self.assertIs(fast.withdraw(when, amount), accepted)
            self.check_against_scan(fast, slow, limit)
        self.assertGreater(refused, 50)


class BankAccountTests(SharedRules, unittest.TestCase):
    account_type = BankAccount
    in_order = True

    def test_earlier_timestamp_raises_and_changes_nothing(self):
        account = BankAccount()
        account.deposit(5, 10)
        with self.assertRaises(ValueError):
            account.deposit(4, 1)
        with self.assertRaises(ValueError):
            account.withdraw(4, 1)
        # The order rule is checked before the balance.
        with self.assertRaises(ValueError):
            account.withdraw(4, 999)
        self.assertEqual(account.transaction_history(0, 9), [(5, "deposit", 10)])

    def test_refused_withdrawal_does_not_move_the_clock(self):
        account = BankAccount()
        account.deposit(1, 10)
        self.assertIs(account.withdraw(9, 11), False)
        account.deposit(2, 5)
        self.assertEqual(account.balance(2), 15)

    def test_large_history_is_faster_than_a_scan(self):
        size = 100_000
        account = BankAccount()
        begin = time.perf_counter()
        for when in range(size):
            account.deposit(when, 1)
        for when in range(size):
            # A scan would need about ten billion steps in total here.
            if account.balance(when) != when + 1:
                self.fail(f"wrong balance at {when}")
            if account.transaction_history(when, when) != [(when, "deposit", 1)]:
                self.fail(f"wrong history at {when}")
            if account.totals(0, when) != (when + 1, 0):
                self.fail(f"wrong totals at {when}")
            if time.perf_counter() - begin > 8:
                self.fail("the queries are too slow for a large history")


class LateEntryTests(SharedRules, unittest.TestCase):
    account_type = LateEntryBankAccount
    in_order = False

    def test_late_deposit_changes_later_balances_only(self):
        account = LateEntryBankAccount()
        account.deposit(10, 4)
        account.deposit(20, 6)
        account.deposit(15, 1)
        self.assertEqual(
            [account.balance(t) for t in (9, 10, 14, 15, 19, 20)],
            [0, 4, 4, 5, 5, 11],
        )
        self.assertEqual(
            [r.timestamp for r in account.transaction_history(0, 99)], [10, 15, 20]
        )

    def test_late_withdrawal_needs_money_at_its_own_time(self):
        account = LateEntryBankAccount()
        account.deposit(10, 100)
        self.assertIs(account.withdraw(9, 1), False)
        self.assertIs(account.withdraw(10, 100), True)

    def test_late_withdrawal_checks_a_dip_in_the_middle(self):
        account = LateEntryBankAccount()
        account.deposit(1, 100)
        account.withdraw(5, 90)
        account.deposit(9, 500)
        # Time 3 has 100 and the end has 510, but time 5 has only 10.
        self.assertIs(account.withdraw(3, 11), False)
        self.assertIs(account.withdraw(3, 10), True)
        self.assertEqual([account.balance(t) for t in (3, 5, 9)], [90, 0, 500])

    def test_the_check_ignores_low_balances_before_the_entry(self):
        account = LateEntryBankAccount()
        account.deposit(1, 5)
        account.withdraw(2, 5)
        account.deposit(4, 8)
        self.assertIs(account.withdraw(3, 1), False)
        self.assertIs(account.withdraw(4, 8), True)
        self.assertEqual([account.balance(t) for t in (1, 2, 3, 4)], [5, 0, 0, 0])

    def test_refusal_is_final(self):
        account = LateEntryBankAccount()
        self.assertIs(account.withdraw(5, 10), False)
        account.deposit(1, 10)
        self.assertEqual(account.balance(5), 10)


if __name__ == "__main__":
    unittest.main()
