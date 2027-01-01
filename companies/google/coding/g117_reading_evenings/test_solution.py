import random
import unittest
from itertools import combinations_with_replacement

from solution import (
    BookPlanner,
    evenings_needed,
    evenings_needed_with_breaks,
    reading_plan,
    shortest_equal_evening,
)

# (chapter, evening, answer)
SOURCE = [
    ([3, 2, 1], [2, 5, 3, 3], 3),
    ([5, 8, 5], [9, 4, 5, 3, 8], -1),
]
OTHERS = [
    ([4, 4], [8], 1),
    ([4, 4], [7, 4], 2),
    ([1], [0, 0, 1, 9], 3),
    ([2, 2], [3, 1], -1),
    ([6], [5, 5, 5], -1),
    ([2, 3, 4], [2, 3, 4], 3),
    ([2, 3, 4], [2, 3, 3], -1),
    ([1, 1, 1], [3, 5, 5], 1),
    ([1, 5, 1], [4, 4, 4], -1),
    ([], [5], 0),
    ([], [], 0),
    ([1], [], -1),
]


def brute_plans(chapter, evening, count):
    """Yield every way to put the chapters, in order, into the first evenings."""
    total = len(chapter)
    if count == 0:
        if total == 0:
            yield []
        return
    for cuts in combinations_with_replacement(range(total + 1), count - 1):
        edges = (0, *cuts, total)
        parts = [chapter[a:b] for a, b in zip(edges, edges[1:])]
        if all(sum(part) <= minutes for part, minutes in zip(parts, evening)):
            yield parts


def brute(chapter, evening):
    """Return the fewest evenings over all plans, without assuming a strategy."""
    for count in range(len(evening) + 1):
        if any(True for _ in brute_plans(chapter, evening, count)):
            return count
    return -1


def brute_breaks(chapter, evening):
    """Read one minute at a time."""
    minutes = [number for number, length in enumerate(evening, 1) for _ in range(length)]
    need = sum(chapter)
    if need == 0:
        return 0
    return minutes[need - 1] if need <= len(minutes) else -1


def random_case(rng):
    chapter = [rng.randint(1, 5) for _ in range(rng.randint(0, 6))]
    evening = [rng.randint(0, 9) for _ in range(rng.randint(0, 6))]
    return chapter, evening


class BaseTests(unittest.TestCase):
    def test_source_examples(self):
        for chapter, evening, answer in SOURCE:
            self.assertEqual(evenings_needed(chapter, evening), answer)

    def test_other_cases(self):
        for chapter, evening, answer in OTHERS:
            with self.subTest(chapter=chapter, evening=evening):
                self.assertEqual(evenings_needed(chapter, evening), answer)

    def test_bad_input(self):
        planner = BookPlanner([1])
        for bad in (-1, 1.0, True, "1", None):
            with self.subTest(bad=bad):
                for function in (
                    evenings_needed, reading_plan, evenings_needed_with_breaks
                ):
                    with self.assertRaises(ValueError):
                        function([1, bad], [9, 9])
                    with self.assertRaises(ValueError):
                        function([1], [9, bad])
                with self.assertRaises(ValueError):
                    shortest_equal_evening([1, bad], 2)
                with self.assertRaises(ValueError):
                    planner.evenings_needed([9, bad])
        for call in (
            lambda: evenings_needed([0], [1]),
            lambda: BookPlanner([2, 0]),
            lambda: shortest_equal_evening([1], 0),
            lambda: shortest_equal_evening([1], True),
        ):
            with self.assertRaises(ValueError):
                call()

    def test_input_is_not_changed(self):
        chapter, evening = [3, 2, 1], [2, 5, 3, 3]
        evenings_needed(chapter, evening)
        reading_plan(chapter, evening)
        self.assertEqual((chapter, evening), ([3, 2, 1], [2, 5, 3, 3]))

    def test_enough_minutes_in_total_is_not_enough(self):
        # 19 minutes are planned for 14 minutes of reading, but the second
        # chapter does not fit in either gap.
        self.assertEqual(evenings_needed([7, 7], [13, 6]), -1)
        self.assertEqual(evenings_needed([7, 7], [13, 6, 0, 7]), 4)
        self.assertEqual(reading_plan([7, 7], [13, 6, 0, 7]), [[0], [], [], [1]])
        self.assertEqual(BookPlanner([7, 7]).evenings_needed([13, 6, 0, 7]), 4)

    def test_very_large_minutes_are_exact(self):
        huge = 10**30
        for evening, answer in [([huge, 1], 2), ([huge + 1], 1), ([huge - 1, huge], -1)]:
            self.assertEqual(evenings_needed([huge, 1], evening), answer)
            self.assertEqual(BookPlanner([huge, 1]).evenings_needed(evening), answer)
        self.assertEqual(shortest_equal_evening([huge, 1], 1), huge + 1)
        self.assertEqual(shortest_equal_evening([huge, 1], 2), huge)

    def test_large_input(self):
        size = 50_000
        self.assertEqual(evenings_needed([1] * size, [1] * size), size)
        self.assertEqual(evenings_needed([1] * size, [0] * size + [size]), size + 1)
        self.assertEqual(evenings_needed([2] * size, [1] * size), -1)

    def test_random_against_every_plan(self):
        rng = random.Random(117)
        seen = {True: 0, False: 0}
        for _ in range(1500):
            chapter, evening = random_case(rng)
            expected = brute(chapter, evening)
            seen[expected == -1] += 1
            self.assertEqual(evenings_needed(chapter, evening), expected, (chapter, evening))
            self.assertEqual(
                BookPlanner(chapter).evenings_needed(evening), expected, (chapter, evening)
            )
        self.assertGreater(min(seen.values()), 300)


class PlanTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(reading_plan([3, 2, 1], [2, 5, 3, 3]), [[], [0, 1], [2]])
        self.assertIsNone(reading_plan([5, 8, 5], [9, 4, 5, 3, 8]))

    def test_empty(self):
        self.assertEqual(reading_plan([], [5]), [])
        self.assertEqual(reading_plan([], []), [])
        self.assertIsNone(reading_plan([1], []))

    def test_random(self):
        rng = random.Random(1170)
        for _ in range(1000):
            chapter, evening = random_case(rng)
            plan = reading_plan(chapter, evening)
            count = evenings_needed(chapter, evening)
            if count == -1:
                self.assertIsNone(plan)
                continue
            self.assertEqual(len(plan), count)
            self.assertEqual(sum(plan, []), list(range(len(chapter))))
            for number, part in enumerate(plan):
                used = sum(chapter[k] for k in part)
                self.assertLessEqual(used, evening[number])
                following = sum(len(p) for p in plan[: number + 1])
                if following < len(chapter):  # The next chapter did not fit tonight.
                    self.assertGreater(used + chapter[following], evening[number])


class BreakTests(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(evenings_needed_with_breaks([3, 2, 1], [2, 5, 3, 3]), 2)
        self.assertEqual(evenings_needed_with_breaks([5, 8, 5], [9, 4, 5, 3, 8]), 3)
        self.assertEqual(evenings_needed_with_breaks([6], [5, 0, 1]), 3)
        self.assertEqual(evenings_needed_with_breaks([6], [5, 0]), -1)
        self.assertEqual(evenings_needed_with_breaks([], [5]), 0)

    def test_random(self):
        rng = random.Random(11)
        for _ in range(800):
            chapter, evening = random_case(rng)
            self.assertEqual(
                evenings_needed_with_breaks(chapter, evening),
                brute_breaks(chapter, evening),
                (chapter, evening),
            )


class EqualEveningTests(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(shortest_equal_evening([5, 8, 5], 1), 18)
        self.assertEqual(shortest_equal_evening([5, 8, 5], 2), 13)
        self.assertEqual(shortest_equal_evening([5, 8, 5], 3), 8)
        self.assertEqual(shortest_equal_evening([5, 8, 5], 9), 8)
        self.assertEqual(shortest_equal_evening([3, 2, 1], 2), 3)
        self.assertEqual(shortest_equal_evening([], 4), 0)

    def test_random(self):
        rng = random.Random(7)
        for _ in range(400):
            chapter, _ = random_case(rng)
            evenings = rng.randint(1, 4)
            expected = next(
                minutes
                for minutes in range(sum(chapter) + 1)
                if brute(chapter, [minutes] * evenings) != -1
            )
            self.assertEqual(
                shortest_equal_evening(chapter, evenings), expected, (chapter, evenings)
            )


if __name__ == "__main__":
    unittest.main()
