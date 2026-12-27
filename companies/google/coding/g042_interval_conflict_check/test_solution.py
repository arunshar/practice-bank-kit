import random
import unittest

from solution import (
    Calendar,
    ConflictIndex,
    all_conflicts,
    first_conflict,
    has_conflict,
    has_conflict_closed,
    overlaps,
    solve,
)


def brute_point_overlap(t, intervals):
    """Brute force on integer points: [a, b) covers a, a+1, ..., b-1."""
    pts = set(range(t[0], t[1]))
    return any(pts & set(range(a, b)) for a, b in intervals)


def brute_closed(t, intervals):
    pts = set(range(t[0], t[1] + 1))
    return any(pts & set(range(a, b + 1)) for a, b in intervals)


class TestExamples(unittest.TestCase):
    def test_example_1(self):
        self.assertFalse(has_conflict((3, 5), [(1, 3), (5, 7), (8, 10)]))

    def test_example_2(self):
        self.assertTrue(has_conflict((3, 6), [(1, 4), (6, 8), (9, 10)]))

    def test_example_3(self):
        self.assertFalse(has_conflict((4, 8), [(1, 4), (8, 12)]))

    def test_io_format(self):
        self.assertEqual(solve("3 5\n3\n1 3\n5 7\n8 10\n"), "false")
        self.assertEqual(solve("3 6\n3\n1 4\n6 8\n9 10\n"), "true")
        self.assertEqual(solve("4 8\n2\n1 4\n8 12\n"), "false")
        self.assertEqual(solve("0 1\n0\n"), "false")


class TestEdges(unittest.TestCase):
    def test_empty(self):
        self.assertFalse(has_conflict((0, 10), []))
        self.assertIsNone(first_conflict((0, 10), []))
        self.assertEqual(all_conflicts((0, 10), []), [])
        self.assertFalse(ConflictIndex([]).query((0, 10)))

    def test_single(self):
        self.assertTrue(has_conflict((2, 3), [(0, 5)]))  # target inside
        self.assertTrue(has_conflict((0, 5), [(2, 3)]))  # target contains
        self.assertFalse(has_conflict((5, 6), [(0, 5)]))  # touch right
        self.assertFalse(has_conflict((0, 1), [(1, 5)]))  # touch left

    def test_identical(self):
        self.assertTrue(has_conflict((1, 2), [(1, 2)]))

    def test_large_values(self):
        big = 10**9
        self.assertTrue(has_conflict((big - 1, big), [(0, big)]))
        self.assertFalse(has_conflict((0, big - 1), [(big - 1, big)]))

    def test_overlapping_existing(self):
        ivs = [(1, 5), (2, 6), (4, 9)]
        self.assertTrue(has_conflict((8, 10), ivs))
        self.assertFalse(has_conflict((9, 10), ivs))

    def test_overlaps_symmetric(self):
        self.assertTrue(overlaps((1, 3), (2, 4)))
        self.assertTrue(overlaps((2, 4), (1, 3)))
        self.assertFalse(overlaps((1, 3), (3, 5)))

    def test_closed_touch(self):
        self.assertTrue(has_conflict_closed((3, 5), [(1, 3)]))
        self.assertFalse(has_conflict_closed((4, 5), [(1, 3)]))

    def test_conflict_lists(self):
        ivs = [(1, 4), (6, 8), (2, 3), (9, 10)]
        self.assertEqual(first_conflict((3, 7), ivs), (1, 4))
        self.assertEqual(all_conflicts((3, 7), ivs), [(1, 4), (6, 8)])

    def test_index_touching_blocks(self):
        idx = ConflictIndex([(1, 3), (3, 5)])
        self.assertTrue(idx.query((2, 4)))
        self.assertFalse(idx.query((5, 7)))
        self.assertFalse(idx.query((0, 1)))
        self.assertTrue(idx.query((4, 6)))

    def test_calendar(self):
        c = Calendar()
        self.assertTrue(c.book(10, 20))
        self.assertFalse(c.book(15, 25))
        self.assertTrue(c.book(20, 30))
        self.assertTrue(c.book(5, 10))
        self.assertFalse(c.book(5, 6))
        self.assertFalse(c.book(29, 31))
        self.assertEqual(c.bookings(), [(5, 10), (10, 20), (20, 30)])

    def test_large_n_runs_fast(self):
        n = 200_000
        ivs = [(2 * i, 2 * i + 1) for i in range(n)]
        self.assertFalse(has_conflict((2 * n + 5, 2 * n + 9), ivs))
        self.assertTrue(has_conflict((2 * n - 2, 2 * n), ivs))


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(42)
        for _ in range(1500):
            n = rng.randint(0, 8)
            ivs = []
            for _ in range(n):
                a = rng.randint(0, 20)
                ivs.append((a, a + rng.randint(1, 6)))
            s = rng.randint(0, 20)
            t = (s, s + rng.randint(1, 6))
            want = brute_point_overlap(t, ivs)
            self.assertEqual(has_conflict(t, ivs), want, (t, ivs))
            self.assertEqual(ConflictIndex(ivs).query(t), want, (t, ivs))
            self.assertEqual(has_conflict_closed(t, ivs), brute_closed(t, ivs))
            got = all_conflicts(t, ivs)
            self.assertEqual(got, [iv for iv in ivs if brute_point_overlap(t, [iv])])

    def test_calendar_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(300):
            cal = Calendar()
            stored = []
            for _ in range(15):
                a = rng.randint(0, 40)
                b = a + rng.randint(1, 8)
                want = not brute_point_overlap((a, b), stored)
                self.assertEqual(cal.book(a, b), want)
                if want:
                    stored.append((a, b))
            self.assertEqual(cal.bookings(), sorted(stored))



class TestAdversarial(unittest.TestCase):
    """Added by adversarial review."""

    def test_empty_target_or_interval_never_conflicts(self):
        self.assertFalse(has_conflict((5, 5), [(3, 7)]))
        self.assertFalse(has_conflict((3, 7), [(5, 5)]))
        self.assertFalse(overlaps((5, 5), (3, 7)))
        self.assertFalse(ConflictIndex([(3, 7)]).query((5, 5)))
        self.assertFalse(ConflictIndex([(5, 5)]).query((3, 7)))

    def test_truncated_input_raises(self):
        self.assertRaises(ValueError, solve, "3 5\n2\n1 3\n")
        self.assertEqual(solve("3 5\n0\n"), "false")

    def test_boundary_values_and_far_conflict(self):
        ivs = [(i, i + 1) for i in range(0, 200_000, 2)] + [(0, 10**9)]
        self.assertTrue(has_conflict((10**9 - 1, 10**9), ivs))
        self.assertFalse(has_conflict((10**9 - 1, 10**9), ivs[:-1]))
        self.assertTrue(ConflictIndex(ivs).query((10**9 - 1, 10**9)))
        self.assertFalse(has_conflict((1, 2), [(0, 1), (2, 3)] * 1000))

    def test_index_nested_max_end(self):
        idx = ConflictIndex([(0, 100), (10, 20), (30, 40)])
        self.assertTrue(idx.query((50, 60)))
        self.assertFalse(idx.query((100, 200)))

if __name__ == "__main__":
    unittest.main()
