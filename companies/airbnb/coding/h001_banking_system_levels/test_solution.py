"""Tests for h001. They import only from the module `solution`."""
import random
import unittest

from solution import (CANCELLED, CASHBACK_RECEIVED, DAY_SECONDS, FAILED, IN_PROGRESS, PROCESSED,
                      SCHEDULED, ActivityBank, Bank, CashbackWorkspaces, ScheduledWorkspaces)


class Naive:
    """Brute force for all four versions. It scans every event and copies every balance."""

    def __init__(self, kind, delay=0, percent=0):
        self.kind, self.delay, self.percent = kind, delay, percent
        self.balance, self.total = {}, {}
        self.snapshots = []  # (time, copy of all balances)
        self.trail = {}      # id -> {time: balance} since the id was last opened
        self.events = []     # dicts that are never removed
        if kind == "bank":
            self.word = "payment"
        elif kind == "cashback":
            self.word = "transaction"
        else:
            self.word = "transfer"

    def move(self, a, delta, time):
        if delta:
            self.balance[a] += delta
            self.trail[a][time] = self.balance[a]
        self.snapshots.append((time, dict(self.balance)))

    def settle(self, now):
        while True:
            due = [e for e in self.events if e["state"] == SCHEDULED and e["due"] <= now]
            if not due:
                return
            e = min(due, key=lambda e: (e["due"], e["number"]))
            a, amount = e["source"], e["amount"]
            e["state"] = PROCESSED
            if self.kind == "activity":
                e["state"] = FAILED
                self.move(a, amount, e["due"])
            elif self.kind == "cashback":
                self.move(a, amount * self.percent // 100, e["due"])
            elif self.balance[a] < amount:
                e["state"] = FAILED
            else:
                self.move(a, -amount, e["due"])
                self.total[a] += amount
                if e["target"] is not None:
                    self.move(e["target"], amount, e["due"])

    def new_event(self, source, target, amount, due):
        number = len(self.events) + 1
        self.events.append(dict(number=number, source=source, target=target, amount=amount,
                                due=due, state=SCHEDULED))
        return f"{self.word}{number}"

    def find(self, side, a, event_id):
        for e in self.events:
            if f"{self.word}{e['number']}" == event_id and a in self.balance and e[side] == a:
                return e
        return None

    def create(self, t, a):
        self.settle(t)
        if a in self.balance:
            return False
        self.balance[a] = self.total[a] = 0
        self.trail[a] = {t: 0}
        self.move(a, 0, t)
        return True

    def add(self, t, a, amount):
        self.settle(t)
        if a not in self.balance:
            return None
        self.move(a, amount, t)
        if self.kind == "activity":
            self.total[a] += amount
        return self.balance[a]

    def pay(self, t, a, amount):
        self.settle(t)
        if self.balance.get(a, -1) < amount:
            return None
        self.move(a, -amount, t)
        self.total[a] += amount
        if self.kind == "cashback":
            return self.new_event(a, None, amount, t + self.delay)
        return self.balance[a]

    def transfer(self, t, s, g, amount):
        self.settle(t)
        if s == g or g not in self.balance or self.balance.get(s, -1) < amount:
            return None
        self.move(s, -amount, t)
        if self.kind == "activity":
            return self.new_event(s, g, amount, t + self.delay)
        self.move(g, amount, t)
        self.total[s] += amount
        return self.balance[s]

    def accept(self, t, a, event_id):
        self.settle(t)
        e = self.find("target", a, event_id)
        if e is None or e["state"] != SCHEDULED:
            return False
        e["state"] = PROCESSED
        self.move(a, e["amount"], t)
        self.total[a] += e["amount"]
        self.total[e["source"]] += e["amount"]
        return True

    def schedule(self, t, a, amount, delay):
        self.settle(t)
        return self.new_event(a, None, amount, t + delay) if a in self.balance else None

    def plan(self, t, s, g, amount, run_at):
        self.settle(t)
        if s == g or s not in self.balance or g not in self.balance:
            return None
        return self.new_event(s, g, amount, run_at)

    def cancel(self, t, a, event_id):
        self.settle(t)
        e = self.find("source", a, event_id)
        if e is None or e["state"] != SCHEDULED:
            return False
        e["state"] = CANCELLED
        return True

    def status(self, t, a, event_id):
        self.settle(t)
        e = self.find("source", a, event_id)
        if e is None:
            return None
        if self.kind == "cashback":
            return IN_PROGRESS if e["state"] == SCHEDULED else CASHBACK_RECEIVED
        return e["state"]

    def top(self, t, n):
        self.settle(t)
        order = sorted(self.total.items(), key=lambda p: (-p[1], p[0]))
        return [f"{a}({v})" for a, v in order][:n]

    def merge(self, t, a, b):
        self.settle(t)
        if a == b or a not in self.balance or b not in self.balance:
            return False
        for e in self.events:
            if b in (e["source"], e["target"]):
                if self.kind == "workspaces":
                    e["state"] = CANCELLED if e["state"] == SCHEDULED else e["state"]
                    continue
                e["source"] = a if e["source"] == b else e["source"]
                e["target"] = a if e["target"] == b else e["target"]
        credit = self.balance.pop(b)
        self.total[a] += self.total.pop(b)
        self.move(a, credit, t)
        return True

    def past(self, t, a, time_at):
        self.settle(t)
        answer = None
        for time, balances in self.snapshots:
            if time <= time_at:
                answer = balances.get(a)
        return answer

    def history(self, t, a):
        self.settle(t)
        return sorted(self.trail[a].items()) if a in self.balance else None


def funded(bank, **amounts):
    """Open each account at time 0 and add its amount."""
    opener = getattr(bank, "create_account", None) or bank.create_workspace
    adder = getattr(bank, "deposit", None) or bank.add_credits
    for name, amount in amounts.items():
        opener(0, name)
        if amount:
            adder(0, name, amount)
    return bank


class QuestionExamples(unittest.TestCase):
    def run_table(self, bank, rows):
        for method, args, expected in rows:
            with self.subTest(method=method, args=args):
                self.assertEqual(getattr(bank, method)(*args), expected)

    def test_example_1_levels_1_and_2(self):
        self.run_table(Bank(), [
            ("create_account", (1, "ana"), True),
            ("create_account", (2, "ana"), False),
            ("create_account", (3, "bo"), True),
            ("deposit", (4, "ana", 100), 100),
            ("deposit", (5, "cy", 10), None),
            ("transfer", (6, "ana", "bo", 30), 70),
            ("transfer", (7, "ana", "ana", 5), None),
            ("transfer", (8, "bo", "ana", 31), None),
            ("transfer", (9, "bo", "ana", 30), 0),
            ("top_spenders", (10, 5), ["ana(30)", "bo(30)"]),
            ("top_spenders", (11, 1), ["ana(30)"]),
        ])

    def test_example_2_level_3(self):
        self.run_table(Bank(), [
            ("create_account", (1, "ana"), True),
            ("deposit", (2, "ana", 100), 100),
            ("schedule_payment", (3, "ana", 40, 10), "payment1"),
            ("schedule_payment", (4, "ana", 25, 20), "payment2"),
            ("schedule_payment", (5, "ana", 500, 10), "payment3"),
            ("schedule_payment", (6, "cy", 1, 1), None),
            ("get_payment_status", (12, "ana", "payment1"), "SCHEDULED"),
            ("deposit", (12, "ana", 1), 101),
            ("deposit", (13, "ana", 1), 62),
            ("get_payment_status", (13, "ana", "payment1"), "PROCESSED"),
            ("cancel_payment", (14, "ana", "payment1"), False),
            ("cancel_payment", (15, "ana", "payment2"), True),
            ("get_payment_status", (15, "ana", "payment2"), "CANCELLED"),
            ("get_payment_status", (15, "ana", "payment3"), "FAILED"),
            ("deposit", (30, "ana", 1), 63),
            ("top_spenders", (31, 1), ["ana(40)"]),
        ])

    def test_example_3_level_4(self):
        self.run_table(Bank(), [
            ("create_account", (1, "ana"), True),
            ("create_account", (2, "bo"), True),
            ("deposit", (3, "ana", 100), 100),
            ("deposit", (4, "bo", 50), 50),
            ("schedule_payment", (5, "bo", 20, 10), "payment1"),
            ("merge_accounts", (8, "ana", "bo"), True),
            ("get_payment_status", (9, "ana", "payment1"), "SCHEDULED"),
            ("get_payment_status", (9, "bo", "payment1"), None),
            ("get_balance", (20, "ana", 7), 100),
            ("get_balance", (21, "ana", 8), 150),
            ("get_balance", (22, "ana", 15), 130),
            ("get_balance", (23, "bo", 7), 50),
            ("get_balance", (24, "bo", 8), None),
            ("get_balance", (25, "bo", 1), None),
            ("top_spenders", (26, 5), ["ana(20)"]),
        ])

    def test_example_4_activity_bank(self):
        self.run_table(ActivityBank(window=10), [
            ("create_account", (1, "ana"), True),
            ("create_account", (2, "bo"), True),
            ("deposit", (3, "ana", 100), 100),
            ("pay", (4, "ana", 10), 90),
            ("pay", (4, "ana", 91), None),
            ("top_activity", (5, 2), ["ana(110)", "bo(0)"]),
            ("transfer", (6, "ana", "bo", 60), "transfer1"),
            ("get_balance", (6, "ana", 6), 30),
            ("top_activity", (6, 2), ["ana(110)", "bo(0)"]),
            ("accept_transfer", (7, "ana", "transfer1"), False),
            ("accept_transfer", (7, "bo", "transfer1"), True),
            ("accept_transfer", (7, "bo", "transfer1"), False),
            ("top_activity", (7, 2), ["ana(170)", "bo(60)"]),
            ("transfer", (8, "ana", "bo", 30), "transfer2"),
            ("accept_transfer", (18, "bo", "transfer2"), False),
            ("get_balance", (19, "ana", 17), 0),
            ("get_balance", (20, "ana", 18), 30),
            ("top_activity", (21, 2), ["ana(170)", "bo(60)"]),
        ])

    def test_example_5_scheduled_workspaces(self):
        self.run_table(ScheduledWorkspaces(), [
            ("create_workspace", (1, "ana"), True),
            ("create_workspace", (1, "bo"), True),
            ("add_credits", (2, "ana", 100), 100),
            ("add_credits", (2, "bo", 50), 50),
            ("transfer_credits", (3, "ana", "bo", 10), 90),
            ("schedule_transfer", (4, "bo", "ana", 20, 8), "transfer1"),
            ("schedule_transfer", (4, "bo", "ana", 5, 9), "transfer2"),
            ("schedule_transfer", (4, "ana", "bo", 7, 6), "transfer3"),
            ("cancel_transfer", (5, "ana", "transfer3"), True),
            ("merge_workspaces", (8, "ana", "bo"), True),
            ("cancel_transfer", (8, "ana", "transfer2"), False),
            ("top_workspaces", (9, 3), ["ana(30)"]),
            ("balance_history", (10, "ana"), [(1, 0), (2, 100), (3, 90), (8, 150)]),
            ("balance_history", (10, "bo"), None),
        ])

    def test_example_6_cashback_workspaces(self):
        self.run_table(CashbackWorkspaces(), [
            ("create_workspace", (1, "ana"), True),
            ("create_workspace", (2, "bo"), True),
            ("add_credits", (3, "bo", 1000), 1000),
            ("transfer_credits", (4, "bo", "ana", 100), 900),
            ("spend", (5, "bo", 600), "transaction1"),
            ("top_workspaces", (6, 2), ["bo(700)", "ana(0)"]),
            ("merge_workspaces", (7, "ana", "bo"), True),
            ("get_cashback_status", (86404, "ana", "transaction1"), "IN_PROGRESS"),
            ("get_cashback_status", (86405, "ana", "transaction1"), "CASHBACK_RECEIVED"),
            ("get_cashback_status", (86405, "bo", "transaction1"), None),
            ("get_balance", (86410, "ana", 86404), 400),
            ("get_balance", (86410, "ana", 86405), 412),
            ("get_balance", (86410, "bo", 6), 300),
        ])


class BankTests(unittest.TestCase):
    def test_exact_balance_transfer_and_missing_accounts(self):
        b = funded(Bank(), a=10, b=0)
        self.assertIsNone(b.transfer(1, "a", "b", 11))
        self.assertIsNone(b.transfer(1, "a", "x", 1))
        self.assertIsNone(b.transfer(1, "x", "a", 1))
        self.assertEqual(b.top_spenders(1, 1), ["a(0)"])  # refused transfers do not count
        self.assertEqual(b.transfer(1, "a", "b", 10), 0)

    def test_rank_ties_limits_and_zero_totals(self):
        b = funded(Bank(), b=10, a10=10, a2=10, Z=0)
        for s in ("b", "a10", "a2"):
            b.transfer(1, s, "Z", 5)
        self.assertEqual(b.top_spenders(1, 9), ["a10(5)", "a2(5)", "b(5)", "Z(0)"])
        self.assertEqual(b.top_spenders(1, 0), [])
        self.assertEqual(Bank().top_spenders(0, 3), [])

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
        self.assertEqual(b.get_payment_status(9, "a", "payment1"), CANCELLED)
        self.assertEqual(b.get_balance(9, "a", 9), 10)

    def test_same_due_time_runs_in_creation_order(self):
        b = funded(Bank(), a=100)
        for amount in [1] * 8 + [90, 80]:  # payment9 takes 90, then payment10 cannot pay
            b.schedule_payment(1, "a", amount, 5)
        self.assertEqual(b.get_balance(6, "a", 6), 2)
        self.assertEqual(b.get_payment_status(6, "a", "payment9"), PROCESSED)
        self.assertEqual(b.get_payment_status(6, "a", "payment10"), FAILED)

    def test_earlier_due_runs_first_even_if_created_later(self):
        b = funded(Bank(), a=10)
        b.schedule_payment(1, "a", 7, 20)
        b.schedule_payment(2, "a", 6, 3)
        self.assertEqual(b.get_balance(50, "a", 50), 4)

    def test_failed_payment_is_not_retried_and_not_spending(self):
        b = funded(Bank(), a=5)
        b.schedule_payment(1, "a", 6, 1)
        self.assertEqual(b.deposit(2, "a", 100), 105)
        self.assertEqual(b.deposit(3, "a", 1), 106)
        self.assertIs(b.cancel_payment(3, "a", "payment1"), False)
        self.assertEqual(b.top_spenders(3, 1), ["a(0)"])

    def test_payment_of_the_whole_balance_and_zero_delay(self):
        b = funded(Bank(), a=5)
        b.schedule_payment(3, "a", 5, 0)
        self.assertEqual(b.get_payment_status(3, "a", "payment1"), PROCESSED)
        self.assertEqual(b.get_balance(3, "a", 3), 0)

    def test_wrong_owner_unknown_id_and_numbering(self):
        b = funded(Bank(), a=5, b=5)
        self.assertIsNone(b.schedule_payment(1, "x", 2, 5))
        self.assertEqual(b.schedule_payment(1, "a", 2, 5), "payment1")
        for owner, pid in (("b", "payment1"), ("a", "payment2"), ("x", "payment1"),
                           ("a", "payment01"), ("a", "payment\u0661"), ("a", "1")):
            self.assertIs(b.cancel_payment(2, owner, pid), False)
            self.assertIsNone(b.get_payment_status(2, owner, pid))

    def test_late_processing_keeps_the_due_time_in_history(self):
        b = funded(Bank(), a=10)
        b.schedule_payment(1, "a", 4, 4)
        self.assertEqual(b.get_balance(100, "a", 4), 10)
        self.assertEqual(b.get_balance(100, "a", 5), 6)

    def test_merge_refusals(self):
        b = funded(Bank(), a=1)
        for pair in (("a", "a"), ("a", "x"), ("x", "a")):
            self.assertIs(b.merge_accounts(1, *pair), False)
        self.assertEqual(b.get_balance(1, "a", 1), 1)

    def test_merge_keeps_finished_and_waiting_payments(self):
        b = funded(Bank(), a=10, b=10, c=0)
        b.transfer(1, "a", "c", 3)
        b.schedule_payment(1, "b", 4, 1)   # runs at 2
        b.schedule_payment(1, "b", 5, 10)  # still waiting at the merge
        self.assertIs(b.merge_accounts(3, "a", "b"), True)
        self.assertEqual(b.top_spenders(3, 5), ["a(7)", "c(0)"])
        self.assertIsNone(b.deposit(3, "b", 1))
        self.assertEqual(b.get_payment_status(3, "a", "payment1"), PROCESSED)
        self.assertIs(b.cancel_payment(4, "b", "payment2"), False)
        self.assertIs(b.cancel_payment(4, "a", "payment2"), True)

    def test_payment_due_at_merge_time_uses_the_old_account(self):
        b = funded(Bank(), a=100, b=1)
        b.schedule_payment(1, "b", 50, 4)
        b.merge_accounts(5, "a", "b")
        self.assertEqual(b.get_balance(5, "a", 5), 101)
        self.assertEqual(b.get_payment_status(5, "a", "payment1"), FAILED)

    def test_reopened_id_is_a_new_account(self):
        b = funded(Bank(), a=0, b=10)
        b.schedule_payment(1, "b", 4, 9)
        b.merge_accounts(3, "a", "b")
        self.assertIs(b.create_account(6, "b"), True)
        b.deposit(6, "b", 50)
        self.assertIsNone(b.get_payment_status(6, "b", "payment1"))
        got = [b.get_balance(20, "b", t) for t in (2, 3, 5, 6, 20)]
        self.assertEqual(got, [10, None, None, 50, 50])
        self.assertEqual(b.get_balance(20, "a", 20), 6)

    def test_long_chain_of_merges(self):
        b = funded(Bank(), a0=9)
        b.schedule_payment(1, "a0", 4, 9)
        for i in range(1, 5_000):
            b.create_account(1, f"a{i}")
            self.assertIs(b.merge_accounts(1, f"a{i}", f"a{i - 1}"), True)
        self.assertEqual(b.get_balance(10, "a4999", 10), 5)

    def test_ids_that_swap_roles_in_two_merges(self):
        b = funded(Bank(), a=10, b=10)
        b.schedule_payment(1, "b", 3, 9)     # the first b
        b.merge_accounts(2, "a", "b")
        b.create_account(3, "b")
        b.schedule_payment(3, "b", 5, 1)     # the second b, which has no money at time 4
        b.merge_accounts(5, "b", "a")        # the second b now owns everything
        self.assertEqual(b.get_payment_status(5, "b", "payment2"), FAILED)
        self.assertEqual(b.get_payment_status(5, "b", "payment1"), SCHEDULED)
        self.assertEqual(b.get_balance(10, "b", 10), 17)
        self.assertEqual([b.get_balance(10, "a", t) for t in (1, 2, 4, 5)], [10, 20, 20, None])
        self.assertEqual(b.top_spenders(10, 5), ["b(3)"])

    def test_refused_calls_still_run_what_is_due(self):
        b = funded(Bank(), a=10)
        b.schedule_payment(1, "a", 4, 2)
        self.assertIs(b.create_account(3, "a"), False)
        self.assertIsNone(b.deposit(3, "x", 1))
        self.assertEqual(b.top_spenders(3, 1), ["a(4)"])
        self.assertIs(b.cancel_payment(3, "a", "payment1"), False)

    def test_same_time_changes_last_one_wins(self):
        b = funded(Bank(), a=1)
        b.deposit(5, "a", 1)
        b.deposit(5, "a", 1)
        self.assertEqual(b.get_balance(5, "a", 5), 3)
        self.assertEqual(b.get_balance(5, "a", 4), 1)
        self.assertIsNone(b.get_balance(5, "never", 5))


class ActivityTests(unittest.TestCase):
    def test_default_window_is_one_day(self):
        self.assertEqual(DAY_SECONDS, 24 * 60 * 60)
        for wait, ok in ((DAY_SECONDS - 1, True), (DAY_SECONDS, False)):
            b = funded(ActivityBank(), a=5, b=0)
            b.transfer(1, "a", "b", 5)
            self.assertIs(b.accept_transfer(1 + wait, "b", "transfer1"), ok)
            self.assertEqual(b.get_balance(1 + wait, "a", 1 + wait), 0 if ok else 5)

    def test_refused_transfers_and_payments(self):
        b = funded(ActivityBank(10), a=5, b=0)
        for s, g, amount in (("a", "a", 1), ("a", "x", 1), ("x", "a", 1), ("a", "b", 6)):
            self.assertIsNone(b.transfer(1, s, g, amount))
        self.assertIsNone(b.pay(1, "x", 1))
        self.assertIsNone(b.deposit(1, "x", 1))
        self.assertEqual(b.transfer(1, "a", "b", 5), "transfer1")
        self.assertIsNone(b.pay(1, "a", 1))  # held money cannot be spent
        self.assertIs(b.accept_transfer(2, "b", "transfer9"), False)

    def test_merge_moves_both_directions(self):
        b = funded(ActivityBank(10), a=0, b=9, c=9)
        b.transfer(1, "b", "c", 4)   # the refund must reach a
        b.transfer(2, "c", "b", 5)   # a must be able to accept
        b.merge_accounts(3, "a", "b")
        self.assertIs(b.accept_transfer(4, "b", "transfer2"), False)
        self.assertIs(b.accept_transfer(4, "a", "transfer2"), True)
        self.assertEqual(b.get_balance(11, "a", 10), 10)
        self.assertEqual(b.get_balance(11, "a", 11), 14)
        self.assertEqual(b.top_activity(11, 2), ["a(14)", "c(14)"])

    def test_transfer_between_the_merged_pair_stays_open(self):
        for accept in (True, False):
            b = funded(ActivityBank(10), a=0, b=9)
            b.transfer(1, "b", "a", 9)
            b.merge_accounts(2, "a", "b")
            self.assertEqual(b.get_balance(2, "a", 2), 0)
            if accept:
                self.assertIs(b.accept_transfer(3, "a", "transfer1"), True)
            self.assertEqual(b.get_balance(11, "a", 11), 9)
            # Deposit 9, and then 9 out plus 9 in when the transfer completes.
            self.assertEqual(b.top_activity(11, 1), ["a(27)" if accept else "a(9)"])


class ScheduledWorkspaceTests(unittest.TestCase):
    def test_due_transfer_runs_before_the_merge_cancels_the_rest(self):
        for run_at in (5, 6):
            w = funded(ScheduledWorkspaces(), a=1, b=9, c=0)
            w.schedule_transfer(1, "b", "c", 4, run_at)
            w.merge_workspaces(5, "a", "b")
            moved = 4 if run_at == 5 else 0
            self.assertEqual(w.balance_history(9, "a"), [(0, 1), (5, 10 - moved)])
            self.assertEqual(w.balance_history(9, "c"), [(0, 0)] + ([(5, 4)] if moved else []))

    def test_merge_cancels_transfers_into_the_retired_workspace(self):
        w = funded(ScheduledWorkspaces(), a=1, b=0, c=9)
        w.schedule_transfer(1, "c", "b", 4, 8)
        w.schedule_transfer(1, "c", "a", 2, 8)
        w.merge_workspaces(5, "a", "b")
        w.create_workspace(6, "b")  # the new b must not receive the old transfer
        self.assertIs(w.cancel_transfer(7, "c", "transfer1"), False)
        self.assertEqual(w.balance_history(9, "b"), [(6, 0)])
        self.assertEqual(w.balance_history(9, "c"), [(0, 9), (8, 7)])

    def test_kept_workspace_keeps_its_own_transfers(self):
        w = funded(ScheduledWorkspaces(), a=5, b=5, c=0)
        w.schedule_transfer(1, "a", "c", 7, 8)
        w.merge_workspaces(5, "a", "b")
        self.assertEqual(w.balance_history(8, "a"), [(0, 5), (5, 10), (8, 3)])
        self.assertEqual(w.top_workspaces(8, 1), ["a(7)"])

    def test_cancel_rules(self):
        w = funded(ScheduledWorkspaces(), a=5, b=5)
        w.schedule_transfer(1, "a", "b", 2, 4)
        self.assertIs(w.cancel_transfer(3, "b", "transfer1"), False)
        self.assertIs(w.cancel_transfer(3, "x", "transfer1"), False)
        self.assertIs(w.cancel_transfer(3, "a", "transfer2"), False)
        self.assertIs(w.cancel_transfer(3, "a", "transfer1"), True)
        self.assertIs(w.cancel_transfer(3, "a", "transfer1"), False)
        w.schedule_transfer(3, "a", "b", 2, 4)
        self.assertIs(w.cancel_transfer(4, "a", "transfer2"), False)

    def test_refused_schedules_use_no_number(self):
        w = funded(ScheduledWorkspaces(), a=5, b=5)
        for s, g in (("a", "a"), ("a", "x"), ("x", "a")):
            self.assertIsNone(w.schedule_transfer(1, s, g, 1, 2))
        self.assertEqual(w.schedule_transfer(1, "a", "b", 1, 2), "transfer1")

    def test_too_few_credits_at_the_run_time(self):
        w = funded(ScheduledWorkspaces(), a=5, b=0)
        w.schedule_transfer(1, "a", "b", 6, 4)
        w.schedule_transfer(1, "a", "b", 5, 4)
        self.assertEqual(w.balance_history(5, "b"), [(0, 0), (4, 5)])

    def test_same_time_changes_and_a_reopened_id(self):
        w = funded(ScheduledWorkspaces(), a=5, b=5)
        w.add_credits(2, "a", 1)
        w.add_credits(2, "a", 1)
        w.merge_workspaces(3, "a", "b")
        w.create_workspace(3, "b")
        self.assertEqual(w.balance_history(3, "a"), [(0, 5), (2, 7), (3, 12)])
        self.assertEqual(w.balance_history(3, "b"), [(3, 0)])
        w.merge_workspaces(4, "a", "b")  # it adds 0 credits, so there is no new pair
        self.assertEqual(w.balance_history(4, "a"), [(0, 5), (2, 7), (3, 12)])


class CashbackTests(unittest.TestCase):
    def test_rounding_and_zero_cashback(self):
        for amount, back in ((49, 0), (50, 1), (99, 1), (100, 2), (10 ** 20 + 50, 2 * 10 ** 18 + 1)):
            w = funded(CashbackWorkspaces(cashback_delay=5), a=amount)
            self.assertEqual(w.spend(1, "a", amount), "transaction1")
            self.assertEqual(w.get_cashback_status(5, "a", "transaction1"), IN_PROGRESS)
            self.assertEqual(w.get_cashback_status(6, "a", "transaction1"), CASHBACK_RECEIVED)
            self.assertEqual(w.get_balance(6, "a", 6), back)
            self.assertEqual(w.top_workspaces(6, 1), [f"a({amount})"])

    def test_refused_spends_use_no_number(self):
        w = funded(CashbackWorkspaces(), a=5)
        self.assertIsNone(w.spend(1, "a", 6))
        self.assertIsNone(w.spend(1, "x", 1))
        self.assertEqual(w.spend(1, "a", 5), "transaction1")

    def test_pending_cashback_follows_two_merges(self):
        w = funded(CashbackWorkspaces(cashback_delay=9), a=0, b=0, c=100)
        w.spend(1, "c", 100)
        w.merge_workspaces(2, "b", "c")
        w.create_workspace(2, "c")
        w.merge_workspaces(3, "a", "b")
        self.assertEqual(w.get_balance(10, "a", 9), 0)
        self.assertEqual(w.get_balance(10, "a", 10), 2)
        self.assertEqual(w.get_balance(10, "c", 10), 0)

    def test_finished_spend_moves_with_a_merge(self):
        w = funded(CashbackWorkspaces(cashback_delay=2), a=0, b=100)
        w.spend(1, "b", 100)
        w.merge_workspaces(4, "a", "b")
        w.create_workspace(4, "b")
        self.assertEqual(w.get_cashback_status(4, "a", "transaction1"), CASHBACK_RECEIVED)
        self.assertIsNone(w.get_cashback_status(4, "b", "transaction1"))


class ValidationTests(unittest.TestCase):
    def test_shared_arguments(self):
        for make in (Bank, ActivityBank, ScheduledWorkspaces, CashbackWorkspaces):
            b = funded(make(), a=10, b=0)
            names = [n for n in ("create_account", "create_workspace") if hasattr(b, n)]
            add = b.deposit if hasattr(b, "deposit") else b.add_credits
            send = b.transfer if hasattr(b, "transfer") else b.transfer_credits
            merge = b.merge_accounts if hasattr(b, "merge_accounts") else b.merge_workspaces
            add(5, "a", 1)
            calls = [(add, (t, "a", 1)) for t in (4, -1, 9.0, True, "9")]
            calls += [(add, (9, "a", x)) for x in (0, -3, True, 1.5)]
            calls += [(getattr(b, names[0]), (9, x)) for x in ("", 7, None)]
            calls += [(send, (9, "a", "b", 0)), (send, (9, "a", "", 1)), (merge, (9, "", "a"))]
            if hasattr(b, "get_balance"):
                calls += [(b.get_balance, args) for args in ((9, "a", 10), (9, "a", -1), (4, "a", 4))]
            for call, args in calls:
                with self.subTest(bank=make.__name__, args=args), self.assertRaises(ValueError):
                    call(*args)
            self.assertEqual(add(5, "a", 1), 12)  # the clock is still at 5

    def test_version_specific_arguments(self):
        b, p = funded(Bank(), a=10), funded(ActivityBank(), a=10)
        w, c = funded(ScheduledWorkspaces(), a=10, b=0), funded(CashbackWorkspaces(), a=10)
        calls = [
            (b.top_spenders, (1, -1)), (b.schedule_payment, (1, "a", 0, 1)),
            (b.schedule_payment, (1, "a", 1, -1)), (b.cancel_payment, (1, "a", "")),
            (b.get_payment_status, (1, "a", "")), (p.top_activity, (1, -1)), (p.pay, (1, "a", 0)),
            (p.accept_transfer, (1, "a", "")), (w.top_workspaces, (1, -1)),
            (w.schedule_transfer, (1, "a", "b", 1, 1)), (w.schedule_transfer, (1, "a", "b", 0, 2)),
            (w.cancel_transfer, (1, "a", "")), (w.balance_history, (1, "")),
            (c.spend, (1, "a", 0)), (c.get_cashback_status, (1, "a", "")),
            (ActivityBank, (0,)), (CashbackWorkspaces, (101,)), (CashbackWorkspaces, (-1,)),
            (CashbackWorkspaces, (2, 0)),
        ]
        for call, args in calls:
            with self.subTest(call=getattr(call, "__name__", call), args=args), \
                    self.assertRaises(ValueError):
                call(*args)
        self.assertEqual(b.schedule_payment(0, "a", 1, 1), "payment1")
        self.assertEqual(w.schedule_transfer(0, "a", "b", 1, 1), "transfer1")


class RandomizedTests(unittest.TestCase):
    NAMES = ["a", "b", "c", "d10", "d2"]

    def compare(self, real, naive, rng, table):
        """Run random calls on both. `table` maps (method, brute force method) to an argument maker."""
        t = 0
        pairs = list(table.items())
        for _ in range(70):
            t += rng.choice([0, 0, 1, 1, 2, 5])
            (method, slow), make = rng.choice(pairs)
            args = make(t)
            want = getattr(naive, slow)(t, *args)
            self.assertEqual(getattr(real, method)(t, *args), want, (method, t, args))
        return t

    def table(self, rng, naive, names, extra):
        """Argument makers for the shared methods, followed by the extra ones."""
        def who():
            return rng.choice(self.NAMES)

        def amount():
            return rng.randint(1, 12)

        def event():
            return f"{naive.word}{rng.randint(1, max(1, len(naive.events)))}"

        create, add, send, top, merge = names
        table = {
            (create, "create"): lambda t: (who(),), (add, "add"): lambda t: (who(), amount()),
            (send, "transfer"): lambda t: (who(), who(), amount()),
            (top, "top"): lambda t: (rng.randint(0, 6),), (merge, "merge"): lambda t: (who(), who()),
        }
        table.update(extra(who, amount, event))
        return table

    def check_past(self, real, naive, t):
        for name in self.NAMES:
            for past in range(t + 1):
                self.assertEqual(real.get_balance(t, name, past), naive.past(t, name, past))

    BANK = ("create_account", "deposit", "transfer")
    SPACE = ("create_workspace", "add_credits", "transfer_credits", "top_workspaces", "merge_workspaces")

    def test_bank_against_brute_force(self):
        rng = random.Random(1)
        for _ in range(200):
            real, naive = Bank(), Naive("bank")
            table = self.table(rng, naive, self.BANK + ("top_spenders", "merge_accounts"),
                               lambda who, amount, event: {
                ("schedule_payment", "schedule"): lambda t: (who(), amount(), rng.randint(0, 8)),
                ("cancel_payment", "cancel"): lambda t: (who(), event()),
                ("get_payment_status", "status"): lambda t: (who(), event()),
                ("get_balance", "past"): lambda t: (who(), rng.randint(0, t))})
            self.check_past(real, naive, self.compare(real, naive, rng, table))

    def test_activity_bank_against_brute_force(self):
        rng = random.Random(2)
        for _ in range(200):
            window = rng.randint(1, 9)
            real, naive = ActivityBank(window), Naive("activity", delay=window)
            table = self.table(rng, naive, self.BANK + ("top_activity", "merge_accounts"),
                               lambda who, amount, event: {
                ("pay", "pay"): lambda t: (who(), amount()),
                ("accept_transfer", "accept"): lambda t: (who(), event()),
                ("get_balance", "past"): lambda t: (who(), rng.randint(0, t))})
            self.check_past(real, naive, self.compare(real, naive, rng, table))

    def test_scheduled_workspaces_against_brute_force(self):
        rng = random.Random(3)
        for _ in range(200):
            real, naive = ScheduledWorkspaces(), Naive("workspaces")
            table = self.table(rng, naive, self.SPACE, lambda who, amount, event: {
                ("schedule_transfer", "plan"):
                    lambda t: (who(), who(), amount(), t + rng.randint(1, 8)),
                ("cancel_transfer", "cancel"): lambda t: (who(), event()),
                ("balance_history", "history"): lambda t: (who(),)})
            t = self.compare(real, naive, rng, table)
            for name in self.NAMES:
                self.assertEqual(real.balance_history(t + 9, name), naive.history(t + 9, name))

    def test_cashback_workspaces_against_brute_force(self):
        rng = random.Random(4)
        for _ in range(200):
            delay, percent = rng.randint(1, 9), rng.choice([0, 2, 30, 100])
            real = CashbackWorkspaces(percent, delay)
            naive = Naive("cashback", delay=delay, percent=percent)
            table = self.table(rng, naive, self.SPACE, lambda who, amount, event: {
                ("spend", "pay"): lambda t: (who(), amount()),
                ("get_cashback_status", "status"): lambda t: (who(), event()),
                ("get_balance", "past"): lambda t: (who(), rng.randint(0, t))})
            self.check_past(real, naive, self.compare(real, naive, rng, table))

    def test_many_events(self):
        b = funded(Bank(), a=20_000)
        for i in range(20_000):
            b.schedule_payment(1, "a", 1, 1 + i)
        for k in range(0, 20_001, 7):
            self.assertEqual(b.get_balance(30_000, "a", 1 + k), 20_000 - k)


if __name__ == "__main__":
    unittest.main()
