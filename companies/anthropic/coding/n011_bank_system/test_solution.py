"""Tests for n011. They import only from the module `solution`."""
import random
import unittest

from solution import (ACCEPTED, CASHBACK_RECEIVED, DAY_MS, EXPIRED, IN_PROGRESS, PENDING,
                      CashbackBank, HeldTransferBank)

DAY = 86_400_000


class NaiveHeld:
    """Brute force: every fact is recomputed from one global list of entries [owner, time, kind, change]."""

    def __init__(self, hold, reclaim):
        self.hold, self.reclaim = hold, reclaim
        self.open, self.entries, self.moves = set(), [], []  # move: [source, target, amount, made, status]

    def settle(self, now):
        for m in self.moves:
            if m[4] == "PENDING" and self.hold is not None and now - m[3] >= self.hold:
                m[4] = "EXPIRED"
                self.entries.append([m[0], m[3] + self.hold, "release", m[2]])

    def money(self, a):
        return sum(e[3] for e in self.entries if e[0] == a)

    def create_account(self, t, a):
        self.settle(t)
        if a in self.open:
            return False
        self.open.add(a)
        return True

    def deposit(self, t, a, x):
        self.settle(t)
        if a not in self.open:
            return None
        if self.reclaim:
            for m in self.moves:
                if m[4] == "PENDING" and m[0] == a:
                    m[4] = "EXPIRED"
                    self.entries.append([a, t, "release", m[2]])
        self.entries.append([a, t, "deposit", x])
        return self.money(a)

    def withdraw(self, t, a, x):
        self.settle(t)
        if a not in self.open or self.money(a) < x:
            return None
        self.entries.append([a, t, "withdraw", -x])
        return self.money(a)

    def allowed(self, a, b, x):
        return a in self.open and b in self.open and a != b and self.money(a) >= x

    def transfer_now(self, t, a, b, x):
        self.settle(t)
        if not self.allowed(a, b, x):
            return None
        self.entries += [[a, t, "send", -x], [b, t, "receive", x]]
        return self.money(a)

    def transfer(self, t, a, b, x):
        self.settle(t)
        if not self.allowed(a, b, x):
            return None
        self.entries.append([a, t, "hold", -x])
        self.moves.append([a, b, x, t, "PENDING"])
        return "transfer" + str(len(self.moves))

    def find(self, transfer_id):
        for number, m in enumerate(self.moves, 1):
            if transfer_id == "transfer" + str(number):
                return m
        return None

    def transfer_accept(self, t, transfer_id):
        self.settle(t)
        m = self.find(transfer_id)
        if m is None or m[4] != "PENDING":
            return False
        m[4] = "ACCEPTED"
        self.entries.append([m[1], t, "receive", m[2]])
        return True

    def get_transfer_status(self, t, transfer_id):
        self.settle(t)
        m = self.find(transfer_id)
        return None if m is None else m[4]

    def get_balances(self, t, a):
        self.settle(t)
        if a not in self.open:
            return None
        return self.money(a), sum(m[2] for m in self.moves if m[0] == a and m[4] == "PENDING")

    def get_history(self, t, a):
        self.settle(t)
        return [tuple(e[1:]) for e in self.entries if e[0] == a] if a in self.open else None

    def merge_account(self, t, a, b):
        self.settle(t)
        if a == b or a not in self.open or b not in self.open:
            return False
        self.open.discard(a)
        for e in self.entries:
            e[0] = b if e[0] == a else e[0]
        for m in self.moves:
            m[:2] = [b if who == a else who for who in m[:2]]
        return True


class NaiveCashback:
    """Brute force: every change is one row [owner, time, amount], and a merge rewrites the owners."""

    def __init__(self, percent, delay):
        self.percent, self.delay = percent, delay
        self.born, self.rows, self.spent, self.payments = {}, [], {}, []

    def settle(self, now):
        for p in self.payments:
            if not p[3] and now - p[2] >= self.delay:
                p[3] = True
                self.rows.append([p[0], p[2] + self.delay, p[1] * self.percent // 100])

    def money(self, a, at):
        return sum(r[2] for r in self.rows if r[0] == a and r[1] <= at)

    def create_account(self, t, a):
        self.settle(t)
        if a in self.born:
            return False
        self.born[a], self.spent[a] = t, 0
        return True

    def deposit(self, t, a, x):
        self.settle(t)
        if a not in self.born:
            return None
        self.rows.append([a, t, x])
        return self.money(a, t)

    def transfer(self, t, a, b, x):
        self.settle(t)
        if a not in self.born or b not in self.born or a == b or self.money(a, t) < x:
            return None
        self.rows += [[a, t, -x], [b, t, x]]
        self.spent[a] += x
        return self.money(a, t)

    def pay(self, t, a, x):
        self.settle(t)
        if a not in self.born or self.money(a, t) < x:
            return None
        self.rows.append([a, t, -x])
        self.spent[a] += x
        self.payments.append([a, x, t, False])
        return "payment" + str(len(self.payments))

    def top_spenders(self, t, n):
        self.settle(t)
        rows = sorted((-s, a) for a, s in self.spent.items())
        return ["%s(%d)" % (a, -s) for s, a in rows][:n]

    def get_payment_status(self, t, a, payment):
        self.settle(t)
        for number, p in enumerate(self.payments, 1):
            if payment == "payment" + str(number) and p[0] == a and a in self.born:
                return "CASHBACK_RECEIVED" if p[3] else "IN_PROGRESS"
        return None

    def merge_accounts(self, t, a, b):
        self.settle(t)
        if a == b or a not in self.born or b not in self.born:
            return False
        self.born[a] = min(self.born[a], self.born.pop(b))
        self.spent[a] += self.spent.pop(b)
        for table in (self.rows, self.payments):
            for row in table:
                row[0] = a if row[0] == b else row[0]
        return True

    def get_balance(self, t, a, at):
        self.settle(t)
        return self.money(a, at) if a in self.born and self.born[a] <= at else None


class Base(unittest.TestCase):
    def play(self, bank, script):
        for step, (name, args, expected) in enumerate(script, 1):
            with self.subTest(step=step, call=name, args=args):
                self.assertEqual(getattr(bank, name)(*args), expected)


class HeldExamples(Base):
    def test_example_1_hold_accept_and_expire(self):
        self.play(HeldTransferBank(hold_time=10), [
            ("create_account", (1, "ana"), True),
            ("create_account", (2, "ana"), False),
            ("create_account", (3, "bo"), True),
            ("deposit", (4, "ana", 100), 100),
            ("withdraw", (5, "ana", 20), 80),
            ("withdraw", (6, "bo", 1), None),
            ("transfer_now", (7, "ana", "bo", 10), 70),
            ("transfer", (8, "ana", "bo", 50), "transfer1"),
            ("get_balances", (9, "ana"), (20, 50)),
            ("get_balances", (10, "bo"), (10, 0)),
            ("withdraw", (11, "ana", 21), None),
            ("transfer_accept", (12, "transfer1"), True),
            ("transfer_accept", (13, "transfer1"), False),
            ("get_balances", (14, "bo"), (60, 0)),
            ("transfer", (15, "ana", "bo", 20), "transfer2"),
            ("get_balances", (24, "ana"), (0, 20)),
            ("deposit", (25, "ana", 5), 25),
            ("transfer_accept", (26, "transfer2"), False),
            ("get_transfer_status", (27, "transfer2"), "EXPIRED"),
            ("get_history", (28, "ana"), [(4, "deposit", 100), (5, "withdraw", -20), (7, "send", -10),
                                          (8, "hold", -50), (15, "hold", -20), (25, "release", 20),
                                          (25, "deposit", 5)]),
        ])

    def test_example_2_merge_and_recreate(self):
        self.play(HeldTransferBank(hold_time=100), [
            ("create_account", (1, "ana"), True),
            ("create_account", (2, "bo"), True),
            ("create_account", (3, "cy"), True),
            ("deposit", (4, "ana", 100), 100),
            ("deposit", (5, "bo", 40), 40),
            ("transfer", (6, "ana", "cy", 30), "transfer1"),
            ("transfer", (7, "cy", "ana", 1), None),
            ("transfer", (8, "bo", "ana", 15), "transfer2"),
            ("merge_account", (9, "ana", "bo"), True),
            ("get_balances", (10, "ana"), None),
            ("get_balances", (11, "bo"), (95, 45)),
            ("create_account", (12, "ana"), True),
            ("get_history", (13, "ana"), []),
            ("transfer_accept", (14, "transfer2"), True),
            ("get_balances", (15, "bo"), (110, 30)),
            ("get_balances", (106, "bo"), (140, 0)),
            ("get_balances", (107, "ana"), (0, 0)),
            ("get_history", (108, "bo"), [(4, "deposit", 100), (5, "deposit", 40), (6, "hold", -30),
                                          (8, "hold", -15), (14, "receive", 15), (106, "release", 30)]),
        ])


class HeldEdges(Base):
    def pair(self, **options):
        bank = HeldTransferBank(**options)
        bank.create_account(0, "a")
        bank.create_account(1, "b")
        bank.deposit(2, "a", 100)
        return bank

    def test_constants(self):
        self.assertEqual((DAY_MS, PENDING, ACCEPTED, EXPIRED, IN_PROGRESS, CASHBACK_RECEIVED),
                         (DAY, "PENDING", "ACCEPTED", "EXPIRED", "IN_PROGRESS", "CASHBACK_RECEIVED"))

    def test_deadline_with_the_default_hold(self):
        bank = self.pair()
        bank.transfer(3, "a", "b", 10)
        bank.transfer(4, "a", "b", 20)
        self.assertEqual(bank.get_transfer_status(DAY + 2, "transfer1"), "PENDING")
        self.assertFalse(bank.transfer_accept(DAY + 3, "transfer1"))
        bank = self.pair()
        bank.transfer(3, "a", "b", 10)
        self.assertTrue(bank.transfer_accept(DAY + 2, "transfer1"))
        self.assertEqual(bank.get_balances(2 * DAY, "a"), (90, 0))  # an accepted hold is not released
        self.assertEqual(bank.get_transfer_status(2 * DAY + 1, "transfer1"), "ACCEPTED")

    def test_no_expiry(self):
        bank = self.pair(hold_time=None)
        bank.transfer(3, "a", "b", 10)
        self.assertTrue(bank.transfer_accept(10 ** 15, "transfer1"))

    def test_expired_money_can_be_spent_at_once(self):
        bank = self.pair(hold_time=10)
        bank.transfer(3, "a", "b", 100)
        self.assertIsNone(bank.withdraw(12, "a", 1))
        self.assertEqual(bank.withdraw(13, "a", 100), 0)

    def test_deposit_leaves_a_live_hold_alone_by_default(self):
        bank = self.pair()
        bank.transfer(3, "a", "b", 40)
        self.assertEqual(bank.deposit(4, "a", 1), 61)
        self.assertTrue(bank.transfer_accept(5, "transfer1"))

    def test_deposit_reclaims_option(self):
        bank = self.pair(deposit_reclaims=True)
        bank.transfer(3, "a", "b", 40)
        bank.transfer(4, "a", "b", 10)
        self.assertEqual(bank.deposit(5, "b", 1), 1)  # a deposit to the receiver reclaims nothing
        self.assertEqual(bank.get_balances(6, "a"), (50, 50))
        self.assertEqual(bank.deposit(7, "a", 1), 101)
        self.assertFalse(bank.transfer_accept(8, "transfer1"))
        self.assertEqual(bank.get_transfer_status(9, "transfer2"), "EXPIRED")
        self.assertEqual(bank.get_history(10, "a")[-3:],
                         [(7, "release", 40), (7, "release", 10), (7, "deposit", 1)])
        self.assertEqual(bank.get_balances(2 * DAY, "a"), (101, 0))  # not released a second time

    def test_deposit_reclaims_after_a_merge(self):
        bank = self.pair(deposit_reclaims=True)
        bank.create_account(3, "c")
        bank.transfer(4, "a", "c", 40)
        bank.merge_account(5, "a", "b")
        bank.create_account(6, "a")
        self.assertEqual(bank.deposit(7, "a", 1), 1)
        self.assertEqual(bank.get_transfer_status(8, "transfer1"), "PENDING")
        self.assertEqual(bank.deposit(9, "b", 1), 101)

    def test_refusals(self):
        bank = self.pair()
        for step, args in enumerate([("a", "a", 1), ("a", "x", 1), ("x", "a", 1), ("a", "b", 101)]):
            self.assertIsNone(bank.transfer(10 + 2 * step, *args))
            self.assertIsNone(bank.transfer_now(11 + 2 * step, *args))
        self.assertEqual(bank.transfer(30, "a", "b", 100), "transfer1")
        for step, tid in enumerate(["transfer0", "transfer2", "transfer-1", "transfer01", "1"]):
            self.assertFalse(bank.transfer_accept(31 + 2 * step, tid))
            self.assertIsNone(bank.get_transfer_status(32 + 2 * step, tid))
        self.assertIsNone(bank.deposit(50, "x", 1))
        self.assertIsNone(bank.withdraw(51, "x", 1))
        self.assertIsNone(bank.get_history(52, "x"))
        for step, ids in enumerate([("a", "a"), ("a", "x"), ("x", "a")]):
            self.assertIs(bank.merge_account(53 + step, *ids), False)

    def test_transfer_between_the_two_merged_accounts(self):
        for accept in (True, False):
            bank = self.pair(hold_time=10)
            bank.transfer(3, "a", "b", 40)
            bank.merge_account(4, "a", "b")
            self.assertEqual(bank.get_balances(5, "b"), (60, 40))
            if accept:
                self.assertTrue(bank.transfer_accept(6, "transfer1"))
            self.assertEqual(bank.get_balances(20, "b"), (100, 0))

    def test_incoming_transfer_follows_the_merge_and_not_the_id(self):
        bank = self.pair()
        bank.create_account(3, "c")
        bank.transfer(4, "a", "b", 40)
        bank.merge_account(5, "b", "c")
        bank.create_account(6, "b")
        self.assertTrue(bank.transfer_accept(7, "transfer1"))
        self.assertEqual(bank.get_balances(8, "b"), (0, 0))
        self.assertEqual(bank.get_balances(9, "c"), (40, 0))

    def test_merge_at_the_exact_expiry_time_releases_first(self):
        bank = self.pair(hold_time=10)
        bank.transfer(3, "a", "b", 40)
        self.assertTrue(bank.merge_account(13, "a", "b"))
        self.assertEqual(bank.get_transfer_status(14, "transfer1"), "EXPIRED")
        self.assertEqual(bank.get_balances(15, "b"), (100, 0))
        self.assertEqual(bank.get_history(16, "b"),
                         [(2, "deposit", 100), (3, "hold", -40), (13, "release", 40)])

    def test_late_release_after_two_merges_and_two_recreations(self):
        bank = self.pair(hold_time=50)
        bank.create_account(3, "c")
        bank.transfer(4, "a", "b", 40)
        bank.merge_account(5, "a", "c")
        bank.create_account(6, "a")
        bank.merge_account(7, "c", "a")  # the old "a" now lives in the new "a"
        bank.create_account(8, "c")
        self.assertEqual(bank.get_balances(9, "a"), (60, 40))
        self.assertEqual(bank.get_balances(54, "a"), (100, 0))
        self.assertEqual(bank.get_balances(55, "c"), (0, 0))

    def test_transfer_ids_match_as_exact_text(self):
        bank = self.pair()
        bank.transfer(3, "a", "b", 1)
        self.assertFalse(bank.transfer_accept(4, "transfer\u0661"))  # an Arabic-Indic digit one
        self.assertFalse(bank.transfer_accept(5, " transfer1"))
        self.assertTrue(bank.transfer_accept(6, "transfer1"))

    def test_returned_history_is_a_copy(self):
        bank = self.pair()
        bank.get_history(3, "a").clear()
        self.assertEqual(bank.get_history(4, "a"), [(2, "deposit", 100)])

    def test_long_chain_of_merges(self):
        bank, t = HeldTransferBank(), 0
        for i in range(3000):
            bank.create_account(i, f"u{i}")
        bank.deposit(3000, "u0", 7)
        bank.transfer(3001, "u0", "u1", 7)
        for i in range(1, 3000):
            t = 3001 + i
            self.assertTrue(bank.merge_account(t, f"u{i - 1}", f"u{i}"))
        self.assertTrue(bank.transfer_accept(t + 1, "transfer1"))
        self.assertEqual(bank.get_balances(t + 2, "u2999"), (7, 0))


class CashbackExamples(Base):
    def test_example_3_transfers_and_ranking(self):
        self.play(CashbackBank(), [
            ("create_account", (1, "ana"), True),
            ("create_account", (2, "ana"), False),
            ("create_account", (3, "bo"), True),
            ("deposit", (4, "ana", 1000), 1000),
            ("deposit", (5, "cy", 10), None),
            ("transfer", (6, "ana", "bo", 300), 700),
            ("transfer", (7, "ana", "ana", 5), None),
            ("transfer", (8, "bo", "ana", 301), None),
            ("top_spenders", (9, 5), ["ana(300)", "bo(0)"]),
            ("transfer", (10, "bo", "ana", 300), 0),
            ("top_spenders", (11, 2), ["ana(300)", "bo(300)"]),
            ("pay", (12, "ana", 100), "payment1"),
            ("pay", (13, "bo", 1), None),
            ("top_spenders", (14, 1), ["ana(400)"]),
        ])

    def test_example_4_cashback(self):
        self.play(CashbackBank(), [
            ("create_account", (1, "ana"), True),
            ("deposit", (2, "ana", 1000), 1000),
            ("pay", (10, "ana", 500), "payment1"),
            ("pay", (20, "ana", 49), "payment2"),
            ("get_payment_status", (86400009, "ana", "payment1"), "IN_PROGRESS"),
            ("get_payment_status", (86400010, "ana", "payment1"), "CASHBACK_RECEIVED"),
            ("deposit", (86400011, "ana", 1), 462),
            ("get_payment_status", (86400020, "ana", "payment2"), "CASHBACK_RECEIVED"),
            ("get_payment_status", (86400021, "ana", "payment3"), None),
            ("top_spenders", (86400022, 1), ["ana(549)"]),
            ("get_balance", (86400023, "ana", 86400009), 451),
            ("get_balance", (86400024, "ana", 86400010), 461),
        ])

    def test_example_5_merge_and_recreate(self):
        self.play(CashbackBank(), [
            ("create_account", (1, "ana"), True),
            ("create_account", (2, "bo"), True),
            ("deposit", (3, "ana", 100), 100),
            ("deposit", (4, "bo", 1000), 1000),
            ("pay", (5, "bo", 600), "payment1"),
            ("get_payment_status", (6, "ana", "payment1"), None),
            ("merge_accounts", (7, "ana", "bo"), True),
            ("get_payment_status", (8, "ana", "payment1"), "IN_PROGRESS"),
            ("get_payment_status", (9, "bo", "payment1"), None),
            ("get_balance", (10, "ana", 7), 500),
            ("get_balance", (11, "ana", 4), 1100),
            ("get_balance", (12, "ana", 0), None),
            ("get_balance", (13, "bo", 4), None),
            ("create_account", (14, "bo"), True),
            ("get_balance", (15, "bo", 4), None),
            ("get_balance", (16, "bo", 14), 0),
            ("top_spenders", (17, 5), ["ana(600)", "bo(0)"]),
            ("deposit", (86400005, "ana", 1), 513),
            ("deposit", (86400006, "bo", 1), 1),
        ])


class CashbackEdges(Base):
    def funded(self, amount=1000, **options):
        bank = CashbackBank(**options)
        bank.create_account(0, "ana")
        bank.deposit(1, "ana", amount)
        return bank

    def test_rounding_goes_down(self):
        for amount, back in [(1, 0), (49, 0), (50, 1), (99, 1), (100, 2), (149, 2), (150, 3),
                             (10 ** 20 + 50, 2 * 10 ** 18 + 1)]:
            with self.subTest(amount=amount):
                bank = self.funded(amount, cashback_delay=1)
                bank.pay(2, "ana", amount)
                self.assertEqual(bank.deposit(3, "ana", 1), back + 1)

    def test_cashback_due_now_can_fund_a_payment_or_a_transfer(self):
        for name, args, good in (("pay", ("ana", 2), "payment2"), ("transfer", ("ana", "bo", 2), 0)):
            bank = self.funded(100, cashback_delay=10)
            bank.create_account(2, "bo")
            bank.pay(5, "ana", 100)
            self.assertIsNone(getattr(bank, name)(14, *args))
            self.assertEqual(getattr(bank, name)(15, *args), good)

    def test_several_cashbacks_after_a_long_gap_keep_their_own_times(self):
        bank = self.funded(300, cashback_delay=10)
        for t in (2, 3, 4):
            bank.pay(t, "ana", 100)
        self.assertEqual([bank.get_balance(1000 + at, "ana", at) for at in range(11, 16)], [0, 2, 4, 6, 6])

    def test_cashback_and_call_at_the_same_moment(self):
        bank = self.funded(100, cashback_delay=10)
        bank.pay(5, "ana", 100)
        bank.deposit(15, "ana", 7)
        self.assertEqual(bank.get_balance(16, "ana", 15), 9)
        self.assertEqual(bank.get_balance(17, "ana", 14), 0)

    def test_time_at_edges(self):
        bank = CashbackBank()
        bank.create_account(5, "ana")
        self.assertIsNone(bank.get_balance(6, "ana", 4))
        self.assertEqual(bank.get_balance(7, "ana", 5), 0)
        self.assertEqual(bank.get_balance(8, "ana", 8), 0)
        self.assertIsNone(bank.get_balance(9, "bo", 5))
        with self.assertRaises(ValueError):
            bank.get_balance(10, "ana", 11)
        self.assertEqual(bank.deposit(10, "ana", 1), 1)  # the rejected call did not move the clock

    def test_ranking_edges(self):
        bank = CashbackBank()
        self.assertEqual(bank.top_spenders(0, 3), [])
        for t, who in enumerate(("a2", "a10", "Zed", "bo"), 1):
            bank.create_account(t, who)
        self.assertEqual(bank.top_spenders(5, 9), ["Zed(0)", "a10(0)", "a2(0)", "bo(0)"])
        self.assertEqual(bank.top_spenders(6, 0), [])

    def test_transfers_between_merged_accounts_stay_in_the_ranking(self):
        bank = self.funded(100)
        bank.create_account(2, "bo")
        bank.transfer(3, "ana", "bo", 60)
        bank.transfer(4, "bo", "ana", 25)
        bank.merge_accounts(5, "ana", "bo")
        self.assertEqual(bank.top_spenders(6, 3), ["ana(85)"])
        self.assertEqual([bank.get_balance(7 + at, "ana", at) for at in range(6)],
                         [0, 100, 100, 100, 100, 100])

    def test_merge_refusals_change_nothing(self):
        bank = self.funded(10)
        for t, pair in enumerate([("ana", "ana"), ("ana", "bo"), ("bo", "ana"), ("x", "y")], 2):
            self.assertIs(bank.merge_accounts(t, *pair), False)
        self.assertEqual(bank.deposit(9, "ana", 1), 11)

    def test_merge_at_the_due_time_credits_once(self):
        bank = self.funded(100, cashback_delay=10)
        bank.create_account(2, "bo")
        bank.pay(3, "ana", 100)
        self.assertTrue(bank.merge_accounts(13, "bo", "ana"))
        self.assertEqual(bank.get_payment_status(14, "bo", "payment1"), "CASHBACK_RECEIVED")
        self.assertEqual(bank.deposit(15, "bo", 1), 3)

    def test_older_account_merged_into_a_younger_one(self):
        bank = self.funded(10)
        bank.create_account(5, "bo")
        bank.merge_accounts(6, "bo", "ana")
        self.assertEqual([bank.get_balance(7 + at, "bo", at) for at in range(3)], [0, 10, 10])

    def test_accounts_can_merge_in_both_directions(self):
        bank = self.funded(100, cashback_delay=20)
        bank.create_account(2, "bo")
        bank.pay(3, "ana", 50)
        bank.merge_accounts(4, "bo", "ana")
        bank.create_account(5, "ana")
        bank.merge_accounts(6, "ana", "bo")
        bank.create_account(7, "bo")
        self.assertIsNone(bank.get_payment_status(8, "bo", "payment1"))
        self.assertEqual(bank.get_payment_status(9, "ana", "payment1"), "IN_PROGRESS")
        self.assertEqual(bank.deposit(23, "ana", 1), 52)
        self.assertEqual(bank.get_balance(24, "ana", 1), 100)

    def test_long_chain_of_merges(self):
        size = 1500
        bank = CashbackBank(cashback_delay=10_000)
        for i in range(size):
            bank.create_account(i, f"u{i}")
        bank.deposit(size, "u0", 100)
        bank.pay(size + 1, "u0", 100)
        for i in range(1, size):
            self.assertTrue(bank.merge_accounts(size + 1 + i, f"u{i}", f"u{i - 1}"))
        last = f"u{size - 1}"
        self.assertEqual(bank.get_payment_status(size + 10_000, last, "payment1"), "IN_PROGRESS")
        self.assertEqual(bank.deposit(size + 10_001, last, 1), 3)
        self.assertEqual(bank.get_balance(size + 10_002, last, size), 100)


class ValidationTests(Base):
    def check(self, make, calls):
        for name, args in calls:
            with self.subTest(call=name, args=args):
                bank = make()
                bank.create_account(0, "ana")
                bank.deposit(1, "ana", 10)
                with self.assertRaises(ValueError):
                    getattr(bank, name)(*args)
                self.assertEqual(bank.deposit(2, "ana", 1), 11)  # neither money nor clock moved

    def test_held_bank(self):
        self.check(HeldTransferBank, [
            ("create_account", (5, "")), ("create_account", (5, 7)), ("create_account", (1, "x")),
            ("create_account", (-1, "x")), ("create_account", (True, "x")), ("deposit", (5, "ana", 0)),
            ("deposit", (5, "ana", 1.0)), ("deposit", (0, "ana", 1)), ("withdraw", (5, "ana", -1)),
            ("withdraw", (5, None, 1)), ("transfer", (5, "ana", "", 1)), ("transfer", (5, "ana", "bo", 0)),
            ("transfer_now", (5, "", "ana", 1)), ("transfer_now", (5, "ana", "bo", -2)),
            ("transfer_accept", (5, 1)), ("get_transfer_status", (5, "")), ("get_balances", (5, "")),
            ("get_history", (5, None)), ("merge_account", (5, "ana", "")), ("merge_account", (5, "", "ana"))])

    def test_cashback_bank(self):
        self.check(CashbackBank, [
            ("create_account", (5, "")), ("create_account", (1.5, "x")), ("create_account", (1, "x")),
            ("deposit", (5, "ana", 0)), ("deposit", (5, "", 1)), ("transfer", (5, "ana", "bo", 0)),
            ("transfer", (5, "", "ana", 1)), ("transfer", (5, "ana", 3, 1)), ("pay", (5, "ana", True)),
            ("pay", (5, "ana", -3)), ("top_spenders", (5, -1)), ("top_spenders", (5, "2")),
            ("get_payment_status", (5, "ana", "")), ("get_payment_status", (5, "", "payment1")),
            ("merge_accounts", (5, "", "ana")), ("merge_accounts", (5, "ana", "")),
            ("get_balance", (5, "ana", -1)), ("get_balance", (5, "ana", 6)), ("get_balance", (1, "ana", 0)),
            ("get_balance", (5, "", 1))])

    def test_bad_options(self):
        for options in ({"cashback_percent": -1}, {"cashback_percent": 101}, {"cashback_percent": 2.0},
                        {"cashback_delay": 0}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                CashbackBank(**options)
        for hold in (0, -1, 1.5, True):
            with self.subTest(hold=hold), self.assertRaises(ValueError):
                HeldTransferBank(hold_time=hold)


class RandomTests(unittest.TestCase):
    NAMES = ["a", "b", "c", "d"]

    def duel(self, rng, fast, slow, steps, make_call):
        t, log = -1, []
        for _ in range(steps):
            t += rng.choice([1, 1, 1, 2, 5])
            name, args = make_call(t)
            log.append((name, args))
            self.assertEqual(getattr(fast, name)(*args), getattr(slow, name)(*args), log)

    def test_held_bank_against_brute_force(self):
        rng = random.Random(11)
        names = ["create_account", "deposit", "deposit", "withdraw", "transfer_now", "transfer", "transfer",
                 "transfer", "transfer_accept", "transfer_accept", "get_transfer_status", "get_balances",
                 "get_history", "merge_account"]
        for _ in range(300):
            options = rng.choice([None, 1, 6, 15, 30]), rng.random() < 0.4
            fast, slow = HeldTransferBank(*options), NaiveHeld(*options)

            def call(t):
                name = rng.choice(names) if t > 8 else rng.choice(["create_account", "deposit"])
                who, other, amount = rng.choice(self.NAMES), rng.choice(self.NAMES), rng.randint(1, 60)
                if name in ("transfer", "transfer_now"):
                    return name, (t, who, other, amount)
                if name in ("deposit", "withdraw"):
                    return name, (t, who, amount)
                if name in ("transfer_accept", "get_transfer_status"):
                    return name, (t, f"transfer{rng.randint(max(1, len(slow.moves) - 4), len(slow.moves) + 1)}")
                if name == "merge_account":
                    return name, (t, who, other)
                return name, (t, who)

            self.duel(rng, fast, slow, 80, call)

    def test_cashback_bank_against_brute_force(self):
        rng = random.Random(52)
        names = ["create_account", "deposit", "deposit", "transfer", "transfer", "pay", "pay", "pay",
                 "top_spenders", "get_payment_status", "get_payment_status", "merge_accounts",
                 "get_balance", "get_balance", "get_balance"]
        for _ in range(300):
            options = rng.choice([2, 7, 50]), rng.randint(1, 25)
            fast, slow = CashbackBank(*options), NaiveCashback(*options)

            def call(t):
                name = rng.choice(names) if t > 8 else rng.choice(["create_account", "deposit"])
                who, other, amount = rng.choice(self.NAMES), rng.choice(self.NAMES), rng.randint(1, 100)
                if name == "transfer":
                    return name, (t, who, other, amount)
                if name in ("deposit", "pay"):
                    return name, (t, who, amount)
                if name == "top_spenders":
                    return name, (t, rng.randint(0, 5))
                if name == "get_payment_status":
                    return name, (t, who, f"payment{rng.randint(1, len(slow.payments) + 1)}")
                if name == "merge_accounts":
                    return name, (t, who, other)
                if name == "get_balance":
                    return name, (t, who, rng.randint(0, t))
                return name, (t, who)

            self.duel(rng, fast, slow, 80, call)


if __name__ == "__main__":
    unittest.main()
