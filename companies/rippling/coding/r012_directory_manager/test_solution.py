"""Tests for r012. Run with: practicebank test r012 --target solution"""

import random
import unittest

from solution import (
    DirectoryManager,
    DirectoryNotEmptyError,
    FastSearchDirectoryManager,
)

BAD_NAMES = ["", ".", "..", "/", "a/b", "/a", "a/", None, 0, -1, ["a"], b"a"]


class FlatModel:
    """Brute force: one dictionary from a tuple of names to is_directory."""

    def __init__(self):
        self.items = {(): True}
        self.here = ()

    @staticmethod
    def check(name):
        if name in ("", ".", "..") or "/" in name:
            raise ValueError

    def create(self, name, is_directory):
        self.check(name)
        if self.here + (name,) in self.items:
            raise FileExistsError
        self.items[self.here + (name,)] = is_directory

    def create_file(self, name):
        self.create(name, False)

    def create_directory(self, name):
        self.create(name, True)

    def below(self, key):
        return [k for k in self.items if len(k) > len(key) and k[: len(key)] == key]

    def delete(self, name, recursive=False):
        self.check(name)
        key = self.here + (name,)
        if key not in self.items:
            raise FileNotFoundError
        below = self.below(key)
        if below and not recursive:
            raise DirectoryNotEmptyError
        for k in below + [key]:
            del self.items[k]

    def list_contents(self):
        keys = [k for k in self.below(self.here) if len(k) == len(self.here) + 1]
        return [k[-1] + ("/" if self.items[k] else "") for k in sorted(keys)]

    def change_directory(self, path):
        if path == "":
            raise ValueError
        key = () if path[0] == "/" else self.here
        for part in path.split("/"):
            if part == "..":
                key = key[:-1]
            elif part not in ("", "."):
                key += (part,)
                if key not in self.items:
                    raise FileNotFoundError
                if not self.items[key]:
                    raise NotADirectoryError
        self.here = key

    def working_directory(self):
        return "/" + "/".join(self.here)

    def find(self, name):
        self.check(name)
        return sorted("/" + "/".join(k) for k in self.below(self.here) if k[-1] == name)

    def find_prefix(self, prefix):
        if "/" in prefix:
            raise ValueError
        keys = [k for k in self.below(self.here) if k[-1][: len(prefix)] == prefix]
        return sorted("/" + "/".join(k) for k in keys)


def outcome(call, *args):
    """Return the result of a call, or the exact type of its error."""
    try:
        return ("value", call(*args))
    except Exception as error:  # the type itself is compared
        return ("error", type(error))


def fill(manager, directories=(), files=()):
    """Create entries from absolute paths, then go back to the root."""
    for paths, create in (
        (directories, manager.create_directory),
        (files, manager.create_file),
    ):
        for path in paths:
            parent, _, name = path.rpartition("/")
            manager.change_directory(parent or "/")
            create(name)
    manager.change_directory("/")
    return manager


class DirectoryManagerTests(unittest.TestCase):
    """FastSearchTests runs every one of these again on the other class."""

    make = DirectoryManager

    def test_example_1(self):
        m = self.make()
        self.assertEqual(m.list_contents(), [])
        self.assertIsNone(m.create_directory("src"))
        self.assertIsNone(m.create_file("notes.txt"))
        self.assertEqual(m.list_contents(), ["notes.txt", "src/"])
        self.assertRaises(FileExistsError, m.create_file, "src")
        self.assertIsNone(m.delete("notes.txt"))
        self.assertEqual(m.list_contents(), ["src/"])

    def test_example_2(self):
        m = self.make()
        m.create_directory("a")
        self.assertIsNone(m.change_directory("a"))
        m.create_directory("b")
        m.create_file("f")
        m.change_directory("./b")
        self.assertEqual(m.working_directory(), "/a/b")
        self.assertRaises(NotADirectoryError, m.change_directory, "../f")
        self.assertEqual(m.working_directory(), "/a/b")
        m.change_directory("../../..")
        self.assertEqual(m.working_directory(), "/")
        self.assertRaises(DirectoryNotEmptyError, m.delete, "a")
        self.assertEqual(m.list_contents(), ["a/"])
        self.assertIsNone(m.delete("a", recursive=True))
        self.assertRaises(FileNotFoundError, m.change_directory, "a")
        self.assertEqual(m.list_contents(), [])

    def test_example_3(self):
        m = fill(self.make(), ["/a", "/a/b"], ["/log", "/a/log", "/a/b/log", "/a/b/login"])
        self.assertEqual(m.find("log"), ["/a/b/log", "/a/log", "/log"])
        m.change_directory("/a/b")
        self.assertEqual(m.find("log"), ["/a/b/log"])
        m.change_directory("/a")
        self.assertEqual(m.find_prefix("log"), ["/a/b/log", "/a/b/login", "/a/log"])
        self.assertEqual(m.find("a"), [])

    def test_bad_names_change_nothing(self):
        m = fill(self.make(), ["/a", "/a/b"])
        for name in BAD_NAMES:
            with self.subTest(name=name):
                self.assertRaises(ValueError, m.create_file, name)
                self.assertRaises(ValueError, m.create_directory, name)
                self.assertRaises(ValueError, m.delete, name)
                self.assertRaises(ValueError, m.delete, name, True)
                self.assertRaises(ValueError, m.find, name)
        self.assertEqual(m.find_prefix(""), ["/a", "/a/b"])

    def test_bad_paths_and_prefixes(self):
        m = self.make()
        for path in ["", None, 0, ["a"], b"/"]:
            self.assertRaises(ValueError, m.change_directory, path)
        for prefix in ["/", "a/", None, 0, b""]:
            self.assertRaises(ValueError, m.find_prefix, prefix)

    def test_unusual_names_are_allowed(self):
        m = self.make()
        for name in ["...", ".git", " ", "a b", "*", "\u0663", "3", "-1"]:
            m.create_directory(name)
        self.assertEqual(
            m.list_contents(),
            [" /", "*/", "-1/", ".../", ".git/", "3/", "a b/", "\u0663/"],
        )
        m.change_directory("...")
        self.assertEqual(m.working_directory(), "/...")

    def test_order_ignores_the_directory_mark(self):
        m = fill(self.make(), ["/a"], ["/a!", "/B", "/a0"])
        self.assertEqual(m.list_contents(), ["B", "a/", "a!", "a0"])

    def test_one_namespace(self):
        m = fill(self.make(), ["/d", "/d/x"], ["/f"])
        for name in ("d", "f"):
            self.assertRaises(FileExistsError, m.create_file, name)
            self.assertRaises(FileExistsError, m.create_directory, name)
        self.assertEqual(m.find("x"), ["/d/x"])  # The old directory is still there.
        m.change_directory("d")
        m.create_file("d")  # The same name is free in another directory.
        self.assertEqual(m.list_contents(), ["d", "x/"])

    def test_change_directory_forms(self):
        m = fill(self.make(), ["/a", "/a/b", "/c"], ["/a/f"])
        for path, expected in [
            ("//a///b/", "/a/b"),
            (".", "/a/b"),
            ("..", "/a"),
            ("b/../../c", "/c"),
            ("/", "/"),
            ("..", "/"),
            ("../../a", "/a"),
        ]:
            m.change_directory(path)
            self.assertEqual(m.working_directory(), expected, path)

    def test_change_directory_failures_do_not_move(self):
        m = fill(self.make(), ["/a", "/a/b"], ["/a/f"])
        m.change_directory("/a")
        for error, path in [
            (FileNotFoundError, "nope"),
            (FileNotFoundError, "nope/.."),
            (FileNotFoundError, "b/nope"),
            (FileNotFoundError, "a"),
            (NotADirectoryError, "f"),
            (NotADirectoryError, "f/"),
            (NotADirectoryError, "f/.."),
            (NotADirectoryError, "f/nope"),
            (NotADirectoryError, "/a/f"),
        ]:
            with self.subTest(path=path):
                self.assertRaises(error, m.change_directory, path)
                self.assertEqual(m.working_directory(), "/a")

    def test_delete_rules(self):
        m = fill(self.make(), ["/empty", "/full", "/full/x"], ["/f", "/g"])
        self.assertRaises(FileNotFoundError, m.delete, "nope")
        self.assertRaises(FileNotFoundError, m.delete, "nope", True)
        self.assertRaises(FileNotFoundError, m.delete, "x")  # It is one level down.
        m.delete("empty")
        m.delete("f")
        m.delete("g", recursive=True)
        self.assertEqual(m.list_contents(), ["full/"])

    def test_new_directory_does_not_keep_old_entries(self):
        m = fill(self.make(), ["/a", "/a/b"], ["/a/b/f"])
        m.delete("a", recursive=True)
        self.assertEqual(m.find("f"), [])
        self.assertEqual(m.find("a"), [])
        self.assertEqual(m.find_prefix(""), [])
        m.create_directory("a")
        m.change_directory("a")
        self.assertEqual(m.list_contents(), [])
        m.create_file("f")
        self.assertEqual(m.find("f"), ["/a/f"])

    def test_delete_keeps_other_entries_with_the_same_name(self):
        m = fill(self.make(), ["/a", "/b", "/a/x"], ["/a/x/f", "/b/f", "/b/x"])
        m.delete("a", recursive=True)
        self.assertEqual(m.find("f"), ["/b/f"])
        self.assertEqual(m.find("x"), ["/b/x"])
        self.assertEqual(m.find_prefix(""), ["/b", "/b/f", "/b/x"])

    def test_search_compares_names_and_not_path_text(self):
        # "/ab" starts with the text "/a", but it is not below "/a".
        m = fill(self.make(), ["/a", "/ab"], ["/ab/f", "/a/f", "/F"])
        m.change_directory("a")
        self.assertEqual(m.find("f"), ["/a/f"])
        self.assertEqual(m.find_prefix("f"), ["/a/f"])
        m.change_directory("/")
        self.assertEqual(m.find("f"), ["/a/f", "/ab/f"])

    def test_search_excludes_the_current_directory(self):
        m = fill(self.make(), ["/a", "/a/a"])
        m.change_directory("/a")
        self.assertEqual(m.find("a"), ["/a/a"])
        self.assertEqual(m.find_prefix(""), ["/a/a"])

    def test_find_needs_the_whole_name(self):
        m = fill(self.make(), [], ["/log", "/login", "/lo", "/blog", "/lp"])
        self.assertEqual(m.find("log"), ["/log"])
        self.assertEqual(m.find("l"), [])
        self.assertEqual(m.find_prefix("log"), ["/log", "/login"])
        self.assertEqual(m.find_prefix("lo"), ["/lo", "/log", "/login"])
        self.assertEqual(m.find_prefix("z"), [])

    def test_search_results_are_sorted_as_text(self):
        m = fill(self.make(), ["/a", "/a!"], ["/a/f", "/a!/f"])
        self.assertEqual(m.find("f"), ["/a!/f", "/a/f"])

    def test_returned_list_is_a_copy(self):
        m = fill(self.make(), ["/a"])
        m.list_contents().append("fake")
        m.find("a").append("fake")
        self.assertEqual(m.list_contents(), ["a/"])
        self.assertEqual(m.find("a"), ["/a"])

    def test_prefix_edges_in_unicode_order(self):
        last = "\U0010ffff"  # the largest code point, so "prefix + last" is no upper bound
        m = fill(self.make(), [], ["/a", "/a" + last, "/a" + last + "z", "/b", "/A", "/\u00e9"])
        self.assertEqual(m.find_prefix("a"), ["/a", "/a" + last, "/a" + last + "z"])
        self.assertEqual(m.find_prefix(last), [])
        self.assertEqual(m.find_prefix("e"), [])  # an accented letter is another letter

    def test_chain_of_equal_names(self):
        m = fill(self.make(), ["/x", "/x/x", "/x/x/x"], ["/x/x/x/x"])
        m.change_directory("/x/x")
        self.assertEqual(m.find("x"), ["/x/x/x", "/x/x/x/x"])  # nothing at or above here
        self.assertRaises(DirectoryNotEmptyError, m.delete, "x")
        m.delete("x", recursive=True)
        self.assertEqual(m.find("x"), [])
        m.create_file("x")  # the name comes back as the other kind
        self.assertRaises(NotADirectoryError, m.change_directory, "x/..")
        m.change_directory("/")
        self.assertEqual(m.find("x"), ["/x", "/x/x", "/x/x/x"])

    def test_two_managers_are_independent(self):
        first, second = self.make(), self.make()
        first.create_file("f")
        self.assertEqual(second.list_contents(), [])
        self.assertEqual(second.find("f"), [])

    def test_very_deep_tree(self):
        depth = 30000
        m = self.make()
        for _ in range(depth):
            m.create_directory("d")
            m.change_directory("d")
        m.create_file("leaf")
        self.assertEqual(m.working_directory(), "/d" * depth)
        m.change_directory("/")
        self.assertEqual(m.find("leaf"), ["/d" * depth + "/leaf"])
        m.change_directory("d/" * depth)
        self.assertEqual(m.list_contents(), ["leaf"])
        m.change_directory("../" * depth)
        self.assertEqual(m.working_directory(), "/")
        m.delete("d", recursive=True)
        self.assertEqual(m.list_contents(), [])
        self.assertEqual(m.find("leaf"), [])

    def test_random_calls_against_flat_model(self):
        rng = random.Random(12)
        names = ["a", "b", "ab", "a!", "b"]
        seen = set()
        for _ in range(150):
            m, model = self.make(), FlatModel()
            for _ in range(80):
                method = rng.choice(
                    ["create_file", "create_directory", "create_directory", "delete"]
                    + ["change_directory"] * 3
                )
                if method == "change_directory":
                    parts = [
                        rng.choice(names + ["..", ".", ""])
                        for _ in range(rng.randint(1, 3))
                    ]
                    args = [rng.choice(["", "", "/"]) + "/".join(parts)]
                else:
                    args = [rng.choice(names + ([".."] if rng.random() < 0.1 else []))]
                    if method == "delete":
                        args.append(rng.random() < 0.4)
                expected = outcome(getattr(model, method), *args)
                self.assertEqual(outcome(getattr(m, method), *args), expected)
                seen.add((method, expected[1] if expected[0] == "error" else "ok"))
                self.assertEqual(m.working_directory(), model.working_directory())
                self.assertEqual(m.list_contents(), model.list_contents())
                query = rng.choice(names)
                self.assertEqual(m.find(query), model.find(query))
                prefix = rng.choice(["", "a", "ab", "b", "c"])
                self.assertEqual(m.find_prefix(prefix), model.find_prefix(prefix))
        # The random calls must reach the interesting cases.
        for case in [
            ("delete", "ok"),
            ("delete", DirectoryNotEmptyError),
            ("delete", FileNotFoundError),
            ("create_file", FileExistsError),
            ("change_directory", NotADirectoryError),
            ("change_directory", FileNotFoundError),
        ]:
            self.assertIn(case, seen)


class FastSearchTests(DirectoryManagerTests):
    make = FastSearchDirectoryManager

    def test_many_searches_in_a_large_tree(self):
        m = self.make()
        for i in range(200):
            m.create_directory(f"d{i}")
            m.change_directory(f"d{i}")
            for j in range(100):
                m.create_file(f"f{i}_{j}")
            m.change_directory("..")
        for i in range(200):
            for j in range(100):
                self.assertEqual(m.find(f"f{i}_{j}"), [f"/d{i}/f{i}_{j}"])


if __name__ == "__main__":
    unittest.main()
