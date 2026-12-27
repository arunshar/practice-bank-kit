import random
import unittest

from solution import (
    longest_common_merge,
    max_equal_length,
    max_equal_length_many,
    max_equal_length_nonnegative,
    max_equal_length_signed,
    solve,
)


def reachable(values):
    """Every array reachable by literally applying the merge operation."""
    start = tuple(values)
    seen = {start}
    stack = [start]
    while stack:
        cur = stack.pop()
        for lo in range(len(cur)):
            for hi in range(lo + 2, len(cur) + 1):
                nxt = cur[:lo] + (sum(cur[lo:hi]),) + cur[hi:]
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
    return seen


def brute(*arrays):
    common = set.intersection(*(reachable(x) for x in arrays))
    return max((len(x) for x in common), default=-1)


def random_split(rng, total):
    """A random positive array with the given total."""
    parts = []
    while total:
        part = rng.randint(1, min(total, 4))
        parts.append(part)
        total -= part
    return parts


EXAMPLES = [
    ([1, 2, 3], [3, 1, 2], 2),
    ([4, 1, 5], [4, 1, 5], 3),
    ([1, 4, 2], [3, 4], 1),
    ([2, 2], [5], -1),
    ([1, 1, 1, 1], [2, 2], 2),
]


class BaseTests(unittest.TestCase):
    def test_examples(self):
        for a, b, want in EXAMPLES:
            with self.subTest(a=a, b=b):
                self.assertEqual(max_equal_length(a, b), want)
                self.assertEqual(max_equal_length(b, a), want)

    def test_operation_example(self):
        self.assertIn((2, 7), reachable([2, 3, 4]))
        self.assertEqual(max_equal_length([2, 3, 4], [2, 7]), 2)

    def test_single_elements(self):
        self.assertEqual(max_equal_length([7], [7]), 1)
        self.assertEqual(max_equal_length([7], [8]), -1)

    def test_shared_prefix_but_different_totals(self):
        self.assertEqual(max_equal_length([1, 2], [1, 2, 3]), -1)
        self.assertEqual(max_equal_length([1, 2, 3], [1, 2]), -1)

    def test_inputs_not_changed(self):
        a, b = [1, 2, 3], [3, 1, 2]
        max_equal_length(a, b)
        longest_common_merge(a, b)
        self.assertEqual((a, b), ([1, 2, 3], [3, 1, 2]))

    def test_bad_values(self):
        for fn in (max_equal_length, longest_common_merge):
            for bad in ([], [0], [1, -1], [1.0], [True], ["1"]):
                with self.subTest(fn=fn.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        fn(bad, [1])
                    with self.assertRaises(ValueError):
                        fn([1], bad)

    def test_random_against_brute(self):
        rng = random.Random(69)
        for _ in range(600):
            a = [rng.randint(1, 4) for _ in range(rng.randint(1, 6))]
            if rng.random() < 0.8:
                b = random_split(rng, sum(a))[:8]
            else:
                b = [rng.randint(1, 4) for _ in range(rng.randint(1, 6))]
            want = brute(a, b)
            self.assertEqual(max_equal_length(a, b), want, (a, b))
            self.assertEqual(max_equal_length_nonnegative(a, b), want, (a, b))
            self.assertEqual(max_equal_length_signed(a, b), want, (a, b))
            self.assertEqual(max_equal_length_many([a, b]), want, (a, b))
            merged = longest_common_merge(a, b)
            if want == -1:
                self.assertIsNone(merged)
            else:
                self.assertEqual(len(merged), want)
                self.assertIn(tuple(merged), reachable(a) & reachable(b))

    def test_large(self):
        n = 200_000
        big = 10 ** 9
        self.assertEqual(max_equal_length([big] * n, [big] * n), n)
        # The cuts meet only at the very end.
        a = [1] + [2] * (n - 1)
        b = [2] * (n - 1) + [1]
        self.assertEqual(max_equal_length(a, b), 1)
        self.assertEqual(longest_common_merge(a, b), [2 * n - 1])


class VariantTests(unittest.TestCase):
    def test_return_array(self):
        self.assertEqual(longest_common_merge([1, 2, 3], [3, 1, 2]), [3, 3])
        self.assertEqual(longest_common_merge([1, 4, 2], [3, 4]), [7])
        self.assertIsNone(longest_common_merge([2, 2], [5]))

    def test_zeros(self):
        for a, b, want in [
            ([0, 0, 3], [0, 3], 2),
            ([0], [0, 0, 0], 1),
            ([0, 0], [0, 0, 0], 2),
            ([3, 0], [0, 3], 1),
            ([1, 0, 0, 2], [1, 0, 2], 3),
            ([0, 1], [2], -1),
        ]:
            with self.subTest(a=a, b=b):
                self.assertEqual(max_equal_length_nonnegative(a, b), want)
                self.assertEqual(brute(a, b), want)

    def test_signed(self):
        for a, b, want in [
            ([1, 1, 3], [2, -1, 4], 2),
            ([2, -1, 3], [1, 3], 2),
            ([-5], [-5], 1),
            ([1, -1], [0], 1),
            ([1, -1], [1], -1),
        ]:
            with self.subTest(a=a, b=b):
                self.assertEqual(max_equal_length_signed(a, b), want)
                self.assertEqual(brute(a, b), want)

    def test_random_zeros_and_signed(self):
        rng = random.Random(70)
        for low, fn in [(0, max_equal_length_nonnegative),
                        (-2, max_equal_length_signed)]:
            matched = 0
            for _ in range(2500):
                a = [rng.randint(low, 2) for _ in range(rng.randint(1, 6))]
                b = [rng.randint(low, 2) for _ in range(rng.randint(1, 6))]
                want = brute(a, b)
                matched += want > 1
                self.assertEqual(fn(a, b), want, (a, b))
            self.assertGreater(matched, 30)

    def test_signed_marks_in_a_different_order(self):
        # Both arrays have the marks 1, 2 and 3, but in opposite orders.
        a, b = [1, 1, 1, -3], [3, -1, -1, -1]
        self.assertEqual(max_equal_length_signed(a, b), 2)
        self.assertEqual(brute(a, b), 2)

    def test_all_zeros_and_long_runs_of_zeros(self):
        self.assertEqual(max_equal_length_nonnegative([0] * 1000, [0] * 700), 700)
        a, b = [0] * 50 + [5] + [0] * 3, [0] * 4 + [5] + [0] * 60
        self.assertEqual(max_equal_length_nonnegative(a, b), 8)
        self.assertEqual(max_equal_length_signed(a, b), 8)

    def test_many(self):
        self.assertEqual(max_equal_length_many([[1, 2, 3], [3, 1, 2], [3, 3]]), 2)
        self.assertEqual(max_equal_length_many([[1, 2, 3]]), 3)
        self.assertEqual(max_equal_length_many([[1, 2], [3], [4]]), -1)
        rng = random.Random(71)
        for _ in range(200):
            total = rng.randint(1, 8)
            arrays = [random_split(rng, total) for _ in range(3)]
            self.assertEqual(max_equal_length_many(arrays), brute(*arrays), arrays)

    def test_variant_bad_values(self):
        for bad in ([], [-1], [True], [0.5]):
            with self.assertRaises(ValueError):
                max_equal_length_nonnegative([1], bad)
        for bad in ([], [False], [1.5]):
            with self.assertRaises(ValueError):
                max_equal_length_signed(bad, [1])
        for bad in ([], [[]], [[1], [0]], [[1], [-1]]):
            with self.assertRaises(ValueError):
                max_equal_length_many(bad)


class ProgramTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(solve("3 3\n1 2 3\n3 1 2\n"), "2")

    def test_no_match(self):
        self.assertEqual(solve("2 1\n2 2\n5"), "-1")

    def test_bad_text(self):
        for text in ("", "1", "1 1\n5", "1 1\n5\n5 5", "1 1\n-5\n5",
                     "1 1\n\u0665\n5", "0 1\n5", "1 1\n0\n0"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve(text)


if __name__ == "__main__":
    unittest.main()
