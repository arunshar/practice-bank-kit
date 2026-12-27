"""Tests for u031."""

import random
import unittest

from solution import (
    fill_adjacent,
    fill_adjacent_smallest,
    fill_nearest,
    fill_nearest_smallest,
    fill_rows_smallest,
)


def G(*rows):
    return [list(row) for row in rows]


def nearest_options(grid, r, c, limit=None):
    """Brute force: the set of letters at the least distance from (r, c)."""
    found = [
        (abs(r - i) + abs(c - j), x)
        for i, row in enumerate(grid)
        for j, x in enumerate(row)
        if x != "-"
    ]
    if limit is not None:
        found = [item for item in found if item[0] <= limit]
    best = min((d for d, _ in found), default=None)
    return {x for d, x in found if d == best}


def brute_smallest(grid, limit=None):
    return [
        [min(nearest_options(grid, r, c, limit), default="-") for c in range(len(row))]
        for r, row in enumerate(grid)
    ]


def random_grid(rng):
    m, n = rng.randint(1, 6), rng.randint(1, 6)
    dashes = rng.choice([0.3, 0.6, 0.9])
    return [
        ["-" if rng.random() < dashes else rng.choice("abcXYZ") for _ in range(n)]
        for _ in range(m)
    ]


def stream(grid):
    return list(fill_rows_smallest(iter(grid)))


GRID_FUNCTIONS = [fill_adjacent, fill_adjacent_smallest, fill_nearest, fill_nearest_smallest]
ALL_FUNCTIONS = GRID_FUNCTIONS + [stream]
ADJACENT_FUNCTIONS = [fill_adjacent, fill_adjacent_smallest, stream]


class Checks(unittest.TestCase):
    def assert_allowed(self, grid, result, limit=None):
        """Each cell must hold one of the letters that the rule allows."""
        self.assertEqual([len(row) for row in result], [len(row) for row in grid])
        for r, row in enumerate(grid):
            for c in range(len(row)):
                options = nearest_options(grid, r, c, limit) or {"-"}
                self.assertIn(result[r][c], options, (grid, r, c))


class TestExamples(Checks):
    def test_either_letter_is_allowed(self):
        grid = G("a-", "-b")
        self.assert_allowed(grid, fill_adjacent(grid), limit=1)

    def test_only_one_choice(self):
        for function in ALL_FUNCTIONS:
            self.assertEqual(function(G("-c-")), G("ccc"))

    def test_filled_cell_is_not_a_source(self):
        for function in ADJACENT_FUNCTIONS:
            self.assertEqual(function(G("a--")), G("aa-"))
            self.assertEqual(function(G("a", "-", "-")), G("a", "a", "-"))
            self.assertEqual(function(G("--a")), G("-aa"))

    def test_corner_is_not_adjacent(self):
        for function in ADJACENT_FUNCTIONS:
            self.assertEqual(function(G("a-", "--")), G("aa", "a-"))

    def test_smallest_adjacent(self):
        for function in (fill_adjacent_smallest, fill_nearest_smallest, stream):
            self.assertEqual(function(G("b-a")), G("baa"))
            self.assertEqual(function(G("a-b")), G("aab"))

    def test_nearest_reaches_far_dashes(self):
        self.assertEqual(fill_nearest(G("a--")), G("aaa"))
        self.assertEqual(fill_nearest_smallest(G("a--")), G("aaa"))

    def test_nearest_tie(self):
        self.assertEqual(fill_nearest_smallest(G("b---a")), G("bbaaa"))
        self.assertEqual(fill_nearest_smallest(G("a---b")), G("aaabb"))


class TestRules(Checks):
    def test_each_side_is_read(self):
        for grid in (G("-z-", "---", "---"), G("---", "z--", "---"),
                     G("---", "--z", "---"), G("---", "---", "-z-")):
            for function in ALL_FUNCTIONS:
                self.assertEqual(function(grid)[1][1], "z")

    def test_smallest_wins_from_each_side(self):
        for grid in (G("-a-", "d-c", "-b-"), G("-b-", "a-d", "-c-"),
                     G("-c-", "b-a", "-d-"), G("-d-", "c-b", "-a-")):
            for function in (fill_adjacent_smallest, fill_nearest_smallest, stream):
                self.assertEqual(function(grid)[1][1], "a")

    def test_distance_beats_letter(self):
        self.assertEqual(fill_nearest_smallest(G("z---a")), G("zzaaa"))
        self.assertEqual(fill_nearest_smallest(G("z----a")), G("zzzaaa"))

    def test_uppercase_sorts_first(self):
        self.assertEqual(fill_adjacent_smallest(G("a-Z")), G("aZZ"))

    def test_letters_beyond_ascii(self):
        self.assertEqual(fill_adjacent_smallest(G("é-ß")), G("éßß"))

    def test_improved_letter_is_passed_on(self):
        # The b reaches the first dash of row 1 first, and the a then replaces it.
        self.assertEqual(fill_nearest_smallest(G("b---", "----", "a---")),
                         G("bbbb", "aaaa", "aaaa"))

    def test_digits_of_any_script_are_not_letters(self):
        for digit in ("0", "\u0663", "\u00b2"):
            for function in ALL_FUNCTIONS:
                with self.assertRaises(ValueError, msg=repr(digit)):
                    function([["-", digit]])

    def test_edges_do_not_wrap(self):
        for function in ADJACENT_FUNCTIONS:
            self.assertEqual(function(G("---a")), G("--aa"))
            self.assertEqual(function(G("-", "-", "-", "a")), G("-", "-", "a", "a"))

    def test_no_letters_and_no_dashes(self):
        for function in ALL_FUNCTIONS:
            self.assertEqual(function(G("--", "--")), G("--", "--"))
            self.assertEqual(function(G("ab", "cd")), G("ab", "cd"))
            self.assertEqual(function(G("-")), G("-"))
            self.assertEqual(function(G("q")), G("q"))

    def test_empty(self):
        for function in ALL_FUNCTIONS:
            self.assertEqual(function([]), [])
            self.assertEqual(function([[]]), [[]])

    def test_input_is_not_changed_or_shared(self):
        for function in ALL_FUNCTIONS:
            grid = G("a-", "-b")
            result = function(grid)
            self.assertEqual(grid, G("a-", "-b"))
            result[0][0] = "x"
            self.assertEqual(grid[0][0], "a")

    def test_bad_input(self):
        bad = [G("ab", "a"), G("a", "ab"), [["ab"]], [[""]], [["1"]], [[" "]],
               [[None]], [[3]], [["--"]], [[], ["a"]]]
        for function in ALL_FUNCTIONS:
            for grid in bad:
                with self.assertRaises(ValueError, msg=repr(grid)):
                    function(grid)


class TestStream(unittest.TestCase):
    def test_reads_one_row_ahead_only(self):
        read = []

        def source():
            for i, row in enumerate(["a-", "--", "-b", "--"]):
                read.append(i)
                yield list(row)

        output = fill_rows_smallest(source())
        self.assertEqual(next(output), list("aa"))
        self.assertEqual(read, [0, 1])
        self.assertEqual(next(output), list("ab"))
        self.assertEqual(read, [0, 1, 2])
        self.assertEqual(list(output), [list("bb"), list("-b")])

    def test_reused_buffer(self):
        def source():
            buffer = ["-"]
            for letter in "a-b":
                buffer[0] = letter
                yield buffer

        self.assertEqual(list(fill_rows_smallest(source())), G("a", "a", "b"))


class TestRandomAndScale(Checks):
    def test_random_against_brute_force(self):
        rng = random.Random(31)
        for _ in range(1500):
            grid = random_grid(rng)
            near = brute_smallest(grid, limit=1)
            self.assert_allowed(grid, fill_adjacent(grid), limit=1)
            self.assertEqual(fill_adjacent_smallest(grid), near)
            self.assertEqual(stream(grid), near)
            self.assert_allowed(grid, fill_nearest(grid))
            self.assertEqual(fill_nearest_smallest(grid), brute_smallest(grid))

    def test_long_row(self):
        grid = [["a"] + ["-"] * 50_000]
        self.assertEqual(fill_nearest(grid), [["a"] * 50_001])
        self.assertEqual(fill_nearest_smallest(grid), [["a"] * 50_001])

    def test_long_column(self):
        grid = [["-"] for _ in range(50_000)] + [["a"]]
        self.assertEqual(fill_nearest(grid), [["a"]] * 50_001)
        self.assertEqual(stream(grid), [["-"]] * 49_999 + [["a"], ["a"]])


if __name__ == "__main__":
    unittest.main()
