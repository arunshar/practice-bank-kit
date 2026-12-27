import random
import unittest
from functools import lru_cache

from solution import (
    RoomFeed,
    max_boxes,
    max_boxes_two_doors,
    max_total_from_capacities,
    max_total_height,
    placement_plan,
)

# boxes, warehouse, largest count, largest total height
CASES = [
    ([2, 5, 3, 1], [4, 6, 2, 3], 3, 6),
    ([1, 2, 3], [3, 3], 2, 5),
    ([1, 2, 3], [2, 3], 2, 3),
    ([4], [5, 3, 6], 1, 4),
    ([9, 8], [3, 5], 0, 0),
    ([], [3], 0, 0),
    ([3], [], 0, 0),
    ([], [], 0, 0),
    ([3], [3], 1, 3),  # Equal heights fit.
    ([4], [3], 0, 0),
    ([1], [1], 1, 1),
    ([2, 2, 2], [2, 2], 2, 4),
    ([5, 5, 1], [1, 9, 9], 1, 1),  # A low first room limits every room.
    ([7, 6, 5, 1], [6, 5, 1], 3, 12),
]


def push_brute(boxes, warehouse, two_doors=False):
    """Try every push sequence. Return (largest count, largest total)."""
    n, m = len(boxes), len(warehouse)

    @lru_cache(maxsize=None)
    def best(used, full):
        count = total = 0
        for j in range(n):
            if used >> j & 1:
                continue
            paths = [range(m)]
            if two_doors:
                paths.append(range(m - 1, -1, -1))
            for path in paths:
                for i in path:
                    if full >> i & 1 or boxes[j] > warehouse[i]:
                        break
                    c, t = best(used | 1 << j, full | 1 << i)
                    count = max(count, c + 1)
                    total = max(total, t + boxes[j])
        return count, total

    return best(0, 0)


def assign_brute(boxes, capacities):
    """Largest total when each capacity takes at most one box."""
    if not capacities:
        return 0
    best = assign_brute(boxes, capacities[1:])
    for j, box in enumerate(boxes):
        if box <= capacities[0]:
            rest = boxes[:j] + boxes[j + 1:]
            best = max(best, box + assign_brute(rest, capacities[1:]))
    return best


def random_heights(rng, longest, tallest):
    return [rng.randint(1, tallest) for _ in range(rng.randint(0, longest))]


class WarehouseTests(unittest.TestCase):
    def check_plan(self, boxes, warehouse, expected_total):
        plan = placement_plan(boxes, warehouse)
        supply = list(boxes)
        full = set()
        for box, room in plan:
            self.assertIn(box, supply)
            supply.remove(box)
            self.assertTrue(0 <= room < len(warehouse))
            for i in range(room + 1):
                self.assertNotIn(i, full)
                self.assertLessEqual(box, warehouse[i])
            full.add(room)
        self.assertEqual(sum(box for box, _ in plan), expected_total)

    def test_cases(self):
        for boxes, warehouse, count, total in CASES:
            with self.subTest(boxes=boxes, warehouse=warehouse):
                self.assertEqual(max_boxes(boxes, warehouse), count)
                self.assertEqual(max_total_height(boxes, warehouse), total)
                self.check_plan(boxes, warehouse, total)

    def test_source_practice_case(self):
        self.assertEqual(max_total_from_capacities([1, 2, 3], [2, 3]), 5)
        self.assertEqual(max_total_from_capacities([1, 2, 3], [3, 2]), 5)
        # The same numbers as raw rooms behave differently.
        self.assertEqual(max_total_height([1, 2, 3], [2, 3]), 3)
        self.assertEqual(max_total_from_capacities([9, 8], [2, 3]), 0)
        self.assertEqual(max_total_from_capacities([], [2]), 0)
        self.assertEqual(max_total_from_capacities([2], []), 0)

    def test_two_doors_cases(self):
        self.assertEqual(max_boxes([4, 4, 1], [5, 1, 4]), 2)
        self.assertEqual(max_boxes_two_doors([4, 4, 1], [5, 1, 4]), 3)
        self.assertEqual(max_boxes_two_doors([2], [1, 2]), 1)
        self.assertEqual(max_boxes_two_doors([2], [2]), 1)
        self.assertEqual(max_boxes_two_doors([2, 2], [2]), 1)
        self.assertEqual(max_boxes_two_doors([3], [2, 9, 2]), 0)
        self.assertEqual(max_boxes_two_doors([], [1]), 0)
        self.assertEqual(max_boxes_two_doors([1], []), 0)

    def test_room_feed_steps(self):
        feed = RoomFeed([1, 2, 3, 3])
        self.assertEqual(feed.total(), 0)
        self.assertEqual(feed.offer(3), 3)
        self.assertEqual(feed.offer(9), 3)
        self.assertEqual(feed.offer(1), 1)
        self.assertIsNone(feed.offer(1))
        self.assertEqual(feed.offer(3), 2)
        self.assertIsNone(feed.offer(9))
        self.assertEqual(feed.total(), 9)
        self.assertIsNone(RoomFeed([]).offer(5))

    def test_bad_heights(self):
        two_lists = (
            max_boxes,
            max_total_height,
            max_total_from_capacities,
            placement_plan,
            max_boxes_two_doors,
        )
        for bad in (0, -1, 1.5, True, "2"):
            for function in two_lists:
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function([1, bad], [3, 3])
                    with self.assertRaises(ValueError):
                        function([1], [3, bad])
            with self.assertRaises(ValueError):
                RoomFeed([bad])
            feed = RoomFeed([1])
            with self.assertRaises(ValueError):
                feed.offer(bad)
            self.assertEqual(feed.total(), 0)

    def test_inputs_are_not_changed(self):
        boxes, rooms = [2, 5, 3, 1], [4, 6, 2, 3]
        for function in (
            max_boxes,
            max_total_height,
            max_total_from_capacities,
            placement_plan,
            max_boxes_two_doors,
        ):
            function(boxes, rooms)
        RoomFeed(boxes).offer(3)
        self.assertEqual(boxes, [2, 5, 3, 1])
        self.assertEqual(rooms, [4, 6, 2, 3])

    def test_random_against_every_push_sequence(self):
        rng = random.Random(1564)
        for _ in range(500):
            tallest = rng.choice([2, 4, 7])
            boxes = random_heights(rng, 4, tallest)
            rooms = random_heights(rng, 5, tallest)
            with self.subTest(boxes=boxes, rooms=rooms):
                count, total = push_brute(boxes, rooms)
                self.assertEqual(max_boxes(boxes, rooms), count)
                self.assertEqual(max_total_height(boxes, rooms), total)
                self.check_plan(boxes, rooms, total)
                # The tallest packing also holds the most boxes.
                self.assertEqual(len(placement_plan(boxes, rooms)), count)
                both, _ = push_brute(boxes, rooms, two_doors=True)
                self.assertEqual(max_boxes_two_doors(boxes, rooms), both)

    def test_random_capacities_in_any_order(self):
        rng = random.Random(19)
        for _ in range(400):
            boxes = random_heights(rng, 5, 6)
            capacities = random_heights(rng, 4, 7)
            with self.subTest(boxes=boxes, capacities=capacities):
                feed = RoomFeed(boxes)
                for seen, capacity in enumerate(capacities, 1):
                    before = feed.total()
                    given = feed.offer(capacity)
                    self.assertEqual(feed.total(), before + (given or 0))
                    if given is not None:
                        self.assertLessEqual(given, capacity)
                    # The sum is the best one after every single offer.
                    best = assign_brute(boxes, capacities[:seen])
                    self.assertEqual(feed.total(), best)
                self.assertEqual(
                    max_total_from_capacities(boxes, capacities),
                    assign_brute(boxes, capacities),
                )

    def test_deep_low_room_and_valley(self):
        # Only the last room is low, so it must take the short box.
        self.assertEqual(max_boxes([5, 1, 5], [5, 5, 1]), 3)
        self.assertEqual(max_total_height([5, 1, 5], [5, 5, 1]), 11)
        # A low middle room splits the row between the two doors.
        self.assertEqual(max_boxes_two_doors([6, 6, 6, 6, 1], [6, 6, 1, 6, 6]), 5)
        self.assertEqual(max_boxes_two_doors([6] * 5, [6, 6, 1, 6, 6]), 4)
        self.assertEqual(max_boxes([6] * 5, [6, 6, 1, 6, 6]), 2)

    def test_feed_agrees_with_the_batch_method_at_scale(self):
        rng = random.Random(190)
        boxes = [rng.randint(1, 500) for _ in range(5000)]
        capacities = [rng.randint(1, 600) for _ in range(5000)]
        expected = max_total_from_capacities(boxes, capacities)
        for order in (capacities, sorted(capacities), sorted(capacities)[::-1]):
            feed = RoomFeed(boxes)
            given = [box for box in map(feed.offer, order) if box is not None]
            self.assertEqual((feed.total(), sum(given)), (expected, expected))

    def test_large_inputs(self):
        n = 100_000
        climb = list(range(1, n + 1))
        fall = climb[::-1]
        self.assertEqual(max_boxes(climb, fall), n)
        self.assertEqual(max_boxes(climb, climb), 1)
        self.assertEqual(max_total_height(climb, fall), n * (n + 1) // 2)
        self.assertEqual(max_boxes_two_doors(climb, climb), n)
        self.assertEqual(len(placement_plan(climb, fall)), n)
        feed = RoomFeed(climb)
        for _ in range(n):
            feed.offer(n)
        self.assertIsNone(feed.offer(n))
        self.assertEqual(feed.total(), n * (n + 1) // 2)


if __name__ == "__main__":
    unittest.main()
