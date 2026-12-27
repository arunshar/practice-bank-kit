import random
import unittest

from solution import (
    Layout,
    Pin,
    PinBoard,
    build_pins,
    mark_visible,
    stack_columns,
    stack_two_columns,
)

FIVE = [3, 2, 2, 4, 1]
BAD_HEIGHTS = [0, -1, 1.5, "2", None, True]


def brute_layout(heights, k):
    """Scan every column for every item."""
    totals = [0] * k
    columns = []
    for height in heights:
        best = 0
        for column in range(1, k):
            if totals[column] < totals[best]:
                best = column
        totals[best] += height
        columns.append(best)
    return columns, totals


def brute_visible(heights, k, start, end):
    """List the unit cells of each item and look for one inside the viewport."""
    columns, _ = brute_layout(heights, k)
    running = [0] * k
    shown = []
    for item, (height, column) in enumerate(zip(heights, columns)):
        cells = range(running[column], running[column] + height)
        if any(start <= cell < end for cell in cells):
            shown.append(item)
        running[column] += height
    return shown


def board_of(heights, k):
    board = PinBoard(k)
    for height in heights:
        board.add(height)
    return board


class TwoColumnTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(stack_two_columns(FIVE), Layout([0, 1, 1, 0, 1], [7, 5]))
        self.assertEqual(stack_two_columns([1, 1, 2]), Layout([0, 1, 0], [3, 1]))

    def test_every_tie_goes_left(self):
        self.assertEqual(stack_two_columns([2, 2, 2, 2]), Layout([0, 1, 0, 1], [4, 4]))

    def test_empty_and_single(self):
        self.assertEqual(stack_two_columns([]), Layout([], [0, 0]))
        self.assertEqual(stack_two_columns([9]), Layout([0], [9, 0]))

    def test_accepts_a_generator(self):
        self.assertEqual(stack_two_columns(h for h in FIVE).totals, [7, 5])

    def test_bad_heights(self):
        for bad in BAD_HEIGHTS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                stack_two_columns([1, bad])


class KColumnTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            stack_columns([5, 3, 4, 2, 1, 6], 3),
            Layout([0, 1, 2, 1, 2, 0], [11, 5, 5]),
        )

    def test_one_column(self):
        self.assertEqual(stack_columns([4, 1, 7], 1), Layout([0, 0, 0], [12]))

    def test_more_columns_than_items(self):
        self.assertEqual(stack_columns([4, 1], 4), Layout([0, 1], [4, 1, 0, 0]))

    def test_no_items(self):
        self.assertEqual(stack_columns([], 3), Layout([], [0, 0, 0]))

    def test_accepts_a_generator(self):
        self.assertEqual(stack_columns((h for h in FIVE), 2).totals, [7, 5])

    def test_large_heights_stay_exact(self):
        big = 10**30
        self.assertEqual(
            stack_columns([big, big + 1, 1, 1], 2),
            Layout([0, 1, 0, 0], [big + 2, big + 1]),
        )

    def test_bad_inputs(self):
        for bad in [0, -2, 1.5, "3", None, True]:
            with self.subTest(k=bad), self.assertRaises(ValueError):
                stack_columns([1], bad)
        for bad in BAD_HEIGHTS:
            with self.subTest(height=bad), self.assertRaises(ValueError):
                stack_columns([1, bad], 3)

    def test_random_against_brute_force(self):
        rng = random.Random(13)
        for _ in range(1500):
            k = rng.randint(1, 7)
            # A small height range makes ties common.
            heights = [rng.randint(1, 4) for _ in range(rng.randint(0, 30))]
            expected = brute_layout(heights, k)
            self.assertEqual(tuple(stack_columns(heights, k)), expected)
            if k == 2:
                self.assertEqual(tuple(stack_two_columns(heights)), expected)

    def test_late_ties_ignore_the_order_of_arrival(self):
        # Column 2 reaches height 6 first and column 0 reaches it last.
        self.assertEqual(
            stack_columns([5, 4, 6, 2, 1, 1], 3),
            Layout([0, 1, 2, 1, 0, 0], [7, 6, 6]),
        )

    def test_one_tall_item_keeps_its_column_closed(self):
        self.assertEqual(
            stack_columns([10**6] + [1] * 9, 4),
            Layout([0] + [1, 2, 3] * 3, [10**6, 3, 3, 3]),
        )

    def test_large_input(self):
        rng = random.Random(14)
        k = 20_000
        heights = [rng.randint(1, 1000) for _ in range(100_000)]
        layout = stack_columns(heights, k)
        self.assertEqual(layout.columns[:k], list(range(k)))
        self.assertEqual(sum(layout.totals), sum(heights))
        # The gap between two columns never exceeds the tallest item.
        self.assertLessEqual(max(layout.totals) - min(layout.totals), 1000)


class ViewportTests(unittest.TestCase):
    CASES = [
        ((2, 4), [0, 2, 3]),
        ((0, 1), [0, 1]),
        ((3, 4), [2, 3]),  # item 0 ends at 3, and item 4 starts at 4
        ((5, 7), [3]),
        ((7, 9), []),
        ((6, 100), [3]),
        ((0, 100), [0, 1, 2, 3, 4]),
        ((5, 6), [3]),  # strictly inside item 3
    ]

    def test_build_pins(self):
        self.assertEqual(
            build_pins(FIVE, 2),
            [
                Pin(0, 0, 0, 3),
                Pin(1, 1, 0, 2),
                Pin(2, 1, 2, 2),
                Pin(3, 0, 3, 4),
                Pin(4, 1, 4, 1),
            ],
        )
        self.assertEqual([p.top + p.height for p in build_pins(FIVE, 2)], [3, 2, 4, 7, 5])
        self.assertFalse(any(p.visible for p in build_pins(FIVE, 2)))

    def test_build_pins_accepts_a_generator(self):
        self.assertEqual(build_pins((h for h in FIVE), 2), build_pins(FIVE, 2))

    def test_viewports(self):
        for (start, end), expected in self.CASES:
            with self.subTest(start=start, end=end):
                pins = build_pins(FIVE, 2)
                self.assertEqual([p.item for p in mark_visible(pins, start, end)], expected)
                self.assertEqual([p.item for p in pins if p.visible], expected)
                self.assertEqual(board_of(FIVE, 2).visible_items(start, end), expected)

    def test_empty_viewport_shows_nothing(self):
        # 1 is inside items 0 and 1, and 0 and 2 are on item edges.
        for point in (0, 1, 2, 7, 50):
            self.assertEqual(mark_visible(build_pins(FIVE, 2), point, point), [])
            self.assertEqual(board_of(FIVE, 2).visible_items(point, point), [])

    def test_second_viewport_replaces_the_flags(self):
        pins = build_pins(FIVE, 2)
        mark_visible(pins, 0, 1)
        mark_visible(pins, 5, 7)
        self.assertEqual([p.item for p in pins if p.visible], [3])

    def test_bad_viewports(self):
        for start, end in [(-1, 3), (4, 3), (-5, -2)]:
            with self.subTest(start=start, end=end):
                with self.assertRaises(ValueError):
                    mark_visible(build_pins(FIVE, 2), start, end)
                with self.assertRaises(ValueError):
                    board_of(FIVE, 2).visible_items(start, end)

    def test_no_pins(self):
        self.assertEqual(mark_visible([], 0, 10), [])
        self.assertEqual(PinBoard(3).visible_items(0, 10), [])


class PinBoardTests(unittest.TestCase):
    def test_add_and_heights(self):
        board = PinBoard(3)
        self.assertEqual(board.column_heights(), [0, 0, 0])
        self.assertEqual([board.add(h) for h in [5, 3, 4, 2, 1, 6]], [0, 1, 2, 1, 2, 0])
        self.assertEqual(board.column_heights(), [11, 5, 5])

    def test_bad_inputs_change_nothing(self):
        for bad in [0, -1, True, 2.0]:
            with self.assertRaises(ValueError):
                PinBoard(bad)
        board = board_of(FIVE, 2)
        for bad in BAD_HEIGHTS:
            with self.assertRaises(ValueError):
                board.add(bad)
        self.assertEqual(board.column_heights(), [7, 5])
        self.assertEqual(board.add(1), 1)
        self.assertEqual(board.visible_items(5, 6), [3, 5])

    def test_random_adds_mixed_with_viewports(self):
        rng = random.Random(15)
        for _ in range(300):
            k = rng.randint(1, 5)
            board = PinBoard(k)
            heights = []
            for _ in range(rng.randint(0, 20)):
                heights.append(rng.randint(1, 5))
                column = board.add(heights[-1])
                columns, totals = brute_layout(heights, k)
                self.assertEqual(column, columns[-1])
                self.assertEqual(board.column_heights(), totals)
                start = rng.randint(0, 25)
                end = start + rng.randint(0, 12)
                expected = brute_visible(heights, k, start, end)
                self.assertEqual(board.visible_items(start, end), expected)
                pins = mark_visible(build_pins(heights, k), start, end)
                self.assertEqual([p.item for p in pins], expected)

    def test_arrival_order_is_top_then_column(self):
        rng = random.Random(16)
        for _ in range(300):
            heights = [rng.randint(1, 4) for _ in range(25)]
            keys = [(p.top, p.column) for p in build_pins(heights, rng.randint(1, 6))]
            self.assertEqual(keys, sorted(keys))


if __name__ == "__main__":
    unittest.main()
