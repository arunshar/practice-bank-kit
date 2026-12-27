import random
import unittest

from solution import (
    StreamingPeaks,
    find_allowing_ties,
    find_two_sided_peaks,
    find_without_center,
    largest_window_per_index,
)


def brute(values, window, ties=False, center=True):
    """Check every index by walking each side directly."""
    result = []
    for i in range(len(values)):
        good = True
        for direction in (-1, 1):
            side = [values[i]] if center else []
            for distance in range(1, window + 1):
                j = i + direction * distance
                if 0 <= j < len(values):
                    side.append(values[j])
            for nearer, farther in zip(side, side[1:]):
                if farther > nearer or (farther == nearer and not ties):
                    good = False
        if good:
            result.append(i)
    return result


def random_cases(seed, rounds=1500):
    rng = random.Random(seed)
    for _ in range(rounds):
        values = [rng.randint(-3, 3) for _ in range(rng.randint(0, 10))]
        yield values, rng.randint(0, 12)


class BaseTests(unittest.TestCase):
    def test_examples(self):
        data = [1, 3, 5, 4, 2, 6, 1]
        self.assertEqual(find_two_sided_peaks(data, 2), [2])
        self.assertEqual(find_two_sided_peaks(data, 1), [2, 5])
        self.assertEqual(find_two_sided_peaks([9, 8, 7], 2), [0])
        self.assertEqual(find_two_sided_peaks([1, 2, 3], 5), [2])
        self.assertEqual(find_two_sided_peaks([4, 4, 4], 1), [])
        self.assertEqual(find_two_sided_peaks([4, 4, 4], 0), [0, 1, 2])
        self.assertEqual(find_two_sided_peaks([], 3), [])
        self.assertEqual(find_two_sided_peaks([7], 3), [0])

    def test_window_edge(self):
        # The bad step ends at distance 3 from index 3.
        data = [5, 1, 2, 9, 2, 1, 5]
        self.assertIn(3, find_two_sided_peaks(data, 2))
        self.assertNotIn(3, find_two_sided_peaks(data, 3))

    def test_negative_window(self):
        for function in (find_two_sided_peaks, find_allowing_ties, find_without_center):
            with self.assertRaises(ValueError):
                function([1, 2], -1)
        with self.assertRaises(ValueError):
            StreamingPeaks(-1)

    def test_input_unchanged(self):
        data = [2, 5, 3]
        find_two_sided_peaks(data, 1)
        find_allowing_ties(data, 1)
        find_without_center(data, 1)
        largest_window_per_index(data)
        self.assertEqual(data, [2, 5, 3])

    def test_long_input(self):
        data = list(range(100000))
        self.assertEqual(find_two_sided_peaks(data, 100000), [99999])

    def test_random(self):
        for values, window in random_cases(132):
            self.assertEqual(
                find_two_sided_peaks(values, window),
                brute(values, window),
                (values, window),
            )


class VariantTests(unittest.TestCase):
    def test_without_center(self):
        self.assertEqual(find_without_center([5, 1, 5], 1), [0, 1, 2])
        self.assertEqual(find_without_center([1, 2, 0, 2, 1], 2), [0, 2, 4])
        for values, window in random_cases(1):
            self.assertEqual(
                find_without_center(values, window),
                brute(values, window, center=False),
                (values, window),
            )

    def test_allowing_ties(self):
        self.assertEqual(find_allowing_ties([4, 4, 4], 2), [0, 1, 2])
        for values, window in random_cases(2):
            self.assertEqual(
                find_allowing_ties(values, window),
                brute(values, window, ties=True),
                (values, window),
            )

    def test_largest_window(self):
        self.assertEqual(largest_window_per_index([]), [])
        self.assertEqual(largest_window_per_index([1, 2, 3]), [0, 0, None])
        self.assertEqual(largest_window_per_index([1, 3, 2, 4]), [0, 1, 0, 1])
        for values, _ in random_cases(3, 500):
            answer = largest_window_per_index(values)
            for window in range(len(values) + 2):
                got = [i for i, top in enumerate(answer) if top is None or window <= top]
                self.assertEqual(got, brute(values, window), (values, window))


class StreamTests(unittest.TestCase):
    def test_reports_when_the_right_window_is_full(self):
        stream = StreamingPeaks(2)
        calls = [stream.push(v) for v in [1, 3, 5, 4, 2, 6, 1]]
        self.assertEqual(calls, [[], [], [], [], [2], [], []])
        self.assertEqual(stream.close(), [])

    def test_close_returns_the_waiting_index(self):
        stream = StreamingPeaks(3)
        self.assertEqual([stream.push(v) for v in [1, 2]], [[], []])
        self.assertEqual(stream.close(), [1])

    def test_window_zero_reports_at_once(self):
        stream = StreamingPeaks(0)
        self.assertEqual([stream.push(v) for v in [3, 3, 1]], [[0], [1], [2]])
        self.assertEqual(stream.close(), [])

    def test_closed_stream(self):
        stream = StreamingPeaks(1)
        self.assertEqual(stream.close(), [])
        with self.assertRaises(ValueError):
            stream.push(1)
        with self.assertRaises(ValueError):
            stream.close()

    def test_random_order_and_timing(self):
        for values, window in random_cases(4):
            stream = StreamingPeaks(window)
            found = []
            for t, value in enumerate(values):
                ready = stream.push(value)
                # Before close, an index is certain only when its right window
                # is full, because a later value inside it could still rise.
                for i in ready:
                    self.assertEqual(t, i + window, (values, window))
                found += ready
            found += stream.close()
            self.assertEqual(found, brute(values, window), (values, window))


class AdversarialTests(unittest.TestCase):
    def test_window_far_larger_than_the_list(self):
        self.assertEqual(find_two_sided_peaks([1, 2, 1], 10**18), [1])
        stream = StreamingPeaks(10**18)
        self.assertEqual([stream.push(v) for v in [1, 2, 1]], [[], [], []])
        self.assertEqual(stream.close(), [1])

    def test_negative_plateau_has_no_peak_until_ties_count(self):
        data = [-5, -2, -2, -5]
        self.assertEqual(find_two_sided_peaks(data, 1), [])
        self.assertEqual(find_allowing_ties(data, 1), [1, 2])

    def test_negative_first_value_in_a_stream(self):
        stream = StreamingPeaks(1)
        self.assertEqual([stream.push(v) for v in [-7, -9]], [[], [0]])
        self.assertEqual(stream.close(), [])


if __name__ == "__main__":
    unittest.main()
