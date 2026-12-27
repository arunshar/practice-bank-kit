"""Tests for m050. Run with: practicebank test m050 --target solution"""

import posixpath
import random
import re
import time
import unittest

from solution import (
    MAX_LINKS_FOLLOWED,
    resolve_cd,
    resolve_cd_low_memory,
    resolve_cd_with_links,
    run_cd_commands,
    simplify_path,
    solve_two_lines,
)

SOURCE_EXAMPLE = ("/home/user/projects", "../../docs/./api", "/home/docs/api")

CASES = [
    SOURCE_EXAMPLE,
    # The other examples in question.md.
    ("/home/user", "/etc/ssh", "/etc/ssh"),
    ("/a", "../../../b", "/b"),
    ("/a/b", "../..", "/"),
    ("/a", "b//c///", "/a/b/c"),
    ("/a", ".../..b/c.", "/a/.../..b/c."),
    ("/a/b", ".", "/a/b"),
    # The root.
    ("/", "", "/"),
    ("/", ".", "/"),
    ("/", "..", "/"),
    ("/", "a", "/a"),
    ("/a", "/", "/"),
    ("/a", "/..", "/"),
    ("/a", "//", "/"),
    # An empty argument, and an untidy current directory.
    ("/a/b", "", "/a/b"),
    ("//a/./b/../c//", "", "/a/c"),
    ("/../a/", "b", "/a/b"),
    # The argument climbs out of cwd only partly, exactly, and too far.
    ("/a/b", "..", "/a"),
    ("/a/b", "../../c", "/c"),
    ("/a/b", "../../../c", "/c"),
    # A parent cancels the nearest name that is still present.
    ("/", "a/b/../../c", "/c"),
    ("/", "a/../b/../c", "/c"),
    ("/x", "../a/../../b", "/b"),
    # Absolute arguments with parents must not reach into cwd.
    ("/a/b", "/../c", "/c"),
    ("/a/b", "//c", "/c"),
    # Names that look special but are not.
    ("/", "..a", "/..a"),
    ("/", "a..", "/a.."),
    ("/", ".a", "/.a"),
    ("/", "a.", "/a."),
    ("/", "...", "/..."),
    ("/", "..../..", "/"),
    ("/", "-", "/-"),
    ("/", "~", "/~"),
    ("/", "A/a_1-2", "/A/a_1-2"),
]


def brute_force(cwd, path):
    """Rewrite the text one small step at a time until nothing changes."""
    text = path if path.startswith("/") else cwd + "/" + path
    text += "/"
    while True:
        new = text.replace("//", "/", 1)
        if new == text:
            new = text.replace("/./", "/", 1)
        if new == text and text.startswith("/../"):
            new = text[3:]
        if new == text:
            # Remove the first name that stands right before a parent step.
            new = re.sub(r"/(?!\.\./)[^/]+/\.\./", "/", text, count=1)
        if new == text:
            return text if text == "/" else text[:-1]
        text = new


def random_path(rng, longest):
    pieces = ["", ".", "..", "..", "a", "b", "...", "..a", "a."]
    return "/".join(rng.choice(pieces) for _ in range(rng.randint(0, longest)))


class BaseProblem(unittest.TestCase):
    def test_cases(self):
        for cwd, path, expected in CASES:
            with self.subTest(cwd=cwd, path=path):
                self.assertEqual(resolve_cd(cwd, path), expected)

    def test_brute_force_agrees_with_cases(self):
        for cwd, path, expected in CASES:
            with self.subTest(cwd=cwd, path=path):
                self.assertEqual(brute_force(cwd, path), expected)

    def test_only_ascii_dots_and_slashes_are_special(self):
        for name in ("\uff0e\uff0e", "\u2026", "\u2025", " ..", ".. ", "a\\..", "\u2215"):
            for resolve in (resolve_cd, resolve_cd_low_memory):
                with self.subTest(name=name, resolve=resolve.__name__):
                    self.assertEqual(resolve("/a", name), "/a/" + name)

    def test_parents_in_cwd_do_not_carry_over(self):
        # The extra ".." in cwd is lost at the root before path is read.
        for resolve in (resolve_cd, resolve_cd_low_memory):
            with self.subTest(resolve=resolve.__name__):
                self.assertEqual(resolve("/../..", "a/b/.."), "/a")
                self.assertEqual(resolve("/a/../../b", "../../c"), "/c")

    def test_cwd_must_be_absolute(self):
        for cwd in ("", "a", "./a", "../a", " /a"):
            for path in ("b", "/b", ""):
                with self.subTest(cwd=cwd, path=path):
                    with self.assertRaises(ValueError):
                        resolve_cd(cwd, path)

    def test_random_against_brute_force_and_library(self):
        rng = random.Random(50)
        for _ in range(8000):
            cwd = "/" + random_path(rng, 6)
            path = random_path(rng, 8)
            expected = brute_force(cwd, path)
            self.assertEqual(resolve_cd(cwd, path), expected, (cwd, path))
            self.assertEqual(
                resolve_cd_low_memory(cwd, path), expected, (cwd, path)
            )
            # normpath keeps a leading "//", so drop the extra slashes first.
            joined = path if path.startswith("/") else cwd + "/" + path
            library = posixpath.normpath("/" + joined.lstrip("/"))
            self.assertEqual(library, expected, (cwd, path))

    def test_full_size_inputs(self):
        deep = "/a" * 50_000
        inputs = [
            (deep, "b/" * 50_000, deep + "/b" * 50_000),
            (deep, "../" * 33_000, "/a" * 17_000),
            ("/", "a/" * 40_000 + "../" * 40_000, "/"),
            ("/", "/" * 199_999, "/"),
            ("/", "x" * 199_999, "/" + "x" * 199_999),
        ]
        started = time.perf_counter()
        for cwd, path, expected in inputs:
            # assertTrue avoids a very slow diff when a test fails.
            self.assertTrue(resolve_cd(cwd, path) == expected)
            self.assertTrue(resolve_cd_low_memory(cwd, path) == expected)
        self.assertLess(time.perf_counter() - started, 3.0)


class TwoLineInput(unittest.TestCase):
    def test_source_example(self):
        cwd, path, expected = SOURCE_EXAMPLE
        for text in (
            f"{cwd}\n{path}",
            f"{cwd}\n{path}\n",
            f"{cwd}\r\n{path}\r\n",
        ):
            with self.subTest(text=text):
                self.assertEqual(solve_two_lines(text), expected)

    def test_missing_or_empty_path(self):
        for text in ("/a/b", "/a/b\n", "/a/b\n\n"):
            with self.subTest(text=text):
                self.assertEqual(solve_two_lines(text), "/a/b")

    def test_later_lines_are_ignored(self):
        self.assertEqual(solve_two_lines("/a\nb\nc\n"), "/a/b")

    def test_empty_text(self):
        with self.assertRaises(ValueError):
            solve_two_lines("")


class OnePath(unittest.TestCase):
    def test_examples(self):
        for path, expected in [
            ("/a/./b/../c/", "/a/c"),
            ("/", "/"),
            ("/../", "/"),
            ("//a//", "/a"),
            ("/.../a", "/.../a"),
        ]:
            with self.subTest(path=path):
                self.assertEqual(simplify_path(path), expected)

    def test_must_be_absolute(self):
        for path in ("", "a/b", "."):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    simplify_path(path)


class RunOfCommands(unittest.TestCase):
    def run_all(self, *arguments):
        return run_cd_commands("/a", "/home/u", arguments)

    def test_example(self):
        self.assertEqual(self.run_all("~/x", "..", "-"), "/home/u/x")

    def test_no_commands_cleans_cwd(self):
        self.assertEqual(run_cd_commands("/a//b/..", "/h", []), "/a")

    def test_home(self):
        self.assertEqual(self.run_all("~"), "/home/u")
        self.assertEqual(self.run_all("~/"), "/home/u")
        self.assertEqual(self.run_all("~//x"), "/home/u/x")
        self.assertEqual(self.run_all("~/../v"), "/home/v")
        self.assertEqual(self.run_all("~/../../.."), "/")

    def test_tilde_inside_a_name_is_ordinary(self):
        self.assertEqual(self.run_all("~bob"), "/a/~bob")
        self.assertEqual(self.run_all("b/~"), "/a/b/~")

    def test_dash(self):
        self.assertEqual(self.run_all("b", "-"), "/a")
        self.assertEqual(self.run_all("b", "-", "-"), "/a/b")
        self.assertEqual(self.run_all("b", ".", "-"), "/a/b")
        self.assertEqual(self.run_all("./-"), "/a/-")
        self.assertEqual(self.run_all("-x"), "/a/-x")

    def test_dash_first_is_an_error(self):
        with self.assertRaises(ValueError):
            self.run_all("-")

    def test_bad_directories(self):
        with self.assertRaises(ValueError):
            run_cd_commands("a", "/h", [])
        with self.assertRaises(ValueError):
            run_cd_commands("/a", "h", [])

    def test_random_plain_arguments(self):
        rng = random.Random(51)
        for _ in range(500):
            arguments = [random_path(rng, 4) for _ in range(5)]
            expected = "/a"
            for argument in arguments:
                expected = brute_force(expected, argument)
            self.assertEqual(self.run_all(*arguments), expected, arguments)


class LowMemory(unittest.TestCase):
    def test_cases(self):
        for cwd, path, expected in CASES:
            with self.subTest(cwd=cwd, path=path):
                self.assertEqual(resolve_cd_low_memory(cwd, path), expected)

    def test_cwd_must_be_absolute(self):
        for cwd in ("", "a"):
            for path in ("b", "/b"):
                with self.subTest(cwd=cwd, path=path):
                    with self.assertRaises(ValueError):
                        resolve_cd_low_memory(cwd, path)


class Links(unittest.TestCase):
    def test_no_links_matches_the_base_problem(self):
        for cwd, path, expected in CASES:
            with self.subTest(cwd=cwd, path=path):
                self.assertEqual(resolve_cd_with_links(cwd, path, {}), expected)

    def test_parent_of_a_link(self):
        links = {"/a/link": "/x/y"}
        self.assertEqual(resolve_cd_with_links("/a", "link/..", links), "/x")
        self.assertEqual(resolve_cd("/a", "link/.."), "/a")

    def test_relative_target(self):
        links = {"/a/link": "../b/c"}
        self.assertEqual(resolve_cd_with_links("/a", "link/d", links), "/b/c/d")

    def test_link_in_cwd(self):
        links = {"/link": "/x/y"}
        self.assertEqual(resolve_cd_with_links("/link", "..", links), "/x")
        self.assertEqual(resolve_cd_with_links("/link", "/z", links), "/z")

    def test_link_to_link_and_to_root(self):
        links = {"/p": "q", "/q": "/r/s", "/top": "/"}
        self.assertEqual(resolve_cd_with_links("/", "p", links), "/r/s")
        self.assertEqual(resolve_cd_with_links("/", "top/p/..", links), "/r")

    def test_target_with_dots(self):
        links = {"/a/here": ".", "/a/up": "../../..", "/a/b": "c/../d"}
        self.assertEqual(resolve_cd_with_links("/a", "here/x", links), "/a/x")
        self.assertEqual(resolve_cd_with_links("/a", "up/x", links), "/x")
        self.assertEqual(resolve_cd_with_links("/a", "b/..", links), "/a")

    def test_only_whole_names_are_links(self):
        links = {"/a": "/x"}
        self.assertEqual(resolve_cd_with_links("/", "ab", links), "/ab")
        self.assertEqual(resolve_cd_with_links("/", "b/a", links), "/b/a")

    def test_limit_and_loops(self):
        def chain(count):
            links = {f"/n{i}": f"n{i + 1}" for i in range(count)}
            return resolve_cd_with_links("/", "n0", links)

        self.assertEqual(MAX_LINKS_FOLLOWED, 40)
        self.assertEqual(chain(40), "/n40")
        with self.assertRaises(ValueError):
            chain(41)
        with self.assertRaises(ValueError):
            resolve_cd_with_links("/", "p", {"/p": "/q", "/q": "/p"})
        with self.assertRaises(ValueError):
            resolve_cd_with_links("/", "p", {"/p": "p/x"})

    def test_bad_input(self):
        for links in (
            {"/": "/x"},
            {"a": "/x"},
            {"/a/": "/x"},
            {"/a/../b": "/x"},
            {"/a": ""},
        ):
            with self.subTest(links=links):
                with self.assertRaises(ValueError):
                    resolve_cd_with_links("/", "c", links)
        with self.assertRaises(ValueError):
            resolve_cd_with_links("a", "/b", {})


if __name__ == "__main__":
    unittest.main()
