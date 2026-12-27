import random
import time
import unittest

from solution import (
    ExtendedFileSystem,
    FileAlreadyExistsError,
    FileMissingError,
    FileSystemError,
    FolderFileSystem,
    InvalidPathError,
    PathConflictError,
    UnknownSnapshotError,
    UnknownVersionError,
    VersionConflictError,
    VersionedFileSystem,
    VersionInfo,
)

BAD_PATHS = ["", "a", "a/b", "/", "/a/", "//", "//a", "/a//b", " /a", None, 5, b"/a", ["/a"]]
BAD_NUMBERS = [0, -1, 2, 10**9, True, 1.0, "1"]
ALL_CLASSES = [VersionedFileSystem, ExtendedFileSystem, FolderFileSystem]


class BruteFileSystem:
    """Reference model: copies the whole state after every change and snapshot."""

    def __init__(self, folders=False):
        self.folders = folders
        self.live = {}
        self.log = {}  # path -> list of (action, content or None)
        self.snaps = []

    def need(self, path):
        if path not in self.live:
            raise FileMissingError(path)

    def change(self, path, action, content):
        self.live = dict(self.live)
        if content is None:
            del self.live[path]
        else:
            self.live[path] = content
        self.log.setdefault(path, []).append((action, content))
        return len(self.log[path])

    def create(self, path, content):
        if path in self.live:
            raise FileAlreadyExistsError(path)
        if self.folders:
            for other in self.live:
                if other.startswith(path + "/") or path.startswith(other + "/"):
                    raise PathConflictError(path)
        return self.change(path, "create", content)

    def update(self, path, content):
        self.need(path)
        return self.change(path, "update", content)

    def delete(self, path):
        self.need(path)
        return self.change(path, "delete", None)

    def append(self, path, text):
        self.need(path)
        return self.change(path, "append", self.live[path] + text)

    def read(self, path, version=None):
        if path not in self.log:
            raise FileMissingError(path)
        if version is None:
            self.need(path)
            return self.live[path]
        for number, (_, content) in enumerate(self.log[path], start=1):
            if number == version:
                if content is None:
                    raise FileMissingError(path)
                return content
        raise UnknownVersionError(version)

    def history(self, path):
        if path not in self.log:
            raise FileMissingError(path)
        return [(i + 1, action) for i, (action, _) in enumerate(self.log[path])]

    def restore(self, path, version):
        return self.change(path, "restore", self.read(path, version))

    def update_if(self, path, content, expected):
        self.need(path)
        self.numbered(path, expected)
        if expected != len(self.log[path]):
            raise VersionConflictError(path)
        return self.change(path, "update", content)

    def numbered(self, path, version):
        if version not in range(1, len(self.log[path]) + 1):
            raise UnknownVersionError(version)

    def snapshot(self):
        self.snaps.append(dict(self.live))
        return len(self.snaps)

    def read_at(self, path, snapshot_id):
        if path not in self.log:
            raise FileMissingError(path)
        if snapshot_id not in range(1, len(self.snaps) + 1):
            raise UnknownSnapshotError(snapshot_id)
        if path not in self.snaps[snapshot_id - 1]:
            raise FileMissingError(path)
        return self.snaps[snapshot_id - 1][path]

    def list_at(self, snapshot_id):
        if snapshot_id not in range(1, len(self.snaps) + 1):
            raise UnknownSnapshotError(snapshot_id)
        return sorted(self.snaps[snapshot_id - 1])

    def list_folder(self, path):
        prefix = "/" if path == "/" else path + "/"
        names = {p[len(prefix):].split("/")[0] for p in self.live if p.startswith(prefix)}
        if not names and path != "/":
            raise FileMissingError(path)
        return sorted(names)


def outcome(system, name, args):
    """Return the result of a call, or the type of the error it raised."""
    try:
        return getattr(system, name)(*args)
    except FileSystemError as error:
        return type(error)


class ExampleTests(unittest.TestCase):
    def test_example_1(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                fs = cls()
                self.assertEqual(fs.create("/a.txt", "one"), 1)
                self.assertEqual(fs.update("/a.txt", "two"), 2)
                self.assertEqual(fs.read("/a.txt"), "two")
                self.assertEqual(fs.read("/a.txt", 1), "one")
                with self.assertRaises(FileAlreadyExistsError):
                    fs.create("/a.txt", "x")
                self.assertEqual(fs.delete("/a.txt"), 3)
                with self.assertRaises(FileMissingError):
                    fs.read("/a.txt")
                self.assertEqual(fs.read("/a.txt", 2), "two")
                with self.assertRaises(FileMissingError):
                    fs.read("/a.txt", 3)
                self.assertEqual(fs.create("/a.txt", "new"), 4)
                self.assertEqual(
                    fs.history("/a.txt"),
                    [(1, "create"), (2, "update"), (3, "delete"), (4, "create")],
                )

    def test_example_2(self):
        fs = VersionedFileSystem()
        fs.create("/a.txt", "one")
        for version in (0, -1, 2):
            with self.subTest(version=version), self.assertRaises(UnknownVersionError):
                fs.read("/a.txt", version)
        for name, args in [("update", ("/b.txt", "x")), ("delete", ("/b.txt",)),
                           ("history", ("/b.txt",))]:
            with self.subTest(name=name), self.assertRaises(FileMissingError):
                getattr(fs, name)(*args)
        for path in ("b.txt", "/", "/b/", "/b//c"):
            with self.subTest(path=path), self.assertRaises(InvalidPathError):
                fs.create(path, "x")


class BaseTests(unittest.TestCase):
    def test_new_system_is_empty(self):
        with self.assertRaises(FileMissingError):
            VersionedFileSystem().read("/a")

    def test_bad_paths_everywhere(self):
        fs = ExtendedFileSystem()
        fs.snapshot()
        calls = [("create", ("x",)), ("update", ("x",)), ("read", ()), ("read", (1,)),
                 ("delete", ()), ("history", ()), ("append", ("x",)), ("restore", (1,)),
                 ("update_if", ("x", 1)), ("read_at", (1,))]
        for path in BAD_PATHS:
            for name, rest in calls:
                with self.subTest(path=path, name=name):
                    with self.assertRaises(InvalidPathError):
                        getattr(fs, name)(path, *rest)
        self.assertTrue(issubclass(InvalidPathError, ValueError))

    def test_bad_version_numbers(self):
        fs = VersionedFileSystem()
        fs.create("/a", "x")
        for number in BAD_NUMBERS:
            with self.subTest(number=number), self.assertRaises(ValueError):
                fs.read("/a", number)

    def test_never_used_path_wins_over_bad_version(self):
        with self.assertRaises(FileMissingError):
            VersionedFileSystem().read("/a", -1)

    def test_empty_content_is_a_real_file(self):
        fs = VersionedFileSystem()
        fs.create("/a", "")
        self.assertEqual(fs.read("/a"), "")
        self.assertEqual(fs.read("/a", 1), "")
        with self.assertRaises(FileAlreadyExistsError):
            fs.create("/a", "x")
        self.assertEqual(fs.update("/a", ""), 2)

    def test_content_type(self):
        fs = ExtendedFileSystem()
        fs.create("/a", "x")
        for bad in (None, b"x", 3):
            for name, args in [("create", ("/b", bad)), ("update", ("/a", bad)),
                               ("append", ("/a", bad)), ("update_if", ("/a", bad, 1))]:
                with self.subTest(bad=bad, name=name), self.assertRaises(TypeError):
                    getattr(fs, name)(*args)
        self.assertEqual(fs.history("/a"), [(1, "create")])
        with self.assertRaises(FileMissingError):
            fs.history("/b")

    def test_failed_calls_change_nothing(self):
        fs = VersionedFileSystem()
        fs.create("/a", "x")
        fs.delete("/a")
        for name, args in [("update", ("/a", "y")), ("delete", ("/a",)), ("read", ("/a",))]:
            with self.subTest(name=name), self.assertRaises(FileMissingError):
                getattr(fs, name)(*args)
        self.assertEqual(fs.history("/a"), [(1, "create"), (2, "delete")])
        self.assertEqual(fs.create("/a", "z"), 3)

    def test_versions_belong_to_one_path(self):
        fs = VersionedFileSystem()
        fs.create("/a", "1")
        fs.update("/a", "2")
        self.assertEqual(fs.create("/A", "other"), 1)
        self.assertEqual(fs.read("/A"), "other")
        self.assertEqual(fs.read("/a"), "2")

    def test_base_allows_file_below_file(self):
        fs = VersionedFileSystem()
        fs.create("/a", "1")
        fs.create("/a/b", "2")
        self.assertEqual((fs.read("/a"), fs.read("/a/b")), ("1", "2"))

    def test_unusual_names_are_plain_names(self):
        names = ["/.", "/..", "/ ", "/a ", "/a", "/\u00e9", "/e\u0301", "/a\n", "/\\"]
        for cls in ALL_CLASSES:
            fs = cls()
            for name in names:
                self.assertEqual(fs.create(name, name), 1, (cls.__name__, name))
            for name in names:
                self.assertEqual(fs.read(name), name, (cls.__name__, name))

    def test_history_is_a_separate_list(self):
        fs = VersionedFileSystem()
        fs.create("/a", "1")
        listed = fs.history("/a")
        self.assertEqual(listed[0], VersionInfo(version=1, action="create"))
        listed.clear()
        self.assertEqual(len(fs.history("/a")), 1)

    def test_systems_are_independent(self):
        first, second = VersionedFileSystem(), VersionedFileSystem()
        first.create("/a", "1")
        with self.assertRaises(FileMissingError):
            second.read("/a")


class SnapshotTests(unittest.TestCase):
    def test_boundary_before_and_after(self):
        fs = ExtendedFileSystem()
        self.assertEqual(fs.snapshot(), 1)
        fs.create("/a", "one")
        self.assertEqual(fs.snapshot(), 2)
        fs.update("/a", "two")
        fs.create("/b", "b")
        self.assertEqual(fs.snapshot(), 3)
        self.assertEqual(fs.snapshot(), 4)
        fs.delete("/a")
        self.assertEqual(fs.snapshot(), 5)
        with self.assertRaises(FileMissingError):
            fs.read_at("/a", 1)
        self.assertEqual(fs.read_at("/a", 2), "one")
        self.assertEqual(fs.read_at("/a", 3), "two")
        self.assertEqual(fs.read_at("/a", 4), "two")
        with self.assertRaises(FileMissingError):
            fs.read_at("/a", 5)
        self.assertEqual([fs.list_at(i) for i in range(1, 6)],
                         [[], ["/a"], ["/a", "/b"], ["/a", "/b"], ["/b"]])

    def test_snapshot_between_delete_and_new_create(self):
        fs = ExtendedFileSystem()
        fs.create("/a", "old")
        fs.delete("/a")
        gone = fs.snapshot()
        fs.create("/a", "new")
        back = fs.snapshot()
        fs.restore("/a", 1)
        with self.assertRaises(FileMissingError):
            fs.read_at("/a", gone)
        self.assertEqual(fs.list_at(gone), [])
        self.assertEqual(fs.read_at("/a", back), "new")
        self.assertEqual(fs.read("/a"), "old")

    def test_empty_file_is_in_the_snapshot(self):
        fs = ExtendedFileSystem()
        fs.create("/a", "")
        fs.snapshot()
        self.assertEqual(fs.read_at("/a", 1), "")
        self.assertEqual(fs.list_at(1), ["/a"])

    def test_bad_snapshot_ids(self):
        fs = ExtendedFileSystem()
        fs.create("/a", "x")
        with self.assertRaises(UnknownSnapshotError):
            fs.list_at(1)
        fs.snapshot()
        for number in BAD_NUMBERS + [None]:
            with self.subTest(number=number):
                with self.assertRaises(UnknownSnapshotError):
                    fs.read_at("/a", number)
                with self.assertRaises(ValueError):
                    fs.list_at(number)


class AppendRestoreGuardTests(unittest.TestCase):
    def test_append(self):
        fs = ExtendedFileSystem()
        with self.assertRaises(FileMissingError):
            fs.append("/a", "x")
        fs.create("/a", "x")
        self.assertEqual(fs.append("/a", "y"), 2)
        self.assertEqual(fs.append("/a", ""), 3)
        self.assertEqual([fs.read("/a", v) for v in (1, 2, 3)], ["x", "xy", "xy"])
        self.assertEqual(fs.history("/a")[1], (2, "append"))

    def test_restore(self):
        fs = ExtendedFileSystem()
        fs.create("/a", "one")
        fs.update("/a", "two")
        self.assertEqual(fs.restore("/a", 1), 3)
        self.assertEqual(fs.read("/a"), "one")
        self.assertEqual(fs.read("/a", 2), "two")
        self.assertEqual(fs.restore("/a", 3), 4)
        fs.delete("/a")
        with self.assertRaises(FileMissingError):
            fs.restore("/a", 5)
        self.assertEqual(fs.restore("/a", 2), 6)
        self.assertEqual(fs.read("/a"), "two")
        self.assertEqual(fs.history("/a")[-1], (6, "restore"))

    def test_restore_bad_numbers(self):
        fs = ExtendedFileSystem()
        with self.assertRaises(FileMissingError):
            fs.restore("/a", 1)
        fs.create("/a", "x")
        for number in BAD_NUMBERS + [None]:
            with self.subTest(number=number), self.assertRaises(UnknownVersionError):
                fs.restore("/a", number)
        self.assertEqual(len(fs.history("/a")), 1)

    def test_update_if(self):
        fs = ExtendedFileSystem()
        fs.create("/a", "one")
        self.assertEqual(fs.update_if("/a", "two", 1), 2)
        with self.assertRaises(VersionConflictError):
            fs.update_if("/a", "lost", 1)
        for number in (0, -1, 3, True, None):
            with self.subTest(number=number), self.assertRaises(UnknownVersionError):
                fs.update_if("/a", "x", number)
        self.assertEqual(fs.read("/a"), "two")
        self.assertEqual(fs.history("/a"), [(1, "create"), (2, "update")])
        fs.delete("/a")
        with self.assertRaises(FileMissingError):
            fs.update_if("/a", "x", 3)


class FolderTests(unittest.TestCase):
    def test_listing(self):
        fs = FolderFileSystem()
        self.assertEqual(fs.list_folder("/"), [])
        fs.create("/docs/b.txt", "b")
        fs.create("/docs/a/deep.txt", "d")
        fs.create("/top", "t")
        self.assertEqual(fs.list_folder("/"), ["docs", "top"])
        self.assertEqual(fs.list_folder("/docs"), ["a", "b.txt"])
        for path in ("/top", "/none", "/docs/none", "/top/x"):
            with self.subTest(path=path), self.assertRaises(FileMissingError):
                fs.list_folder(path)
        for path in ("", "docs", "/docs/", "//", None):
            with self.subTest(path=path), self.assertRaises(InvalidPathError):
                fs.list_folder(path)

    def test_conflicts(self):
        fs = FolderFileSystem()
        fs.create("/a/b", "x")
        with self.assertRaises(PathConflictError):
            fs.create("/a", "y")
        with self.assertRaises(PathConflictError):
            fs.create("/a/b/c/d", "y")
        self.assertEqual(fs.create("/ab", "z"), 1)
        self.assertEqual(fs.list_folder("/"), ["a", "ab"])
        self.assertEqual(fs.list_folder("/a"), ["b"])
        with self.assertRaises(FileMissingError):
            fs.history("/a")

    def test_folder_ends_with_its_last_file(self):
        fs = FolderFileSystem()
        fs.create("/a/b/c", "1")
        fs.create("/a/d", "2")
        fs.delete("/a/b/c")
        self.assertEqual(fs.list_folder("/a"), ["d"])
        with self.assertRaises(FileMissingError):
            fs.list_folder("/a/b")
        fs.delete("/a/d")
        self.assertEqual(fs.list_folder("/"), [])
        self.assertEqual(fs.create("/a", "now a file"), 1)
        self.assertEqual(fs.read("/a/b/c", 1), "1")

    def test_failed_create_leaves_no_folder(self):
        fs = FolderFileSystem()
        with self.assertRaises(TypeError):
            fs.create("/x/y", None)
        with self.assertRaises(InvalidPathError):
            fs.create("/", "x")
        self.assertEqual(fs.list_folder("/"), [])

    def test_very_deep_path(self):
        fs = FolderFileSystem()
        deep = "/d" * 20000
        fs.create(deep, "x")
        self.assertEqual(fs.list_folder("/d" * 19999), ["d"])
        fs.delete(deep)
        self.assertEqual(fs.list_folder("/"), [])


class RandomTests(unittest.TestCase):
    PATHS = ["/a", "/b", "/a/b", "/a/c", "/a/b/c", "/ab", "/b/a"]

    def random_call(self, rng, brute, names):
        name = rng.choice(names)
        path = rng.choice(self.PATHS)
        text = rng.choice(["", "x", "yy", "zzz"])
        version = rng.randint(-1, len(brute.log.get(path, [])) + 1)
        snap = rng.randint(-1, len(brute.snaps) + 1)
        args = {
            "create": (path, text), "update": (path, text), "delete": (path,),
            "append": (path, text), "read": (path, rng.choice([None, version])),
            "history": (path,), "restore": (path, version),
            "update_if": (path, text, version), "snapshot": (),
            "read_at": (path, snap), "list_at": (snap,),
            "list_folder": (rng.choice(self.PATHS + ["/"]),),
        }[name]
        return name, args

    def check(self, make, folders, extra, seed):
        rng = random.Random(seed)
        names = ["create", "create", "update", "delete", "read", "history"] + extra
        for trial in range(250):
            fs, brute = make(), BruteFileSystem(folders)
            for step in range(60):
                name, args = self.random_call(rng, brute, names)
                self.assertEqual(outcome(fs, name, args), outcome(brute, name, args),
                                 (trial, step, name, args))

    def test_base(self):
        self.check(VersionedFileSystem, False, [], 9)

    def test_extended(self):
        self.check(ExtendedFileSystem, False,
                   ["append", "restore", "update_if", "snapshot", "read_at", "read_at", "list_at"], 10)

    def test_folders(self):
        self.check(FolderFileSystem, True, ["delete", "list_folder", "list_folder"], 11)


class SpeedTests(unittest.TestCase):
    def test_many_versions_of_a_large_file(self):
        count = 50000
        fs = ExtendedFileSystem()
        big = "x" * 100000
        start = time.perf_counter()
        fs.create("/a", big)
        for _ in range(count):
            fs.update("/a", big)
            fs.snapshot()
        for number in range(1, count + 1):
            self.assertIs(type(fs.read("/a", number)), str)
            self.assertEqual(len(fs.read_at("/a", number)), 100000)
        # The limit is loose. Work that grows with the number of
        # versions, or copies of the content, would exceed it.
        self.assertLess(time.perf_counter() - start, 8)


if __name__ == "__main__":
    unittest.main()
