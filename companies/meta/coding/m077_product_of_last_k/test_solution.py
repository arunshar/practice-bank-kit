import random
import time
import tracemalloc
import unittest

from solution import LastKProduct, RecentProduct, WindowProduct, WindowProductModulo


def brute(values, k):
    """Multiply the last k values one by one (all of them if fewer exist)."""
    result = 1
    for value in values[max(0, len(values) - k):]:
        result *= value
    return result


def fill(stream, values):
    for value in values:
        stream.add(value)
    return stream


NOT_INTEGERS = (1.0, "1", None, True)


class LastKProductTests(unittest.TestCase):
    def test_example_1_zero_inside(self):
        stream = fill(LastKProduct(), [6, 0, 2, 7, 3])
        self.assertEqual([stream.get_product(k) for k in (2, 3, 4)], [21, 42, 0])
        stream.add(5)
        self.assertEqual(stream.get_product(2), 15)

    def test_example_2_negative_numbers(self):
        stream = fill(LastKProduct(), [-2, 3, -4])
        self.assertEqual([stream.get_product(k) for k in (1, 2, 3)], [-4, -12, 24])

    def test_example_3_leading_zero(self):
        stream = fill(LastKProduct(), [0])
        self.assertEqual(stream.get_product(1), 0)
        stream.add(9)
        self.assertEqual(stream.get_product(1), 9)
        self.assertEqual(stream.get_product(2), 0)

    def test_whole_stream_without_zero(self):
        self.assertEqual(fill(LastKProduct(), [2, 3, 4]).get_product(3), 24)

    def test_query_does_not_change_the_stream(self):
        stream = fill(LastKProduct(), [2, 3])
        self.assertEqual([stream.get_product(2) for _ in range(3)], [6, 6, 6])

    def test_consecutive_zeros(self):
        stream = fill(LastKProduct(), [4, 0, 0, 5])
        self.assertEqual([stream.get_product(k) for k in (1, 2, 3, 4)], [5, 0, 0, 0])

    def test_exact_beyond_floating_point(self):
        stream = fill(LastKProduct(), [97] * 200)
        self.assertEqual(stream.get_product(199), 97 ** 199)

    def test_bad_k(self):
        with self.assertRaises(ValueError):
            LastKProduct().get_product(1)
        for values in ([2, 3], [2, 0]):
            stream = fill(LastKProduct(), values)
            for k in (0, -1, 3) + NOT_INTEGERS:
                with self.subTest(values=values, k=k), self.assertRaises(ValueError):
                    stream.get_product(k)

    def test_rejected_add_changes_nothing(self):
        stream = fill(LastKProduct(), [2, 3])
        for bad in NOT_INTEGERS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                stream.add(bad)
        self.assertEqual(stream.get_product(2), 6)
        with self.assertRaises(ValueError):
            stream.get_product(3)

    def test_random_against_brute_force(self):
        rng = random.Random(77)
        for _ in range(150):
            stream, values = LastKProduct(), []
            for _ in range(rng.randint(1, 30)):
                values.append(rng.randint(-4, 4))
                stream.add(values[-1])
                for k in range(1, len(values) + 1):
                    self.assertEqual(stream.get_product(k), brute(values, k))

    def test_many_long_queries_are_fast(self):
        stream = fill(LastKProduct(), [1, -1] * 10_000)
        start = time.perf_counter()
        for _ in range(20_000):
            self.assertEqual(stream.get_product(20_000), 1)
        self.assertLess(time.perf_counter() - start, 3.0)


class WindowProductTests(unittest.TestCase):
    def test_example(self):
        window, seen = WindowProduct(3), []
        for value in [2, 5, 0, 4, 3, 6]:
            window.add(value)
            seen.append(window.product())
        self.assertEqual(seen, [2, 10, 0, 0, 0, 72])

    def test_window_of_one(self):
        window, seen = WindowProduct(1), []
        for value in [0, -7, 0, 0, 8]:
            window.add(value)
            seen.append(window.product())
        self.assertEqual(seen, [0, -7, 0, 0, 8])

    def test_empty_and_bad_arguments(self):
        with self.assertRaises(ValueError):
            WindowProduct(2).product()
        for k in (0, -3) + NOT_INTEGERS:
            with self.subTest(k=k), self.assertRaises(ValueError):
                WindowProduct(k)

    def test_rejected_add_changes_nothing(self):
        window = fill(WindowProduct(2), [2, 3])
        for bad in NOT_INTEGERS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                window.add(bad)
        self.assertEqual(window.product(), 6)

    def test_random_against_brute_force(self):
        rng = random.Random(78)
        for _ in range(300):
            k = rng.randint(1, 7)
            window, values = WindowProduct(k), []
            for _ in range(40):
                values.append(rng.randint(-3, 3))
                window.add(values[-1])
                self.assertEqual(window.product(), brute(values, k))


    def test_large_values_on_both_sides_of_a_zero(self):
        # Every contiguous product fits in 32 bits, but the product of the
        # nonzero values in the full window is 10**16.
        window = fill(WindowProduct(9), [100] * 4 + [0] + [100] * 4)
        self.assertEqual(window.product(), 0)
        seen = []
        for _ in range(5):
            window.add(-1)
            seen.append(window.product())
        self.assertEqual(seen, [0, 0, 0, 0, -(10**8)])


class WindowProductModuloTests(unittest.TestCase):
    def test_example_with_composite_modulus(self):
        window, seen = WindowProductModulo(2, 12), []
        for value in [4, 6, 5, 7]:
            window.add(value)
            seen.append(window.product())
        self.assertEqual(seen, [4, 0, 6, 11])

    def test_negative_value_and_modulus_one(self):
        self.assertEqual(fill(WindowProductModulo(1, 5), [-3]).product(), 2)
        self.assertEqual(fill(WindowProductModulo(3, 1), [4, 5]).product(), 0)

    def test_empty_and_bad_arguments(self):
        with self.assertRaises(ValueError):
            WindowProductModulo(2, 5).product()
        for bad in (0, -3) + NOT_INTEGERS:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    WindowProductModulo(bad, 5)
                with self.assertRaises(ValueError):
                    WindowProductModulo(2, bad)

    def test_rejected_add_changes_nothing(self):
        window = fill(WindowProductModulo(2, 100), [2, 3])
        for bad in NOT_INTEGERS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                window.add(bad)
        self.assertEqual(window.product(), 6)

    def test_random_against_brute_force(self):
        rng = random.Random(79)
        for _ in range(300):
            k, modulus = rng.randint(1, 7), rng.randint(1, 30)
            window, values = WindowProductModulo(k, modulus), []
            for _ in range(40):
                values.append(rng.randint(-40, 40))
                window.add(values[-1])
                self.assertEqual(window.product(), brute(values, k) % modulus)


class RecentProductTests(unittest.TestCase):
    def test_example(self):
        stream = fill(RecentProduct(2), [3, 5, 7])
        self.assertEqual(stream.get_product(1), 7)
        self.assertEqual(stream.get_product(2), 35)
        with self.assertRaises(ValueError):
            stream.get_product(3)

    def test_bad_arguments(self):
        for bad in (0, -3) + NOT_INTEGERS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                RecentProduct(bad)
        stream = fill(RecentProduct(5), [2, 0])
        for k in (0, -1, 3) + NOT_INTEGERS:
            with self.subTest(k=k), self.assertRaises(ValueError):
                stream.get_product(k)

    def test_rejected_add_changes_nothing(self):
        stream = fill(RecentProduct(3), [2, 3])
        for bad in NOT_INTEGERS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                stream.add(bad)
        self.assertEqual(stream.get_product(2), 6)
        with self.assertRaises(ValueError):
            stream.get_product(3)

    def test_random_against_brute_force(self):
        rng = random.Random(80)
        for _ in range(200):
            max_k = rng.randint(1, 6)
            # Some streams have no zero, so that long nonzero runs also occur.
            choices = rng.choice([[-3, -2, -1, 1, 2, 3], [-2, 0, 1, 2, 3, 5, 7, 9]])
            stream, values = RecentProduct(max_k), []
            for _ in range(50):
                values.append(rng.choice(choices))
                stream.add(values[-1])
                for k in range(1, min(max_k, len(values)) + 1):
                    self.assertEqual(stream.get_product(k), brute(values, k))

    def test_zero_next_to_a_trim(self):
        # With max_k = 3, the seventh nonzero value in a row causes a trim.
        for before in range(5, 10):
            for after in range(0, 9):
                values = [2, -3, 5] * 3
                values = values[:before] + [0] + values[:after]
                stream = fill(RecentProduct(3), values)
                for k in (1, 2, 3):
                    with self.subTest(before=before, after=after, k=k):
                        self.assertEqual(stream.get_product(k), brute(values, k))

    def test_memory_does_not_grow_with_the_stream(self):
        stream = RecentProduct(8)
        tracemalloc.start()
        try:
            for _ in range(5_000):
                stream.add(2)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertEqual(stream.get_product(8), 256)
        self.assertLess(peak, 200_000)


if __name__ == "__main__":
    unittest.main()
