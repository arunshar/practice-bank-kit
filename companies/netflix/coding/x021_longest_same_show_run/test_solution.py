"""Tests for x021. Run: practicebank test x021 --target solution"""
import random
import unittest

from solution import (
    SameRunStream,
    longest_run_per_show,
    longest_same_run,
    longest_same_run_details,
    longest_same_run_fewer_reads,
    longest_same_run_in_parts,
    longest_step_up_run,
)

LENGTH_LIMIT = 200_000

# (shows, best length, details of the first best block)
EXAMPLES = [
    ([5, 5, 2, 2, 2, 5], 3, (2, 2, 3)),
    ([7, 7, 1, 7, 7, 7], 3, (7, 3, 3)),
    ([1, 2, 1, 2], 1, (1, 0, 1)),
    ([4, 4, 4, 4], 4, (4, 0, 4)),
    ([9], 1, (9, 0, 1)),
    ([], 0, None),
]
EDGE_CASES = [
    ([3, 3, 1, 2], 2, (3, 0, 2)),  # best block at the front
    ([1, 2, 3, 3], 2, (3, 2, 2)),  # best block at the very end
    ([1, 1, 2, 2], 2, (1, 0, 2)),  # tie, the earlier block wins
    ([0, 0, 1], 2, (0, 0, 2)),  # zero is an ordinary id
    ([-1, 5, -1, -1], 2, (-1, 2, 2)),  # negative ids are ordinary ids
    ([10**30, 10**30], 2, (10**30, 0, 2)),
]
BAD_IDS = [True, False, 1.0, "1", None]


def brute_blocks(shows, is_legal):
    """Return (start, length) of the first longest legal block, by full search."""
    for length in range(len(shows), 0, -1):
        for start in range(len(shows) - length + 1):
            if is_legal(shows[start:start + length]):
                return start, length
    return 0, 0


def all_same(block):
    return len(set(block)) == 1


def steps_up(block):
    return block == list(range(block[0], block[0] + len(block)))


def random_lists(seed, rounds=1500, max_length=10):
    rng = random.Random(seed)
    for _ in range(rounds):
        kinds = rng.randint(1, 4)
        yield rng, [rng.randint(-1, kinds - 2) for _ in range(rng.randint(0, max_length))]


def random_split(rng, shows):
    """Cut a list into consecutive parts, some of which may be empty."""
    cuts = sorted(rng.randint(0, len(shows)) for _ in range(rng.randint(0, 5)))
    borders = [0] + cuts + [len(shows)]
    return [shows[a:b] for a, b in zip(borders, borders[1:])]


class CountingList:
    """A read-only list that counts reads by index."""

    def __init__(self, values):
        self.values = values
        self.reads = 0

    def __len__(self):
        return len(self.values)

    def __getitem__(self, index):
        if not 0 <= index < len(self.values):
            raise AssertionError(f"read outside the list at {index}")
        self.reads += 1
        return self.values[index]


class BaseTests(unittest.TestCase):
    def test_examples(self):
        for shows, length, _ in EXAMPLES:
            with self.subTest(shows=shows):
                self.assertEqual(longest_same_run(shows), length)

    def test_edges(self):
        for shows, length, _ in EDGE_CASES:
            with self.subTest(shows=shows):
                self.assertEqual(longest_same_run(shows), length)

    def test_bad_ids(self):
        for bad in BAD_IDS:
            for shows in ([bad], [1, bad], [bad, 1]):
                for function in (longest_same_run, longest_step_up_run,
                                 longest_same_run_details, longest_run_per_show):
                    with self.subTest(shows=shows, function=function.__name__):
                        with self.assertRaises(ValueError):
                            function(shows)

    def test_random_against_brute_force(self):
        for _, shows in random_lists(21):
            before = list(shows)
            self.assertEqual(longest_same_run(shows), brute_blocks(shows, all_same)[1], shows)
            self.assertEqual(shows, before)

    def test_large(self):
        half = LENGTH_LIMIT // 2
        self.assertEqual(longest_same_run([1] * LENGTH_LIMIT), LENGTH_LIMIT)
        self.assertEqual(longest_same_run(list(range(half)) + [half] * half), half)


class AdversarialTests(unittest.TestCase):
    def test_one_shot_iterators(self):
        shows = [0, 0, -1, -1, -1]
        self.assertEqual(longest_same_run(iter(shows)), 3)
        self.assertEqual(longest_run_per_show(iter(shows)), {0: 2, -1: 3})
        self.assertEqual(longest_same_run_details(iter(shows)), (-1, 2, 3))
        self.assertEqual(SameRunStream().feed(iter(shows)), 3)
        self.assertEqual(longest_same_run_in_parts(iter([iter([0]), iter([0, -1])])), 2)

    def test_block_that_wins_by_one_at_each_place(self):
        # The long block starts right after a block that is one shorter.
        for best in range(1, 9):
            for tail in ([], [3], [3, 4]):
                shows = [1] * best + [2] * (best + 1) + tail
                with self.subTest(shows=shows):
                    self.assertEqual(longest_same_run_fewer_reads(CountingList(shows)), best + 1)
                    self.assertEqual(longest_same_run_details(shows), (2, best, best + 1))
                    for cut in range(len(shows) + 1):
                        parts = [shows[:cut], shows[cut:]]
                        self.assertEqual(longest_same_run_in_parts(parts), best + 1)


class VariantTests(unittest.TestCase):
    def test_step_up(self):
        cases = [
            ([], 0), ([8], 1), ([3, 4, 5, 5, 6], 3), ([5, 4, 3], 1), ([1, 3, 5], 1),
            ([-1, 0, 1], 3), ([0, 1], 2), ([2, 2, 2], 1), ([9, 1, 2, 3], 3),
        ]
        for shows, length in cases:
            with self.subTest(shows=shows):
                self.assertEqual(longest_step_up_run(shows), length)

    def test_step_up_random(self):
        for _, shows in random_lists(22):
            self.assertEqual(longest_step_up_run(shows), brute_blocks(shows, steps_up)[1], shows)

    def test_details(self):
        for shows, _, details in EXAMPLES + EDGE_CASES:
            with self.subTest(shows=shows):
                self.assertEqual(longest_same_run_details(shows), details)

    def test_details_random(self):
        for _, shows in random_lists(23):
            start, length = brute_blocks(shows, all_same)
            expected = (shows[start], start, length) if shows else None
            self.assertEqual(longest_same_run_details(shows), expected, shows)

    def test_per_show(self):
        self.assertEqual(longest_run_per_show([]), {})
        self.assertEqual(longest_run_per_show([5, 5, 2, 5]), {5: 2, 2: 1})
        self.assertEqual(longest_run_per_show([0, 1, 1, 0, 0, 0]), {0: 3, 1: 2})

    def test_per_show_random(self):
        for _, shows in random_lists(24):
            expected = {
                show: brute_blocks(shows, lambda block, s=show: set(block) == {s})[1]
                for show in set(shows)
            }
            self.assertEqual(longest_run_per_show(shows), expected, shows)

    def test_fewer_reads_same_answer(self):
        for shows, length, _ in EXAMPLES + EDGE_CASES:
            with self.subTest(shows=shows):
                self.assertEqual(longest_same_run_fewer_reads(CountingList(shows)), length)

    def test_fewer_reads_random(self):
        for _, shows in random_lists(25, rounds=3000, max_length=14):
            expected = brute_blocks(shows, all_same)[1]
            self.assertEqual(longest_same_run_fewer_reads(CountingList(shows)), expected, shows)

    def test_fewer_reads_really_skips(self):
        shows = CountingList([-1] * 1000 + list(range(99_000)))
        self.assertEqual(longest_same_run_fewer_reads(shows), 1000)
        self.assertLess(shows.reads, 5000)

    def test_fewer_reads_stays_linear(self):
        for values in ([1] * 5000, list(range(5000)), [i // 2 for i in range(5000)],
                       [7] * 2500 + [8] * 2500):
            shows = CountingList(values)
            longest_same_run_fewer_reads(shows)
            self.assertLessEqual(shows.reads, 3 * len(values))


class FollowUpTests(unittest.TestCase):
    def test_stream(self):
        stream = SameRunStream()
        self.assertEqual(stream.feed([]), 0)
        self.assertEqual(stream.feed([4, 4]), 2)
        self.assertEqual(stream.feed([]), 2)
        self.assertEqual(stream.feed([4, 1]), 3)  # the block crosses the border
        self.assertEqual(stream.feed([4, 4]), 3)  # a returning show starts again

    def test_stream_rejects_a_bad_batch_as_a_whole(self):
        for bad in BAD_IDS:
            stream = SameRunStream()
            stream.feed([4, 4])
            with self.assertRaises(ValueError):
                stream.feed([4, 4, bad])
            self.assertEqual(stream.feed([]), 2)
            self.assertEqual(stream.feed([4]), 3)

    def test_stream_random(self):
        for rng, shows in random_lists(26):
            stream = SameRunStream()
            seen = []
            for batch in random_split(rng, shows):
                seen += batch
                self.assertEqual(stream.feed(batch), brute_blocks(seen, all_same)[1], seen)

    def test_parts(self):
        cases = [
            ([], 0), ([[]], 0), ([[], []], 0), ([[1, 1]], 2),
            ([[1, 1], [1]], 3),
            ([[2, 1], [1, 1], [1, 2]], 4),  # the block covers a whole middle part
            ([[1], [], [], [1]], 2),  # empty parts do not break a block
            ([[1], [1], [1], [1], [1]], 5),
            ([[1, 1], [2, 2]], 2),
            ([[1, 2], [1, 1]], 2),
        ]
        for parts, length in cases:
            with self.subTest(parts=parts):
                self.assertEqual(longest_same_run_in_parts(parts), length)

    def test_parts_bad_id(self):
        for bad in BAD_IDS:
            with self.assertRaises(ValueError):
                longest_same_run_in_parts([[1], [bad]])

    def test_parts_random(self):
        for rng, shows in random_lists(27, rounds=3000):
            parts = random_split(rng, shows)
            self.assertEqual(
                longest_same_run_in_parts(parts), brute_blocks(shows, all_same)[1], parts)


if __name__ == "__main__":
    unittest.main()
