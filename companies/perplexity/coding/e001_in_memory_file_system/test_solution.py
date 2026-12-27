import random
import unittest

from solution import CommandShell, InMemoryUnixFileSystem


def build(*paths, mkdir_parents=True):
    """Make a file system. A path that ends in "/" is a directory, others are files."""
    fs = InMemoryUnixFileSystem(mkdir_parents=mkdir_parents)
    for path in paths:
        if path.endswith("/"):
            fs.mkdir(path)
        else:
            fs.touch(path)
    return fs


class Part1Tests(unittest.TestCase):
    def test_source_example(self):
        fs = InMemoryUnixFileSystem()
        self.assertIsNone(fs.mkdir("/workspace/src"))
        self.assertIsNone(fs.touch("/workspace/src/app.py"))
        self.assertIsNone(fs.touch("/workspace/README.md"))
        self.assertEqual(fs.ls("/"), ["workspace"])
        self.assertEqual(fs.ls("/workspace"), ["README.md", "src"])
        self.assertEqual(fs.ls("/workspace/src"), ["app.py"])
        self.assertEqual(fs.ls("/workspace/src/app.py"), ["app.py"])

    def test_new_file_system_is_empty(self):
        self.assertEqual(InMemoryUnixFileSystem().ls("/"), [])

    def test_slashes_are_normalized(self):
        fs = InMemoryUnixFileSystem()
        fs.mkdir("//a//b/")
        fs.touch("/a//f/")
        self.assertEqual(fs.ls("/a"), ["b", "f"])
        self.assertEqual(fs.ls("/a//b///"), [])
        self.assertEqual(fs.ls("/a/f/"), ["f"])
        self.assertEqual(fs.ls("///"), ["a"])

    def test_order_is_by_code_point(self):
        fs = build("/b", "/a10", "/a2", "/B", "/\u00e9", "/_")
        self.assertEqual(fs.ls("/"), ["B", "_", "a10", "a2", "b", "\u00e9"])

    def test_names_keep_case_and_spaces(self):
        fs = build("/A/", "/a/", "/ a")
        self.assertEqual(fs.ls("/"), [" a", "A", "a"])

    def test_names_with_dots_are_ordinary(self):
        fs = build("/.../", "/.hidden", "/..x")
        self.assertEqual(fs.ls("/"), ["...", "..x", ".hidden"])

    def test_ls_result_is_a_copy(self):
        fs = build("/a")
        fs.ls("/").append("ghost")
        self.assertEqual(fs.ls("/"), ["a"])

    def test_ls_errors(self):
        fs = build("/d/", "/f")
        for path, error in (
            ("/no", FileNotFoundError),
            ("/no/x", FileNotFoundError),
            ("/f/x", NotADirectoryError),
            ("/f/.", NotADirectoryError),
            ("/f/..", NotADirectoryError),
        ):
            with self.subTest(path=path), self.assertRaises(error):
                fs.ls(path)

    def test_touch_rules(self):
        fs = build("/d/", "/f")
        for path, error in (
            ("/", IsADirectoryError),
            ("/d", IsADirectoryError),
            ("/d/.", IsADirectoryError),
            ("/no/x", FileNotFoundError),
            ("/no/.", FileNotFoundError),
            ("/f/x", NotADirectoryError),
        ):
            with self.subTest(path=path), self.assertRaises(error):
                fs.touch(path)
        self.assertEqual(fs.ls("/"), ["d", "f"])
        self.assertEqual(fs.ls("/d"), [])

    def test_touch_existing_file_keeps_text(self):
        fs = InMemoryUnixFileSystem()
        fs.write_file("/f", "hi")
        self.assertIsNone(fs.touch("/f"))
        self.assertEqual(fs.read_file("/f"), "hi")

    def test_bad_path_text(self):
        fs = build("/a")
        calls = (fs.touch, fs.mkdir, fs.ls, fs.rm, fs.rmdir, fs.cd, fs.read_file)
        for bad in ("", None, 3, b"/a"):
            for call in calls:
                with self.subTest(bad=bad, call=call.__name__), self.assertRaises(ValueError):
                    call(bad)
            with self.assertRaises(ValueError):
                fs.write_file(bad, "x")
            with self.assertRaises(ValueError):
                InMemoryUnixFileSystem(mkdir_parents=False).mkdir(bad)


class MkdirTests(unittest.TestCase):
    def test_recursive_existing_directory_is_kept(self):
        fs = build("/a/b/", "/a/f")
        for path in ("/a", "/a/b/..", "/"):
            self.assertIsNone(fs.mkdir(path))
        self.assertEqual(fs.ls("/a"), ["b", "f"])

    def test_recursive_errors_change_nothing(self):
        fs = build("/f", "/d/")
        for path, error in (
            ("/f", FileExistsError),
            ("/f/", FileExistsError),
            ("/f/x", NotADirectoryError),
            ("/f/x/y", NotADirectoryError),
            ("/f/.", NotADirectoryError),
            ("/new/../x", FileNotFoundError),
            ("/d/n/m/..", FileNotFoundError),
        ):
            with self.subTest(path=path), self.assertRaises(error):
                fs.mkdir(path)
        self.assertEqual(fs.ls("/"), ["d", "f"])
        self.assertEqual(fs.ls("/d"), [])

    def test_recursive_with_dots(self):
        fs = build("/d/")
        fs.mkdir("/d/../e/./g/.")
        self.assertEqual(fs.ls("/"), ["d", "e"])
        self.assertEqual(fs.ls("/e"), ["g"])
        self.assertEqual(fs.ls("/e/g"), [])

    def test_non_recursive(self):
        fs = InMemoryUnixFileSystem(mkdir_parents=False)
        with self.assertRaises(FileNotFoundError):
            fs.mkdir("/a/b")
        self.assertEqual(fs.ls("/"), [])
        fs.mkdir("/a")
        fs.mkdir("/a/b/")
        fs.touch("/f")
        self.assertEqual(fs.ls("/a"), ["b"])
        for path, error in (
            ("/", FileExistsError),
            ("/a", FileExistsError),
            ("/a/.", FileExistsError),
            ("/f", FileExistsError),
            ("/f/x", NotADirectoryError),
            ("/f/x/y", NotADirectoryError),
            ("/no/.", FileNotFoundError),
            ("/a/x/y", FileNotFoundError),
        ):
            with self.subTest(path=path), self.assertRaises(error):
                fs.mkdir(path)
        self.assertEqual(fs.ls("/a"), ["b"])
        self.assertEqual(fs.ls("/"), ["a", "f"])


class Part2Tests(unittest.TestCase):
    def test_source_example(self):
        fs = build("/workspace/src/", "/workspace/src/app.py", "/workspace/README.md")
        self.assertIs(fs.rm("/workspace/src/app.py"), True)
        self.assertEqual(fs.ls("/workspace/src"), [])
        self.assertIs(fs.rmdir("/workspace/src"), True)
        self.assertEqual(fs.ls("/workspace"), ["README.md"])
        self.assertIs(fs.rmdir("/workspace"), False)
        self.assertIs(fs.rm("/workspace"), False)
        self.assertIs(fs.rm("/workspace/README.md"), True)
        self.assertIs(fs.rmdir("/workspace"), True)
        self.assertEqual(fs.ls("/"), [])

    def test_rm_false_cases(self):
        fs = build("/d/", "/f")
        for path in ("/", "/d", "/no", "/no/x", "/f/x", "/d/.", "/d/.."):
            with self.subTest(path=path):
                self.assertIs(fs.rm(path), False)
        self.assertEqual(fs.ls("/"), ["d", "f"])

    def test_rmdir_false_cases(self):
        fs = build("/d/e/", "/f")
        for path in ("/", "/d", "/f", "/no", "/no/x", "/f/x", "/d/e/.."):
            with self.subTest(path=path):
                self.assertIs(fs.rmdir(path), False)
        self.assertEqual(fs.ls("/"), ["d", "f"])
        self.assertEqual(fs.ls("/d"), ["e"])

    def test_empty_root_is_not_removed(self):
        fs = InMemoryUnixFileSystem()
        self.assertIs(fs.rmdir("/"), False)
        self.assertEqual(fs.ls("/"), [])
        # The root also stays when the current directory is somewhere else.
        fs = build("/d/")
        fs.cd("/d")
        self.assertIs(fs.rmdir("/"), False)

    def test_second_removal_is_false(self):
        fs = build("/d/", "/f")
        self.assertEqual([fs.rm("/f"), fs.rm("/f")], [True, False])
        self.assertEqual([fs.rmdir("/d/."), fs.rmdir("/d")], [True, False])

    def test_name_can_change_type_after_removal(self):
        fs = build("/x")
        fs.rm("/x")
        fs.mkdir("/x/y")
        self.assertEqual(fs.ls("/x"), ["y"])


class Part3Tests(unittest.TestCase):
    def test_relative_paths_in_every_method(self):
        fs = InMemoryUnixFileSystem()
        self.assertEqual(fs.pwd(), "/")
        fs.mkdir("a/b")
        fs.cd("a")
        self.assertEqual(fs.pwd(), "/a")
        fs.touch("f")
        fs.touch("../top")
        fs.mkdir("./c/d")
        fs.write_file("b/g", "text")
        self.assertEqual(fs.read_file("b/../b/g"), "text")
        self.assertEqual(fs.ls(), ["b", "c", "f"])
        self.assertEqual(fs.ls("."), ["b", "c", "f"])
        self.assertEqual(fs.ls(".."), ["a", "top"])
        self.assertEqual(fs.ls("/"), ["a", "top"])
        self.assertIs(fs.rm("f"), True)
        self.assertIs(fs.rmdir("c/d"), True)
        self.assertIs(fs.rmdir("c"), True)
        fs.cd("b")
        self.assertEqual(fs.pwd(), "/a/b")
        fs.cd("../..")
        self.assertEqual(fs.pwd(), "/")

    def test_question_example_3(self):
        fs = InMemoryUnixFileSystem()
        self.assertIsNone(fs.mkdir("a/b"))
        self.assertIsNone(fs.cd("a"))
        self.assertIsNone(fs.touch("../top"))
        self.assertEqual(fs.ls(".."), ["a", "top"])
        with self.assertRaises(FileNotFoundError):
            fs.cd("no")
        with self.assertRaises(NotADirectoryError):
            fs.cd("../top")
        self.assertEqual(fs.pwd(), "/a")
        fs.cd("b")
        self.assertIs(fs.rmdir("."), False)
        fs.cd("../../..")
        self.assertEqual(fs.pwd(), "/")

    def test_question_example_4(self):
        fs = build("/f", "/d/")
        for call, path, error in (
            (fs.touch, "/", IsADirectoryError),
            (fs.touch, "/no/x", FileNotFoundError),
            (fs.mkdir, "/f", FileExistsError),
            (fs.mkdir, "/f/x", NotADirectoryError),
        ):
            with self.subTest(path=path), self.assertRaises(error):
                call(path)
        self.assertEqual(fs.ls("//d/"), [])
        self.assertIs(fs.rm("/no"), False)

    def test_parent_of_root_is_root(self):
        fs = build("/a/")
        fs.cd("../../a/../..")
        self.assertEqual(fs.pwd(), "/")
        self.assertEqual(fs.ls("/../.."), ["a"])

    def test_failed_cd_does_not_move(self):
        fs = build("/a/", "/a/f")
        fs.cd("/a")
        for path, error in (
            ("no", FileNotFoundError),
            ("no/..", FileNotFoundError),
            ("f", NotADirectoryError),
            ("f/..", NotADirectoryError),
            ("a", FileNotFoundError),
        ):
            with self.subTest(path=path), self.assertRaises(error):
                fs.cd(path)
            self.assertEqual(fs.pwd(), "/a")

    def test_current_directory_cannot_be_removed(self):
        fs = build("/a/b/")
        fs.cd("/a/b")
        for path in (".", "/a/b", "../b", "..", "/a"):
            self.assertIs(fs.rmdir(path), False)
        self.assertEqual(fs.pwd(), "/a/b")
        fs.cd("..")
        self.assertIs(fs.rmdir("b"), True)

    def test_instances_are_separate(self):
        first, second = build("/a/"), InMemoryUnixFileSystem()
        first.cd("a")
        self.assertEqual((second.pwd(), second.ls("/")), ("/", []))

    def test_directory_made_again_is_empty_and_detached(self):
        # The new node must not share children with the one that was removed.
        fs = build("/a/b/")
        fs.touch("/a/b/f")
        fs.rm("/a/b/f")
        fs.rmdir("/a/b")
        fs.touch("/a/b")
        self.assertEqual(fs.ls("/a/b"), ["b"])
        fs.rm("/a/b")
        fs.mkdir("/a/b")
        self.assertEqual(fs.ls("/a/b"), [])

    def test_failed_recursive_mkdir_from_a_nested_directory(self):
        fs = build("/a/", "/a/f")
        fs.cd("/a")
        for path, error in (("n/m/../k", FileNotFoundError), ("../a/f/x", NotADirectoryError)):
            with self.subTest(path=path), self.assertRaises(error):
                fs.mkdir(path)
        self.assertEqual(fs.ls(), ["f"])
        self.assertEqual(fs.pwd(), "/a")

    def test_deep_path(self):
        depth = 20_000
        deep = "/d" * depth
        fs = InMemoryUnixFileSystem()
        fs.mkdir(deep)
        fs.cd(deep)
        self.assertEqual(fs.pwd(), deep)
        fs.touch("f")
        self.assertEqual(fs.ls(deep), ["f"])
        fs.cd("../" * depth)
        self.assertEqual(fs.pwd(), "/")


class ContentTests(unittest.TestCase):
    def test_write_and_read(self):
        fs = build("/d/", "/empty")
        self.assertEqual(fs.read_file("/empty"), "")
        fs.write_file("/d/f", "one")
        fs.write_file("/d/f", "two")
        self.assertEqual(fs.read_file("/d/f"), "two")

    def test_errors(self):
        fs = build("/d/", "/f")
        for path, error in (
            ("/d", IsADirectoryError),
            ("/", IsADirectoryError),
            ("/no/x", FileNotFoundError),
            ("/f/x", NotADirectoryError),
        ):
            with self.subTest(path=path):
                with self.assertRaises(error):
                    fs.read_file(path)
                with self.assertRaises(error):
                    fs.write_file(path, "x")
        with self.assertRaises(FileNotFoundError):
            fs.read_file("/no")
        with self.assertRaises(TypeError):
            fs.write_file("/new", 5)
        self.assertEqual(fs.ls("/"), ["d", "f"])


class ShellTests(unittest.TestCase):
    def test_session(self):
        shell = CommandShell()
        output = shell.run(
            [
                "mkdir /workspace/src",
                "cd workspace",
                "pwd",
                "touch src/app.py",
                "  touch   README.md  ",
                "ls",
                "ls src/app.py",
                "rmdir src",
                "rm src/app.py",
                "rmdir src",
                "write notes.txt 'two words'",
                "cat notes.txt",
                "cd",
                "pwd",
                "",
                "   ",
            ]
        )
        self.assertEqual(
            output,
            ["", "", "/workspace", "", "", "README.md\nsrc", "app.py",
             "rmdir: cannot remove", "", "", "", "two words", "", "/", "", ""],
        )

    def test_failures_are_text(self):
        shell = CommandShell(build("/d/", "/f"))
        for line, expected in (
            ("fly /d", "fly: command not found"),
            ("LS /", "LS: command not found"),
            ("mkdir", "mkdir: wrong number of arguments"),
            ("mkdir a b", "mkdir: wrong number of arguments"),
            ("pwd x", "pwd: wrong number of arguments"),
            ("ls / /", "ls: wrong number of arguments"),
            ("write f", "write: wrong number of arguments"),
            ("write f a b", "write: wrong number of arguments"),
            ("touch a b", "touch: wrong number of arguments"),
            ("rm /f /f", "rm: wrong number of arguments"),
            ("rmdir /d /d", "rmdir: wrong number of arguments"),
            ("cat /f /f", "cat: wrong number of arguments"),
            ("cd /d /d", "cd: wrong number of arguments"),
            ("ls /no", "ls: no such file or directory"),
            ("cd /f", "cd: not a directory"),
            ("touch /d", "touch: is a directory"),
            ("mkdir /f", "mkdir: already exists"),
            ("ls ''", "ls: invalid path"),
            ("rm /no", "rm: cannot remove"),
            ("ls 'open", "syntax error"),
        ):
            with self.subTest(line=line):
                self.assertEqual(shell.execute(line), expected)
        self.assertEqual(shell.file_system.ls("/"), ["d", "f"])

    def test_quotes_group_a_name(self):
        shell = CommandShell()
        shell.execute('mkdir "/my dir"')
        self.assertEqual(shell.execute("ls /"), "my dir")

    def test_uses_the_given_file_system(self):
        fs = InMemoryUnixFileSystem(mkdir_parents=False)
        shell = CommandShell(fs)
        self.assertEqual(shell.execute("mkdir /a/b"), "mkdir: no such file or directory")
        self.assertEqual(shell.execute("mkdir a"), "")
        self.assertEqual(fs.ls("/"), ["a"])


class FlatModel:
    """Brute force: one flat table from an absolute tuple of names to None or text."""

    def __init__(self, parents):
        self.parents = parents
        self.table = {(): None}  # None marks a directory.
        self.cwd = ()

    def step(self, at, name):
        if at not in self.table:
            raise FileNotFoundError
        if self.table[at] is not None:
            raise NotADirectoryError
        if name == ".":
            return at
        return at[:-1] if name == ".." else at + (name,)

    def resolve(self, path):
        at = () if path[0] == "/" else self.cwd
        for name in path.split("/"):
            if name:
                at = self.step(at, name)
        return at

    def below(self, at):
        return sorted(k[-1] for k in self.table if k and k[:-1] == at)

    def ls(self, path):
        at = self.resolve(path)
        if at not in self.table:
            raise FileNotFoundError
        return self.below(at) if self.table[at] is None else [at[-1]]

    def touch(self, path):
        at = self.resolve(path)
        if at in self.table and self.table[at] is None:
            raise IsADirectoryError
        self.table.setdefault(at, "")

    def mkdir(self, path):
        if not self.parents:
            at = self.resolve(path)
            if at in self.table:
                raise FileExistsError
            self.table[at] = None
            return
        # Work on a copy, so that an error leaves the real table alone.
        table = dict(self.table)
        at, made = (() if path[0] == "/" else self.cwd), False
        names = [name for name in path.split("/") if name]
        for index, name in enumerate(names):
            if table[at] is not None:
                raise NotADirectoryError
            if name == ".." and made:
                raise FileNotFoundError
            if name == "..":
                at = at[:-1]
            elif name != ".":
                at += (name,)
                if at not in table:
                    table[at], made = None, True
        if table[at] is not None:
            raise FileExistsError
        self.table = table

    def remove(self, path, want_file):
        try:
            at = self.resolve(path)
        except OSError:
            return False
        if at not in self.table or (self.table[at] is not None) != want_file:
            return False
        if not want_file and (self.below(at) or at in ((), self.cwd)):
            return False
        del self.table[at]
        return True

    def rm(self, path):
        return self.remove(path, True)

    def rmdir(self, path):
        return self.remove(path, False)

    def cd(self, path):
        at = self.resolve(path)
        if at not in self.table:
            raise FileNotFoundError
        if self.table[at] is not None:
            raise NotADirectoryError
        self.cwd = at


def outcome(call, path):
    try:
        return call(path)
    except OSError as error:
        return type(error)


class RandomizedTests(unittest.TestCase):
    def test_against_flat_model(self):
        rng = random.Random(20261226)
        methods = ["touch", "touch", "mkdir", "mkdir", "ls", "rm", "rmdir", "rmdir", "cd"]
        parts = ["a", "a", "b", "b", "c", ".", "..", ""]
        for trial in range(120):
            parents = trial % 2 == 0
            fs, model = InMemoryUnixFileSystem(mkdir_parents=parents), FlatModel(parents)
            for _ in range(120):
                path = "/".join(rng.choice(parts) for _ in range(rng.randint(1, 4)))
                path = rng.choice(["/", ""]) + path
                if not path:
                    continue
                method = rng.choice(methods)
                got = outcome(getattr(fs, method), path)
                want = outcome(getattr(model, method), path)
                self.assertEqual(got, want, (method, path, model.cwd))
                self.assertEqual(fs.pwd(), "/" + "/".join(model.cwd))
            for at, text in model.table.items():
                path = "/" + "/".join(at)
                if text is None:
                    self.assertEqual(fs.ls(path), model.below(at))
                else:
                    self.assertEqual(fs.read_file(path), text)


if __name__ == "__main__":
    unittest.main()
