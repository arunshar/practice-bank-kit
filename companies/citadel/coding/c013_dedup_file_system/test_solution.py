"""Tests for c013. They import only from the module solution."""

import random
import unittest

from solution import DeletableFileSystem, FileSystem, HashSavingFileSystem

ALL = (FileSystem, HashSavingFileSystem, DeletableFileSystem)
WRITE_ONCE = (FileSystem, HashSavingFileSystem)


class CountingHash:
    """A mock hash that records every input. Modulus 1 makes everything collide."""

    def __init__(self, modulus=1_000_003):
        self.modulus = modulus
        self.inputs = []

    def __call__(self, data):
        self.inputs.append(data)
        value = 7
        for ch in data:
            value = (value * 31 + ord(ch)) % self.modulus
        return value % self.modulus

    @property
    def calls(self):
        return len(self.inputs)


class SharedBehavior(unittest.TestCase):
    def each(self, classes=ALL):
        for cls in classes:
            with self.subTest(cls=cls.__name__):
                yield cls

    def test_source_example(self):
        for cls in self.each():
            fs = cls(CountingHash())
            fs.writefile("/a/b/c.txt", "hello")
            fs.writefile("/a/b/e.txt", "hello")
            self.assertEqual(fs.readfile("/a/b/c.txt"), "hello")
            self.assertEqual(fs.readfile("/a/b/e.txt"), "hello")
            self.assertEqual(fs.stored_copies(), 1)

    def test_default_hash(self):
        for cls in self.each():
            fs = cls()
            fs.writefile("/x", "one")
            fs.writefile("/y", "one")
            fs.writefile("/z", "two")
            self.assertEqual(fs.stored_copies(), 2)
            self.assertEqual(fs.readfile("/z"), "two")

    def test_equal_length_different_contents(self):
        for cls in self.each():
            fs = cls(CountingHash())
            for path, data in (("/1", "abc"), ("/2", "abd"), ("/3", "abc"), ("/4", "abd")):
                fs.writefile(path, data)
            self.assertEqual([fs.readfile(p) for p in ("/1", "/2", "/3", "/4")],
                             ["abc", "abd", "abc", "abd"])
            self.assertEqual(fs.stored_copies(), 2)

    def test_empty_contents(self):
        for cls in self.each():
            fs = cls(CountingHash())
            self.assertEqual(fs.stored_copies(), 0)
            fs.writefile("/e1", "")
            fs.writefile("/e2", "")
            self.assertEqual(fs.readfile("/e1"), "")
            self.assertEqual(fs.readfile("/e2"), "")
            self.assertEqual(fs.stored_copies(), 1)

    def test_collision_keeps_contents_apart(self):
        for cls in self.each():
            fs = cls(lambda data: 0)
            for i, data in enumerate(["aa", "bb", "cc", "bb", "cc"]):
                fs.writefile(f"/{i}", data)
            self.assertEqual([fs.readfile(f"/{i}") for i in range(5)],
                             ["aa", "bb", "cc", "bb", "cc"])
            self.assertEqual(fs.stored_copies(), 3)

    def test_same_hash_but_different_length(self):
        for cls in self.each():
            fs = cls(lambda data: 0)
            fs.writefile("/s", "a")
            fs.writefile("/l", "aa")
            self.assertEqual((fs.readfile("/s"), fs.readfile("/l")), ("a", "aa"))
            self.assertEqual(fs.stored_copies(), 2)

    def test_missing_path(self):
        for cls in self.each():
            fs = cls()
            with self.assertRaises(FileNotFoundError):
                fs.readfile("/none")
            fs.writefile("/a/b", "x")
            for path in ("/a", "/a/b/", "/A/b", ""):
                with self.assertRaises(FileNotFoundError):
                    fs.readfile(path)

    def test_bad_arguments(self):
        for cls in self.each():
            counter = CountingHash()
            fs = cls(counter)
            fs.writefile("/len1", "x")
            before = counter.calls
            for path, data in (("", "x"), (None, "x"), (3, "x"), ("/p", None), ("/p", b"x")):
                with self.assertRaises(ValueError):
                    fs.writefile(path, data)
            self.assertEqual(counter.calls, before)
            self.assertEqual(fs.stored_copies(), 1)
            with self.assertRaises(FileNotFoundError):
                fs.readfile("/p")


class WriteOnce(unittest.TestCase):
    def test_original_path(self):
        for cls in WRITE_ONCE:
            with self.subTest(cls=cls.__name__):
                fs = cls(CountingHash())
                fs.writefile("/first", "same")
                fs.writefile("/second", "same")
                fs.writefile("/third", "same")
                fs.writefile("/other", "diff")
                self.assertEqual(fs.original_path("/first"), "/first")
                self.assertEqual(fs.original_path("/second"), "/first")
                self.assertEqual(fs.original_path("/third"), "/first")
                self.assertEqual(fs.original_path("/other"), "/other")
                with self.assertRaises(FileNotFoundError):
                    fs.original_path("/none")

    def test_second_write_is_rejected(self):
        for cls in WRITE_ONCE:
            with self.subTest(cls=cls.__name__):
                counter = CountingHash()
                fs = cls(counter)
                fs.writefile("/a", "same")
                fs.writefile("/b", "same")
                before = counter.calls
                for path in ("/a", "/b"):
                    for data in ("same", "new!", "longer data"):
                        with self.assertRaises(FileExistsError):
                            fs.writefile(path, data)
                self.assertEqual(counter.calls, before)
                self.assertEqual((fs.readfile("/a"), fs.readfile("/b")), ("same", "same"))
                self.assertEqual(fs.stored_copies(), 1)

    def test_random_against_brute_force(self):
        rng = random.Random(13)
        for cls in WRITE_ONCE:
            for modulus in (1, 2, 1_000_003):
                with self.subTest(cls=cls.__name__, modulus=modulus):
                    fs = cls(CountingHash(modulus))
                    log = []  # Every (path, data) in write order.
                    for i in range(300):
                        data = "".join(rng.choice("ab") for _ in range(rng.randrange(6)))
                        fs.writefile(f"/{i}", data)
                        log.append((f"/{i}", data))
                    for path, data in log:
                        self.assertEqual(fs.readfile(path), data)
                        first = next(p for p, d in log if d == data)
                        self.assertEqual(fs.original_path(path), first)
                    self.assertEqual(fs.stored_copies(), len({d for _, d in log}))


class HashCalls(unittest.TestCase):
    def test_new_lengths_need_no_hash(self):
        for cls in (HashSavingFileSystem, DeletableFileSystem):
            with self.subTest(cls=cls.__name__):
                counter = CountingHash()
                fs = cls(counter)
                for n in range(50):
                    fs.writefile(f"/{n}", "x" * n)
                self.assertEqual(counter.calls, 0)
                for n in range(50):
                    fs.readfile(f"/{n}")
                self.assertEqual(counter.calls, 0)

    def test_first_copy_is_hashed_once_and_late(self):
        for cls in (HashSavingFileSystem, DeletableFileSystem):
            with self.subTest(cls=cls.__name__):
                counter = CountingHash()
                fs = cls(counter)
                fs.writefile("/1", "aaa")
                self.assertEqual(counter.calls, 0)
                fs.writefile("/2", "bbb")
                self.assertEqual(sorted(counter.inputs), ["aaa", "bbb"])
                fs.writefile("/3", "aaa")
                self.assertEqual(counter.calls, 3)
                fs.writefile("/4", "ccc")
                self.assertEqual(counter.calls, 4)
                self.assertEqual(fs.stored_copies(), 3)


    def test_size_counts_characters_and_not_bytes(self):
        for cls in (HashSavingFileSystem, DeletableFileSystem):
            with self.subTest(cls=cls.__name__):
                counter = CountingHash()
                fs = cls(counter)
                fs.writefile("/composed", "\u00e9")  # one character, two UTF-8 bytes
                fs.writefile("/decomposed", "e\u0301")  # looks the same, two characters
                fs.writefile("/ascii", "abc")  # three characters, as many bytes as /decomposed
                self.assertEqual(counter.calls, 0)
                self.assertEqual(fs.stored_copies(), 3)
                fs.writefile("/again", "\u00e9")
                self.assertEqual(fs.stored_copies(), 3)
                self.assertEqual(fs.readfile("/decomposed"), "e\u0301")

    def test_hash_budget_with_random_writes_and_deletes(self):
        """New data is hashed only when its length is stored, and a copy is late-hashed once."""
        rng = random.Random(31)
        counter = CountingHash()
        fs = DeletableFileSystem(counter)
        model, hashed = {}, set()  # hashed holds the live contents whose hash is known
        for step in range(3000):
            before = counter.calls
            if model and rng.random() < 0.5:
                path = rng.choice(sorted(model))
                fs.deletefile(path)
                del model[path]
                expected = 0
            else:
                data = "".join(rng.choice("ab") for _ in range(rng.randrange(4)))
                peers = {d for d in model.values() if len(d) == len(data)}
                expected = len(peers - hashed) + 1 if peers else 0
                fs.writefile(f"/{step}", data)
                model[f"/{step}"] = data
                if peers:
                    hashed |= peers | {data}
            hashed &= set(model.values())
            self.assertEqual(counter.calls - before, expected)


class Deletion(unittest.TestCase):
    def test_first_path_deleted_while_shared(self):
        fs = DeletableFileSystem(CountingHash())
        fs.writefile("/a/b/c.txt", "hello")
        fs.writefile("/a/b/e.txt", "hello")
        self.assertEqual(fs.paths_sharing("/a/b/c.txt"), 2)
        fs.deletefile("/a/b/c.txt")
        self.assertEqual(fs.readfile("/a/b/e.txt"), "hello")
        self.assertEqual(fs.paths_sharing("/a/b/e.txt"), 1)
        self.assertEqual(fs.stored_copies(), 1)
        with self.assertRaises(FileNotFoundError):
            fs.readfile("/a/b/c.txt")
        fs.deletefile("/a/b/e.txt")
        self.assertEqual(fs.stored_copies(), 0)

    def test_missing_path(self):
        fs = DeletableFileSystem()
        fs.writefile("/a", "x")
        fs.deletefile("/a")
        for call in (fs.deletefile, fs.paths_sharing, fs.readfile):
            with self.assertRaises(FileNotFoundError):
                call("/a")
        self.assertEqual(fs.stored_copies(), 0)

    def test_freed_length_needs_no_hash_again(self):
        counter = CountingHash()
        fs = DeletableFileSystem(counter)
        fs.writefile("/1", "aaa")
        fs.writefile("/2", "bbb")
        fs.deletefile("/1")
        fs.deletefile("/2")
        before = counter.calls
        fs.writefile("/3", "aaa")
        self.assertEqual(counter.calls, before)
        self.assertEqual(fs.readfile("/3"), "aaa")
        self.assertEqual(fs.stored_copies(), 1)

    def test_overwrite(self):
        fs = DeletableFileSystem(CountingHash())
        fs.writefile("/a", "old")
        fs.writefile("/b", "old")
        fs.writefile("/a", "new")
        self.assertEqual((fs.readfile("/a"), fs.readfile("/b")), ("new", "old"))
        self.assertEqual(fs.stored_copies(), 2)
        fs.writefile("/b", "new")
        self.assertEqual(fs.stored_copies(), 1)
        self.assertEqual(fs.paths_sharing("/a"), 2)

    def test_overwrite_with_same_contents(self):
        counter = CountingHash()
        fs = DeletableFileSystem(counter)
        fs.writefile("/a", "same")
        fs.writefile("/a", "same")
        self.assertEqual(counter.calls, 0)
        self.assertEqual(fs.paths_sharing("/a"), 1)
        fs.deletefile("/a")
        self.assertEqual(fs.stored_copies(), 0)

    def test_failing_hash_changes_no_file(self):
        for good_calls in (0, 1):
            with self.subTest(good_calls=good_calls):
                budget = [good_calls]

                def flaky(data):
                    if budget[0] == 0:
                        raise RuntimeError("hash failed")
                    budget[0] -= 1
                    return len(data)

                fs = DeletableFileSystem(flaky)
                fs.writefile("/a", "aaa")
                for path in ("/a", "/b"):
                    with self.assertRaises(RuntimeError):
                        fs.writefile(path, "bbb")
                self.assertEqual(fs.readfile("/a"), "aaa")
                self.assertEqual(fs.stored_copies(), 1)
                with self.assertRaises(FileNotFoundError):
                    fs.readfile("/b")
                budget[0] = 10
                fs.writefile("/b", "aaa")
                self.assertEqual(fs.stored_copies(), 1)
                self.assertEqual(fs.paths_sharing("/a"), 2)

    def test_random_against_plain_dict(self):
        rng = random.Random(2026)
        for modulus in (1, 3, 1_000_003):
            with self.subTest(modulus=modulus):
                fs = DeletableFileSystem(CountingHash(modulus))
                model = {}  # Every path keeps its own full copy.
                for _ in range(4000):
                    path = f"/{rng.randrange(12)}"
                    if rng.random() < 0.55:
                        data = "".join(rng.choice("ab") for _ in range(rng.randrange(4)))
                        fs.writefile(path, data)
                        model[path] = data
                    elif path in model:
                        fs.deletefile(path)
                        del model[path]
                    else:
                        with self.assertRaises(FileNotFoundError):
                            fs.deletefile(path)
                    self.assertEqual(fs.stored_copies(), len(set(model.values())))
                    values = list(model.values())
                    for p, d in model.items():
                        self.assertEqual(fs.readfile(p), d)
                        self.assertEqual(fs.paths_sharing(p), values.count(d))
                for path in list(model):
                    fs.deletefile(path)
                self.assertEqual(fs.stored_copies(), 0)


if __name__ == "__main__":
    unittest.main()
