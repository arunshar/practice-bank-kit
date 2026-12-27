"""Tests for v001. Run with: practicebank test v001 --target solution"""
import random
import unittest

from solution import (
    assigned_pairs,
    balanced_pairs,
    blocks_to_send,
    finish_transpose,
    row_range,
    transpose_in_place,
    transpose_rectangular,
    transpose_share,
    transpose_threaded,
)


def make(n):
    """An n by n matrix with a different value in every cell."""
    return [[i * n + j for j in range(n)] for i in range(n)]


def brute(matrix):
    """Reference transpose that builds a new matrix."""
    return [list(column) for column in zip(*matrix)]


def all_pairs(n):
    return [(i, j) for i in range(n) for j in range(i + 1, n)]


def run_machines(matrix, p, order=None):
    """Simulate p machines: everyone sends first, then everyone finishes."""
    n = len(matrix)
    bands = []
    for k in range(p):
        start, stop = row_range(n, p, k)
        bands.append([row[:] for row in matrix[start:stop]])
    inboxes = [{} for _ in range(p)]
    sent = {}
    for k in range(p):
        for peer, block in blocks_to_send(bands[k], n, p, k).items():
            inboxes[peer][k] = block
            sent[(k, peer)] = sum(len(row) for row in block)
    for k in order if order is not None else range(p):
        finish_transpose(bands[k], inboxes[k], n, p, k)
    return [row for band in bands for row in band], sent


class BaseTests(unittest.TestCase):
    def test_examples(self):
        matrix = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
        self.assertIsNone(transpose_in_place(matrix))
        self.assertEqual(matrix, [[1, 4, 7], [2, 5, 8], [3, 6, 9]])
        for small in ([[5]], []):
            copy = [row[:] for row in small]
            transpose_in_place(copy)
            self.assertEqual(copy, small)
        two = [[1, 2], [3, 4]]
        for k in range(5):
            transpose_share(two, 5, k)
        self.assertEqual(two, [[1, 3], [2, 4]])

    def test_same_row_objects_are_kept(self):
        matrix = make(4)
        outer, rows = matrix, [id(row) for row in matrix]
        transpose_in_place(matrix)
        self.assertIs(matrix, outer)
        self.assertEqual([id(row) for row in matrix], rows)
        self.assertEqual(matrix, brute(make(4)))

    def test_twice_restores(self):
        matrix = make(6)
        transpose_in_place(matrix)
        transpose_in_place(matrix)
        self.assertEqual(matrix, make(6))

    def test_non_square_is_rejected_unchanged(self):
        for bad in ([[1, 2, 3], [4, 5, 6]], [[1, 2], [3]], [[]], [[1], [2]]):
            before = [row[:] for row in bad]
            for call in (
                lambda: transpose_in_place(bad),
                lambda: transpose_share(bad, 1, 0),
                lambda: transpose_threaded(bad, 2),
            ):
                with self.assertRaises(ValueError):
                    call()
                self.assertEqual(bad, before)

    def test_bad_worker_arguments(self):
        for p, k in ((0, 0), (-1, 0), (3, -1), (3, 3), (1, 1)):
            matrix = make(4)
            with self.assertRaises(ValueError):
                transpose_share(matrix, p, k)
            self.assertEqual(matrix, make(4))
            for function in (assigned_pairs, balanced_pairs, row_range):
                with self.assertRaises(ValueError):
                    function(4, p, k)
        with self.assertRaises(ValueError):
            transpose_threaded(make(3), 0)
        for function in (assigned_pairs, balanced_pairs, row_range):
            with self.assertRaises(ValueError):
                function(-1, 1, 0)


class SplitTests(unittest.TestCase):
    def check_cover(self, function, n, p):
        seen = [pair for k in range(p) for pair in function(n, p, k)]
        self.assertEqual(sorted(seen), all_pairs(n), (function.__name__, n, p))

    def test_each_pair_exactly_once(self):
        for n in range(10):
            for p in range(1, 14):
                self.check_cover(assigned_pairs, n, p)
                self.check_cover(balanced_pairs, n, p)

    def test_balanced_differs_by_at_most_one(self):
        for n in range(14):
            for p in range(1, 20):
                loads = [len(balanced_pairs(n, p, k)) for k in range(p)]
                self.assertLessEqual(max(loads) - min(loads), 1, (n, p, loads))

    def test_share_changes_exactly_its_pairs(self):
        for n in range(7):
            for p in range(1, 9):
                for k in range(p):
                    matrix, expected = make(n), make(n)
                    for i, j in assigned_pairs(n, p, k):
                        expected[i][j], expected[j][i] = expected[j][i], expected[i][j]
                    transpose_share(matrix, p, k)
                    self.assertEqual(matrix, expected, (n, p, k))

    def test_workers_in_random_order(self):
        rng = random.Random(1)
        for _ in range(300):
            n, p = rng.randrange(0, 9), rng.randrange(1, 12)
            matrix = [[rng.randrange(4) for _ in range(n)] for _ in range(n)]
            want = brute(matrix)
            order = list(range(p))
            rng.shuffle(order)
            for k in order:
                transpose_share(matrix, p, k)
            self.assertEqual(matrix, want, (n, p, order))


class ThreadTests(unittest.TestCase):
    def test_threaded(self):
        for n in (0, 1, 2, 7, 40):
            for p in (1, 2, 3, 8, 100):
                matrix = make(n)
                self.assertIsNone(transpose_threaded(matrix, p))
                self.assertEqual(matrix, brute(make(n)), (n, p))


class MachineTests(unittest.TestCase):
    def test_row_range(self):
        self.assertEqual([row_range(5, 3, k) for k in range(3)], [(0, 1), (1, 3), (3, 5)])
        self.assertEqual([row_range(2, 4, k) for k in range(4)], [(0, 0), (0, 1), (1, 1), (1, 2)])

    def test_random_against_brute(self):
        rng = random.Random(2)
        for _ in range(300):
            n, p = rng.randrange(0, 10), rng.randrange(1, 13)
            matrix = [[rng.randrange(1000) for _ in range(n)] for _ in range(n)]
            order = list(range(p))
            rng.shuffle(order)
            result, _ = run_machines(matrix, p, order)
            self.assertEqual(result, brute(matrix), (n, p))

    def test_only_needed_values_are_sent(self):
        for n in range(8):
            for p in range(1, 10):
                sizes = [stop - start for start, stop in (row_range(n, p, k) for k in range(p))]
                expected = {
                    (a, b): sizes[a] * sizes[b]
                    for a in range(p)
                    for b in range(p)
                    if a != b and sizes[a] and sizes[b]
                }
                _, sent = run_machines(make(n), p)
                self.assertEqual(sent, expected, (n, p))

    def test_blocks_are_copies(self):
        local = [[0, 1, 2, 3], [4, 5, 6, 7]]
        outgoing = blocks_to_send(local, 4, 2, 0)
        before = [row[:] for row in outgoing[1]]
        for row in local:
            row[:] = [-1] * 4
        self.assertEqual(outgoing[1], before)

    def test_bad_input(self):
        short = [[0, 1], [2, 3]]
        with self.assertRaises(ValueError):
            blocks_to_send(short, 4, 2, 0)  # rows are too short
        band = [[0, 1, 2, 3], [4, 5, 6, 7]]
        for inbox in ({}, {0: [[1, 2], [3, 4]]}, {1: [[1, 2], [3, 4]], 2: []}, {1: [[1, 2]]}):
            with self.assertRaises(ValueError):
                finish_transpose(band, inbox, 4, 2, 0)
            self.assertEqual(band, [[0, 1, 2, 3], [4, 5, 6, 7]])


class RectangularTests(unittest.TestCase):
    def test_small(self):
        values = [1, 2, 3, 4, 5, 6]
        self.assertIsNone(transpose_rectangular(values, 2, 3))
        self.assertEqual(values, [1, 4, 2, 5, 3, 6])

    def test_against_brute(self):
        rng = random.Random(3)
        for rows in range(8):
            for cols in range(8):
                values = [rng.randrange(5) for _ in range(rows * cols)]
                want = [values[r * cols + c] for c in range(cols) for r in range(rows)]
                transpose_rectangular(values, rows, cols)
                self.assertEqual(values, want, (rows, cols))

    def test_bad_shape(self):
        for values, rows, cols in (([1, 2, 3], 2, 2), ([1], -1, -1), ([], 0, -1)):
            with self.assertRaises(ValueError):
                transpose_rectangular(values, rows, cols)


class AdversarialTests(unittest.TestCase):
    def test_huge_worker_count_and_last_index(self):
        big = 10**18
        matrix = [[0, -1], [None, 0]]
        transpose_share(matrix, big, big - 1)
        self.assertEqual(matrix, [[0, -1], [None, 0]])
        transpose_share(matrix, big, 0)
        self.assertEqual(matrix, [[0, None], [-1, 0]])
        self.assertEqual(assigned_pairs(2, big, 0), [(0, 1)])
        self.assertEqual(balanced_pairs(2, big, big - 1), [(0, 1)])
        transpose_threaded(matrix, big)
        self.assertEqual(matrix, [[0, -1], [None, 0]])

    def test_twice_on_one_element(self):
        matrix = [[float("nan")]]
        value = matrix[0][0]
        transpose_in_place(matrix)
        transpose_in_place(matrix)
        self.assertIs(matrix[0][0], value)

    def test_balanced_pairs_across_row_ends(self):
        # One pair per worker makes every row boundary a starting point.
        for n in (2, 3, 9, 30):
            total = n * (n - 1) // 2
            got = [balanced_pairs(n, total, k) for k in range(total)]
            self.assertEqual(got, [[pair] for pair in all_pairs(n)], n)


if __name__ == "__main__":
    unittest.main()
