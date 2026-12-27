import itertools
import random
import time
import unittest

from solution import (
    CenterPeakStream,
    center_max_windows,
    center_peak_positions,
    center_peak_windows,
    center_shape_windows,
    count_center_peaks,
    offset_peak_windows,
)

T, F = True, False
NAN = float("nan")
INF = float("inf")


def falls_away(window, center, strict=True):
    """Direct check: values go down on both sides of the center."""
    for i in range(center):
        if window[i] > window[i + 1] or (strict and window[i] == window[i + 1]):
            return False
    for i in range(center, len(window) - 1):
        if window[i] < window[i + 1] or (strict and window[i] == window[i + 1]):
            return False
    return True


def windows(values, k):
    return [values[s:s + k] for s in range(len(values) - k + 1)]


def brute_shape(values, k, shape, strict):
    out = []
    for w in windows(values, k):
        peak = falls_away(w, k // 2, strict)
        valley = falls_away([-x for x in w], k // 2, strict)
        out.append({"peak": peak, "valley": valley, "either": peak or valley}[shape])
    return out


def random_values(rng, longest=14):
    """Mix noisy lists with lists that contain long slopes and some ties."""
    n = rng.randrange(longest)
    if rng.random() < 0.4:
        return [rng.randrange(-3, 4) for _ in range(n)]
    values, current, step = [], 0, 1
    for _ in range(n):
        values.append(current)
        roll = rng.random()
        if roll < 0.3:
            step = -step
        current += 0 if roll > 0.93 else step
    return values


class TestBase(unittest.TestCase):
    def test_examples(self):
        cases = [
            ([1, 3, 5, 4, 2, 6, 1], 3, [F, T, F, F, T]),
            ([1, 3, 5, 4, 2, 6, 1], 5, [T, F, F]),
            ([2, 1, 5, 0, 1], 5, [F]),
            ([1, 3, 3], 3, [F]),
            ([5, 1, 4], 3, [F]),
            ([7, 7], 1, [T, T]),
            ([1, 2], 3, []),
        ]
        for values, k, expected in cases:
            with self.subTest(values=values, k=k):
                self.assertEqual(center_peak_windows(values, k), expected)

    def test_empty_and_exact_fit(self):
        self.assertEqual(center_peak_windows([], 1), [])
        self.assertEqual(center_peak_windows([], 3), [])
        self.assertEqual(center_peak_windows([1, 2, 1], 3), [T])

    def test_ties_fail_on_each_side(self):
        self.assertEqual(center_peak_windows([3, 3, 1], 3), [F])
        self.assertEqual(center_peak_windows([1, 1, 3, 2, 1], 5), [F])
        self.assertEqual(center_peak_windows([1, 2, 3, 1, 1], 5), [F])

    def test_floats_negatives_infinity_tuple(self):
        self.assertEqual(center_peak_windows((-2.5, -0.5, -0.75), 3), [T])
        self.assertEqual(center_peak_windows([-INF, 0, -INF], 3), [T])

    def test_bad_input(self):
        for k in (0, -1, -3, 2, 4, 3.0, "3", None, True):
            with self.subTest(k=k), self.assertRaises(ValueError):
                center_peak_windows([1, 2, 1], k)
        with self.assertRaises(ValueError):
            center_peak_windows([1, NAN, 1], 3)

    def test_input_is_not_changed(self):
        values = [1, 3, 2, 5]
        center_peak_windows(values, 3)
        self.assertEqual(values, [1, 3, 2, 5])

    def test_random_against_brute_force(self):
        rng = random.Random(29)
        passed = 0
        for _ in range(4000):
            values = random_values(rng)
            k = rng.choice([1, 3, 5, 7, 9])
            expected = [falls_away(w, k // 2) for w in windows(values, k)]
            passed += k >= 5 and any(expected)
            self.assertEqual(center_peak_windows(values, k), expected, (values, k))
        self.assertGreater(passed, 50)  # the generator reaches real peaks

    def test_large_window_is_fast(self):
        n = 200_000
        k = n // 2 + 1
        start = time.perf_counter()
        result = center_peak_windows(list(range(n)), k)
        self.assertLess(time.perf_counter() - start, 3)
        self.assertEqual(len(result), n - k + 1)
        self.assertFalse(any(result))


class TestShape(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(center_shape_windows([5, 1, 4], 3, "valley"), [T])
        self.assertEqual(center_shape_windows([5, 1, 4, 0], 3, "either"), [T, T])
        self.assertEqual(center_shape_windows([1, 3, 3], 3, "peak", strict=False), [T])
        for shape in ("peak", "valley", "either"):
            self.assertEqual(center_shape_windows([2, 2, 2], 3, shape, False), [T])
            self.assertEqual(center_shape_windows([2, 2, 2], 3, shape, True), [F])

    def test_one_shape_for_the_whole_window(self):
        # A slope is a peak on one side and a valley on the other.
        self.assertEqual(center_shape_windows([1, 2, 3], 3, "either"), [F])

    def test_bad_input(self):
        for args in (([1], 1, "hill"), ([1], 2, "peak"), ([NAN], 1, "peak")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                center_shape_windows(*args)

    def test_random(self):
        rng = random.Random(30)
        for _ in range(4000):
            values = random_values(rng)
            k = rng.choice([1, 3, 5, 7])
            shape = rng.choice(["peak", "valley", "either"])
            strict = rng.random() < 0.5
            self.assertEqual(
                center_shape_windows(values, k, shape, strict),
                brute_shape(values, k, shape, strict),
                (values, k, shape, strict),
            )


class TestCenterMax(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(center_max_windows([2, 1, 5, 0, 1], 5), [T])
        self.assertEqual(center_max_windows([5, 1, 5, 0, 1], 5), [F])
        self.assertEqual(center_max_windows([1, 0, 5, 0, 5], 5), [F])
        self.assertEqual(center_max_windows([4, 4], 1), [T, T])
        self.assertEqual(center_max_windows([1, 2], 3), [])

    def test_bad_input(self):
        for values, k in (([1, 2], 2), ([1], 0), ([NAN], 1)):
            with self.subTest(k=k), self.assertRaises(ValueError):
                center_max_windows(values, k)

    def test_random(self):
        rng = random.Random(31)
        for _ in range(4000):
            values = random_values(rng)
            k = rng.choice([1, 3, 5, 7])
            h = k // 2
            expected = [
                all(w[h] > x for i, x in enumerate(w) if i != h)
                for w in windows(values, k)
            ]
            self.assertEqual(center_max_windows(values, k), expected, (values, k))


class TestOffset(unittest.TestCase):
    def test_even_size(self):
        self.assertEqual(offset_peak_windows([1, 3, 2, 1], 4, 1), [T])
        self.assertEqual(offset_peak_windows([1, 3, 2, 1], 4, 2), [F])

    def test_center_at_an_edge(self):
        self.assertEqual(offset_peak_windows([3, 2, 1, 2], 3, 0), [T, F])
        self.assertEqual(offset_peak_windows([3, 1, 2, 3], 3, 2), [F, T])

    def test_bad_center(self):
        for center in (-1, 4, 1.0, True):
            with self.subTest(center=center), self.assertRaises(ValueError):
                offset_peak_windows([1, 3, 2, 1], 4, center)
        with self.assertRaises(ValueError):
            offset_peak_windows([1], 0, 0)

    def test_random(self):
        rng = random.Random(32)
        for _ in range(4000):
            values = random_values(rng)
            k = rng.randrange(1, 8)
            center = rng.randrange(k)
            expected = [falls_away(w, center) for w in windows(values, k)]
            self.assertEqual(
                offset_peak_windows(values, k, center), expected, (values, k, center)
            )


class TestPositions(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(center_peak_positions([3, 1, 2], 3), [T, F, T])
        self.assertEqual(center_peak_positions([1, 2, 3, 2, 1], 99), [F, F, T, F, F])
        self.assertEqual(center_peak_positions([8], 5), [T])
        self.assertEqual(center_peak_positions([], 5), [])
        self.assertEqual(center_peak_positions([4, 4], 3), [F, F])

    def test_bad_input(self):
        for values, k in (([1, 2], 2), ([1], -1), ([NAN], 1)):
            with self.subTest(k=k), self.assertRaises(ValueError):
                center_peak_positions(values, k)

    def test_random(self):
        rng = random.Random(33)
        for _ in range(4000):
            values = random_values(rng)
            k = rng.choice([1, 3, 5, 7])
            h = k // 2
            expected = []
            for i in range(len(values)):
                low = max(0, i - h)
                expected.append(falls_away(values[low:i + h + 1], i - low))
            self.assertEqual(center_peak_positions(values, k), expected, (values, k))


class TestStream(unittest.TestCase):
    def test_small_case(self):
        stream = CenterPeakStream(3)
        got = [stream.add(v) for v in [1, 3, 5, 4, 2, 6, 1]]
        self.assertEqual(got, [None, None, F, T, F, F, T])

    def test_size_one(self):
        stream = CenterPeakStream(1)
        self.assertEqual([stream.add(v) for v in [4, 4, 1]], [T, T, T])

    def test_bad_input(self):
        for k in (0, 2, -1, True):
            with self.subTest(k=k), self.assertRaises(ValueError):
                CenterPeakStream(k)
        stream = CenterPeakStream(3)
        stream.add(1)
        with self.assertRaises(ValueError):
            stream.add(NAN)
        self.assertIsNone(stream.add(2))
        self.assertIs(stream.add(1), True)

    def test_random(self):
        rng = random.Random(34)
        for _ in range(4000):
            values = random_values(rng, 25)
            k = rng.choice([1, 3, 5, 7])
            stream = CenterPeakStream(k)
            got = [stream.add(v) for v in values]
            full = [falls_away(w, k // 2) for w in windows(values, k)]
            expected = [None] * min(k - 1, len(values)) + full
            self.assertEqual(got, expected, (values, k))


class TestManySizes(unittest.TestCase):
    def test_small_case(self):
        values = [1, 3, 5, 4, 2, 6, 1]
        self.assertEqual(count_center_peaks(values, [5, 1, 3, 7, 101]), [1, 7, 2, 0, 0])
        self.assertEqual(count_center_peaks([], [1, 3]), [0, 0])
        self.assertEqual(count_center_peaks(values, []), [])

    def test_bad_input(self):
        for values, sizes in (([1], [1, 2]), ([1], [-1]), ([NAN], [1])):
            with self.subTest(sizes=sizes), self.assertRaises(ValueError):
                count_center_peaks(values, sizes)

    def test_random(self):
        rng = random.Random(35)
        for _ in range(2000):
            values = random_values(rng)
            sizes = [1, 3, 5, 7, 9]
            expected = [
                sum(falls_away(w, k // 2) for w in windows(values, k)) for k in sizes
            ]
            self.assertEqual(count_center_peaks(values, sizes), expected, values)


class TestAdversarial(unittest.TestCase):
    def test_every_short_list_and_every_size(self):
        for n in range(6):
            for values in itertools.product(range(3), repeat=n):
                for k in (1, 3, 5, 7):
                    h = k // 2
                    wins = windows(values, k)
                    peaks = [falls_away(w, h) for w in wins]
                    self.assertEqual(center_peak_windows(values, k), peaks)
                    self.assertEqual(count_center_peaks(values, [k]), [sum(peaks)])
                    self.assertEqual(
                        center_max_windows(values, k),
                        [w[h] > max((*w[:h], *w[h + 1:]), default=-1) for w in wins],
                    )

    def test_equal_maximum_just_outside_the_window(self):
        # The second 5 is exactly one position beyond the window around the first.
        self.assertEqual(center_max_windows([0, 5, 0, 5, 0], 3), [T, F, T])
        self.assertEqual(center_max_windows([5, 0, 5, 0, 5], 5), [F])

    def test_long_sides_do_not_move_the_center(self):
        values = [0, 1, 2, 3, 4, 3, 2, 1, 0]
        self.assertEqual(center_peak_windows(values, 5), [F, F, T, F, F])
        stream = CenterPeakStream(5)
        self.assertEqual([stream.add(v) for v in values][4:], [F, F, T, F, F])

    def test_neighbors_too_close_for_floats(self):
        big = 10**30
        self.assertEqual(center_peak_windows([big, big + 1, big], 3), [T])
        self.assertEqual(center_peak_windows([-0.0, 0, 0.0], 3), [F])


if __name__ == "__main__":
    unittest.main()
