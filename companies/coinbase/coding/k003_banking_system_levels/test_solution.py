"""Tests for the four-level banking system. Run: practicebank test k003 --target solution"""
import random
import unittest

from solution import BankingSystem, run_operations, run_timed_operations

POLICIES = ("delete", "freeze", "redirect")


def make_bank(balances, old_ids="delete"):
    """Open a bank with the given starting balances."""
    bank = BankingSystem(old_ids)
    for user, amount in balances.items():
        bank.add_user(user)
        if amount:
            bank.deposit(user, amount)
    return bank


class NaiveBank:
    """A slow reference. It scans lists and rewrites every reference at each merge."""

    def __init__(self, old_ids):
        self.policy = old_ids
        self.now = 0
        self.users = {}  # name -> [balance, spent, list of (number, record)]
        self.alias = {}  # redirect: old name -> live name
        self.frozen = {}  # freeze: old name -> copied history
        self.payments = []  # [due, payer, payee, amount, status]
        self.count = 0

    def name(self, user):
        return self.alias.get(user, user)

    def add_user(self, user):
        if user in self.users or user in self.alias or user in self.frozen:
            return "FAIL"
        self.users[user] = [0, 0, []]
        return "SUCCESS"

    def deposit(self, user, amount):
        if self.name(user) not in self.users:
            return "FAIL"
        self.users[self.name(user)][0] += amount
        return "SUCCESS"

    def move(self, kind, a, b, amount):
        a, b = self.name(a), self.name(b)
        if a not in self.users or b not in self.users or a == b or self.users[a][0] < amount:
            return False
        self.users[a][0] -= amount
        self.users[a][1] += amount
        self.users[b][0] += amount
        self.count += 1
        for user in (a, b):
            self.users[user][2].append((self.count, (self.now, kind, a, b, amount)))
        return True

    def transfer(self, a, b, amount):
        return "SUCCESS" if self.move("TRANSFER", a, b, amount) else "FAIL"

    def get_balance(self, user):
        user = self.name(user)
        return self.users[user][0] if user in self.users else None

    def get_ranking(self, k=None):
        rows = sorted(((u, v[1]) for u, v in self.users.items()), key=lambda r: (-r[1], r[0]))
        return rows if k is None else rows[:k]

    def schedule_payment(self, a, b, amount, execute_at):
        a, b = self.name(a), self.name(b)
        if a not in self.users or b not in self.users or a == b:
            return None
        self.payments.append([execute_at, a, b, amount, "SCHEDULED"])
        result = f"payment{len(self.payments)}"
        self.tick(self.now)
        return result

    def lookup(self, payment_id):
        for number, payment in enumerate(self.payments, 1):
            if payment_id == f"payment{number}":
                return payment
        return None

    def cancel_payment(self, payment_id):
        payment = self.lookup(payment_id)
        if payment is None or payment[4] != "SCHEDULED":
            return "FAIL"
        payment[4] = "CANCELED"
        return "SUCCESS"

    def get_payment_status(self, payment_id):
        payment = self.lookup(payment_id)
        return payment and payment[4]

    def tick(self, time):
        done = []
        while True:
            due = [(p[0], i) for i, p in enumerate(self.payments)
                   if p[4] == "SCHEDULED" and p[0] <= time]
            if not due:
                self.now = time
                return done
            when, index = min(due)
            payment = self.payments[index]
            self.now = max(self.now, when)
            moved = self.move("PAYMENT", *payment[1:4])
            payment[4] = "EXECUTED" if moved else "FAILED"
            done.append((f"payment{index + 1}", payment[4]))

    def merge_users(self, id1, id2, new):
        a, b = self.name(id1), self.name(id2)
        if a not in self.users or b not in self.users or a == b:
            return "FAIL"
        used = new in self.users or new in self.alias or new in self.frozen
        if used and new not in (id1, id2):
            return "FAIL"
        first, second = self.users.pop(a), self.users.pop(b)
        history = sorted(set(first[2]) | set(second[2]))
        self.users[new] = [first[0] + second[0], first[1] + second[1], history]
        for payment in self.payments:
            for side in (1, 2):
                if payment[side] in (a, b):
                    payment[side] = new
        if self.policy == "redirect":
            for old, live in list(self.alias.items()):
                if live in (a, b):
                    self.alias[old] = new
            self.alias[a] = self.alias[b] = new
            self.alias.pop(new, None)
        if self.policy == "freeze":
            for old, data in ((a, first), (b, second)):
                if old != new:
                    self.frozen[old] = list(data[2])
        return "SUCCESS"

    def get_payment_history(self, user):
        user = self.name(user)
        if user in self.users:
            return [record for _, record in self.users[user][2]]
        if user in self.frozen:
            return [record for _, record in self.frozen[user]]
        return None


class TestSourceExamples(unittest.TestCase):
    def test_level_1(self):
        operations = [
            ("AddUser", "A"), ("Deposit", "A", 100), ("AddUser", "B"),
            ("Transfer", "A", "B", 30), ("GetBalance", "A"), ("GetBalance", "B"),
            ("Transfer", "A", "B", 100), ("GetBalance", "A"), ("GetBalance", "B"),
        ]
        self.assertEqual(run_operations(operations), [
            "SUCCESS", "SUCCESS", "SUCCESS", "SUCCESS", 70, 30, "FAIL", 70, 30])

    def test_level_4(self):
        bank = make_bank({"A": 10, "B": 0})
        bank.transfer("A", "B", 10)
        record = (0, "TRANSFER", "A", "B", 10)
        self.assertEqual(bank.get_payment_history("A"), [record])
        self.assertEqual(bank.get_payment_history("B"), [record])
        self.assertEqual(bank.merge_users("A", "B", "C"), "SUCCESS")
        self.assertEqual(bank.get_payment_history("C"), [record])


class TestOwnExamples(unittest.TestCase):
    def test_example_3_ranking(self):
        bank = make_bank({"bo": 50, "ana": 50, "cy": 0})
        bank.transfer("bo", "cy", 20)
        bank.transfer("ana", "cy", 20)
        self.assertEqual(bank.get_ranking(2), [("ana", 20), ("bo", 20)])
        self.assertEqual(bank.transfer("cy", "ana", 40), "SUCCESS")
        self.assertEqual(bank.get_ranking(1), [("cy", 40)])
        everyone = [("cy", 40), ("ana", 20), ("bo", 20)]
        self.assertEqual(bank.get_ranking(10), everyone)
        self.assertEqual(bank.get_ranking(), everyone)

    def test_example_4_payments(self):
        bank = make_bank({"A": 100, "B": 0, "C": 0})
        self.assertEqual(bank.schedule_payment("A", "B", 60, 10), "payment1")
        self.assertEqual(bank.schedule_payment("B", "C", 50, 10), "payment2")
        self.assertEqual(bank.schedule_payment("A", "C", 70, 5), "payment3")
        self.assertEqual(bank.schedule_payment("A", "C", 1, 20), "payment4")
        self.assertIsNone(bank.schedule_payment("A", "Z", 1, 20))
        self.assertEqual(bank.tick(4), [])
        self.assertEqual(bank.tick(12), [
            ("payment3", "EXECUTED"), ("payment1", "FAILED"), ("payment2", "FAILED")])
        self.assertEqual(bank.cancel_payment("payment3"), "FAIL")
        self.assertEqual(bank.cancel_payment("payment4"), "SUCCESS")
        self.assertEqual(bank.cancel_payment("payment4"), "FAIL")
        self.assertEqual(bank.tick(20), [])
        self.assertEqual(bank.get_payment_history("A"), [(5, "PAYMENT", "A", "C", 70)])
        self.assertEqual(bank.get_ranking(1), [("A", 70)])

    def test_example_5_merge_with_waiting_payment(self):
        bank = make_bank({"A": 40, "B": 5, "D": 0})
        bank.transfer("A", "D", 10)
        bank.schedule_payment("B", "D", 30, 8)
        self.assertEqual(bank.merge_users("A", "B", "C"), "SUCCESS")
        self.assertEqual(bank.get_balance("C"), 35)
        self.assertIsNone(bank.get_balance("A"))
        self.assertEqual(bank.tick(8), [("payment1", "EXECUTED")])
        self.assertEqual(bank.get_balance("C"), 5)
        self.assertEqual(bank.get_ranking(), [("C", 40), ("D", 0)])
        self.assertEqual(bank.get_payment_history("C"), [
            (0, "TRANSFER", "A", "D", 10), (8, "PAYMENT", "C", "D", 30)])

    def test_example_6_timed_stream(self):
        self.assertEqual(run_timed_operations([
            (1, "AddUser", "A"), (1, "AddUser", "B"), (2, "Deposit", "A", 50),
            (3, "SchedulePayment", "A", "B", 20, 6), (5, "GetBalance", "B"),
            (6, "CancelPayment", "payment1"), (6, "GetBalance", "B"),
        ]), ["SUCCESS", "SUCCESS", "SUCCESS", "payment1", 0, "FAIL", 20])


class TestLevels1And2(unittest.TestCase):
    def test_failures_change_nothing(self):
        bank = make_bank({"A": 10, "B": 0})
        self.assertEqual(bank.add_user("A"), "FAIL")
        self.assertEqual(bank.deposit("Z", 5), "FAIL")
        for source, target, amount in (("A", "Z", 1), ("Z", "A", 1), ("A", "A", 1), ("A", "B", 11)):
            self.assertEqual(bank.transfer(source, target, amount), "FAIL")
        self.assertEqual((bank.get_balance("A"), bank.get_balance("B")), (10, 0))
        self.assertIsNone(bank.get_balance("Z"))
        self.assertIsNone(bank.get_payment_history("Z"))
        self.assertEqual(bank.get_payment_history("A"), [])
        self.assertEqual(bank.get_ranking(), [("A", 0), ("B", 0)])

    def test_whole_balance_can_move(self):
        bank = make_bank({"A": 10, "B": 0})
        self.assertEqual(bank.transfer("A", "B", 10), "SUCCESS")
        self.assertEqual((bank.get_balance("A"), bank.get_balance("B")), (0, 10))

    def test_ranking_limits_and_string_order(self):
        self.assertEqual(BankingSystem().get_ranking(3), [])
        bank = make_bank({"a2": 0, "a10": 0, "B": 0})
        self.assertEqual(bank.get_ranking(0), [])
        self.assertEqual(bank.get_ranking(3), [("B", 0), ("a10", 0), ("a2", 0)])

    def test_returned_lists_are_copies(self):
        bank = make_bank({"A": 5, "B": 0})
        bank.transfer("A", "B", 5)
        bank.get_ranking().clear()
        bank.get_payment_history("A").clear()
        self.assertEqual(len(bank.get_ranking()), 2)
        self.assertEqual(len(bank.get_payment_history("A")), 1)


class TestLevel3(unittest.TestCase):
    def test_due_boundary(self):
        bank = make_bank({"A": 10, "B": 0})
        bank.schedule_payment("A", "B", 10, 5)
        self.assertEqual(bank.tick(4), [])
        self.assertEqual(bank.get_payment_status("payment1"), "SCHEDULED")
        self.assertEqual(bank.tick(5), [("payment1", "EXECUTED")])
        self.assertEqual(bank.tick(5), [])

    def test_equal_times_run_in_creation_order_past_nine(self):
        bank = make_bank({"A": 100, "B": 0})
        for _ in range(12):
            bank.schedule_payment("A", "B", 1, 7)
        self.assertEqual([p for p, _ in bank.tick(7)], [f"payment{i}" for i in range(1, 13)])

    def test_money_received_can_be_spent_at_the_same_time(self):
        bank = make_bank({"A": 10, "B": 0, "C": 0})
        bank.schedule_payment("A", "B", 10, 3)
        bank.schedule_payment("B", "C", 10, 3)
        bank.tick(3)
        self.assertEqual(bank.get_balance("C"), 10)

    def test_time_already_reached_runs_at_once(self):
        bank = make_bank({"A": 10, "B": 0})
        bank.tick(9)
        self.assertEqual(bank.schedule_payment("A", "B", 4, 9), "payment1")
        self.assertEqual(bank.schedule_payment("A", "B", 3, 2), "payment2")
        self.assertEqual(bank.schedule_payment("A", "B", 4, 9), "payment3")
        self.assertEqual([bank.get_payment_status(f"payment{i}") for i in (1, 2, 3)],
                         ["EXECUTED", "EXECUTED", "FAILED"])
        self.assertEqual([r.time for r in bank.get_payment_history("B")], [9, 9])
        self.assertEqual(bank.cancel_payment("payment1"), "FAIL")

    def test_failed_payment_is_final_and_not_logged(self):
        bank = make_bank({"A": 1, "B": 0})
        bank.schedule_payment("A", "B", 2, 3)
        self.assertEqual(bank.tick(3), [("payment1", "FAILED")])
        bank.deposit("A", 10)
        self.assertEqual(bank.tick(9), [])
        self.assertEqual(bank.cancel_payment("payment1"), "FAIL")
        self.assertEqual(bank.get_payment_history("A"), [])
        self.assertEqual(bank.get_ranking(1), [("A", 0)])

    def test_refused_schedule_uses_no_number(self):
        bank = make_bank({"A": 1, "B": 0})
        self.assertIsNone(bank.schedule_payment("A", "A", 1, 3))
        self.assertIsNone(bank.schedule_payment("Z", "A", 1, 3))
        self.assertEqual(bank.schedule_payment("A", "B", 1, 3), "payment1")
        self.assertEqual(bank.cancel_payment("payment2"), "FAIL")
        self.assertIsNone(bank.get_payment_status("payment2"))

    def test_record_after_a_late_tick_has_the_due_time(self):
        bank = make_bank({"A": 9, "B": 0})
        bank.schedule_payment("A", "B", 1, 5)
        bank.tick(50)
        bank.transfer("A", "B", 2)
        self.assertEqual([r.time for r in bank.get_payment_history("A")], [5, 50])


class TestLevel4(unittest.TestCase):
    def test_refusals(self):
        for policy in POLICIES:
            bank = make_bank({"A": 1, "B": 2, "D": 0}, policy)
            for arguments in (("A", "A", "C"), ("A", "Z", "C"), ("Z", "A", "C"), ("A", "B", "D")):
                self.assertEqual(bank.merge_users(*arguments), "FAIL")
            self.assertEqual(bank.get_ranking(), [("A", 0), ("B", 0), ("D", 0)])

    def test_keep_one_of_the_two_ids(self):
        for policy in POLICIES:
            for kept, other in (("A", "B"), ("B", "A")):
                bank = make_bank({"A": 1, "B": 2}, policy)
                bank.transfer("A", "B", 1)
                self.assertEqual(bank.merge_users("A", "B", kept), "SUCCESS")
                self.assertEqual(bank.get_balance(kept), 3)
                self.assertEqual(bank.get_ranking(), [(kept, 1)])
                self.assertEqual(len(bank.get_payment_history(kept)), 1)
                self.assertEqual(bank.get_balance(other), 3 if policy == "redirect" else None)

    def test_delete_lets_the_old_id_start_again(self):
        bank = make_bank({"A": 5, "B": 5, "D": 0})
        bank.schedule_payment("A", "D", 7, 4)
        bank.merge_users("A", "B", "C")
        self.assertEqual(bank.deposit("A", 1), "FAIL")
        self.assertIsNone(bank.get_payment_history("A"))
        self.assertEqual(bank.add_user("A"), "SUCCESS")
        bank.deposit("A", 100)
        bank.tick(4)
        self.assertEqual((bank.get_balance("A"), bank.get_balance("C")), (100, 3))
        self.assertEqual(bank.get_payment_history("A"), [])

    def test_freeze(self):
        bank = make_bank({"A": 5, "B": 5, "D": 0}, "freeze")
        bank.transfer("A", "D", 1)
        bank.merge_users("A", "B", "C")
        bank.transfer("C", "D", 2)
        self.assertEqual(bank.add_user("A"), "FAIL")
        self.assertEqual(bank.transfer("A", "D", 1), "FAIL")
        self.assertIsNone(bank.get_balance("A"))
        self.assertEqual(len(bank.get_payment_history("A")), 1)
        self.assertEqual(bank.get_payment_history("B"), [])
        self.assertEqual(len(bank.get_payment_history("C")), 2)
        self.assertEqual(bank.merge_users("C", "D", "A"), "FAIL")

    def test_redirect(self):
        bank = make_bank({"A": 5, "B": 5, "D": 5}, "redirect")
        bank.merge_users("A", "B", "C")
        bank.merge_users("A", "D", "E")
        self.assertEqual(bank.add_user("A"), "FAIL")
        self.assertEqual([bank.get_balance(u) for u in "ABCDE"], [15] * 5)
        self.assertEqual(bank.transfer("A", "D", 1), "FAIL")
        self.assertEqual(bank.merge_users("A", "B", "F"), "FAIL")
        bank.add_user("G")
        bank.transfer("B", "G", 4)
        self.assertEqual(bank.get_payment_history("A"), [(0, "TRANSFER", "E", "G", 4)])
        self.assertEqual(bank.merge_users("A", "G", "A"), "SUCCESS")
        self.assertEqual(bank.get_ranking(), [("A", 4)])
        self.assertEqual(bank.get_balance("E"), 15)

    def test_frozen_history_when_an_id_is_kept_and_then_merged_again(self):
        bank = make_bank({"A": 5, "B": 5, "D": 5}, "freeze")
        bank.transfer("A", "D", 1)
        self.assertEqual(bank.merge_users("A", "B", "A"), "SUCCESS")
        bank.transfer("A", "D", 2)
        self.assertEqual(bank.merge_users("A", "D", "E"), "SUCCESS")
        bank.add_user("F")
        bank.transfer("E", "F", 3)
        self.assertEqual([r.amount for r in bank.get_payment_history("A")], [1, 2])
        self.assertEqual(bank.get_payment_history("B"), [])
        self.assertEqual([r.amount for r in bank.get_payment_history("E")], [1, 2, 3])
        self.assertEqual(bank.merge_users("E", "F", "A"), "FAIL")

    def test_payment_follows_a_payee_through_two_merges(self):
        for policy in POLICIES:
            bank = make_bank({"A": 9, "B": 0, "C": 0, "D": 0}, policy)
            bank.schedule_payment("A", "B", 9, 4)
            bank.merge_users("B", "C", "B")
            bank.merge_users("D", "B", "X")
            self.assertEqual(bank.tick(4), [("payment1", "EXECUTED")])
            self.assertEqual(bank.get_balance("X"), 9)
            self.assertEqual(bank.get_payment_history("X"), [(4, "PAYMENT", "A", "X", 9)])

    def test_waiting_payment_between_the_merged_users_fails(self):
        for policy in POLICIES:
            bank = make_bank({"A": 5, "B": 5}, policy)
            bank.schedule_payment("A", "B", 1, 3)
            bank.merge_users("A", "B", "C")
            self.assertEqual(bank.tick(3), [("payment1", "FAILED")])
            self.assertEqual(bank.get_balance("C"), 10)
            self.assertEqual(bank.get_ranking(), [("C", 0)])

    def test_long_chain_of_merges(self):
        for policy in POLICIES:
            bank = make_bank({"u0": 10_000, "shop": 0}, policy)
            bank.schedule_payment("u0", "shop", 7, 1)
            for i in range(1, 5_001):
                bank.add_user(f"x{i}")
                if i % 1000 == 0:
                    bank.transfer(f"u{i - 1}", "shop", 1)
                bank.merge_users(f"u{i - 1}", f"x{i}", f"u{i}")
            bank.tick(1)
            self.assertEqual(bank.get_balance("u5000"), 9_988)
            self.assertEqual(len(bank.get_payment_history("u5000")), 6)


class TestValidationAndScale(unittest.TestCase):
    def test_bad_arguments(self):
        bank = make_bank({"A": 5, "B": 5})
        bank.tick(3)
        bad_calls = [
            lambda: bank.add_user(""), lambda: bank.add_user(7),
            lambda: bank.deposit("A", 0), lambda: bank.deposit("A", -1),
            lambda: bank.deposit("A", True), lambda: bank.deposit("A", 1.5),
            lambda: bank.transfer("A", "B", 0), lambda: bank.transfer("A", None, 1),
            lambda: bank.get_ranking(-1), lambda: bank.get_ranking("1"),
            lambda: bank.schedule_payment("A", "B", 0, 5),
            lambda: bank.schedule_payment("A", "B", 1, -1),
            lambda: bank.cancel_payment(1), lambda: bank.tick(2), lambda: bank.tick("4"),
            lambda: bank.merge_users("A", "B", ""), lambda: BankingSystem("archive"),
            lambda: run_operations([("Withdraw", "A", 1)]),
        ]
        for number, call in enumerate(bad_calls):
            with self.subTest(number=number), self.assertRaises(ValueError):
                call()
        self.assertEqual((bank.get_balance("A"), bank.get_balance("B")), (5, 5))
        self.assertEqual(bank.schedule_payment("A", "B", 1, 9), "payment1")

    def test_hundred_thousand_operations(self):
        rng = random.Random(5)
        bank = make_bank({f"u{i}": 1000 for i in range(10_000)})
        for step in range(20_000):
            a, b = rng.sample(range(10_000), 2)
            bank.transfer(f"u{a}", f"u{b}", rng.randint(1, 50))
            bank.schedule_payment(f"u{b}", f"u{a}", rng.randint(1, 50), step + rng.randint(1, 500))
            bank.tick(step)
            self.assertEqual(len(bank.get_ranking(5)), 5)
        self.assertEqual(sum(bank.get_balance(f"u{i}") for i in range(10_000)), 10_000_000)


class TestAgainstNaive(unittest.TestCase):
    def test_random_streams(self):
        rng = random.Random(20260304)
        names = ["A", "B", "C", "D", "E", "a", "b10", "b9"]
        for trial in range(450):
            policy = POLICIES[trial % 3]
            fast, slow = BankingSystem(policy), NaiveBank(policy)
            now = 0
            for _ in range(60):
                a, b, c = (rng.choice(names) for _ in range(3))
                amount = rng.randint(1, 12)
                kind = rng.choice(
                    ["add_user"] * 3 + ["deposit"] * 3 + ["transfer"] * 4
                    + ["schedule_payment"] * 4 + ["cancel_payment", "tick", "tick", "merge_users"])
                arguments = {
                    "add_user": (a,), "deposit": (a, amount * 2), "transfer": (a, b, amount),
                    "schedule_payment": (a, b, amount, max(0, now + rng.randint(-2, 6))),
                    "cancel_payment": (f"payment{rng.randint(1, 12)}",),
                    "tick": (now + rng.randint(0, 3),),
                    "merge_users": (a, b, c),
                }[kind]
                if kind == "tick":
                    now = arguments[0]
                self.assertEqual(getattr(fast, kind)(*arguments),
                                 getattr(slow, kind)(*arguments), (policy, kind, arguments))
                k = rng.randint(0, 9)
                self.assertEqual(fast.get_ranking(k), slow.get_ranking(k))
                self.assertEqual(fast.get_ranking(), slow.get_ranking())
                for name in names:
                    self.assertEqual(fast.get_balance(name), slow.get_balance(name))
                    self.assertEqual(fast.get_payment_history(name), slow.get_payment_history(name))
                for i in range(1, 13):
                    self.assertEqual(fast.get_payment_status(f"payment{i}"),
                                     slow.get_payment_status(f"payment{i}"))


if __name__ == "__main__":
    unittest.main()
