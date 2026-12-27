import itertools
import random
import unittest

from solution import MAX_SIZE, all_placements, can_place, find_placement

SOURCE = ["0000", "0000", "000H", "0000"]
SHARE = ["H0H", "000", "000"]
MODES = [(e, s) for e in (False, True) for s in (False, True)]


def is_valid(grid, filled, exactly_one, allow_shared):
    """Check a filled grid directly against the written rules."""
    n = len(grid)
    if len(filled) != n:
        return False
    for before, after in zip(grid, filled):
        if len(after) != n:
            return False
        for x, y in zip(before, after):
            if y != x and not (y == "F" and x != "H"):
                return False
    for line in list(filled) + ["".join(col) for col in zip(*filled)]:
        count = line.count("F")
        if count > 1 or (exactly_one and count != 1):
            return False
    for r in range(n):
        for c in range(n):
            spots = [
                (i, j)
                for i, j in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1))
                if 0 <= i < n and 0 <= j < n
            ]
            near = [filled[i][j] for i, j in spots]
            if grid[r][c] == "H" and near.count("F") != 1:
                return False
            if filled[r][c] == "F" and not allow_shared and near.count("H") > 1:
                return False
    return True


def brute(grid, exactly_one, allow_shared):
    n = len(grid)
    found = set()
    for picks in itertools.product(range(-1, n), repeat=n):
        filled = [
            "".join("F" if j == c and x != "H" else x for j, x in enumerate(row))
            for row, c in zip(grid, picks)
        ]
        if is_valid(grid, filled, exactly_one, allow_shared):
            found.add(tuple(filled))
    return found


class FlowerTests(unittest.TestCase):
    def check(self, grid, exactly_one, allow_shared, expected):
        kw = {"exactly_one": exactly_one, "allow_shared": allow_shared}
        got = [tuple(g) for g in all_placements(grid, **kw)]
        self.assertEqual(len(got), len(set(got)), "duplicates")
        self.assertEqual(set(got), expected)
        self.assertIs(can_place(grid, **kw), bool(expected))
        one = find_placement(grid, **kw)
        if expected:
            self.assertIn(tuple(one), expected)
        else:
            self.assertIsNone(one)

    def test_source_grid_counts(self):
        self.assertEqual(len(all_placements(SOURCE)), 74)
        self.assertEqual(len(all_placements(SOURCE, exactly_one=True)), 10)
        for exactly_one, shared in MODES:
            expected = brute(SOURCE, exactly_one, shared)
            self.check(SOURCE, exactly_one, shared, expected)

    def test_source_grid_sample_answer(self):
        self.assertIn(["0000", "000F", "000H", "0000"], all_placements(SOURCE))

    def test_shared_flower(self):
        self.assertIn(["HFH", "000", "000"], all_placements(SHARE))
        self.assertTrue(can_place(SHARE))
        self.assertIsNone(find_placement(SHARE, allow_shared=False))
        for exactly_one, shared in MODES:
            expected = brute(SHARE, exactly_one, shared)
            self.check(SHARE, exactly_one, shared, expected)

    def test_single_cells_and_empty(self):
        self.check(["H"], False, True, set())
        self.check(["0"], False, True, {("0",), ("F",)})
        self.check(["0"], True, True, {("F",)})
        for exactly_one, shared in MODES:
            self.check([], exactly_one, shared, {()})

    def test_two_flowers_on_one_house_rejected(self):
        grid = ["000", "0H0", "000"]
        self.assertNotIn(["0F0", "0HF", "000"], all_placements(grid))
        self.check(grid, False, True, brute(grid, False, True))

    def test_last_row_house_is_checked(self):
        for grid in (["00", "HH"], ["000", "000", "H00"], ["000", "000", "0H0"]):
            for exactly_one, shared in MODES:
                expected = brute(grid, exactly_one, shared)
                self.check(grid, exactly_one, shared, expected)

    def test_diagonal_does_not_count(self):
        self.assertNotIn(["H0", "0F"], all_placements(["H0", "00"]))

    def test_letter_o_is_kept_and_lists_accepted(self):
        self.assertIsNone(find_placement([["H", "O"], ["H", "H"]]))
        self.assertCountEqual(all_placements([["O"]]), [["O"], ["F"]])

    def test_bad_input(self):
        bad = [["00"], ["0", "0"], ["00", "0"], ["x"], ["h"], ["F"], ["o"],
               [" "], [["00"]], [[""]]]
        for grid in bad:
            for function in (find_placement, can_place, all_placements):
                with self.assertRaises(ValueError, msg=repr(grid)):
                    function(grid)

    def test_size_limit(self):
        grid = ["0" * MAX_SIZE] * MAX_SIZE
        for exactly_one in (False, True):
            filled = find_placement(grid, exactly_one=exactly_one)
            self.assertTrue(is_valid(grid, filled, exactly_one, True))
            self.assertTrue(can_place(grid, exactly_one=exactly_one))
        with self.assertRaises(ValueError):
            can_place(["0" * (MAX_SIZE + 1)] * (MAX_SIZE + 1))

    def test_random_against_brute_force(self):
        rng = random.Random(107)
        for trial in range(400):
            sizes = (5,) if trial % 20 == 0 else (1, 2, 3, 4)
            n = rng.choice(sizes)
            density = rng.choice((0.1, 0.25, 0.4, 0.6))
            grid = [
                "".join("H" if rng.random() < density else rng.choice("0O")
                        for _ in range(n))
                for _ in range(n)
            ]
            for exactly_one, shared in MODES:
                with self.subTest(grid=grid, exact=exactly_one, shared=shared):
                    self.check(grid, exactly_one, shared,
                               brute(grid, exactly_one, shared))

class AdversarialTests(unittest.TestCase):
    def test_houses_with_no_free_neighbor(self):
        self.assertEqual(all_placements(["HH", "HH"]), [])
        grid = ["H" * MAX_SIZE] * MAX_SIZE
        self.assertIsNone(find_placement(grid))
        self.assertFalse(can_place(["0H0", "HHH", "0H0"]))

    def test_no_sharing_keeps_a_flower_between_diagonal_houses_out(self):
        grid = ["0H", "H0"]  # both empty cells touch both houses
        self.assertTrue(can_place(grid) == bool(all_placements(grid)))
        self.assertIsNone(find_placement(grid, allow_shared=False))

    def test_non_ascii_look_alikes_are_rejected(self):
        for cell in ("\uff28", "\uff10", "\u041e"):
            with self.assertRaises(ValueError):
                can_place([cell])


if __name__ == "__main__":
    unittest.main()
