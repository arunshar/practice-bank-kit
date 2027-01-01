"""Tests for p129. Run with: practicebank test p129 --target solution"""
import itertools
import random
import unittest

from solution import (
    MountainStream,
    count_mountains,
    longest_flat_top_mountain,
    longest_mountain,
    longest_mountain_span,
)


def is_mountain(piece):
    """Apply the two rules of the question directly."""
    if len(piece) < 3:
        return False
    return any(
        all(piece[j] < piece[j + 1] for j in range(peak))
        and all(piece[j] > piece[j + 1] for j in range(peak, len(piece) - 1))
        for peak in range(1, len(piece) - 1)
    )


def is_flat_top(piece):
    """A flat-top mountain becomes a plain one when the copies of its maximum shrink to one."""
    if not piece:
        return False
    first = piece.index(max(piece))
    copies = piece.count(piece[first])
    if piece[first:first + copies] != [piece[first]] * copies:
        return False
    return is_mountain(piece[:first + 1] + piece[first + copies:])


def brute_pieces(arr, rule=is_mountain):
    """Return (start, end) of every contiguous piece that meets the rule."""
    n = len(arr)
    return [(s, e) for s in range(n) for e in range(s, n) if rule(arr[s:e + 1])]


def brute_length(arr, rule=is_mountain):
    return max((e - s + 1 for s, e in brute_pieces(arr, rule)), default=0)


def brute_span(arr):
    pieces = brute_pieces(arr)
    return min(pieces, key=lambda p: (p[0] - p[1], p[0])) if pieces else None


def streamed(arr):
    stream = MountainStream()
    answer = 0
    for value in arr:
        answer = stream.add(value)
    return answer


# (arr, longest length, leftmost longest span, number of mountains)
SOURCE_EXAMPLES = [
    ([2, 1, 4, 7, 3, 2, 5], 5, (1, 5), 4),
    ([2, 2, 2], 0, None, 0),
]
OWN_CASES = [
    ([1, 2, 3], 0, None, 0),
    ([3, 2, 1], 0, None, 0),
    ([1, 2, 2, 1], 0, None, 0),
    ([1, 3, 2, 5, 4, 0], 4, (2, 5), 3),
    ([], 0, None, 0),
    ([7], 0, None, 0),
    ([1, 2], 0, None, 0),
    ([2, 1], 0, None, 0),
    ([0, 1, 0], 3, (0, 2), 1),
    ([1, 3, 2, 4, 1], 3, (0, 2), 2),             # a tie, and the two share the 2
    ([5, 4, 1, 2, 0], 3, (2, 4), 1),             # a fall before the first rise
    ([0, 1, 0, 0, 1, 2, 0], 4, (3, 6), 3),       # equal items separate the two
    ([1, 1, 2, 1, 1], 3, (1, 3), 1),             # equal items on both sides
    ([0, 1, 2, 3, 0], 5, (0, 4), 3),             # ends at the last item
    ([0, 9, 8, 7, 6, 6], 5, (0, 4), 3),          # starts at the first item
    ([10**4, 0, 10**4, 0], 3, (1, 3), 1),
]
CASES = SOURCE_EXAMPLES + OWN_CASES


class BaseTests(unittest.TestCase):
    def test_cases(self):
        for arr, length, _, _ in CASES:
            with self.subTest(arr=arr):
                self.assertEqual(longest_mountain(arr), length)

    def test_input_unchanged(self):
        arr = [2, 1, 4, 7, 3, 2, 5]
        for function in (longest_mountain, longest_mountain_span, count_mountains,
                         longest_flat_top_mountain):
            function(arr)
            self.assertEqual(arr, [2, 1, 4, 7, 3, 2, 5], function.__name__)

    def test_largest_stated_size(self):
        n = 10**4
        up, down = list(range(n // 2)), list(range(n // 2, 0, -1))
        self.assertEqual(longest_mountain(up + down), n)
        self.assertEqual(longest_mountain(list(range(n))), 0)
        self.assertEqual(longest_mountain([5] * n), 0)
        self.assertEqual(longest_mountain([0, 1] * (n // 2)), 3)


class SpanTests(unittest.TestCase):
    def test_cases(self):
        for arr, _, span, _ in CASES:
            with self.subTest(arr=arr):
                self.assertEqual(longest_mountain_span(arr), span)


class StreamTests(unittest.TestCase):
    def test_cases(self):
        for arr, length, _, _ in CASES:
            with self.subTest(arr=arr):
                self.assertEqual(streamed(arr), length)

    def test_answer_after_every_value(self):
        stream = MountainStream()
        answers = [stream.add(v) for v in [2, 1, 4, 7, 3, 2, 5]]
        self.assertEqual(answers, [0, 0, 0, 0, 4, 5, 5])

    def test_streams_do_not_share_state(self):
        first, second = MountainStream(), MountainStream()
        for value in (1, 2, 1):
            first.add(value)
        self.assertEqual(second.add(0), 0)


class CountTests(unittest.TestCase):
    def test_cases(self):
        for arr, _, _, count in CASES:
            with self.subTest(arr=arr):
                self.assertEqual(count_mountains(arr), count)

    def test_one_high_peak(self):
        arr = list(range(5001)) + list(range(4999, 0, -1))
        self.assertEqual(len(arr), 10**4)
        self.assertEqual(count_mountains(arr), 5000 * 4999)


class FlatTopTests(unittest.TestCase):
    def test_cases(self):
        for arr, expected in [
            ([1, 2, 2, 1], 4),
            ([2, 2, 2], 0),
            ([1, 2, 2], 0),
            ([2, 2, 1], 0),
            ([1, 2, 2, 3, 1], 3),            # a flat part below the peak is not allowed
            ([1, 3, 2, 2, 1], 3),            # a flat part on the way down ends the piece
            ([0, 5, 5, 5, 4, 6, 6, 0], 5),
            ([2, 1, 4, 7, 3, 2, 5], 5),
            ([0, 1, 1, 2, 2, 0, 1], 4),
            ([], 0),
            ([3], 0),
        ]:
            with self.subTest(arr=arr):
                self.assertEqual(longest_flat_top_mountain(arr), expected)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(129)
        for _ in range(2500):
            high = rng.choice([1, 2, 4, 9])
            arr = [rng.randint(0, high) for _ in range(rng.randint(0, 11))]
            pieces = brute_pieces(arr)
            length = max((e - s + 1 for s, e in pieces), default=0)
            self.assertEqual(longest_mountain(arr), length, arr)
            self.assertEqual(longest_mountain_span(arr), brute_span(arr), arr)
            self.assertEqual(count_mountains(arr), len(pieces), arr)
            self.assertEqual(longest_flat_top_mountain(arr), brute_length(arr, is_flat_top), arr)

    def test_every_short_list_of_three_values(self):
        for size in range(8):
            for items in itertools.product(range(3), repeat=size):
                arr = list(items)
                pieces = brute_pieces(arr)
                length = max((e - s + 1 for s, e in pieces), default=0)
                self.assertEqual(longest_mountain(arr), length, arr)
                self.assertEqual(longest_mountain_span(arr), brute_span(arr), arr)
                self.assertEqual(streamed(arr), length, arr)
                self.assertEqual(count_mountains(arr), len(pieces), arr)
                self.assertEqual(longest_flat_top_mountain(arr), brute_length(arr, is_flat_top), arr)

    def test_reversed_list_has_the_same_answers(self):
        rng = random.Random(1291)
        for _ in range(100):
            arr = [rng.randint(0, 30) for _ in range(300)]
            for function in (longest_mountain, count_mountains, longest_flat_top_mountain, streamed):
                self.assertEqual(function(arr), function(arr[::-1]), function.__name__)

    def test_stream_matches_every_prefix(self):
        rng = random.Random(7)
        for _ in range(300):
            arr = [rng.randint(0, 4) for _ in range(12)]
            stream = MountainStream()
            for i, value in enumerate(arr):
                self.assertEqual(stream.add(value), brute_length(arr[:i + 1]), arr[:i + 1])


if __name__ == "__main__":
    unittest.main()
