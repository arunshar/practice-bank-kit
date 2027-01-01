import random
import unittest

from solution import (
    DynamicIntervalSet,
    delete_from_cover,
    delete_from_intervals,
    minimize_intervals_with_k_additions,
    read_cover,
    simplify_cover,
)

BASE = [(4, 7), (10, 11), (13, 15)]


def random_intervals(rng, max_count, touching=True, low=-5):
    """Sorted intervals without overlaps. Some touch when touching is True."""
    result = []
    position = rng.randint(low, low + 8)
    for _ in range(rng.randint(0, max_count)):
        position += rng.randint(0 if touching else 1, 3)
        end = position + rng.randint(0, 4)
        result.append((position, end))
        position = end + 1
    return result


def flatten(pieces):
    return [v for start, end in pieces for v in range(start, end + 1)]


def runs(values):
    """Group a sequence into maximal runs that go up by one."""
    result = []
    for v in values:
        if result and result[-1][1] + 1 == v:
            result[-1] = (result[-1][0], v)
        else:
            result.append((v, v))
    return result


def brute_delete(pieces, index):
    """Delete through labeled values, so the old borders stay visible."""
    labeled = [(i, v) for i, (s, e) in enumerate(pieces) for v in range(s, e + 1)]
    del labeled[index]
    result = []
    previous = None
    for label, v in labeled:
        if previous == (label, v - 1):
            result[-1] = (result[-1][0], v)
        else:
            result.append((v, v))
        previous = (label, v)
    return result


class DeleteTest(unittest.TestCase):
    def test_source_examples(self):
        cases = [
            (BASE, 2, [(4, 5), (7, 7), (10, 11), (13, 15)]),
            (BASE, 0, [(5, 7), (10, 11), (13, 15)]),
            (BASE, 3, [(4, 6), (10, 11), (13, 15)]),
            ([(4, 7), (10, 10), (13, 15)], 4, [(4, 7), (13, 15)]),
            ([], 0, []),
            ([(5, 5)], 0, []),
            ([(1, 5), (10, 12)], 0, [(2, 5), (10, 12)]),
            ([(1, 5), (10, 12)], 7, [(1, 5), (10, 11)]),
            (
                [(1, 1000000000)],
                500000001,
                [(1, 500000001), (500000003, 1000000000)],
            ),
            ([(1, 1), (2, 2), (3, 3)], 1, [(1, 1), (3, 3)]),
        ]
        for intervals, index, expected in cases:
            with self.subTest(intervals=intervals, index=index):
                self.assertEqual(delete_from_intervals(intervals, index), expected)

    def test_first_value_of_a_later_interval(self):
        self.assertEqual(
            delete_from_intervals(BASE, 4), [(4, 7), (11, 11), (13, 15)]
        )

    def test_touching_intervals_stay_separate(self):
        self.assertEqual(
            delete_from_intervals([(1, 3), (4, 6), (9, 9)], 6), [(1, 3), (4, 6)]
        )

    def test_deleting_the_first_value_again_and_again(self):
        intervals = [(-2, 0), (1, 1), (5, 6)]
        starts = []
        while intervals:
            starts.append(intervals[0][0])
            intervals = delete_from_intervals(intervals, 0)
        self.assertEqual(starts, [-2, -1, 0, 1, 5, 6])

    def test_negative_values(self):
        self.assertEqual(delete_from_intervals([(-3, 1)], 3), [(-3, -1), (1, 1)])

    def test_input_is_not_changed(self):
        intervals = list(BASE)
        delete_from_intervals(intervals, 2)
        self.assertEqual(intervals, BASE)

    def test_bad_index(self):
        for intervals, index in [
            (BASE, -1), (BASE, 9), ([], 1), ([], -1), (BASE, True), (BASE, 1.0),
        ]:
            with self.subTest(intervals=intervals, index=index):
                with self.assertRaises(ValueError):
                    delete_from_intervals(intervals, index)

    def test_bad_intervals(self):
        for intervals in [
            [(3, 2)], [(1, 4), (4, 6)], [(5, 6), (1, 2)], [(1, 2, 3)],
            [(1.0, 2)], [(False, 2)], [5], [None], [(1,)], None, 7, [("1", "2")],
        ]:
            with self.subTest(intervals=intervals):
                with self.assertRaises(ValueError):
                    delete_from_intervals(intervals, 0)

    def test_random_against_brute_force(self):
        rng = random.Random(13)
        for _ in range(400):
            intervals = random_intervals(rng, 6)
            for index in range(len(flatten(intervals))):
                self.assertEqual(
                    delete_from_intervals(intervals, index),
                    brute_delete(intervals, index),
                )

    def test_limit_size(self):
        intervals = [(3 * i, 3 * i + 1) for i in range(10_000)]
        self.assertEqual(
            delete_from_intervals(intervals, 19_999),
            intervals[:-1] + [(29_997, 29_997)],
        )


class CoverTest(unittest.TestCase):
    BOOK = "the quick brown fox"

    def test_read_cover(self):
        self.assertEqual(read_cover(self.BOOK, [(16, 18), (4, 6), (0, 0)]), "foxquit")
        self.assertEqual(read_cover(self.BOOK, [(0, 0), (0, 0)]), "tt")
        self.assertEqual(read_cover("", []), "")

    def test_read_cover_outside_the_book(self):
        for piece in [(-1, 2), (17, 19)]:
            with self.subTest(piece=piece):
                with self.assertRaises(ValueError):
                    read_cover(self.BOOK, [piece])

    def test_simplify(self):
        cases = [
            ([], []),
            ([(1, 3), (4, 6)], [(1, 6)]),
            ([(1, 3), (5, 6)], [(1, 3), (5, 6)]),
            ([(1, 1), (2, 2), (3, 3)], [(1, 3)]),
            ([(4, 6), (1, 3)], [(4, 6), (1, 3)]),
            ([(1, 3), (3, 5)], [(1, 3), (3, 5)]),
            ([(1, 3), (1, 3)], [(1, 3), (1, 3)]),
        ]
        for cover, expected in cases:
            with self.subTest(cover=cover):
                self.assertEqual(simplify_cover(cover), expected)

    def test_delete_can_make_neighbors_mergeable(self):
        after = delete_from_cover([(1, 3), (9, 9), (4, 6)], 3)
        self.assertEqual(after, [(1, 3), (4, 6)])
        self.assertEqual(simplify_cover(after), [(1, 6)])

    def test_delete_bad_index(self):
        for cover, index in [([(5, 6), (1, 2)], 4), ([(5, 6)], -1), ([], 1)]:
            with self.subTest(cover=cover, index=index):
                with self.assertRaises(ValueError):
                    delete_from_cover(cover, index)
        self.assertEqual(delete_from_cover([], 0), [])

    def test_bad_piece(self):
        with self.assertRaises(ValueError):
            simplify_cover([(3, 2)])
        with self.assertRaises(ValueError):
            delete_from_cover([(3, 2)], 0)

    def test_random_text(self):
        rng = random.Random(14)
        for _ in range(500):
            book = "".join(rng.choice("abcd") for _ in range(12))
            cover = []
            for _ in range(rng.randint(1, 6)):
                start = rng.randrange(12)
                cover.append((start, min(11, start + rng.randint(0, 3))))
            text = read_cover(book, cover)
            self.assertEqual(text, "".join(book[v] for v in flatten(cover)))
            index = rng.randrange(len(text))
            after = delete_from_cover(cover, index)
            self.assertEqual(after, brute_delete(cover, index))
            self.assertEqual(
                read_cover(book, after), text[:index] + text[index + 1:]
            )
            self.assertEqual(simplify_cover(after), runs(flatten(after)))


class DynamicIntervalSetTest(unittest.TestCase):
    def test_source_sequence(self):
        covered = DynamicIntervalSet(BASE)
        self.assertEqual(covered.delete_at_index(2), 6)
        self.assertEqual(
            covered.get_intervals(), [(4, 5), (7, 7), (10, 11), (13, 15)]
        )
        self.assertTrue(covered.insert_value(6))
        self.assertEqual(covered.get_intervals(), BASE)
        self.assertTrue(covered.insert_value(9))
        self.assertEqual(covered.get_intervals(), [(4, 7), (9, 11), (13, 15)])
        self.assertTrue(covered.insert_value(8))
        self.assertEqual(covered.get_intervals(), [(4, 11), (13, 15)])

    def test_insert_covered_value_changes_nothing(self):
        covered = DynamicIntervalSet(BASE)
        for value in (4, 5, 7, 10, 11, 13, 15):  # Both ends and the inside.
            with self.subTest(value=value):
                self.assertFalse(covered.insert_value(value))
                self.assertEqual(covered.get_intervals(), BASE)
        self.assertEqual(covered.covered_count(), 9)

    def test_empty_set(self):
        covered = DynamicIntervalSet()
        self.assertEqual(covered.get_intervals(), [])
        self.assertIsNone(covered.delete_at_index(0))
        self.assertFalse(covered.contains(3))
        self.assertTrue(covered.insert_value(3))
        self.assertEqual(covered.get_intervals(), [(3, 3)])
        self.assertEqual(covered.delete_at_index(0), 3)
        self.assertEqual(covered.get_intervals(), [])

    def test_only_neighbors_of_the_new_value_join(self):
        covered = DynamicIntervalSet([(1, 1), (2, 2)])
        self.assertEqual(covered.get_intervals(), [(1, 1), (2, 2)])
        covered.insert_value(3)
        self.assertEqual(covered.get_intervals(), [(1, 1), (2, 3)])

    def test_bad_input(self):
        covered = DynamicIntervalSet(BASE)
        for index in (-1, 9, True, 1.5):
            with self.subTest(index=index):
                with self.assertRaises(ValueError):
                    covered.delete_at_index(index)
                with self.assertRaises(ValueError):
                    covered.value_at(index)
        with self.assertRaises(ValueError):
            covered.insert_value("6")
        with self.assertRaises(ValueError):
            covered.insert_value(True)
        self.assertEqual(covered.get_intervals(), BASE)
        with self.assertRaises(ValueError):
            DynamicIntervalSet([(1, 4), (4, 6)])
        with self.assertRaises(ValueError):
            DynamicIntervalSet().value_at(0)
        with self.assertRaises(ValueError):
            DynamicIntervalSet().delete_at_index(1)

    def test_insert_between_touching_intervals(self):
        # Only (2, 2) and (4, 4) touch 3. Their own neighbors stay separate.
        covered = DynamicIntervalSet([(1, 1), (2, 2), (4, 4), (5, 5)])
        self.assertTrue(covered.insert_value(3))
        self.assertEqual(covered.get_intervals(), [(1, 1), (2, 4), (5, 5)])
        self.assertEqual([covered.value_at(i) for i in range(5)], [1, 2, 3, 4, 5])
        self.assertEqual(covered.delete_at_index(1), 2)
        self.assertEqual(covered.get_intervals(), [(1, 1), (3, 4), (5, 5)])

    def test_wide_interval(self):
        covered = DynamicIntervalSet([(1, 1000000000)])
        self.assertEqual(covered.delete_at_index(500000001), 500000002)
        self.assertEqual(
            covered.get_intervals(), [(1, 500000001), (500000003, 1000000000)]
        )
        self.assertEqual(covered.covered_count(), 999999999)

    def test_random_against_brute_force(self):
        rng = random.Random(15)
        for _ in range(150):
            start = random_intervals(rng, 5, touching=False)
            covered = DynamicIntervalSet(start)
            model = flatten(start)
            for _ in range(60):
                if model and rng.random() < 0.5:
                    index = rng.randrange(len(model))
                    self.assertEqual(covered.value_at(index), model[index])
                    self.assertEqual(covered.delete_at_index(index), model.pop(index))
                else:
                    value = rng.randint(-8, 30)
                    self.assertEqual(covered.contains(value), value in model)
                    self.assertEqual(covered.insert_value(value), value not in model)
                    model = sorted(set(model) | {value})
                self.assertEqual(covered.get_intervals(), runs(model))
                self.assertEqual(covered.covered_count(), len(model))

    def test_touching_start_matches_repeated_base_deletes(self):
        rng = random.Random(16)
        for _ in range(100):
            current = random_intervals(rng, 6)
            covered = DynamicIntervalSet(current)
            while current:
                index = rng.randrange(len(flatten(current)))
                current = delete_from_intervals(current, index)
                covered.delete_at_index(index)
                self.assertEqual(covered.get_intervals(), current)

    def test_deleting_down_from_the_end_of_one_interval(self):
        # Without the join by priority in _split, the tree gets so deep for
        # seeds 1 and 3 that Python raises RecursionError.
        for seed in range(4):
            random.seed(seed)
            covered = DynamicIntervalSet([(0, 10_000)])
            for value in range(9_998, 3_998, -2):
                self.assertEqual(covered.delete_at_index(value), value)
            self.assertEqual(len(covered.get_intervals()), 3_001)

    def test_many_operations(self):
        # Delete the middle of every interval, then put every value back.
        n = 20_000
        start = [(5 * i, 5 * i + 2) for i in range(n)]
        covered = DynamicIntervalSet(start)
        order = list(range(n))
        random.Random(17).shuffle(order)
        for i in range(n):  # Each earlier interval has already lost one value.
            self.assertEqual(covered.delete_at_index(2 * i + 1), 5 * i + 1)
        self.assertEqual(len(covered.get_intervals()), 2 * n)
        for i in order:
            self.assertTrue(covered.insert_value(5 * i + 1))
        self.assertEqual(covered.get_intervals(), start)


class AdditionsTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(
            minimize_intervals_with_k_additions([(1, 3), (5, 7), (9, 11), (15, 20)], 2),
            (2, [4, 8]),
        )

    def test_edges(self):
        cases = [
            ([], 3, (0, [])),
            ([(1, 4)], 3, (1, [])),
            ([(1, 3), (5, 7)], 0, (2, [])),
            ([(1, 3), (6, 7)], 1, (2, [])),       # A half-filled gap is no use.
            ([(1, 3), (6, 7)], 2, (1, [4, 5])),   # The gap uses all of k.
            ([(1, 3), (4, 7)], 0, (1, [])),       # Touching counts as one.
            ([(1, 1), (3, 3), (5, 5)], 1, (2, [2])),          # Leftmost on a tie.
            ([(1, 1), (5, 5), (7, 7)], 4, (1, [2, 3, 4, 6])),  # Ascending output.
            ([(1, 1), (5, 5), (7, 7)], 3, (2, [6])),          # Smallest gap wins.
            ([(1, 2), (1000000000, 1000000000)], 5, (2, [])),
        ]
        for intervals, k, expected in cases:
            with self.subTest(intervals=intervals, k=k):
                self.assertEqual(
                    minimize_intervals_with_k_additions(intervals, k), expected
                )

    def test_bad_input(self):
        for intervals, k in [(BASE, -1), (BASE, True), ([(5, 6), (1, 2)], 1)]:
            with self.subTest(intervals=intervals, k=k):
                with self.assertRaises(ValueError):
                    minimize_intervals_with_k_additions(intervals, k)

    def test_random_against_all_subsets(self):
        rng = random.Random(18)
        for _ in range(150):
            intervals = random_intervals(rng, 4, low=0)
            values = set(flatten(intervals))
            missing = (
                [v for v in range(min(values), max(values)) if v not in values]
                if values else []
            )
            best = {}  # Number of added values -> fewest intervals.
            for mask in range(1 << len(missing)):
                extra = {v for i, v in enumerate(missing) if mask >> i & 1}
                count = len(runs(sorted(values | extra)))
                best[len(extra)] = min(best.get(len(extra), count), count)
            for k in range(len(missing) + 2):
                count, added = minimize_intervals_with_k_additions(intervals, k)
                self.assertEqual(
                    count, min(c for used, c in best.items() if used <= k)
                )
                self.assertLessEqual(len(added), k)
                self.assertEqual(added, sorted(set(added) - values))
                self.assertEqual(len(runs(sorted(values | set(added)))), count)


if __name__ == "__main__":
    unittest.main()
