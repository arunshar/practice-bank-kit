import random
import unittest

from solution import (
    Box,
    ExplorationReport,
    explore,
    max_candies,
    max_candies_from_arrays,
    max_candies_remote_keys,
)


def brute_force(boxes, start_ids, remote=False):
    """Scan every box again and again until a full pass opens nothing."""
    found, held, opened = set(start_ids), set(), set()
    changed = True
    while changed:
        changed = False
        for box in boxes:
            i = box.box_id
            if i in opened:
                continue
            by_key = i in held and (remote or i in found)
            if by_key or (i in found and box.is_open):
                opened.add(i)
                held.update(box.keys)
                found.update(box.children)
                changed = True
    total = sum(b.candies for b in boxes if b.box_id in opened)
    return total, opened, found - opened


EXAMPLE_1 = [
    Box(1, 5, keys=(3,), children=(2, 3), is_open=True),
    Box(2, 4),
    Box(3, 7, keys=(2,)),
]
EXAMPLE_2 = [
    Box(1, 1, keys=(9,), children=(2,), is_open=True),
    Box(2, 2, is_open=True),
    Box(9, 50),
]


class ExampleTests(unittest.TestCase):
    def test_example_1_key_for_box_seen_earlier(self):
        self.assertEqual(max_candies(EXAMPLE_1, [1]), 16)
        self.assertEqual(explore(EXAMPLE_1, [1]), ExplorationReport(16, (1, 3, 2), ()))

    def test_example_2_key_without_the_box(self):
        self.assertEqual(max_candies(EXAMPLE_2, [1]), 3)
        self.assertEqual(max_candies_remote_keys(EXAMPLE_2, [1]), 53)

    def test_example_3_box_holds_its_own_key(self):
        boxes = [Box(1, 6, children=(2,), is_open=True), Box(2, 10, keys=(2,))]
        self.assertEqual(explore(boxes, [1]), ExplorationReport(6, (1,), (2,)))

    def test_example_4_arrays(self):
        got = max_candies_from_arrays(
            [1, 0, 1, 0], [3, 8, 2, 20], [[], [], [1], []], [[1, 2], [3], [], []], [0]
        )
        self.assertEqual(got, 13)


class EdgeTests(unittest.TestCase):
    def test_nothing_to_open(self):
        self.assertEqual(max_candies([], []), 0)
        self.assertEqual(max_candies([Box(1, 5, is_open=True)], []), 0)

    def test_locked_start_box(self):
        self.assertEqual(explore([Box(1, 5)], [1]), ExplorationReport(0, (), (1,)))

    def test_start_box_unlocked_by_another_start_box(self):
        boxes = [Box(1, 5), Box(2, 1, keys=(1,), is_open=True)]
        self.assertEqual(max_candies(boxes, [1, 2]), 6)

    def test_key_arrives_before_the_box(self):
        boxes = [
            Box(1, 1, keys=(3,), children=(2,), is_open=True),
            Box(2, 1, children=(3,), is_open=True),
            Box(3, 9),
        ]
        self.assertEqual(max_candies(boxes, [1]), 11)

    def test_two_locked_boxes_hold_each_others_keys(self):
        boxes = [
            Box(1, 1, children=(2, 3), is_open=True),
            Box(2, 9, keys=(3,)),
            Box(3, 9, keys=(2,)),
        ]
        self.assertEqual(explore(boxes, [1]), ExplorationReport(1, (1,), (2, 3)))

    def test_open_box_inside_locked_box_stays_out_of_reach(self):
        boxes = [
            Box(1, 1, children=(2,), is_open=True),
            Box(2, 5, children=(3,)),
            Box(3, 9, is_open=True),
        ]
        self.assertEqual(explore(boxes, [1]), ExplorationReport(1, (1,), (2,)))

    def test_open_box_never_found(self):
        boxes = [Box(1, 1, is_open=True), Box(2, 9, is_open=True)]
        self.assertEqual(max_candies(boxes, [1]), 1)
        self.assertEqual(max_candies_remote_keys(boxes, [1]), 1)

    def test_cycle_duplicates_and_shared_child_count_once(self):
        boxes = [
            Box(1, 1, keys=(3, 3, 1), children=(2, 3, 3), is_open=True),
            Box(2, 2, keys=(3,), children=(1, 3), is_open=True),
            Box(3, 4, children=(1, 3)),
        ]
        self.assertEqual(max_candies(boxes, [1, 1]), 7)
        self.assertEqual(max_candies_remote_keys(boxes, [1, 1]), 7)

    def test_opening_order(self):
        boxes = [
            Box(5, 0, children=(7, 6), is_open=True),
            Box(6, 0, is_open=True),
            Box(7, 0, is_open=True),
            Box(8, 0, is_open=True),
        ]
        self.assertEqual(explore(boxes, [5, 8]).opened, (5, 8, 7, 6))

    def test_deep_chain(self):
        n = 20000
        boxes = [
            Box(i, 1, (i + 1,) if i + 1 < n else (), (i + 1,) if i + 1 < n else (), i == 0)
            for i in range(n)
        ]
        self.assertEqual(max_candies(boxes, [0]), n)

    def test_iterators_are_accepted_and_boxes_are_reusable(self):
        self.assertEqual(max_candies(iter(EXAMPLE_1), iter([1])), 16)
        self.assertEqual(max_candies(EXAMPLE_1, [1]), 16)

    def test_box_copies_its_lists(self):
        children = [2]
        box = Box(1, 1, children=children, is_open=True)
        children.append(3)
        self.assertEqual(max_candies([box, Box(2, 1, is_open=True)], [1]), 2)


class AdversarialTests(unittest.TestCase):
    def test_zero_and_negative_ids(self):
        boxes = [
            Box(0, 1, keys=(-1,), children=(-1, -2), is_open=True),
            Box(-1, 2, keys=(0,)),
            Box(-2, 4),
        ]
        self.assertEqual(explore(boxes, [0]), ExplorationReport(3, (0, -1), (-2,)))

    def test_key_and_box_come_from_different_branches(self):
        # Box 4 is found through box 2, and its key is only in box 3.
        boxes = [
            Box(1, 0, children=(2, 3), is_open=True),
            Box(2, 1, children=(4,), is_open=True),
            Box(3, 1, keys=(4,), is_open=True),
            Box(4, 7),
        ]
        for start in ([1], [2, 3], [3, 2]):
            self.assertEqual(max_candies(boxes, start), 9)

    def test_remote_key_chain_never_finds_a_box(self):
        n = 20000
        boxes = [Box(i, 1, keys=((i + 1) % n,), is_open=i == 0) for i in range(n)]
        self.assertEqual(max_candies(boxes, [0]), 1)
        self.assertEqual(max_candies_remote_keys(boxes, [0]), n)


class ValidationTests(unittest.TestCase):
    def test_bad_boxes(self):
        with self.assertRaises(ValueError):
            Box(1, -1)
        for boxes, start in [
            ([Box(1), Box(1)], [1]),
            ([Box(1, keys=(2,))], [1]),
            ([Box(1, children=(2,))], [1]),
            ([Box(1)], [2]),
        ]:
            for solve in (explore, max_candies, max_candies_remote_keys):
                with self.subTest(boxes=boxes, solve=solve.__name__):
                    with self.assertRaises(ValueError):
                        solve(boxes, start)

    def test_bad_arrays(self):
        for args in [
            ([1], [1, 2], [[]], [[]], [0]),
            ([2], [1], [[]], [[]], [0]),
            ([1], [-1], [[]], [[]], [0]),
            ([1], [1], [[-1]], [[]], [0]),
            ([1], [1], [[]], [[1]], [0]),
            ([1], [1], [[]], [[]], [-1]),
            ([1], [1], [[]], [[]], [1]),
        ]:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    max_candies_from_arrays(*args)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(32)
        for _ in range(3000):
            n = rng.randint(1, 8)
            ids = rng.sample(range(-20, 100), n)

            def pick(limit):
                return tuple(rng.choice(ids) for _ in range(rng.randint(0, limit)))

            boxes = [
                Box(i, rng.randint(0, 9), pick(2), pick(3), rng.random() < 0.3) for i in ids
            ]
            start = pick(3)
            total, opened, locked = brute_force(boxes, start)
            report = explore(boxes, start)
            self.assertEqual(report.candies, total)
            self.assertEqual(len(report.opened), len(opened))
            self.assertEqual(set(report.opened), opened)
            self.assertEqual(report.still_locked, tuple(sorted(locked)))
            self.assertEqual(max_candies(boxes, start), total)
            self.assertEqual(
                max_candies_remote_keys(boxes, start), brute_force(boxes, start, True)[0]
            )
            place = {box_id: k for k, box_id in enumerate(ids)}
            self.assertEqual(
                max_candies_from_arrays(
                    [int(b.is_open) for b in boxes],
                    [b.candies for b in boxes],
                    [[place[k] for k in b.keys] for b in boxes],
                    [[place[c] for c in b.children] for b in boxes],
                    [place[s] for s in start],
                ),
                total,
            )


if __name__ == "__main__":
    unittest.main()
