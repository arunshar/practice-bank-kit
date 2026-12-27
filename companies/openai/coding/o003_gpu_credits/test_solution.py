import random
import unittest

from solution import (
    CallOrderGPUCredit,
    ForwardGPUCredit,
    GPUCredit,
    GrantLedger,
    HistoryGPUCredit,
)

ANY_ORDER = (GPUCredit, HistoryGPUCredit)
KEYED = (GPUCredit, HistoryGPUCredit, ForwardGPUCredit)


def feed(ledger, events):
    """Send ('add', id, amount, time, duration) and ('sub', amount, time)."""
    for event in events:
        if event[0] == "add":
            ledger.add_credit(*event[1:])
        else:
            ledger.subtract(*event[1:])
    return ledger


def event_time(event):
    return event[3] if event[0] == "add" else event[2]


def brute(events, now, zero_is_none=False, permanent=False):
    """Move the credit one unit at a time, with plain linear scans."""
    past = [e for e in events if event_time(e) <= now]
    past.sort(key=lambda e: (event_time(e), e[0] == "sub", e[4] if e[0] == "add" else 0))
    units, debt, ever_negative = [], 0, False
    for event in past:
        time = event_time(event)
        if event[0] == "add":
            for _ in range(event[2]):
                if debt:
                    debt -= 1
                else:
                    units.append(time + event[4])
        else:
            for _ in range(event[1]):
                usable = [end for end in units if end >= time]
                if usable:
                    units.remove(min(usable))
                else:
                    debt += 1
            ever_negative = ever_negative or debt > 0
    active = any(e[0] == "add" and e[3] + e[4] >= now for e in past)
    if not active or debt or (permanent and ever_negative):
        return None
    left = sum(1 for end in units if end >= now)
    return None if zero_is_none and left == 0 else left


def random_events(rng, count, span, longest, biggest=6):
    """Events in time order, with grants first at one timestamp. Ties can occur."""
    events = []
    for number in range(count):
        time = rng.randrange(span)
        if rng.random() < 0.55:
            grant = rng.randint(0, biggest)
            events.append(("add", f"g{number}", grant, time, rng.randint(0, longest)))
        else:
            events.append(("sub", rng.randint(0, 7), time))
    events.sort(key=lambda e: (event_time(e), e[0] == "sub", e[4] if e[0] == "add" else 0))
    return events


class SourceExamples(unittest.TestCase):
    def check(self, events, expected):
        for cls in ANY_ORDER:
            ledger = feed(cls(), events)
            for time, balance in expected:
                with self.subTest(cls=cls.__name__, time=time):
                    self.assertEqual(ledger.get_balance(time), balance)
        # The same story told in time order, with grants first at one timestamp.
        waiting = sorted(events, key=lambda e: (event_time(e), e[0] == "sub"))
        ledger = ForwardGPUCredit()
        for time, balance in expected:
            while waiting and event_time(waiting[0]) <= time:
                feed(ledger, [waiting.pop(0)])
            self.assertEqual(ledger.get_balance(time), balance)

    def test_soonest_expiry_pays_first(self):
        self.check(
            [("add", "a", 4, 20, 40), ("add", "b", 3, 30, 10), ("sub", 2, 30)],
            [(30, 5), (40, 5), (41, 4)],
        )

    def test_one_subtraction_spans_three_grants(self):
        self.check(
            [("add", "c1", 20, 10, 30), ("add", "c2", 20, 40, 30), ("add", "c3", 20, 20, 30),
             ("add", "c4", 20, 30, 30), ("sub", 45, 30)],
            [(30, 15), (55, 35)],
        )

    def test_subtraction_arrives_before_its_grant(self):
        self.check([("sub", 4, 30), ("add", "a", 4, 20, 30)], [(20, 4), (30, 0), (50, 0), (51, None)])

    def test_negative_balance_is_none(self):
        self.check([("add", "openai", 10, 10, 30), ("sub", 100, 20)], [(10, 10), (20, None)])


class EdgeCases(unittest.TestCase):
    def test_empty_and_outside_every_window(self):
        for cls in KEYED:
            with self.subTest(cls=cls.__name__):
                self.assertIsNone(cls().get_balance(0))
                ledger = cls()
                self.assertIsNone(ledger.get_balance(4))
                ledger.add_credit("a", 5, 5, 3)
                self.assertEqual(ledger.get_balance(5), 5)
                self.assertEqual(ledger.get_balance(8), 5)
                self.assertIsNone(ledger.get_balance(9))

    def test_grant_expired_by_the_query_still_paid(self):
        events = [("add", "a", 5, 0, 10), ("add", "b", 5, 1, 100), ("sub", 4, 5)]
        for cls in KEYED:
            self.assertEqual(feed(cls(), events).get_balance(20), 5)

    def test_subtract_on_the_last_valid_moment_and_just_after(self):
        for time, expected in ((10, 5), (11, 1)):
            events = [("add", "a", 4, 0, 10), ("add", "b", 5, 1, 100), ("sub", 4, time)]
            for cls in KEYED:
                self.assertEqual(feed(cls(), events).get_balance(11), expected)

    def test_debt_is_repaid_by_later_grants_and_never_expires(self):
        events = [("sub", 6, 0), ("add", "a", 4, 10, 5), ("add", "b", 5, 1000, 50)]
        for cls in KEYED:
            ledger = feed(cls(), events[:2])
            self.assertIsNone(ledger.get_balance(10))
            feed(ledger, events[2:])
            self.assertEqual(ledger.get_balance(1000), 3)
            self.assertEqual(ledger.get_balance(1050), 3)
            self.assertIsNone(ledger.get_balance(1051))

    def test_debt_repaid_to_exactly_zero(self):
        for cls in KEYED:
            ledger = feed(cls(), [("sub", 4, 0), ("add", "a", 4, 3, 5)])
            self.assertEqual(ledger.get_balance(8), 0)
            self.assertIsNone(ledger.get_balance(9))

    def test_zero_length_and_zero_amount(self):
        for cls in KEYED:
            ledger = feed(cls(), [("add", "a", 7, 5, 0)])
            self.assertEqual(ledger.get_balance(5), 7)
            self.assertIsNone(ledger.get_balance(6))
            ledger.add_credit("empty", 0, 10, 2)
            ledger.subtract(0, 11)
            self.assertEqual(ledger.get_balance(12), 0)
            self.assertIsNone(ledger.get_balance(13))

    def test_same_expiry_and_negative_times(self):
        events = [("add", "a", 3, -10, 20), ("add", "b", 3, -5, 15), ("sub", 4, -1)]
        for cls in KEYED:
            ledger = feed(cls(), events)
            self.assertEqual(ledger.get_balance(10), 2)
            self.assertIsNone(ledger.get_balance(11))

    def test_same_timestamp_ties_ignore_arrival_order(self):
        # Grants come before subtractions, and the sooner expiry repays debt first.
        for cls in ANY_ORDER:
            first = feed(cls(negative_is_permanent=True), [("sub", 3, 5), ("add", "a", 3, 5, 5)])
            self.assertEqual(first.get_balance(5), 0)
            events = [("sub", 2, 0), ("add", "long", 2, 5, 50), ("add", "short", 2, 5, 1)]
            for order in (events, events[::-1]):
                ledger = feed(cls(), order)
                self.assertEqual(ledger.get_balance(5), 2)
                self.assertEqual(ledger.get_balance(7), 2)

    def test_late_events_change_answers_already_given(self):
        for cls in ANY_ORDER:
            ledger = feed(cls(), [("sub", 4, 30), ("add", "a", 1, 25, 100)])
            self.assertEqual(ledger.get_balance(29), 1)
            self.assertIsNone(ledger.get_balance(30))
            self.assertIsNone(ledger.get_balance(40))
            ledger.add_credit("late", 5, 10, 100)
            self.assertEqual(ledger.get_balance(30), 2)
            self.assertEqual(ledger.get_balance(40), 2)
            self.assertEqual(ledger.get_balance(29), 6)
            ledger.subtract(1, 40)
            self.assertEqual(ledger.get_balance(40), 1)
            self.assertEqual(ledger.get_balance(39), 2)

    def test_debt_repaid_by_a_grant_that_is_shorter_than_the_query(self):
        # The short grant pays the debt before it ends, so the long grant stays whole.
        events = [("sub", 3, 0), ("add", "short", 3, 1, 1), ("add", "long", 5, 2, 50)]
        for cls in KEYED:
            self.assertEqual(feed(cls(), events).get_balance(40), 5)

    def test_late_event_at_a_saved_state_boundary(self):
        # States are saved after 32 and 64 events, so the sizes and times straddle both.
        for size in (31, 32, 33, 64):
            for at in (-1, 0, 30, 31, 32, 33, 63, 64, 65):
                plain, saved = GPUCredit(), HistoryGPUCredit()
                for ledger in (plain, saved):
                    for i in range(size):
                        ledger.add_credit(f"g{i}", 1, i, 40)
                    ledger.get_balance(size)
                    ledger.get_balance(10)
                    ledger.subtract(3, at)
                for time in range(-1, 110):
                    self.assertEqual(saved.get_balance(time), plain.get_balance(time), (size, at, time))

    def test_huge_amounts_stay_exact(self):
        big = 10**30
        for cls in KEYED:
            events = [("add", "a", big + 1, 0, big), ("sub", big, 1)]
            self.assertEqual(feed(cls(), events).get_balance(big), 1)

    def test_queries_do_not_change_the_ledger(self):
        for cls in ANY_ORDER:
            ledger = feed(cls(), [("add", "a", 5, 0, 10), ("sub", 2, 5)])
            for time, expected in ((11, None), (5, 3), (0, 5), (10, 3), (5, 3)):
                self.assertEqual(ledger.get_balance(time), expected)


class Validation(unittest.TestCase):
    def test_bad_arguments_leave_no_trace(self):
        for cls in KEYED + (CallOrderGPUCredit,):
            ledger = cls()
            bad = [
                lambda: ledger.add_credit("a", -1, 0, 5),
                lambda: ledger.add_credit("a", 1, 0, -5),
                lambda: ledger.add_credit("a", 1.5, 0, 5),
                lambda: ledger.add_credit("a", True, 0, 5),
                lambda: ledger.add_credit(7, 1, 0, 5),
                lambda: ledger.subtract(-1, 0),
                lambda: ledger.subtract(1, "0"),
                lambda: ledger.get_balance(None),
            ]
            for number, call in enumerate(bad):
                with self.subTest(cls=cls.__name__, number=number), self.assertRaises(ValueError):
                    call()
            ledger.add_credit("a", 3, 0, 5)
            with self.assertRaises(ValueError):
                ledger.add_credit("a", 9, 1, 5)
            self.assertEqual(ledger.get_balance(1), 3)

    def test_forward_ledger_rejects_going_back(self):
        ledger = ForwardGPUCredit()
        ledger.add_credit("a", 5, 10, 10)
        with self.assertRaises(ValueError):
            ledger.add_credit("sooner", 5, 10, 9)
        with self.assertRaises(ValueError):
            ledger.get_balance(9)
        with self.assertRaises(ValueError):
            ledger.subtract(1, 9)
        self.assertEqual(ledger.get_balance(15), 5)
        with self.assertRaises(ValueError):
            ledger.add_credit("b", 5, 14, 10)
        ledger.add_credit("b", 5, 15, 10)  # the rejected id is still free
        self.assertEqual(ledger.get_balance(15), 10)
        ledger.subtract(1, 15)
        with self.assertRaises(ValueError):
            ledger.add_credit("c", 5, 15, 10)  # a grant after usage at one time
        self.assertEqual(ledger.get_balance(15), 9)


class Variants(unittest.TestCase):
    OVERDRAWN = [("add", "a", 5, 0, 100), ("sub", 8, 10), ("add", "b", 10, 20, 100)]
    EXACT_ZERO = [("add", "a", 5, 0, 100), ("sub", 5, 10), ("add", "b", 3, 20, 100)]

    def test_zero_as_none(self):
        for cls in KEYED:
            ledger = feed(cls(zero_is_none=True), self.EXACT_ZERO[:2])
            self.assertIsNone(ledger.get_balance(10))
            feed(ledger, self.EXACT_ZERO[2:])
            self.assertEqual(ledger.get_balance(20), 3)

    def test_permanent_negative_in_event_time(self):
        for cls in ANY_ORDER:
            normal = feed(cls(), self.OVERDRAWN)
            sticky = feed(cls(negative_is_permanent=True), self.OVERDRAWN)
            self.assertEqual([normal.get_balance(t) for t in (20, 10, 5)], [7, None, 5])
            self.assertEqual([sticky.get_balance(t) for t in (20, 10, 9)], [None, None, 5])
            sticky.add_credit("late", 3, 9, 100)  # the overdraft never happened
            self.assertEqual([sticky.get_balance(t) for t in (10, 20)], [0, 10])
        self.assertIsNone(
            feed(ForwardGPUCredit(negative_is_permanent=True), self.OVERDRAWN).get_balance(20)
        )

    def test_exact_zero_is_not_an_overdraft(self):
        for cls in KEYED:
            ledger = feed(cls(negative_is_permanent=True), self.EXACT_ZERO)
            self.assertEqual(ledger.get_balance(20), 3)

    def test_permanent_negative_in_call_order(self):
        ledger = feed(CallOrderGPUCredit(), self.OVERDRAWN)
        self.assertIsNone(ledger.get_balance(-1))  # no grant yet, so no freeze
        self.assertEqual([ledger.get_balance(t) for t in (20, 5)], [7, 5])
        self.assertEqual([ledger.get_balance(t) for t in (10, 5, 20)], [None, None, None])
        ledger.add_credit("late", 50, 1, 100)
        self.assertIsNone(ledger.get_balance(5))

    def test_base_form(self):
        ledger = GrantLedger()
        ledger.subtract(7, 15)
        ledger.create_grant(10, 50)
        ledger.create_grant(5, 20)
        for time, expected in ((10, 15), (15, 8), (20, 8), (21, 8), (50, 8), (51, 0)):
            self.assertEqual(ledger.get_balance(time), expected)
        ledger.subtract(10, 20)
        self.assertEqual(ledger.get_balance(20), -2)
        self.assertEqual(ledger.get_balance(51), -2)
        self.assertEqual(GrantLedger().get_balance(0), 0)

    def test_base_form_expiry_is_inclusive_for_usage(self):
        for time, later in ((20, 10), (21, 6)):
            ledger = GrantLedger()
            ledger.create_grant(4, 20)
            ledger.create_grant(10, 50)
            ledger.subtract(4, time)
            self.assertEqual(ledger.get_balance(30), later)
        with self.assertRaises(ValueError):
            GrantLedger().create_grant(-1, 5)


class Randomized(unittest.TestCase):
    def test_small_histories_match_brute_force(self):
        rng = random.Random(3)
        for _ in range(400):
            span = rng.randint(1, 25)
            events = random_events(rng, rng.randint(0, 10), span, 12)
            shuffled = rng.sample(events, len(events))
            options = {
                "zero_is_none": rng.random() < 0.3,
                "negative_is_permanent": rng.random() < 0.4,
            }
            want = {
                t: brute(events, t, options["zero_is_none"], options["negative_is_permanent"])
                for t in range(-1, span + 14)
            }
            for cls in ANY_ORDER:
                ledger = feed(cls(**options), shuffled)
                for time in rng.sample(sorted(want), len(want)):
                    self.assertEqual(ledger.get_balance(time), want[time], (cls, shuffled, time))
            forward, waiting = ForwardGPUCredit(**options), list(events)
            for time in sorted(want):
                while waiting and event_time(waiting[0]) <= time:
                    feed(forward, [waiting.pop(0)])
                self.assertEqual(forward.get_balance(time), want[time], (events, time))

    def test_long_history_with_queries_between_late_events(self):
        rng = random.Random(4)
        for permanent in (False, True):
            events = random_events(rng, 400, 1500, 200, biggest=12)
            if permanent:  # keep overdrafts rare so that the flag matters
                events = [("sub", 1, e[2]) if e[0] == "sub" else e for e in events]
            ledger, seen = HistoryGPUCredit(negative_is_permanent=permanent), []
            for event in rng.sample(events, len(events)):
                feed(ledger, [event])
                seen.append(event)
                for _ in range(2):
                    time = rng.choice((event_time(event), rng.randint(-1, 1700)))
                    self.assertEqual(
                        ledger.get_balance(time), brute(seen, time, permanent=permanent)
                    )


if __name__ == "__main__":
    unittest.main()
