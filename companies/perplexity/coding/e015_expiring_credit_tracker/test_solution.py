import random
import unittest

from solution import CreditTracker, OrderedCreditTracker

BOTH = (CreditTracker, OrderedCreditTracker)


def feed(tracker, events):
    """Send ('add', amount, start, end) and ('sub', amount, time)."""
    for event in events:
        if event[0] == "add":
            tracker.add_credit(*event[1:])
        else:
            tracker.subtract(*event[1:])
    return tracker


def brute(events, now):
    """Move the credit one unit at a time, with plain linear scans."""
    past = [e for e in events if e[2] <= now]  # e[2] is the start or the usage time
    past.sort(key=lambda e: (e[2], e[0] == "sub", e[3] if e[0] == "add" else 0))
    units, debt = [], 0
    for event in past:
        for _ in range(event[1]):
            if event[0] == "add":
                if debt:
                    debt -= 1
                else:
                    units.append(event[3])
            else:
                usable = [end for end in units if end >= event[2]]
                if usable:
                    units.remove(min(usable))
                else:
                    debt += 1
    return sum(1 for end in units if end >= now) - debt


def random_event(rng, span):
    if rng.random() < 0.55:
        start = rng.randrange(span)
        return ("add", rng.randint(0, 6), start, start + rng.randint(0, 12))
    return ("sub", rng.randint(0, 7), rng.randrange(span))


class Examples(unittest.TestCase):
    def check(self, events, expected):
        tracker = feed(CreditTracker(), events)
        for time, credit in expected:
            with self.subTest(time=time):
                self.assertEqual(tracker.get_credit(time), credit)
        # The same story in time order, with every grant known at the start.
        ordered = feed(OrderedCreditTracker(), [e for e in events if e[0] == "add"])
        usage = sorted((e for e in events if e[0] == "sub"), key=lambda e: e[2])
        for time, credit in sorted(expected):
            while usage and usage[0][2] <= time:
                feed(ordered, [usage.pop(0)])
            with self.subTest(ordered=True, time=time):
                self.assertEqual(ordered.get_credit(time), credit)

    def test_1_earliest_expiry_pays_first(self):
        self.check(
            [("add", 4, 20, 60), ("add", 3, 30, 40), ("sub", 2, 30)],
            [(19, 0), (20, 4), (30, 5), (40, 5), (41, 4), (60, 4), (61, 0)],
        )

    def test_2_usage_is_recorded_before_its_grant(self):
        self.check([("sub", 4, 30), ("add", 6, 20, 50)], [(20, 6), (30, 2), (50, 2), (51, 0)])

    def test_3_grant_that_is_gone_by_the_query_still_paid(self):
        self.check([("add", 5, 0, 10), ("add", 5, 1, 100), ("sub", 4, 5)], [(5, 6), (20, 5)])

    def test_4_overspending_is_repaid_by_a_later_grant(self):
        self.check(
            [("add", 5, 0, 100), ("sub", 8, 10), ("add", 10, 20, 100)],
            [(5, 5), (10, -3), (19, -3), (20, 7), (101, 0)],
        )

    def test_5_one_usage_spans_three_grants(self):
        self.check(
            [("add", 20, 10, 40), ("add", 20, 40, 70), ("add", 20, 20, 50),
             ("add", 20, 30, 60), ("sub", 45, 30)],
            [(30, 15), (55, 35)],
        )


class EdgeCases(unittest.TestCase):
    def test_empty(self):
        for cls in BOTH:
            self.assertEqual(cls().get_credit(0), 0)

    def test_usage_on_the_last_valid_moment_and_just_after(self):
        for time, left in ((10, 5), (11, 1)):
            for cls in BOTH:
                events = [("add", 4, 0, 10), ("add", 5, 1, 100), ("sub", 4, time)]
                self.assertEqual(feed(cls(), events).get_credit(11), left)

    def test_usage_on_the_first_valid_moment_and_just_before(self):
        for time, at_nine in ((10, 0), (9, -3)):
            tracker = feed(CreditTracker(), [("add", 3, 10, 20), ("sub", 3, time)])
            self.assertEqual(tracker.get_credit(9), at_nine)
            self.assertEqual(tracker.get_credit(10), 0)

    def test_single_moment_range_and_zero_amounts(self):
        for cls in BOTH:
            tracker = feed(cls(), [("add", 7, 5, 5), ("add", 0, 5, 9)])
            self.assertEqual(tracker.get_credit(4), 0)
            self.assertEqual(tracker.get_credit(5), 7)
            tracker.subtract(0, 5)
            self.assertEqual(tracker.get_credit(5), 7)
            self.assertEqual(tracker.get_credit(6), 0)

    def test_debt_does_not_expire(self):
        for cls in BOTH:
            tracker = feed(cls(), [("add", 1, 0, 2), ("sub", 6, 1), ("add", 4, 10, 15)])
            self.assertEqual(tracker.get_credit(9), -5)
            self.assertEqual(tracker.get_credit(1000), -1)

    def test_ties_ignore_arrival_order(self):
        events = [("sub", 2, 0), ("add", 2, 5, 50), ("add", 2, 5, 6), ("sub", 1, 5), ("add", 1, 5, 5)]
        for order in (events, events[::-1]):
            tracker = feed(CreditTracker(), order)
            # The grant that ends at 5 and one unit of the grant that ends at 6
            # repay the debt. The usage at 5 then takes the last unit ending at 6.
            self.assertEqual(tracker.get_credit(5), 2)
            self.assertEqual(tracker.get_credit(7), 2)

    def test_negative_times_equal_ends_and_huge_amounts(self):
        big = 10**30
        for cls in BOTH:
            tracker = feed(cls(), [("add", big, -10, -2), ("add", 3, -5, -2), ("sub", big + 1, -4)])
            self.assertEqual(tracker.get_credit(-2), 2)
            self.assertEqual(tracker.get_credit(-1), 0)

    def test_queries_do_not_change_the_account(self):
        tracker = feed(CreditTracker(), [("add", 5, 0, 10), ("sub", 2, 5)])
        for time, credit in ((11, 0), (5, 3), (0, 5), (10, 3), (5, 3)):
            self.assertEqual(tracker.get_credit(time), credit)

    def test_late_events_change_earlier_answers(self):
        tracker = feed(CreditTracker(), [("sub", 4, 30)])
        self.assertEqual(tracker.get_credit(40), -4)
        tracker.add_credit(5, 10, 35)
        self.assertEqual(tracker.get_credit(30), 1)
        self.assertEqual(tracker.get_credit(40), 0)

    def test_bad_arguments_change_nothing(self):
        for cls in BOTH:
            tracker = cls()
            tracker.add_credit(3, 0, 5)
            for number, call in enumerate((
                lambda: tracker.add_credit(-1, 0, 5),
                lambda: tracker.add_credit(1, 5, 4),
                lambda: tracker.add_credit(1.5, 0, 5),
                lambda: tracker.add_credit(True, 0, 5),
                lambda: tracker.add_credit(1, 0, "5"),
                lambda: tracker.add_credit(1, None, 5),
                lambda: tracker.subtract(-1, 0),
                lambda: tracker.subtract(1, "0"),
                lambda: tracker.get_credit(None),
                lambda: tracker.get_credit(2.0),
            )):
                with self.subTest(cls=cls.__name__, number=number), self.assertRaises(ValueError):
                    call()
            self.assertEqual(tracker.get_credit(0), 3)


class Ordered(unittest.TestCase):
    def test_rejects_calls_that_go_back(self):
        tracker = feed(OrderedCreditTracker(), [("add", 5, 0, 30), ("sub", 1, 10)])
        for call in (
            lambda: tracker.subtract(1, 9),
            lambda: tracker.get_credit(9),
            lambda: tracker.add_credit(1, 10, 50),
            lambda: tracker.add_credit(1, 3, 50),
        ):
            with self.assertRaises(ValueError):
                call()
        self.assertEqual(tracker.get_credit(10), 4)
        tracker.add_credit(2, 11, 12)
        self.assertEqual(tracker.get_credit(11), 6)
        with self.assertRaises(ValueError):
            tracker.add_credit(1, 11, 50)  # a query also fixes the clock
        self.assertEqual(tracker.get_credit(31), 0)

    def test_return_value_when_overspending_is_allowed(self):
        tracker = OrderedCreditTracker()
        self.assertIs(tracker.subtract(3, 0), True)
        self.assertEqual(tracker.get_credit(0), -3)

    def test_refusal_takes_nothing(self):
        tracker = OrderedCreditTracker(allow_overspend=False)
        tracker.add_credit(4, 0, 10)
        tracker.add_credit(3, 5, 20)
        self.assertIs(tracker.subtract(5, 4), False)  # the second grant has not started
        self.assertEqual(tracker.get_credit(4), 4)
        self.assertIs(tracker.subtract(8, 5), False)
        self.assertIs(tracker.subtract(5, 5), True)
        self.assertEqual(tracker.get_credit(5), 2)
        self.assertIs(tracker.subtract(2, 11), True)  # exactly the amount left
        self.assertIs(tracker.subtract(1, 11), False)
        self.assertIs(tracker.subtract(0, 11), True)
        self.assertEqual(tracker.get_credit(11), 0)
        self.assertIs(tracker.subtract(1, 15), False)
        with self.assertRaises(ValueError):
            tracker.get_credit(14)  # a refused call still moves the clock


class Randomized(unittest.TestCase):
    def test_any_order_matches_brute_force(self):
        rng = random.Random(15)
        for _ in range(500):
            span = rng.randint(1, 25)
            tracker, seen = CreditTracker(), []
            for _ in range(rng.randint(0, 12)):
                seen.append(random_event(rng, span))
                feed(tracker, seen[-1:])
                time = rng.randint(-1, span + 13)
                self.assertEqual(tracker.get_credit(time), brute(seen, time), (seen, time))
            for time in range(-1, span + 14):
                self.assertEqual(tracker.get_credit(time), brute(seen, time), (seen, time))

    def test_ordered_matches_brute_force(self):
        rng = random.Random(16)
        for _ in range(800):
            overspend = rng.random() < 0.5
            tracker, seen, now = OrderedCreditTracker(allow_overspend=overspend), [], -1
            for _ in range(rng.randint(1, 25)):
                roll = rng.random()
                if roll < 0.45:
                    start = now + rng.randint(1, 5)
                    event = ("add", rng.randint(0, 6), start, start + rng.randint(0, 9))
                    feed(tracker, [event])
                    seen.append(event)
                    continue
                now += rng.randint(0, 3)
                if roll < 0.75:
                    amount = rng.randint(0, 7)
                    want = overspend or amount <= brute(seen, now)
                    self.assertIs(tracker.subtract(amount, now), want, (seen, amount, now))
                    if want:
                        seen.append(("sub", amount, now))
                else:
                    self.assertEqual(tracker.get_credit(now), brute(seen, now), (seen, now))


class Adversarial(unittest.TestCase):
    def test_partly_used_credit_expires_with_only_its_rest(self):
        for cls in BOTH:
            tracker = feed(cls(), [("add", 5, 0, 3), ("add", 4, 0, 9), ("sub", 2, 1), ("sub", 1, 2)])
            self.assertEqual(tracker.get_credit(3), 6)
            self.assertEqual(tracker.get_credit(4), 4)

    def test_expired_credit_still_repaid_debt(self):
        # The credit from 5 to 6 repays the debt at time 5, and it is gone at the query.
        for cls in BOTH:
            tracker = feed(cls(), [("sub", 3, 0), ("add", 2, 5, 6), ("add", 2, 8, 20)])
            self.assertEqual(tracker.get_credit(10), 1)

    def test_same_start_repays_debt_from_the_sooner_expiry(self):
        for grants in ([("add", 3, 5, 9), ("add", 3, 5, 30)], [("add", 3, 5, 30), ("add", 3, 5, 9)]):
            for cls in BOTH:
                tracker = feed(cls(), [("sub", 2, 0)] + grants)
                self.assertEqual(tracker.get_credit(9), 4)
                self.assertEqual(tracker.get_credit(10), 3)

    def test_negative_times_match_brute_force(self):
        rng = random.Random(17)
        for _ in range(200):
            seen = []
            for _ in range(rng.randint(0, 15)):
                event = random_event(rng, 20)
                shift = [v - 25 for v in event[2:]]
                seen.append((*event[:2], *shift))
            tracker = feed(CreditTracker(), seen)
            for time in range(-26, 9):
                self.assertEqual(tracker.get_credit(time), brute(seen, time), (seen, time))

    def test_a_long_history_does_not_recurse(self):
        tracker = CreditTracker()
        for time in range(5000):
            tracker.add_credit(1, time, time + 10)
        tracker.subtract(20, 4999)
        self.assertEqual(tracker.get_credit(4999), -9)


if __name__ == "__main__":
    unittest.main()
