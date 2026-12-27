"""Tests for w030. They import only public names from solution."""

import itertools
import random
import unittest

from solution import (
    min_instructions,
    min_instructions_cross_check,
    run_program,
    shortest_program,
    work_counts,
)

EXAMPLES = {0: 0, 1: 1, 2: 4, 3: 2, 4: 5, 5: 7, 6: 5}
BAD_TARGETS = (-1, -6, True, False, 3.0, "3", None)


def every_short_program(longest):
    """Map each position to its fewest instructions, with no position limit.

    All programs of up to `longest` letters are covered. Programs that lead to
    the same position and speed are merged.
    """
    best = {0: 0}
    seen = {(0, 1)}
    layer = [(0, 1)]
    for length in range(1, longest + 1):
        following = []
        for position, speed in layer:
            for state in (
                (position + speed, speed * 2),
                (position, -1 if speed > 0 else 1),
            ):
                if state not in seen:
                    seen.add(state)
                    following.append(state)
                    best.setdefault(state[0], length)
        layer = following
    return best


def cheapest_run_sets(longest_run):
    """Map each distance to its cheapest set of runs.

    Each run length from 1 to longest_run is used at most twice, on one side.
    Empty runs fill the gap when the two sides have uneven numbers of runs.
    The notes in solution.md say why this is enough for targets below 1024.
    """
    table = {(0, 0): 0}  # (distance, right runs minus left runs) -> weight
    for run in range(1, longest_run + 1):
        grown = {}
        for (distance, balance), weight in table.items():
            for copies in range(-2, 3):
                key = (distance + copies * (2**run - 1), balance + copies)
                value = weight + abs(copies) * (run + 1)
                if value < grown.get(key, value + 1):
                    grown[key] = value
        table = grown
    best = {}
    for (distance, balance), weight in table.items():
        if distance > 0:
            # Right runs minus left runs must be 0 or 1 in a real program.
            cost = weight + max(balance - 1, -balance) - 1
            if cost < best.get(distance, cost + 1):
                best[distance] = cost
    return best


class RunProgramTest(unittest.TestCase):
    def test_known_programs(self):
        cases = {
            "": (0, 1),
            "A": (1, 2),
            "R": (0, -1),
            "RR": (0, 1),
            "AA": (3, 4),
            "AAR": (3, -1),
            "AARR": (3, 1),
            "AAARA": (6, -2),
            "ARAAA": (-6, -8),
            "AARARAA": (5, 4),
        }
        for program, expected in cases.items():
            with self.subTest(program=program):
                self.assertEqual(run_program(program), expected)

    def test_bad_programs(self):
        for program in ("a", "AXR", "A R", None, 5, ["A"]):
            with self.subTest(program=program):
                with self.assertRaises(ValueError):
                    run_program(program)


class MinimumTest(unittest.TestCase):
    def test_examples(self):
        for target, expected in EXAMPLES.items():
            with self.subTest(target=target):
                self.assertEqual(min_instructions(target), expected)
                self.assertEqual(min_instructions_cross_check(target), expected)

    def test_all_accelerate_targets(self):
        for n in range(1, 15):
            self.assertEqual(min_instructions(2**n - 1), n)
            self.assertEqual(shortest_program(2**n - 1), "A" * n)

    def test_bad_targets(self):
        functions = (
            min_instructions,
            min_instructions_cross_check,
            shortest_program,
            work_counts,
        )
        for function in functions:
            for target in BAD_TARGETS:
                with self.subTest(function=function.__name__, target=target):
                    with self.assertRaises(ValueError):
                        function(target)

    def test_against_every_short_program(self):
        longest = 16
        best = every_short_program(longest)
        for target in range(130):
            with self.subTest(target=target):
                answer = min_instructions(target)
                if target in best:
                    self.assertEqual(answer, best[target])
                    self.assertEqual(
                        min_instructions_cross_check(target), best[target]
                    )
                else:
                    self.assertGreater(answer, longest)
        self.assertTrue(all(target in best for target in range(40)))

    def test_every_target_below_1024(self):
        best = cheapest_run_sets(10)
        for target in range(1, 1024):
            self.assertEqual(min_instructions(target), best[target], target)

    def test_random_targets_two_methods(self):
        rng = random.Random(818)
        for _ in range(60):
            target = rng.randint(1, 3000)
            self.assertEqual(
                min_instructions(target),
                min_instructions_cross_check(target),
                target,
            )

    def test_targets_next_to_powers_of_two(self):
        # The bit length changes here, so an off-by-one opening shows up.
        for n in range(2, 13):
            for target in (2**n - 2, 2**n - 1, 2**n, 2**n + 1):
                with self.subTest(target=target):
                    self.assertEqual(
                        min_instructions(target), min_instructions_cross_check(target)
                    )

    def test_double_reverse_is_needed(self):
        # "AARRA" and "ARRAA" reach 4 in five steps, and nothing shorter does.
        self.assertEqual(min_instructions(4), 5)
        self.assertIn("RR", shortest_program(4))
        for program_length in range(5):
            for letters in itertools.product("AR", repeat=program_length):
                self.assertNotEqual(run_program("".join(letters))[0], 4)

    def test_largest_practice_target(self):
        self.assertEqual(min_instructions(10_000), 45)
        self.assertEqual(min_instructions_cross_check(10_000), 45)


class ProgramTest(unittest.TestCase):
    def test_program_lands_and_is_shortest(self):
        rng = random.Random(30)
        targets = list(range(200)) + [rng.randint(200, 10_000) for _ in range(60)]
        for target in targets:
            with self.subTest(target=target):
                program = shortest_program(target)
                self.assertEqual(run_program(program)[0], target)
                self.assertEqual(len(program), min_instructions(target))

    def test_empty_program_for_zero(self):
        self.assertEqual(shortest_program(0), "")


class WorkCountTest(unittest.TestCase):
    def test_counts_are_positive(self):
        for target in range(20):
            first, second = work_counts(target)
            self.assertGreaterEqual(first, 1)
            self.assertGreaterEqual(second, 1)

    def test_start_and_target_are_both_counted(self):
        self.assertGreaterEqual(work_counts(1)[1], 2)

    def test_second_method_stores_more_on_larger_targets(self):
        for target in (100, 1000, 5000):
            first, second = work_counts(target)
            self.assertLess(first, second)


if __name__ == "__main__":
    unittest.main()
