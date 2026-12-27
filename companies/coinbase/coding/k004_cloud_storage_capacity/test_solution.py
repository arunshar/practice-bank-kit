import random
import unittest

from solution import CloudStorage, LeveledCloudStorage

ADMIN = "admin"
SUFFIX = ".compressed"


class SlowStorage:
    """Reference: one flat list of [name, size, owner], with every total recomputed."""

    def __init__(self):
        self.rows = []
        self.caps = {}

    def find(self, name):
        return next((r for r in self.rows if r[0] == name), None)

    def left(self, user):
        return self.caps[user] - sum(r[1] for r in self.rows if r[2] == user)

    def add_user(self, user, capacity):
        if user == "admin" or user in self.caps:
            return False
        self.caps[user] = capacity
        return True

    def add_file_by(self, user, name, size):
        if user not in self.caps or self.find(name) or self.left(user) < size:
            return None
        self.rows.append([name, size, user])
        return self.left(user)

    def add_file(self, name, size):
        if self.find(name):
            return False
        self.rows.append([name, size, "admin"])
        return True

    def copy_file(self, source, target):
        row = self.find(source)
        if not row or self.find(target) or (row[2] != "admin" and self.left(row[2]) < row[1]):
            return False
        self.rows.append([target, row[1], row[2]])
        return True

    def get_file_size(self, name):
        row = self.find(name)
        return row[1] if row else None

    def find_file(self, prefix, suffix):
        rows = [r for r in self.rows
                if r[0][:len(prefix)] == prefix and r[0][max(0, len(r[0]) - len(suffix)):] == suffix]
        rows.sort(key=lambda r: r[0])
        rows.sort(key=lambda r: r[1], reverse=True)  # stable, so names stay ascending
        return ["%s(%d)" % (r[0], r[1]) for r in rows]

    def update_capacity(self, user, capacity):
        if user not in self.caps:
            return None
        self.caps[user] = capacity
        count = 0
        while self.left(user) < 0:
            mine = [r for r in self.rows if r[2] == user]
            top = max(r[1] for r in mine)
            name = min(r[0] for r in mine if r[1] == top)
            self.rows.remove(self.find(name))
            count += 1
        return count

    def compress_file(self, user, name):
        row = self.find(name)
        if user not in self.caps or not row or row[2] != user or name[-11:] == ".compressed":
            return None
        if self.find(name + ".compressed"):
            return None
        row[0], row[1] = name + ".compressed", row[1] // 2
        return self.left(user)

    def decompress_file(self, user, name):
        row = self.find(name)
        if user not in self.caps or not row or row[2] != user or name[-11:] != ".compressed":
            return None
        if len(name) == 11 or self.find(name[:-11]):
            return None
        before = list(row)
        row[0], row[1] = name[:-11], row[1] * 2
        if self.left(user) < 0:
            row[:] = before
            return None
        return self.left(user)


class ScriptCase(unittest.TestCase):
    def check(self, script, storage=None):
        """Each script line is (method name, arguments, expected result)."""
        storage = CloudStorage() if storage is None else storage
        for step, (method, args, expected) in enumerate(script):
            with self.subTest(step=step, method=method, args=args):
                got = getattr(storage, method)(*args)
                self.assertEqual(got, expected)
                self.assertIs(type(got), type(expected))  # keeps 0, False and None apart
        return storage


class TestExamples(ScriptCase):
    def test_example_1_source_calls(self):
        self.check([
            ("add_user", ("user1", 1000), True),
            ("add_user", ("user2", 500), True),
            ("compress_file", ("user1", "photo.png"), None),
            ("update_capacity", ("user1", 400), 0),
            ("decompress_file", ("user1", "photo.png.compressed"), None),
        ])

    def test_example_2_photo_survives(self):
        self.check([
            ("add_user", ("user1", 1000), True),
            ("add_user", ("user2", 500), True),
            ("add_file_by", ("user1", "photo.png", 600), 400),
            ("compress_file", ("user1", "photo.png"), 700),
            ("get_file_size", ("photo.png",), None),
            ("get_file_size", ("photo.png.compressed",), 300),
            ("update_capacity", ("user1", 400), 0),
            ("decompress_file", ("user1", "photo.png.compressed"), None),
            ("update_capacity", ("user1", 600), 0),
            ("decompress_file", ("user1", "photo.png.compressed"), 0),
            ("get_file_size", ("photo.png",), 600),
        ])

    def test_example_3_deletion_order(self):
        s = self.check([
            ("add_user", ("ana", 100), True),
            ("add_file_by", ("ana", "c", 20), 80),
            ("add_file_by", ("ana", "b", 20), 60),
            ("add_file_by", ("ana", "d", 30), 30),
            ("compress_file", ("ana", "d"), 45),
            ("update_capacity", ("ana", 55), 0),
            ("update_capacity", ("ana", 54), 1),
        ])
        self.check([
            ("get_file_size", ("b",), None),
            ("get_file_size", ("c",), 20),
            ("get_file_size", ("d.compressed",), 15),
            ("update_capacity", ("ana", 0), 2),
        ], s)

    def test_example_4_existence_and_ownership(self):
        self.check([
            ("add_user", ("ana", 100), True),
            ("add_user", ("ana", 500), False),
            ("add_user", ("bo", 100), True),
            ("add_file_by", ("ana", "x", 60), 40),
            ("add_file_by", ("ana", "y", 41), None),
            ("add_file_by", ("cy", "y", 1), None),
            ("add_file_by", ("bo", "x", 1), None),
            ("compress_file", ("bo", "x"), None),
            ("compress_file", ("ana", "x"), 70),
            ("compress_file", ("ana", "x.compressed"), None),
            ("add_file_by", ("bo", "x", 5), 95),
            ("decompress_file", ("bo", "x.compressed"), None),
            ("decompress_file", ("ana", "x.compressed"), None),
            ("decompress_file", ("bo", "x"), None),
            ("get_file_size", ("x",), 5),
            ("get_file_size", ("x.compressed",), 30),
            ("update_capacity", ("cy", 5), None),
        ])

    def test_example_5_wider_version(self):
        self.check([
            ("add_file", ("/docs/a.txt", 30), True),
            ("add_file", ("/docs/a.txt", 8), False),
            ("copy_file", ("/docs/a.txt", "/docs/b.txt"), True),
            ("copy_file", ("/docs/none", "/docs/c.txt"), False),
            ("add_user", ("ana", 100), True),
            ("add_file_by", ("ana", "/docs/x.txt", 40), 60),
            ("copy_file", ("/docs/x.txt", "/docs/y.txt"), True),
            ("copy_file", ("/docs/x.txt", "/docs/z.txt"), False),
            ("compress_file", ("ana", "/docs/y.txt"), 40),
            ("find_file", ("/docs/", ".txt"),
             ["/docs/x.txt(40)", "/docs/a.txt(30)", "/docs/b.txt(30)"]),
            ("find_file", ("/img", ".txt"), []),
        ], LeveledCloudStorage())


class TestCapacity(ScriptCase):
    def test_upload_at_the_exact_limit(self):
        self.check([
            ("add_user", ("ana", 10), True), ("add_file_by", ("ana", "a", 11), None),
            ("add_file_by", ("ana", "a", 10), 0), ("add_file_by", ("ana", "b", 1), None),
            ("add_file_by", ("ana", "zero", 0), 0),
        ])

    def test_eviction_stops_as_soon_as_the_rest_fit(self):
        self.check([
            ("add_user", ("ana", 20), True), ("add_file_by", ("ana", "big", 10), 10),
            ("add_file_by", ("ana", "mid", 6), 4), ("add_file_by", ("ana", "low", 4), 0),
            ("update_capacity", ("ana", 19), 1),  # one small deletion would do, but big goes
            ("get_file_size", ("big",), None), ("get_file_size", ("mid",), 6),
            ("get_file_size", ("low",), 4), ("add_file_by", ("ana", "big", 9), 0),
        ])

    def test_empty_files_survive_and_other_users_are_untouched(self):
        self.check([
            ("add_user", ("ana", 50), True), ("add_user", ("bo", 90), True),
            ("add_file_by", ("ana", "a", 50), 0), ("add_file_by", ("ana", "zero", 0), 0),
            ("add_file_by", ("bo", "b", 90), 0), ("update_capacity", ("ana", 0), 1),
            ("get_file_size", ("zero",), 0), ("get_file_size", ("b",), 90),
            ("update_capacity", ("ana", 3), 0), ("add_file_by", ("ana", "a", 3), 0),
        ])

    def test_no_files(self):
        self.check([("add_user", ("ana", 0), True), ("update_capacity", ("ana", 0), 0),
                    ("update_capacity", ("ana", 7), 0), ("add_file_by", ("ana", "a", 7), 0)])

    def test_largest_reported_scale(self):
        s = CloudStorage()
        s.add_user("ana", 2000 * 2001 // 2)
        for i in range(1, 2001):
            s.add_file_by("ana", f"f{i}", i)
        # Files 1 to 1000 add up to 500500, so exactly the 1000 larger ones must go.
        self.assertEqual(s.update_capacity("ana", 500500), 1000)
        self.assertEqual(s.get_file_size("f1000"), 1000)
        self.assertIsNone(s.get_file_size("f1001"))


class TestCompression(ScriptCase):
    def test_decompression_at_the_exact_limit_and_one_short(self):
        for capacity, fits in ((20, True), (19, False)):
            with self.subTest(capacity=capacity):
                self.check([
                    ("add_user", ("ana", capacity), True),
                    ("add_file_by", ("ana", "a", 18), capacity - 18),
                    ("compress_file", ("ana", "a"), capacity - 9),
                    ("add_file_by", ("ana", "b", 2), capacity - 11),
                    ("decompress_file", ("ana", "a.compressed"), 0 if fits else None),
                    ("get_file_size", ("a.compressed",), None if fits else 9),
                    ("get_file_size", ("a",), 18 if fits else None),
                    ("add_file_by", ("ana", "c", 0), 0 if fits else 8),
                ])

    def test_taken_names_and_the_ending(self):
        self.check([
            ("add_user", ("ana", 100), True), ("add_file_by", ("ana", "a", 8), 92),
            ("compress_file", ("ana", "a"), 96), ("add_file_by", ("ana", "a", 20), 76),
            ("compress_file", ("ana", "a"), None),              # a.compressed is in use
            ("decompress_file", ("ana", "a.compressed"), None),  # a is in use
            ("decompress_file", ("ana", "a"), None),             # a is not compressed
            ("get_file_size", ("a",), 20), ("get_file_size", ("a.compressed",), 4),
            ("add_file_by", ("ana", SUFFIX, 2), 74),
            ("decompress_file", ("ana", SUFFIX), None),          # nothing before the ending
            ("add_file_by", ("ana", "b.COMPRESSED", 2), 72),     # the case matters
            ("decompress_file", ("ana", "b.COMPRESSED"), None),
            ("compress_file", ("ana", "b.COMPRESSED"), 73),
        ])

    def test_only_the_last_ending_is_removed(self):
        self.check([
            ("add_user", ("ana", 100), True),
            ("add_file_by", ("ana", "a.compressed.compressed", 5), 95),
            ("decompress_file", ("ana", "a.compressed.compressed"), 90),
            ("get_file_size", ("a.compressed",), 10), ("get_file_size", ("a",), None),
            ("decompress_file", ("ana", "a.compressed"), 80), ("get_file_size", ("a",), 20),
        ])

    def test_a_compressed_file_is_deleted_by_its_current_size(self):
        self.check([
            ("add_user", ("ana", 100), True), ("add_file_by", ("ana", "a", 41), 59),
            ("add_file_by", ("ana", "b", 21), 38), ("compress_file", ("ana", "a"), 59),
            ("update_capacity", ("ana", 40), 1),  # b has 21 and a.compressed has 20
            ("get_file_size", ("b",), None), ("get_file_size", ("a.compressed",), 20),
            ("decompress_file", ("ana", "a.compressed"), 0), ("get_file_size", ("a",), 40),
        ])

    def test_empty_file_decompresses_without_any_room(self):
        self.check([
            ("add_user", ("ana", 0), True), ("add_file_by", ("ana", "z", 0), 0),
            ("compress_file", ("ana", "z"), 0), ("decompress_file", ("ana", "z.compressed"), 0),
            ("get_file_size", ("z",), 0), ("update_capacity", ("ana", 0), 0),
        ])

    def test_odd_and_tiny_sizes_round_down(self):
        self.check([
            ("add_user", ("ana", 100), True), ("add_file_by", ("ana", "a", 9), 91),
            ("compress_file", ("ana", "a"), 96), ("decompress_file", ("ana", "a.compressed"), 92),
            ("get_file_size", ("a",), 8), ("add_file_by", ("ana", "b", 1), 91),
            ("compress_file", ("ana", "b"), 92), ("get_file_size", ("b.compressed",), 0),
            ("decompress_file", ("ana", "b.compressed"), 92), ("get_file_size", ("b",), 0),
        ])


class TestWiderVersion(ScriptCase):
    def test_copies_charge_the_first_owner(self):
        self.check([
            ("add_user", ("ana", 30), True), ("add_file_by", ("ana", "a", 10), 20),
            ("copy_file", ("a", "a2"), True), ("copy_file", ("a2", "a3"), True),
            ("copy_file", ("a3", "a4"), False), ("copy_file", ("a", "a"), False),
            ("compress_file", ("ana", "a3"), 5), ("copy_file", ("a3.compressed", "k"), True),
            ("add_file_by", ("ana", "zero", 0), 0),
        ], LeveledCloudStorage())

    def test_administrator(self):
        self.check([
            ("add_user", (ADMIN, 5), False), ("add_file", ("big", 10 ** 12), True),
            ("copy_file", ("big", "big2"), True), ("add_file_by", (ADMIN, "x", 2), None),
            ("update_capacity", (ADMIN, 0), None), ("compress_file", (ADMIN, "big"), None),
            ("add_file", ("y.compressed", 2), True),
            ("decompress_file", (ADMIN, "y.compressed"), None),
            ("get_file_size", ("big2",), 10 ** 12),
        ], LeveledCloudStorage())

    def test_admin_is_an_ordinary_id_in_the_base_version(self):
        self.check([("add_user", (ADMIN, 5), True), ("add_file_by", (ADMIN, "x", 2), 3)])

    def test_search_rules(self):
        self.check([
            ("add_file", ("aba", 2), True), ("add_file", ("ab", 2), True),
            ("add_file", ("Aba", 2), True), ("add_file", ("xaba", 10), True),
            ("add_file", ("ab!", 2), True),
            ("find_file", ("ab", "ba"), ["aba(2)"]),  # the two parts may overlap
            ("find_file", ("ab", ""), ["ab(2)", "ab!(2)", "aba(2)"]),
            ("find_file", ("", ""), ["xaba(10)", "Aba(2)", "ab(2)", "ab!(2)", "aba(2)"]),
        ], LeveledCloudStorage())


class TestBadArguments(unittest.TestCase):
    def test_they_raise_and_change_nothing(self):
        s = LeveledCloudStorage()
        s.add_user("ana", 10)
        s.add_file_by("ana", "a", 4)
        for method, args in [
            ("add_user", ("", 1)), ("add_user", (None, 1)), ("add_user", ("bo", -1)),
            ("add_user", ("bo", True)), ("add_user", ("bo", 1.5)), ("add_user", ("bo", "1")),
            ("add_file_by", ("", "n", 1)), ("add_file_by", ("ana", "", 1)),
            ("add_file_by", ("ana", "n", -1)), ("add_file_by", ("nobody", "n", -1)),
            ("update_capacity", ("ana", -1)), ("update_capacity", ("", 1)),
            ("compress_file", ("ana", "")), ("compress_file", ("", "a")),
            ("decompress_file", ("ana", None)), ("decompress_file", (None, "a")),
            ("get_file_size", (3,)), ("add_file", ("", 1)), ("add_file", ("n", -1)),
            ("copy_file", ("", "n")), ("copy_file", ("a", "")),
            ("find_file", (None, "")), ("find_file", ("", None)),
        ]:
            with self.subTest(method=method, args=args):
                with self.assertRaises(ValueError):
                    getattr(s, method)(*args)
        self.assertEqual(s.find_file("", ""), ["a(4)"])
        self.assertEqual(s.add_user("bo", 1), True)
        self.assertEqual(s.add_file_by("ana", "n", 0), 6)


class TestRandom(unittest.TestCase):
    BASE = ["add_user", "add_file_by", "get_file_size", "update_capacity",
            "compress_file", "decompress_file"]
    WIDER = BASE + ["add_file", "copy_file", "find_file"]

    def run_against_reference(self, make_storage, methods, users, seed):
        rng = random.Random(seed)
        plain = ["a", "ab", "b", "ba"]
        names = plain + [n + ".compressed" for n in plain]

        def arguments(method):
            user, name = rng.choice(users), rng.choice(names)
            return {
                "add_user": (user, rng.randint(5, 40)),
                "add_file_by": (user, name, rng.randint(0, 12)),
                "get_file_size": (name,),
                "update_capacity": (user, rng.randint(0, 40)),
                "compress_file": (user, name),
                "decompress_file": (user, name),
                "add_file": (name, rng.randint(0, 12)),
                "copy_file": (name, rng.choice(names)),
                "find_file": (rng.choice(["", "a", "ab"]), rng.choice(["", "b", "d", "a"])),
            }[method]

        for trial in range(300):
            fast, slow = make_storage(), SlowStorage()
            log = []
            for _ in range(60):
                method = rng.choice(methods)
                args = arguments(method)
                log.append((method, args))
                self.assertEqual(getattr(fast, method)(*args), getattr(slow, method)(*args), log)
                for name in names:  # the whole visible state must agree after every call
                    self.assertEqual(fast.get_file_size(name), slow.get_file_size(name), log)

    def test_base_version(self):
        self.run_against_reference(CloudStorage, self.BASE, ["u1", "u2"], 4)

    def test_wider_version(self):
        self.run_against_reference(LeveledCloudStorage, self.WIDER, ["u1", "u2", ADMIN], 40)


if __name__ == "__main__":
    unittest.main()
