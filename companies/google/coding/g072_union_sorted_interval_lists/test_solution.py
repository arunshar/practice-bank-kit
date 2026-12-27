"""Tests for g072. Run with: practicebank test g072 --target solution"""

import random
import unittest

from solution import merge_unsorted, union_k, union_stream, union_two


def brute_closed(intervals):
    """Brute-force union for closed integer intervals.

    Point intervals and touching endpoints make a pure point-set check
    ambiguous, so this uses repeated pairwise merging until nothing changes.
    """
    ivs = [list(iv) for iv in intervals]
    changed = True
    while changed:
        changed = False
        for i in range(len(ivs)):
            for j in range(i + 1, len(ivs)):
                a, b = ivs[i], ivs[j]
                if a[0] <= b[1] and b[0] <= a[1]:
                    ivs[i] = [min(a[0], b[0]), max(a[1], b[1])]
                    ivs.pop(j)
                    changed = True
                    break
            if changed:
                break
    return sorted(tuple(iv) for iv in ivs)


def brute_half_open(intervals):
    """Brute force for half-open mode: merge only on strict overlap."""
    ivs = [list(iv) for iv in intervals]
    changed = True
    while changed:
        changed = False
        for i in range(len(ivs)):
            for j in range(i + 1, len(ivs)):
                a, b = ivs[i], ivs[j]
                if a[0] < b[1] and b[0] < a[1]:
                    ivs[i] = [min(a[0], b[0]), max(a[1], b[1])]
                    ivs.pop(j)
                    changed = True
                    break
            if changed:
                break
    return sorted(tuple(iv) for iv in ivs)


def random_disjoint_list(rng, n, lo=0, hi=60, allow_point=True):
    """Build a start-sorted list of closed intervals with gaps between them."""
    out = []
    cur = rng.randint(lo, lo + 5)
    for _ in range(n):
        if cur > hi:
            break
        length = rng.randint(0 if allow_point else 1, 6)
        out.append([cur, cur + length])
        cur = cur + length + rng.randint(1, 6)
    return out


class TestExamples(unittest.TestCase):
    def test_example_basic(self):
        self.assertEqual(
            union_two([[1, 3], [5, 9]], [[2, 4], [10, 12]]),
            [(1, 4), (5, 9), (10, 12)],
        )

    def test_example_touching_closed(self):
        self.assertEqual(union_two([[1, 2], [6, 8]], [[2, 6]]), [(1, 8)])

    def test_example_one_empty(self):
        self.assertEqual(union_two([], [[4, 7]]), [(4, 7)])

    def test_example_cover(self):
        self.assertEqual(
            union_two([[0, 10]], [[1, 2], [3, 4], [5, 6]]), [(0, 10)]
        )


class TestEdgeCases(unittest.TestCase):
    def test_both_empty(self):
        self.assertEqual(union_two([], []), [])
        self.assertEqual(union_k([]), [])
        self.assertEqual(union_k([[], []]), [])
        self.assertEqual(list(union_stream([])), [])
        self.assertEqual(merge_unsorted([]), [])

    def test_single(self):
        self.assertEqual(union_two([[3, 5]], []), [(3, 5)])

    def test_identical_lists(self):
        a = [[1, 2], [4, 6]]
        self.assertEqual(union_two(a, a), [(1, 2), (4, 6)])

    def test_equal_starts(self):
        self.assertEqual(union_two([[1, 5]], [[1, 2]]), [(1, 5)])
        self.assertEqual(union_two([[1, 2]], [[1, 5]]), [(1, 5)])

    def test_point_intervals(self):
        self.assertEqual(union_two([[2, 2]], [[2, 2]]), [(2, 2)])
        self.assertEqual(union_two([[1, 2]], [[2, 2], [3, 3]]), [(1, 2), (3, 3)])

    def test_half_open_touching_stays_separate(self):
        self.assertEqual(
            union_two([[1, 3]], [[3, 5]], closed=False), [(1, 3), (3, 5)]
        )
        self.assertEqual(union_two([[1, 3]], [[3, 5]]), [(1, 5)])

    def test_large_values(self):
        big = 10**18
        self.assertEqual(
            union_two([[-big, 0]], [[0, big]]), [(-big, big)]
        )

    def test_chain_merge_across_lists(self):
        # Each interval bridges into the next one from the other list.
        a = [[0, 2], [4, 6], [8, 10]]
        b = [[1, 5], [5, 9]]
        self.assertEqual(union_two(a, b), [(0, 10)])

    def test_inputs_not_mutated(self):
        a = [[1, 3]]
        b = [[2, 4]]
        union_two(a, b)
        self.assertEqual(a, [[1, 3]])
        self.assertEqual(b, [[2, 4]])


class TestVariants(unittest.TestCase):
    def test_k_lists(self):
        lists = [[[1, 2], [9, 10]], [[2, 4]], [[6, 7]], []]
        expected = [(1, 4), (6, 7), (9, 10)]
        self.assertEqual(union_k(lists), expected)
        self.assertEqual(list(union_stream(iter(l) for l in lists)), expected)

    def test_stream_is_lazy(self):
        # An infinite source still yields the early finished intervals.
        def evens():
            k = 0
            while True:
                yield (k, k)
                k += 2

        gen = union_stream([evens(), iter([(1, 1)])])
        self.assertEqual([next(gen) for _ in range(3)], [(0, 0), (1, 1), (2, 2)])

    def test_unsorted_overlapping(self):
        self.assertEqual(
            merge_unsorted([[8, 10], [1, 3], [2, 6], [15, 18]]),
            [(1, 6), (8, 10), (15, 18)],
        )


class TestRandomized(unittest.TestCase):
    def test_random_against_brute_force(self):
        rng = random.Random(72)
        for _ in range(400):
            k = rng.randint(1, 5)
            lists = [random_disjoint_list(rng, rng.randint(0, 6)) for _ in range(k)]
            flat = [iv for lst in lists for iv in lst]
            expected = brute_closed(flat)
            if k >= 2:
                self.assertEqual(union_two(lists[0], lists[1]), brute_closed(lists[0] + lists[1]))
            self.assertEqual(union_k(lists), expected)
            self.assertEqual(list(union_stream(lists)), expected)
            shuffled = flat[:]
            rng.shuffle(shuffled)
            self.assertEqual(merge_unsorted(shuffled), expected)

    def test_random_half_open(self):
        rng = random.Random(986)
        for _ in range(300):
            lists = [random_disjoint_list(rng, rng.randint(0, 6), allow_point=False)
                     for _ in range(rng.randint(1, 4))]
            flat = [iv for lst in lists for iv in lst]
            expected = brute_half_open(flat)
            self.assertEqual(union_k(lists, closed=False), expected)
            self.assertEqual(list(union_stream(lists, closed=False)), expected)
            self.assertEqual(merge_unsorted(flat, closed=False), expected)

    def test_random_overlapping_unsorted(self):
        rng = random.Random(7)
        for _ in range(300):
            flat = []
            for _ in range(rng.randint(0, 12)):
                s = rng.randint(-20, 20)
                flat.append([s, s + rng.randint(0, 8)])
            self.assertEqual(merge_unsorted(flat), brute_closed(flat))


class TestAdversarial(unittest.TestCase):
    """Added in adversarial review."""

    def test_half_open_empty_intervals_dropped(self):
        self.assertEqual(union_two([[3, 3]], [[1, 2]], closed=False), [(1, 2)])
        self.assertEqual(union_k([[[5, 5]], []], closed=False), [])
        self.assertEqual(list(union_stream([[(2, 2)], [(0, 1)]], closed=False)), [(0, 1)])
        self.assertEqual(merge_unsorted([[4, 4], [1, 4]], closed=False), [(1, 4)])

    def test_one_long_interval_swallows_many(self):
        a = [[0, 10**6]]
        b = [[i, i + 1] for i in range(0, 10**6, 3)]
        self.assertEqual(union_two(a, b), [(0, 10**6)])
        self.assertEqual(union_two(b, a), [(0, 10**6)])

    def test_large_interleaved_alternating(self):
        a = [[i, i] for i in range(0, 20000, 2)]
        b = [[i, i] for i in range(1, 20000, 2)]
        self.assertEqual(union_two(a, b), [(i, i) for i in range(20000)])
        a2 = [[i, i + 1] for i in range(0, 20000, 4)]
        b2 = [[i, i + 1] for i in range(2, 20000, 4)]
        self.assertEqual(union_two(a2, b2, closed=False), [(i, i + 1) for i in range(0, 20000, 2)])


if __name__ == "__main__":
    unittest.main()
