import random
import unittest

from solution import (
    ExtendedPathStore,
    InvalidPathError,
    NotLeafError,
    PathExistsError,
    PathKeyValueStore,
    PathNotFoundError,
    PathStoreError,
    RootDeletionError,
)

BAD_PATHS = ["", "a", "a/b", "/a/", "//", "//a", "/a//b", " /a", None, 5, b"/a", ["/"]]


class BruteStore:
    """Reference model: a flat dict of full paths, with scans over all keys."""

    def __init__(self):
        self.data = {"/": "root"}

    @staticmethod
    def parent(path):
        return path[: path.rfind("/")] or "/"

    def below(self, path):
        prefix = "/" if path == "/" else path + "/"
        return [p for p in self.data if p != path and p.startswith(prefix)]

    def need(self, path):
        if path not in self.data:
            raise PathNotFoundError(path)

    def create(self, path, value):
        if path in self.data:
            raise PathExistsError(path)
        self.need(self.parent(path))
        self.data[path] = value
        return "OK"

    def set(self, path, value):
        self.need(path)
        self.data[path] = value
        return "OK"

    def upsert(self, path, value):
        if path != "/":
            self.need(self.parent(path))
        self.data[path] = value
        return "OK"

    def get(self, path):
        self.need(path)
        return self.data[path]

    def remove(self, path):
        if path == "/":
            raise RootDeletionError(path)
        self.need(path)
        if self.below(path):
            raise NotLeafError(path)
        del self.data[path]
        return "OK"

    def list_children(self, path):
        self.need(path)
        return sorted(p[p.rfind("/") + 1:] for p in self.below(path) if self.parent(p) == path)

    def create_with_parents(self, path, value, parent_value=""):
        if path in self.data:
            raise PathExistsError(path)
        above = self.parent(path)
        while above not in self.data:
            self.data[above] = parent_value
            above = self.parent(above)
        self.data[path] = value
        return "OK"

    def delete_subtree(self, path):
        if path == "/":
            raise RootDeletionError(path)
        self.need(path)
        for p in self.below(path) + [path]:
            del self.data[p]
        return "OK"


def outcome(store, name, args):
    """Return the result of a call, or the class of the store error it raised."""
    try:
        return ("ok", getattr(store, name)(*args))
    except PathStoreError as error:
        return ("error", type(error))


class ExampleTests(unittest.TestCase):
    def test_example_1(self):
        s = PathKeyValueStore()
        self.assertEqual(s.get("/"), "root")
        s.create("/a", "1")
        s.create("/a/b", "2")
        self.assertEqual(s.get("/a/b"), "2")
        s.set("/a", "9")
        self.assertEqual(s.get("/a"), "9")
        with self.assertRaises(NotLeafError):
            s.remove("/a")
        self.assertEqual(s.get("/a"), "9")
        self.assertEqual(s.get("/a/b"), "2")
        s.remove("/a/b")
        s.remove("/a")
        with self.assertRaises(PathNotFoundError):
            s.get("/a")

    def test_example_2(self):
        with self.assertRaises(PathNotFoundError):
            PathKeyValueStore().create("/x/y", "1")
        with self.assertRaises(PathExistsError):
            PathKeyValueStore().create("/", "1")
        with self.assertRaises(RootDeletionError):
            PathKeyValueStore().remove("/")
        for path in ["a", "", "/a/", "//a"]:
            with self.subTest(path=path), self.assertRaises(InvalidPathError):
                PathKeyValueStore().get(path)


    def test_cases_the_source_suggests(self):
        s = PathKeyValueStore()
        with self.assertRaises(PathNotFoundError):
            s.create("/a/b", "1")
        with self.assertRaises(PathNotFoundError):
            s.set("/a", "1")
        with self.assertRaises(PathNotFoundError):
            s.get("/a")
        s.create("/a", "1")
        s.create("/a/b", "2")
        with self.assertRaises(NotLeafError):
            s.remove("/a")
        with self.assertRaises(RootDeletionError):
            s.remove("/")


class BaseTests(unittest.TestCase):
    def test_successful_changes_return_ok(self):
        s = PathKeyValueStore()
        self.assertEqual(s.create("/a", "1"), "OK")
        self.assertEqual(s.set("/a", "2"), "OK")
        self.assertEqual(s.set("/", "r"), "OK")
        self.assertEqual(s.remove("/a"), "OK")

    def test_delete_is_the_same_operation_as_remove(self):
        s = PathKeyValueStore()
        s.create("/a", "1")
        s.create("/a/b", "2")
        with self.assertRaises(NotLeafError):
            s.delete("/a")
        with self.assertRaises(RootDeletionError):
            s.delete("/")
        self.assertEqual(s.delete("/a/b"), "OK")
        with self.assertRaises(PathNotFoundError):
            s.get("/a/b")

    def test_invalid_paths_fail_in_every_operation(self):
        calls = [
            ("create", (1,)), ("set", (1,)), ("get", ()), ("remove", ()), ("delete", ()),
            ("upsert", (1,)),
            ("list_children", ()), ("create_with_parents", (1,)), ("delete_subtree", ()),
        ]
        for name, rest in calls:
            for path in BAD_PATHS:
                s = ExtendedPathStore()
                s.create("/a", 0)
                with self.subTest(name=name, path=path):
                    with self.assertRaises(InvalidPathError):
                        getattr(s, name)(path, *rest)
                    self.assertEqual(s.list_children("/"), ["a"])
                    self.assertEqual(s.list_children("/a"), [])

    def test_error_types(self):
        self.assertTrue(issubclass(InvalidPathError, ValueError))
        for kind in (InvalidPathError, PathNotFoundError, PathExistsError,
                     NotLeafError, RootDeletionError):
            self.assertTrue(issubclass(kind, PathStoreError))

    def test_duplicate_create_keeps_value_and_children(self):
        s = PathKeyValueStore()
        s.create("/a", "old")
        s.create("/a/b", "child")
        with self.assertRaises(PathExistsError):
            s.create("/a", "new")
        self.assertEqual(s.get("/a"), "old")
        self.assertEqual(s.get("/a/b"), "child")

    def test_failed_create_adds_no_parent(self):
        s = PathKeyValueStore()
        with self.assertRaises(PathNotFoundError):
            s.create("/x/y", 1)
        with self.assertRaises(PathNotFoundError):
            s.get("/x")

    def test_missing_paths(self):
        s = PathKeyValueStore()
        s.create("/a", 1)
        for path in ["/b", "/a/b", "/a/b/c", "/A", "/aa"]:
            with self.subTest(path=path):
                with self.assertRaises(PathNotFoundError):
                    s.get(path)
                with self.assertRaises(PathNotFoundError):
                    s.set(path, 2)
                with self.assertRaises(PathNotFoundError):
                    s.remove(path)
                with self.assertRaises(PathNotFoundError):
                    s.get(path)

    def test_root_can_be_set_but_not_deleted(self):
        s = PathKeyValueStore()
        s.set("/", "new")
        self.assertEqual(s.get("/"), "new")
        s.create("/a", 1)
        with self.assertRaises(RootDeletionError):
            s.remove("/")
        self.assertEqual(s.get("/"), "new")
        self.assertEqual(PathKeyValueStore().get("/"), "root")

    def test_set_keeps_children(self):
        s = PathKeyValueStore()
        s.create("/a", 1)
        s.create("/a/b", 2)
        s.set("/a", 3)
        self.assertEqual(s.get("/a/b"), 2)

    def test_falsy_values_are_real_values(self):
        s = PathKeyValueStore()
        for i, value in enumerate([None, "", 0, False, []]):
            path = f"/k{i}"
            s.create(path, value)
            self.assertIs(s.get(path), value)
            with self.assertRaises(PathExistsError):
                s.create(path, 1)
            s.create(path + "/child", value)
            self.assertIs(s.get(path + "/child"), value)

    def test_shared_name_prefix_is_not_a_child(self):
        s = PathKeyValueStore()
        s.create("/a", 1)
        s.create("/ab", 2)
        s.remove("/a")
        self.assertEqual(s.get("/ab"), 2)

    def test_same_name_in_two_places(self):
        s = PathKeyValueStore()
        for path, value in [("/a", 1), ("/b", 2), ("/a/x", 3), ("/b/x", 4), ("/a/x/a", 5)]:
            s.create(path, value)
        s.remove("/b/x")
        self.assertEqual([s.get("/a/x"), s.get("/a/x/a"), s.get("/a")], [3, 5, 1])

    def test_unusual_names(self):
        s = PathKeyValueStore()
        names = [".", "..", " ", "a b", "é", "\u0663", "\n", "-1", "0", "\\"]
        for i, name in enumerate(names):
            s.create("/" + name, i)
        for i, name in enumerate(names):
            self.assertEqual(s.get("/" + name), i)

    def test_recreate_after_delete_is_fresh(self):
        s = PathKeyValueStore()
        s.create("/a", 1)
        s.remove("/a")
        s.create("/a", 2)
        self.assertEqual(s.get("/a"), 2)
        with self.assertRaises(PathNotFoundError):
            s.remove("/a/b")
        s.remove("/a")

    def test_stores_are_independent(self):
        first, second = PathKeyValueStore(), PathKeyValueStore()
        first.create("/a", 1)
        with self.assertRaises(PathNotFoundError):
            second.get("/a")


    def test_similar_looking_names_stay_apart(self):
        s = PathKeyValueStore()
        # A composed letter, the same letter in two parts, and a fullwidth slash.
        names = ["\u00e9", "e\u0301", "e", "a\uff0fb", "\x00"]
        for i, name in enumerate(names):
            s.create("/" + name, i)
        self.assertEqual([s.get("/" + name) for name in names], [0, 1, 2, 3, 4])
        with self.assertRaises(PathNotFoundError):
            s.get("/a")

    def test_node_turns_into_a_leaf_only_after_its_last_child_goes(self):
        s = PathKeyValueStore()
        for path in ["/a", "/a/a", "/a/b"]:
            s.create(path, None)
        for child in ["/a/a", "/a/b"]:
            with self.assertRaises(NotLeafError):
                s.remove("/a")
            s.remove(child)
        s.remove("/a")
        with self.assertRaises(PathNotFoundError):
            s.create("/a/a", 1)


class AdversarialTests(unittest.TestCase):
    def test_missing_deeper_name_does_not_fall_back_to_its_parent(self):
        s = PathKeyValueStore()
        s.create("/a", "1")
        s.create("/a/a", "2")
        for name, rest in [("get", ()), ("set", ("x",)), ("remove", ())]:
            with self.subTest(name=name), self.assertRaises(PathNotFoundError):
                getattr(s, name)("/a/a/a", *rest)
        self.assertEqual([s.get("/a"), s.get("/a/a")], ["1", "2"])

    def test_create_with_parents_matches_names_by_position(self):
        s = ExtendedPathStore()
        s.create_with_parents("/x/a", "old")
        s.create_with_parents("/a/x", "new", "dir")
        self.assertEqual(s.list_children("/"), ["a", "x"])
        self.assertEqual([s.get("/a"), s.get("/a/x"), s.get("/x/a")], ["dir", "new", "old"])


class VariantTests(unittest.TestCase):
    def test_list_children(self):
        s = ExtendedPathStore()
        self.assertEqual(s.list_children("/"), [])
        for path in ["/b", "/a", "/c", "/a/z", "/a/y", "/a/y/deep"]:
            s.create(path, 0)
        self.assertEqual(s.list_children("/"), ["a", "b", "c"])
        self.assertEqual(s.list_children("/a"), ["y", "z"])
        self.assertEqual(s.list_children("/b"), [])
        s.list_children("/").append("fake")
        self.assertEqual(s.list_children("/"), ["a", "b", "c"])
        with self.assertRaises(PathNotFoundError):
            s.list_children("/nope")

    def test_create_with_parents(self):
        s = ExtendedPathStore()
        s.create("/a", "keep")
        s.create_with_parents("/a/b/c/d", "leaf", "dir")
        self.assertEqual(
            [s.get(p) for p in ["/", "/a", "/a/b", "/a/b/c", "/a/b/c/d"]],
            ["root", "keep", "dir", "dir", "leaf"],
        )
        s.create_with_parents("/x/y", 1)
        self.assertEqual([s.get("/x"), s.get("/x/y")], ["", 1])
        for path in ["/", "/a", "/a/b", "/a/b/c/d"]:
            before = s.get(path)
            with self.assertRaises(PathExistsError):
                s.create_with_parents(path, "no", "no")
            self.assertEqual(s.get(path), before)

    def test_delete_subtree(self):
        s = ExtendedPathStore()
        s.create_with_parents("/a/b/c", 1)
        s.create("/a/d", 2)
        s.create("/ab", 3)
        s.delete_subtree("/a/b")
        self.assertEqual(s.list_children("/a"), ["d"])
        s.delete_subtree("/a/d")
        self.assertEqual(s.list_children("/a"), [])
        with self.assertRaises(PathNotFoundError):
            s.delete_subtree("/a/b")
        s.create("/a/b", 4)
        with self.assertRaises(PathNotFoundError):
            s.get("/a/b/c")
        s.delete_subtree("/a")
        self.assertEqual(s.list_children("/"), ["ab"])
        with self.assertRaises(RootDeletionError):
            s.delete_subtree("/")
        self.assertEqual(s.get("/ab"), 3)

    def test_very_deep_path(self):
        s = ExtendedPathStore()
        path = "/a" * 50_000
        s.create_with_parents(path, "deep")
        self.assertEqual(s.get(path), "deep")
        s.create(path + "/b", 1)
        with self.assertRaises(NotLeafError):
            s.remove(path)
        s.remove(path + "/b")
        s.remove(path)
        s.delete_subtree("/a")
        self.assertEqual(s.list_children("/"), [])

    def test_wide_parent(self):
        s = ExtendedPathStore()
        for i in range(20_000):
            s.create(f"/{i}", i)
        for i in range(20_000):
            self.assertEqual(s.get(f"/{i}"), i)
            s.remove(f"/{i}")
        self.assertEqual(s.list_children("/"), [])


class UpsertTests(unittest.TestCase):
    def test_upsert_adds_then_replaces_and_keeps_children(self):
        s = ExtendedPathStore()
        self.assertEqual(s.upsert("/a", "1"), "OK")
        self.assertEqual(s.get("/a"), "1")
        s.create("/a/b", "2")
        self.assertEqual(s.upsert("/a", "3"), "OK")
        self.assertEqual([s.get("/a"), s.get("/a/b")], ["3", "2"])
        self.assertEqual(s.upsert("/", "r"), "OK")
        self.assertEqual(s.get("/"), "r")
        self.assertEqual(s.list_children("/"), ["a"])

    def test_upsert_needs_the_parent(self):
        s = ExtendedPathStore()
        with self.assertRaises(PathNotFoundError):
            s.upsert("/x/y", "1")
        self.assertEqual(s.list_children("/"), [])

    def test_variants_return_ok(self):
        s = ExtendedPathStore()
        self.assertEqual(s.create_with_parents("/a/b", "1"), "OK")
        self.assertEqual(s.delete_subtree("/a"), "OK")


class RandomizedTests(unittest.TestCase):
    def run_against_brute(self, seed, operations, steps):
        rng = random.Random(seed)
        ours, brute = ExtendedPathStore(), BruteStore()
        for step in range(steps):
            depth = rng.choice([0, 1, 1, 2, 2, 3, 3, 4])
            path = "/" + "/".join(rng.choice(["a", "b", "ab"]) for _ in range(depth))
            name = rng.choice(operations)
            if name in ("create", "set", "upsert"):
                args = (path, step)
            elif name == "create_with_parents":
                args = (path, step, -step)
            else:
                args = (path,)
            self.assertEqual(outcome(ours, name, args), outcome(brute, name, args),
                             (seed, step, name, args))
            if step % 20 == 0:
                for known, value in brute.data.items():
                    self.assertEqual(ours.get(known), value)
                    self.assertEqual(ours.list_children(known), brute.list_children(known))

    def test_base_operations(self):
        for seed in range(60):
            self.run_against_brute(seed, ["create", "create", "create", "set", "get", "remove"], 300)

    def test_all_operations(self):
        operations = ["create", "create", "set", "get", "remove", "list_children",
                      "create_with_parents", "delete_subtree", "upsert"]
        for seed in range(100, 160):
            self.run_against_brute(seed, operations, 300)


if __name__ == "__main__":
    unittest.main()
