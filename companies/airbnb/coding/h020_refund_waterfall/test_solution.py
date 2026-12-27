import random
import unittest
from datetime import date, timedelta

from solution import (
    Payment,
    Refund,
    RefundLedger,
    allocate_refund,
    allocate_refund_in_history_order,
)

PRIORITY = ["credit", "card", "paypal"]


def pay(payment_id, method, day, amount):
    return Payment(payment_id, method, date(2026, 3, day), amount)


def history():
    return [
        pay("P1", "card", 1, 5000),
        pay("P2", "credit", 2, 2000),
        pay("P3", "card", 5, 3000),
        pay("P4", "paypal", 6, 4000),
    ]


def refunds(*pairs):
    return [Refund(payment_id, amount) for payment_id, amount in pairs]


def pairs(result):
    return [(entry.payment_id, entry.amount) for entry in result]


def brute_force(payments, prior, amount, priority):
    """Give back one cent at a time to the best payment that has money left.

    With priority None, the best payment is the first one in the list.
    """
    left = {p.payment_id: p.amount for p in payments}
    for entry in prior:
        left[entry.payment_id] -= entry.amount

    def beats(i, j):
        if priority is None:
            return i < j
        a, b = payments[i], payments[j]
        if a.method != b.method:
            return priority.index(a.method) < priority.index(b.method)
        if a.paid_on != b.paid_on:
            return a.paid_on > b.paid_on
        return i > j

    result = []
    for _ in range(amount):
        best = None
        for i, payment in enumerate(payments):
            if left[payment.payment_id] and (best is None or beats(i, best)):
                best = i
        payment_id = payments[best].payment_id
        left[payment_id] -= 1
        if result and result[-1][0] == payment_id:
            result[-1] = (payment_id, result[-1][1] + 1)
        else:
            result.append((payment_id, 1))
    return result


def random_case(rng):
    payments = [
        Payment(
            f"id{rng.randrange(1000)}-{i}",
            rng.choice(PRIORITY),
            date(2026, 2, 27) + timedelta(days=rng.randrange(4)),
            rng.randint(1, 9),
        )
        for i in range(rng.randint(1, 7))
    ]
    prior, total = [], 0
    for payment in payments:
        left = payment.amount
        while left and rng.random() < 0.4:
            part = rng.randint(1, left)
            prior.append(Refund(payment.payment_id, part))
            left -= part
        total += left
    rng.shuffle(prior)
    return payments, prior, total


class ExampleTests(unittest.TestCase):
    def test_example_1(self):
        got = allocate_refund(history(), [], 6000, PRIORITY)
        self.assertEqual(pairs(got), [("P2", 2000), ("P3", 3000), ("P1", 1000)])

    def test_example_2_prior_refunds(self):
        prior = refunds(("P2", 2000), ("P3", 500))
        got = allocate_refund(history(), prior, 3000, PRIORITY)
        self.assertEqual(pairs(got), [("P3", 2500), ("P1", 500)])

    def test_example_3_everything(self):
        got = allocate_refund(history(), [], 14000, PRIORITY)
        self.assertEqual(
            pairs(got), [("P2", 2000), ("P3", 3000), ("P1", 5000), ("P4", 4000)]
        )

    def test_example_4_too_much(self):
        with self.assertRaises(ValueError):
            allocate_refund(history(), [], 14001, PRIORITY)

    def test_history_order_example(self):
        got = allocate_refund_in_history_order(history(), [], 6000)
        self.assertEqual(pairs(got), [("P1", 5000), ("P2", 1000)])


class EdgeTests(unittest.TestCase):
    def test_result_holds_refund_entries(self):
        got = allocate_refund(history(), [], 1, PRIORITY)
        self.assertEqual(got, [Refund("P2", 1)])

    def test_exact_boundary_adds_no_empty_entry(self):
        got = allocate_refund(history(), [], 2000, PRIORITY)
        self.assertEqual(pairs(got), [("P2", 2000)])

    def test_one_cent_past_the_boundary(self):
        got = allocate_refund(history(), [], 2001, PRIORITY)
        self.assertEqual(pairs(got), [("P2", 2000), ("P3", 1)])

    def test_same_day_later_entry_goes_first(self):
        payments = [pay("a", "card", 1, 10), pay("z", "card", 1, 10)]
        self.assertEqual(
            pairs(allocate_refund(payments, [], 15, PRIORITY)), [("z", 10), ("a", 5)]
        )
        payments.reverse()
        self.assertEqual(
            pairs(allocate_refund(payments, [], 15, PRIORITY)), [("a", 10), ("z", 5)]
        )

    def test_date_wins_over_position(self):
        payments = [pay("new", "card", 9, 10), pay("old", "card", 1, 10)]
        got = allocate_refund(payments, [], 11, PRIORITY)
        self.assertEqual(pairs(got), [("new", 10), ("old", 1)])

    def test_priority_argument_is_used(self):
        got = allocate_refund(history(), [], 4500, ["paypal", "gift", "card", "credit"])
        self.assertEqual(pairs(got), [("P4", 4000), ("P3", 500)])

    def test_several_prior_refunds_on_one_payment_add_up(self):
        prior = refunds(("P2", 500), ("P1", 100), ("P2", 700))
        got = allocate_refund(history(), prior, 900, PRIORITY)
        self.assertEqual(pairs(got), [("P2", 800), ("P3", 100)])

    def test_prior_refunds_limit_the_total(self):
        prior = refunds(("P4", 4000))
        self.assertEqual(
            sum(e.amount for e in allocate_refund(history(), prior, 10000, PRIORITY)),
            10000,
        )
        with self.assertRaises(ValueError):
            allocate_refund(history(), prior, 10001, PRIORITY)

    def test_inputs_are_not_changed(self):
        payments, prior, priority = history(), refunds(("P2", 5)), list(PRIORITY)
        allocate_refund(payments, prior, 6000, priority)
        allocate_refund_in_history_order(payments, prior, 6000)
        self.assertEqual(payments, history())
        self.assertEqual(prior, refunds(("P2", 5)))
        self.assertEqual(priority, PRIORITY)

    def test_history_order_with_prior_refunds(self):
        prior = refunds(("P1", 5000), ("P2", 1))
        got = allocate_refund_in_history_order(history(), prior, 2000)
        self.assertEqual(pairs(got), [("P2", 1999), ("P3", 1)])

    def test_extreme_dates_and_amounts(self):
        cents = 10**12
        payments = [
            Payment("first", "card", date.min, cents),
            Payment("last", "card", date.max, cents),
            Payment("leap", "card", date(2024, 2, 29), cents),
        ]
        got = allocate_refund(payments, [], 2 * cents + 1, ["card"])
        self.assertEqual(pairs(got), [("last", cents), ("leap", cents), ("first", 1)])

    def test_history_that_is_already_fully_refunded(self):
        prior = refunds(("P1", 5000), ("P2", 2000), ("P3", 3000), ("P4", 4000))
        with self.assertRaises(ValueError):
            allocate_refund(history(), prior, 1, PRIORITY)
        prior.pop()
        got = allocate_refund(history(), prior, 4000, PRIORITY)
        self.assertEqual(pairs(got), [("P4", 4000)])

    def test_large_history(self):
        n = 100_000
        start = date(2000, 1, 1)
        payments = [
            Payment(str(i), "card", start + timedelta(days=i % 5000), 3)
            for i in range(n)
        ]
        got = allocate_refund(payments, [], 3 * n, ["card"])
        self.assertEqual(len(got), n)
        self.assertEqual(got[0], Refund(str(n - 1), 3))
        self.assertEqual(got[-1], Refund("0", 3))


class InvalidInputTests(unittest.TestCase):
    def check_both(self, payments, prior, amount):
        with self.assertRaises(ValueError):
            allocate_refund(payments, prior, amount, PRIORITY)
        with self.assertRaises(ValueError):
            allocate_refund_in_history_order(payments, prior, amount)

    def test_bad_refund_amounts(self):
        for bad in (0, -1, 1.5, True):
            with self.subTest(bad=bad):
                self.check_both(history(), [], bad)

    def test_bad_payment_amounts(self):
        for bad in (0, -5, 2.0, True):
            with self.subTest(bad=bad):
                self.check_both(history() + [pay("P5", "card", 7, bad)], [], 1)

    def test_bad_prior_amounts(self):
        for bad in (0, -5, 2.0, True):
            with self.subTest(bad=bad):
                self.check_both(history(), refunds(("P1", bad)), 1)

    def test_unknown_payment_in_prior_refund(self):
        self.check_both(history(), refunds(("P9", 1)), 1)

    def test_over_refunded_history(self):
        self.check_both(history(), refunds(("P2", 1500), ("P2", 501)), 1)

    def test_duplicate_payment_id(self):
        self.check_both(history() + [pay("P1", "card", 7, 5)], [], 1)

    def test_empty_history(self):
        self.check_both([], [], 1)

    def test_method_without_priority(self):
        # The refund would not reach P4, but the history is still rejected.
        with self.assertRaises(ValueError):
            allocate_refund(history(), [], 1, ["credit", "card"])

    def test_repeated_priority_method(self):
        with self.assertRaises(ValueError):
            allocate_refund(history(), [], 1, PRIORITY + ["card"])
        with self.assertRaises(ValueError):
            RefundLedger(["card", "card"])


class LedgerTests(unittest.TestCase):
    def make(self):
        ledger = RefundLedger(PRIORITY)
        for payment in history():
            ledger.add_payment(payment)
        return ledger

    def test_refunds_continue_where_the_last_one_stopped(self):
        ledger = self.make()
        self.assertEqual(ledger.refundable(), 14000)
        self.assertEqual(pairs(ledger.refund(2500)), [("P2", 2000), ("P3", 500)])
        self.assertEqual(pairs(ledger.refund(3000)), [("P3", 2500), ("P1", 500)])
        self.assertEqual(ledger.refundable(), 8500)

    def test_new_payment_can_go_ahead_of_a_partly_refunded_one(self):
        ledger = self.make()
        ledger.refund(2500)
        ledger.add_payment(pay("P5", "credit", 7, 100))
        self.assertEqual(pairs(ledger.refund(200)), [("P5", 100), ("P3", 100)])

    def test_same_day_payment_goes_ahead_of_a_partly_refunded_one(self):
        ledger = RefundLedger(["card"])
        ledger.add_payment(pay("a", "card", 1, 10))
        self.assertEqual(pairs(ledger.refund(4)), [("a", 4)])
        ledger.add_payment(pay("b", "card", 1, 10))
        self.assertEqual(pairs(ledger.refund(16)), [("b", 10), ("a", 6)])
        self.assertEqual(ledger.refundable(), 0)

    def test_rejected_calls_change_nothing(self):
        ledger = self.make()
        for bad in (14001, 0, -1, 1.5, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ledger.refund(bad)
        for payment in (
            pay("P1", "card", 9, 5),
            pay("P6", "cash", 9, 5),
            pay("P6", "card", 9, 0),
        ):
            with self.subTest(payment=payment), self.assertRaises(ValueError):
                ledger.add_payment(payment)
        self.assertEqual(ledger.refundable(), 14000)
        ledger.add_payment(pay("P6", "card", 9, 5))  # the id is still free
        self.assertEqual(pairs(ledger.refund(2006)), [("P2", 2000), ("P6", 5), ("P3", 1)])

    def test_fully_refunded_id_cannot_be_reused(self):
        ledger = self.make()
        ledger.refund(14000)
        self.assertEqual(ledger.refundable(), 0)
        with self.assertRaises(ValueError):
            ledger.add_payment(pay("P1", "card", 9, 5))
        with self.assertRaises(ValueError):
            ledger.refund(1)


class RandomizedTests(unittest.TestCase):
    def test_functions_match_brute_force(self):
        rng = random.Random(20)
        checked = 0
        for _ in range(2500):
            payments, prior, total = random_case(rng)
            if total == 0:
                continue
            checked += 1
            amount = rng.randint(1, total)
            priority = rng.sample(PRIORITY, 3)
            self.assertEqual(
                pairs(allocate_refund(payments, prior, amount, priority)),
                brute_force(payments, prior, amount, priority),
            )
            self.assertEqual(
                pairs(allocate_refund_in_history_order(payments, prior, amount)),
                brute_force(payments, prior, amount, None),
            )
        self.assertGreater(checked, 2000)

    def test_ledger_matches_brute_force(self):
        rng = random.Random(21)
        for _ in range(500):
            payments, _, _ = random_case(rng)
            ledger, added, issued = RefundLedger(PRIORITY), [], []
            for payment in payments:
                ledger.add_payment(payment)
                added.append(payment)
                left = ledger.refundable()
                if left and rng.random() < 0.7:
                    amount = rng.randint(1, left)
                    expected = brute_force(added, issued, amount, PRIORITY)
                    got = ledger.refund(amount)
                    self.assertEqual(pairs(got), expected)
                    issued.extend(got)
                    self.assertEqual(ledger.refundable(), left - amount)


if __name__ == "__main__":
    unittest.main()
