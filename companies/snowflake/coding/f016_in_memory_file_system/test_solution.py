"""Tests for f016. Run with: practicebank test f016 --target solution"""

import random
import unittest

from solution import DirectoryNotEmptyError, ExtendedFileSystem, FileSystem

BAD_PATHS = ["", "a", "a/b", "/a/", "//", "//a", "/a//b", " /a", None, 5, ["/a"]]


class FlatModel:
    """Brute force: one dictionary from path tuple to text, or None for a directory."""

    def __init__(self):
        self.items = {(): None}

    @staticmethod
    def parse(path):
        if path == "/":
            return ()
        parts = path.split("/")
        if len(parts) < 2 or parts[0] != "" or "" in parts[1:]:
            raise ValueError
        return tuple(parts[1:])

    def check(self, key):
        """Raise the error of the first bad step on the way to key."""
        for size in range(1, len(key) + 1):
            if self.items[key[: size - 1]] is not None:
                raise NotADirectoryError
            if key[:size] not in self.items:
                raise FileNotFoundError

    def below(self, key):
        return [k for k in self.items if len(k) > len(key) and k[: len(key)] == key]

    def ls(self, path):
        key = self.parse(path)
        self.check(key)
        if self.items[key] is not None:
            return [key[-1]]
        return sorted(k[-1] for k in self.below(key) if len(k) == len(key) + 1)

    def add_parents(self, key):
        for size in range(len(key)):
            if self.items.get(key[:size]) is not None:
                raise NotADirectoryError
        for size in range(len(key)):
            self.items.setdefault(key[:size], None)

    def mkdir(self, path):
        key = self.parse(path)
        self.add_parents(key)
        if self.items.setdefault(key, None) is not None:
            raise FileExistsError

    def addContentToFile(self, path, content):
        key = self.parse(path)
        self.add_parents(key)
        if key in self.items and self.items[key] is None:
            raise IsADirectoryError
        self.items[key] = self.items.get(key, "") + content

    def readContentFromFile(self, path):
        key = self.parse(path)
        self.check(key)
        if self.items[key] is None:
            raise IsADirectoryError
        return self.items[key]

    def delete(self, path, recursive=False):
        key = self.parse(path)
        if key == ():
            raise ValueError
        self.check(key)
        below = self.below(key)
        if below and not recursive:
            raise DirectoryNotEmptyError
        for k in below + [key]:
            del self.items[k]

    def mv(self, source, destination):
        old, new = self.parse(source), self.parse(destination)
        if old == ():
            raise ValueError
        self.check(old)
        if len(new) > len(old) and new[: len(old)] == old:
            raise ValueError
        if new == ():
            raise FileExistsError
        self.check(new[:-1])
        if self.items[new[:-1]] is not None:
            raise NotADirectoryError
        if new in self.items:
            raise FileExistsError
        for k in self.below(old) + [old]:
            self.items[new + k[len(old):]] = self.items.pop(k)


def outcome(call, *args):
    """Return the result of a call, or the exact type of its error."""
    try:
        return ("value", call(*args))
    except Exception as error:  # noqa: BLE001 - the type itself is compared
        return ("error", type(error))


def snapshot(fs):
    """Read the whole tree through public methods only."""
    found = {}
    stack = [()]
    while stack:
        key = stack.pop()
        path = "/" + "/".join(key)
        try:
            found[key] = fs.readContentFromFile(path)
        except IsADirectoryError:
            found[key] = None
            stack.extend(key + (name,) for name in fs.ls(path))
    return found


class ExampleTests(unittest.TestCase):
    def test_example_1_basic_calls(self):
        fs = FileSystem()
        self.assertEqual(fs.ls("/"), [])
        self.assertIsNone(fs.mkdir("/a/b/c"))
        self.assertIsNone(fs.addContentToFile("/a/b/c/d", "hello"))
        self.assertEqual(fs.ls("/"), ["a"])
        self.assertEqual(fs.readContentFromFile("/a/b/c/d"), "hello")
        fs.addContentToFile("/a/b/c/d", " world")
        self.assertEqual(fs.readContentFromFile("/a/b/c/d"), "hello world")
        self.assertEqual(fs.ls("/a/b/c/d"), ["d"])

    def test_example_2_order_and_missing_parents(self):
        fs = FileSystem()
        fs.addContentToFile("/logs/b.txt", "x")
        fs.mkdir("/logs/c")
        fs.mkdir("/logs/a")
        fs.mkdir("/logs/c")
        self.assertEqual(fs.ls("/logs"), ["a", "b.txt", "c"])
        self.assertEqual(fs.ls("/logs/b.txt"), ["b.txt"])

    def test_example_3_errors(self):
        fs = FileSystem()
        fs.addContentToFile("/f", "x")
        fs.mkdir("/d")
        cases = [
            (FileNotFoundError, fs.ls, ("/no",)),
            (FileNotFoundError, fs.readContentFromFile, ("/no",)),
            (IsADirectoryError, fs.readContentFromFile, ("/d",)),
            (IsADirectoryError, fs.addContentToFile, ("/d", "x")),
            (FileExistsError, fs.mkdir, ("/f",)),
            (NotADirectoryError, fs.mkdir, ("/f/g",)),
            (NotADirectoryError, fs.ls, ("/f/g",)),
            (ValueError, fs.ls, ("/d/",)),
        ]
        for error, call, args in cases:
            with self.subTest(call=call.__name__, args=args):
                self.assertRaises(error, call, *args)
        self.assertEqual(snapshot(fs), {(): None, ("f",): "x", ("d",): None})

    def test_example_4_delete_and_move(self):
        fs = ExtendedFileSystem()
        fs.addContentToFile("/a/b/f", "hi")
        fs.mkdir("/z")
        self.assertRaises(DirectoryNotEmptyError, fs.delete, "/a")
        self.assertIsNone(fs.mv("/a/b", "/z/c"))
        self.assertEqual(fs.readContentFromFile("/z/c/f"), "hi")
        self.assertEqual(fs.ls("/a"), [])
        self.assertRaises(FileExistsError, fs.mv, "/a", "/z")
        self.assertRaises(ValueError, fs.mv, "/z", "/z/c/d")
        self.assertIsNone(fs.delete("/a"))
        fs.delete("/z", recursive=True)
        self.assertEqual(fs.ls("/"), [])


class BaseEdgeTests(unittest.TestCase):
    def test_malformed_paths(self):
        fs = ExtendedFileSystem()
        fs.mkdir("/a/b")
        before = snapshot(fs)
        for path in BAD_PATHS:
            with self.subTest(path=path):
                self.assertRaises(ValueError, fs.ls, path)
                self.assertRaises(ValueError, fs.mkdir, path)
                self.assertRaises(ValueError, fs.addContentToFile, path, "x")
                self.assertRaises(ValueError, fs.readContentFromFile, path)
                self.assertRaises(ValueError, fs.delete, path)
                self.assertRaises(ValueError, fs.mv, path, "/new")
                self.assertRaises(ValueError, fs.mv, "/a", path)
        self.assertEqual(snapshot(fs), before)

    def test_root(self):
        fs = FileSystem()
        fs.mkdir("/")
        self.assertEqual(fs.ls("/"), [])
        self.assertRaises(IsADirectoryError, fs.addContentToFile, "/", "x")
        self.assertRaises(IsADirectoryError, fs.readContentFromFile, "/")

    def test_mkdir_on_existing_directory_keeps_contents(self):
        fs = FileSystem()
        fs.addContentToFile("/a/f", "x")
        fs.mkdir("/a")
        self.assertEqual(fs.readContentFromFile("/a/f"), "x")

    def test_empty_content_creates_an_empty_file(self):
        fs = FileSystem()
        fs.addContentToFile("/a/f", "")
        self.assertEqual(fs.readContentFromFile("/a/f"), "")
        self.assertEqual(fs.ls("/a"), ["f"])
        fs.addContentToFile("/a/f", "x")
        fs.addContentToFile("/a/f", "")
        self.assertEqual(fs.readContentFromFile("/a/f"), "x")

    def test_file_listing_differs_from_parent_listing(self):
        fs = FileSystem()
        fs.addContentToFile("/a/f", "x")
        fs.addContentToFile("/a/g", "y")
        self.assertEqual(fs.ls("/a/f"), ["f"])

    def test_content_must_be_text_and_failure_changes_nothing(self):
        fs = FileSystem()
        for content in (None, 3, b"x"):
            self.assertRaises(TypeError, fs.addContentToFile, "/a/f", content)
        self.assertEqual(fs.ls("/"), [])

    def test_names_are_compared_exactly(self):
        fs = FileSystem()
        for name in ["b", "B", "a10", "a2", ".", "..", "a b", "\u00e9", "_"]:
            fs.mkdir("/" + name)
        self.assertEqual(
            fs.ls("/"), [".", "..", "B", "_", "a b", "a10", "a2", "b", "\u00e9"]
        )

    def test_returned_list_is_a_copy(self):
        fs = FileSystem()
        fs.mkdir("/a")
        fs.ls("/").append("fake")
        self.assertEqual(fs.ls("/"), ["a"])

    def test_two_systems_are_independent(self):
        first, second = FileSystem(), FileSystem()
        first.addContentToFile("/a", "x")
        self.assertEqual(second.ls("/"), [])

    def test_deep_path_and_many_appends(self):
        fs = ExtendedFileSystem()
        deep = "/d" * 20000
        fs.addContentToFile(deep + "/f", "x")
        for _ in range(20000):
            fs.addContentToFile("/log", "ab")
        self.assertEqual(fs.readContentFromFile("/log"), "ab" * 20000)
        self.assertEqual(fs.readContentFromFile(deep + "/f"), "x")
        fs.mv("/d", "/e")
        self.assertEqual(fs.ls("/e" + "/d" * 19999), ["f"])
        fs.delete("/e", recursive=True)
        self.assertEqual(fs.ls("/"), ["log"])

    def test_order_is_by_code_point_and_not_by_number(self):
        # "\u0663" is the Arabic-Indic digit three, so int() would read it as 3.
        fs = FileSystem()
        for name in ["\u0663", "10", "3", "03", "-1", "0"]:
            fs.addContentToFile("/" + name, name)
        self.assertEqual(fs.ls("/"), ["-1", "0", "03", "10", "3", "\u0663"])
        self.assertEqual(fs.readContentFromFile("/\u0663"), "\u0663")

    def test_failed_calls_below_a_file_add_nothing(self):
        fs = FileSystem()
        fs.addContentToFile("/a/f", "x")
        before = snapshot(fs)
        self.assertRaises(NotADirectoryError, fs.mkdir, "/a/f/g/h")
        self.assertRaises(NotADirectoryError, fs.addContentToFile, "/a/f/g/h", "y")
        self.assertEqual(snapshot(fs), before)


class ExtendedTests(unittest.TestCase):
    def build(self):
        fs = ExtendedFileSystem()
        fs.addContentToFile("/a/f", "one")
        fs.mkdir("/a/sub")
        fs.addContentToFile("/ab", "two")
        return fs

    def test_delete_file_and_empty_directory(self):
        fs = self.build()
        fs.delete("/a/f")
        fs.delete("/a/sub")
        self.assertEqual(fs.ls("/a"), [])
        fs.delete("/a")
        self.assertEqual(fs.ls("/"), ["ab"])

    def test_delete_errors_change_nothing(self):
        fs = self.build()
        before = snapshot(fs)
        self.assertRaises(ValueError, fs.delete, "/")
        self.assertRaises(ValueError, fs.delete, "/", True)
        self.assertRaises(FileNotFoundError, fs.delete, "/no", True)
        self.assertRaises(NotADirectoryError, fs.delete, "/ab/x")
        self.assertRaises(DirectoryNotEmptyError, fs.delete, "/a")
        self.assertEqual(snapshot(fs), before)

    def test_recreated_file_starts_empty(self):
        fs = self.build()
        fs.delete("/a/f", recursive=True)
        fs.addContentToFile("/a/f", "new")
        self.assertEqual(fs.readContentFromFile("/a/f"), "new")

    def test_move_file_renames_it(self):
        fs = self.build()
        fs.mv("/a/f", "/a/g")
        self.assertEqual(fs.ls("/a"), ["g", "sub"])
        self.assertEqual(fs.ls("/a/g"), ["g"])
        self.assertEqual(fs.readContentFromFile("/a/g"), "one")

    def test_move_to_a_name_that_shares_a_text_prefix(self):
        fs = self.build()
        fs.mkdir("/abc")
        fs.mv("/a", "/abc/a")
        self.assertEqual(fs.readContentFromFile("/abc/a/f"), "one")
        fs.mv("/abc", "/abcd")
        self.assertEqual(fs.ls("/"), ["ab", "abcd"])

    def test_move_errors_change_nothing(self):
        fs = self.build()
        before = snapshot(fs)
        cases = [
            (ValueError, "/", "/x"),
            (FileNotFoundError, "/no", "/no/x"),
            (NotADirectoryError, "/ab/x", "/y"),
            (ValueError, "/a", "/a/x"),
            (ValueError, "/a", "/a/sub/x"),
            (ValueError, "/ab", "/ab/x"),
            (FileExistsError, "/a", "/a"),
            (FileExistsError, "/a", "/"),
            (FileExistsError, "/ab", "/a/sub"),
            (FileExistsError, "/ab", "/a/f"),
            (FileExistsError, "/a/sub", "/a"),
            (FileNotFoundError, "/a", "/no/x"),
            (NotADirectoryError, "/a", "/ab/x"),
        ]
        for error, source, destination in cases:
            with self.subTest(source=source, destination=destination):
                self.assertRaises(error, fs.mv, source, destination)
                self.assertEqual(snapshot(fs), before)

    def test_move_up_and_reuse_of_the_old_path(self):
        fs = self.build()
        fs.mv("/a/sub", "/sub")
        fs.mv("/a", "/sub/a")
        fs.addContentToFile("/a/f", "new")
        self.assertEqual(fs.readContentFromFile("/sub/a/f"), "one")
        self.assertEqual(fs.readContentFromFile("/a/f"), "new")


class RandomizedTests(unittest.TestCase):
    def test_against_flat_model(self):
        rng = random.Random(16)
        seen = set()
        for _ in range(150):
            fs, model = ExtendedFileSystem(), FlatModel()

            def path():
                roll = rng.random()
                if roll < 0.03:
                    return rng.choice(["", "a", "/a/", "//", "/a//b"])
                if roll < 0.07:
                    return "/"
                size = rng.randint(1, 4)
                return "".join("/" + rng.choice(["a", "b", "ab"]) for _ in range(size))

            for _ in range(80):
                name = rng.choice(
                    ["ls", "mkdir", "addContentToFile", "readContentFromFile", "delete", "mv", "mv"]
                )
                args = [path()]
                if name == "addContentToFile":
                    args.append(rng.choice(["", "x", "yz"]))
                elif name == "delete":
                    args.append(rng.random() < 0.3)
                elif name == "mv":
                    args.append(path())
                expected = outcome(getattr(model, name), *args)
                self.assertEqual(outcome(getattr(fs, name), *args), expected, (name, args))
                self.assertEqual(snapshot(fs), model.items, (name, args))
                seen.add((name, expected[1] if expected[0] == "error" else "ok"))
        # The random calls must reach the interesting cases, not only errors.
        for case in [
            ("mv", "ok"),
            ("mv", FileExistsError),
            ("mv", NotADirectoryError),
            ("delete", "ok"),
            ("delete", DirectoryNotEmptyError),
            ("mkdir", FileExistsError),
            ("addContentToFile", IsADirectoryError),
        ]:
            self.assertIn(case, seen)


if __name__ == "__main__":
    unittest.main()
