"""Tests for u044."""

import random
import unittest

from solution import DirectoryTree, NameLookup, find_file_paths, solve_text

SOURCE_PATHS = ["/a", "/a/b", "/a/c/file1.txt", "/a/c/d", "/e", "/e/c", "/e/f/file2.txt"]


def parts_of(path):
    return tuple(part for part in path.split("/") if part)


def brute_find(paths, target):
    """List every prefix of every path, and keep those that end with target."""
    found = set()
    for path in paths:
        parts = parts_of(path)
        for end in range(1, len(parts) + 1):
            if parts[end - 1] == target:
                found.add("/" + "/".join(parts[:end]))
    return sorted(found)


def brute_outline(paths):
    listed = {parts_of(path) for path in paths}
    lines = []
    for parts in sorted(listed):
        level = sum(parts[:end] in listed for end in range(len(parts)))
        lines.append("  " * level + "/" + "/".join(parts))
    return lines


def tree_of(paths):
    tree = DirectoryTree()
    for path in paths:
        tree.add_path(path)
    return tree


def lookup_of(paths):
    lookup = NameLookup()
    for path in paths:
        lookup.add_path(path)
    return lookup


def random_path(rng, names):
    parts = [rng.choice(names) for _ in range(rng.randint(0, 5))]
    path = "/" * rng.randint(1, 2) + "".join(p + "/" * rng.randint(1, 3) for p in parts)
    if parts and rng.random() < 0.7:
        path = path.rstrip("/")
    return path


class FindTests(unittest.TestCase):
    def check(self, paths, target, expected):
        self.assertEqual(find_file_paths(paths, target), expected)
        self.assertEqual(tree_of(paths).find(target), expected)
        self.assertEqual(lookup_of(paths).find(target), expected)

    def test_source_example(self):
        self.check(SOURCE_PATHS, "file1.txt", ["/a/c/file1.txt"])

    def test_name_under_several_parents_with_extra_slashes(self):
        self.check(["/z/log.txt", "/a//b/log.txt/", "/log.txt"], "log.txt",
                   ["/a/b/log.txt", "/log.txt", "/z/log.txt"])

    def test_order_compares_whole_strings(self):
        self.check(["/a/x", "/a-b/x"], "x", ["/a-b/x", "/a/x"])
        self.check(["/d/x/x", "/d/x-b/x"], "x", ["/d/x", "/d/x-b/x", "/d/x/x"])

    def test_match_is_exact(self):
        paths = ["/a/file1.txt", "/a/File", "/a/myfile", "/a/file "]
        self.check(paths, "file", [])
        self.check(paths, "file ", ["/a/file "])

    def test_no_paths(self):
        self.check([], "a", [])

    def test_child_before_parent(self):
        self.check(["/a/b/f", "/a/b", "/a"], "f", ["/a/b/f"])
        self.check(["/a/b/f", "/a/b", "/a"], "b", ["/a/b"])

    def test_created_directory_matches(self):
        self.check(SOURCE_PATHS, "c", ["/a/c", "/e/c"])

    def test_nested_matches(self):
        self.check(["/x/x/x"], "x", ["/x", "/x/x", "/x/x/x"])

    def test_repeated_path_changes_nothing(self):
        self.check(["/a/f", "/a/f/", "//a//f"], "f", ["/a/f"])

    def test_root_adds_no_match(self):
        self.check(["/", "///", "/a"], "a", ["/a"])

    def test_dots_are_ordinary_names(self):
        self.check(["/a/../f", "/a/./f"], "f", ["/a/../f", "/a/./f"])

    def test_non_ascii_name(self):
        self.check(["/b/é", "/é"], "é", ["/b/é", "/é"])

    def test_bad_path(self):
        for path in ("", "a", "a/b", " /a"):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    find_file_paths([path], "a")
                with self.assertRaises(ValueError):
                    DirectoryTree().add_path(path)
                with self.assertRaises(ValueError):
                    NameLookup().add_path(path)

    def test_bad_target(self):
        for target in ("", "/", "a/b", "/a"):
            with self.subTest(target=target):
                with self.assertRaises(ValueError):
                    find_file_paths(["/a/b"], target)
                with self.assertRaises(ValueError):
                    DirectoryTree().find(target)
                with self.assertRaises(ValueError):
                    NameLookup().find(target)

    def test_lookups_between_additions(self):
        for structure in (DirectoryTree(), NameLookup()):
            self.assertEqual(structure.find("f"), [])
            structure.add_path("/b/f")
            self.assertEqual(structure.find("f"), ["/b/f"])
            structure.add_path("/a/f/g")
            self.assertEqual(structure.find("f"), ["/a/f", "/b/f"])
            self.assertEqual(structure.find("f"), ["/a/f", "/b/f"])

    def test_random_against_brute_force(self):
        rng = random.Random(44)
        names = ["a", "b", "a-b", "a b", "f.txt", ".", "é"]
        for _ in range(1500):
            pool = names[:rng.randint(1, len(names))]
            paths = [random_path(rng, pool) for _ in range(rng.randint(0, 9))]
            target = rng.choice(names)
            with self.subTest(paths=paths, target=target):
                self.check(paths, target, brute_find(paths, target))


class OutlineTests(unittest.TestCase):
    def test_source_list(self):
        self.assertEqual(tree_of(SOURCE_PATHS).outline(), [
            "/a",
            "  /a/b",
            "  /a/c/d",
            "  /a/c/file1.txt",
            "/e",
            "  /e/c",
            "  /e/f/file2.txt",
        ])

    def test_empty_and_root(self):
        self.assertEqual(DirectoryTree().outline(), [])
        self.assertEqual(tree_of(["/a/b", "/"]).outline(), ["/", "  /a/b"])

    def test_parent_stays_with_its_children(self):
        self.assertEqual(tree_of(["/a/x", "/a-b", "/a"]).outline(), ["/a", "  /a/x", "/a-b"])

    def test_random_against_brute_force(self):
        rng = random.Random(4400)
        for _ in range(1000):
            paths = [random_path(rng, ["a", "b", "a-b", "c"]) for _ in range(rng.randint(0, 9))]
            with self.subTest(paths=paths):
                self.assertEqual(tree_of(paths).outline(), brute_outline(paths))


class TextTests(unittest.TestCase):
    def test_source_example(self):
        text = "7\n" + "\n".join(SOURCE_PATHS) + "\nfile1.txt\n"
        self.assertEqual(solve_text(text), "/a/c/file1.txt")
        self.assertEqual(solve_text(text.replace("\n", "\r\n")), "/a/c/file1.txt")

    def test_several_matches_and_none(self):
        self.assertEqual(solve_text("2\n/b/f\n/a/f\nf"), "/a/f\n/b/f")
        self.assertEqual(solve_text("1\n/a\nf\n"), "")

    def test_names_keep_unusual_characters(self):
        self.assertEqual(solve_text("1\n/a/ f \n f \n"), "/a/ f ")
        self.assertEqual(solve_text("1\n/a/f\u2028g\nf\u2028g\n"), "/a/f\u2028g")

    def test_bad_text(self):
        for text in ("", "\n", "x\n/a\na", "0\na", "-1\n/a\na", "\u0661\n/a\na", "\u00b2\n/a\na",
                     "2\n/a\na", "1\n/a\n/b\nb", "1\n/a", "1\n/a\na\nb", "1\n/a\n\n", "1\na\na"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve_text(text)


class SizeTests(unittest.TestCase):
    def test_one_very_deep_path(self):
        path = "/d" * 499_999 + "/f"
        self.assertEqual(find_file_paths([path], "f"), [path])
        self.assertEqual(lookup_of([path]).find("f"), [path])
        self.assertEqual(tree_of([path]).outline(), [path])

    def test_many_paths(self):
        paths = [f"/d{i % 500}/f{i}" for i in range(200_000)]
        self.assertEqual(find_file_paths(paths, "f123456"), ["/d456/f123456"])

    def test_many_lookups(self):
        lookup = lookup_of([f"/d{i % 100}/f{i}" for i in range(50_000)])
        for i in range(50_000):
            self.assertEqual(lookup.find(f"f{i}"), [f"/d{i % 100}/f{i}"])


class AdversarialTests(unittest.TestCase):
    def test_characters_below_the_slash(self):
        # Space, "!" and "." all sort before "/", so tree order is not enough.
        paths = ["/a/t", "/a !/t", "/a!/t", "/a./t", "/a0/t"]
        expected = ["/a !/t", "/a!/t", "/a./t", "/a/t", "/a0/t"]
        self.assertEqual(find_file_paths(paths, "t"), expected)
        self.assertEqual(lookup_of(paths).find("t"), expected)
        self.assertEqual(
            tree_of(paths).outline(), ["/a/t", "/a !/t", "/a!/t", "/a./t", "/a0/t"])

    def test_dot_and_digit_targets(self):
        self.assertEqual(find_file_paths(["/./..", "/a/."], "."), ["/.", "/a/."])
        self.assertEqual(find_file_paths(["/0/1", "/1/0"], "0"), ["/0", "/1/0"])

    def test_created_directory_is_listed_later(self):
        tree = tree_of(["/a/b/c"])
        self.assertEqual(tree.outline(), ["/a/b/c"])
        tree.add_path("/a/b/")
        tree.add_path("/")
        self.assertEqual(tree.outline(), ["/", "  /a/b", "    /a/b/c"])

    def test_same_name_all_the_way_down(self):
        depth = 1500
        expected = ["/x" * i for i in range(1, depth + 1)]
        self.assertEqual(find_file_paths(["/x" * depth], "x"), expected)
        self.assertEqual(lookup_of(["/x" * depth]).find("x"), expected)


if __name__ == "__main__":
    unittest.main()
