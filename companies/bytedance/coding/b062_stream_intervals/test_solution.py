import random
import unittest

from solution import (
    BoundedIntervals,
    EditableIntervals,
    StreamIntervals,
    WriteHeavyIntervals,
    merge_summaries,
)

NOT_VALUES = [-1, -5, True, False, 2.0, "3", None]


def brute_intervals(values):
    """Sort the distinct values and scan them once."""
    result = []
    for value in sorted(set(values)):
        if result and result[-1][1] == value - 1:
            result[-1] = (result[-1][0], value)
        else:
            result.append((value, value))
    return result


def feed(summary, values):
    for value in values:
        summary.add_num(value)
    return summary


def make_all():
    """One empty object of each class that supports add_num up to 200."""
    return [
        StreamIntervals(),
        EditableIntervals(),
        WriteHeavyIntervals(),
        BoundedIntervals(200),
    ]


class AddNumTests(unittest.TestCase):
    """Rules that every version must follow."""

    def check(self, values, expected):
        for summary in make_all():
            with self.subTest(version=type(summary).__name__, values=values):
                self.assertEqual(feed(summary, values).get_intervals(), expected)

    def test_example_step_by_step(self):
        steps = [
            (4, [(4, 4)]),
            (9, [(4, 4), (9, 9)]),
            (5, [(4, 5), (9, 9)]),
            (7, [(4, 5), (7, 7), (9, 9)]),
            (8, [(4, 5), (7, 9)]),
            (5, [(4, 5), (7, 9)]),
            (6, [(4, 9)]),
        ]
        for summary in make_all():
            with self.subTest(version=type(summary).__name__):
                self.assertEqual(summary.get_intervals(), [])
                for value, expected in steps:
                    summary.add_num(value)
                    self.assertEqual(summary.get_intervals(), expected)

    def test_empty(self):
        self.check([], [])

    def test_zero(self):
        self.check([0], [(0, 0)])
        self.check([1, 0], [(0, 1)])

    def test_gap_of_one_missing_value_stays_open(self):
        self.check([3, 5], [(3, 3), (5, 5)])
        self.check([5, 3], [(3, 3), (5, 5)])

    def test_extend_left_and_right(self):
        self.check([3, 4], [(3, 4)])
        self.check([4, 3], [(3, 4)])

    def test_fill_gap_between_long_intervals(self):
        self.check([1, 2, 3, 5, 6, 7, 20, 4], [(1, 7), (20, 20)])

    def test_insert_front_middle_back(self):
        self.check([50, 10, 90, 30], [(10, 10), (30, 30), (50, 50), (90, 90)])

    def test_repeats_at_start_inside_and_end(self):
        self.check([2, 3, 4, 2, 3, 4, 3], [(2, 4)])

    def test_repeat_of_an_old_boundary_that_became_interior(self):
        self.check([2, 4, 3, 2, 4, 1, 5, 2, 4], [(1, 5)])

    def test_bad_values_raise_and_change_nothing(self):
        for summary in make_all():
            feed(summary, [0, 1, 7])
            for bad in NOT_VALUES:
                with self.subTest(version=type(summary).__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        summary.add_num(bad)
                    self.assertEqual(summary.get_intervals(), [(0, 1), (7, 7)])

    def test_result_is_a_private_copy(self):
        for summary in make_all():
            feed(summary, [1, 5])
            summary.get_intervals().clear()
            self.assertEqual(summary.get_intervals(), [(1, 1), (5, 5)])

    def test_objects_do_not_share_state(self):
        for first, second in zip(make_all(), make_all()):
            first.add_num(1)
            self.assertEqual(second.get_intervals(), [])

    def test_random_streams_against_brute_force(self):
        rng = random.Random(62)
        for _ in range(300):
            top = rng.choice([3, 10, 40, 200])
            values = []
            summaries = make_all()
            for _ in range(rng.randint(1, 40)):
                value = rng.randint(0, top)
                values.append(value)
                expected = brute_intervals(values)
                for summary in summaries:
                    summary.add_num(value)
                    self.assertEqual(summary.get_intervals(), expected)

    def test_full_standard_range_in_random_order(self):
        values = list(range(10_001))
        random.Random(1).shuffle(values)
        for summary in (StreamIntervals(), WriteHeavyIntervals(),
                        BoundedIntervals(10_000)):
            feed(summary, values[:5_000])
            self.assertEqual(summary.get_intervals(), brute_intervals(values[:5_000]))
            feed(summary, values[5_000:])
            self.assertEqual(summary.get_intervals(), [(0, 10_000)])

    def test_largest_interval_count_in_standard_range(self):
        evens = list(range(10_000, -1, -2))
        got = feed(StreamIntervals(), evens).get_intervals()
        self.assertEqual(len(got), 5_001)
        self.assertEqual(got[0], (0, 0))
        self.assertEqual(got[-1], (10_000, 10_000))

    def test_huge_values(self):
        big = 10 ** 30
        for summary in (StreamIntervals(), WriteHeavyIntervals()):
            feed(summary, [big, 0, big + 1])
            self.assertEqual(summary.get_intervals(), [(0, 0), (big, big + 1)])


class ContainsTests(unittest.TestCase):
    def test_contains(self):
        summary = feed(StreamIntervals(), [0, 4, 5, 6, 9])
        present = [value for value in range(12) if summary.contains(value)]
        self.assertEqual(present, [0, 4, 5, 6, 9])
        self.assertFalse(StreamIntervals().contains(0))

    def test_bad_values(self):
        for bad in NOT_VALUES:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                StreamIntervals().contains(bad)


class RangeAndRemoveTests(unittest.TestCase):
    def build(self, values):
        return feed(EditableIntervals(), values)

    def test_range_example(self):
        summary = self.build([1, 5, 9, 14])
        summary.add_range(4, 8)
        self.assertEqual(summary.get_intervals(), [(1, 1), (4, 9), (14, 14)])

    def test_range_touching_and_not_touching(self):
        cases = [
            ((4, 6), [(1, 2), (4, 6), (8, 9)]),
            ((3, 6), [(1, 6), (8, 9)]),
            ((4, 7), [(1, 2), (4, 9)]),
            ((3, 7), [(1, 9)]),
            ((0, 20), [(0, 20)]),
            ((8, 8), [(1, 2), (8, 9)]),
            ((0, 0), [(0, 2), (8, 9)]),
            ((11, 12), [(1, 2), (8, 9), (11, 12)]),
        ]
        for (low, high), expected in cases:
            with self.subTest(low=low, high=high):
                summary = self.build([1, 2, 8, 9])
                summary.add_range(low, high)
                self.assertEqual(summary.get_intervals(), expected)

    def test_range_on_empty(self):
        summary = EditableIntervals()
        summary.add_range(0, 3)
        self.assertEqual(summary.get_intervals(), [(0, 3)])

    def test_range_bad_input(self):
        summary = self.build([1])
        for low, high in [(5, 4), (-1, 3), (0, -1), (True, 3), (0, 2.5)]:
            with self.subTest(low=low, high=high), self.assertRaises(ValueError):
                summary.add_range(low, high)
        self.assertEqual(summary.get_intervals(), [(1, 1)])

    def test_remove_cases(self):
        cases = [
            (3, True, [(4, 6), (9, 9)]),
            (6, True, [(3, 5), (9, 9)]),
            (5, True, [(3, 4), (6, 6), (9, 9)]),
            (9, True, [(3, 6)]),
            (7, False, [(3, 6), (9, 9)]),
            (0, False, [(3, 6), (9, 9)]),
            (10, False, [(3, 6), (9, 9)]),
        ]
        for value, removed, expected in cases:
            with self.subTest(value=value):
                summary = self.build([3, 4, 5, 6, 9])
                self.assertIs(summary.remove_num(value), removed)
                self.assertEqual(summary.get_intervals(), expected)

    def test_remove_after_repeat_deletes_the_value(self):
        summary = self.build([2, 2, 2])
        self.assertTrue(summary.remove_num(2))
        self.assertEqual(summary.get_intervals(), [])
        self.assertFalse(summary.remove_num(2))

    def test_remove_bad_values(self):
        for bad in NOT_VALUES:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.build([0, 1]).remove_num(bad)

    def test_random_edits_against_a_set(self):
        rng = random.Random(620)
        for _ in range(300):
            top = rng.choice([4, 15, 40])
            truth = set()
            summary = EditableIntervals()
            for _ in range(40):
                action = rng.choice(["add", "range", "remove", "remove"])
                value = rng.randint(0, top)
                if action == "add":
                    summary.add_num(value)
                    truth.add(value)
                elif action == "range":
                    high = rng.randint(value, min(top, value + 8))
                    summary.add_range(value, high)
                    truth.update(range(value, high + 1))
                else:
                    self.assertEqual(summary.remove_num(value), value in truth)
                    truth.discard(value)
                self.assertEqual(summary.get_intervals(), brute_intervals(truth))
                probe = rng.randint(0, top)
                self.assertEqual(summary.contains(probe), probe in truth)


class BoundedTests(unittest.TestCase):
    def test_limit_is_inclusive(self):
        summary = feed(BoundedIntervals(3), [3, 0])
        self.assertEqual(summary.get_intervals(), [(0, 0), (3, 3)])
        with self.assertRaises(ValueError):
            summary.add_num(4)

    def test_domain_with_one_value(self):
        self.assertEqual(feed(BoundedIntervals(0), [0]).get_intervals(), [(0, 0)])

    def test_bad_limit(self):
        for bad in NOT_VALUES:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                BoundedIntervals(bad)


class MergeSummariesTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            merge_summaries([(1, 3), (10, 12)], [(4, 5), (7, 7), (11, 15)]),
            [(1, 5), (7, 7), (10, 15)],
        )

    def test_edges(self):
        self.assertEqual(merge_summaries([], []), [])
        self.assertEqual(merge_summaries([(0, 2)], []), [(0, 2)])
        self.assertEqual(merge_summaries([], [(0, 2)]), [(0, 2)])
        self.assertEqual(merge_summaries([(0, 9)], [(2, 3)]), [(0, 9)])
        self.assertEqual(merge_summaries([(0, 1)], [(3, 3)]), [(0, 1), (3, 3)])

    def test_equal_starts_and_chains_of_touching_intervals(self):
        self.assertEqual(merge_summaries([(2, 2)], [(2, 9)]), [(2, 9)])
        self.assertEqual(merge_summaries([(2, 9)], [(2, 2)]), [(2, 9)])
        self.assertEqual(
            merge_summaries([(0, 0), (2, 2), (4, 4)], [(1, 1), (3, 3)]), [(0, 4)]
        )

    def test_inputs_are_not_changed(self):
        a, b = [(1, 2)], [(3, 4)]
        merge_summaries(a, b)
        self.assertEqual((a, b), ([(1, 2)], [(3, 4)]))

    def test_bad_summaries(self):
        bad_lists = [
            [(3, 2)],
            [(-1, 2)],
            [(5, 6), (1, 2)],
            [(1, 4), (3, 6)],
            [(1, 2), (3, 4)],  # Touching intervals should already be joined.
            [(1, 2, 3)],
            [()],
            [5],
            [None],
            ["12"],
            [(0, True)],
            None,
            5,
        ]
        for bad in bad_lists:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    merge_summaries(bad, [])
                with self.assertRaises(ValueError):
                    merge_summaries([], bad)

    def test_random_unions(self):
        rng = random.Random(6200)
        for _ in range(2_000):
            top = rng.choice([3, 12, 40])
            a = [rng.randint(0, top) for _ in range(rng.randint(0, 15))]
            b = [rng.randint(0, top) for _ in range(rng.randint(0, 15))]
            self.assertEqual(
                merge_summaries(brute_intervals(a), brute_intervals(b)),
                brute_intervals(a + b),
            )


if __name__ == "__main__":
    unittest.main()
