"""Tests for o039. Run with: practicebank test o039 --target solution"""

import random
import re
import time
import unittest

from solution import (
    MAX_LINKS_FOLLOWED,
    cd,
    cd_any_chain,
    cd_low_memory,
    cd_text_first,
    run_cd_commands,
)

HOME = "/home/u"

# (cwd, destination, expected). None of these cases has links.
CASES = [
    # The examples in question.md.
    ("/a/b", "c", "/a/b/c"),
    ("/a/b", "../c/./d", "/a/c/d"),
    ("/a", "b//c///", "/a/b/c"),
    ("/a", "../../../b", "/b"),
    ("/a/b", "../..", "/"),
    ("/a", ".../..b/c.", "/a/.../..b/c."),
    ("/a/b", "/etc//ssh/../x/", "/etc/x"),
    ("/a", "~", "/home/u"),
    ("/a", "~/docs/..", "/home/u"),
    ("/a", "~bob", "/a/~bob"),
    ("/a", "b/~", "/a/b/~"),
    ("/a/b", "", "/a/b"),
    # The root.
    ("/", "", "/"),
    ("/", ".", "/"),
    ("/", "..", "/"),
    ("/", "a", "/a"),
    ("/a", "/", "/"),
    ("/a", "/..", "/"),
    ("/a", "//", "/"),
    # An untidy current directory.
    ("//a/./b/../c//", "", "/a/c"),
    ("/../a/", "b", "/a/b"),
    # The destination climbs out of cwd partly, exactly, and too far.
    ("/a/b", "..", "/a"),
    ("/a/b", "../../c", "/c"),
    ("/a/b", "../../../c", "/c"),
    # A parent step cancels the nearest name that is still present.
    ("/", "a/b/../../c", "/c"),
    ("/", "a/../b/../c", "/c"),
    ("/x", "../a/../../b", "/b"),
    # Absolute destinations with parents must not reach into cwd.
    ("/a/b", "/../c", "/c"),
    ("/a/b", "//c", "/c"),
    # Home.
    ("/a", "~/", "/home/u"),
    ("/a", "~//x", "/home/u/x"),
    ("/a", "~/../v", "/home/v"),
    ("/a", "~/../../..", "/"),
    ("/a", "~/~", "/home/u/~"),
    ("/a", "./~", "/a/~"),
    ("/a", "/~/b", "/~/b"),
    ("/a", "~~/b", "/a/~~/b"),
    ("/a", " ~", "/a/ ~"),
    # Names that look special but are not.
    ("/", "..a", "/..a"),
    ("/", "a..", "/a.."),
    ("/", ".a", "/.a"),
    ("/", "a.", "/a."),
    ("/", "..../..", "/"),
    ("/", "-", "/-"),
    ("/", "A/a_1-2", "/A/a_1-2"),
]

ALL_WITHOUT_LINKS = (cd, cd_low_memory, cd_text_first, cd_any_chain)
ALL_WITH_LINKS = (cd, cd_text_first, cd_any_chain)


def starting_text(cwd, destination, home):
    if destination == "~" or destination.startswith("~/"):
        return home + destination[1:]
    if destination.startswith("/"):
        return destination
    return cwd + "/" + destination


def rewrite_until_stable(cwd, destination, home):
    """Rewrite the text one small step at a time until nothing changes."""
    text = starting_text(cwd, destination, home) + "/"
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


def slow_real_path(text, links, limit=None):
    """Find the real path from the last component back, by plain recursion.

    Return None for a loop, or when more than limit links are followed.
    """
    followed = 0

    def visit(parts):
        nonlocal followed
        if not parts:
            return []
        base, last = visit(parts[:-1]), parts[-1]
        if last in ("", "."):
            return base
        if last == "..":
            return base[:-1]
        target = links.get("/" + "/".join(base + [last]))
        if target is None:
            return base + [last]
        followed += 1
        if limit is not None and followed > limit:
            raise OverflowError
        start = [] if target.startswith("/") else base
        return visit(start + target.split("/"))

    try:
        return "/" + "/".join(visit(text.split("/")))
    except (OverflowError, RecursionError):
        return None


def slow_text_first(text, links):
    """Clean, then try every link from the longest location to the shortest."""
    followed = 0
    while True:
        path = slow_real_path(text, {})
        for location in sorted(links, key=len, reverse=True):
            if (path + "/").startswith(location + "/"):
                break
        else:
            return path
        followed += 1
        if followed > 40:
            return None
        target = links[location]
        if not target.startswith("/"):
            target = location + "/../" + target
        text = target + path[len(location):]


def random_path(rng, longest, pieces=("", ".", "..", "..", "a", "b", "...", "..a", "~")):
    return "/".join(rng.choice(pieces) for _ in range(rng.randint(0, longest)))


def result_or_none(function, *arguments):
    try:
        return function(*arguments)
    except ValueError:
        return None


class WithoutLinks(unittest.TestCase):
    def test_cases(self):
        for function in ALL_WITHOUT_LINKS:
            for cwd, destination, expected in CASES:
                with self.subTest(f=function.__name__, cwd=cwd, d=destination):
                    self.assertEqual(function(cwd, destination, HOME), expected)

    def test_home_is_optional_when_unused(self):
        for function in ALL_WITHOUT_LINKS:
            with self.subTest(f=function.__name__):
                self.assertEqual(function("/a", "../b"), "/b")
                self.assertEqual(function("/a", "~bob"), "/a/~bob")

    def test_untidy_home(self):
        for function in ALL_WITHOUT_LINKS:
            with self.subTest(f=function.__name__):
                self.assertEqual(function("/a", "~/x", "//h/./y/../"), "/h/x")
                self.assertEqual(function("/a", "~/x", "/"), "/x")

    def test_parents_before_the_destination_do_not_carry_over(self):
        for function in ALL_WITHOUT_LINKS:
            with self.subTest(f=function.__name__):
                self.assertEqual(function("/../..", "a/b/.."), "/a")
                self.assertEqual(function("/a/../../b", "../../c"), "/c")

    def test_only_ascii_characters_are_special(self):
        for name in ("\uff0e\uff0e", "\u2026", " ..", ".. ", "a\\..", "\u2215", "\uff5e"):
            for function in ALL_WITHOUT_LINKS:
                with self.subTest(name=name, f=function.__name__):
                    self.assertEqual(function("/a", name, HOME), "/a/" + name)

    def test_bad_directories(self):
        for function in ALL_WITHOUT_LINKS:
            for bad in ("", "a", "./a", "../a", " /a", "~"):
                for destination in ("b", "/b", "", "~"):
                    with self.subTest(f=function.__name__, bad=bad, d=destination):
                        with self.assertRaises(ValueError):
                            function(bad, destination, HOME)
                        with self.assertRaises(ValueError):
                            function("/a", destination, bad)

    def test_tilde_without_home(self):
        for function in ALL_WITHOUT_LINKS:
            for destination in ("~", "~/", "~/x"):
                with self.subTest(f=function.__name__, d=destination):
                    with self.assertRaises(ValueError):
                        function("/a", destination)

    def test_random(self):
        rng = random.Random(39)
        for _ in range(5000):
            cwd = "/" + random_path(rng, 6)
            home = "/" + random_path(rng, 4)
            destination = random_path(rng, 8)
            expected = rewrite_until_stable(cwd, destination, home)
            for function in ALL_WITHOUT_LINKS:
                self.assertEqual(
                    function(cwd, destination, home),
                    expected,
                    (function.__name__, cwd, destination, home),
                )

    def test_large_inputs(self):
        deep = "/a" * 50_000
        inputs = [
            (deep, "b/" * 50_000, deep + "/b" * 50_000),
            (deep, "../" * 33_000, "/a" * 17_000),
            ("/", "a/" * 40_000 + "../" * 40_000, "/"),
            ("/", "/" * 199_999, "/"),
            ("/", "x" * 199_999, "/" + "x" * 199_999),
        ]
        started = time.perf_counter()
        for cwd, destination, expected in inputs:
            # assertTrue avoids a very slow diff when a test fails.
            self.assertTrue(cd(cwd, destination) == expected)
            self.assertTrue(cd_low_memory(cwd, destination) == expected)
        self.assertLess(time.perf_counter() - started, 3.0)


class WithLinks(unittest.TestCase):
    def check(self, cwd, destination, links, expected, functions=ALL_WITH_LINKS):
        for function in functions:
            with self.subTest(f=function.__name__, cwd=cwd, d=destination):
                self.assertEqual(function(cwd, destination, HOME, links), expected)

    def test_question_examples(self):
        links = {"/a/link": "/x/y", "/a/rel": "../b/c", "/x/y/deep": "/z"}
        self.check("/a", "link/d", links, "/x/y/d")
        self.check("/a", "rel/d", links, "/b/c/d")
        self.check("/a", "link/deep/e", links, "/z/e")
        self.check("/a", "link/..", links, "/x", (cd, cd_any_chain))
        self.check("/a", "link/..", links, "/a", (cd_text_first,))
        for function in ALL_WITH_LINKS:
            with self.assertRaises(ValueError):
                function("/", "p", HOME, {"/p": "/q", "/q": "/p"})

    def test_nested_locations_show_the_order(self):
        links = {"/a": "/x", "/a/b": "/y"}
        self.check("/", "a/b/c", links, "/x/b/c", (cd, cd_any_chain))
        self.check("/", "a/b/c", links, "/y/c", (cd_text_first,))

    def test_link_in_cwd_and_in_home(self):
        links = {"/link": "/x/y", "/home": "/users"}
        self.check("/link", "", links, "/x/y")
        self.check("/link", "..", links, "/x", (cd, cd_any_chain))
        self.check("/link", "/z", links, "/z")
        self.check("/a", "~/d", links, "/users/u/d")

    def test_link_to_link_and_to_root(self):
        links = {"/p": "q", "/q": "/r/s", "/top": "/"}
        self.check("/", "p", links, "/r/s")
        self.check("/", "top/p", links, "/r/s")
        self.check("/", "top", links, "/")

    def test_target_with_dots(self):
        links = {"/a/here": ".", "/a/up": "../../..", "/a/b": "c/../d"}
        self.check("/a", "here/x", links, "/a/x")
        self.check("/a", "up/x", links, "/x")
        self.check("/a", "b/e", links, "/a/d/e")

    def test_tilde_in_a_target_is_an_ordinary_name(self):
        self.check("/a", "b", {"/a/b": "~/c"}, "/a/~/c")

    def test_only_whole_names_are_links(self):
        links = {"/a": "/x"}
        self.check("/", "ab", links, "/ab")
        self.check("/", "b/a", links, "/b/a")

    def test_repeated_link_is_not_a_loop(self):
        links = {"/a": "/b", "/b/back": "/"}
        self.check("/", "a/back/a/back/a", links, "/b")

    def test_loops(self):
        for links in (
            {"/p": "/p"},
            {"/p": "p/x"},
            {"/p": "/q", "/q": "/r", "/r": "/p"},
        ):
            for function in ALL_WITH_LINKS:
                with self.subTest(f=function.__name__, links=links):
                    with self.assertRaises(ValueError):
                        function("/", "p", HOME, links)
                    # A loop that is not on the way does no harm.
                    self.assertEqual(function("/", "z", HOME, links), "/z")

    def test_link_limit(self):
        def chain(count):
            return {f"/n{i}": f"n{i + 1}" for i in range(count)}

        self.assertEqual(MAX_LINKS_FOLLOWED, 40)
        self.check("/", "n0", chain(40), "/n40")
        for function in (cd, cd_text_first):
            with self.assertRaises(ValueError):
                function("/", "n0", HOME, chain(41))
        self.assertEqual(cd_any_chain("/", "n0", None, chain(5000)), "/n5000")

    def test_limit_counts_every_visit_of_the_same_link(self):
        # Each round follows two links, partly from cwd and partly from destination.
        links = {"/a": "/b", "/b/back": "/"}
        half = "a/back/" * 10
        self.check("/" + half, half, links, "/")
        for function in (cd, cd_text_first):
            with self.assertRaises(ValueError):
                function("/" + half, half + "a", HOME, links)
        self.assertEqual(cd_any_chain("/" + half, half + "a", HOME, links), "/b")

    def test_absolute_destination_ignores_a_loop_in_cwd(self):
        links = {"/p": "/p"}
        self.check("/p", "/z", links, "/z")
        for function in ALL_WITH_LINKS:
            with self.assertRaises(ValueError):
                function("/p", "z", HOME, links)

    def test_any_chain_with_doubling_links(self):
        # Reading every target again on each visit takes about 2**24 steps.
        links = {f"/n{i}": f"n{i + 1}/../n{i + 1}" for i in range(24)}
        started = time.perf_counter()
        self.assertEqual(cd_any_chain("/", "n0", None, links), "/n24")
        self.assertLess(time.perf_counter() - started, 2.0)

    def test_bad_links(self):
        for links in (
            {"/": "/x"},
            {"": "/x"},
            {"a": "/x"},
            {"/a/": "/x"},
            {"/a/../b": "/x"},
            {"/a": ""},
        ):
            for function in ALL_WITH_LINKS:
                with self.subTest(f=function.__name__, links=links):
                    with self.assertRaises(ValueError):
                        function("/", "c", HOME, links)

    def test_random(self):
        rng = random.Random(40)
        names = ("a", "b", "c")
        pieces = ("", ".", "..", "a", "b", "c", "a", "b", "c")
        solved = loops = 0
        for _ in range(4000):
            links = {}
            for _ in range(rng.randint(1, 4)):
                parts = [rng.choice(names) for _ in range(rng.randint(1, 2))]
                target = random_path(rng, 3, pieces)
                if rng.random() < 0.4:
                    target = "/" + target
                links["/" + "/".join(parts)] = target or "."
            cwd = "/" + random_path(rng, 3, pieces)
            home = "/" + random_path(rng, 2, pieces)
            destination = random_path(rng, 5, pieces)
            if rng.random() < 0.2:
                destination = "~/" + destination
            text = starting_text(cwd, destination, home)
            where = (cwd, destination, home, links)

            limited = slow_real_path(text, links, limit=40)
            self.assertEqual(result_or_none(cd, *where), limited, where)
            exact = slow_real_path(text, links)
            self.assertEqual(result_or_none(cd_any_chain, *where), exact, where)
            self.assertEqual(
                result_or_none(cd_text_first, *where),
                slow_text_first(text, links),
                where,
            )
            solved += exact is not None
            loops += exact is None
        # The random data must reach both outcomes.
        self.assertGreater(solved, 500)
        self.assertGreater(loops, 300)


class RunOfCommands(unittest.TestCase):
    def run_all(self, *arguments):
        return run_cd_commands("/a", HOME, arguments)

    def test_example(self):
        self.assertEqual(self.run_all("~/x", "..", "-"), "/home/u/x")

    def test_no_commands_cleans_cwd(self):
        self.assertEqual(run_cd_commands("/a//b/..", "/h", []), "/a")

    def test_dash(self):
        self.assertEqual(self.run_all("b", "-"), "/a")
        self.assertEqual(self.run_all("b", "-", "-"), "/a/b")
        self.assertEqual(self.run_all("b", ".", "-"), "/a/b")
        self.assertEqual(self.run_all("./-"), "/a/-")
        self.assertEqual(self.run_all("-x"), "/a/-x")

    def test_dash_first_is_an_error(self):
        with self.assertRaises(ValueError):
            self.run_all("-")

    def test_links(self):
        links = {"/a/link": "/x/y"}
        run = lambda *arguments: run_cd_commands("/a", HOME, arguments, links)
        self.assertEqual(run("link", ".."), "/x")
        self.assertEqual(run("link", "-"), "/a")

    def test_bad_directories(self):
        with self.assertRaises(ValueError):
            run_cd_commands("a", "/h", [])
        with self.assertRaises(ValueError):
            run_cd_commands("/a", "h", [])

    def test_random_plain_arguments(self):
        rng = random.Random(41)
        for _ in range(400):
            arguments = [random_path(rng, 4) for _ in range(5)]
            expected = "/a"
            for argument in arguments:
                expected = rewrite_until_stable(expected, argument, HOME)
            self.assertEqual(self.run_all(*arguments), expected, arguments)


if __name__ == "__main__":
    unittest.main()
