import builtins
import os
import random
import signal
import tempfile
import threading
import tracemalloc
import unittest
from unittest import mock

from solution import (
    DuplicateIndex,
    find_duplicate_files,
    find_duplicate_files_parallel,
    find_duplicates_in_listing,
    split_into_identical_groups,
)

MIB = 1 << 20


def brute_force(paths):
    """Compare whole files pairwise."""
    contents = []
    for path in sorted(paths):
        with open(path, "rb") as handle:
            contents.append((path, handle.read()))
    groups, used = [], set()
    for i, (path, data) in enumerate(contents):
        if path in used:
            continue
        group = [path] + [p for p, d in contents[i + 1:] if d == data]
        used.update(group)
        if len(group) > 1:
            groups.append(group)
    return groups


class CountingOpen:
    """Replaces open and counts the opened files and the bytes read."""

    def __init__(self):
        self.real_open = builtins.open
        self.opened = []
        self.bytes_read = 0
        self.lock = threading.Lock()

    def __call__(self, path, *args, **kwargs):
        with self.lock:
            self.opened.append(os.fspath(path) if not isinstance(path, int) else path)
        handle = self.real_open(path, *args, **kwargs)
        counter = self

        class Wrapper:
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                handle.close()

            def __getattr__(self, name):
                return getattr(handle, name)

            def _count(self, amount):
                with counter.lock:
                    counter.bytes_read += amount

            def read(self, *a):
                data = handle.read(*a)
                self._count(len(data))
                return data

            def readinto(self, buffer):
                amount = handle.readinto(buffer)
                self._count(amount)
                return amount

        return Wrapper()


class TreeCase(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.root = os.path.join(holder.name, "root")
        os.mkdir(self.root)

    def put(self, name, data=b""):
        path = os.path.join(self.root, *name.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(data)
        return path

    def names(self, groups):
        return [[os.path.relpath(p, self.root) for p in g] for g in groups]

    def check(self, expected):
        self.assertEqual(self.names(find_duplicate_files(self.root)), expected)
        self.assertEqual(self.names(find_duplicate_files_parallel(self.root, 3)), expected)


class BaseProblem(TreeCase):
    def test_example_1_fixture(self):
        for name, data in [
            ("a.txt", b"alpha"), ("sub/a2.txt", b"alpha"),
            ("b.txt", b"bravo"), ("sub/x/b2.txt", b"bravo"),
            ("only.txt", b"charlie"), ("empty.txt", b""),
        ]:
            self.put(name, data)
        self.check([["a.txt", "sub/a2.txt"], ["b.txt", "sub/x/b2.txt"]])

    def test_example_2_empty_files(self):
        self.put("e1")
        self.put("d/e2")
        self.put("f", b"x")
        self.check([["d/e2", "e1"]])

    def test_example_3_same_size_only(self):
        self.put("p", b"abc")
        self.put("q", b"abd")
        self.check([])

    def test_empty_tree(self):
        os.mkdir(os.path.join(self.root, "nothing"))
        self.check([])

    def test_same_name_different_content(self):
        self.put("x/same.txt", b"one")
        self.put("y/same.txt", b"two")
        self.check([])

    def test_paths_start_with_the_given_root(self):
        self.put("a", b"1")
        self.put("b", b"1")
        old = os.getcwd()
        os.chdir(os.path.dirname(self.root))
        try:
            self.assertEqual(
                find_duplicate_files("root"),
                [[os.path.join("root", "a"), os.path.join("root", "b")]],
            )
        finally:
            os.chdir(old)

    def test_groups_of_three_and_order(self):
        for name in ("z", "m/k", "a"):
            self.put(name, b"three")
        self.put("b", b"other")
        self.put("c", b"other")
        self.check([["a", "m/k", "z"], ["b", "c"]])

    def test_sizes_around_1024_bytes(self):
        for size in (1023, 1024, 1025, 1026):
            base = bytes(size - 1)
            self.put(f"{size}/a", base + b"x")
            self.put(f"{size}/b", base + b"x")
            self.put(f"{size}/c", base + b"y")
        self.check([[f"{s}/a", f"{s}/b"] for s in (1023, 1024, 1025, 1026)])

    def test_difference_in_the_last_byte_of_a_large_file(self):
        body = bytes(2 * MIB)
        self.put("a", body + b"1")
        self.put("b", body + b"2")
        self.put("c", body + b"1")
        self.check([["a", "c"]])

    def test_shared_prefix_with_different_sizes(self):
        self.put("a", bytes(3000))
        self.put("b", bytes(3001))
        self.check([])

    def test_deep_tree(self):
        deep = "/".join(["d"] * 250)
        self.put(deep + "/f", b"deep")
        self.put("f", b"deep")
        self.check([[deep + "/f", "f"]])

    def test_bad_root(self):
        path = self.put("file", b"1")
        for bad in (path, os.path.join(self.root, "missing"), ""):
            with self.assertRaises(NotADirectoryError):
                find_duplicate_files(bad)
            with self.assertRaises(NotADirectoryError):
                find_duplicate_files_parallel(bad, 2)

    def test_bad_worker_count(self):
        for bad in (0, -1):
            with self.assertRaises(ValueError):
                find_duplicate_files_parallel(self.root, bad)


    def test_unusual_names(self):
        names = ["a b", "caf\u00e9", "line\nbreak", "\u0663"]
        for name in names:
            self.put(name, b"same")
        self.check([sorted(names)])

    def test_first_difference_at_the_read_boundaries(self):
        size = MIB + 1
        for at in (1023, 1024, MIB - 1, MIB):
            data = bytearray(size)
            data[at] = 1
            self.put(f"d{at}", bytes(data))
        self.put("zero1", bytes(size))
        self.put("zero2", bytes(size))
        self.check([["zero1", "zero2"]])


class LinksAndErrors(TreeCase):
    def test_file_that_disappears_between_the_two_reads(self):
        paths = [self.put(name, bytes(5000)) for name in "abc"]
        real_open, opened = builtins.open, []

        def fake_open(path, *args, **kwargs):
            opened.append(path)
            if path == paths[1] and opened.count(path) == 2:
                raise FileNotFoundError(2, "gone", path)
            return real_open(path, *args, **kwargs)

        errors = []
        with mock.patch("builtins.open", fake_open):
            found = find_duplicate_files(self.root, on_error=errors.append)
        self.assertEqual(found, [[paths[0], paths[2]]])
        self.assertEqual([e.filename for e in errors], [paths[1]])

    def test_links_are_skipped(self):
        target = self.put("real/a", b"data")
        os.symlink(target, os.path.join(self.root, "link_to_file"))
        os.symlink(os.path.join(self.root, "real"), os.path.join(self.root, "link_to_dir"))
        os.symlink(self.root, os.path.join(self.root, "real", "loop"))
        os.symlink("missing", os.path.join(self.root, "broken"))
        self.check([])

    def test_root_may_be_a_link(self):
        self.put("a", b"1")
        self.put("b", b"1")
        link = self.root + "_link"
        os.symlink(self.root, link)
        self.assertEqual(
            find_duplicate_files(link),
            [[os.path.join(link, "a"), os.path.join(link, "b")]],
        )

    def test_hard_links_are_listed(self):
        path = self.put("a", b"data")
        os.link(path, os.path.join(self.root, "b"))
        self.check([["a", "b"]])

    @unittest.skipUnless(hasattr(os, "mkfifo") and hasattr(signal, "alarm"), "needs POSIX")
    def test_pipes_are_not_opened(self):
        def too_long(signum, frame):
            raise AssertionError("the search blocked on a pipe")

        self.put("e1")
        self.put("e2")
        os.mkfifo(os.path.join(self.root, "pipe"))
        previous = signal.signal(signal.SIGALRM, too_long)
        signal.alarm(3)
        try:
            self.assertEqual(self.names(find_duplicate_files(self.root)), [["e1", "e2"]])
        finally:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, previous)

    @unittest.skipIf(not hasattr(os, "geteuid") or os.geteuid() == 0, "needs a normal user")
    def test_unreadable_files_and_folders(self):
        for name in ("a", "b", "locked"):
            self.put(name, b"same")
        for name in ("e1", "e2", "e_locked"):
            self.put(name)
        self.put("closed/c", b"same")
        blocked = [os.path.join(self.root, n) for n in ("locked", "e_locked", "closed")]
        for path in blocked:
            os.chmod(path, 0)
        try:
            self.check([["a", "b"], ["e1", "e2"]])
            for search in (find_duplicate_files, find_duplicate_files_parallel):
                errors = []
                search(self.root, on_error=errors.append)
                self.assertTrue(all(isinstance(e, PermissionError) for e in errors))
                self.assertEqual(sorted(e.filename for e in errors), sorted(blocked))
        finally:
            for path in blocked:
                os.chmod(path, 0o700)

    @unittest.skipIf(not hasattr(os, "geteuid") or os.geteuid() == 0, "needs a normal user")
    def test_root_that_cannot_be_listed(self):
        self.put("a", b"1")
        self.put("b", b"1")
        os.chmod(self.root, 0)
        try:
            errors = []
            self.assertEqual(find_duplicate_files(self.root, on_error=errors.append), [])
            self.assertEqual(len(errors), 1)
        finally:
            os.chmod(self.root, 0o700)


class WorkLimits(TreeCase):
    def test_unique_size_is_not_opened(self):
        for size in (0, 1, 2, 1023, 1024, 1025, 5000):
            self.put(f"f{size}", bytes(size))
        counter = CountingOpen()
        with mock.patch("builtins.open", counter):
            self.assertEqual(find_duplicate_files(self.root), [])
        self.assertEqual(counter.opened, [])

    def test_early_difference_is_cheap(self):
        paths = [self.put(name, name.encode() + bytes(4 * MIB)) for name in "abc"]
        for search in (
            lambda: find_duplicate_files(self.root),
            lambda: split_into_identical_groups(paths, 4096),
        ):
            counter = CountingOpen()
            with mock.patch("builtins.open", counter):
                self.assertEqual(search(), [])
            self.assertLess(counter.bytes_read, MIB)

    def test_shared_prefix_across_sizes_is_cheap(self):
        # Each size has two files, and they differ in the first byte.
        for size in (4 * MIB, 4 * MIB + 1):
            for first in (b"x", b"y"):
                self.put(f"{size}{first.decode()}", first + bytes(size - 1))
        counter = CountingOpen()
        with mock.patch("builtins.open", counter):
            self.assertEqual(find_duplicate_files(self.root), [])
        self.assertLess(counter.bytes_read, MIB)

    def test_large_files_stay_out_of_memory(self):
        body = bytes(32 * MIB)
        paths = [self.put("a", body), self.put("b", body)]
        del body
        for search in (
            lambda: find_duplicate_files(self.root),
            lambda: split_into_identical_groups(paths),
        ):
            tracemalloc.start()
            try:
                self.assertEqual(search(), [paths])
                peak = tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
            self.assertLess(peak, 16 * MIB)


class ExactComparison(TreeCase):
    def test_groups_with_every_small_chunk_size(self):
        a = self.put("a", b"abcdef")
        b = self.put("b", b"abcdef")
        c = self.put("c", b"abcdeX")
        d = self.put("d", b"abc")
        e = self.put("e", b"abc")
        f = self.put("f")
        for chunk_size in range(1, 9):
            self.assertEqual(
                split_into_identical_groups([f, e, d, c, b, a], chunk_size),
                [[a, b], [d, e]],
            )

    def test_empty_files_and_empty_input(self):
        a, b = self.put("a"), self.put("b")
        self.assertEqual(split_into_identical_groups([b, a]), [[a, b]])
        self.assertEqual(split_into_identical_groups([]), [])

    def test_repeated_path_counts_once(self):
        a = self.put("a", b"1")
        self.assertEqual(split_into_identical_groups([a, a]), [])

    def test_errors(self):
        a = self.put("a", b"1")
        for bad in (0, -1):
            with self.assertRaises(ValueError):
                split_into_identical_groups([a], bad)
        with self.assertRaises(FileNotFoundError):
            split_into_identical_groups([a, a + "missing"])


class RealTime(TreeCase):
    def test_write_overwrite_delete(self):
        index = DuplicateIndex()
        a, b = self.put("a", b"one"), self.put("b", b"one")
        self.assertEqual(index.record_write(b), [])
        self.assertEqual(index.record_write(a), [b])
        self.assertEqual(index.record_write(a), [b])
        self.assertEqual(index.groups(), [[a, b]])
        self.put("a", b"two")
        self.assertEqual(index.record_write(a), [])
        self.assertEqual(index.groups(), [])
        c = self.put("c", b"two")
        self.assertEqual(index.record_write(c), [a])
        index.record_delete(a)
        index.record_delete(a)
        self.assertEqual(index.groups(), [])
        d = self.put("d", b"two")
        self.assertEqual(index.record_write(d), [c])

    def test_path_that_became_unusable_is_dropped(self):
        index = DuplicateIndex()
        a, b = self.put("a", b"one"), self.put("b", b"one")
        index.record_write(a)
        index.record_write(b)
        os.remove(b)
        self.assertEqual(index.record_write(b), [])
        self.assertEqual(index.groups(), [])
        os.symlink(a, b)
        self.assertEqual(index.record_write(b), [])
        self.assertEqual(index.groups(), [])


class Listing(unittest.TestCase):
    def test_groups(self):
        lines = ["root/a 1.txt(abcd) 2.txt(efgh)", "root/c 3.txt(abcd)",
                 "root/c/d 4.txt(efgh)", "root 4.txt(efgh)", "root/none", "root/u 5(zz)"]
        self.assertEqual(
            find_duplicates_in_listing(lines),
            [["root/4.txt", "root/a/2.txt", "root/c/d/4.txt"],
             ["root/a/1.txt", "root/c/3.txt"]],
        )

    def test_empty_contents_and_inner_brackets(self):
        self.assertEqual(
            find_duplicates_in_listing(["d a() b() c((x)) e((x)) f(x)"]),
            [["d/a", "d/b"], ["d/c", "d/e"]],
        )
        self.assertEqual(find_duplicates_in_listing([]), [])

    def test_bad_lines(self):
        for bad in ("", "  ", "d a", "d a(x", "d ax)", "d (x)"):
            with self.assertRaises(ValueError):
                find_duplicates_in_listing([bad])


class Randomized(TreeCase):
    def test_against_brute_force(self):
        rng = random.Random(20260911)
        for round_number in range(40):
            paths = []
            index = DuplicateIndex()
            for number in range(rng.randrange(1, 25)):
                size = rng.choice([0, 1, 2, 1023, 1024, 1025, 3000])
                data = bytearray(size)
                if size and rng.random() < 0.6:
                    data[rng.choice([0, size // 2, size - 1])] = rng.randrange(1, 3)
                folder = "/".join(rng.choice("pq") for _ in range(rng.randrange(4)))
                name = f"{round_number}/{folder}/f{number}".replace("//", "/")
                paths.append(self.put(name, bytes(data)))
                index.record_write(paths[-1])
            expected = brute_force(paths)
            root = os.path.join(self.root, str(round_number))
            self.assertEqual(find_duplicate_files(root), expected)
            self.assertEqual(find_duplicate_files_parallel(root, 4), expected)
            self.assertEqual(
                split_into_identical_groups(paths, rng.choice([1000, 1024, 5000])), expected
            )
            self.assertEqual(index.groups(), expected)


if __name__ == "__main__":
    unittest.main()
