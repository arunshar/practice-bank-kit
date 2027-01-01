"""Tests for h024: Bank account with time-range history."""

import random
import time
import unittest

from solution import (
    Bank,
    BankAccount,
    IndexedLateEntryBankAccount,
    LateEntryBankAccount,
    OverdraftError,
    Transaction,
)


class SlowAccount:
    """Reference that keeps a plain list and scans all of it every time."""

    def __init__(self, short_fill=False):
        self.short_fill = short_fill
        self.rows = []

    def add(self, timestamp, amount):
        # sorted() is stable, so equal timestamps keep their arrival order.
        self.rows = sorted(self.rows + [(timestamp, amount)], key=lambda r: r[0])

    def withdraw(self, timestamp, amount):
        """Return the amount paid, or None when the withdrawal is refused."""
        position = sum(1 for when, _ in self.rows if when <= timestamp)
        running = [sum(a for _, a in self.rows[:i]) for i in range(len(self.rows) + 1)]
        available = min(running[position:])
        if amount > available:
            if not self.short_fill:
                return None
            amount = available
        if amount:
            self.add(timestamp, -amount)
        return amount

    def history(self, start, end):
        return [r for r in self.rows if start <= r[0] <= end]

    def balance(self, timestamp):
        return sum(amount for when, amount in self.rows if when <= timestamp)

    def totals(self, start, end):
        amounts = [a for _, a in self.history(start, end)]
        return sum(a for a in amounts if a > 0), -sum(a for a in amounts if a < 0)


def example_one():
    account = BankAccount()
    account.deposit(1, 100)
    account.deposit(3, 50)
    account.withdraw(3, 30)
    account.deposit(8, 20)
    return account


class ExampleTests(unittest.TestCase):
    def test_example_one_writes(self):
        account = BankAccount()
        self.assertIsNone(account.deposit(1, 100))
        self.assertIsNone(account.deposit(3, 50))
        self.assertEqual(account.withdraw(3, 30), 30)
        with self.assertRaises(OverdraftError):
            account.withdraw(5, 500)
        self.assertEqual(account.balance(5), 120)
        self.assertIsNone(account.deposit(8, 20))

    def test_example_one_balances(self):
        account = example_one()
        expected = {0: 0, 1: 100, 2: 100, 3: 120, 7: 120, 8: 140, 99: 140}
        for when, value in expected.items():
            self.assertEqual(account.balance(when), value, when)

    def test_example_one_history(self):
        account = example_one()
        self.assertEqual(account.transaction_history(3, 5), [(3, 50), (3, -30)])
        self.assertEqual(account.transaction_history(4, 7), [])

    def test_example_one_totals(self):
        self.assertEqual(example_one().totals(1, 5), (150, 30))

    def test_example_two(self):
        account = BankAccount(short_fill=True)
        account.deposit(1, 100)
        self.assertEqual(account.withdraw(2, 130), 100)
        self.assertEqual(account.withdraw(3, 5), 0)
        self.assertEqual(account.transaction_history(0, 9), [(1, 100), (2, -100)])

    def test_example_three(self):
        for account_type in (LateEntryBankAccount, IndexedLateEntryBankAccount):
            with self.subTest(account_type=account_type.__name__):
                account = account_type()
                account.deposit(10, 100)
                self.assertEqual(account.withdraw(20, 80), 80)
                account.deposit(5, 10)
                self.assertEqual(account.balance(5), 10)
                self.assertEqual(account.balance(20), 30)
                with self.assertRaises(OverdraftError):
                    account.withdraw(12, 40)
                self.assertEqual(account.withdraw(12, 30), 30)
                self.assertEqual(account.balance(12), 80)
                self.assertEqual(account.balance(20), 0)

    def test_example_four(self):
        bank = Bank()
        bank.open_account("ana")
        bank.open_account("ben")
        bank.account("ana").deposit(1, 100)
        self.assertIsNone(bank.transfer(2, "ana", "ben", 60))
        with self.assertRaises(OverdraftError):
            bank.transfer(3, "ana", "ben", 60)
        self.assertEqual(bank.account("ana").transaction_history(0, 9), [(1, 100), (2, -60)])
        self.assertEqual(bank.account("ben").transaction_history(0, 9), [(2, 60)])


class SharedRules:
    """Rules that every account class must follow. Subclasses set account_type."""

    def assert_refused(self, account, timestamp, amount):
        before = account.transaction_history(-1, 10**9)
        with self.assertRaises(OverdraftError):
            account.withdraw(timestamp, amount)
        self.assertEqual(account.transaction_history(-1, 10**9), before)

    def test_empty_account(self):
        account = self.account_type()
        self.assertEqual(account.balance(0), 0)
        self.assertEqual(account.balance(10), 0)
        self.assertEqual(account.transaction_history(0, 10), [])
        self.assertEqual(account.totals(0, 10), (0, 0))
        self.assert_refused(account, 0, 1)
        self.assertEqual(self.account_type(short_fill=True).withdraw(0, 1), 0)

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
        self.assertEqual(account.transaction_history(-5, 0), [(0, 9)])

    def test_exact_balance_can_be_withdrawn(self):
        account = self.account_type()
        account.deposit(1, 10)
        self.assert_refused(account, 1, 11)
        self.assertEqual(account.withdraw(1, 10), 10)
        self.assertEqual(account.balance(1), 0)
        self.assert_refused(account, 2, 1)

    def test_short_fill_pays_what_is_there(self):
        account = self.account_type(short_fill=True)
        account.deposit(1, 10)
        self.assertEqual(account.withdraw(2, 4), 4)
        self.assertEqual(account.withdraw(2, 7), 6)
        self.assertEqual(account.withdraw(2, 7), 0)
        # A payout of 0 is not recorded.
        self.assertEqual(account.transaction_history(0, 9), [(1, 10), (2, -4), (2, -6)])
        self.assertEqual(account.totals(0, 9), (10, 10))

    def test_equal_times_keep_arrival_order(self):
        account = self.account_type()
        account.deposit(5, 3)
        account.deposit(5, 1)
        account.withdraw(5, 2)
        account.deposit(5, 1)
        self.assertEqual(
            account.transaction_history(5, 5), [(5, 3), (5, 1), (5, -2), (5, 1)]
        )
        self.assertEqual(account.balance(4), 0)
        self.assertEqual(account.balance(5), 3)

    def test_records_have_named_fields(self):
        account = self.account_type()
        account.deposit(2, 8)
        account.withdraw(3, 1)
        first, second = account.transaction_history(0, 9)
        self.assertIsInstance(first, Transaction)
        self.assertEqual((first.timestamp, first.amount), (2, 8))
        self.assertEqual((second.timestamp, second.amount), (3, -1))

    def test_returned_list_is_a_copy(self):
        account = self.account_type()
        account.deposit(1, 5)
        account.transaction_history(0, 9).clear()
        self.assertEqual(account.transaction_history(0, 9), [(1, 5)])

    def test_bad_entries_raise_and_change_nothing(self):
        account = self.account_type()
        account.deposit(1, 50)
        bad = [(-1, 5), (2, 0), (2, -5), (2, 1.5), (2.0, 5), (True, 5),
               (2, True), ("2", 5), (2, "5"), (None, 5), (2, None),
               ("\u0663", 5)]  # the last timestamp is an Arabic-Indic three
        for args in bad:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    account.deposit(*args)
                with self.assertRaises(ValueError):
                    account.withdraw(*args)
        self.assertEqual(account.transaction_history(0, 99), [(1, 50)])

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

    def test_very_large_amounts(self):
        account = self.account_type()
        big = 10**30
        account.deposit(1, big)
        account.deposit(2, 1)
        self.assertEqual(account.withdraw(2, big), big)
        self.assertEqual(account.balance(2), 1)
        self.assertEqual(account.totals(0, 9), (big + 1, big))

    def test_refusal_at_a_shared_time_changes_nothing(self):
        account = self.account_type()
        account.deposit(5, 4)
        self.assert_refused(account, 5, 5)
        account.deposit(5, 1)
        self.assertEqual(account.withdraw(5, 5), 5)
        self.assertEqual(account.totals(5, 5), (5, 5))
        self.assertEqual([r.amount for r in account.transaction_history(5, 5)], [4, 1, -5])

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
        refused = partly_paid = 0
        for _ in range(200):
            short_fill = rng.random() < 0.5
            fast, slow = self.account_type(short_fill), SlowAccount(short_fill)
            limit = rng.randint(0, 9)
            times = [rng.randint(0, limit) for _ in range(rng.randint(0, 14))]
            if self.in_order:
                times.sort()
            for when in times:
                amount = rng.randint(1, 6)
                if rng.random() < 0.5:
                    fast.deposit(when, amount)
                    slow.add(when, amount)
                    continue
                expected = slow.withdraw(when, amount)
                if expected is None:
                    refused += 1
                    with self.assertRaises(OverdraftError):
                        fast.withdraw(when, amount)
                else:
                    partly_paid += 0 < expected < amount
                    self.assertEqual(fast.withdraw(when, amount), expected)
            self.check_against_scan(fast, slow, limit)
        self.assertGreater(refused, 20)
        self.assertGreater(partly_paid, 20)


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
        self.assertEqual(account.transaction_history(0, 9), [(5, 10)])

    def test_refused_withdrawal_does_not_move_the_clock(self):
        account = BankAccount()
        account.deposit(1, 10)
        self.assert_refused(account, 9, 11)
        account.deposit(2, 5)
        self.assertEqual(account.balance(2), 15)

    def test_large_history_is_faster_than_a_scan(self):
        size = 60_000
        account = BankAccount()
        begin = time.perf_counter()
        for when in range(size):
            account.deposit(when, 1)
        for when in range(size):
            # A scan would need billions of steps in total here.
            if account.balance(when) != when + 1:
                self.fail(f"wrong balance at {when}")
            if account.transaction_history(when, when) != [(when, 1)]:
                self.fail(f"wrong history at {when}")
            if account.totals(0, when) != (when + 1, 0):
                self.fail(f"wrong totals at {when}")
            if time.perf_counter() - begin > 8:
                self.fail("the queries are too slow for a large history")


class LateEntryRules(SharedRules):
    """More rules for the two classes that accept late entries."""

    in_order = False

    def test_late_deposit_changes_later_balances_only(self):
        account = self.account_type()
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
        account = self.account_type()
        account.deposit(10, 100)
        self.assert_refused(account, 9, 1)
        self.assertEqual(account.withdraw(10, 100), 100)

    def test_late_withdrawal_checks_a_dip_in_the_middle(self):
        for short_fill in (False, True):
            account = self.account_type(short_fill)
            account.deposit(1, 100)
            account.withdraw(5, 90)
            account.deposit(9, 500)
            # Time 3 has 100 and the end has 510, but time 5 has only 10.
            if short_fill:
                self.assertEqual(account.withdraw(3, 11), 10)
            else:
                self.assert_refused(account, 3, 11)
                self.assertEqual(account.withdraw(3, 10), 10)
            self.assertEqual([account.balance(t) for t in (3, 5, 9)], [90, 0, 500])

    def test_the_check_ignores_low_balances_before_the_entry(self):
        account = self.account_type()
        account.deposit(1, 5)
        account.withdraw(2, 5)
        account.deposit(4, 8)
        self.assert_refused(account, 3, 1)
        self.assertEqual(account.withdraw(4, 8), 8)
        self.assertEqual([account.balance(t) for t in (1, 2, 3, 4)], [5, 0, 0, 0])

    def test_refusal_is_final(self):
        account = self.account_type()
        self.assert_refused(account, 5, 10)
        account.deposit(1, 10)
        self.assertEqual(account.balance(5), 10)


    def test_a_dip_between_two_entries_at_one_time_counts(self):
        # At time 5 the balance falls to 1 and then rises to 21 in the same moment.
        account = self.account_type()
        account.deposit(2, 10)
        account.withdraw(5, 9)
        account.deposit(5, 20)
        self.assert_refused(account, 3, 2)
        self.assertEqual(account.withdraw(3, 1), 1)
        # A withdrawal at time 5 comes after both entries, so the dip is behind it.
        self.assertEqual(account.withdraw(5, 20), 20)
        self.assertEqual([account.balance(t) for t in (2, 3, 5)], [10, 9, 0])

    def test_many_refusals_lose_no_entry(self):
        account = self.account_type()
        for when in range(0, 200, 2):
            account.deposit(when, 1)
        for when in range(199, -1, -1):
            self.assert_refused(account, when, when // 2 + 2)
        self.assertEqual(
            [r.timestamp for r in account.transaction_history(0, 199)], list(range(0, 200, 2))
        )
        self.assertEqual([account.balance(t) for t in (0, 99, 199)], [1, 50, 100])


class LateEntryTests(LateEntryRules, unittest.TestCase):
    account_type = LateEntryBankAccount


class IndexedLateEntryTests(LateEntryRules, unittest.TestCase):
    account_type = IndexedLateEntryBankAccount

    def test_many_late_entries_are_fast(self):
        # Every entry comes before all stored ones, which is the worst order.
        size = 20_000
        account = IndexedLateEntryBankAccount()
        begin = time.perf_counter()
        for when in range(size, 0, -1):
            account.deposit(when, 2)
            if account.withdraw(when, 1) != 1:
                self.fail(f"wrong payout at {when}")
            if time.perf_counter() - begin > 8:
                self.fail("the writes are too slow for late entries")
        for when in (0, 1, size // 2, size, size + 5):
            self.assertEqual(account.balance(when), min(when, size))
        self.assertEqual(account.totals(1, size), (2 * size, size))
        self.assertEqual(len(account.transaction_history(1, size)), 2 * size)


class BankTests(unittest.TestCase):
    def setUp(self):
        self.bank = Bank()
        for name in ("ana", "ben"):
            self.bank.open_account(name)
        self.bank.account("ana").deposit(1, 100)

    def rows(self):
        return [self.bank.account(n).transaction_history(0, 99) for n in ("ana", "ben")]

    def test_transfer_of_the_whole_balance(self):
        self.bank.transfer(1, "ana", "ben", 100)
        self.assertEqual(self.rows(), [[(1, 100), (1, -100)], [(1, 100)]])
        self.bank.transfer(4, "ben", "ana", 1)
        self.assertEqual(self.bank.account("ana").balance(4), 1)
        self.assertEqual(self.bank.account("ben").balance(4), 99)

    def test_failed_transfers_change_neither_account(self):
        self.bank.account("ben").deposit(7, 5)
        before = self.rows()
        with self.assertRaises(OverdraftError):
            self.bank.transfer(8, "ana", "ben", 101)
        bad = [
            (6, "ana", "ben", 10),  # before the last entry of the receiver
            (0, "ana", "ben", 10),  # before the last entry of both
            (8, "ana", "ana", 10),
            (8, "ana", "cy", 10),
            (8, "cy", "ana", 10),
            (8, "ana", "ben", 0),
            (8, "ana", "ben", -3),
            (8.0, "ana", "ben", 3),
            (8, ["ana"], "ben", 3),
        ]
        for args in bad:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    self.bank.transfer(*args)
                self.assertEqual(self.rows(), before)

    def test_account_ids(self):
        for bad in ("ana", "", None, 5):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.bank.open_account(bad)
        with self.assertRaises(ValueError):
            self.bank.account("cy")
        # A repeated id must not replace the old account.
        self.assertEqual(self.bank.account("ana").balance(1), 100)

    def test_random_transfers_keep_the_total(self):
        rng = random.Random(240)
        bank, names = Bank(), ["a", "b", "c"]
        expected = dict.fromkeys(names, 20)
        for name in names:
            bank.open_account(name)
            bank.account(name).deposit(0, 20)
        for when in range(1, 400):
            source, target = rng.sample(names, 2)
            amount = rng.randint(1, 15)
            if amount <= expected[source]:
                bank.transfer(when, source, target, amount)
                expected[source] -= amount
                expected[target] += amount
            else:
                with self.assertRaises(OverdraftError):
                    bank.transfer(when, source, target, amount)
            balances = {name: bank.account(name).balance(when) for name in names}
            self.assertEqual(balances, expected)
        self.assertEqual(sum(expected.values()), 60)


if __name__ == "__main__":
    unittest.main()
