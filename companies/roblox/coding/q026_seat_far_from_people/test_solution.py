import itertools
import random
import unittest

from solution import (
    best_seat,
    max_distance_circular,
    max_distance_sparse,
    max_distance_to_closest,
    seat_people,
)


def brute(seats, circular=False):
    """(best distance, smallest best index), by checking every pair."""
    n = len(seats)
    people = [i for i in range(n) if seats[i] == 1]
    best = (0, -1)
    for s in range(n):
        if seats[s] == 1:
            continue
        gaps = [abs(s - p) for p in people]
        if circular:
            gaps = [min(g, n - g) for g in gaps]
        if min(gaps) > best[0]:
            best = (min(gaps), s)
    return best


def brute_seat_people(seats, count):
    row, taken = list(seats), []
    for _ in range(count):
        seat = brute(row)[1]
        row[seat] = 1
        taken.append(seat)
    return taken


def positions(seats):
    return [i for i, value in enumerate(seats) if value == 1]


# seats, distance, smallest best seat
EXAMPLES = [
    ([0, 0, 1, 0, 0, 0, 0, 1], 2, 0),
    ([1, 0, 0, 0, 0, 0, 1, 0, 0], 3, 3),
    ([1, 0, 0, 0, 0, 0], 5, 5),
    ([0, 0, 0, 1, 0, 1], 3, 0),
    ([0, 1], 1, 0),
]

ROW_FUNCTIONS = [
    max_distance_to_closest,
    best_seat,
    max_distance_circular,
    lambda seats: seat_people(seats, 0),
]


class Examples(unittest.TestCase):
    def test_distance(self):
        for seats, distance, _ in EXAMPLES:
            self.assertEqual(max_distance_to_closest(seats), distance)

    def test_seat(self):
        for seats, _, seat in EXAMPLES:
            self.assertEqual(best_seat(seats), seat)

    def test_circular(self):
        self.assertEqual(max_distance_circular([1, 0, 0, 0, 0, 0]), 3)
        self.assertEqual(max_distance_circular([0, 0, 0, 1, 0, 1]), 2)

    def test_sparse(self):
        self.assertEqual(
            max_distance_sparse(1_000_000_000, [900_000_000, 100]), 449_999_950
        )

    def test_seat_people(self):
        self.assertEqual(seat_people([0, 0, 1, 0, 0, 0, 0, 1], 3), [0, 4, 1])


class EdgeCases(unittest.TestCase):
    def test_two_seats(self):
        self.assertEqual(max_distance_to_closest([1, 0]), 1)
        self.assertEqual(best_seat([1, 0]), 1)
        self.assertEqual(max_distance_circular([0, 1]), 1)
        self.assertEqual(max_distance_sparse(2, [1]), 1)

    def test_even_and_odd_gaps(self):
        self.assertEqual(max_distance_to_closest([1, 0, 1]), 1)
        self.assertEqual(max_distance_to_closest([1, 0, 0, 1]), 1)
        self.assertEqual(max_distance_to_closest([1, 0, 0, 0, 1]), 2)

    def test_ties_take_the_smallest_index(self):
        self.assertEqual(best_seat([1, 0, 0, 1]), 1)  # inside one gap
        self.assertEqual(best_seat([1, 0, 1, 0, 1]), 1)  # between two gaps
        self.assertEqual(best_seat([0, 1, 0]), 0)  # between the two ends
        self.assertEqual(best_seat([1, 0, 0, 0, 1, 0, 0]), 2)  # middle, end

    def test_no_person_or_no_empty_seat(self):
        for seats in ([], [0], [1], [0, 0, 0], [1, 1, 1]):
            for function in ROW_FUNCTIONS:
                with self.assertRaises(ValueError):
                    function(seats)

    def test_bad_values(self):
        for bad in (2, -1, True, 1.0, "1", None):
            for function in ROW_FUNCTIONS:
                with self.assertRaises(ValueError):
                    function([0, 1, bad])

    def test_sparse_bad_input(self):
        cases = [
            (5, []),
            (3, [0, 1, 2]),
            (0, []),
            (-1, []),
            (5, [-1]),
            (5, [5]),
            (5, [1, 1]),
            (5, [3, 1, 3]),
            (5, [True]),
            (5, [1.0]),
            (5, ["1"]),
            (5.0, [1]),
            (True, []),
        ]
        for num_seats, occupied in cases:
            with self.assertRaises(ValueError):
                max_distance_sparse(num_seats, occupied)

    def test_seat_people_count(self):
        seats = [0, 1, 0, 0]
        self.assertEqual(seat_people(seats, 0), [])
        self.assertEqual(seat_people(seats, 3), [3, 0, 2])
        for bad in (-1, 4, 1.0, True, "1", None):
            with self.assertRaises(ValueError):
                seat_people(seats, bad)

    def test_inputs_are_not_changed(self):
        seats = [0, 0, 1, 0]
        for function in ROW_FUNCTIONS:
            function(seats)
        seat_people(seats, 3)
        self.assertEqual(seats, [0, 0, 1, 0])
        occupied = [4, 1]
        max_distance_sparse(9, occupied)
        self.assertEqual(occupied, [4, 1])

    def test_values_that_only_look_like_seats(self):
        for bad in ("\u0661", "\u0660", -0.0, 1 + 0j, [1]):
            for function in ROW_FUNCTIONS:
                with self.assertRaises(ValueError):
                    function([0, 1, bad])

    def test_gaps_that_grow_from_left_to_right(self):
        # Inner widths 2, 3, 4 and 5, so the best gap is found last.
        seats = [1, 0, 1, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 1]
        self.assertEqual(best_seat(seats), 7)
        self.assertEqual(seat_people(seats, 10), brute_seat_people(seats, 10))

    def test_round_table_gap_across_the_end(self):
        # Only the gap from seat 5 around to seat 2 is wide.
        self.assertEqual(max_distance_circular([0, 0, 1, 0, 0, 1, 0, 0]), 2)
        self.assertEqual(max_distance_circular([0, 0, 0, 1, 1, 0, 0, 0]), 3)

    def test_large_row(self):
        n = 100_000
        seats = [1] + [0] * (n - 1)
        self.assertEqual(max_distance_to_closest(seats), n - 1)
        self.assertEqual(best_seat(seats), n - 1)
        self.assertEqual(max_distance_circular(seats), n // 2)
        self.assertEqual(sorted(seat_people(seats, n - 1)), list(range(1, n)))


class AgainstBruteForce(unittest.TestCase):
    def check(self, seats, count):
        distance, seat = brute(seats)
        self.assertEqual(max_distance_to_closest(seats), distance, seats)
        self.assertEqual(best_seat(seats), seat, seats)
        self.assertEqual(max_distance_circular(seats), brute(seats, True)[0], seats)
        self.assertEqual(seat_people(seats, count), brute_seat_people(seats, count))

    def test_every_short_row(self):
        for n in range(2, 10):
            for seats in itertools.product((0, 1), repeat=n):
                if 0 < sum(seats) < n:
                    self.check(list(seats), n - sum(seats))
                    self.assertEqual(
                        max_distance_sparse(n, positions(seats)), brute(seats)[0]
                    )

    def test_random_rows(self):
        rng = random.Random(26)
        for _ in range(400):
            n = rng.randint(2, 40)
            occupied = rng.sample(range(n), rng.randint(1, max(1, n // 4)))
            seats = [1 if i in occupied else 0 for i in range(n)]
            self.check(seats, rng.randint(0, n - len(occupied)))
            self.assertEqual(max_distance_sparse(n, occupied), brute(seats)[0])

    def test_mirror_and_rotation(self):
        rng = random.Random(849)
        for _ in range(100):
            n = rng.randint(2, 300)
            people = set(rng.sample(range(n), rng.randint(1, n - 1)))
            seats = [1 if i in people else 0 for i in range(n)]
            self.assertEqual(
                max_distance_to_closest(seats), max_distance_to_closest(seats[::-1])
            )
            turn = rng.randrange(n)
            self.assertEqual(
                max_distance_circular(seats),
                max_distance_circular(seats[turn:] + seats[:turn]),
            )


if __name__ == "__main__":
    unittest.main()
