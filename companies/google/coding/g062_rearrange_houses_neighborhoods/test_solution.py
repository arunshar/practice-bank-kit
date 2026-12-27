import random
import unittest
from collections import Counter

from solution import (
    is_feasible,
    is_feasible_equal_rows,
    min_neighborhoods,
    rearrange,
    rearrange_non_strict,
)


def brute_feasible(houses):
    """Exhaustive backtracking: place each copy of each value into a row that
    has space and does not already hold that value."""
    caps = [len(r) for r in houses]
    items = sorted(x for r in houses for x in r)
    rows = [set() for _ in houses]

    def go(idx):
        if idx == len(items):
            return True
        v = items[idx]
        tried = set()
        for i in range(len(houses)):
            if caps[i] > 0 and v not in rows[i]:
                key = (caps[i], frozenset(rows[i]))
                if key in tried:
                    continue
                tried.add(key)
                caps[i] -= 1
                rows[i].add(v)
                if go(idx + 1):
                    return True
                caps[i] += 1
                rows[i].discard(v)
        return False

    return go(0)


class Checks(unittest.TestCase):
    def assertValid(self, original, out):
        self.assertEqual(len(out), len(original))
        for a, b in zip(original, out):
            self.assertEqual(len(a), len(b))
            self.assertTrue(all(b[i] < b[i + 1] for i in range(len(b) - 1)), b)
        flat_in = Counter(x for r in original for x in r)
        flat_out = Counter(x for r in out for x in r)
        self.assertEqual(flat_in, flat_out)

    def assertUnchanged(self, original, out):
        self.assertEqual(out, [list(r) for r in original])


class TestExamples(Checks):
    def test_example1(self):
        h = [[1, 2], [1, 3], [2, 3]]
        self.assertValid(h, rearrange(h))

    def test_example2(self):
        h = [[1, 1, 2], [2, 3, 3]]
        out = rearrange(h)
        self.assertValid(h, out)
        self.assertEqual(out, [[1, 2, 3], [1, 2, 3]])

    def test_example3_too_many_copies(self):
        h = [[5, 5], [5]]
        self.assertUnchanged(h, rearrange(h))
        self.assertFalse(is_feasible(h))

    def test_example4_counts_fit_but_impossible(self):
        h = [[1], [2], [1, 2, 3, 3]]
        self.assertUnchanged(h, rearrange(h))
        self.assertFalse(is_feasible(h))
        self.assertFalse(brute_feasible(h))

    def test_example5_count_equals_rows(self):
        h = [[7, 1], [7], [7, 2]]
        out = rearrange(h)
        self.assertValid(h, out)


class TestEdges(Checks):
    def test_empty(self):
        self.assertEqual(rearrange([]), [])
        self.assertTrue(is_feasible([]))
        self.assertTrue(is_feasible_equal_rows([]))

    def test_empty_rows(self):
        h = [[], [3], []]
        self.assertEqual(rearrange(h), [[], [3], []])

    def test_single_row(self):
        self.assertEqual(rearrange([[3, 1, 2]]), [[1, 2, 3]])
        self.assertUnchanged([[2, 2]], rearrange([[2, 2]]))

    def test_one_more_than_rows(self):
        h = [[4, 4], [4, 1]]  # 4 appears 3 times, only 2 rows
        self.assertUnchanged(h, rearrange(h))

    def test_large_and_negative_values(self):
        big = 10**18
        h = [[big, -big], [big, 0]]
        out = rearrange(h)
        self.assertValid(h, out)

    def test_input_not_mutated(self):
        h = [[1, 1], [2, 2]]
        snap = [list(r) for r in h]
        self.assertValid(h, rearrange(h))
        self.assertEqual(h, snap)

    def test_ties_deterministic(self):
        h = [[1, 2], [3, 4]]
        self.assertEqual(rearrange(h), rearrange(h))

    def test_large_input_runs(self):
        rng = random.Random(1)
        h = [[rng.randrange(2000) for _ in range(rng.randrange(1, 50))] for _ in range(2000)]
        out = rearrange(h)
        if is_feasible(h):
            self.assertValid(h, out)
        else:
            self.assertUnchanged(h, out)


class TestVariants(Checks):
    def test_equal_rows(self):
        self.assertTrue(is_feasible_equal_rows([[1, 1], [2, 2]]))
        self.assertFalse(is_feasible_equal_rows([[1, 1], [1, 2]]))

    def test_non_strict(self):
        self.assertEqual(rearrange_non_strict([[3, 3], [1]]), [[1, 3], [3]])

    def test_min_neighborhoods(self):
        self.assertEqual(min_neighborhoods([]), 0)
        self.assertEqual(min_neighborhoods([1, 2, 2, 3, 3, 3]), 3)


class TestRandomized(Checks):
    def test_against_brute_force(self):
        rng = random.Random(62)
        for _ in range(600):
            r = rng.randrange(1, 5)
            h = [[rng.randrange(1, 5) for _ in range(rng.randrange(0, 4))] for _ in range(r)]
            expect = brute_feasible(h)
            self.assertEqual(is_feasible(h), expect, h)
            out = rearrange(h)
            if expect:
                self.assertValid(h, out)
            else:
                self.assertUnchanged(h, out)
            if len({len(row) for row in h}) == 1:
                self.assertEqual(is_feasible_equal_rows(h), expect, h)


class TestAdversarial(Checks):
    def test_count_equals_rows_with_long_row(self):
        # 9 fills every row, and the long row still needs distinct fillers.
        h = [[9], [9, 1], [9, 2, 3, 4]]
        out = rearrange(h)
        self.assertTrue(is_feasible(h))
        self.assertValid(h, out)

    def test_greedy_must_serve_long_rows_first(self):
        # Filling short rows first would strand the long row with too few
        # distinct values. The heap picks rows with the most free slots.
        h = [[1], [2], [1, 3, 4]]
        out = rearrange(h)
        self.assertValid(h, out)
        h2 = [[1], [1], [2, 3, 1, 4], [2, 3]]
        self.assertEqual(is_feasible(h2), brute_feasible(h2))
        out2 = rearrange(h2)
        if is_feasible(h2):
            self.assertValid(h2, out2)
        else:
            self.assertUnchanged(h2, out2)

    def test_gale_ryser_against_brute_more_rows(self):
        rng = random.Random(6262)
        for _ in range(300):
            r = rng.randrange(1, 7)
            h = [[rng.randrange(1, 4) for _ in range(rng.randrange(0, 4))] for _ in range(r)]
            expect = brute_feasible(h)
            self.assertEqual(is_feasible(h), expect, h)
            out = rearrange(h)
            if expect:
                self.assertValid(h, out)
            else:
                self.assertUnchanged(h, out)

    def test_large_feasible_many_rows(self):
        rows = 3000
        h = [[v for v in range(1, 6)] for _ in range(rows)]  # every value appears 3000 times
        out = rearrange(h)
        self.assertValid(h, out)
        self.assertTrue(all(row == [1, 2, 3, 4, 5] for row in out))

if __name__ == "__main__":
    unittest.main()
