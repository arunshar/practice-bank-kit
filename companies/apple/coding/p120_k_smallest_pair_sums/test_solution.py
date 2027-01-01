import itertools
import random
import unittest

from solution import k_smallest_pairs, k_smallest_sums, kth_smallest_sum, pairs_by_sum


def brute_pairs(nums1, nums2):
    """Build every pair, then sort by sum and by the first value."""
    pairs = [[u, v] for u in nums1 for v in nums2]
    return sorted(pairs, key=lambda p: (p[0] + p[1], p[0]))


class PairTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(k_smallest_pairs([1, 7, 11], [2, 4, 6], 3), [[1, 2], [1, 4], [1, 6]])
        self.assertEqual(k_smallest_pairs([1, 1, 2], [1, 2, 3], 2), [[1, 1], [1, 1]])

    def test_ties_put_the_smaller_first_value_first(self):
        self.assertEqual(k_smallest_pairs([1, 2, 3], [1, 2, 3], 6),
                         [[1, 1], [1, 2], [2, 1], [1, 3], [2, 2], [3, 1]])
        self.assertEqual(k_smallest_pairs([1, 2], [1, 2], 2), [[1, 1], [1, 2]])

    def test_k_around_the_number_of_pairs(self):
        full = [[1, 5], [2, 5], [1, 9], [2, 9]]
        for k in (1, 3, 4, 5, 10**4):
            self.assertEqual(k_smallest_pairs([1, 2], [5, 9], k), full[:k])

    def test_single_row_and_single_column(self):
        self.assertEqual(k_smallest_pairs([3], [1, 2, 4], 2), [[3, 1], [3, 2]])
        self.assertEqual(k_smallest_pairs([1, 2, 4], [3], 2), [[1, 3], [2, 3]])
        self.assertEqual(k_smallest_pairs([0], [0], 1), [[0, 0]])

    def test_negative_values(self):
        self.assertEqual(k_smallest_pairs([-5, -1, 3], [-4, 2], 4),
                         [[-5, -4], [-1, -4], [-5, 2], [3, -4]])
        big = 10**9
        self.assertEqual(k_smallest_pairs([-big, big], [-big, big], 4),
                         [[-big, -big], [-big, big], [big, -big], [big, big]])

    def test_empty_input(self):
        for nums1, nums2 in (([], [1]), ([1], []), ([], [])):
            self.assertEqual(k_smallest_pairs(nums1, nums2, 3), [])

    def test_bad_k(self):
        for k in (0, -1, 1.0, True, None, "2"):
            with self.subTest(k=k), self.assertRaises(ValueError):
                k_smallest_pairs([1], [1], k)

    def test_inputs_are_not_changed(self):
        nums1, nums2 = [1, 2, 3], [4, 5]
        k_smallest_pairs(nums1, nums2, 5)
        self.assertEqual((nums1, nums2), ([1, 2, 3], [4, 5]))

    def test_source_limits(self):
        zeros = [0] * 10**5
        self.assertEqual(k_smallest_pairs(zeros, zeros, 10**4), [[0, 0]] * 10**4)
        nums = list(range(10**5))
        pairs = k_smallest_pairs(nums, nums, 10**4)
        # Sums 0 to 139 cover 140 * 141 / 2 = 9870 pairs, so 130 pairs have sum 140.
        self.assertEqual([u + v for u, v in pairs].count(140), 130)
        self.assertEqual(pairs[-1], [129, 11])

    def test_work_does_not_grow_with_the_inputs(self):
        huge = range(10**12)
        self.assertEqual(k_smallest_pairs(huge, huge, 4), [[0, 0], [0, 1], [1, 0], [0, 2]])


class StreamTests(unittest.TestCase):
    def test_all_pairs_and_early_stop(self):
        nums1, nums2 = [1, 1, 4], [0, 3, 3]
        self.assertEqual([list(p) for p in pairs_by_sum(nums1, nums2)], brute_pairs(nums1, nums2))
        stream = pairs_by_sum(range(10**12), range(10**12))
        self.assertEqual([next(stream) for _ in range(3)], [(0, 0), (0, 1), (1, 0)])
        self.assertEqual(list(pairs_by_sum([], [1])), [])


class KthTests(unittest.TestCase):
    def test_every_position(self):
        nums1, nums2 = [-4, -1, 0, 0, 3], [-3, 0, 2, 2]
        expected = sorted(u + v for u in nums1 for v in nums2)
        self.assertEqual([kth_smallest_sum(nums1, nums2, k) for k in range(1, 21)], expected)

    def test_large_position(self):
        nums = list(range(2000))
        # Half of the 4,000,000 sums plus 1000 are at most 1999, the middle sum.
        self.assertEqual(kth_smallest_sum(nums, nums, 2_001_000), 1999)
        self.assertEqual(kth_smallest_sum(nums, nums, 2_001_001), 2000)
        self.assertEqual(kth_smallest_sum(nums, nums, 4_000_000), 3998)
        self.assertEqual(kth_smallest_sum([-10**9], [-10**9], 1), -2 * 10**9)

    def test_bad_k(self):
        for k in (0, -1, 5, 1.0, True, None):
            with self.subTest(k=k), self.assertRaises(ValueError):
                kth_smallest_sum([1, 2], [3, 4], k)
        with self.assertRaises(ValueError):
            kth_smallest_sum([], [1], 1)


class ManyArraysTests(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(k_smallest_sums([[1, 3], [2, 4], [0, 5]], 4), [3, 5, 5, 7])
        self.assertEqual(k_smallest_sums([[1, 2, 3]], 2), [1, 2])
        self.assertEqual(k_smallest_sums([[1, 2], [], [3]], 2), [])
        self.assertEqual(k_smallest_sums([[1], [2], [3]], 9), [6])

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            k_smallest_sums([], 1)
        for k in (0, True, 1.5):
            with self.assertRaises(ValueError):
                k_smallest_sums([[1]], k)


class RandomTests(unittest.TestCase):
    def test_two_arrays(self):
        rng = random.Random(120)
        for _ in range(2000):
            top = rng.choice((1, 4, 30))
            nums1 = sorted(rng.randint(-top, top) for _ in range(rng.randint(1, 7)))
            nums2 = sorted(rng.randint(-top, top) for _ in range(rng.randint(1, 7)))
            expected = brute_pairs(nums1, nums2)
            k = rng.randint(1, len(expected) + 2)
            case = (nums1, nums2, k)
            self.assertEqual(k_smallest_pairs(nums1, nums2, k), expected[:k], case)
            if k <= len(expected):
                self.assertEqual(kth_smallest_sum(nums1, nums2, k), sum(expected[k - 1]), case)

    def test_many_arrays(self):
        rng = random.Random(373)
        for _ in range(500):
            arrays = [sorted(rng.randint(-6, 6) for _ in range(rng.randint(1, 4)))
                      for _ in range(rng.randint(1, 4))]
            expected = sorted(sum(choice) for choice in itertools.product(*arrays))
            k = rng.randint(1, len(expected) + 2)
            self.assertEqual(k_smallest_sums(arrays, k), expected[:k], (arrays, k))


class AdversarialTests(unittest.TestCase):
    def test_every_small_pair_of_arrays(self):
        arrays = [list(a) for size in (1, 2, 3)
                  for a in itertools.combinations_with_replacement((-1, 0, 2), size)]
        for nums1 in arrays:
            for nums2 in arrays:
                expected = brute_pairs(nums1, nums2)
                for k in range(1, len(expected) + 1):
                    case = (nums1, nums2, k)
                    self.assertEqual(k_smallest_pairs(nums1, nums2, k), expected[:k], case)
                    self.assertEqual(kth_smallest_sum(nums1, nums2, k), sum(expected[k - 1]), case)

    def test_long_array_against_a_short_one(self):
        # One side runs out early, and the other side must go on alone.
        long = list(range(0, 3000, 3))
        for nums1, nums2 in ((long, [0, 1]), ([0, 1], long)):
            expected = brute_pairs(nums1, nums2)
            self.assertEqual(k_smallest_pairs(nums1, nums2, 1999), expected[:1999])
            self.assertEqual(kth_smallest_sum(nums1, nums2, 1999), sum(expected[1998]))

    def test_values_beyond_the_float_range(self):
        big = 10**400
        self.assertEqual(k_smallest_pairs([0, big], [-big, 1], 3), [[0, -big], [big, -big], [0, 1]])
        self.assertEqual(kth_smallest_sum([0, big], [-big, 1], 4), big + 1)


if __name__ == "__main__":
    unittest.main()
