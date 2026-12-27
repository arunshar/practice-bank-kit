"""Tests for c026. They import only from the module solution."""
import os
import random
import tempfile
import tracemalloc
import unittest
from pathlib import Path

try:
    import resource
except ImportError:  # Windows has no resource module
    resource = None

from solution import sort_file, sort_text, sort_with_limit


def brute_sort(values):
    """Selection by counting smaller values: slow, and independent of any library sort."""
    result = [None] * len(values)
    for i, x in enumerate(values):
        rank = sum(1 for j, y in enumerate(values) if y < x or (y == x and j < i))
        result[rank] = x
    return result


def fd_limit_for(free_slots):
    """Return a descriptor limit that leaves exactly free_slots unused numbers below it."""
    number = 0
    while free_slots:
        try:
            os.fstat(number)
        except OSError:
            free_slots -= 1
        number += 1
    return number


class SortWithLimitTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(sort_with_limit([5, 1, 9, 2, 8, 3, 7, 4], 3), [1, 2, 3, 4, 5, 7, 8, 9])

    def test_empty_and_single(self):
        self.assertEqual(sort_with_limit([], 1), [])
        self.assertEqual(sort_with_limit([-7], 1), [-7])

    def test_every_limit_around_the_length(self):
        values = [4, -2, 4, 0, 9, -2, 1]
        for m in range(1, 10):
            with self.subTest(m=m):
                self.assertEqual(sort_with_limit(values, m), [-2, -2, 0, 1, 4, 4, 9])

    def test_all_equal(self):
        self.assertEqual(sort_with_limit([6] * 10, 3), [6] * 10)

    def test_extreme_values(self):
        big = 10 ** 9
        self.assertEqual(sort_with_limit([big, -big, 0, big, -big], 2), [-big, -big, 0, big, big])

    def test_input_is_not_changed_and_may_be_an_iterator(self):
        values = [3, 1, 2]
        self.assertEqual(sort_with_limit(values, 2), [1, 2, 3])
        self.assertEqual(values, [3, 1, 2])
        self.assertEqual(sort_with_limit(iter(values), 2), [1, 2, 3])

    def test_bad_limit(self):
        for m in (0, -1):
            with self.subTest(m=m), self.assertRaises(ValueError):
                sort_with_limit([1, 2], m)
        with self.assertRaises(ValueError):
            sort_with_limit([], 0)

    def test_random_against_brute_force(self):
        rng = random.Random(26)
        for _ in range(500):
            n = rng.randint(0, 25)
            values = [rng.randint(-8, 8) for _ in range(n)]
            m = rng.randint(1, max(1, n))
            self.assertEqual(sort_with_limit(values, m), brute_sort(values), (values, m))

    def test_largest_size(self):
        n = 200000
        values = [(i * 7919) % n for i in range(n)]  # a permutation, since 7919 is prime
        for m in (1, 447, n):
            with self.subTest(m=m):
                self.assertEqual(sort_with_limit(values, m), list(range(n)))


class SortTextTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(sort_text("8 3\n5 1 9 2 8 3 7 4\n"), "1 2 3 4 5 7 8 9")
        self.assertEqual(sort_text("5 2\n3 -1\n3\n0 -1\n"), "-1 -1 0 3 3")
        self.assertEqual(sort_text("0 1"), "")
        self.assertEqual(sort_text("0 1\n\n"), "")

    def test_negative_zero_leading_zeros_and_windows_line_ends(self):
        self.assertEqual(sort_text("4 2\r\n007 -0\r\n0 -01\r\n"), "-1 0 0 7")

    def test_bad_input(self):
        bad = ["", "3", "3 1\n1 2", "1 1\n1 2", "-1 1", "2 0\n1 2", "0 0", "2 -1\n1 2",
               "1 1\nx", "1 1\n1.5", "1 1\n1_0", "1 1\n+1", "1 1\n-", "1 1\n--1", "1 1\n\u0663"]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                sort_text(text)


class SortFileTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.source = self.folder / "in.txt"
        self.target = self.folder / "out.txt"

    def write(self, values):
        self.source.write_text("".join(f"{v}\n" for v in values), encoding="ascii")

    def read(self):
        text = self.target.read_text(encoding="ascii")
        self.assertTrue(text == "" or text.endswith("\n"))
        return [int(line) for line in text.splitlines()]

    def assert_no_leftovers(self):
        extra = {p.name for p in self.folder.iterdir()} - {"in.txt", "out.txt"}
        self.assertEqual(extra, set())

    def test_source_example(self):
        self.write([5, 1, 9, 2, 8, 3, 7, 4])
        sort_file(self.source, self.target, 3)
        self.assertEqual(self.read(), [1, 2, 3, 4, 5, 7, 8, 9])
        self.assertEqual(self.source.read_text(), "5\n1\n9\n2\n8\n3\n7\n4\n")
        self.assert_no_leftovers()

    def test_empty_file(self):
        self.write([])
        sort_file(self.source, self.target, 2)
        self.assertEqual(self.read(), [])
        self.assert_no_leftovers()

    def test_missing_last_newline_and_string_paths(self):
        self.source.write_text("2\n-3\n1")
        sort_file(str(self.source), str(self.target), 2)
        self.assertEqual(self.read(), [-3, 1, 2])

    def test_same_path_for_input_and_output(self):
        self.write([3, 1, 2, 0, 5])
        sort_file(self.source, self.source, 2, 3)
        self.assertEqual(self.source.read_text(), "0\n1\n2\n3\n5\n")

    def test_every_length_with_tight_limits(self):
        for n in range(0, 34):
            values = [(i * 13) % 34 - 9 for i in range(n)]
            self.write(values)
            for m, max_open in ((2, 3), (2, 16), (3, 4), (5, 3)):
                with self.subTest(n=n, m=m, max_open=max_open):
                    sort_file(self.source, self.target, m, max_open)
                    self.assertEqual(self.read(), brute_sort(values))

    def test_one_run_more_than_a_power_of_the_merge_width(self):
        # Reversed input puts the smallest value in the last run, which waits alone.
        for width, runs in ((2, 9), (3, 10), (3, 28)):
            for last in range(1, width + 1):  # the length of the last run
                n = (runs - 1) * width + last
                self.write(range(n, 0, -1))
                with self.subTest(width=width, n=n):
                    sort_file(self.source, self.target, width, width + 1)
                    self.assertEqual(self.read(), list(range(1, n + 1)))
        self.assert_no_leftovers()

    def test_windows_line_ends_and_values_outside_the_range(self):
        self.source.write_bytes(b"9223372036854775808\r\n-0\r\n-9223372036854775809\r\n")
        sort_file(self.source, self.target, 2)
        self.assertEqual(self.read(), [-(2 ** 63) - 1, 0, 2 ** 63])

    def test_random_against_brute_force(self):
        rng = random.Random(260)
        for _ in range(60):
            values = [rng.randint(-20, 20) for _ in range(rng.randint(0, 60))]
            m, max_open = rng.randint(2, 12), rng.randint(3, 8)
            self.write(values)
            sort_file(self.source, self.target, m, max_open)
            self.assertEqual(self.read(), brute_sort(values), (values, m, max_open))
        self.assert_no_leftovers()

    def test_bad_limits(self):
        self.write([1])
        for m, max_open in ((1, 16), (0, 16), (-2, 16), (2, 2), (2, 0)):
            with self.subTest(m=m, max_open=max_open), self.assertRaises(ValueError):
                sort_file(self.source, self.target, m, max_open)

    def test_bad_line_leaves_old_output_alone(self):
        self.target.write_text("old\n")
        for text in ("1\n2\n3\nx\n", "1\n\n2\n", "1 2\n", "\u0663\n"):
            self.source.write_text(text, encoding="utf-8")
            with self.subTest(text=text), self.assertRaises(ValueError):
                sort_file(self.source, self.target, 2)
            self.assertEqual(self.target.read_text(), "old\n")
            self.assert_no_leftovers()

    @unittest.skipIf(resource is None, "needs a Unix descriptor limit")
    def test_open_file_limits(self):
        # The operating system refuses to open one file more than the rules allow.
        values = [(i * 37) % 101 for i in range(101)]
        self.write(values)
        for m, max_open, allowed in ((10, 4, 4), (10, 3, 3), (2, 64, 3), (5, 64, 6)):
            soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
            resource.setrlimit(resource.RLIMIT_NOFILE, (fd_limit_for(allowed), hard))
            try:
                sort_file(self.source, self.target, m, max_open)
            finally:
                resource.setrlimit(resource.RLIMIT_NOFILE, (soft, hard))
            with self.subTest(m=m, max_open=max_open):
                self.assertEqual(self.read(), list(range(101)))

    def test_memory_stays_far_below_the_data_size(self):
        n = 70000
        self.write((i * 7919) % n + 10 ** 6 for i in range(n))
        tracemalloc.start()
        try:
            sort_file(self.source, self.target, 1000, 3)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertEqual(self.read(), list(range(10 ** 6, 10 ** 6 + n)))
        # A list of all n integers needs about 2.5 MB. File buffers are allowed for here.
        self.assertLess(peak, 1_300_000)


if __name__ == "__main__":
    unittest.main()
