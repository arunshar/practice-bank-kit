import random
import threading
import unittest
from decimal import Decimal
from fractions import Fraction

from solution import (
    DEFAULT_HOLD_SECONDS,
    CountedTicketOffice,
    FlexibleHoldTicketOffice,
    Outcome,
    TicketOffice,
)


class FakeClock:
    """A clock that a test moves by hand."""

    def __init__(self):
        self.time = 0

    def __call__(self):
        return self.time


class BruteOffice:
    """Stores the full history of each ticket and scans it for every answer."""

    def __init__(self, ticket_ids, max_held, clock):
        self.last_hold = {ticket: None for ticket in ticket_ids}
        self.owner = {ticket: None for ticket in ticket_ids}
        self.max_held = max_held
        self.clock = clock

    def holder(self, ticket):
        record = self.last_hold[ticket]
        if self.owner[ticket] is not None or record is None:
            return None
        user, start, seconds = record
        return user if self.clock() - start < seconds else None

    def hold(self, user, ticket, seconds):
        if self.owner[ticket] is not None:
            return "SOLD"
        holder = self.holder(ticket)
        if holder is not None:
            return "OK" if holder == user else "HELD_BY_OTHER"
        held = sum(self.holder(other) == user for other in self.last_hold)
        if self.max_held is not None and held + 1 > self.max_held:
            return "LIMIT_REACHED"
        self.last_hold[ticket] = (user, self.clock(), seconds)
        return "OK"

    def buy(self, user, ticket):
        if self.owner[ticket] is not None:
            return "OK" if self.owner[ticket] == user else "SOLD"
        holder = self.holder(ticket)
        if holder is None:
            return "NOT_HELD"
        if holder != user:
            return "HELD_BY_OTHER"
        self.owner[ticket] = user
        return "OK"

    def available(self):
        return {
            ticket
            for ticket in self.last_hold
            if self.owner[ticket] is None and self.holder(ticket) is None
        }


class ExampleTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()

    def test_hold_then_buy(self):
        office = TicketOffice(["A1", "A2"], clock=self.clock)
        self.assertIs(office.hold("ann", "A1"), Outcome.OK)
        self.assertEqual(office.available(), {"A2"})
        self.clock.time = 100
        self.assertIs(office.hold("bob", "A1"), Outcome.HELD_BY_OTHER)
        self.assertIs(office.buy("bob", "A1"), Outcome.HELD_BY_OTHER)
        self.assertIs(office.buy("bob", "A2"), Outcome.NOT_HELD)
        self.clock.time = 599
        self.assertIs(office.buy("ann", "A1"), Outcome.OK)
        self.assertIs(office.hold("bob", "A1"), Outcome.SOLD)
        self.clock.time = 5000
        self.assertEqual(office.available(), {"A2"})

    def test_hold_runs_out_at_exactly_ten_minutes(self):
        office = TicketOffice(["A1"], clock=self.clock)
        self.assertIs(office.hold("ann", "A1"), Outcome.OK)
        self.clock.time = 599
        self.assertEqual(office.available(), set())
        self.assertEqual(office.available_count(), 0)
        self.clock.time = 600
        self.assertEqual(office.available(), {"A1"})
        self.assertEqual(office.available_count(), 1)
        self.assertIs(office.buy("ann", "A1"), Outcome.NOT_HELD)
        self.assertIs(office.hold("bob", "A1"), Outcome.OK)

    def test_limit_of_four(self):
        office = TicketOffice(
            ["T1", "T2", "T3", "T4", "T5", "T6"], max_held=4, clock=self.clock
        )
        for ticket in ("T1", "T2", "T3", "T4"):
            self.assertIs(office.hold("ann", ticket), Outcome.OK)
        self.assertIs(office.hold("ann", "T5"), Outcome.LIMIT_REACHED)
        self.assertIs(office.hold("bob", "T5"), Outcome.OK)
        self.clock.time = 1
        self.assertIs(office.buy("ann", "T1"), Outcome.OK)
        self.assertIs(office.hold("ann", "T6"), Outcome.OK)


class RuleTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()

    def test_default_length_is_ten_minutes(self):
        self.assertEqual(DEFAULT_HOLD_SECONDS, 600)

    def test_buy_is_the_first_call_after_expiry(self):
        office = TicketOffice(["A"], clock=self.clock)
        office.hold("ann", "A")
        self.clock.time = 600
        self.assertIs(office.buy("ann", "A"), Outcome.NOT_HELD)

    def test_hold_is_the_first_call_after_expiry(self):
        office = TicketOffice(["A"], clock=self.clock)
        office.hold("ann", "A")
        self.clock.time = 600
        self.assertIs(office.hold("bob", "A"), Outcome.OK)
        self.assertIs(office.buy("ann", "A"), Outcome.HELD_BY_OTHER)

    def test_repeated_hold_does_not_extend(self):
        office = TicketOffice(["A"], max_held=1, clock=self.clock)
        office.hold("ann", "A")
        self.clock.time = 500
        self.assertIs(office.hold("ann", "A"), Outcome.OK)
        self.clock.time = 600
        self.assertEqual(office.available(), {"A"})

    def test_same_user_may_hold_again_after_expiry(self):
        office = TicketOffice(["A"], clock=self.clock)
        office.hold("ann", "A")
        self.clock.time = 600
        self.assertIs(office.hold("ann", "A"), Outcome.OK)
        self.clock.time = 1199
        self.assertEqual(office.available_count(), 0)
        self.clock.time = 1200
        self.assertEqual(office.available_count(), 1)

    def test_repeated_purchase(self):
        office = TicketOffice(["A"], clock=self.clock)
        office.hold("ann", "A")
        self.assertIs(office.buy("ann", "A"), Outcome.OK)
        self.assertIs(office.buy("ann", "A"), Outcome.OK)
        self.assertIs(office.buy("bob", "A"), Outcome.SOLD)
        self.assertIs(office.hold("ann", "A"), Outcome.SOLD)

    def test_ended_holds_leave_the_limit(self):
        office = TicketOffice(["A", "B"], max_held=1, clock=self.clock)
        office.hold("ann", "A")
        self.assertIs(office.hold("ann", "B"), Outcome.LIMIT_REACHED)
        self.assertEqual(office.available(), {"B"})
        self.clock.time = 600
        self.assertIs(office.hold("ann", "B"), Outcome.OK)

    def test_refused_hold_changes_nothing(self):
        office = TicketOffice(["A", "B"], max_held=1, clock=self.clock)
        office.hold("ann", "A")
        self.clock.time = 599
        self.assertIs(office.hold("bob", "A"), Outcome.HELD_BY_OTHER)
        # The refusal does not use up bob's limit.
        self.assertIs(office.hold("bob", "B"), Outcome.OK)
        # It does not move ann's end time either.
        self.clock.time = 600
        self.assertEqual(office.available(), {"A"})

    def test_limit_adds_up_holds_placed_at_different_times(self):
        office = TicketOffice("ABCDEF", max_held=4, clock=self.clock)
        for start, ticket in zip((0, 100, 200, 300), "ABCD"):
            self.clock.time = start
            self.assertIs(office.hold("ann", ticket), Outcome.OK)
        self.clock.time = 599
        self.assertIs(office.hold("ann", "E"), Outcome.LIMIT_REACHED)
        # Only the oldest hold has ended, so exactly one place is open.
        self.clock.time = 600
        self.assertIs(office.hold("ann", "E"), Outcome.OK)
        self.assertIs(office.hold("ann", "F"), Outcome.LIMIT_REACHED)

    def test_ticket_state_is_reported_before_the_limit(self):
        office = TicketOffice(["A", "B", "C"], max_held=1, clock=self.clock)
        office.hold("bob", "B")
        office.buy("bob", "B")
        office.hold("bob", "C")
        office.hold("ann", "A")
        self.assertIs(office.hold("ann", "B"), Outcome.SOLD)
        self.assertIs(office.hold("ann", "C"), Outcome.HELD_BY_OTHER)

    def test_clock_going_backward_does_not_revive_a_hold(self):
        office = TicketOffice(["A", "B"], clock=self.clock)
        office.hold("ann", "A")
        self.clock.time = 600
        self.assertEqual(office.available_count(), 2)
        self.clock.time = 10
        self.assertIs(office.buy("ann", "A"), Outcome.NOT_HELD)
        # This hold starts at 600, the latest time seen.
        office.hold("ann", "B")
        self.clock.time = 1199
        self.assertEqual(office.available(), {"A"})
        self.clock.time = 1200
        self.assertEqual(office.available(), {"A", "B"})

    def test_returned_set_is_a_copy(self):
        office = TicketOffice(["A"], clock=self.clock)
        office.available().clear()
        self.assertEqual(office.available(), {"A"})

    def test_empty_office(self):
        office = TicketOffice([], clock=self.clock)
        self.assertEqual(office.available(), set())
        self.assertEqual(office.available_count(), 0)

    def test_real_clock_is_the_default(self):
        office = TicketOffice(["A"])
        self.assertIs(office.hold("ann", "A"), Outcome.OK)
        self.assertIs(office.buy("ann", "A"), Outcome.OK)

    def test_invalid_requests(self):
        office = TicketOffice(["A"], clock=self.clock)
        for method in (office.hold, office.buy):
            for user, ticket in (("ann", "Z"), ("ann", ""), ("", "A"), (7, "A"), ("ann", 0)):
                with self.subTest(method=method.__name__, user=user, ticket=ticket):
                    with self.assertRaises(ValueError):
                        method(user, ticket)
        self.assertEqual(office.available(), {"A"})

    def test_invalid_setup(self):
        for tickets in (["A", "A"], [""], [1]):
            with self.subTest(tickets=tickets), self.assertRaises(ValueError):
                TicketOffice(tickets)
        for seconds in (0, -1, float("inf"), float("nan")):
            with self.subTest(seconds=seconds), self.assertRaises(ValueError):
                TicketOffice(["A"], hold_seconds=seconds)
        for limit in (0, -1, 1.5, True):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                TicketOffice(["A"], max_held=limit)

    def test_only_one_thread_wins_each_ticket(self):
        tickets = [f"T{number}" for number in range(200)]
        office = TicketOffice(tickets, clock=self.clock)
        start = threading.Barrier(8)
        wins = []

        def run(user):
            start.wait()
            for ticket in tickets:
                if office.hold(user, ticket) is Outcome.OK:
                    if office.buy(user, ticket) is Outcome.OK:
                        wins.append(ticket)

        threads = [threading.Thread(target=run, args=(f"u{i}",)) for i in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(sorted(wins), sorted(tickets))
        self.assertEqual(office.available_count(), 0)

    def test_many_tickets(self):
        size = 50000
        office = TicketOffice([f"T{i}" for i in range(size)], clock=self.clock)
        for number in range(size):
            self.clock.time = number
            self.assertIs(office.hold("ann", f"T{number}"), Outcome.OK)
            self.assertEqual(office.available_count(), size - min(number + 1, 600))


class FlexibleTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()

    def test_later_hold_may_end_first(self):
        office = FlexibleHoldTicketOffice(["A", "B"], clock=self.clock)
        self.assertIs(office.hold("ann", "A"), Outcome.OK)
        self.assertIs(office.hold("bob", "B", 30), Outcome.OK)
        self.clock.time = 29
        self.assertEqual(office.available(), set())
        self.clock.time = 30
        self.assertEqual(office.available(), {"B"})
        self.clock.time = 600
        self.assertEqual(office.available(), {"A", "B"})

    def test_bought_ticket_stays_sold_after_its_old_end_time(self):
        office = FlexibleHoldTicketOffice(["A"], clock=self.clock)
        office.hold("ann", "A", 5)
        self.assertIs(office.buy("ann", "A"), Outcome.OK)
        self.clock.time = 5
        self.assertEqual(office.available(), set())
        self.assertIs(office.hold("bob", "A"), Outcome.SOLD)

    def test_invalid_length(self):
        office = FlexibleHoldTicketOffice(["A"], clock=self.clock)
        for seconds in (0, -5, float("nan"), float("inf")):
            with self.subTest(seconds=seconds), self.assertRaises(ValueError):
                office.hold("ann", "A", seconds)
        self.assertEqual(office.available(), {"A"})


class CountedTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()

    def test_hold_buy_and_expiry(self):
        office = CountedTicketOffice(5, clock=self.clock)
        first = office.hold("ann", 3)
        self.assertIsInstance(first, int)
        self.assertIsNone(office.hold("bob", 3))
        second = office.hold("bob", 2)
        self.assertNotEqual(first, second)
        self.assertEqual(office.available(), 0)
        self.assertFalse(office.buy("bob", first))
        self.clock.time = 599
        self.assertTrue(office.buy("ann", first))
        self.assertFalse(office.buy("ann", first))
        self.clock.time = 600
        self.assertFalse(office.buy("bob", second))
        self.assertEqual(office.available(), 2)

    def test_limit_counts_tickets(self):
        office = CountedTicketOffice(10, max_held=4, clock=self.clock)
        first = office.hold("ann", 3)
        self.assertIsNone(office.hold("ann", 2))
        self.assertIsNotNone(office.hold("ann", 1))
        self.assertIsNone(office.hold("bob", 5))
        self.assertTrue(office.buy("ann", first))
        self.assertIsNotNone(office.hold("ann", 3))
        self.assertEqual(office.available(), 3)

    def test_unknown_hold_id(self):
        office = CountedTicketOffice(1, clock=self.clock)
        for hold_id in (0, -1, 1, 99):
            self.assertFalse(office.buy("ann", hold_id))

    def test_invalid_input(self):
        for total in (-1, 1.5, True):
            with self.subTest(total=total), self.assertRaises(ValueError):
                CountedTicketOffice(total)
        with self.assertRaises(ValueError):
            CountedTicketOffice(1, hold_seconds=0)
        with self.assertRaises(ValueError):
            CountedTicketOffice(1, max_held=0)
        office = CountedTicketOffice(3, clock=self.clock)
        for user, quantity in (("ann", 0), ("ann", -2), ("ann", 1.0), ("", 1)):
            with self.subTest(user=user, quantity=quantity):
                with self.assertRaises(ValueError):
                    office.hold(user, quantity)
        self.assertEqual(office.available(), 3)
        self.assertIsNone(CountedTicketOffice(0).hold("ann", 1))


class RandomTests(unittest.TestCase):
    def check_against_brute(self, office_class, flexible, seed):
        rng = random.Random(seed)
        for _ in range(300):
            clock = FakeClock()
            tickets = [f"T{i}" for i in range(rng.randint(1, 6))]
            limit = rng.choice([None, 1, 2, 4])
            office = office_class(tickets, hold_seconds=10, max_held=limit, clock=clock)
            brute = BruteOffice(tickets, limit, clock)
            for _ in range(60):
                clock.time += rng.choice([0, 0, 1, 2, 5, 10])
                user, ticket = rng.choice("abc"), rng.choice(tickets)
                action = rng.random()
                if action < 0.65:
                    if flexible:
                        seconds = rng.randint(1, 15)
                        got = office.hold(user, ticket, seconds)
                    else:
                        seconds = 10
                        got = office.hold(user, ticket)
                    self.assertEqual(got.name, brute.hold(user, ticket, seconds))
                elif action < 0.75:
                    self.assertEqual(
                        office.buy(user, ticket).name, brute.buy(user, ticket)
                    )
                else:
                    self.assertEqual(office.available(), brute.available())
                    self.assertEqual(office.available_count(), len(brute.available()))

    def test_ticket_office(self):
        self.check_against_brute(TicketOffice, False, 88)

    def test_flexible_office(self):
        self.check_against_brute(FlexibleHoldTicketOffice, True, 89)

    def test_flexible_office_matches_when_lengths_are_equal(self):
        self.check_against_brute(FlexibleHoldTicketOffice, False, 90)

    def test_counted_office(self):
        rng = random.Random(91)
        for _ in range(300):
            clock = FakeClock()
            total = rng.randint(0, 12)
            limit = rng.choice([None, 2, 4])
            office = CountedTicketOffice(
                total, hold_seconds=10, max_held=limit, clock=clock
            )
            records = {}  # hold id -> [user, quantity, start, bought]

            def current(record):
                return not record[3] and clock.time - record[2] < 10

            def on_sale():
                return total - sum(
                    r[1] for r in records.values() if r[3] or current(r)
                )

            for _ in range(60):
                clock.time += rng.choice([0, 0, 1, 2, 5, 10])
                user = rng.choice("abc")
                action = rng.random()
                if action < 0.6:
                    quantity = rng.randint(1, 5)
                    held = sum(
                        r[1] for r in records.values() if r[0] == user and current(r)
                    )
                    allowed = quantity <= on_sale() and (
                        limit is None or held + quantity <= limit
                    )
                    hold_id = office.hold(user, quantity)
                    self.assertEqual(hold_id is not None, allowed)
                    if allowed:
                        self.assertNotIn(hold_id, records)
                        records[hold_id] = [user, quantity, clock.time, False]
                elif action < 0.8 and records:
                    hold_id = rng.choice(list(records))
                    record = records[hold_id]
                    expected = record[0] == user and current(record)
                    self.assertEqual(office.buy(user, hold_id), expected)
                    if expected:
                        record[3] = True
                else:
                    self.assertEqual(office.available(), on_sale())


class AdversarialTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()

    def test_length_must_be_an_int_or_float(self):
        flexible = FlexibleHoldTicketOffice(["A"], clock=self.clock)
        for seconds in (True, "600", Decimal(5), Fraction(5)):
            with self.subTest(seconds=seconds):
                with self.assertRaises(ValueError):
                    TicketOffice(["A"], hold_seconds=seconds)
                with self.assertRaises(ValueError):
                    CountedTicketOffice(1, hold_seconds=seconds)
                with self.assertRaises(ValueError):
                    flexible.hold("ann", "A", seconds)
        self.assertEqual(flexible.available(), {"A"})

    def test_failed_hold_does_not_lose_the_ticket(self):
        # This whole number is finite but too large to add to a float clock.
        self.clock.time = 0.5
        office = TicketOffice(["A"], hold_seconds=10**400, clock=self.clock)
        with self.assertRaises(OverflowError):
            office.hold("ann", "A")
        self.assertEqual(office.available(), {"A"})
        counted = CountedTicketOffice(3, hold_seconds=10**400, clock=self.clock)
        with self.assertRaises(OverflowError):
            counted.hold("ann", 2)
        self.assertEqual(counted.available(), 3)

    def test_counted_hold_id_must_be_an_integer(self):
        office = CountedTicketOffice(1, clock=self.clock)
        self.assertEqual(office.hold("ann", 1), 1)
        for hold_id in (True, 1.0, "1", None, [1]):
            with self.subTest(hold_id=hold_id):
                self.assertFalse(office.buy("ann", hold_id))
        self.assertTrue(office.buy("ann", 1))

    def test_one_call_releases_many_holds_around_a_purchase(self):
        for office_class in (TicketOffice, FlexibleHoldTicketOffice):
            with self.subTest(office=office_class.__name__):
                self.clock.time = 0
                office = office_class("ABCD", max_held=3, clock=self.clock)
                for ticket in "ABC":
                    office.hold("ann", ticket)
                office.buy("ann", "B")
                self.clock.time = 1
                office.hold("ann", "D")
                self.clock.time = 600
                self.assertEqual(office.available(), {"A", "C"})
                self.assertIs(office.hold("ann", "A"), Outcome.OK)
                self.assertIs(office.hold("ann", "C"), Outcome.OK)
                self.assertIs(office.hold("ann", "B"), Outcome.SOLD)

    def test_float_clock_boundary(self):
        self.clock.time = 0.5
        office = TicketOffice(["A"], clock=self.clock)
        office.hold("ann", "A")
        self.clock.time = 600.25
        self.assertEqual(office.available_count(), 0)
        self.clock.time = 600.5
        self.assertEqual(office.available_count(), 1)

    def test_look_alike_ids_are_different_tickets(self):
        office = TicketOffice(["3", "\u0663"], max_held=1, clock=self.clock)
        self.assertIs(office.hold("ann", "3"), Outcome.OK)
        self.assertEqual(office.available(), {"\u0663"})
        self.assertIs(office.hold("\u0430nn", "\u0663"), Outcome.OK)


if __name__ == "__main__":
    unittest.main()
