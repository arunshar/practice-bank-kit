import random
import unittest

from solution import (
    DynamicRangeDistinct,
    RangeDistinct,
    build_prev,
    has_duplicate_within_k,
    is_distinct_set,
)


def brute_distinct(a, l, r):
    sub = a[l : r + 1]
    return len(sub) == len(set(sub))


def brute_within_k(a, k):
    n = len(a)
    for i in range(n):
        for j in range(i + 1, min(n, i + k + 1)):
            if a[i] == a[j]:
                return True
    return False


class TestExamples(unittest.TestCase):
    A = [1, 2, 3, 1, 4]

    def test_table_examples(self):
        cases = [
            (self.A, 0, 2, True),
            (self.A, 0, 3, False),
            (self.A, 1, 4, True),
            ([5, 5], 0, 1, False),
            ([7], 0, 0, True),
        ]
        for a, l, r, want in cases:
            self.assertEqual(is_distinct_set(a, l, r), want)
            self.assertEqual(RangeDistinct(a).query(l, r), want)
            self.assertEqual(DynamicRangeDistinct(a).query(l, r), want)

    def test_window_example(self):
        self.assertTrue(has_duplicate_within_k([1, 2, 3, 1], 3))
        self.assertFalse(has_duplicate_within_k([1, 2, 3, 1], 2))

    def test_update_example(self):
        for cls in (RangeDistinct, DynamicRangeDistinct):
            rd = cls(self.A)
            self.assertFalse(rd.query(0, 4))
            rd.update(3, 5)
            self.assertTrue(rd.query(0, 4))
            rd.update(4, 2)
            self.assertFalse(rd.query(0, 4))
            self.assertTrue(rd.query(2, 4))


class TestEdges(unittest.TestCase):
    def test_prev(self):
        self.assertEqual(build_prev([1, 2, 1, 1]), [-1, -1, 0, 2])
        self.assertEqual(build_prev([]), [])

    def test_empty_array(self):
        rd = RangeDistinct([])
        with self.assertRaises(IndexError):
            rd.query(0, 0)
        self.assertFalse(has_duplicate_within_k([], 5))

    def test_all_equal(self):
        a = [9] * 6
        rd = RangeDistinct(a)
        for i in range(6):
            self.assertTrue(rd.query(i, i))
            if i + 1 < 6:
                self.assertFalse(rd.query(i, i + 1))

    def test_large_and_negative_values(self):
        a = [10**18, -(10**18), 10**18 + 1, -(10**18)]
        rd = RangeDistinct(a)
        self.assertTrue(rd.query(0, 2))
        self.assertFalse(rd.query(1, 3))
        self.assertEqual(rd.leftmost_start(3), 2)

    def test_k_zero_and_bad_range(self):
        self.assertFalse(has_duplicate_within_k([1, 1], 0))
        self.assertTrue(has_duplicate_within_k([1, 1], 1))
        with self.assertRaises(IndexError):
            RangeDistinct([1, 2]).query(1, 0)
        with self.assertRaises(IndexError):
            DynamicRangeDistinct([1, 2]).query(0, 2)

    def test_update_same_value(self):
        d = DynamicRangeDistinct([1, 2, 1])
        d.update(1, 2)
        self.assertFalse(d.query(0, 2))


class TestRandomized(unittest.TestCase):
    def test_static_queries(self):
        rng = random.Random(5)
        for _ in range(300):
            n = rng.randint(1, 30)
            a = [rng.randint(0, rng.randint(1, 12)) for _ in range(n)]
            rd = RangeDistinct(a)
            dd = DynamicRangeDistinct(a)
            for _ in range(20):
                l = rng.randint(0, n - 1)
                r = rng.randint(l, n - 1)
                want = brute_distinct(a, l, r)
                self.assertEqual(is_distinct_set(a, l, r), want)
                self.assertEqual(rd.query(l, r), want)
                self.assertEqual(dd.query(l, r), want)
            k = rng.randint(0, n + 1)
            self.assertEqual(has_duplicate_within_k(a, k), brute_within_k(a, k))

    def test_updates(self):
        rng = random.Random(11)
        for _ in range(150):
            n = rng.randint(1, 25)
            a = [rng.randint(0, 6) for _ in range(n)]
            rd = RangeDistinct(a)
            dd = DynamicRangeDistinct(a)
            for _ in range(30):
                if rng.random() < 0.5:
                    i, v = rng.randint(0, n - 1), rng.randint(0, 6)
                    a[i] = v
                    rd.update(i, v)
                    dd.update(i, v)
                l = rng.randint(0, n - 1)
                r = rng.randint(l, n - 1)
                want = brute_distinct(a, l, r)
                self.assertEqual(rd.query(l, r), want)
                self.assertEqual(dd.query(l, r), want)


class TestAdversarialReview(unittest.TestCase):
    """Added in the adversarial review: bad indexes, boundaries and scale."""

    def test_negative_update_index_rejected(self):
        for cls in (RangeDistinct, DynamicRangeDistinct):
            obj = cls([1, 2, 3])
            with self.assertRaises(IndexError):
                obj.update(-1, 9)
            with self.assertRaises(IndexError):
                obj.update(3, 9)
            self.assertTrue(obj.query(0, 2))

    def test_copy_exactly_at_l(self):
        rd = RangeDistinct([4, 9, 4])
        self.assertFalse(rd.query(0, 2))
        self.assertTrue(rd.query(1, 2))
        self.assertTrue(has_duplicate_within_k([4, 9, 4], 2))
        self.assertFalse(has_duplicate_within_k([4, 9, 4], 1))

    def test_large_static_and_dynamic(self):
        rng = random.Random(5)
        n = 200_000
        a = list(range(n))
        rd = RangeDistinct(a)
        self.assertTrue(rd.query(0, n - 1))
        dyn = DynamicRangeDistinct(a)
        dyn.update(n - 1, 0)
        self.assertFalse(dyn.query(0, n - 1))
        self.assertTrue(dyn.query(1, n - 1))
        for _ in range(2000):
            i, v = rng.randrange(n), rng.randrange(n)
            dyn.update(i, v)
            a[i] = v
        l = rng.randrange(n - 50)
        self.assertEqual(dyn.query(l, l + 49), is_distinct_set(a, l, l + 49))


if __name__ == "__main__":
    unittest.main()
