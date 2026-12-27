"""Tests for m052. They import only from the module `solution`."""
import random
import unittest

from solution import CASHBACK_RECEIVED, DAY_SECONDS, IN_PROGRESS, CashbackBank


class NaiveBank:
    """Brute force: plain lists, a full scan for due cashback and a rewrite of owners on merge."""

    def __init__(self, percent, delay, net):
        self.percent, self.delay, self.net = percent, delay, net
        self.balance, self.spent = {}, {}
        self.payments = []  # [owner id, amount, time paid, received]

    def settle(self, now):
        for p in self.payments:
            if not p[3] and now - p[2] >= self.delay:
                p[3] = True
                back = (p[1] * self.percent) // 100
                self.balance[p[0]] += back
                if self.net:
                    self.spent[p[0]] -= back

    def create_account(self, t, a):
        self.settle(t)
        if a in self.balance:
            return False
        self.balance[a] = self.spent[a] = 0
        return True

    def deposit(self, t, a, amount):
        self.settle(t)
        if a not in self.balance:
            return None
        self.balance[a] += amount
        return self.balance[a]

    def pay(self, t, a, amount):
        self.settle(t)
        if self.balance.get(a, -1) < amount:
            return None
        self.balance[a] -= amount
        self.spent[a] += amount
        self.payments.append([a, amount, t, False])
        return "payment" + str(len(self.payments))

    def top_spenders(self, t, n):
        self.settle(t)
        rows = sorted((-s, a) for a, s in self.spent.items())
        return ["%s(%d)" % (a, -s) for s, a in rows][:n]

    def get_payment_status(self, t, a, payment_id):
        self.settle(t)
        for number, p in enumerate(self.payments, 1):
            if payment_id == "payment" + str(number) and p[0] == a:
                return "CASHBACK_RECEIVED" if p[3] else "IN_PROGRESS"
        return None

    def merge_accounts(self, t, a, b):
        self.settle(t)
        if a == b or a not in self.balance or b not in self.balance:
            return False
        self.balance[a] += self.balance.pop(b)
        self.spent[a] += self.spent.pop(b)
        for p in self.payments:
            if p[0] == b:
                p[0] = a
        # A reopened b must own no old payment. The rewrite above already ensures that.
        return True


class Base(unittest.TestCase):
    def play(self, bank, script):
        for step, (name, args, expected) in enumerate(script, 1):
            with self.subTest(step=step, call=name, args=args):
                self.assertEqual(getattr(bank, name)(*args), expected)

    def funded(self, amount=1000, **options):
        bank = CashbackBank(**options)
        bank.create_account(0, "ana")
        bank.deposit(0, "ana", amount)
        return bank


class ExampleTests(Base):
    def test_example_1_levels_1_and_2(self):
        self.play(CashbackBank(), [
            ("create_account", (1, "ana"), True),
            ("create_account", (2, "ana"), False),
            ("create_account", (3, "bo"), True),
            ("deposit", (4, "ana", 1000), 1000),
            ("deposit", (5, "cy", 10), None),
            ("pay", (6, "ana", 400), "payment1"),
            ("pay", (7, "ana", 601), None),
            ("pay", (8, "cy", 1), None),
            ("deposit", (9, "bo", 500), 500),
            ("pay", (10, "bo", 400), "payment2"),
            ("top_spenders", (11, 5), ["ana(400)", "bo(400)"]),
            ("top_spenders", (12, 1), ["ana(400)"]),
            ("deposit", (13, "ana", 1), 601),
        ])

    def test_example_2_level_3(self):
        self.play(CashbackBank(), [
            ("create_account", (1, "ana"), True),
            ("deposit", (2, "ana", 1000), 1000),
            ("pay", (10, "ana", 500), "payment1"),
            ("pay", (20, "ana", 49), "payment2"),
            ("get_payment_status", (86409, "ana", "payment1"), "IN_PROGRESS"),
            ("deposit", (86409, "ana", 1), 452),
            ("get_payment_status", (86410, "ana", "payment1"), "CASHBACK_RECEIVED"),
            ("deposit", (86410, "ana", 1), 463),
            ("get_payment_status", (86419, "ana", "payment2"), "IN_PROGRESS"),
            ("get_payment_status", (86420, "ana", "payment2"), "CASHBACK_RECEIVED"),
            ("deposit", (86421, "ana", 1), 464),
            ("get_payment_status", (86422, "ana", "payment3"), None),
            ("top_spenders", (86423, 1), ["ana(549)"]),
        ])

    def test_example_3_level_4(self):
        self.play(CashbackBank(), [
            ("create_account", (1, "ana"), True),
            ("create_account", (2, "bo"), True),
            ("deposit", (3, "ana", 100), 100),
            ("deposit", (4, "bo", 1000), 1000),
            ("pay", (5, "bo", 600), "payment1"),
            ("get_payment_status", (6, "ana", "payment1"), None),
            ("pay", (6, "ana", 50), "payment2"),
            ("merge_accounts", (7, "ana", "bo"), True),
            ("get_payment_status", (8, "ana", "payment1"), "IN_PROGRESS"),
            ("get_payment_status", (9, "bo", "payment1"), None),
            ("deposit", (10, "bo", 5), None),
            ("deposit", (11, "ana", 1), 451),
            ("top_spenders", (12, 5), ["ana(650)"]),
            ("create_account", (13, "bo"), True),
            ("get_payment_status", (14, "bo", "payment1"), None),
            ("deposit", (86405, "ana", 1), 464),
            ("get_payment_status", (86405, "ana", "payment1"), "CASHBACK_RECEIVED"),
            ("deposit", (86406, "bo", 1), 1),
        ])

    def test_example_4_net_ranking(self):
        self.play(CashbackBank(cashback_reduces_spending=True), [
            ("create_account", (1, "ana"), True),
            ("create_account", (2, "bo"), True),
            ("deposit", (3, "ana", 1000), 1000),
            ("deposit", (4, "bo", 1000), 1000),
            ("pay", (5, "ana", 500), "payment1"),
            ("pay", (6, "bo", 495), "payment2"),
            ("top_spenders", (7, 2), ["ana(500)", "bo(495)"]),
            ("top_spenders", (86405, 2), ["bo(495)", "ana(490)"]),
            ("top_spenders", (86406, 2), ["ana(490)", "bo(486)"]),
        ])


class EdgeTests(Base):
    def test_constants(self):
        self.assertEqual((DAY_SECONDS, IN_PROGRESS, CASHBACK_RECEIVED),
                         (86400, "IN_PROGRESS", "CASHBACK_RECEIVED"))

    def test_rounding_goes_down(self):
        for amount, back in [(1, 0), (49, 0), (50, 1), (99, 1), (100, 2), (149, 2), (150, 3)]:
            with self.subTest(amount=amount):
                bank = self.funded(amount, cashback_delay=1)
                bank.pay(0, "ana", amount)
                self.assertEqual(bank.deposit(1, "ana", 1), back + 1)

    def test_large_amount_stays_exact(self):
        amount = 10 ** 20 + 50
        bank = self.funded(amount, cashback_delay=1)
        bank.pay(0, "ana", amount)
        self.assertEqual(bank.deposit(1, "ana", 1), 2 * 10 ** 18 + 2)

    def test_exact_balance_can_be_paid(self):
        bank = self.funded(10)
        self.assertEqual(bank.pay(1, "ana", 10), "payment1")
        self.assertIsNone(bank.pay(2, "ana", 1))

    def test_cashback_due_now_can_fund_the_payment(self):
        bank = self.funded(100, cashback_delay=10)
        bank.pay(5, "ana", 100)
        self.assertIsNone(bank.pay(14, "ana", 2))
        self.assertEqual(bank.pay(15, "ana", 2), "payment2")

    def test_refused_payment_counts_nowhere(self):
        bank = self.funded(10)
        self.assertIsNone(bank.pay(1, "ana", 11))
        self.assertEqual(bank.top_spenders(1, 1), ["ana(0)"])
        self.assertEqual(bank.pay(1, "ana", 1), "payment1")

    def test_payment_numbers_are_shared_by_the_bank(self):
        bank = self.funded()
        bank.create_account(0, "bo")
        bank.deposit(0, "bo", 100)
        ids = [bank.pay(1, who, 1) for who in ("ana", "bo", "bo", "ana")]
        self.assertEqual(ids, ["payment1", "payment2", "payment3", "payment4"])

    def test_every_call_settles_even_a_refused_one(self):
        bank = self.funded(100, cashback_delay=10, cashback_reduces_spending=True)
        bank.pay(0, "ana", 100)
        self.assertIsNone(bank.deposit(10, "nobody", 1))
        self.assertEqual(bank.top_spenders(10, 1), ["ana(98)"])

    def test_several_cashbacks_after_a_long_gap(self):
        bank = self.funded(300, cashback_delay=10)
        for t in (1, 1, 2):
            bank.pay(t, "ana", 100)
        self.assertEqual(bank.deposit(10 ** 9, "ana", 1), 7)

    def test_ranking_edges(self):
        bank = CashbackBank()
        self.assertEqual(bank.top_spenders(0, 3), [])
        for who in ("a2", "a10", "Zed", "bo"):
            bank.create_account(0, who)
        self.assertEqual(bank.top_spenders(0, 9), ["Zed(0)", "a10(0)", "a2(0)", "bo(0)"])
        self.assertEqual(bank.top_spenders(0, 0), [])
        bank.deposit(0, "bo", 5)
        bank.pay(0, "bo", 5)
        self.assertEqual(bank.top_spenders(0, 2), ["bo(5)", "Zed(0)"])

    def test_merge_refusals_change_nothing(self):
        bank = self.funded(10)
        for pair in (("ana", "ana"), ("ana", "bo"), ("bo", "ana"), ("x", "y")):
            self.assertIs(bank.merge_accounts(1, *pair), False)
        self.assertEqual(bank.deposit(1, "ana", 1), 11)

    def test_merge_at_the_due_time_credits_once(self):
        bank = self.funded(100, cashback_delay=10)
        bank.create_account(0, "bo")
        bank.pay(0, "ana", 100)
        self.assertTrue(bank.merge_accounts(10, "bo", "ana"))
        self.assertEqual(bank.get_payment_status(10, "bo", "payment1"), "CASHBACK_RECEIVED")
        self.assertEqual(bank.deposit(11, "bo", 1), 3)

    def test_received_payment_is_still_found_after_a_merge(self):
        bank = self.funded(100, cashback_delay=1)
        bank.create_account(0, "bo")
        bank.pay(0, "ana", 100)
        bank.top_spenders(5, 1)
        bank.merge_accounts(6, "bo", "ana")
        self.assertEqual(bank.get_payment_status(6, "bo", "payment1"), "CASHBACK_RECEIVED")

    def test_reopened_id_is_a_new_account(self):
        bank = self.funded(200, cashback_delay=10)
        bank.create_account(0, "bo")
        bank.pay(0, "ana", 100)
        bank.merge_accounts(1, "bo", "ana")
        self.assertTrue(bank.create_account(2, "ana"))
        self.assertEqual(bank.top_spenders(2, 2), ["bo(100)", "ana(0)"])
        self.assertEqual(bank.deposit(10, "ana", 1), 1)
        self.assertEqual(bank.deposit(10, "bo", 1), 103)
        # Merging in the other direction later carries the old payment along.
        self.assertTrue(bank.merge_accounts(11, "ana", "bo"))
        self.assertEqual(bank.get_payment_status(11, "ana", "payment1"), "CASHBACK_RECEIVED")

    def test_long_chain_of_merges(self):
        size = 5000
        bank = CashbackBank(cashback_delay=10)
        for i in range(size):
            bank.create_account(0, f"u{i}")
        bank.deposit(0, "u0", 100)
        bank.pay(0, "u0", 100)
        for i in range(1, size):
            self.assertTrue(bank.merge_accounts(1, f"u{i}", f"u{i - 1}"))
        last = f"u{size - 1}"
        self.assertEqual(bank.get_payment_status(9, last, "payment1"), "IN_PROGRESS")
        self.assertEqual(bank.deposit(10, last, 1), 3)

    def test_net_ranking_follows_pending_cashback_through_merges(self):
        bank = CashbackBank(cashback_delay=10, cashback_reduces_spending=True)
        for who in ("a", "b", "c"):
            bank.create_account(0, who)
            bank.deposit(0, who, 100)
            bank.pay(0, who, 100)
        self.assertTrue(bank.merge_accounts(1, "b", "a"))
        self.assertTrue(bank.merge_accounts(2, "c", "b"))
        self.assertTrue(bank.create_account(3, "a"))
        self.assertTrue(bank.create_account(3, "b"))
        self.assertEqual(bank.top_spenders(9, 3), ["c(300)", "a(0)", "b(0)"])
        self.assertEqual(bank.top_spenders(10, 3), ["c(294)", "a(0)", "b(0)"])
        self.assertEqual(bank.deposit(10, "c", 1), 7)

    def test_accounts_can_merge_in_both_directions(self):
        bank = self.funded(100, cashback_delay=10)
        bank.create_account(0, "bo")
        bank.pay(0, "ana", 50)
        bank.merge_accounts(1, "bo", "ana")
        bank.create_account(2, "ana")
        bank.merge_accounts(3, "ana", "bo")  # the payment is back under its first id
        bank.create_account(4, "bo")
        self.assertIsNone(bank.get_payment_status(5, "bo", "payment1"))
        self.assertEqual(bank.get_payment_status(9, "ana", "payment1"), "IN_PROGRESS")
        self.assertEqual(bank.deposit(10, "ana", 1), 52)
        self.assertEqual(bank.deposit(10, "bo", 1), 1)

    def test_other_rates(self):
        for percent, back in ((0, 0), (100, 50)):
            bank = self.funded(50, cashback_percent=percent, cashback_delay=1)
            bank.pay(0, "ana", 50)
            self.assertEqual(bank.get_payment_status(1, "ana", "payment1"), "CASHBACK_RECEIVED")
            self.assertEqual(bank.deposit(1, "ana", 1), back + 1)

    def test_unknown_payment_ids(self):
        bank = self.funded()
        bank.pay(1, "ana", 5)
        for pid in ("payment0", "payment2", "payment-1", "payment01", "1", "Payment1"):
            self.assertIsNone(bank.get_payment_status(1, "ana", pid))
        self.assertIsNone(bank.get_payment_status(1, "bo", "payment1"))


class ValidationTests(Base):
    def test_bad_arguments(self):
        calls = [("create_account", (5, "")), ("create_account", (5, 7)), ("create_account", (-1, "x")),
                 ("create_account", (1.5, "x")), ("create_account", (True, "x")),
                 ("deposit", (5, "ana", 0)), ("deposit", (5, "ana", -1)), ("deposit", (5, "ana", 1.0)),
                 ("deposit", (5, "", 1)), ("pay", (5, "ana", 0)), ("pay", (5, "ana", -3)),
                 ("pay", (5, "ana", True)), ("pay", (5, None, 1)), ("top_spenders", (5, -1)),
                 ("top_spenders", (5, "2")), ("get_payment_status", (5, "ana", "")),
                 ("get_payment_status", (5, "", "payment1")), ("get_payment_status", (5, "ana", 1)),
                 ("merge_accounts", (5, "", "ana")), ("merge_accounts", (5, "ana", ""))]
        for name, args in calls:
            with self.subTest(call=name, args=args):
                bank = self.funded(10)
                with self.assertRaises(ValueError):
                    getattr(bank, name)(*args)
                self.assertEqual(bank.deposit(0, "ana", 1), 11)  # the clock did not move either

    def test_clock_cannot_go_back(self):
        bank = self.funded(10)
        bank.deposit(5, "ana", 1)
        with self.assertRaises(ValueError):
            bank.deposit(4, "ana", 1)
        self.assertEqual(bank.deposit(5, "ana", 1), 12)

    def test_bad_options(self):
        for options in ({"cashback_percent": -1}, {"cashback_percent": 101}, {"cashback_percent": 2.0},
                        {"cashback_delay": 0}, {"cashback_delay": -5}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                CashbackBank(**options)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(52)
        names = ["a", "b", "c", "d", "e"]
        for game in range(400):
            percent, delay, net = rng.choice([2, 2, 7, 50]), rng.randint(1, 12), rng.random() < 0.4
            fast = CashbackBank(percent, delay, net)
            slow = NaiveBank(percent, delay, net)
            t = 0
            for step in range(70):
                t += rng.choice([0, 0, 1, 1, 2, 5])
                name = rng.choice(["create_account", "deposit", "deposit", "pay", "pay", "pay",
                                   "top_spenders", "get_payment_status", "get_payment_status",
                                   "merge_accounts"])
                who = rng.choice(names)
                if name == "create_account":
                    args = (t, who)
                elif name in ("deposit", "pay"):
                    args = (t, who, rng.randint(1, 200))
                elif name == "top_spenders":
                    args = (t, rng.randint(0, 6))
                elif name == "get_payment_status":
                    args = (t, who, f"payment{rng.randint(1, len(slow.payments) + 1)}")
                else:
                    args = (t, who, rng.choice(names))
                got, want = getattr(fast, name)(*args), getattr(slow, name)(*args)
                self.assertEqual(got, want, (game, step, name, args))


if __name__ == "__main__":
    unittest.main()
