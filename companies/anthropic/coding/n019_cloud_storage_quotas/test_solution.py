import random
import unittest

from solution import (ADMIN, SUFFIX, CloudStorage, PathFileSystem, parse_path,
                      plan_evictions, run_commands)


def buggy_evict_to_fit(sizes, capacity):
    """The helper from Variant 2 in question.md, copied with its mistakes."""
    used = sum(sizes.values())
    gone = []
    for name, size in sorted(sizes.items(), key=lambda kv: (kv[1], kv[0]), reverse=True):
        if used < capacity:
            break
        del sizes[name]
        gone.append(name)
    return gone


class SlowStorage:
    """Reference: one flat list of [name, size, owner], with every total recomputed."""

    def __init__(self):
        self.rows = []
        self.caps = {}

    def find(self, name):
        return next((r for r in self.rows if r[0] == name), None)

    def left(self, user):
        return self.caps[user] - sum(r[1] for r in self.rows if r[2] == user)

    def run(self, command):
        verb, *a = command
        return getattr(self, verb.lower())(*a)

    def add_file(self, name, size):
        if self.find(name):
            return "false"
        self.rows.append([name, int(size), ADMIN])
        return "true"

    def copy_file(self, source, target):
        row = self.find(source)
        if not row or self.find(target) or (row[2] != ADMIN and self.left(row[2]) < row[1]):
            return "false"
        self.rows.append([target, row[1], row[2]])
        return "true"

    def get_file_size(self, name):
        row = self.find(name)
        return str(row[1]) if row else ""

    def find_file(self, prefix, suffix):
        rows = [r for r in self.rows
                if r[0][:len(prefix)] == prefix and r[0][max(0, len(r[0]) - len(suffix)):] == suffix]
        rows.sort(key=lambda r: r[0])
        rows.sort(key=lambda r: r[1], reverse=True)  # stable, so names stay ascending
        text = ""
        for r in rows:
            text += (", " if text else "") + "%s(%d)" % (r[0], r[1])
        return text

    def add_user(self, user, capacity):
        if user == ADMIN or user in self.caps:
            return "false"
        self.caps[user] = int(capacity)
        return "true"

    def add_file_by(self, user, name, size):
        if user not in self.caps or self.find(name) or self.left(user) < int(size):
            return ""
        self.rows.append([name, int(size), user])
        return str(self.left(user))

    def update_capacity(self, user, capacity):
        if user not in self.caps:
            return ""
        self.caps[user] = int(capacity)
        count = 0
        while self.left(user) < 0:
            mine = [r for r in self.rows if r[2] == user]
            top = max(r[1] for r in mine)
            name = min(r[0] for r in mine if r[1] == top)
            self.rows.remove(self.find(name))
            count += 1
        return str(count)

    def compress_file(self, user, name):
        row = self.find(name)
        if user not in self.caps or not row or row[2] != user or name[-11:] == ".COMPRESSED":
            return ""
        if self.find(name + ".COMPRESSED"):
            return ""
        row[0], row[1] = name + ".COMPRESSED", row[1] // 2
        return str(self.left(user))

    def decompress_file(self, user, name):
        row = self.find(name)
        if user not in self.caps or not row or row[2] != user or name[-11:] != ".COMPRESSED":
            return ""
        if len(name) == 11 or self.find(name[:-11]):
            return ""
        before = list(row)
        row[0], row[1] = name[:-11], row[1] * 2
        if self.left(user) < 0:
            row[:] = before
            return ""
        return str(self.left(user))


class CommandCase(unittest.TestCase):
    def check(self, script):
        """Each script line is (command text split on spaces, expected string)."""
        commands = [line.split(" ") for line, _ in script]
        got = run_commands(commands)
        self.assertEqual(len(got), len(script))
        for step, ((line, expected), result) in enumerate(zip(script, got)):
            with self.subTest(step=step, command=line):
                self.assertEqual(result, expected)


class TestExamples(CommandCase):
    def test_example_1_files(self):
        self.check([
            ("ADD_FILE /docs/a.txt 30", "true"),
            ("ADD_FILE /docs/a.txt 8", "false"),
            ("COPY_FILE /docs/a.txt /docs/b.txt", "true"),
            ("COPY_FILE /docs /all", "false"),
            ("COPY_FILE /docs/none /docs/c.txt", "false"),
            ("COPY_FILE /docs/a.txt /docs/b.txt", "false"),
            ("GET_FILE_SIZE /docs/b.txt", "30"),
            ("GET_FILE_SIZE /docs", ""),
        ])

    def test_example_2_search(self):
        self.check([
            ("ADD_FILE /docs/b.txt 30", "true"),
            ("ADD_FILE /docs/a.txt 30", "true"),
            ("ADD_FILE /docs/big.txt 100", "true"),
            ("ADD_FILE /docs/pic.png 50", "true"),
            ("FIND_FILE /docs/ .txt", "/docs/big.txt(100), /docs/a.txt(30), /docs/b.txt(30)"),
            ("FIND_FILE /img .png", ""),
        ])

    def test_example_3_quotas(self):
        self.check([
            ("ADD_USER ana 100", "true"),
            ("ADD_USER ana 500", "false"),
            ("ADD_FILE_BY ana /x 40", "60"),
            ("ADD_FILE_BY ana /y 62", ""),
            ("ADD_FILE_BY bo /y 2", ""),
            ("ADD_FILE_BY ana /x 2", ""),
            ("COPY_FILE /x /y", "true"),
            ("COPY_FILE /x /z", "false"),
            ("ADD_FILE_BY ana /w 20", "0"),
            ("ADD_FILE /z 1000", "true"),
            ("UPDATE_CAPACITY ana 60", "1"),
            ("FIND_FILE / ", "/z(1000), /y(40), /w(20)"),
            ("UPDATE_CAPACITY ana 200", "0"),
            ("ADD_FILE_BY ana /v 0", "140"),
            ("UPDATE_CAPACITY bo 5", ""),
        ])

    def test_example_4_compression(self):
        self.check([
            ("ADD_USER ana 100", "true"),
            ("ADD_USER bo 100", "true"),
            ("ADD_FILE_BY ana /x 80", "20"),
            ("COMPRESS_FILE bo /x", ""),
            ("COMPRESS_FILE ana /x", "60"),
            ("GET_FILE_SIZE /x", ""),
            ("GET_FILE_SIZE /x.COMPRESSED", "40"),
            ("COMPRESS_FILE ana /x.COMPRESSED", ""),
            ("COPY_FILE /x.COMPRESSED /y.COMPRESSED", "true"),
            ("DECOMPRESS_FILE ana /x.COMPRESSED", ""),
            ("UPDATE_CAPACITY ana 120", "0"),
            ("ADD_FILE /x 2", "true"),
            ("DECOMPRESS_FILE ana /x.COMPRESSED", ""),
            ("DECOMPRESS_FILE bo /y.COMPRESSED", ""),
            ("DECOMPRESS_FILE ana /y.COMPRESSED", "0"),
            ("FIND_FILE / ", "/y(80), /x.COMPRESSED(40), /x(2)"),
        ])


class TestEdges(CommandCase):
    def test_no_commands_and_empty_storage(self):
        self.assertEqual(run_commands([]), [])
        self.check([
            ("GET_FILE_SIZE a", ""), ("COPY_FILE a b", "false"), ("FIND_FILE  ", ""),
            ("COMPRESS_FILE ana a", ""), ("DECOMPRESS_FILE ana a.COMPRESSED", ""),
        ])

    def test_search_rules(self):
        self.check([
            ("ADD_FILE aba 2", "true"), ("ADD_FILE ab 2", "true"), ("ADD_FILE Aba 2", "true"),
            ("ADD_FILE xaba 10", "true"), ("ADD_FILE zero 0", "true"),
            ("FIND_FILE ab ba", "aba(2)"),        # the two parts may overlap
            ("FIND_FILE aba aba", "aba(2)"),
            ("FIND_FILE  ba", "xaba(10), Aba(2), aba(2)"),
            ("FIND_FILE a ", "ab(2), aba(2)"),
            ("FIND_FILE  ", "xaba(10), Aba(2), ab(2), aba(2), zero(0)"),
        ])

    def test_prefix_is_plain_text(self):
        self.check([
            ("ADD_FILE /a/x 2", "true"), ("ADD_FILE /ab 4", "true"), ("ADD_FILE /a 6", "true"),
            ("FIND_FILE /a ", "/a(6), /ab(4), /a/x(2)"),
        ])

    def test_ties_go_by_name_and_not_by_the_printed_entry(self):
        self.check([
            ("ADD_FILE a 2", "true"), ("ADD_FILE a! 2", "true"),
            ("FIND_FILE a ", "a(2), a!(2)"),
        ])

    def test_copy_charges_the_owner_at_the_exact_limit(self):
        for capacity, answer, size in (("20", "true", "10"), ("19", "false", "")):
            with self.subTest(capacity=capacity):
                self.check([
                    ("ADD_USER ana " + capacity, "true"),
                    ("ADD_FILE_BY ana a 10", str(int(capacity) - 10)),
                    ("COPY_FILE a b", answer),
                    ("GET_FILE_SIZE b", size),
                ])

    def test_copy_of_a_copy_keeps_the_first_owner(self):
        self.check([
            ("ADD_USER ana 100", "true"), ("ADD_USER bo 100", "true"),
            ("ADD_FILE_BY ana a 10", "90"), ("ADD_FILE_BY bo b 10", "90"),
            ("COPY_FILE a a2", "true"), ("COPY_FILE a2 a3", "true"),
            ("ADD_FILE_BY ana p 0", "70"), ("ADD_FILE_BY bo q 0", "90"),
            ("COMPRESS_FILE bo a3", ""), ("COMPRESS_FILE ana a3", "75"),
            ("COPY_FILE a a", "false"),
        ])

    def test_administrator(self):
        self.check([
            ("ADD_USER admin 5", "false"), ("ADD_FILE big 1000000000000", "true"),
            ("COPY_FILE big big2", "true"), ("ADD_FILE_BY admin x 2", ""),
            ("UPDATE_CAPACITY admin 0", ""), ("COMPRESS_FILE admin big", ""),
            ("ADD_FILE y.COMPRESSED 2", "true"), ("DECOMPRESS_FILE admin y.COMPRESSED", ""),
            ("FIND_FILE  ", "big(1000000000000), big2(1000000000000), y.COMPRESSED(2)"),
        ])

    def test_eviction_order_uses_current_sizes(self):
        self.check([
            ("ADD_USER ana 100", "true"), ("ADD_FILE_BY ana c 20", "80"),
            ("ADD_FILE_BY ana b 20", "60"), ("ADD_FILE_BY ana d 30", "30"),
            ("ADD_FILE_BY ana zero 0", "30"), ("ADD_FILE other 90", "true"),
            ("COMPRESS_FILE ana d", "45"),            # d now counts as 15
            ("UPDATE_CAPACITY ana 55", "0"),          # an exact fit deletes nothing
            ("UPDATE_CAPACITY ana 54", "1"),          # b goes before c
            ("FIND_FILE  ", "other(90), c(20), d.COMPRESSED(15), zero(0)"),
            ("UPDATE_CAPACITY ana 0", "2"),
            ("FIND_FILE  ", "other(90), zero(0)"),
            ("ADD_FILE b 2", "true"),                 # a deleted name is free again
            ("ADD_FILE_BY ana e 2", ""),
            ("UPDATE_CAPACITY ana 2", "0"), ("ADD_FILE_BY ana e 2", "0"),
        ])

    def test_eviction_stops_as_soon_as_the_rest_fit(self):
        self.check([
            ("ADD_USER ana 20", "true"), ("ADD_FILE_BY ana big 10", "10"),
            ("ADD_FILE_BY ana mid 6", "4"), ("ADD_FILE_BY ana low 4", "0"),
            ("UPDATE_CAPACITY ana 19", "1"),  # one small deletion would do, but big goes first
            ("FIND_FILE  ", "mid(6), low(4)"),
        ])

    def test_decompression_at_the_exact_limit_and_one_short(self):
        for capacity, answer, left in (("20", "0", "0"), ("19", "", "9")):
            with self.subTest(capacity=capacity):
                self.check([
                    ("ADD_USER ana " + capacity, "true"),
                    ("ADD_FILE_BY ana a 18", str(int(capacity) - 18)),
                    ("COMPRESS_FILE ana a", str(int(capacity) - 9)),
                    ("ADD_FILE_BY ana b 2", str(int(capacity) - 11)),
                    ("DECOMPRESS_FILE ana a.COMPRESSED", answer),
                    ("GET_FILE_SIZE a.COMPRESSED", "" if answer else "9"),
                    ("ADD_FILE_BY ana c 0", left if answer else str(int(capacity) - 11)),
                ])

    def test_compression_names(self):
        self.check([
            ("ADD_USER ana 100", "true"), ("ADD_FILE_BY ana a 8", "92"),
            ("COMPRESS_FILE ana a", "96"), ("ADD_FILE_BY ana a 20", "76"),
            ("COMPRESS_FILE ana a", ""),              # a.COMPRESSED is in use
            ("DECOMPRESS_FILE ana a.COMPRESSED", ""),  # a is in use
            ("DECOMPRESS_FILE ana a", ""),            # a is not compressed
            ("FIND_FILE  ", "a(20), a.COMPRESSED(4)"),
            ("ADD_FILE_BY ana .COMPRESSED 2", "74"),  # nothing before the ending
            ("DECOMPRESS_FILE ana .COMPRESSED", ""),
            ("ADD_FILE_BY ana b.compressed 2", "72"),  # the ending is case-sensitive
            ("DECOMPRESS_FILE ana b.compressed", ""),
            ("COMPRESS_FILE ana b.compressed", "73"),
            ("GET_FILE_SIZE b.compressed.COMPRESSED", "1"),
            ("COMPRESS_FILE nobody a", ""), ("DECOMPRESS_FILE nobody a.COMPRESSED", ""),
        ])

    def test_state_follows_the_name(self):
        self.check([
            ("ADD_USER ana 100", "true"), ("ADD_FILE_BY ana x.COMPRESSED 10", "90"),
            ("COMPRESS_FILE ana x.COMPRESSED", ""), ("DECOMPRESS_FILE ana x.COMPRESSED", "80"),
            ("COMPRESS_FILE ana x", "90"), ("COPY_FILE x.COMPRESSED y", "true"),
            ("DECOMPRESS_FILE ana y", ""), ("COMPRESS_FILE ana y", "85"),
        ])

    def test_odd_and_tiny_sizes_round_down(self):
        self.check([
            ("ADD_USER ana 100", "true"), ("ADD_FILE_BY ana a 9", "91"),
            ("COMPRESS_FILE ana a", "96"), ("DECOMPRESS_FILE ana a.COMPRESSED", "92"),
            ("GET_FILE_SIZE a", "8"), ("ADD_FILE_BY ana b 1", "91"),
            ("COMPRESS_FILE ana b", "92"), ("GET_FILE_SIZE b.COMPRESSED", "0"),
            ("DECOMPRESS_FILE ana b.COMPRESSED", "92"), ("GET_FILE_SIZE b", "0"),
        ])

    def test_numbers_are_printed_in_plain_form(self):
        self.check([("ADD_FILE a 007", "true"), ("GET_FILE_SIZE a", "7")])

    def test_malformed_commands_raise(self):
        bad = [
            [], ["DELETE_FILE", "a"], ["add_file", "a", "1"], ["ADD_FILE", "a"],
            ["ADD_FILE", "a", "1", "2"], ["ADD_FILE", "a", "-1"], ["ADD_FILE", "a", "1.5"],
            ["ADD_FILE", "a", ""], ["ADD_FILE", "a", " 1"], ["ADD_FILE", "a", "1_0"],
            ["ADD_FILE", "a", "\u0663"], ["ADD_FILE", "a", "\u00b2"], ["ADD_FILE", "a", 3],
            ["ADD_FILE", "", "1"], ["ADD_USER", "", "1"], ["GET_FILE_SIZE", ""],
        ]
        for command in bad:
            with self.subTest(command=command):
                with self.assertRaises(ValueError):
                    run_commands([command])


class TestMethods(unittest.TestCase):
    def test_python_return_values(self):
        s = CloudStorage()
        for method, args, expected in [
            ("add_user", ("ana", 10), True), ("add_file_by", ("ana", "a", 10), 0),
            ("copy_file", ("a", "b"), False), ("get_file_size", ("b",), None),
            ("update_capacity", ("ana", 10), 0), ("update_capacity", ("bo", 1), None),
            ("compress_file", ("ana", "a"), 5), ("find_file", ("a", SUFFIX), "a.COMPRESSED(5)"),
            ("decompress_file", ("ana", "a" + SUFFIX), 0), ("find_file", ("z", ""), ""),
            ("add_file", ("a", 1), False),
        ]:
            with self.subTest(method=method, args=args):
                got = getattr(s, method)(*args)
                self.assertEqual(got, expected)
                self.assertIs(type(got), type(expected))  # keeps 0, False and None apart

    def test_bad_arguments_raise_and_change_nothing(self):
        s = CloudStorage()
        s.add_user("ana", 10)
        s.add_file_by("ana", "a", 4)
        for method, args in [
            ("add_file", ("", 1)), ("add_file", (None, 1)), ("add_file", ("n", -1)),
            ("add_file", ("n", True)), ("add_file", ("n", 1.5)), ("add_file", ("n", "1")),
            ("copy_file", ("", "n")), ("copy_file", ("a", "")), ("get_file_size", (3,)),
            ("find_file", (None, "")), ("find_file", ("", None)),
            ("add_user", ("", 1)), ("add_user", ("bo", -1)), ("add_file_by", ("", "n", 1)),
            ("add_file_by", ("ana", "", 1)), ("add_file_by", ("nobody", "n", -1)),
            ("update_capacity", ("ana", -1)), ("update_capacity", ("", 1)),
            ("compress_file", ("ana", "")), ("compress_file", ("", "a")),
            ("decompress_file", ("ana", None)), ("decompress_file", (None, "a")),
        ]:
            with self.subTest(method=method, args=args):
                with self.assertRaises(ValueError):
                    getattr(s, method)(*args)
        self.assertEqual(s.find_file("", ""), "a(4)")
        self.assertEqual(s.add_user("bo", 1), True)
        self.assertEqual(s.add_file_by("ana", "n", 0), 6)


class TestRandom(unittest.TestCase):
    def test_against_reference(self):
        rng = random.Random(19)
        users = ["u1", "u2", ADMIN]
        plain = ["a", "ab", "b", "ba"]
        names = plain + [n + ".COMPRESSED" for n in plain]
        any_name = lambda: rng.choice(names)
        user = lambda: rng.choices(users, [5, 5, 1])[0]
        size = lambda: str(rng.randint(0, 12))
        makers = {
            "ADD_FILE": lambda: [any_name(), size()],
            "COPY_FILE": lambda: [any_name(), any_name()],
            "GET_FILE_SIZE": lambda: [any_name()],
            "FIND_FILE": lambda: [rng.choice(["", "a", "ab"]), rng.choice(["", "b", "D", "a"])],
            "ADD_USER": lambda: [user(), str(rng.randint(5, 40))],
            "ADD_FILE_BY": lambda: [user(), any_name(), size()],
            "UPDATE_CAPACITY": lambda: [user(), str(rng.randint(0, 40))],
            "COMPRESS_FILE": lambda: [user(), rng.choice(plain)],
            "DECOMPRESS_FILE": lambda: [user(), any_name()],
        }
        verbs, weights = list(makers), [1, 5, 1, 2, 1, 6, 3, 5, 6]
        for trial in range(1500):
            commands = [["ADD_USER", "u1", "30"], ["ADD_USER", "u2", "20"]]
            for _ in range(rng.randint(1, 40)):
                verb = rng.choices(verbs, weights)[0]
                commands += [[verb] + makers[verb](), ["FIND_FILE", "", ""]]
            for u in ("u1", "u2"):  # reveal the space left, and then who owns what
                commands.append(["ADD_FILE_BY", u, "probe " + u, "0"])
            commands += [["UPDATE_CAPACITY", "u1", "0"], ["FIND_FILE", "", ""]]
            slow = SlowStorage()
            self.assertEqual(run_commands(commands), [slow.run(c) for c in commands],
                             (trial, commands))


class TestPlanEvictions(unittest.TestCase):
    def test_fixed_cases(self):
        for sizes, capacity, expected in [
            ({}, 0, []), ({"a": 4}, 4, []), ({"a": 4}, 3, ["a"]),
            ({"c": 6, "b": 6, "a": 2}, 8, ["b"]), ({"c": 6, "b": 6, "a": 2}, 7, ["b", "c"]),
            ({"z": 0}, 0, []), ({"z": 0, "y": 1}, 0, ["y"]),
        ]:
            with self.subTest(sizes=sizes, capacity=capacity):
                before = dict(sizes)
                self.assertEqual(plan_evictions(sizes, capacity), expected)
                self.assertEqual(sizes, before)

    def test_negative_capacity(self):
        with self.assertRaises(ValueError):
            plan_evictions({"a": 1}, -1)

    def test_supplied_helper_really_fails(self):
        self.assertEqual(buggy_evict_to_fit({"a": 4}, 4), ["a"])
        self.assertEqual(buggy_evict_to_fit({"c": 6, "b": 6}, 6), ["c", "b"])
        sizes = {"a": 4}
        buggy_evict_to_fit(sizes, 0)
        self.assertEqual(sizes, {})


class TestPaths(unittest.TestCase):
    def test_parse_path(self):
        for path, expected in [
            ("/", []), ("//", []), ("/a/b/c", ["a", "b", "c"]), ("/a/b/", ["a", "b"]),
            ("//a///b", ["a", "b"]), ("/a/./b/.", ["a", "b"]), ("/a/../b", ["b"]),
            ("/..", []), ("/../../a", ["a"]), ("/a/...", ["a", "..."]), ("/a/b/../..", []),
        ]:
            with self.subTest(path=path):
                self.assertEqual(parse_path(path), expected)
        for path in ("", "a/b", "./a", None, 3):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    parse_path(path)

    def run_calls(self, calls):
        fs = PathFileSystem()
        for step, (method, args, expected) in enumerate(calls):
            with self.subTest(step=step, method=method, args=args):
                self.assertEqual(getattr(fs, method)(*args), expected)

    def test_example_5_tree(self):
        self.run_calls([
            ("mkdir", ("/a",), True), ("mkdir", ("/a",), False), ("mkdir", ("/x/y",), False),
            ("mkdir", ("/a/b",), True), ("write", ("/a/b/f", "hi"), True),
            ("read", ("/a/b/f",), "hi"), ("read", ("/a/b",), None),
            ("touch", ("/a/e",), True), ("ls", ("/a",), ["b", "e"]),
            ("ls", ("/a/e",), ["e"]), ("ls", ("/nope",), None),
            ("mv", ("/a/b", "/c"), True), ("read", ("/c/f",), "hi"),
            ("mv", ("/c", "/c/d"), False), ("rm", ("/c",), True),
            ("read", ("/c/f",), None), ("ls", ("/",), ["a"]),
        ])

    def test_tree_edges(self):
        self.run_calls([
            ("ls", ("/",), []), ("rm", ("/",), False), ("mkdir", ("/",), False),
            ("write", ("/", "x"), False), ("read", ("/",), None), ("mv", ("/", "/a"), False),
            ("write", ("/f", ""), True), ("read", ("/f",), ""), ("touch", ("/f",), False),
            ("mkdir", ("/f/g",), False), ("write", ("/f/g", "x"), False), ("ls", ("/f/g",), None),
            ("mkdir", ("/d",), True), ("write", ("/d", "x"), False), ("write", ("/d/f", "one"), True),
            ("mv", ("/f", "/d/f"), False), ("mv", ("/f", "/f"), False), ("mv", ("/f", "/d"), False),
            ("mv", ("/f", "/no/f"), False), ("mv", ("/no", "/g"), False),
            ("mv", ("/f", "/f/g"), False), ("mkdir", ("/dd",), True),
            ("mv", ("/d", "/dd/d"), True),          # /dd only looks like a path inside /d
            ("read", ("/dd/./x/../d/f/",), "one"), ("rm", ("/d",), False),
            ("write", ("/dd/d/f", "two"), True), ("read", ("/dd/d/f",), "two"),
            ("ls", ("/",), ["dd", "f"]),
        ])

    def test_deep_tree(self):
        fs, path = PathFileSystem(), ""
        for _ in range(1500):
            path += "/d"
            self.assertTrue(fs.mkdir(path))
        self.assertEqual(fs.ls(path), [])
        self.assertTrue(fs.rm("/d"))
        self.assertEqual(fs.ls("/"), [])


class TreeModel:
    """Reference: a flat dictionary from a tuple of names to text, or None for a directory."""

    def __init__(self):
        self.d = {(): None}

    def _free(self, p):
        return p not in self.d and p[:-1] in self.d and self.d[p[:-1]] is None

    def mkdir(self, p):
        return self._free(p) and self.d.update({p: None}) is None

    def touch(self, p):
        return self._free(p) and self.d.update({p: ""}) is None

    def write(self, p, text):
        ok = self._free(p) or self.d.get(p) is not None
        if ok:
            self.d[p] = text
        return ok

    def read(self, p):
        return self.d.get(p)

    def ls(self, p):
        if p not in self.d:
            return None
        return [p[-1]] if self.d[p] is not None else sorted(q[-1] for q in self.d if q and q[:-1] == p)

    def rm(self, p):
        if not p or p not in self.d:
            return False
        self.d = {q: t for q, t in self.d.items() if q[:len(p)] != p}
        return True

    def mv(self, p, r):
        if not p or p not in self.d or not self._free(r) or r[:len(p)] == p:
            return False
        self.d = {(r + q[len(p):] if q[:len(p)] == p else q): t for q, t in self.d.items()}
        return True


class TestTreeRandom(unittest.TestCase):
    def test_against_reference(self):
        rng = random.Random(7)
        path = lambda: tuple(rng.choice("abc") for _ in range(rng.choice([0, 1, 1, 2, 2, 3])))
        for trial in range(300):
            fast, slow, log = PathFileSystem(), TreeModel(), []
            for _ in range(60):
                method = rng.choice(["mkdir", "mkdir", "touch", "write", "read", "ls", "rm", "mv", "mv"])
                paths = [path() for _ in range(2 if method == "mv" else 1)]
                extra = [str(rng.randint(0, 9))] if method == "write" else []
                log.append((method, paths, extra))
                got = getattr(fast, method)(*["/" + "/".join(p) for p in paths], *extra)
                self.assertEqual(got, getattr(slow, method)(*paths, *extra), (trial, log))
            for p in slow.d:
                text = "/" + "/".join(p)
                self.assertEqual((fast.read(text), fast.ls(text)), (slow.read(p), slow.ls(p)),
                                 (trial, log))



class TestAdversarial(CommandCase):
    def test_eviction_touches_only_that_user(self):
        self.check([
            ("ADD_USER ana 50", "true"), ("ADD_USER bo 50", "true"),
            ("ADD_FILE_BY ana a 10", "40"), ("ADD_FILE_BY bo b 40", "10"),
            ("COPY_FILE a c", "true"), ("UPDATE_CAPACITY ana 10", "1"),
            ("FIND_FILE  ", "b(40), c(10)"), ("ADD_FILE_BY bo a 10", "0"),
            ("COMPRESS_FILE ana a", ""),              # the freed name has a new owner
            ("UPDATE_CAPACITY ana 0", "1"), ("FIND_FILE  ", "b(40), a(10)"),
        ])

    def test_very_large_numbers_stay_exact(self):
        big = 10**30
        self.check([
            (f"ADD_USER ana {big + 1}", "true"), (f"ADD_FILE_BY ana a {big}", "1"),
            ("COMPRESS_FILE ana a", str(big // 2 + 1)), ("DECOMPRESS_FILE ana a.COMPRESSED", "1"),
            (f"UPDATE_CAPACITY ana {big - 1}", "1"),
        ])

    def test_zero_size_files_survive_a_zero_capacity(self):
        self.check([
            ("ADD_USER ana 0", "true"), ("ADD_FILE_BY ana a 0", "0"), ("COPY_FILE a b", "true"),
            ("COMPRESS_FILE ana a", "0"), ("DECOMPRESS_FILE ana a.COMPRESSED", "0"),
            ("ADD_FILE_BY ana c 1", ""), ("UPDATE_CAPACITY ana 0", "0"),
            ("FIND_FILE  ", "a(0), b(0)"),
        ])


if __name__ == "__main__":
    unittest.main()
