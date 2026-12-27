import random
import time
import unittest

from solution import (
    AmbiguousPathError,
    DirectoryExistsError,
    DirectoryNotFoundError,
    FileSystem,
    FileSystemError,
    InvalidPathError,
)

EXAMPLE_TREE = ["/a", "/a/b", "/a/b/x", "/a/b/x/c", "/a/d", "/e", "/e/c", "/f", "/f/c"]


def build(paths, **settings):
    """Make a file system from absolute paths, parents first. End at the root."""
    fs = FileSystem(**settings)
    for path in paths:
        parent, name = path.rsplit("/", 1)
        fs.cd(parent or "/")
        fs.mkdir(name)
    fs.cd("/")
    return fs


def brute_matches(directories, start, path, min_levels):
    """Follow path over a plain set of name tuples, one full scan per step."""
    found = {() if path.startswith("/") else start}
    for part in path.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            found = {names[:-1] for names in found}
        elif part == "*":
            found = {
                d
                for d in directories
                for f in found
                if d[: len(f)] == f and len(d) - len(f) >= min_levels
            }
        else:
            found = {f + (part,) for f in found if f + (part,) in directories}
    ordered = sorted(found, key=lambda names: (len(names), names))
    return ["/" + "/".join(names) for names in ordered]


class BasicTest(unittest.TestCase):
    def test_new_file_system_is_at_root(self):
        self.assertEqual(FileSystem().pwd(), "/")

    def test_mkdir_does_not_move_and_returns_none(self):
        fs = FileSystem()
        self.assertIsNone(fs.mkdir("a"))
        self.assertEqual(fs.pwd(), "/")
        self.assertIsNone(fs.cd("a"))
        self.assertEqual(fs.pwd(), "/a")

    def test_mkdir_is_relative_to_current_directory(self):
        fs = FileSystem()
        fs.mkdir("a")
        fs.cd("a")
        fs.mkdir("a")
        fs.cd("a")
        self.assertEqual(fs.pwd(), "/a/a")

    def test_mkdir_existing_name(self):
        fs = build(["/a", "/a/b"])
        with self.assertRaises(DirectoryExistsError):
            fs.mkdir("a")
        fs.cd("a/b")  # The old directory and its child are still there.
        self.assertEqual(fs.pwd(), "/a/b")

    def test_mkdir_bad_names(self):
        fs = FileSystem()
        for name in ["", ".", "..", "a/b", "/", "/a", "*", "a*", None, 3]:
            with self.subTest(name=name), self.assertRaises(InvalidPathError):
                fs.mkdir(name)
        self.assertEqual(fs.matches("*"), [])

    def test_unusual_names_are_ordinary(self):
        fs = FileSystem()
        for name in ["...", "..a", " ", "A", "a", "caf\u00e9", "-1", "0"]:
            fs.mkdir(name)
            fs.cd(name)
            self.assertEqual(fs.pwd(), "/" + name)
            fs.cd("..")

    def test_bad_settings(self):
        for value in [-1, 2, None, "1", True, 1.0]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                FileSystem(star_min_levels=value)
        for value in ["", "last", None]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                FileSystem(on_many=value)

    def test_error_family(self):
        for error in [
            InvalidPathError,
            DirectoryExistsError,
            DirectoryNotFoundError,
            AmbiguousPathError,
        ]:
            self.assertTrue(issubclass(error, FileSystemError))


class ExampleTest(unittest.TestCase):
    def check(self, fs, start, path, expected):
        fs.cd(start)
        if isinstance(expected, str):
            fs.cd(path)
            self.assertEqual(fs.pwd(), expected)
        else:
            with self.assertRaises(expected):
                fs.cd(path)
            self.assertEqual(fs.pwd(), start)

    def test_question_table(self):
        cases = [
            ("/", "a/*/c", "/a/b/x/c"),
            ("/a/b", "../d", "/a/d"),
            ("/a/b", "/e/./c", "/e/c"),
            ("/a", "../../..", "/"),
            ("/a", "//e///c/", "/e/c"),
            ("/a", "nope", DirectoryNotFoundError),
            ("/a", "nope/..", DirectoryNotFoundError),
            ("/", "*/c", AmbiguousPathError),
            ("/", "e/*/..", "/e"),
            ("/", "e/*/c", DirectoryNotFoundError),
        ]
        fs = build(EXAMPLE_TREE)
        for start, path, expected in cases:
            with self.subTest(start=start, path=path):
                self.check(fs, start, path, expected)

    def test_variants_on_example_tree(self):
        zero = build(EXAMPLE_TREE, star_min_levels=0)
        self.check(zero, "/", "e/*/c", "/e/c")
        first = build(EXAMPLE_TREE, on_many="first")
        self.check(first, "/a", "/*/c", "/e/c")
        fs = build(EXAMPLE_TREE)
        fs.cd("/a")
        self.assertEqual(fs.matches("/*/c"), ["/e/c", "/f/c", "/a/b/x/c"])
        self.assertEqual(fs.matches("nope"), [])
        self.assertEqual(fs.pwd(), "/a")


class PathTest(unittest.TestCase):
    def test_root_forms(self):
        for path in ["/", "///", "/.", "/..", "/../..", "/./../."]:
            fs = build(["/a"])
            fs.cd("a")
            fs.cd(path)
            self.assertEqual(fs.pwd(), "/", path)

    def test_dot_stays(self):
        fs = build(["/a"])
        fs.cd("a")
        for path in [".", "./", "././/."]:
            fs.cd(path)
            self.assertEqual(fs.pwd(), "/a")

    def test_invalid_paths_leave_position(self):
        fs = build(["/a", "/a/log"])
        fs.cd("a")
        for path in ["", "lo*", "**", "/x/*y", "*/a*b", None, 5]:
            with self.subTest(path=path):
                with self.assertRaises(InvalidPathError):
                    fs.cd(path)
                with self.assertRaises(InvalidPathError):
                    fs.matches(path)
                self.assertEqual(fs.pwd(), "/a")

    def test_long_failure_leaves_position(self):
        fs = build(["/a", "/a/b"])
        fs.cd("a")
        with self.assertRaises(DirectoryNotFoundError):
            fs.cd("b/../../a/b/missing")
        self.assertEqual(fs.pwd(), "/a")

    def test_names_are_case_sensitive(self):
        with self.assertRaises(DirectoryNotFoundError):
            build(["/a"]).cd("A")


class WildcardTest(unittest.TestCase):
    def test_star_on_leaf(self):
        fs = build(["/a"])
        fs.cd("a")
        with self.assertRaises(DirectoryNotFoundError):
            fs.cd("*")
        self.assertEqual(fs.pwd(), "/a")
        zero = build(["/a"], star_min_levels=0)
        zero.cd("a/*")
        self.assertEqual(zero.pwd(), "/a")

    def test_star_with_single_descendant(self):
        fs = build(["/a"])
        fs.cd("*")
        self.assertEqual(fs.pwd(), "/a")

    def test_zero_levels_makes_plain_star_ambiguous(self):
        fs = build(["/a"], star_min_levels=0)
        self.assertEqual(fs.matches("*"), ["/", "/a"])
        with self.assertRaises(AmbiguousPathError):
            fs.cd("*")

    def test_two_stars_need_two_levels(self):
        fs = build(["/a", "/a/b", "/a/b/c", "/d"])
        self.assertEqual(fs.matches("*/*"), ["/a/b", "/a/b/c"])
        self.assertEqual(fs.matches("*/*/*"), ["/a/b/c"])
        self.assertEqual(fs.matches("*/*/*/*"), [])

    def test_wrong_branch_first_needs_all_candidates(self):
        # The nearest m has no t below it, so the search must go on.
        fs = build(["/m", "/z", "/z/m", "/z/m/t"])
        fs.cd("*/m/t")
        self.assertEqual(fs.pwd(), "/z/m/t")

    def test_same_directory_by_many_ways_is_one_match(self):
        fs = build(["/x", "/x/a", "/x/a/a", "/x/a/a/c"])
        fs.cd("*/*/c")  # The stars can be x and a/a, or x/a and a.
        self.assertEqual(fs.pwd(), "/x/a/a/c")
        fs = build(["/a", "/b"])
        fs.cd("*/..")  # Both children lead back to the root.
        self.assertEqual(fs.pwd(), "/")

    def test_star_then_parent_keeps_inner_matches(self):
        fs = build(["/a", "/a/b", "/a/b/c"])
        self.assertEqual(fs.matches("*/.."), ["/", "/a", "/a/b"])

    def test_star_does_not_leave_the_subtree(self):
        fs = build(["/a", "/a/b", "/c"])
        fs.cd("a")
        with self.assertRaises(DirectoryNotFoundError):
            fs.cd("*/c")

    def test_new_directory_is_seen_by_next_call(self):
        fs = build(["/a", "/a/c"])
        fs.cd("*/c")
        fs.cd("/")
        fs.mkdir("b")
        fs.cd("b")
        fs.mkdir("c")
        with self.assertRaises(AmbiguousPathError):
            fs.cd("/*/c")

    def test_first_prefers_fewer_levels_then_names_from_root(self):
        fs = build(["/a", "/a/a", "/a/a/t", "/z", "/z/t"], on_many="first")
        fs.cd("*/t")
        self.assertEqual(fs.pwd(), "/z/t")
        # The first differing name decides, not the last one.
        fs = build(["/b", "/b/k", "/b/k/a", "/a", "/a/k", "/a/k/z"], on_many="first")
        fs.cd("*/k/*")
        self.assertEqual(fs.pwd(), "/a/k/z")
        # Names are compared whole. "-" sorts before "/" as a character.
        fs = build(["/a-", "/a-/t", "/a", "/a/t"], on_many="first")
        fs.cd("*/t")
        self.assertEqual(fs.pwd(), "/a/t")

    def test_first_still_reports_no_match(self):
        fs = build(["/a"], on_many="first")
        with self.assertRaises(DirectoryNotFoundError):
            fs.cd("*/t")
        self.assertEqual(fs.pwd(), "/")


class RandomizedTest(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(42)
        outcomes = {"none": 0, "one": 0, "many": 0}
        for _ in range(500):
            min_levels = rng.choice([0, 1])
            on_many = rng.choice(["error", "first"])
            fs = FileSystem(star_min_levels=min_levels, on_many=on_many)
            directories = {()}
            for _ in range(rng.randint(0, 12)):
                parent = rng.choice(sorted(directories))
                name = rng.choice("abc")
                fs.cd("/" + "/".join(parent))
                if parent + (name,) in directories:
                    with self.assertRaises(DirectoryExistsError):
                        fs.mkdir(name)
                else:
                    fs.mkdir(name)
                    directories.add(parent + (name,))
            for _ in range(12):
                here = fs.pwd()
                start = tuple(part for part in here.split("/") if part)
                parts = rng.choices(
                    ["a", "b", "c", "*", "..", ".", ""],
                    weights=[4, 4, 4, 5, 2, 1, 1],
                    k=rng.randint(1, 5),
                )
                path = rng.choice(["", "/"]) + "/".join(parts)
                if path == "":
                    continue
                expected = brute_matches(directories, start, path, min_levels)
                self.assertEqual(fs.matches(path), expected, (here, path))
                self.assertEqual(fs.pwd(), here)
                if not expected:
                    outcomes["none"] += 1
                    with self.assertRaises(DirectoryNotFoundError):
                        fs.cd(path)
                    self.assertEqual(fs.pwd(), here)
                elif len(expected) > 1 and on_many == "error":
                    outcomes["many"] += 1
                    with self.assertRaises(AmbiguousPathError):
                        fs.cd(path)
                    self.assertEqual(fs.pwd(), here)
                else:
                    outcomes["one"] += 1
                    fs.cd(path)
                    self.assertEqual(fs.pwd(), expected[0])
        self.assertGreater(min(outcomes.values()), 100)


class ScaleTest(unittest.TestCase):
    def test_very_deep_tree(self):
        depth = 20000
        fs = FileSystem()
        for _ in range(depth):
            fs.mkdir("d")
            fs.cd("d")
        fs.mkdir("end")
        fs.cd("/*/end")
        self.assertEqual(fs.pwd(), "/d" * depth + "/end")

    def test_many_stars_on_a_chain(self):
        # Trying every split separately would take far too long here.
        fs = FileSystem()
        for _ in range(60):
            fs.mkdir("a")
            fs.cd("a")
        started = time.perf_counter()
        with self.assertRaises(DirectoryNotFoundError):
            fs.cd("/" + "*/a/" * 20 + "b")
        fs.cd("/" + "*/a/" * 30)
        self.assertEqual(fs.pwd(), "/a" * 60)
        self.assertLess(time.perf_counter() - started, 2.0)


class AdversarialTest(unittest.TestCase):
    def test_nested_candidates_before_a_star(self):
        # After the first star, /a and /a/b are both candidates. The second
        # star must still return /a/b because it lies below /a.
        fs = build(["/a", "/a/b", "/a/b/c"])
        self.assertEqual(fs.matches("*/."), ["/a", "/a/b", "/a/b/c"])
        self.assertEqual(fs.matches("*/../*"), ["/a", "/a/b", "/a/b/c"])

    def test_first_when_one_match_contains_another(self):
        fs = build(["/b", "/b/a", "/b/a/a"], on_many="first", star_min_levels=0)
        fs.cd("*/a")
        self.assertEqual(fs.pwd(), "/b/a")
        fs.cd("*")
        self.assertEqual(fs.pwd(), "/b/a")
        fs.cd("/*")
        self.assertEqual(fs.pwd(), "/")

    def test_parent_of_root_after_a_star(self):
        fs = build(["/a", "/a/b"])
        self.assertEqual(fs.matches("*/../.."), ["/"])
        fs.cd("a/b")
        fs.cd("/*/../..")
        self.assertEqual(fs.pwd(), "/")

    def test_first_is_quick_with_many_matches(self):
        paths = [f"/d{i:04d}" for i in range(3000)]
        paths += [path + "/t" for path in paths]
        random.Random(9).shuffle(paths)
        paths.sort(key=lambda path: path.count("/"))
        fs = build(paths, on_many="first")
        fs.cd("*/t")
        self.assertEqual(fs.pwd(), "/d0000/t")


if __name__ == "__main__":
    unittest.main()
