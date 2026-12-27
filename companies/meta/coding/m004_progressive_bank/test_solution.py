"""Tests for m004. They import only from the module `solution`."""
import random
import unittest

from solution import DAY_SECONDS, Bank, PendingTransferBank


class NaiveBank:
    """Brute force for both versions: linear scans and a full copy of all balances per change."""

    def __init__(self, window=None, payments_count=False):
        self.window = window              # None selects the scheduled-payment version
        self.payments_count = payments_count
        self.balance, self.outgoing = {}, {}
        self.snapshots = []               # (time, copy of every balance)
        self.open = []                    # [due, number, source, target, amount]
        self.number = 0

    def snap(self, time):
        self.snapshots.append((time, dict(self.balance)))

    def sweep(self, now):
        while True:
            due = [e for e in self.open if e[0] <= now]
            if not due:
                return
            event = min(due, key=lambda e: (e[0], e[1]))
            self.open.remove(event)
            time, _, source, _, amount = event
            if self.window is not None:
                self.balance[source] += amount
            elif self.balance[source] >= amount:
                self.balance[source] -= amount
                if self.payments_count:
                    self.outgoing[source] += amount
            self.snap(time)

    def create_account(self, t, a):
        self.sweep(t)
        if a in self.balance:
            return False
        self.balance[a] = self.outgoing[a] = 0
        self.snap(t)
        return True

    def deposit(self, t, a, amount):
        self.sweep(t)
        if a not in self.balance:
            return None
        self.balance[a] += amount
        self.snap(t)
        return self.balance[a]

    def transfer(self, t, s, g, amount):
        self.sweep(t)
        if s == g or s not in self.balance or g not in self.balance or self.balance[s] < amount:
            return None
        self.balance[s] -= amount
        if self.window is None:
            self.balance[g] += amount
            self.outgoing[s] += amount
            self.snap(t)
            return self.balance[s]
        self.snap(t)
        self.number += 1
        self.open.append([t + self.window, self.number, s, g, amount])
        return f"transfer{self.number}"

    def accept_transfer(self, t, a, event_id):
        self.sweep(t)
        for e in self.open:
            if f"transfer{e[1]}" == event_id and e[3] == a:
                self.open.remove(e)
                self.balance[a] += e[4]
                self.outgoing[e[2]] += e[4]
                self.snap(t)
                return True
        return False

    def schedule_payment(self, t, a, amount, delay):
        self.sweep(t)
        if a not in self.balance:
            return None
        self.number += 1
        self.open.append([t + delay, self.number, a, None, amount])
        return f"payment{self.number}"

    def cancel_payment(self, t, a, event_id):
        self.sweep(t)
        for e in self.open:
            if f"payment{e[1]}" == event_id and e[2] == a:
                self.open.remove(e)
                return True
        return False

    def top(self, t, n):
        self.sweep(t)
        order = sorted(self.outgoing.items(), key=lambda p: (-p[1], p[0]))
        return [f"{a}({v})" for a, v in order][:n]

    top_spenders = top_activity = top

    def merge_accounts(self, t, a, b):
        self.sweep(t)
        if a == b or a not in self.balance or b not in self.balance:
            return False
        self.balance[a] += self.balance.pop(b)
        self.outgoing[a] += self.outgoing.pop(b)
        for e in self.open:
            e[2] = a if e[2] == b else e[2]
            e[3] = a if e[3] == b else e[3]
        self.snap(t)
        return True

    def get_balance(self, t, a, time_at):
        self.sweep(t)
        answer = None
        for time, balances in self.snapshots:
            if time <= time_at:
                answer = balances.get(a)
        return answer


def funded(bank, **amounts):
    """Open each account at time 0 and deposit its amount."""
    for name, amount in amounts.items():
        bank.create_account(0, name)
        if amount:
            bank.deposit(0, name, amount)
    return bank


class QuestionExamples(unittest.TestCase):
    def test_example_1_levels_1_and_2(self):
        b = Bank()
        self.assertIs(b.create_account(1, "ana"), True)
        self.assertIs(b.create_account(2, "ana"), False)
        self.assertIs(b.create_account(3, "bo"), True)
        self.assertEqual(b.deposit(4, "ana", 100), 100)
        self.assertIsNone(b.deposit(5, "cy", 10))
        self.assertEqual(b.transfer(6, "ana", "bo", 30), 70)
        self.assertIsNone(b.transfer(7, "ana", "ana", 5))
        self.assertIsNone(b.transfer(8, "bo", "ana", 31))
        self.assertEqual(b.transfer(9, "bo", "ana", 30), 0)
        self.assertEqual(b.top_spenders(10, 5), ["ana(30)", "bo(30)"])
        self.assertEqual(b.top_spenders(11, 1), ["ana(30)"])

    def test_example_2_level_3(self):
        b = Bank()
        b.create_account(1, "ana")
        b.deposit(2, "ana", 100)
        self.assertEqual(b.schedule_payment(3, "ana", 40, 10), "payment1")
        self.assertEqual(b.schedule_payment(4, "ana", 25, 20), "payment2")
        self.assertIsNone(b.schedule_payment(5, "cy", 1, 1))
        self.assertEqual(b.deposit(12, "ana", 1), 101)
        self.assertEqual(b.deposit(13, "ana", 1), 62)
        self.assertIs(b.cancel_payment(14, "ana", "payment1"), False)
        self.assertIs(b.cancel_payment(15, "ana", "payment2"), True)
        self.assertEqual(b.deposit(30, "ana", 1), 63)

    def test_example_3_level_4(self):
        b = Bank()
        b.create_account(1, "ana")
        b.create_account(2, "bo")
        b.deposit(3, "ana", 100)
        b.deposit(4, "bo", 50)
        b.schedule_payment(5, "bo", 20, 10)
        self.assertIs(b.merge_accounts(8, "ana", "bo"), True)
        self.assertEqual(b.get_balance(20, "ana", 7), 100)
        self.assertEqual(b.get_balance(21, "ana", 8), 150)
        self.assertEqual(b.get_balance(22, "ana", 15), 130)
        self.assertEqual(b.get_balance(23, "bo", 7), 50)
        self.assertIsNone(b.get_balance(24, "bo", 8))
        self.assertIsNone(b.get_balance(25, "bo", 1))

    def test_example_4_pending_transfers(self):
        b = PendingTransferBank(window=10)
        b.create_account(1, "ana")
        b.create_account(2, "bo")
        b.deposit(3, "ana", 100)
        self.assertEqual(b.transfer(4, "ana", "bo", 60), "transfer1")
        self.assertEqual(b.get_balance(5, "ana", 5), 40)
        self.assertIs(b.accept_transfer(6, "ana", "transfer1"), False)
        self.assertIs(b.accept_transfer(7, "bo", "transfer1"), True)
        self.assertEqual(b.transfer(8, "ana", "bo", 40), "transfer2")
        self.assertIs(b.accept_transfer(18, "bo", "transfer2"), False)
        self.assertEqual(b.get_balance(19, "ana", 17), 0)
        self.assertEqual(b.get_balance(20, "ana", 18), 40)
        self.assertEqual(b.top_activity(21, 2), ["ana(60)", "bo(0)"])


class BankTests(unittest.TestCase):
    def test_exact_balance_transfer_and_missing_accounts(self):
        b = funded(Bank(), a=10, b=0)
        self.assertIsNone(b.transfer(1, "a", "b", 11))
        self.assertIsNone(b.transfer(1, "a", "x", 1))
        self.assertIsNone(b.transfer(1, "x", "a", 1))
        self.assertEqual(b.transfer(1, "a", "b", 10), 0)

    def test_rank_ties_limits_and_zero_totals(self):
        b = funded(Bank(), b=10, a10=10, a2=10, Z=0)
        for s in ("b", "a10", "a2"):
            b.transfer(1, s, "Z", 5)
        self.assertEqual(b.top_spenders(1, 9), ["a10(5)", "a2(5)", "b(5)", "Z(0)"])
        self.assertEqual(b.top_spenders(1, 0), [])
        self.assertEqual(Bank().top_spenders(0, 3), [])

    def test_failed_transfer_does_not_count(self):
        b = funded(Bank(), a=5, b=0)
        b.transfer(1, "a", "b", 6)
        self.assertEqual(b.top_spenders(1, 1), ["a(0)"])

    def test_payment_runs_before_a_call_at_its_due_time(self):
        b = funded(Bank(), a=10, b=0)
        b.schedule_payment(1, "a", 6, 4)
        self.assertIsNone(b.transfer(5, "a", "b", 5))
        self.assertIs(b.cancel_payment(5, "a", "payment1"), False)

    def test_cancel_one_tick_before_due(self):
        b = funded(Bank(), a=10)
        b.schedule_payment(1, "a", 6, 4)
        self.assertIs(b.cancel_payment(4, "a", "payment1"), True)
        self.assertIs(b.cancel_payment(4, "a", "payment1"), False)
        self.assertEqual(b.get_balance(9, "a", 9), 10)

    def test_same_due_time_runs_in_creation_order(self):
        b = funded(Bank(), a=10)
        b.schedule_payment(1, "a", 7, 9)
        b.schedule_payment(2, "a", 6, 8)
        self.assertEqual(b.get_balance(10, "a", 10), 3)

    def test_creation_order_is_numeric_past_payment9(self):
        b = funded(Bank(), a=100)
        for amount in [1] * 8 + [90, 80]:  # payment9 takes 90, then payment10 cannot pay
            b.schedule_payment(1, "a", amount, 5)
        self.assertEqual(b.get_balance(6, "a", 6), 2)

    def test_earlier_due_runs_first_even_if_created_later(self):
        b = funded(Bank(), a=10)
        b.schedule_payment(1, "a", 7, 20)
        b.schedule_payment(2, "a", 6, 3)
        self.assertEqual(b.get_balance(50, "a", 50), 4)

    def test_short_payment_is_skipped_and_never_retried(self):
        b = funded(Bank(), a=5)
        b.schedule_payment(1, "a", 6, 1)
        self.assertEqual(b.deposit(2, "a", 100), 105)
        self.assertEqual(b.deposit(3, "a", 1), 106)
        self.assertIs(b.cancel_payment(3, "a", "payment1"), False)

    def test_payment_of_the_whole_balance_runs(self):
        b = funded(Bank(), a=5)
        b.schedule_payment(1, "a", 5, 1)
        self.assertEqual(b.get_balance(2, "a", 2), 0)

    def test_zero_delay_runs_before_the_next_call(self):
        b = funded(Bank(), a=5)
        b.schedule_payment(3, "a", 2, 0)
        self.assertIs(b.cancel_payment(3, "a", "payment1"), False)
        self.assertEqual(b.get_balance(3, "a", 3), 3)

    def test_cancel_wrong_owner_or_unknown(self):
        b = funded(Bank(), a=5, b=5)
        b.schedule_payment(1, "a", 2, 5)
        for owner, pid in (("b", "payment1"), ("a", "payment2"), ("x", "payment1")):
            self.assertIs(b.cancel_payment(2, owner, pid), False)
        self.assertEqual(b.get_balance(6, "a", 6), 3)

    def test_refused_schedule_uses_no_number(self):
        b = funded(Bank(), a=5)
        self.assertIsNone(b.schedule_payment(1, "x", 2, 5))
        self.assertEqual(b.schedule_payment(1, "a", 2, 5), "payment1")

    def test_payments_and_the_rank(self):
        for flag, expected in ((False, ["a(0)"]), (True, ["a(2)"])):
            b = funded(Bank(payments_count_as_spending=flag), a=5)
            b.schedule_payment(1, "a", 2, 1)
            self.assertEqual(b.top_spenders(2, 1), expected)

    def test_skipped_payment_is_not_spending(self):
        b = funded(Bank(payments_count_as_spending=True), a=1)
        b.schedule_payment(1, "a", 2, 1)
        self.assertEqual(b.top_spenders(2, 1), ["a(0)"])

    def test_late_processing_keeps_the_due_time_in_history(self):
        b = funded(Bank(), a=10)
        b.schedule_payment(1, "a", 4, 4)
        self.assertEqual(b.get_balance(100, "a", 4), 10)
        self.assertEqual(b.get_balance(100, "a", 5), 6)

    def test_merge_refusals(self):
        b = funded(Bank(), a=1)
        self.assertIs(b.merge_accounts(1, "a", "a"), False)
        self.assertIs(b.merge_accounts(1, "a", "x"), False)
        self.assertIs(b.merge_accounts(1, "x", "a"), False)
        self.assertEqual(b.get_balance(1, "a", 1), 1)

    def test_merge_adds_totals_and_moves_payments(self):
        b = funded(Bank(), a=10, b=10, c=0)
        b.transfer(1, "a", "c", 3)
        b.transfer(1, "b", "a", 4)
        b.schedule_payment(2, "b", 5, 10)
        self.assertIs(b.merge_accounts(3, "a", "b"), True)
        self.assertEqual(b.top_spenders(3, 5), ["a(7)", "c(0)"])
        self.assertIsNone(b.deposit(3, "b", 1))
        self.assertIs(b.cancel_payment(4, "b", "payment1"), False)
        self.assertIs(b.cancel_payment(4, "a", "payment1"), True)

    def test_payment_due_at_merge_time_uses_the_old_account(self):
        b = funded(Bank(), a=100, b=1)
        b.schedule_payment(1, "b", 50, 4)
        b.merge_accounts(5, "a", "b")
        self.assertEqual(b.get_balance(5, "a", 5), 101)

    def test_reopened_id_is_a_new_account(self):
        b = funded(Bank(), a=0, b=10)
        b.schedule_payment(1, "b", 4, 9)
        b.merge_accounts(3, "a", "b")
        self.assertIs(b.create_account(6, "b"), True)
        b.deposit(6, "b", 50)
        got = [b.get_balance(20, "b", t) for t in (2, 3, 5, 6, 20)]
        self.assertEqual(got, [10, None, None, 50, 50])
        self.assertEqual(b.get_balance(20, "a", 20), 6)

    def test_chain_of_merges_carries_the_payment(self):
        b = funded(Bank(), a=0, b=0, c=9)
        b.schedule_payment(1, "c", 4, 9)
        b.merge_accounts(2, "b", "c")
        b.merge_accounts(3, "a", "b")
        self.assertEqual(b.get_balance(10, "a", 10), 5)

    def test_merged_payments_keep_the_global_creation_order(self):
        # Both payments are due at 9. The moved payment1 runs first, so payment2 cannot pay.
        b = funded(Bank(), a=4, b=6)
        b.schedule_payment(1, "b", 8, 8)
        b.schedule_payment(1, "a", 3, 8)
        b.merge_accounts(2, "a", "b")
        self.assertEqual(b.get_balance(9, "a", 9), 2)

    def test_payment_ids_match_exactly(self):
        b = funded(Bank(), a=5)
        b.schedule_payment(1, "a", 2, 5)
        for near in ("payment01", "Payment1", " payment1", "payment\u0661", "1"):
            self.assertIs(b.cancel_payment(2, "a", near), False)
        self.assertIs(b.cancel_payment(2, "a", "payment1"), True)

    def test_same_time_changes_last_one_wins(self):
        b = funded(Bank(), a=1)
        b.deposit(5, "a", 1)
        b.deposit(5, "a", 1)
        self.assertEqual(b.get_balance(5, "a", 5), 3)
        self.assertEqual(b.get_balance(5, "a", 4), 1)
        self.assertIsNone(b.get_balance(5, "never", 5))


class PendingTests(unittest.TestCase):
    def test_default_window_is_one_day(self):
        self.assertEqual(DAY_SECONDS, 24 * 60 * 60)
        for wait, ok in ((DAY_SECONDS - 1, True), (DAY_SECONDS, False)):
            b = funded(PendingTransferBank(), a=5, b=0)
            b.transfer(1, "a", "b", 5)
            self.assertIs(b.accept_transfer(1 + wait, "b", "transfer1"), ok)
            self.assertEqual(b.get_balance(1 + wait, "a", 1 + wait), 0 if ok else 5)

    def test_accept_once_and_refusals(self):
        b = funded(PendingTransferBank(10), a=5, b=0)
        self.assertIsNone(b.transfer(1, "a", "a", 1))
        self.assertIsNone(b.transfer(1, "a", "x", 1))
        self.assertIsNone(b.transfer(1, "x", "a", 1))
        self.assertIsNone(b.transfer(1, "a", "b", 6))
        self.assertEqual(b.transfer(1, "a", "b", 5), "transfer1")
        self.assertIs(b.accept_transfer(2, "b", "transfer9"), False)
        self.assertIs(b.accept_transfer(2, "b", "transfer1"), True)
        self.assertIs(b.accept_transfer(2, "b", "transfer1"), False)

    def test_only_accepted_money_counts(self):
        b = funded(PendingTransferBank(10), a=9, b=0)
        b.transfer(1, "a", "b", 4)
        self.assertEqual(b.top_activity(2, 1), ["a(0)"])
        b.accept_transfer(3, "b", "transfer1")
        self.assertEqual(b.top_activity(3, 1), ["a(4)"])
        b.transfer(4, "a", "b", 5)
        self.assertEqual(b.top_activity(14, 1), ["a(4)"])

    def test_merge_moves_both_sides(self):
        b = funded(PendingTransferBank(10), a=0, b=9, c=9)
        b.transfer(1, "b", "c", 4)   # refund must reach a
        b.transfer(2, "c", "b", 5)   # a must be able to accept
        b.merge_accounts(3, "a", "b")
        self.assertIs(b.accept_transfer(4, "b", "transfer2"), False)
        self.assertIs(b.accept_transfer(4, "a", "transfer2"), True)
        self.assertEqual(b.get_balance(11, "a", 10), 10)
        self.assertEqual(b.get_balance(11, "a", 11), 14)

    def test_chain_of_merges_carries_both_sides(self):
        b = funded(PendingTransferBank(10), a=0, b=0, c=9, d=6)
        b.transfer(1, "c", "d", 4)
        b.transfer(1, "d", "c", 6)
        b.merge_accounts(2, "b", "c")
        b.merge_accounts(3, "a", "b")
        self.assertIs(b.accept_transfer(4, "a", "transfer2"), True)
        self.assertEqual(b.get_balance(11, "a", 11), 15)

    def test_merge_of_an_account_that_holds_both_sides(self):
        # After the first merge, b is both the source and the target of transfer1.
        for accept in (True, False):
            b = funded(PendingTransferBank(10), a=0, b=9, c=0)
            b.transfer(1, "b", "c", 9)
            b.merge_accounts(2, "b", "c")
            b.merge_accounts(3, "a", "b")
            self.assertIs(b.create_account(3, "b"), True)
            self.assertIs(b.accept_transfer(4, "b", "transfer1"), False)
            if accept:
                self.assertIs(b.accept_transfer(5, "a", "transfer1"), True)
            self.assertEqual(b.get_balance(11, "a", 11), 9)
            self.assertEqual(b.get_balance(11, "b", 11), 0)

    def test_transfer_between_the_merged_pair_stays_open(self):
        for accept in (True, False):
            b = funded(PendingTransferBank(10), a=0, b=9)
            b.transfer(1, "b", "a", 9)
            b.merge_accounts(2, "a", "b")
            self.assertEqual(b.get_balance(2, "a", 2), 0)
            if accept:
                self.assertIs(b.accept_transfer(3, "a", "transfer1"), True)
            self.assertEqual(b.get_balance(11, "a", 11), 9)
            self.assertEqual(b.top_activity(11, 1), ["a(9)" if accept else "a(0)"])


class ValidationTests(unittest.TestCase):
    def test_bad_arguments_raise_and_change_nothing(self):
        for make in (Bank, PendingTransferBank):
            b = funded(make(), a=10, b=0)
            b.deposit(5, "a", 1)
            calls = [
                lambda: b.deposit(4, "a", 1), lambda: b.deposit(-1, "a", 1),
                lambda: b.deposit(9, "a", 0), lambda: b.deposit(9, "a", -3),
                lambda: b.deposit(9, "a", True), lambda: b.deposit(9, "a", 1.5),
                lambda: b.deposit(9.0, "a", 1), lambda: b.create_account(9, ""),
                lambda: b.create_account(9, 7), lambda: b.transfer(9, "a", "b", 0),
                lambda: b.transfer(9, "a", "", 1), lambda: b.merge_accounts(9, "", "a"),
                lambda: b.get_balance(9, "a", 10), lambda: b.get_balance(9, "a", -1),
                lambda: b.get_balance(4, "a", 4),
            ]
            for i, call in enumerate(calls):
                with self.subTest(bank=make.__name__, call=i), self.assertRaises(ValueError):
                    call()
            self.assertEqual(b.deposit(5, "a", 1), 12)  # the clock is still at 5

    def test_version_specific_arguments(self):
        b, p = funded(Bank(), a=10), funded(PendingTransferBank(), a=10)
        calls = [
            lambda: b.top_spenders(1, -1), lambda: b.schedule_payment(1, "a", 0, 1),
            lambda: b.schedule_payment(1, "a", 1, -1), lambda: b.cancel_payment(1, "a", ""),
            lambda: p.top_activity(1, -1), lambda: p.accept_transfer(1, "a", ""),
            lambda: PendingTransferBank(0),
        ]
        for i, call in enumerate(calls):
            with self.subTest(call=i), self.assertRaises(ValueError):
                call()
        self.assertEqual(b.schedule_payment(0, "a", 1, 1), "payment1")


class RandomizedTests(unittest.TestCase):
    NAMES = ["a", "b", "c", "d10", "d2"]

    def compare(self, real, naive, rng, own_ops, prefix, top):
        t, deposited = 0, 0
        for _ in range(70):
            t += rng.choice([0, 0, 1, 1, 2, 5])
            x, y = rng.choice(self.NAMES), rng.choice(self.NAMES)
            amount, number = rng.randint(1, 12), rng.randint(1, max(1, naive.number))
            op, args = rng.choice([
                ("create_account", (x,)), ("create_account", (x,)), ("deposit", (x, amount)),
                ("deposit", (x, amount)), ("transfer", (x, y, amount)), ("transfer", (x, y, amount)),
                ("merge_accounts", (x, y)), (top, (rng.randint(0, 6),)),
                ("get_balance", (x, rng.randint(0, t))),
            ] + own_ops(x, amount, rng.randint(0, 8), f"{prefix}{number}"))
            want = getattr(naive, op)(t, *args)
            self.assertEqual(getattr(real, op)(t, *args), want, (op, t, args))
            if op == "deposit" and want is not None:
                deposited += amount
        for name in self.NAMES:
            for past in range(t + 1):
                self.assertEqual(real.get_balance(t, name, past), naive.get_balance(t, name, past))
        return deposited

    def test_scheduled_payments_against_brute_force(self):
        rng = random.Random(4)
        for case in range(250):
            flag = case % 2 == 0
            self.compare(Bank(payments_count_as_spending=flag), NaiveBank(payments_count=flag), rng,
                         lambda x, amount, delay, eid: [("schedule_payment", (x, amount, delay)),
                                                        ("schedule_payment", (x, amount, delay)),
                                                        ("cancel_payment", (x, eid))],
                         "payment", "top_spenders")

    def test_pending_transfers_against_brute_force(self):
        rng = random.Random(44)
        for _ in range(250):
            window = rng.randint(1, 9)
            naive, real = NaiveBank(window=window), PendingTransferBank(window)
            deposited = self.compare(real, naive, rng,
                                     lambda x, amount, delay, eid: [("accept_transfer", (x, eid))] * 3,
                                     "transfer", "top_activity")
            # No money appears or disappears: after all windows end, balances equal deposits.
            end = 10_000
            total = sum(real.get_balance(end, name, end) or 0 for name in self.NAMES)
            self.assertEqual(total, deposited)

    def test_many_events(self):
        b = funded(Bank(), a=20_000)
        for i in range(20_000):
            b.schedule_payment(1, "a", 1, 1 + i)
        for k in range(0, 20_001, 7):
            self.assertEqual(b.get_balance(30_000, "a", 1 + k), 20_000 - k)


if __name__ == "__main__":
    unittest.main()
