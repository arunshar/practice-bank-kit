import math
import random
import unittest
from itertools import combinations
from pathlib import Path

import solution
from solution import (
    find_bad_items_two_stage,
    find_bad_pairs,
    find_disjoint_bad_pairs,
    find_one_bad_pair,
)

# The exact call counts in solution.md belong to solution.py. Another good method has other counts.
IS_REFERENCE = Path(solution.__file__).name == "solution.py"
ONLY_REFERENCE = unittest.skipUnless(IS_REFERENCE, "these counts describe solution.py")


class Oracle:
    """A runTest stand-in that counts calls and remembers the sets it was given."""

    def __init__(self, bad):
        self.bad = [frozenset(entry) for entry in bad]
        self.asked = []

    def __call__(self, subset):
        self.asked.append(subset)
        return not any(entry <= subset for entry in self.bad)

    @property
    def calls(self):
        return len(self.asked)


def brute(items, oracle):
    """Test every pair on its own."""
    return [pair for pair in combinations(items, 2) if not oracle(frozenset(pair))]


def branching_sketch(items, oracle):
    """The source's sketch: after finding (a, b), search without a and without b."""
    found, seen, todo = set(), {frozenset(items)}, [list(items)]
    while todo:
        current = todo.pop()
        a, b = find_one_bad_pair(current, oracle) or (None, None)
        if a is None:
            continue
        found.add((a, b))
        for removed in (a, b):
            smaller = [item for item in current if item != removed]
            if frozenset(smaller) not in seen:
                seen.add(frozenset(smaller))
                todo.append(smaller)
    return sorted(found)


def random_pairs(rng, n, k):
    return rng.sample(list(combinations(range(n), 2)), k)


class BaseTests(unittest.TestCase):
    def solve(self, items, bad):
        """Run find_bad_pairs and check the promises about its calls."""
        oracle = Oracle(bad)
        answer = find_bad_pairs(items, oracle)
        self.assertEqual(len(set(oracle.asked)), oracle.calls, "a set was tested twice")
        for subset in oracle.asked:
            self.assertIsInstance(subset, frozenset)
            self.assertGreaterEqual(len(subset), 2)
        levels = math.ceil(math.log2(max(len(items), 2)))
        self.assertLessEqual(oracle.calls, 1 + 10 * len(bad) * levels)
        return answer, oracle.calls

    def test_source_example(self):
        oracle = Oracle([(1, 2)])
        self.assertFalse(oracle({1, 2, 3, 4}))
        self.assertTrue(oracle({1, 3, 4}))
        self.assertEqual(self.solve([1, 2, 3, 4], [(1, 2)])[0], [(1, 2)])

    def test_source_warning_about_a_shared_item(self):
        self.assertEqual(self.solve([1, 2, 3, 4], [(1, 2), (1, 3)])[0], [(1, 2), (1, 3)])

    def test_edges(self):
        self.assertEqual(self.solve([], []), ([], 0))
        self.assertEqual(self.solve(["a"], []), ([], 0))
        self.assertEqual(self.solve(["a", "b"], []), ([], 1))
        self.assertEqual(self.solve(["b", "a"], [("a", "b")]), ([("b", "a")], 1))
        self.assertEqual(self.solve(list(range(1000)), []), ([], 1))

    def test_every_small_case(self):
        for n in range(6):
            pairs = list(combinations(range(n), 2))
            for mask in range(1 << len(pairs)):
                bad = [pair for i, pair in enumerate(pairs) if mask >> i & 1]
                self.assertEqual(self.solve(list(range(n)), bad)[0], bad)

    def test_random_cases(self):
        rng = random.Random(142)
        for _ in range(150):
            n = rng.randint(2, 40)
            items = rng.sample(range(1000), n)
            most = n * (n - 1) // 2
            places = random_pairs(rng, n, rng.choice([1, rng.randint(0, most), min(most, n)]))
            bad = [(items[i], items[j]) for i, j in places]
            self.assertEqual(self.solve(items, bad)[0], brute(items, Oracle(bad)))

    def test_shapes(self):
        n = 64
        star = [(0, i) for i in range(1, n)]
        chain = [(i, i + 1) for i in range(n - 1)]
        complete = list(combinations(range(n), 2))
        for bad in (star, chain, complete):
            self.assertEqual(self.solve(list(range(n)), bad)[0], bad)

    def test_every_bad_pair_crosses_the_middle(self):
        # Both halves pass on their own, so halving alone finds nothing.
        n = 32
        bad = [(i, j) for i in range(n // 2) for j in range(n // 2, n)]
        self.assertEqual(self.solve(list(range(n)), bad)[0], bad)

    def test_one_crossing_pair_hides_behind_two_dense_halves(self):
        n = 24
        halves = (range(n // 2), range(n // 2, n))
        bad = sorted([pair for half in halves for pair in combinations(half, 2)] + [(5, 17)])
        self.assertEqual(self.solve(list(range(n)), bad)[0], bad)

    def test_repeated_items(self):
        calls = (
            find_bad_pairs,
            find_one_bad_pair,
            find_disjoint_bad_pairs,
            lambda items, oracle: find_bad_items_two_stage(items, 2, oracle),
        )
        for call in calls:
            with self.assertRaises(ValueError):
                call([1, 2, 1], Oracle([]))


@ONLY_REFERENCE
class CallCountTests(unittest.TestCase):
    """These numbers appear in solution.md."""

    def test_every_pair_is_bad(self):
        oracle = Oracle(combinations(range(64), 2))
        self.assertEqual(len(find_bad_pairs(range(64), oracle)), 2016)
        self.assertEqual(oracle.calls, 2047)

    def test_table_for_1000_items(self):
        expected = {1: (27, 34), 5: (122, 140), 20: (430, 458)}
        for k, limits in expected.items():
            rng, counts = random.Random(142), []
            for _ in range(5):
                bad = set()
                while len(bad) < k:
                    bad.add(tuple(sorted(rng.sample(range(1000), 2))))
                oracle = Oracle(bad)
                self.assertEqual(find_bad_pairs(range(1000), oracle), sorted(bad))
                counts.append(oracle.calls)
            self.assertEqual((min(counts), max(counts)), limits)

    def test_dense_case_can_cost_more_than_pairwise(self):
        rng = random.Random(1)
        bad = [(j, i) for i in range(64) for j in range(i) if rng.random() < 0.5]
        oracle = Oracle(bad)
        self.assertEqual(find_bad_pairs(range(64), oracle), sorted(bad))
        self.assertEqual((len(bad), oracle.calls), (984, 2753))

    def test_branching_grows_much_faster(self):
        expected = {2: (27, 23), 5: (303, 41), 10: (11119, 67)}
        for k, counts in expected.items():
            bad = [(2 * i, 2 * i + 1) for i in range(k)]
            slow, fast = Oracle(bad), Oracle(bad)
            self.assertEqual(branching_sketch(range(64), slow), bad)
            self.assertEqual(find_bad_pairs(range(64), fast), bad)
            self.assertEqual((slow.calls, fast.calls), counts)


class OnePairTests(unittest.TestCase):
    def test_edges(self):
        self.assertIsNone(find_one_bad_pair([], Oracle([])))
        self.assertIsNone(find_one_bad_pair([1], Oracle([])))
        self.assertIsNone(find_one_bad_pair([1, 2, 3], Oracle([])))
        oracle = Oracle([(1, 2)])
        self.assertEqual(find_one_bad_pair([2, 1], oracle), (2, 1))
        self.assertEqual(oracle.calls, 1)

    def test_every_position(self):
        for n in range(2, 18):
            limit = 1 + 2 * math.ceil(math.log2(n - 1))
            if not IS_REFERENCE:
                limit = 2 * limit + 2  # Another way of halving may need more calls.
            for pair in combinations(range(n), 2):
                oracle = Oracle([pair])
                self.assertEqual(find_one_bad_pair(range(n), oracle), pair)
                self.assertLessEqual(oracle.calls, limit)

    def test_random_cases(self):
        rng = random.Random(143)
        for _ in range(200):
            n = rng.randint(2, 12)
            bad = random_pairs(rng, n, rng.randint(1, n * (n - 1) // 2))
            self.assertIn(find_one_bad_pair(range(n), Oracle(bad)), bad)


class VariantTests(unittest.TestCase):
    def test_branching_matches(self):
        rng = random.Random(144)
        for _ in range(100):
            n = rng.randint(2, 7)
            bad = sorted(random_pairs(rng, n, rng.randint(0, n * (n - 1) // 2)))
            self.assertEqual(branching_sketch(range(n), Oracle(bad)), bad)

    def test_disjoint_pairs(self):
        rng = random.Random(145)
        for _ in range(150):
            n = rng.randint(2, 30)
            shuffled = rng.sample(range(n), n)
            k = rng.randint(0, n // 2)
            bad = sorted(tuple(sorted(shuffled[2 * i : 2 * i + 2])) for i in range(k))
            oracle = Oracle(bad)
            self.assertEqual(sorted(find_disjoint_bad_pairs(range(n), oracle)), bad)
            limit = (k + 1) + 2 * k * math.ceil(math.log2(n))
            if not IS_REFERENCE:
                limit = 2 * limit + 2
            self.assertLessEqual(oracle.calls, limit)

    def test_two_stage_on_eight_items(self):
        for pool_size, most in ((1, 8), (2, 6), (3, 6), (4, 6), (8, 9), (20, 9)):
            counts = []
            for defective in range(8):
                oracle = Oracle([(defective,)])
                self.assertEqual(find_bad_items_two_stage(range(8), pool_size, oracle), [defective])
                counts.append(oracle.calls)
            self.assertEqual(max(counts), most)

    def test_two_stage_random_and_errors(self):
        rng = random.Random(146)
        for _ in range(150):
            n = rng.randint(0, 20)
            bad = sorted(rng.sample(range(n), rng.randint(0, n)))
            oracle = Oracle([(i,) for i in bad])
            self.assertEqual(find_bad_items_two_stage(range(n), rng.randint(1, 8), oracle), bad)
        with self.assertRaises(ValueError):
            find_bad_items_two_stage([1, 2], 0, Oracle([]))


if __name__ == "__main__":
    unittest.main()
