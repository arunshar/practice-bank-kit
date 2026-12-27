"""Tests for b001. The source gives no example, so every grid here is our own."""
import copy
import random
import tracemalloc
import unittest

from solution import (
    BlockSummary,
    cells_reaching_edge,
    count_and_max_area,
    count_distinct_shapes,
    count_islands_sharing_shape,
    island_perimeters,
    largest_region,
    longest_run,
    merge_block_summaries,
    num_islands,
    num_islands_in_blocks,
    num_islands_in_place,
    num_islands_streaming,
    shape_counts,
    summarize_block,
    total_perimeter,
)

NEXT_TO = ((1, 0), (-1, 0), (0, 1), (0, -1))


def g(*rows):
    """Turn "110", "001" into [[1, 1, 0], [0, 0, 1]]."""
    return [[int(ch) for ch in row] for row in rows]


# ---- brute forces, written without the solution's techniques where possible

def brute_islands(grid):
    """Give every land cell its own label and lower labels until nothing changes."""
    label = {(r, c): (r, c) for r, row in enumerate(grid) for c, v in enumerate(row) if v == 1}
    changed = True
    while changed:
        changed = False
        for r, c in label:
            for dr, dc in NEXT_TO:
                other = label.get((r + dr, c + dc))
                if other is not None and other < label[r, c]:
                    label[r, c] = other
                    changed = True
    groups = {}
    for cell, name in label.items():
        groups.setdefault(name, []).append(cell)
    return [sorted(groups[name]) for name in sorted(groups)]


def brute_same_shape(a, b, allow_turns):
    """Try every shift of a (and of its turned copies) onto b."""
    target = set(b)
    maps = [lambda r, c: (r, c)]
    if allow_turns:
        maps += [lambda r, c: (r, -c), lambda r, c: (-r, c), lambda r, c: (-r, -c),
                 lambda r, c: (c, r), lambda r, c: (c, -r), lambda r, c: (-c, r),
                 lambda r, c: (-c, -r)]
    for turn in maps:
        moved = [turn(r, c) for r, c in a]
        r0, c0 = moved[0]
        for r1, c1 in b:
            if {(r - r0 + r1, c - c0 + c1) for r, c in moved} == target:
                return True
    return False


def brute_perimeter(cells):
    return sum((r + dr, c + dc) not in cells for r, c in cells for dr, dc in NEXT_TO)


def brute_flow(heights):
    """Follow water forwards from each cell separately."""
    rows, cols = len(heights), len(heights[0])
    answer = []
    for r in range(rows):
        for c in range(cols):
            seen, todo = {(r, c)}, [(r, c)]
            while todo:
                cr, cc = todo.pop()
                for dr, dc in NEXT_TO:
                    nxt = (cr + dr, cc + dc)
                    if (0 <= nxt[0] < rows and 0 <= nxt[1] < cols and nxt not in seen
                            and heights[nxt[0]][nxt[1]] < heights[cr][cc]):
                        seen.add(nxt)
                        todo.append(nxt)
            if any(x in (0, rows - 1) or y in (0, cols - 1) for x, y in seen):
                answer.append((r, c))
    return answer


def random_grid(rng, limit=7):
    rows, cols = rng.randint(1, limit), rng.randint(1, limit)
    density = rng.choice((0.2, 0.45, 0.6, 0.85))
    return [[int(rng.random() < density) for _ in range(cols)] for _ in range(rows)]


def snake(size):
    """One path of land that winds through the whole grid. size must be odd."""
    grid = []
    for r in range(size):
        if r % 2 == 0:
            grid.append([1] * size)
        else:
            row = [0] * size
            row[-1 if r % 4 == 1 else 0] = 1
            grid.append(row)
    return grid


SAMPLE = g("11001",
         "10001",
         "00100",
         "10011")

def counters():
    """Every version of the count, by name. They must all agree."""
    return {
        "read-only": num_islands,
        "in place": lambda grid: num_islands_in_place(copy.deepcopy(grid)),
        "streaming": lambda grid: num_islands_streaming(iter(grid)),
        "area pair": lambda grid: count_and_max_area(grid)[0],
        "blocks 1x1": lambda grid: num_islands_in_blocks(grid, 1, 1),
        "blocks 2x3": lambda grid: num_islands_in_blocks(grid, 2, 3),
        "blocks 3x2": lambda grid: num_islands_in_blocks(grid, 3, 2),
        "one block": lambda grid: num_islands_in_blocks(grid, 1000, 1000),
    }


class CountTests(unittest.TestCase):
    def check(self, grid, expected):
        for name, count in counters().items():
            with self.subTest(version=name):
                self.assertEqual(count(grid), expected)

    def test_example_five_islands(self):
        self.check(SAMPLE, 5)

    def test_example_diagonal_cells_are_separate(self):
        self.check(g("101", "010", "101"), 5)

    def test_example_ring_with_center(self):
        self.check(g("11111", "10001", "10101", "10001", "11111"), 2)

    def test_empty_grids(self):
        self.check([], 0)
        self.check([[]], 0)
        self.check([[], []], 0)

    def test_single_cells(self):
        self.check([[0]], 0)
        self.check([[1]], 1)

    def test_all_land_and_all_water(self):
        self.check(g("1111", "1111", "1111"), 1)
        self.check(g("0000", "0000"), 0)

    def test_single_row_and_column(self):
        self.check(g("1011010"), 3)
        self.check(g("1", "0", "1", "1", "0", "1"), 3)

    def test_opposite_edges_do_not_wrap(self):
        self.check(g("101", "101", "101"), 2)
        self.check(g("111", "000", "111"), 2)

    def test_arms_that_join_late(self):
        self.check(g("10101", "10101", "11111"), 1)
        self.check(g("11111", "10101", "10101"), 1)
        self.check(g("1101", "0101", "0111"), 1)

    def test_character_cells(self):
        grid = [["1", "1", "0"], ["0", "0", "1"]]
        self.check(grid, 2)
        self.assertEqual(num_islands(["110", "001"]), 2)

    def test_deep_snake_needs_no_recursion(self):
        self.check(snake(151), 1)

    def test_nested_rings_cut_by_blocks(self):
        # Ring k holds the cells at distance k from the border. Even rings are land.
        size = 11
        grid = [[int(min(r, c, size - 1 - r, size - 1 - c) % 2 == 0) for c in range(size)]
                for r in range(size)]
        self.check(grid, 3)

    def test_random_against_brute_force(self):
        rng = random.Random(1001)
        for _ in range(400):
            grid = random_grid(rng)
            expected = len(brute_islands(grid))
            for name, count in counters().items():
                self.assertEqual(count(grid), expected, (name, grid))

    def test_random_block_sizes(self):
        rng = random.Random(1002)
        for _ in range(300):
            grid = random_grid(rng, 9)
            h, w = rng.randint(1, 10), rng.randint(1, 10)
            self.assertEqual(num_islands_in_blocks(grid, h, w), len(brute_islands(grid)),
                             (grid, h, w))


class InputRuleTests(unittest.TestCase):
    def test_read_only_functions_leave_the_grid_alone(self):
        for run in (num_islands, count_and_max_area, shape_counts, island_perimeters,
                    total_perimeter, cells_reaching_edge,
                    lambda x: num_islands_in_blocks(x, 2, 2), num_islands_streaming):
            grid = copy.deepcopy(SAMPLE)
            run(grid)
            self.assertEqual(grid, SAMPLE)

    def test_tuples_are_accepted_by_the_read_only_version(self):
        self.assertEqual(num_islands(((1, 0), (0, 1))), 2)

    def test_in_place_leaves_only_water_of_the_same_type(self):
        numbers = [[1, 0], [1, 1]]
        self.assertEqual(num_islands_in_place(numbers), 1)
        self.assertEqual(numbers, [[0, 0], [0, 0]])
        letters = [["1", "0"], ["0", "1"]]
        self.assertEqual(num_islands_in_place(letters), 2)
        self.assertEqual(letters, [["0", "0"], ["0", "0"]])

    def test_in_place_checks_everything_before_writing(self):
        grid = [[1, 1], [1, 5]]
        with self.assertRaises(ValueError):
            num_islands_in_place(grid)
        self.assertEqual(grid, [[1, 1], [1, 5]])
        with self.assertRaises(ValueError):
            num_islands_in_place(["11", "01"])

    def test_shared_rows(self):
        # One write to a shared row would change every copy of it.
        row = [1]
        grid = [row, [0], row]
        self.assertEqual(num_islands(grid), 2)
        with self.assertRaises(ValueError):
            num_islands_in_place(grid)
        self.assertEqual(grid, [[1], [0], [1]])

    def test_in_place_does_not_copy_the_grid(self):
        grid = [[0] * 600 for _ in range(600)]
        tracemalloc.start()
        try:
            self.assertEqual(num_islands_in_place(grid), 0)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 200_000)  # one byte per cell would already be 360,000

    def test_bad_cells_are_rejected(self):
        for cell in (2, -1, "", " ", "x", "11", None, True, 1.0, "\u0661", "\u00b9"):
            for run in (num_islands, num_islands_in_place, num_islands_streaming, shape_counts,
                        count_and_max_area, island_perimeters, total_perimeter, summarize_block,
                        lambda x: longest_run(x[0])):
                with self.subTest(cell=cell):
                    with self.assertRaises(ValueError):
                        run([[1, cell]])

    def test_ragged_rows_are_rejected(self):
        for grid in ([[1, 0], [1]], [[1], [1, 0]], [[], [1]]):
            for run in (num_islands, num_islands_in_place, num_islands_streaming, total_perimeter,
                        lambda x: num_islands_in_blocks(x, 1, 1), cells_reaching_edge):
                with self.subTest(grid=grid):
                    with self.assertRaises(ValueError):
                        run(grid)


class AreaTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(count_and_max_area(SAMPLE), (5, 3))
        self.assertEqual(count_and_max_area(g("00", "00")), (0, 0))
        self.assertEqual(count_and_max_area([]), (0, 0))
        self.assertEqual(count_and_max_area(g("111", "111")), (1, 6))

    def test_longest_run(self):
        for cells, expected in (([], 0), ([0, 0], 0), ([1], 1), ([1, 1, 0, 1], 2),
                                ([0, 1, 0, 1, 1, 1], 3), ("110111", 3)):
            with self.subTest(cells=cells):
                self.assertEqual(longest_run(cells), expected)

    def test_largest_region(self):
        self.assertEqual(largest_region(g("110", "011", "000", "111")), 4)
        self.assertEqual(largest_region([]), 0)

    def test_one_row_grid_matches_the_1d_warm_up(self):
        rng = random.Random(1003)
        for _ in range(200):
            row = [rng.randint(0, 1) for _ in range(rng.randint(1, 12))]
            runs = "".join(map(str, row)).split("0")
            self.assertEqual(longest_run(row), max(map(len, runs)))
            self.assertEqual(largest_region([row]), max(map(len, runs)))

    def test_random(self):
        rng = random.Random(1004)
        for _ in range(300):
            grid = random_grid(rng)
            islands = brute_islands(grid)
            expected = (len(islands), max(map(len, islands), default=0))
            self.assertEqual(count_and_max_area(grid), expected, grid)


class ShapeTests(unittest.TestCase):
    PAIR = g("11011",
             "10010",
             "00000",
             "11000",
             "01000")

    def test_translation_only(self):
        self.assertEqual(shape_counts(self.PAIR),
                         {((0, 0), (0, 1), (1, 0)): 2, ((0, 0), (0, 1), (1, 1)): 1})
        self.assertEqual(count_islands_sharing_shape(self.PAIR), 2)
        self.assertEqual(count_distinct_shapes(self.PAIR), 2)

    def test_turns_allowed(self):
        self.assertEqual(count_islands_sharing_shape(self.PAIR, allow_turns=True), 3)
        self.assertEqual(count_distinct_shapes(self.PAIR, allow_turns=True), 1)

    def test_mirror_image_that_no_rotation_gives(self):
        s_and_z = g("0110110",
                    "1100011")
        self.assertEqual(count_distinct_shapes(s_and_z), 2)
        self.assertEqual(count_distinct_shapes(s_and_z, allow_turns=True), 1)

    def test_same_size_and_box_but_different_cells(self):
        grid = g("1110111",
                 "1000010")
        self.assertEqual(count_distinct_shapes(grid, allow_turns=True), 2)
        self.assertEqual(count_islands_sharing_shape(grid, allow_turns=True), 0)

    def test_offsets_can_be_negative(self):
        self.assertEqual(shape_counts(g("01", "11")), {((0, 0), (1, -1), (1, 0)): 1})

    def test_no_islands(self):
        self.assertEqual(shape_counts([[0]]), {})
        self.assertEqual(count_islands_sharing_shape([]), 0)
        self.assertEqual(count_distinct_shapes([]), 0)

    def test_random(self):
        rng = random.Random(1005)
        for _ in range(200):
            grid = random_grid(rng, 8)
            islands = brute_islands(grid)
            for turns in (False, True):
                twins = [sum(brute_same_shape(a, b, turns) for b in islands) for a in islands]
                self.assertEqual(count_islands_sharing_shape(grid, turns),
                                 sum(n >= 2 for n in twins), (grid, turns))
                # A class of n equal islands contributes n copies of 1/n.
                distinct = sum(twins.count(n) // n for n in set(twins))
                self.assertEqual(count_distinct_shapes(grid, turns), distinct, (grid, turns))


class PerimeterTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(island_perimeters([[1]]), [4])
        self.assertEqual(island_perimeters(SAMPLE), [8, 6, 4, 4, 6])
        self.assertEqual(total_perimeter(SAMPLE), 28)
        self.assertEqual(island_perimeters([]), [])
        self.assertEqual(total_perimeter([]), 0)

    def test_lake_shore_counts(self):
        ring = g("111", "101", "111")
        self.assertEqual(island_perimeters(ring), [16])
        self.assertEqual(total_perimeter(ring), 16)

    def test_opposite_edges_do_not_wrap(self):
        self.assertEqual(total_perimeter(g("101")), 8)
        self.assertEqual(total_perimeter(g("1", "0", "1")), 8)

    def test_random(self):
        rng = random.Random(1006)
        for _ in range(300):
            grid = random_grid(rng)
            expected = [brute_perimeter(cells) for cells in brute_islands(grid)]
            self.assertEqual(island_perimeters(grid), expected, grid)
            self.assertEqual(total_perimeter(grid), sum(expected), grid)


class WaterFlowTests(unittest.TestCase):
    def test_pit_is_trapped(self):
        self.assertEqual(cells_reaching_edge([[5, 5, 5], [5, 1, 5], [5, 5, 5]]),
                         [(0, 0), (0, 1), (0, 2), (1, 0), (1, 2), (2, 0), (2, 1), (2, 2)])

    def test_peak_drains(self):
        self.assertEqual(len(cells_reaching_edge([[5, 5, 5], [5, 9, 5], [5, 5, 5]])), 9)

    def test_equal_height_does_not_flow(self):
        self.assertNotIn((1, 1), cells_reaching_edge([[3, 3, 3], [3, 3, 3], [3, 3, 3]]))

    def test_corner_contact_does_not_flow(self):
        self.assertNotIn((1, 1), cells_reaching_edge([[0, 9, 0], [9, 5, 9], [0, 9, 0]]))

    def test_long_descent(self):
        heights = [[9, 9, 9, 9, 9],
                   [9, 4, 9, 6, 9],
                   [9, 3, 2, 7, 9],
                   [9, 9, 1, 9, 9],
                   [9, 9, 0, 9, 9]]
        reached = cells_reaching_edge(heights)
        for cell in ((1, 1), (2, 1), (2, 2), (3, 2), (2, 3)):
            self.assertIn(cell, reached)
        self.assertNotIn((1, 3), reached)

    def test_small_grids_and_negative_heights(self):
        self.assertEqual(cells_reaching_edge([]), [])
        self.assertEqual(cells_reaching_edge([[]]), [])
        self.assertEqual(cells_reaching_edge([[7]]), [(0, 0)])
        self.assertEqual(cells_reaching_edge([[1, 2], [3, 4]]), [(0, 0), (0, 1), (1, 0), (1, 1)])
        self.assertIn((1, 1), cells_reaching_edge([[0, -5, 0], [0, -4, 0], [0, 0, 0]]))

    def test_bad_heights(self):
        for bad in (None, "3", 1.5, float("nan"), True):
            with self.assertRaises(ValueError):
                cells_reaching_edge([[1, bad]])

    def test_random(self):
        rng = random.Random(1007)
        for _ in range(300):
            rows, cols = rng.randint(1, 7), rng.randint(1, 7)
            top = rng.choice((1, 3, 9))
            heights = [[rng.randint(0, top) for _ in range(cols)] for _ in range(rows)]
            self.assertEqual(cells_reaching_edge(heights), brute_flow(heights), heights)


class BlockTests(unittest.TestCase):
    def test_summary_separates_interior_components(self):
        s = summarize_block(g("10000", "00100", "00000", "00011"))
        self.assertEqual((s.interior_count, s.edge_count), (1, 2))
        self.assertEqual(s.top, (1, 0, 0, 0, 0))
        self.assertEqual(s.bottom, (0, 0, 0, 2, 2))
        self.assertEqual(s.left, (1, 0, 0, 0))
        self.assertEqual(s.right, (0, 0, 0, 2))

    def test_border_cells_joined_through_the_interior_share_a_label(self):
        s = summarize_block(g("010", "010", "010"))
        self.assertEqual((s.interior_count, s.edge_count), (0, 1))
        self.assertEqual((s.top, s.bottom), ((0, 1, 0), (0, 1, 0)))

    def test_two_contacts_between_the_same_pair_merge_once(self):
        # A ring cut into two halves touches itself in two places.
        self.assertEqual(num_islands_in_blocks(g("1111", "1001", "1111"), 3, 2), 1)

    def test_corner_contact_between_blocks_does_not_merge(self):
        self.assertEqual(num_islands_in_blocks(g("10", "01"), 1, 1), 2)

    def test_bad_block_sizes(self):
        for size in ((0, 1), (1, 0), (-1, 2), (2, -1)):
            with self.assertRaises(ValueError):
                num_islands_in_blocks([[1]], *size)

    def test_empty_block_is_rejected(self):
        for block in ([], [[]]):
            with self.assertRaises(ValueError):
                summarize_block(block)

    def test_bad_summaries_are_rejected(self):
        def one(label, edge_count=1, interior=0):
            return BlockSummary(interior, edge_count, (label,), (label,), (label,), (label,))

        self.assertEqual(merge_block_summaries([]), 0)
        self.assertEqual(merge_block_summaries([[one(1), one(1)]]), 1)
        for bad in (one(-1), one(2), one(1, 0), one(0, -1), one(0, 0, -1)):
            with self.assertRaises(ValueError):
                merge_block_summaries([[one(1), bad]])
        with self.assertRaises(ValueError):
            merge_block_summaries([[one(1), one(1)], [one(1)]])
        tall = BlockSummary(0, 1, (1,), (1,), (1, 1), (1, 1))
        with self.assertRaises(ValueError):
            merge_block_summaries([[one(1), tall]])


if __name__ == "__main__":
    unittest.main()
