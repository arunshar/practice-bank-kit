import random
import unittest
from datetime import date, timedelta
from itertools import product

from solution import (
    AssignedFleet,
    FlexibleFleet,
    RentalCar,
    decide_reservations,
    parse_day,
    solve,
)

BASE = date(2024, 2, 20)  # the random ranges cross a leap day and a month end


def iso(offset):
    return (BASE + timedelta(days=offset)).isoformat()


def day_set(first, last):
    return set(range(first, last + 1))


def random_ranges(rng, count, span, longest):
    ranges = []
    for _ in range(count):
        first = rng.randrange(span)
        ranges.append((first, first + rng.randrange(longest)))
    return ranges


class SourceExample(unittest.TestCase):
    def test_text_form(self):
        text = ("3\n10 2020-10-01 2020-10-03\n11 2020-10-04 2020-10-05\n"
                "12 2020-10-02 2020-10-05\n")
        self.assertEqual(solve(text), "10 accept\n11 accept\n12 reject")


class Rules(unittest.TestCase):
    def decide(self, *ranges):
        requests = [(str(i), a, b) for i, (a, b) in enumerate(ranges)]
        return [ok for _, ok in decide_reservations(requests)]

    def test_shared_day_on_either_side_is_rejected(self):
        held = ("2026-03-10", "2026-03-12")
        self.assertEqual(self.decide(held, ("2026-03-12", "2026-03-14")), [True, False])
        self.assertEqual(self.decide(held, ("2026-03-08", "2026-03-10")), [True, False])

    def test_neighboring_days_are_accepted(self):
        self.assertEqual(
            self.decide(("2026-03-10", "2026-03-12"), ("2026-03-13", "2026-03-14"),
                        ("2026-03-08", "2026-03-09")),
            [True, True, True])

    def test_one_day_ranges(self):
        day = ("2026-03-10", "2026-03-10")
        self.assertEqual(self.decide(day, day), [True, False])

    def test_containment(self):
        self.assertEqual(self.decide(("2026-03-10", "2026-03-20"), ("2026-03-12", "2026-03-13")),
                         [True, False])
        self.assertEqual(self.decide(("2026-03-12", "2026-03-13"), ("2026-03-10", "2026-03-20")),
                         [True, False])

    def test_rejected_request_holds_nothing(self):
        self.assertEqual(
            self.decide(("2026-03-01", "2026-03-05"), ("2026-03-05", "2026-03-09"),
                        ("2026-03-06", "2026-03-09")),
            [True, False, True])

    def test_year_end(self):
        self.assertEqual(
            self.decide(("2025-12-30", "2025-12-31"), ("2026-01-01", "2026-01-02")),
            [True, True])

    def test_order_and_ids_are_kept(self):
        result = decide_reservations([("b7", "2026-05-01", "2026-05-02"),
                                      ("3", "2026-01-01", "2026-01-02")])
        self.assertEqual(result, [("b7", True), ("3", True)])

    def test_first_and_last_supported_dates(self):
        self.assertEqual(self.decide(("0001-01-01", "0001-01-01"), ("9999-12-31", "9999-12-31")),
                         [True, True])


class BadInput(unittest.TestCase):
    def test_dates(self):
        bad = ["2026-3-01", "20260301", "2026-W10-1", "2026-02-29", "2026-13-01",
               "2026-00-10", "0000-01-01", "+026-01-01", "2026-03-1x", "2026/03/01",
               "\u0662\u0660\u0662\u0666-03-01", "2026-03-01-"]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_day(text)
        self.assertEqual(parse_day("2024-03-01") - parse_day("2024-02-28"), 2)

    def test_reversed_range_and_repeated_id(self):
        with self.assertRaises(ValueError):
            decide_reservations([("1", "2026-03-02", "2026-03-01")])
        with self.assertRaises(ValueError):
            decide_reservations([("1", "2026-03-01", "2026-03-01"),
                                 ("1", "2026-04-01", "2026-04-01")])

    def test_text(self):
        for text in ["", "x", "-1", "\u0661 1 2026-01-01 2026-01-01",
                     "2\n1 2026-01-01 2026-01-01",
                     "1\n1 2026-01-01 2026-01-01\n2 2026-02-01 2026-02-01"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)
        self.assertEqual(solve("0"), "")


class Cancellation(unittest.TestCase):
    def test_exact_dates_only(self):
        car = RentalCar()
        self.assertFalse(car.cancel("2026-03-01", "2026-03-03"))
        self.assertTrue(car.request("2026-03-01", "2026-03-03"))
        self.assertFalse(car.cancel("2026-03-01", "2026-03-02"))
        self.assertFalse(car.cancel("2026-03-02", "2026-03-03"))
        self.assertFalse(car.request("2026-03-03", "2026-03-04"))
        self.assertTrue(car.cancel("2026-03-01", "2026-03-03"))
        self.assertTrue(car.request("2026-03-03", "2026-03-04"))

    def test_random_against_brute_force(self):
        rng = random.Random(1311)
        for _ in range(200):
            car, held = RentalCar(), []
            for _ in range(60):
                if held and rng.random() < 0.3:
                    first, last = rng.choice(held)
                    if rng.random() < 0.5:
                        last += 1
                    expected = (first, last) in held
                    self.assertEqual(car.cancel(iso(first), iso(last)), expected)
                    if expected:
                        held.remove((first, last))
                else:
                    [(first, last)] = random_ranges(rng, 1, 30, 5)
                    expected = all(not day_set(first, last) & day_set(*h) for h in held)
                    self.assertEqual(car.request(iso(first), iso(last)), expected)
                    if expected:
                        held.append((first, last))


class Fleets(unittest.TestCase):
    def test_lowest_free_car_and_full_fleet(self):
        steps = [(1, 2), (2, 3), (5, 6), (2, 5)]
        fixed, flexible = AssignedFleet(2), FlexibleFleet(2)
        self.assertEqual([fixed.request(iso(a), iso(b)) for a, b in steps], [1, 2, 1, None])
        self.assertEqual([flexible.request(iso(a), iso(b)) for a, b in steps],
                         [True, True, True, False])

    def test_reassignment_accepts_more(self):
        # No day needs a third car, yet with fixed choices car 1 is taken on
        # day 3 and car 2 is taken on day 2.
        steps = [(1, 1), (1, 2), (3, 3), (2, 3)]
        fixed, flexible = AssignedFleet(2), FlexibleFleet(2)
        self.assertEqual([fixed.request(iso(a), iso(b)) for a, b in steps], [1, 2, 1, None])
        self.assertEqual([flexible.request(iso(a), iso(b)) for a, b in steps], [True] * 4)

    def test_needs_at_least_one_car(self):
        for cars in (0, -1):
            with self.assertRaises(ValueError):
                AssignedFleet(cars)
            with self.assertRaises(ValueError):
                FlexibleFleet(cars)

    def test_bad_range(self):
        for fleet in (AssignedFleet(1), FlexibleFleet(1)):
            with self.assertRaises(ValueError):
                fleet.request("2026-03-02", "2026-03-01")

    def test_random_against_brute_force(self):
        rng = random.Random(1312)
        for _ in range(300):
            cars = rng.randrange(1, 4)
            fixed, flexible = AssignedFleet(cars), FlexibleFleet(cars)
            schedule = [set() for _ in range(cars)]
            load = [0] * 40
            for first, last in random_ranges(rng, 30, 25, 6):
                days = day_set(first, last)
                car = next((i for i, taken in enumerate(schedule) if not days & taken), None)
                if car is not None:
                    schedule[car] |= days
                self.assertEqual(fixed.request(iso(first), iso(last)),
                                 None if car is None else car + 1)
                fits = all(load[d] < cars for d in days)
                if fits:
                    for d in days:
                        load[d] += 1
                self.assertEqual(flexible.request(iso(first), iso(last)), fits)


class AgainstBruteForce(unittest.TestCase):
    def test_every_short_sequence_of_small_ranges(self):
        ranges = [(a, b) for a in range(5) for b in range(a, 5)]
        for chosen in product(ranges, repeat=3):
            held, expected = set(), []
            for first, last in chosen:
                ok = not held & day_set(first, last)
                if ok:
                    held |= day_set(first, last)
                expected.append(ok)
            requests = [(str(i), iso(a), iso(b)) for i, (a, b) in enumerate(chosen)]
            self.assertEqual([ok for _, ok in decide_reservations(requests)], expected, chosen)

    def test_random_long_sequences(self):
        rng = random.Random(131)
        for _ in range(300):
            held, expected, requests = set(), [], []
            for i, (first, last) in enumerate(random_ranges(rng, 50, 80, 8)):
                ok = not held & day_set(first, last)
                if ok:
                    held |= day_set(first, last)
                expected.append((str(i), ok))
                requests.append((str(i), iso(first), iso(last)))
            self.assertEqual(decide_reservations(requests), expected)


class Large(unittest.TestCase):
    def test_largest_input_with_every_request_accepted_in_reverse(self):
        count = 100_000
        requests = [(str(i), iso(i), iso(i)) for i in reversed(range(count))]
        self.assertTrue(all(ok for _, ok in decide_reservations(requests)))


class Adversarial(unittest.TestCase):
    def test_fleet_size_must_be_a_whole_number(self):
        for cars in (1.5, True, "2", None):
            for fleet in (AssignedFleet, FlexibleFleet):
                with self.subTest(cars=cars), self.assertRaises(ValueError):
                    fleet(cars)

    def test_bad_batch_is_rejected_with_non_ascii_ids(self):
        first = ("\u00e9", "2026-01-01", "2026-01-02")
        with self.assertRaises(ValueError):
            decide_reservations([first, ("2", "2026-02-30", "2026-03-01")])
        self.assertEqual(decide_reservations([first]), [("\u00e9", True)])

if __name__ == "__main__":
    unittest.main()
