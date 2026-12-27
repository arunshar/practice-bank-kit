"""Tests for c008. They import only from the module named solution."""

import builtins
import io
import os
import random
import tempfile
import tracemalloc
import unittest
from unittest import mock

from solution import (
    print_last_lines,
    print_reversed,
    print_reversed_alternative,
    print_reversed_simple,
)

BUFFER_SIZES = (1, 2, 3, 4, 5, 7, 8, 64, 100_000)


def brute_lines(data):
    """Split bytes into lines one byte at a time."""
    lines, current, open_line = [], [], False
    for value in data:
        if value == 10:
            lines.append(bytes(current))
            current, open_line = [], False
        else:
            current.append(value)
            open_line = True
    if open_line:
        lines.append(bytes(current))
    return lines


def brute_reversed(data):
    return b"".join(line + b"\n" for line in brute_lines(data)[::-1])


def brute_last(data, n):
    lines = brute_lines(data)
    return b"".join(line + b"\n" for line in lines[max(0, len(lines) - n):])


class CountingSink(io.RawIOBase):
    """An output stream that keeps only the length and both ends."""

    def __init__(self):
        super().__init__()
        self.length = 0
        self.head = b""
        self.tail = b""

    def writable(self):
        return True

    def write(self, data):
        size = len(data)
        self.length += size
        if len(self.head) < 8:
            self.head = (self.head + bytes(data[:8]))[:8]
        self.tail = (self.tail + bytes(data[-8:]))[-8:] if size else self.tail
        return size


class ReadLog:
    """Records what was really read from files opened in binary mode."""

    def __init__(self):
        self.opened = 0
        self.bytes_read = 0
        self.largest_request = 0
        self.calls = 0

    def note(self, requested, received):
        self.calls += 1
        self.bytes_read += received
        self.largest_request = max(self.largest_request, requested)

    def patch(self):
        log, real_open = self, builtins.open

        class LoggedFile(io.FileIO):
            def read(self, size=-1, /):
                data = super().read(size)
                asked = len(data) if size is None or size < 0 else size
                log.note(asked, len(data))
                return data

            def readall(self):
                data = super().readall()
                log.note(len(data), len(data))
                return data

            def readinto(self, target, /):
                count = super().readinto(target)
                log.note(len(target), count)
                return count

        def logged_open(file, mode="r", buffering=-1, *args, **kwargs):
            if mode not in ("rb", "br"):
                return real_open(file, mode, buffering, *args, **kwargs)
            log.opened += 1
            raw = LoggedFile(file, "r")
            if buffering == 0:
                return raw
            return io.BufferedReader(raw, buffering if buffering > 1 else 8192)

        return mock.patch("builtins.open", logged_open)


class FileCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "input.txt")

    def store(self, data):
        with open(self.path, "wb") as target:
            target.write(data)

    def output(self, function):
        out = io.BytesIO()
        function(self.path, out)
        return out.getvalue()

    def last(self, n, *sizes):
        out = io.BytesIO()
        print_last_lines(self.path, n, out, *sizes)
        return out.getvalue()

    def reversed_with(self, *sizes):
        out = io.BytesIO()
        print_reversed(self.path, out, *sizes)
        return out.getvalue()

    def check_reversed(self, data, expected):
        self.store(data)
        self.assertEqual(self.output(print_reversed_simple), expected)
        self.assertEqual(self.output(print_reversed_alternative), expected)
        self.assertEqual(self.reversed_with(), expected)
        for size in BUFFER_SIZES:
            with self.subTest(data=data[:40], buffer_size=size):
                self.assertEqual(self.reversed_with(size), expected)


class TestReversed(FileCase):
    def test_question_examples(self):
        for data, expected in (
            (b"red\ngreen\nblue\n", b"blue\ngreen\nred\n"),
            (b"red\ngreen\nblue", b"blue\ngreen\nred\n"),
            (b"a\n\nb\n", b"b\n\na\n"),
            (b"\n", b"\n"),
            (b"", b""),
        ):
            self.check_reversed(data, expected)

    def test_one_line(self):
        self.check_reversed(b"x", b"x\n")
        self.check_reversed(b"x\n", b"x\n")
        self.check_reversed(b"a longer single line", b"a longer single line\n")

    def test_empty_lines_at_both_ends(self):
        self.check_reversed(b"\n\n\n", b"\n\n\n")
        self.check_reversed(b"\na", b"a\n\n")
        self.check_reversed(b"a\n\n", b"\na\n")
        self.check_reversed(b"\n\na\n\n", b"\na\n\n\n")

    def test_only_newline_separates_lines(self):
        self.check_reversed(b"a\r\nb\r\n", b"b\r\na\r\n")
        self.check_reversed(b"a\rb\x0bc\x0cd\ne\x00f\n",
                            b"e\x00f\na\rb\x0bc\x0cd\n")

    def test_multibyte_and_invalid_text_is_copied(self):
        first, second = "caf\u00e9 \u4f60\u597d".encode(), b"\xff\xfe\x80"
        self.check_reversed(first + b"\n" + second + b"\n",
                            second + b"\n" + first + b"\n")

    def test_newline_on_every_block_edge(self):
        # The newline moves across each offset next to the block edges.
        for before in range(12):
            for after in range(6):
                left, right = b"L" * before, b"R" * after
                self.check_reversed(left + b"\n" + right + b"\n",
                                    right + b"\n" + left + b"\n")

    def test_line_longer_than_the_buffer(self):
        long_line = bytes(97 + i % 26 for i in range(500))
        self.check_reversed(b"s\n" + long_line + b"\nt\n",
                            b"t\n" + long_line + b"\ns\n")

    def test_bad_buffer_size(self):
        self.store(b"a\nb\n")
        for size in (0, -1, -4096):
            out = io.BytesIO()
            with self.assertRaises(ValueError):
                print_reversed(self.path, out, size)
            self.assertEqual(out.getvalue(), b"")

    def test_missing_file(self):
        for function in (print_reversed_simple, print_reversed,
                         print_reversed_alternative):
            with self.assertRaises(FileNotFoundError):
                function(self.path + ".absent", io.BytesIO())


class TestLastLines(FileCase):
    def test_question_example(self):
        self.store(b"red\ngreen\nblue\n")
        self.assertEqual(self.last(2), b"green\nblue\n")

    def test_every_n_with_and_without_final_newline(self):
        expected = {0: b"", 1: b"ccc\n", 2: b"\nccc\n", 3: b"bb\n\nccc\n",
                    4: b"a\nbb\n\nccc\n", 5: b"a\nbb\n\nccc\n",
                    10**12: b"a\nbb\n\nccc\n"}
        for data in (b"a\nbb\n\nccc\n", b"a\nbb\n\nccc"):
            self.store(data)
            for n, want in expected.items():
                self.assertEqual(self.last(n), want)
                for size in BUFFER_SIZES:
                    with self.subTest(data=data, n=n, buffer_size=size):
                        self.assertEqual(self.last(n, size), want)

    def test_empty_file_and_blank_lines(self):
        self.store(b"")
        self.assertEqual(self.last(3), b"")
        self.store(b"\n")
        self.assertEqual(self.last(1), b"\n")
        self.store(b"\n\n\n")
        self.assertEqual(self.last(2), b"\n\n")
        self.assertEqual(self.last(9), b"\n\n\n")

    def test_bad_arguments(self):
        self.store(b"a\nb\n")
        for n, size in ((-1, 8), (-5, 8), (1, 0), (1, -1), (0, 0)):
            out = io.BytesIO()
            with self.subTest(n=n, size=size):
                with self.assertRaises(ValueError):
                    print_last_lines(self.path, n, out, size)
                self.assertEqual(out.getvalue(), b"")

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            print_last_lines(self.path + ".absent", 1, io.BytesIO())


class TestRandom(FileCase):
    def test_against_brute_force(self):
        rng = random.Random(8)
        for _ in range(600):
            letters = rng.choice((b"a\n", b"abcdef\n", b"ab\r\x00\xc3\xa9\n\n"))
            data = bytes(rng.choices(letters, k=rng.randrange(0, 40)))
            self.store(data)
            size, n = rng.randrange(1, 14), rng.randrange(0, 12)
            with self.subTest(data=data, size=size, n=n):
                want = brute_reversed(data)
                self.assertEqual(self.output(print_reversed_simple), want)
                self.assertEqual(self.output(print_reversed_alternative), want)
                self.assertEqual(self.reversed_with(size), want)
                self.assertEqual(self.last(n, size), brute_last(data, n))


class TestShortReads(FileCase):
    """One raw read may return fewer bytes than it was asked for."""

    def test_short_reads_lose_nothing(self):
        real_open = builtins.open

        class ShortFile(io.FileIO):
            def read(self, size=-1, /):
                return super().read(min(size, 3) if size and size > 0 else size)

            def readinto(self, target, /):
                return super().readinto(memoryview(target)[:3])

        def short_open(file, mode="r", buffering=-1, *args, **kwargs):
            if mode not in ("rb", "br"):
                return real_open(file, mode, buffering, *args, **kwargs)
            raw = ShortFile(file, "r")
            return raw if buffering == 0 else io.BufferedReader(raw)

        data = b"first line\n\nthe third line is longer\nlast"
        self.store(data)
        with mock.patch("builtins.open", short_open):
            for size in (1, 4, 10, 1000):
                with self.subTest(buffer_size=size):
                    self.assertEqual(self.reversed_with(size), brute_reversed(data))
                    self.assertEqual(self.last(2, size), brute_last(data, 2))


class TestResources(FileCase):
    BUFFER = 4096
    TOTAL = 2_000_000

    def peak_memory(self, call):
        tracemalloc.start()
        try:
            call()
            return tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()

    def test_memory_does_not_grow_with_the_file(self):
        shapes = {
            "one huge line": b"x" * self.TOTAL,
            "normal lines": (b"y" * 99 + b"\n") * (self.TOTAL // 100),
            "short lines": b"z\n" * 100_000,
        }
        for name, data in shapes.items():
            self.store(data)
            length = len(data) + (not data.endswith(b"\n"))
            for label, call in (
                ("reversed",
                 lambda s: print_reversed(self.path, s, self.BUFFER)),
                ("last",
                 lambda s: print_last_lines(self.path, 10**9, s, self.BUFFER)),
            ):
                with self.subTest(shape=name, function=label):
                    sink = CountingSink()
                    peak = self.peak_memory(lambda: call(sink))
                    self.assertEqual(sink.length, length)
                    self.assertEqual(sink.head[:7], data[:7])
                    self.assertTrue(sink.tail.endswith(b"\n"))
                    self.assertLess(peak, 100_000)

    def logged(self, call):
        log = ReadLog()
        with log.patch():
            call()
        if not log.opened:
            self.skipTest("the file was not opened through open(path, 'rb')")
        return log

    def test_read_cost_of_reversed(self):
        for data in (b"x" * 400_000, (b"y" * 99 + b"\n") * 4_000,
                     (b"w" * 5_000 + b"\n") * 80):
            self.store(data)
            log = self.logged(
                lambda: print_reversed(self.path, CountingSink(), self.BUFFER))
            # Every byte is needed at least once and at most about twice.
            self.assertGreaterEqual(log.bytes_read, len(data) - 1)
            self.assertLessEqual(log.bytes_read,
                                 2 * len(data) + 2 * self.BUFFER)
            self.assertLessEqual(log.largest_request, self.BUFFER)
            self.assertLessEqual(log.calls, 4 * len(data) // self.BUFFER + 8)

    def test_last_lines_leaves_the_front_of_the_file_alone(self):
        self.store((b"y" * 99 + b"\n") * 20_000)
        log = self.logged(
            lambda: print_last_lines(self.path, 5, CountingSink(), self.BUFFER))
        self.assertLessEqual(log.bytes_read, 4 * self.BUFFER)
        self.assertLessEqual(log.largest_request, self.BUFFER)


if __name__ == "__main__":
    unittest.main()
