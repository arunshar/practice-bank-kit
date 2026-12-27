import random
import unittest
from itertools import product

from solution import (
    ChunkTracker,
    merged_after_each,
    merged_after_each_half_open,
    sizes_after_each,
    solve_text,
)

BAD_CHUNKS = [
    (-1, 3), (-5, -2), (4, 3), (True, 3), (0, True), (1.0, 2), ("1", 2),
    (None, 2),
]
BAD_PAIRS = BAD_CHUNKS + [(1,), (1, 2, 3), (), 5, "12", None]


def runs(values):
    """Group a set of byte positions into sorted inclusive runs."""
    result = []
    for value in sorted(values):
        if result and result[-1][1] == value - 1:
            result[-1] = (result[-1][0], value)
        else:
            result.append((value, value))
    return result


def brute_snapshots(chunks):
    """Keep every received byte in a set and regroup after each chunk."""
    seen = set()
    snapshots = []
    for start, end in chunks:
        seen.update(range(start, end + 1))
        snapshots.append(runs(seen))
    return snapshots


def random_chunks(rng, limit, longest):
    chunks = []
    for _ in range(rng.randint(1, 25)):
        start = rng.randint(0, limit)
        chunks.append((start, start + rng.randint(0, longest)))
    return chunks


class BaseTests(unittest.TestCase):
    def last(self, *chunks):
        return merged_after_each(chunks)[-1]

    def test_source_example_adjacent_pair(self):
        self.assertEqual(merged_after_each([[1, 3], [4, 6]]), [[(1, 3)], [(1, 6)]])

    def test_source_example_four_chunks(self):
        self.assertEqual(
            merged_after_each([(1, 3), (7, 9), (4, 6), (12, 12)]),
            [[(1, 3)], [(1, 3), (7, 9)], [(1, 9)], [(1, 9), (12, 12)]],
        )

    def test_own_example(self):
        self.assertEqual(
            merged_after_each(
                [(20, 29), (0, 4), (6, 9), (22, 25), (5, 5), (8, 40)]
            ),
            [
                [(20, 29)],
                [(0, 4), (20, 29)],
                [(0, 4), (6, 9), (20, 29)],
                [(0, 4), (6, 9), (20, 29)],
                [(0, 9), (20, 29)],
                [(0, 40)],
            ],
        )

    def test_no_chunks(self):
        self.assertEqual(merged_after_each([]), [])
        self.assertEqual(ChunkTracker().ranges(), [])

    def test_touching_on_each_side(self):
        self.assertEqual(self.last((4, 6), (1, 3)), [(1, 6)])
        self.assertEqual(self.last((1, 3), (4, 6)), [(1, 6)])

    def test_gap_of_one_byte_on_each_side(self):
        self.assertEqual(self.last((1, 3), (5, 6)), [(1, 3), (5, 6)])
        self.assertEqual(self.last((5, 6), (1, 3)), [(1, 3), (5, 6)])

    def test_shared_endpoint(self):
        self.assertEqual(self.last((1, 3), (3, 6)), [(1, 6)])
        self.assertEqual(self.last((3, 6), (1, 3)), [(1, 6)])

    def test_repeat_and_contained_and_containing(self):
        self.assertEqual(self.last((2, 8), (2, 8)), [(2, 8)])
        self.assertEqual(self.last((2, 8), (4, 5)), [(2, 8)])
        self.assertEqual(self.last((4, 5), (2, 8)), [(2, 8)])

    def test_single_bytes_and_byte_zero(self):
        self.assertEqual(self.last((0, 0)), [(0, 0)])
        self.assertEqual(self.last((0, 0), (2, 2)), [(0, 0), (2, 2)])
        self.assertEqual(self.last((0, 0), (2, 2), (1, 1)), [(0, 2)])
        self.assertEqual(self.last((5, 5), (0, 0)), [(0, 0), (5, 5)])

    def test_bridge_stops_at_the_right_ranges(self):
        chunks = [(0, 1), (4, 5), (8, 9), (12, 13), (16, 17), (6, 11)]
        self.assertEqual(self.last(*chunks), [(0, 1), (4, 13), (16, 17)])

    def test_reverse_order(self):
        chunks = [(i, i) for i in range(9, -1, -1)]
        self.assertEqual(
            merged_after_each(chunks), [[(i, 9)] for i in range(9, -1, -1)]
        )

    def test_large_offsets(self):
        big = 2**63 - 1
        self.assertEqual(self.last((big, big), (0, big - 1)), [(0, big)])
        self.assertEqual(self.last((0, 10**9), (10**9, 10**9)), [(0, 10**9)])

    def test_snapshots_are_independent(self):
        tracker = ChunkTracker()
        tracker.add_chunk(1, 3)
        before = tracker.ranges()
        tracker.add_chunk(4, 6)
        self.assertEqual(before, [(1, 3)])
        before.clear()
        self.assertEqual(tracker.ranges(), [(1, 6)])

    def test_input_is_not_changed(self):
        chunks = [[4, 6], [1, 3]]
        merged_after_each(chunks)
        self.assertEqual(chunks, [[4, 6], [1, 3]])

    def test_bad_chunk_leaves_state(self):
        tracker = ChunkTracker()
        tracker.add_chunk(2, 4)
        for start, end in BAD_CHUNKS:
            with self.subTest(chunk=(start, end)):
                with self.assertRaises(ValueError):
                    tracker.add_chunk(start, end)
                self.assertEqual(tracker.ranges(), [(2, 4)])
                self.assertEqual(tracker.received_bytes(), 3)

    def test_bad_pairs_in_every_list_function(self):
        for function in (
            merged_after_each, sizes_after_each, merged_after_each_half_open
        ):
            for pair in BAD_PAIRS:
                with self.subTest(function=function.__name__, pair=pair):
                    with self.assertRaises(ValueError):
                        function([(0, 1), pair])

    def test_one_missing_byte_on_both_sides_then_one_side_closes(self):
        self.assertEqual(
            merged_after_each([(0, 4), (10, 14), (6, 8), (9, 9), (5, 5)])[2:],
            [[(0, 4), (6, 8), (10, 14)], [(0, 4), (6, 14)], [(0, 14)]],
        )

    def test_every_order_of_three_small_chunks(self):
        chunks = [(a, b) for a in range(6) for b in range(a, 6)]
        for trio in product(chunks, repeat=3):
            self.assertEqual(merged_after_each(trio), brute_snapshots(trio), trio)

    def test_chunks_may_come_from_a_generator(self):
        self.assertEqual(
            merged_after_each((i, i) for i in (2, 0, 1)),
            [[(2, 2)], [(0, 0), (2, 2)], [(0, 2)]],
        )

    def test_random_against_byte_set(self):
        rng = random.Random(8)
        for _ in range(1500):
            chunks = random_chunks(rng, rng.choice([8, 30, 80]), rng.choice([0, 2, 12]))
            self.assertEqual(merged_after_each(chunks), brute_snapshots(chunks), chunks)


class TextTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(
            solve_text("4\n1 3\n7 9\n4 6\n12 12\n"),
            "[1,3]\n[1,3] [7,9]\n[1,9]\n[1,9] [12,12]",
        )

    def test_one_chunk(self):
        self.assertEqual(solve_text("1\n0 0"), "[0,0]")

    def test_bad_text(self):
        for text in (
            "", "0", "2\n1 3", "1\n1 3 5", "1\n1 3\n4 6", "1\n1", "1\n3 1",
            "1\n-1 3", "1\n+1 3", "1\n1_0 30", "1\n1.0 3", "x\n1 3",
            "1\n\u0661 3", "1\n1 \u00b2",
        ):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve_text(text)


class SizesTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            sizes_after_each([(1, 3), (7, 9), (4, 6), (12, 12)]),
            [(1, 3), (2, 6), (1, 9), (2, 10)],
        )
        self.assertEqual(sizes_after_each([]), [])

    def test_random_against_byte_set(self):
        rng = random.Random(80)
        for _ in range(500):
            chunks = random_chunks(rng, 60, 10)
            expected = [
                (len(snap), sum(b - a + 1 for a, b in snap))
                for snap in brute_snapshots(chunks)
            ]
            self.assertEqual(sizes_after_each(chunks), expected, chunks)

    def test_many_separate_chunks_then_one_bridge(self):
        count = 20_000
        order = list(range(count))
        random.Random(3).shuffle(order)
        chunks = [(10 * i, 10 * i + 4) for i in order]
        chunks.append((0, 10 * count))
        sizes = sizes_after_each(chunks)
        self.assertEqual(sizes[-2], (count, 5 * count))
        self.assertEqual(sizes[-1], (1, 10 * count + 1))


class MissingTests(unittest.TestCase):
    def tracker(self, *chunks):
        tracker = ChunkTracker()
        for start, end in chunks:
            tracker.add_chunk(start, end)
        return tracker

    def test_example(self):
        tracker = self.tracker((1, 3), (7, 9), (4, 6), (12, 12))
        self.assertEqual(tracker.missing(15), [(0, 0), (10, 11), (13, 14)])
        self.assertEqual(tracker.missing(13), [(0, 0), (10, 11)])

    def test_nothing_received_and_complete(self):
        self.assertEqual(self.tracker().missing(0), [])
        self.assertEqual(self.tracker().missing(1), [(0, 0)])
        self.assertEqual(self.tracker((0, 4)).missing(5), [])
        self.assertEqual(self.tracker((0, 4)).missing(6), [(5, 5)])

    def test_bad_size(self):
        tracker = self.tracker((0, 4))
        for size in (4, 0, -1, True, 5.0, None):
            with self.subTest(size=size):
                with self.assertRaises(ValueError):
                    tracker.missing(size)

    def test_random_against_byte_set(self):
        rng = random.Random(18)
        for _ in range(500):
            chunks = random_chunks(rng, 40, 6)
            seen = {b for s, e in chunks for b in range(s, e + 1)}
            size = max(seen) + 1 + rng.randint(0, 3)
            self.assertEqual(
                self.tracker(*chunks).missing(size), runs(set(range(size)) - seen)
            )


class HalfOpenTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            merged_after_each_half_open([(0, 3), (4, 6), (3, 4), (9, 9)]),
            [[(0, 3)], [(0, 3), (4, 6)], [(0, 6)], [(0, 6)]],
        )

    def test_empty_chunk_first(self):
        self.assertEqual(merged_after_each_half_open([(0, 0), (0, 1)]), [[], [(0, 1)]])

    def test_random_against_byte_set(self):
        rng = random.Random(28)
        for _ in range(500):
            chunks = random_chunks(rng, 40, 6)
            seen = set()
            expected = []
            for start, stop in chunks:
                seen.update(range(start, stop))
                expected.append([(a, b + 1) for a, b in runs(seen)])
            self.assertEqual(merged_after_each_half_open(chunks), expected, chunks)


if __name__ == "__main__":
    unittest.main()
