import random
import unittest
from itertools import product

from solution import (
    answer_from_text,
    most_visited,
    most_visited_long_track,
    most_visited_single_trip,
)


def smallest_peak(totals):
    """totals[0] belongs to position 1."""
    return totals.index(max(totals)) + 1


def brute_runs(n, sprints):
    totals = [0] * n
    for i in range(len(sprints) - 1):
        low = min(sprints[i], sprints[i + 1])
        high = max(sprints[i], sprints[i + 1])
        for position in range(low, high + 1):
            totals[position - 1] += 1
    return smallest_peak(totals)


def brute_trip(n, sprints):
    """Walk the trip one step at a time."""
    if len(sprints) == 1:
        return 1
    totals = [0] * n
    here = sprints[0]
    totals[here - 1] += 1
    for target in sprints[1:]:
        while here != target:
            here += 1 if target > here else -1
            totals[here - 1] += 1
    return smallest_peak(totals)


BASE_CASES = [
    (5, [2, 4, 1, 3], 2),  # The source example.
    (5, [4], 1),  # The source rule for k = 1.
    (5, [5, 3], 3),
    (6, [1, 3, 5], 3),
    (4, [3, 3], 3),
    (1, [1], 1),
    (1, [1, 1, 1], 1),
    (4, [4, 4], 4),  # The last position is the only one visited.
    (4, [1, 4], 1),
    (4, [4, 1], 1),
    (5, [1, 2, 4, 5], 2),  # Positions 2 and 4 tie.
    (5, [1, 5, 5], 5),
    (3, [1, 3, 1, 3], 1),
]


class BaseTests(unittest.TestCase):
    def test_known_cases(self):
        for n, sprints, expected in BASE_CASES:
            with self.subTest(n=n, sprints=sprints):
                self.assertEqual(most_visited(n, sprints), expected)

    def test_input_is_not_changed(self):
        sprints = [2, 4, 1, 3]
        for function in (most_visited, most_visited_long_track, most_visited_single_trip):
            function(5, sprints)
            self.assertEqual(sprints, [2, 4, 1, 3])

    def test_random_against_brute_force(self):
        rng = random.Random(70)
        for _ in range(3000):
            n = rng.randint(1, 9)
            sprints = [rng.randint(1, n) for _ in range(rng.randint(1, 9))]
            with self.subTest(n=n, sprints=sprints):
                self.assertEqual(most_visited(n, sprints), brute_runs(n, sprints))

    def test_every_small_input(self):
        for n in range(1, 5):
            for k in range(1, 6):
                for sprints in product(range(1, n + 1), repeat=k):
                    expected = brute_runs(n, sprints)
                    self.assertEqual(most_visited(n, sprints), expected, (n, sprints))
                    self.assertEqual(most_visited_long_track(n, sprints), expected, (n, sprints))
                    self.assertEqual(
                        most_visited_single_trip(n, sprints), brute_trip(n, sprints), (n, sprints))

    def test_peak_at_the_last_position_of_a_large_track(self):
        n = 200_000
        self.assertEqual(most_visited(n, [1, n, n]), n)
        self.assertEqual(most_visited(n, [n - 1, n, n - 1]), n - 1)

    def test_largest_input(self):
        n = k = 200_000
        # Every run spans the whole track, so all positions tie.
        sprints = [1, n] * (k // 2)
        self.assertEqual(most_visited(n, sprints), 1)
        sprints[0] = 2  # Position 1 now misses the first run.
        self.assertEqual(most_visited(n, sprints), 2)


class LongTrackTests(unittest.TestCase):
    def test_known_cases(self):
        for n, sprints, expected in BASE_CASES:
            with self.subTest(n=n, sprints=sprints):
                self.assertEqual(most_visited_long_track(n, sprints), expected)

    def test_huge_track(self):
        n = 10**18
        self.assertEqual(most_visited_long_track(n, [n]), 1)
        self.assertEqual(most_visited_long_track(n, [n, n]), n)
        self.assertEqual(most_visited_long_track(n, [1, n, n - 5, n]), n - 5)

    def test_random_against_brute_force(self):
        rng = random.Random(71)
        for _ in range(3000):
            n = rng.randint(1, 12)
            sprints = [rng.randint(1, n) for _ in range(rng.randint(1, 9))]
            with self.subTest(n=n, sprints=sprints):
                self.assertEqual(
                    most_visited_long_track(n, sprints), brute_runs(n, sprints)
                )


class SingleTripTests(unittest.TestCase):
    def test_known_cases(self):
        cases = [
            (3, [1, 3, 1, 3], 2),
            (5, [2, 4, 1, 3], 2),
            (6, [1, 3, 5], 1),  # Each position from 1 to 5 has one visit.
            (5, [4], 1),
            (4, [3, 3], 3),
            (4, [3, 3, 3], 3),
            (5, [1, 5, 5], 1),  # Standing still adds nothing.
        ]
        for n, sprints, expected in cases:
            with self.subTest(n=n, sprints=sprints):
                self.assertEqual(most_visited_single_trip(n, sprints), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(72)
        for _ in range(3000):
            n = rng.randint(1, 9)
            sprints = [rng.randint(1, n) for _ in range(rng.randint(1, 9))]
            with self.subTest(n=n, sprints=sprints):
                self.assertEqual(
                    most_visited_single_trip(n, sprints), brute_trip(n, sprints)
                )


class ValidationTests(unittest.TestCase):
    def test_bad_values(self):
        bad = [
            (0, [1]),
            (-3, [1]),
            (True, [1]),
            (2.0, [1]),
            (5, []),
            (5, [0]),
            (5, [0, 3]),
            (5, [-1, 3]),
            (5, [3, 6]),
            (5, [6]),
            (5, [1, 2.0]),
            (5, [True, 2]),
            (5, ["1", 2]),
        ]
        for function in (most_visited, most_visited_long_track, most_visited_single_trip):
            for n, sprints in bad:
                with self.subTest(function=function.__name__, n=n, sprints=sprints):
                    with self.assertRaises(ValueError):
                        function(n, sprints)


class TextTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(answer_from_text("5 4\n2 4 1 3\n"), 2)

    def test_one_value_and_extra_spaces(self):
        self.assertEqual(answer_from_text("5 1\n4"), 1)
        self.assertEqual(answer_from_text("  5   2 \n\n 5\t3 \n"), 3)

    def test_bad_text(self):
        bad = [
            "",
            "5",
            "5 0\n",
            "5 3\n1 2",
            "5 2\n1 2 3",
            "5 2\n-1 2",
            "5 2\n+1 2",
            "5 2\n1 x",
            "5 2\n1 \u0663",  # An Arabic-Indic digit three.
            "5 1\n1_0",
            "5 2\n1 6",
        ]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    answer_from_text(text)


if __name__ == "__main__":
    unittest.main()
