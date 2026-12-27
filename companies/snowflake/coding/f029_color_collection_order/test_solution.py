import itertools
import random
import tracemalloc
import unittest

from solution import RecordCollection, sort_colors, sort_in_order


class StrictCollection:
    """Offers only getColor and swap, checks indices and limits the calls."""

    def __init__(self, colors):
        self.records = [(color, i) for i, color in enumerate(colors)]
        self.limit = 4 * len(self.records) + 8
        self.reads = 0
        self.swaps = 0

    def _require_index(self, i):
        if not 0 <= i < len(self.records):
            raise IndexError(i)

    def getColor(self, i):
        self._require_index(i)
        self.reads += 1
        if self.reads > self.limit:
            raise AssertionError("too many getColor calls")
        return self.records[i][0]

    def swap(self, i, j):
        self._require_index(i)
        self._require_index(j)
        self.swaps += 1
        if self.swaps > self.limit:
            raise AssertionError("too many swap calls")
        self.records[i], self.records[j] = self.records[j], self.records[i]

    def seen(self):
        return [color for color, _ in self.records]


def brute_force(colors, order):
    """Quadratic reference: collect the colors one at a time."""
    return [c for wanted in order for c in colors if c == wanted]


EXAMPLES = [
    ([2, 1, 0, 2, 0], [0, 0, 1, 2, 2]),
    ([], []),
    ([1, 1, 1], [1, 1, 1]),
    ([0, 0, 1, 2], [0, 0, 1, 2]),
    ([2, 2, 1, 1, 0], [0, 1, 1, 2, 2]),
    ([1, 2, 1, 1, 0, 1], [0, 1, 1, 1, 1, 2]),
]


class RecordCollectionTests(unittest.TestCase):
    def test_get_and_swap(self):
        records = RecordCollection([2, 0, 1])
        records.swap(0, 2)
        self.assertEqual(records.colors(), [1, 0, 2])
        self.assertEqual(records.getColor(2), 2)
        records.swap(1, 1)
        self.assertEqual(records.colors(), [1, 0, 2])

    def test_bad_indices(self):
        records = RecordCollection([2, 0, 1])
        for bad in (-1, 3):
            with self.assertRaises(IndexError):
                records.getColor(bad)
            with self.assertRaises(IndexError):
                records.swap(0, bad)
            with self.assertRaises(IndexError):
                records.swap(bad, 0)
        self.assertEqual(records.colors(), [2, 0, 1])

    def test_input_and_snapshot_are_copies(self):
        source = [2, 0]
        records = RecordCollection(source)
        sort_colors(records, 2)
        self.assertEqual(source, [2, 0])
        records.colors().clear()
        self.assertEqual(records.colors(), [0, 2])


class SortColorsTests(unittest.TestCase):
    def test_examples(self):
        for before, after in EXAMPLES:
            with self.subTest(before=before):
                records = StrictCollection(before)
                self.assertIsNone(sort_colors(records, len(before)))
                self.assertEqual(records.seen(), after)

    def test_every_input_up_to_length_seven(self):
        for n in range(8):
            for colors in itertools.product((0, 1, 2), repeat=n):
                records = StrictCollection(colors)
                sort_colors(records, n)
                self.assertEqual(records.seen(), brute_force(colors, (0, 1, 2)))

    def test_random_against_brute_force(self):
        rng = random.Random(29)
        for _ in range(400):
            n = rng.randrange(60)
            colors = [rng.choice((0, 1, 1, 2)) for _ in range(n)]
            records = StrictCollection(colors)
            sort_colors(records, n)
            self.assertEqual(records.seen(), brute_force(colors, (0, 1, 2)))
            # The original records are all still present.
            self.assertEqual(
                sorted(i for _, i in records.records), list(range(n))
            )

    def test_large_input_stays_linear(self):
        n = 20000
        for colors in ([2] * n, [i % 3 for i in range(n)], [2 - i * 3 // n for i in range(n)]):
            records = StrictCollection(colors)
            sort_colors(records, n)
            self.assertEqual(records.seen(), sorted(colors))

    def test_no_copy_of_the_colors(self):
        n = 20000
        records = StrictCollection([2 - i % 3 for i in range(n)])
        tracemalloc.start()
        try:
            base = tracemalloc.get_traced_memory()[0]
            tracemalloc.reset_peak()
            sort_colors(records, n)
            peak = tracemalloc.get_traced_memory()[1] - base
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 16000)

    def test_unknown_color(self):
        for bad in (-1, 3, "R", None):
            for place in range(3):
                colors = [2, 0]
                colors.insert(place, bad)
                records = StrictCollection(colors)
                with self.assertRaises(ValueError):
                    sort_colors(records, 3)
                self.assertEqual(sorted(i for _, i in records.records), [0, 1, 2])

    def test_count_rules(self):
        for bad in (-1, 1.0, "2", None, True):
            with self.assertRaises(ValueError):
                sort_colors(StrictCollection([1, 0]), bad)
        records = StrictCollection([2, 1, 0, 0])
        sort_colors(records, 2)
        self.assertEqual(records.seen(), [1, 2, 0, 0])
        with self.assertRaises(IndexError):
            sort_colors(StrictCollection([2, 0]), 3)


class SortInOrderTests(unittest.TestCase):
    def test_letters(self):
        records = StrictCollection("BGRBR")
        self.assertIsNone(sort_in_order(records, 5, "RGB"))
        self.assertEqual(records.seen(), list("RRGBB"))

    def test_base_examples(self):
        for before, after in EXAMPLES:
            records = StrictCollection(before)
            sort_in_order(records, len(before), [0, 1, 2])
            self.assertEqual(records.seen(), after)

    def test_random_orders_and_color_counts(self):
        rng = random.Random(2906)
        for _ in range(500):
            order = rng.sample(range(-5, 15), rng.randint(1, 8))
            colors = [rng.choice(order) for _ in range(rng.randrange(50))]
            records = StrictCollection(colors)
            sort_in_order(records, len(colors), order)
            self.assertEqual(records.seen(), brute_force(colors, order))
            self.assertEqual(
                sorted(i for _, i in records.records), list(range(len(colors)))
            )

    def test_unused_and_single_colors(self):
        records = StrictCollection([7, 5, 7])
        sort_in_order(records, 3, [9, 7, 6, 5])
        self.assertEqual(records.seen(), [7, 7, 5])
        records = StrictCollection([4, 4])
        sort_in_order(records, 2, [4])
        self.assertEqual(records.seen(), [4, 4])

    def test_bad_input_changes_nothing(self):
        cases = [
            ([2, 1, 0, 5], 4, [0, 1, 2]),
            ([2, 1, 0], 3, [0, 1, 2, 1]),
            ([2, 1, 0], 3, []),
            ([2, 1, 0], -1, [0, 1, 2]),
            ([2, 1, 0], True, [0, 1, 2]),
        ]
        for colors, count, order in cases:
            with self.subTest(colors=colors, count=count, order=order):
                records = StrictCollection(colors)
                with self.assertRaises(ValueError):
                    sort_in_order(records, count, order)
                self.assertEqual(records.seen(), colors)

    def test_empty_and_prefix(self):
        sort_in_order(StrictCollection([]), 0, [])
        records = StrictCollection([2, 1, 0, 0])
        sort_in_order(records, 3, [0, 1, 2])
        self.assertEqual(records.seen(), [0, 1, 2, 0])

class AdversarialTests(unittest.TestCase):
    def test_exact_reads_and_swap_bound(self):
        for n in range(8):
            for colors in itertools.product((0, 1, 2), repeat=n):
                records = StrictCollection(colors)
                sort_colors(records, n)
                self.assertEqual(records.reads, n)
                self.assertLessEqual(records.swaps, n - colors.count(1))
                records = StrictCollection(colors)
                sort_in_order(records, n, (0, 1, 2))
                self.assertEqual(records.reads, 2 * n)
                self.assertLessEqual(records.swaps, n)

    def test_swapped_in_record_is_read(self):
        for colors in ([1, 2, 0], [2, 1, 2], [2, 0, 2, 0], [1, 0]):
            records = StrictCollection(colors)
            sort_colors(records, len(colors))
            self.assertEqual(records.seen(), sorted(colors))

    def test_text_digits_are_unknown(self):
        for bad in ("1", "\u0661"):
            with self.assertRaises(ValueError):
                sort_colors(StrictCollection([0, bad]), 2)
            records = StrictCollection([2, 0, bad])
            with self.assertRaises(ValueError):
                sort_in_order(records, 3, (0, 1, 2))
            self.assertEqual(records.seen(), [2, 0, bad])


if __name__ == "__main__":
    unittest.main()
