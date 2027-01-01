"""Tests for o039. Run with: practicebank test o039 --target solution"""

import random
import re
import time
import unittest

from solution import (
    MAX_LINKS_FOLLOWED,
    cd,
    cd_each_link_once,
    cd_hop_limit,
    cd_low_memory,
    cd_text_first,
    run_cd_commands,
)

HOME = "/home/u"

# The examples of part 1 in the source: (current_dir, destination, expected).
SOURCE_PART_1 = [
    ("/usr/local", "bin", "/usr/local/bin"),
    ("/usr/local", "../bin", "/usr/bin"),
    ("/usr/local", "../A/B/", "/usr/A/B"),
    ("/usr/local", "./A/", "/usr/local/A"),
    ("/usr/local", "../A/B/../", "/usr/A"),
    ("/usr/local", "../../..", "/"),
    ("/", "..", "/"),
    ("/a/b/c", "../../x/./y//", "/a/x/y"),
]

# The examples of part 2 in the source. The home directory is /home/alice.
SOURCE_PART_2 = [
    ("/usr/local", "/etc/nginx", "/etc/nginx"),
    ("/usr/local", "~", "/home/alice"),
    ("/usr/local", "~/projects", "/home/alice/projects"),
    ("/tmp", "../docs", "/docs"),
]

# (current_dir, destination, expected). None of these cases has links.
CASES = [
    # The bank's own examples in question.md.
    ("/a/b", "c", "/a/b/c"),
    ("/a/b", "../c/./d", "/a/c/d"),
    ("/a", "b//c///", "/a/b/c"),
    ("/a", "../../../b", "/b"),
    ("/a/b", "../..", "/"),
    ("/a", ".../..b/c.", "/a/.../..b/c."),
    ("/a/b", "/etc//ssh/../x/", "/etc/x"),
    ("/a", "~", "/home/u"),
    ("/a", "~/docs/..", "/home/u"),
    ("/a", "./~bob", "/a/~bob"),
    ("/a", "b/~", "/a/b/~"),
    ("/a", "b/~bob", "/a/b/~bob"),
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
    # The destination climbs out of current_dir partly, exactly, and too far.
    ("/a/b", "..", "/a"),
    ("/a/b", "../../c", "/c"),
    ("/a/b", "../../../c", "/c"),
    # A parent step cancels the nearest name that is still present.
    ("/", "a/b/../../c", "/c"),
    ("/", "a/../b/../c", "/c"),
    ("/x", "../a/../../b", "/b"),
    # Absolute destinations with parents must not reach into current_dir.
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
    ("/a", "./~~/b", "/a/~~/b"),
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

ALL_WITHOUT_LINKS = (cd, cd_low_memory, cd_text_first, cd_each_link_once, cd_hop_limit)
# These three differ only in when they give up.
REAL_PATH = (cd, cd_each_link_once, cd_hop_limit)
ALL_WITH_LINKS = REAL_PATH + (cd_text_first,)


def starting_text(current_dir, destination, home):
    if destination == "~" or destination.startswith("~/"):
        return home + destination[1:]
    if destination.startswith("/"):
        return destination
    return current_dir + "/" + destination


def rewrite_until_stable(current_dir, destination, home):
    """Rewrite the text one small step at a time until nothing changes."""
    text = starting_text(current_dir, destination, home) + "/"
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


def slow_real_path(text, links, limit=None, once=False):
    """Find the real path from the last component back, by plain recursion.

    Return None for a loop, or when more than limit links are followed. With
    once=True, also return None when a link is met a second time.
    """
    followed = 0
    met = set()

    def visit(parts):
        nonlocal followed
        if not parts:
            return []
        base, last = visit(parts[:-1]), parts[-1]
        if last in ("", "."):
            return base
        if last == "..":
            return base[:-1]
        location = "/" + "/".join(base + [last])
        target = links.get(location)
        if target is None:
            return base + [last]
        followed += 1
        if (limit is not None and followed > limit) or (once and location in met):
            raise OverflowError
        met.add(location)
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
    def test_source_part_1(self):
        for function in ALL_WITHOUT_LINKS:
            for current_dir, destination, expected in SOURCE_PART_1:
                with self.subTest(f=function.__name__, c=current_dir, d=destination):
                    # Part 1 passes two arguments only.
                    self.assertEqual(function(current_dir, destination), expected)

    def test_source_part_2(self):
        for function in ALL_WITHOUT_LINKS:
            for current_dir, destination, expected in SOURCE_PART_2:
                with self.subTest(f=function.__name__, c=current_dir, d=destination):
                    self.assertEqual(
                        function(current_dir, destination, "/home/alice"), expected
                    )

    def test_parameter_names(self):
        self.assertEqual(
            cd(current_dir="/a", destination="~/x", home_dir="/h", symlinks={"/h": "/k"}),
            "/k/x",
        )

    def test_another_users_home_is_rejected(self):
        for function in ALL_WITHOUT_LINKS:
            for destination in ("~bob", "~bob/x", "~~", "~~/b", "~.", "~..", "~ /x"):
                for home in (HOME, None):
                    with self.subTest(f=function.__name__, d=destination, home=home):
                        with self.assertRaises(ValueError):
                            function("/a", destination, home)

    def test_cases(self):
        for function in ALL_WITHOUT_LINKS:
            for current_dir, destination, expected in CASES:
                with self.subTest(f=function.__name__, current_dir=current_dir, d=destination):
                    self.assertEqual(function(current_dir, destination, HOME), expected)

    def test_home_is_optional_when_unused(self):
        for function in ALL_WITHOUT_LINKS:
            with self.subTest(f=function.__name__):
                self.assertEqual(function("/a", "../b"), "/b")
                self.assertEqual(function("/a", "./~bob"), "/a/~bob")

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
        for name in ("\uff0e\uff0e", "\u2026", " ..", ".. ", "a\\..", "\u2215", "\uff5e", "\uff5ebob"):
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
            current_dir = "/" + random_path(rng, 6)
            home = "/" + random_path(rng, 4)
            destination = random_path(rng, 8)
            expected = rewrite_until_stable(current_dir, destination, home)
            for function in ALL_WITHOUT_LINKS:
                self.assertEqual(
                    function(current_dir, destination, home),
                    expected,
                    (function.__name__, current_dir, destination, home),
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
        for current_dir, destination, expected in inputs:
            # assertTrue avoids a very slow diff when a test fails.
            self.assertTrue(cd(current_dir, destination) == expected)
            self.assertTrue(cd_low_memory(current_dir, destination) == expected)
        self.assertLess(time.perf_counter() - started, 3.0)


class WithLinks(unittest.TestCase):
    def test_source_part_3(self):
        links = {
            "/shortcut": "/var/data/archive",
            "/home/alice/latest": "/mnt/releases/2026-03-01",
        }
        home = "/home/alice"
        for function in REAL_PATH:
            with self.subTest(f=function.__name__):
                self.assertEqual(
                    function(home, "latest/logs/../config", home, links),
                    "/mnt/releases/2026-03-01/config",
                )
                self.assertEqual(
                    function(home, "latest/../config", home, links),
                    "/mnt/releases/config",
                )
                self.assertEqual(
                    function(home, "latest-backup/x", home, links),
                    "/home/alice/latest-backup/x",
                )
                self.assertEqual(
                    function("/tmp", "~/latest", home, links), "/mnt/releases/2026-03-01"
                )
                self.assertEqual(function("/", "shortcut/..", home, links), "/var/data")
                # More parent steps than the target has names stop at the root.
                self.assertEqual(
                    function(home, "latest/../../../../x", home, links), "/x"
                )
        self.assertEqual(
            cd_text_first(home, "latest/../config", home, links), "/home/alice/config"
        )
        # Without the mapping, cd gives the path that keeps the link's name.
        self.assertEqual(cd(home, "latest/logs", home), "/home/alice/latest/logs")
        self.assertEqual(cd(home, "latest/../config", home), "/home/alice/config")

    def check(self, current_dir, destination, links, expected, functions=ALL_WITH_LINKS):
        for function in functions:
            with self.subTest(f=function.__name__, current_dir=current_dir, d=destination):
                self.assertEqual(function(current_dir, destination, HOME, links), expected)

    def test_question_examples(self):
        links = {"/a/link": "/x/y", "/a/rel": "../b/c", "/x/y/deep": "/z"}
        self.check("/a", "link/d", links, "/x/y/d")
        self.check("/a", "rel/d", links, "/b/c/d")
        self.check("/a", "link/deep/e", links, "/z/e")
        self.check("/a", "link/..", links, "/x", REAL_PATH)
        self.check("/a", "link/..", links, "/a", (cd_text_first,))
        for function in ALL_WITH_LINKS:
            with self.assertRaises(ValueError):
                function("/", "p", HOME, {"/p": "/q", "/q": "/p"})

    def test_nested_locations_show_the_order(self):
        links = {"/a": "/x", "/a/b": "/y"}
        self.check("/", "a/b/c", links, "/x/b/c", REAL_PATH)
        self.check("/", "a/b/c", links, "/y/c", (cd_text_first,))

    def test_link_in_cwd_and_in_home(self):
        links = {"/link": "/x/y", "/home": "/users"}
        self.check("/link", "", links, "/x/y")
        self.check("/link", "..", links, "/x", REAL_PATH)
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
        self.check("/", "a/back", links, "/")
        self.check("/", "a/back/a", links, "/b", (cd, cd_hop_limit, cd_text_first))
        self.check("/", "a/back/a/back/a", links, "/b", (cd, cd_hop_limit, cd_text_first))
        with self.assertRaises(ValueError):
            cd_each_link_once("/", "a/back/a", HOME, links)
        # The first visit may come from current_dir.
        with self.assertRaises(ValueError):
            cd_each_link_once("/a", "/../a/../a", HOME, {"/a": "/b"})
        self.assertEqual(cd("/a", "/../a/../a", HOME, {"/a": "/b"}), "/b")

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

    def test_loop_hidden_behind_a_parent_step(self):
        # The target leaves the link again, but reading it needs the link itself.
        links = {"/a/x": "../a/x/.."}
        for function in REAL_PATH:
            with self.subTest(f=function.__name__), self.assertRaises(ValueError):
                function("/a", "x/..", HOME, links)
        # Cleaning the text first cancels the link name, so nothing is followed.
        self.assertEqual(cd_text_first("/a", "x/..", HOME, links), "/a")

    def test_finished_link_met_again_inside_an_open_link(self):
        # While /p is open, /q is read, left and then needed again through /r.
        links = {"/p": "q/../r", "/r": "q", "/q": "/z"}
        self.check("/", "p/w", links, "/z/w", (cd, cd_hop_limit))
        with self.assertRaises(ValueError):
            cd_each_link_once("/", "p/w", HOME, links)

    def test_link_limit(self):
        def chain(count):
            return {f"/n{i}": f"n{i + 1}" for i in range(count)}

        self.assertEqual(MAX_LINKS_FOLLOWED, 40)
        self.check("/", "n0", chain(40), "/n40")
        for function in (cd_hop_limit, cd_text_first):
            with self.assertRaises(ValueError):
                function("/", "n0", HOME, chain(41))
        for function in (cd, cd_each_link_once):
            self.assertEqual(function("/", "n0", None, chain(41)), "/n41")
            self.assertEqual(function("/", "n0", None, chain(5000)), "/n5000")

    def test_limit_counts_every_visit_of_the_same_link(self):
        # Each round follows two links, partly from current_dir and partly from destination.
        links = {"/a": "/b", "/b/back": "/"}
        half = "a/back/" * 10
        self.check("/" + half, half, links, "/", (cd, cd_hop_limit, cd_text_first))
        for function in (cd_hop_limit, cd_text_first):
            with self.assertRaises(ValueError):
                function("/" + half, half + "a", HOME, links)
        self.assertEqual(cd("/" + half, half + "a", HOME, links), "/b")

    def test_absolute_destination_ignores_a_loop_in_cwd(self):
        links = {"/p": "/p"}
        self.check("/p", "/z", links, "/z")
        for function in ALL_WITH_LINKS:
            with self.assertRaises(ValueError):
                function("/p", "z", HOME, links)

    def test_doubling_links(self):
        # Reading every target again on each visit takes about 2**24 steps.
        links = {f"/n{i}": f"n{i + 1}/../n{i + 1}" for i in range(24)}
        started = time.perf_counter()
        self.assertEqual(cd("/", "n0", None, links), "/n24")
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
        solved = loops = repeats = 0
        for _ in range(4000):
            links = {}
            for _ in range(rng.randint(1, 4)):
                parts = [rng.choice(names) for _ in range(rng.randint(1, 2))]
                target = random_path(rng, 3, pieces)
                if rng.random() < 0.4:
                    target = "/" + target
                links["/" + "/".join(parts)] = target or "."
            current_dir = "/" + random_path(rng, 3, pieces)
            home = "/" + random_path(rng, 2, pieces)
            destination = random_path(rng, 5, pieces)
            if rng.random() < 0.2:
                destination = "~/" + destination
            text = starting_text(current_dir, destination, home)
            where = (current_dir, destination, home, links)

            limited = slow_real_path(text, links, limit=40)
            self.assertEqual(result_or_none(cd_hop_limit, *where), limited, where)
            exact = slow_real_path(text, links)
            self.assertEqual(result_or_none(cd, *where), exact, where)
            strict = slow_real_path(text, links, once=True)
            self.assertEqual(result_or_none(cd_each_link_once, *where), strict, where)
            repeats += strict is None and exact is not None
            self.assertEqual(
                result_or_none(cd_text_first, *where),
                slow_text_first(text, links),
                where,
            )
            solved += exact is not None
            loops += exact is None
        # The random data must reach every outcome.
        self.assertGreater(repeats, 50)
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
