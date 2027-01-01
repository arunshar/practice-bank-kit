import random
import unittest
from datetime import date, datetime, timedelta

from solution import (
    METHOD_ORDER,
    Allocation,
    Payment,
    RefundLedger,
    allocate_refund,
    allocate_refund_by_key,
    allocate_refund_in_history_order,
    allocate_refund_with_priority,
)

REPORTED_PAYMENTS = [
    (1, "CREDIT", date(2023, 1, 15), 40),
    (2, "PAYPAL", date(2023, 1, 10), 60),
    (3, "PAYPAL", date(2023, 1, 20), 40),
]


def pay(payment_id, method, day, amount):
    return (payment_id, method, date(2026, 3, day), amount)


def history():
    return [
        pay("P1", "CREDIT_CARD", 1, 50),
        pay("P2", "CREDIT", 2, 20),
        pay("P3", "CREDIT_CARD", 5, 30),
        pay("P4", "PAYPAL", 6, 40),
    ]


def prior(*pairs):
    return [(f"R{i}", payment_id, amount) for i, (payment_id, amount) in enumerate(pairs, 1)]


def pairs(result):
    return [(part.payment_id, part.amount) for part in result]


def spreadsheet_label(index):
    """Count up one label at a time: a, ..., z, aa, ab, and so on."""
    letters = [0]
    for _ in range(index):
        i = len(letters) - 1
        while i >= 0 and letters[i] == 25:
            letters[i] = 0
            i -= 1
        if i < 0:
            letters.insert(0, 0)
        else:
            letters[i] += 1
    return "".join("abcdefghijklmnopqrstuvwxyz"[x] for x in letters)


def brute_force(payments, prior_refunds, amount, priority):
    """Give back one unit at a time to the best payment that has money left.

    With priority None, the best payment is the first one in the list.
    """
    left = {p[0]: p[3] for p in payments}
    for _, payment_id, given in prior_refunds:
        left[payment_id] -= given

    def beats(i, j):
        if priority is None:
            return i < j
        (_, method_i, date_i, _), (_, method_j, date_j, _) = payments[i], payments[j]
        if method_i != method_j:
            return priority.index(method_i) < priority.index(method_j)
        if date_i != date_j:
            return date_i > date_j
        return i < j

    result = []
    for _ in range(amount):
        best = None
        for i, payment in enumerate(payments):
            if left[payment[0]] and (best is None or beats(i, best)):
                best = i
        if best is None:
            break
        payment_id, method, _, _ = payments[best]
        left[payment_id] -= 1
        if result and result[-1][1] == payment_id:
            result[-1] = result[-1][:3] + (result[-1][3] + 1,)
        else:
            result.append((spreadsheet_label(len(result)), payment_id, method, 1))
    return result


def random_case(rng):
    payments = [
        (
            f"id{rng.randrange(1000)}-{i}",
            rng.choice(METHOD_ORDER),
            date(2026, 2, 27) + timedelta(days=rng.randrange(4)),
            rng.randint(0, 9),
        )
        for i in range(rng.randint(1, 7))
    ]
    issued, total = [], 0
    for payment_id, _, _, left in payments:
        while left and rng.random() < 0.4:
            part = rng.randint(1, left)
            issued.append((f"R{len(issued)}", payment_id, part))
            left -= part
        total += left
    rng.shuffle(issued)
    return payments, issued, total


class ReportedTests(unittest.TestCase):
    def test_reported_example(self):
        got = allocate_refund(REPORTED_PAYMENTS, [("R1", 1, 20)], 50)
        self.assertEqual(got, [("a", 1, "CREDIT", 20), ("b", 3, "PAYPAL", 30)])

    def test_one_payment_covers_everything(self):
        got = allocate_refund(REPORTED_PAYMENTS, [], 40)
        self.assertEqual(got, [("a", 1, "CREDIT", 40)])

    def test_two_methods(self):
        got = allocate_refund(REPORTED_PAYMENTS, [], 41)
        self.assertEqual(got, [("a", 1, "CREDIT", 40), ("b", 3, "PAYPAL", 1)])

    def test_prior_refund_lowers_the_rest(self):
        got = allocate_refund(REPORTED_PAYMENTS, [("R1", 3, 35)], 50)
        self.assertEqual(
            got, [("a", 1, "CREDIT", 40), ("b", 3, "PAYPAL", 5), ("c", 2, "PAYPAL", 5)]
        )

    def test_refund_above_the_total(self):
        issued = [("R1", 1, 20)]
        self.assertEqual(sum(p.amount for p in allocate_refund(REPORTED_PAYMENTS, issued, 120)), 120)
        with self.assertRaises(ValueError):
            allocate_refund(REPORTED_PAYMENTS, issued, 121)
        got = allocate_refund(REPORTED_PAYMENTS, issued, 121, short_fill=True)
        self.assertEqual(pairs(got), [(1, 20), (3, 40), (2, 60)])

    def test_fixed_method_order(self):
        self.assertEqual(METHOD_ORDER, ("CREDIT", "CREDIT_CARD", "PAYPAL"))


class ExampleTests(unittest.TestCase):
    def test_example_2(self):
        got = allocate_refund(history(), [], 60)
        self.assertEqual(
            got,
            [("a", "P2", "CREDIT", 20), ("b", "P3", "CREDIT_CARD", 30), ("c", "P1", "CREDIT_CARD", 10)],
        )

    def test_example_3_prior_refunds(self):
        got = allocate_refund(history(), [("R1", "P2", 20), ("R2", "P3", 5)], 30)
        self.assertEqual(got, [("a", "P3", "CREDIT_CARD", 25), ("b", "P1", "CREDIT_CARD", 5)])

    def test_example_4_too_much(self):
        self.assertEqual(
            pairs(allocate_refund(history(), [], 140)),
            [("P2", 20), ("P3", 30), ("P1", 50), ("P4", 40)],
        )
        with self.assertRaises(ValueError):
            allocate_refund(history(), [], 141)
        self.assertEqual(
            allocate_refund(history(), [], 141, short_fill=True), allocate_refund(history(), [], 140)
        )

    def test_variant_examples(self):
        self.assertEqual(
            pairs(allocate_refund_by_key(history(), [], 60, lambda p: p.paid_on)),
            [("P1", 50), ("P2", 10)],
        )
        self.assertEqual(
            pairs(allocate_refund_by_key(history(), [], 60, lambda p: -p.amount)),
            [("P1", 50), ("P4", 10)],
        )
        got = allocate_refund_with_priority(
            history(), [], 45, ["PAYPAL", "GIFT", "CREDIT_CARD", "CREDIT"]
        )
        self.assertEqual(pairs(got), [("P4", 40), ("P3", 5)])
        self.assertEqual(
            pairs(allocate_refund_in_history_order(history(), [], 60)), [("P1", 50), ("P2", 10)]
        )


class EdgeTests(unittest.TestCase):
    def test_result_holds_allocations(self):
        (part,) = allocate_refund(history(), [], 1)
        self.assertIsInstance(part, Allocation)
        self.assertEqual(
            (part.refund_label, part.payment_id, part.method, part.amount), ("a", "P2", "CREDIT", 1)
        )

    def test_accepts_payment_objects(self):
        payments = [Payment(*payment) for payment in history()]
        self.assertEqual(allocate_refund(payments, [], 60), allocate_refund(history(), [], 60))

    def test_exact_boundary_adds_no_empty_part(self):
        self.assertEqual(pairs(allocate_refund(history(), [], 20)), [("P2", 20)])
        self.assertEqual(pairs(allocate_refund(history(), [], 21)), [("P2", 20), ("P3", 1)])

    def test_same_day_follows_the_list(self):
        payments = [pay("z", "PAYPAL", 1, 10), pay("a", "PAYPAL", 1, 10)]
        self.assertEqual(pairs(allocate_refund(payments, [], 15)), [("z", 10), ("a", 5)])
        payments.reverse()
        self.assertEqual(pairs(allocate_refund(payments, [], 15)), [("a", 10), ("z", 5)])

    def test_date_wins_over_position(self):
        payments = [pay("old", "PAYPAL", 1, 10), pay("new", "PAYPAL", 9, 10)]
        self.assertEqual(pairs(allocate_refund(payments, [], 11)), [("new", 10), ("old", 1)])

    def test_zero_amounts(self):
        payments = [pay("none", "CREDIT", 9, 0)] + history()
        got = allocate_refund(payments, [("R1", "P3", 0), ("R2", "none", 0)], 21)
        self.assertEqual(got, [("a", "P2", "CREDIT", 20), ("b", "P3", "CREDIT_CARD", 1)])
        self.assertEqual(allocate_refund(history(), [], 0), [])
        self.assertEqual(allocate_refund([], [], 0), [])
        self.assertEqual(allocate_refund([], [], 5, short_fill=True), [])
        with self.assertRaises(ValueError):
            allocate_refund([pay("none", "CREDIT", 9, 0)], [], 1)

    def test_several_prior_refunds_on_one_payment_add_up(self):
        got = allocate_refund(history(), prior(("P2", 5), ("P1", 1), ("P2", 7)), 9)
        self.assertEqual(pairs(got), [("P2", 8), ("P3", 1)])

    def test_labels_after_z(self):
        payments = [(i, "PAYPAL", date(2026, 1, 1), 1) for i in range(800)]
        labels = [part.refund_label for part in allocate_refund(payments, [], 800)]
        self.assertEqual(labels, [spreadsheet_label(i) for i in range(800)])
        self.assertEqual([labels[i] for i in (0, 25, 26, 701, 702)], ["a", "z", "aa", "zz", "aaa"])

    def test_inputs_are_not_changed(self):
        payments, issued = history(), [("R1", "P2", 5)]
        allocate_refund(payments, issued, 60)
        allocate_refund_in_history_order(payments, issued, 60)
        self.assertEqual(payments, history())
        self.assertEqual(issued, [("R1", "P2", 5)])

    def test_extreme_dates_and_amounts(self):
        big = 10**12
        payments = [
            ("first", "PAYPAL", date.min, big),
            ("last", "PAYPAL", date.max, big),
            ("leap", "PAYPAL", date(2024, 2, 29), big),
        ]
        got = allocate_refund(payments, [], 2 * big + 1)
        self.assertEqual(pairs(got), [("last", big), ("leap", big), ("first", 1)])

    def test_history_that_is_already_fully_refunded(self):
        issued = prior(("P1", 50), ("P2", 20), ("P3", 30), ("P4", 40))
        with self.assertRaises(ValueError):
            allocate_refund(history(), issued, 1)
        self.assertEqual(allocate_refund(history(), issued, 1, short_fill=True), [])
        self.assertEqual(pairs(allocate_refund(history(), issued[:3], 40)), [("P4", 40)])

    def test_large_history(self):
        n = 100_000
        start = date(2000, 1, 1)
        payments = [(i, "PAYPAL", start + timedelta(days=i % 5000), 3) for i in range(n)]
        got = allocate_refund(payments, [], 3 * n)
        self.assertEqual(len(got), n)
        self.assertEqual(got[0], ("a", 4999, "PAYPAL", 3))
        self.assertEqual(got[-1][1:], (n - 5000, "PAYPAL", 3))


class AdversarialTests(unittest.TestCase):
    def test_method_beats_date_and_drained_payments_use_no_label(self):
        # The newest payment has the last method, and the best payment is already empty.
        payments = [
            pay("new", "PAYPAL", 28, 9),
            pay("empty", "CREDIT", 27, 7),
            pay("old", "CREDIT", 1, 3),
            pay("card", "CREDIT_CARD", 2, 4),
        ]
        issued = prior(("empty", 3), ("empty", 4))
        got = allocate_refund(payments, issued, 8)
        self.assertEqual(
            got, [("a", "old", "CREDIT", 3), ("b", "card", "CREDIT_CARD", 4), ("c", "new", "PAYPAL", 1)]
        )

    def test_replaying_the_result_as_prior_refunds_reaches_the_end(self):
        # Two refunds of 70 must give the same totals as one refund of 140.
        first = allocate_refund(history(), [], 70)
        issued = [(part.refund_label, part.payment_id, part.amount) for part in first]
        second = allocate_refund(history(), issued, 70)
        self.assertEqual([part.refund_label for part in second], ["a", "b"])
        totals = {}
        for payment_id, amount in pairs(first) + pairs(second):
            totals[payment_id] = totals.get(payment_id, 0) + amount
        self.assertEqual(totals, dict(pairs(allocate_refund(history(), [], 140))))


class InvalidInputTests(unittest.TestCase):
    def check_both(self, payments, issued, amount):
        for short_fill in (False, True):
            with self.assertRaises(ValueError):
                allocate_refund(payments, issued, amount, short_fill)
        with self.assertRaises(ValueError):
            allocate_refund_in_history_order(payments, issued, amount)

    def test_bad_amounts(self):
        for bad in (-1, 1.5, True, "5"):
            with self.subTest(bad=bad):
                self.check_both(history(), [], bad)
                self.check_both(history() + [pay("P5", "PAYPAL", 7, bad)], [], 1)
                self.check_both(history(), [("R1", "P1", bad)], 1)

    def test_bad_dates(self):
        for bad in ("2026-03-07", datetime(2026, 3, 7), None):
            with self.subTest(bad=bad):
                self.check_both(history() + [("P5", "PAYPAL", bad, 1)], [], 1)

    def test_bad_prior_refunds(self):
        self.check_both(history(), [("R1", "P9", 1)], 1)
        self.check_both(history(), [("R1", "P2", 15), ("R2", "P2", 6)], 1)

    def test_duplicate_payment_id(self):
        self.check_both(history() + [pay("P1", "PAYPAL", 7, 5)], [], 1)

    def test_unknown_method(self):
        # The refund would not reach this payment, but the history is still rejected.
        payments = history() + [pay("P5", "credit", 1, 5)]
        with self.assertRaises(ValueError):
            allocate_refund(payments, [], 1)
        with self.assertRaises(ValueError):
            allocate_refund(payments, [], 0)
        self.assertEqual(pairs(allocate_refund_in_history_order(payments, [], 1)), [("P1", 1)])

    def test_repeated_priority_method(self):
        with self.assertRaises(ValueError):
            allocate_refund_with_priority(history(), [], 1, [*METHOD_ORDER, "PAYPAL"])
        with self.assertRaises(ValueError):
            RefundLedger(["PAYPAL", "PAYPAL"])


class LedgerTests(unittest.TestCase):
    def make(self):
        ledger = RefundLedger()
        for payment in history():
            ledger.add_payment(payment)
        return ledger

    def test_refunds_continue_where_the_last_one_stopped(self):
        ledger = self.make()
        self.assertEqual(ledger.refundable(), 140)
        self.assertEqual(
            ledger.refund(25), [("a", "P2", "CREDIT", 20), ("b", "P3", "CREDIT_CARD", 5)]
        )
        self.assertEqual(
            ledger.refund(30), [("a", "P3", "CREDIT_CARD", 25), ("b", "P1", "CREDIT_CARD", 5)]
        )
        self.assertEqual(ledger.refundable(), 85)
        self.assertEqual(ledger.refund(0), [])

    def test_new_payment_can_go_ahead_of_a_partly_refunded_one(self):
        ledger = self.make()
        ledger.refund(25)
        ledger.add_payment(pay("P5", "CREDIT", 7, 1))
        self.assertEqual(pairs(ledger.refund(2)), [("P5", 1), ("P3", 1)])

    def test_same_day_payment_waits_behind_the_earlier_entry(self):
        ledger = RefundLedger(["PAYPAL"])
        ledger.add_payment(pay("b", "PAYPAL", 1, 10))
        self.assertEqual(pairs(ledger.refund(4)), [("b", 4)])
        ledger.add_payment(pay("a", "PAYPAL", 1, 10))
        self.assertEqual(pairs(ledger.refund(16)), [("b", 6), ("a", 10)])
        self.assertEqual(ledger.refundable(), 0)

    def test_rejected_calls_change_nothing(self):
        ledger = self.make()
        for bad in (141, -1, 1.5, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ledger.refund(bad)
        for payment in (
            pay("P1", "PAYPAL", 9, 5),
            pay("P6", "CASH", 9, 5),
            pay("P6", "PAYPAL", 9, -1),
            ("P6", "PAYPAL", "2026-03-09", 5),
        ):
            with self.subTest(payment=payment), self.assertRaises(ValueError):
                ledger.add_payment(payment)
        self.assertEqual(ledger.refundable(), 140)
        ledger.add_payment(pay("P6", "CREDIT_CARD", 9, 5))  # the id is still free
        self.assertEqual(pairs(ledger.refund(26)), [("P2", 20), ("P6", 5), ("P3", 1)])

    def test_used_ids_cannot_come_back(self):
        ledger = self.make()
        ledger.add_payment(pay("none", "CREDIT", 9, 0))
        ledger.refund(140)
        for payment_id in ("P1", "none"):
            with self.assertRaises(ValueError):
                ledger.add_payment(pay(payment_id, "PAYPAL", 9, 5))
        with self.assertRaises(ValueError):
            ledger.refund(1)


class RandomizedTests(unittest.TestCase):
    def test_functions_match_brute_force(self):
        rng = random.Random(20)
        for _ in range(2500):
            payments, issued, total = random_case(rng)
            amount = rng.randint(0, total)
            self.assertEqual(
                allocate_refund(payments, issued, amount),
                brute_force(payments, issued, amount, METHOD_ORDER),
            )
            priority = rng.sample(METHOD_ORDER, 3)
            self.assertEqual(
                allocate_refund_with_priority(payments, issued, total + 1, priority, short_fill=True),
                brute_force(payments, issued, total + 1, priority),
            )
            self.assertEqual(
                allocate_refund_in_history_order(payments, issued, amount),
                brute_force(payments, issued, amount, None),
            )

    def test_ledger_matches_brute_force(self):
        rng = random.Random(21)
        for _ in range(500):
            payments, _, _ = random_case(rng)
            ledger, added, issued = RefundLedger(), [], []
            for payment in payments:
                ledger.add_payment(payment)
                added.append(payment)
                left = ledger.refundable()
                if left and rng.random() < 0.7:
                    amount = rng.randint(1, left)
                    got = ledger.refund(amount)
                    self.assertEqual(got, brute_force(added, issued, amount, METHOD_ORDER))
                    issued.extend(("R", part.payment_id, part.amount) for part in got)
                    self.assertEqual(ledger.refundable(), left - amount)


if __name__ == "__main__":
    unittest.main()
