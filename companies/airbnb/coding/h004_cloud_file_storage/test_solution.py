import random
import unittest

from solution import ADMIN, CloudStorage, FileStorage


class SlowStorage:
    """Reference for CloudStorage: one flat list of [name, size, owner], with every total recomputed."""

    def __init__(self):
        self.files = []
        self.users = {ADMIN: float("inf")}  # id -> capacity
        self.backups = {}  # id -> list of (name, size)

    def _find(self, name):
        return next((f for f in self.files if f[0] == name), None)

    def _left(self, user):
        return self.users[user] - sum(f[1] for f in self.files if f[2] == ("user", user))

    def add_file(self, name, size):
        if self._find(name):
            return False
        self.files.append([name, size, ("user", ADMIN)])
        return True

    def get_file_size(self, name):
        found = self._find(name)
        return found[1] if found else None

    def delete_file(self, name):
        found = self._find(name)
        if not found:
            return None
        self.files.remove(found)
        return found[1]

    def get_n_largest(self, prefix, n):
        rows = [f for f in self.files if f[0][:len(prefix)] == prefix]
        rows.sort(key=lambda f: f[0])
        rows.sort(key=lambda f: f[1], reverse=True)  # stable, so names stay ascending
        return ["%s(%d)" % (f[0], f[1]) for f in rows][:n]

    def add_user(self, user, capacity):
        if user in self.users:
            return False
        self.users[user] = capacity
        return True

    def add_file_by(self, user, name, size):
        if user == ADMIN or user not in self.users or self._find(name) or self._left(user) < size:
            return None
        self.files.append([name, size, ("user", user)])
        return self._left(user)

    def merge_user(self, one, two):
        if one == two or ADMIN in (one, two) or one not in self.users or two not in self.users:
            return None
        for f in self.files:
            if f[2] == ("user", two):
                f[2] = ("user", one)
        self.users[one] += self.users.pop(two)
        self.backups.pop(two, None)
        return self._left(one)

    def backup_user(self, user):
        if user not in self.users:
            return None
        self.backups[user] = [(f[0], f[1]) for f in self.files if f[2] == ("user", user)]
        return len(self.backups[user])

    def restore_user(self, user):
        if user not in self.users:
            return None
        self.files = [f for f in self.files if f[2] != ("user", user)]
        count = 0
        for name, size in self.backups.get(user, []):
            if not self._find(name):
                self.files.append([name, size, ("user", user)])
                count += 1
        return count


class StorageCase(unittest.TestCase):
    make = CloudStorage

    def setUp(self):
        self.s = self.make()

    def run_calls(self, calls):
        for step, (method, args, expected) in enumerate(calls):
            with self.subTest(step=step, method=method, args=args):
                got = getattr(self.s, method)(*args)
                self.assertEqual(got, expected)
                self.assertIs(type(got), type(expected))  # keeps 0, False and None apart


class TestCloudExamples(StorageCase):
    def test_example_3_files_and_ranking(self):
        self.run_calls([
            ("add_file", ("/docs/a.txt", 30), True),
            ("add_file", ("/docs/a.txt", 5), False),
            ("add_file", ("/docs/c.txt", 50), True),
            ("add_file", ("/docs/b.txt", 50), True),
            ("add_file", ("/img/z.png", 90), True),
            ("get_file_size", ("/docs/a.txt",), 30),
            ("get_file_size", ("/docs",), None),
            ("get_n_largest", ("/docs", 2), ["/docs/b.txt(50)", "/docs/c.txt(50)"]),
            ("get_n_largest", ("", 9),
             ["/img/z.png(90)", "/docs/b.txt(50)", "/docs/c.txt(50)", "/docs/a.txt(30)"]),
            ("get_n_largest", ("/music", 3), []),
            ("delete_file", ("/docs/b.txt",), 50),
            ("delete_file", ("/docs/b.txt",), None),
        ])

    def test_example_4_capacity(self):
        self.run_calls([
            ("add_user", ("ana", 100), True),
            ("add_user", ("ana", 500), False),
            ("add_file_by", ("ana", "x", 60), 40),
            ("add_file_by", ("ana", "y", 41), None),
            ("add_file_by", ("ana", "y", 40), 0),
            ("add_file_by", ("bo", "z", 1), None),
            ("add_file", ("x", 1), False),
            ("delete_file", ("x",), 60),
            ("add_file_by", ("ana", "w", 10), 50),
        ])

    def test_example_5_merge(self):
        self.run_calls([
            ("add_user", ("ana", 100), True),
            ("add_user", ("bo", 50), True),
            ("add_file_by", ("ana", "x", 70), 30),
            ("add_file_by", ("bo", "y", 20), 30),
            ("merge_user", ("ana", "ana"), None),
            ("merge_user", ("ana", "bo"), 60),
            ("delete_file", ("y",), 20),
            ("add_file_by", ("ana", "z", 80), 0),
            ("add_file_by", ("bo", "q", 1), None),
        ])

    def test_example_6_backup(self):
        self.run_calls([
            ("add_user", ("ana", 100), True),
            ("add_user", ("bo", 100), True),
            ("restore_user", ("ana",), 0),
            ("add_file_by", ("ana", "x", 10), 90),
            ("add_file_by", ("ana", "y", 20), 70),
            ("backup_user", ("ana",), 2),
            ("delete_file", ("x",), 10),
            ("delete_file", ("y",), 20),
            ("add_file_by", ("ana", "new", 5), 95),
            ("add_file_by", ("ana", "y", 90), 5),
            ("add_file_by", ("bo", "x", 33), 67),
            ("restore_user", ("ana",), 1),
            ("get_file_size", ("x",), 33),
            ("get_file_size", ("y",), 20),
            ("get_file_size", ("new",), None),
            ("add_file_by", ("ana", "k", 0), 80),
        ])


class TestCloudEdges(StorageCase):
    def test_empty_storage(self):
        self.run_calls([
            ("get_file_size", ("a",), None),
            ("delete_file", ("a",), None),
            ("get_n_largest", ("", 3), []),
            ("backup_user", ("ana",), None),
            ("restore_user", ("ana",), None),
            ("merge_user", ("ana", "bo"), None),
        ])

    def test_zero_sizes_and_zero_capacity(self):
        self.run_calls([
            ("add_file", ("empty", 0), True),
            ("get_file_size", ("empty",), 0),
            ("get_n_largest", ("e", 1), ["empty(0)"]),
            ("delete_file", ("empty",), 0),
            ("add_user", ("ana", 0), True),
            ("add_file_by", ("ana", "one", 1), None),
            ("add_file_by", ("ana", "zero", 0), 0),
            ("backup_user", ("ana",), 1),
        ])

    def test_ranking_order_and_limits(self):
        for name in ("a2", "a10", "A", "b"):
            self.s.add_file(name, 5)
        self.run_calls([
            ("get_n_largest", ("", 4), ["A(5)", "a10(5)", "a2(5)", "b(5)"]),
            ("get_n_largest", ("a", 1), ["a10(5)"]),
            ("get_n_largest", ("a10", 5), ["a10(5)"]),  # the prefix can be the whole name
            ("get_n_largest", ("", 0), []),
            ("get_n_largest", ("2", 5), []),  # a match inside the name does not count
        ])

    def test_ranking_includes_files_of_users(self):
        self.s.add_user("ana", 10)
        self.s.add_file_by("ana", "p1", 7)
        self.s.add_file("p2", 8)
        self.assertEqual(self.s.get_n_largest("p", 2), ["p2(8)", "p1(7)"])

    def test_refused_upload_changes_nothing(self):
        self.s.add_user("ana", 10)
        self.s.add_file("taken", 1)
        self.run_calls([
            ("add_file_by", ("ana", "big", 11), None),
            ("get_file_size", ("big",), None),
            ("add_file_by", ("ana", "taken", 3), None),
            ("get_file_size", ("taken",), 1),
            ("add_file_by", ("ana", "ok", 10), 0),
            ("add_file_by", ("ana", "ok", 0), None),  # its own name is in use too
        ])

    def test_administrator_files_use_no_capacity(self):
        self.s.add_user("ana", 10)
        self.s.add_file("huge", 10**12)
        self.s.delete_file("huge")
        self.assertEqual(self.s.add_file_by("ana", "a", 1), 9)

    def test_merge_missing_user_changes_nothing(self):
        self.s.add_user("ana", 10)
        self.run_calls([
            ("merge_user", ("ana", "bo"), None),
            ("merge_user", ("bo", "ana"), None),
            ("add_file_by", ("ana", "a", 4), 6),
        ])

    def test_merge_drops_second_backup_and_frees_the_id(self):
        self.s.add_user("ana", 10)
        self.s.add_user("bo", 10)
        self.s.add_file_by("bo", "b", 4)
        self.s.backup_user("bo")
        self.run_calls([
            ("merge_user", ("ana", "bo"), 16),
            ("add_user", ("bo", 3), True),
            ("restore_user", ("bo",), 0),      # the old backup of bo is gone
            ("add_file_by", ("bo", "c", 1), 2),
            ("delete_file", ("b",), 4),
            ("restore_user", ("ana",), 0),     # and it did not move to ana
            ("add_file_by", ("bo", "d", 0), 2),  # the space went to ana
            ("add_file_by", ("ana", "e", 0), 20),
        ])

    def test_restore_after_merge(self):
        self.s.add_user("ana", 10)
        self.s.add_user("bo", 5)
        self.s.add_file_by("ana", "a", 10)
        self.s.add_file_by("bo", "b", 5)
        self.s.backup_user("ana")
        self.run_calls([
            ("merge_user", ("ana", "bo"), 0),
            ("restore_user", ("ana",), 1),
            ("get_file_size", ("b",), None),
            ("add_file_by", ("ana", "c", 5), 0),  # the gained capacity stays
        ])

    def test_restore_skips_administrator_name_and_can_retry(self):
        self.s.add_user("ana", 10)
        self.s.add_file_by("ana", "a", 6)
        self.s.backup_user("ana")
        self.s.delete_file("a")
        self.s.add_file("a", 99)
        self.run_calls([
            ("restore_user", ("ana",), 0),
            ("get_file_size", ("a",), 99),
            ("add_file_by", ("ana", "t", 10), 0),  # the skipped file uses no space
            ("delete_file", ("a",), 99),
            ("restore_user", ("ana",), 1),
            ("get_file_size", ("a",), 6),
            ("get_file_size", ("t",), None),
        ])

    def test_backup_is_replaced_and_not_affected_by_later_changes(self):
        self.s.add_user("ana", 100)
        self.s.add_file_by("ana", "a", 1)
        self.s.backup_user("ana")
        self.s.add_file_by("ana", "b", 2)
        self.run_calls([
            ("restore_user", ("ana",), 1),
            ("add_file_by", ("ana", "c", 3), 96),
            ("restore_user", ("ana",), 1),
            ("get_file_size", ("c",), None),
            ("delete_file", ("a",), 1),
            ("add_file_by", ("ana", "d", 4), 96),
            ("backup_user", ("ana",), 1),
            ("restore_user", ("ana",), 1),
            ("get_file_size", ("a",), None),
            ("get_file_size", ("d",), 4),
        ])

    def test_restore_replaces_a_same_name_file_gained_in_a_merge(self):
        self.s.add_user("ana", 10)
        self.s.add_user("bo", 20)
        self.s.add_file_by("ana", "a", 6)
        self.run_calls([
            ("backup_user", ("ana",), 1),
            ("delete_file", ("a",), 6),
            ("add_file_by", ("bo", "a", 19), 1),
            ("restore_user", ("ana",), 0),   # bo holds the name
            ("merge_user", ("ana", "bo"), 11),
            ("restore_user", ("ana",), 1),   # now the name belongs to ana itself
            ("get_file_size", ("a",), 6),
            ("add_file_by", ("ana", "b", 24), 0),
        ])

    def test_chain_of_merges_releases_space_to_the_last_user(self):
        for user in ("u1", "u2", "u3"):
            self.s.add_user(user, 10)
            self.s.add_file_by(user, "f" + user, 10)
        self.run_calls([
            ("merge_user", ("u2", "u1"), 0),
            ("merge_user", ("u3", "u2"), 0),
            ("delete_file", ("fu1",), 10),
            ("add_file_by", ("u3", "g", 11), None),
            ("add_file_by", ("u3", "g", 10), 0),
        ])

    def test_names_are_plain_text(self):
        for name in ("\u0663", "3", "a(1)", "a", "\u00e9"):
            self.s.add_file(name, 7)
        self.run_calls([
            ("get_n_largest", ("a", 5), ["a(7)", "a(1)(7)"]),
            ("get_n_largest", ("3", 5), ["3(7)"]),  # an Arabic digit three is another name
            ("get_n_largest", ("", 9), ["3(7)", "a(7)", "a(1)(7)", "\u00e9(7)", "\u0663(7)"]),
        ])

    def test_restore_without_a_backup_removes_the_files(self):
        self.s.add_user("ana", 9)
        self.s.add_user("bo", 9)
        self.run_calls([
            ("add_file_by", ("ana", "a", 9), 0),
            ("add_file_by", ("bo", "b", 1), 8),
            ("add_file", ("c", 1), True),
            ("restore_user", ("ana",), 0),
            ("get_n_largest", ("", 9), ["b(1)", "c(1)"]),
            ("add_file_by", ("ana", "a", 9), 0),  # the space came back
        ])

    def test_administrator_rules(self):
        self.s.add_user("ana", 9)
        self.s.add_file("x", 5)
        self.s.add_file("y", 6)
        self.run_calls([
            ("add_user", (ADMIN, 1), False),
            ("add_file_by", (ADMIN, "z", 1), None),
            ("merge_user", ("ana", ADMIN), None),
            ("merge_user", (ADMIN, "ana"), None),
            ("backup_user", (ADMIN,), 2),
            ("delete_file", ("x",), 5),
            ("add_file_by", ("ana", "x", 2), 7),
            ("add_file", ("late", 1), True),
            ("restore_user", (ADMIN,), 1),  # ana now holds x
            ("get_n_largest", ("", 9), ["y(6)", "x(2)"]),
        ])

    def test_backup_of_zero_files_is_a_real_backup(self):
        self.s.add_user("ana", 9)
        self.run_calls([
            ("backup_user", ("ana",), 0),
            ("add_file_by", ("ana", "a", 9), 0),
            ("restore_user", ("ana",), 0),
            ("get_file_size", ("a",), None),
            ("add_file_by", ("ana", "b", 9), 0),
        ])

    def test_bad_arguments_raise_and_change_nothing(self):
        self.s.add_user("ana", 10)
        self.s.add_file_by("ana", "a", 4)
        bad = [
            ("add_file", ("", 1)), ("add_file", (None, 1)), ("add_file", ("n", -1)),
            ("add_file", ("n", True)), ("add_file", ("n", 1.5)), ("add_file", ("n", "1")),
            ("get_file_size", ("",)), ("delete_file", (3,)),
            ("get_n_largest", (None, 1)), ("get_n_largest", ("", -1)),
            ("get_n_largest", ("", False)),
            ("add_user", ("", 1)), ("add_user", ("bo", -1)), ("add_user", (7, 1)),
            ("add_file_by", ("", "n", 1)), ("add_file_by", ("ana", "", 1)),
            ("add_file_by", ("ana", "n", -1)), ("add_file_by", ("nobody", "n", -1)),
            ("merge_user", ("ana", "")), ("merge_user", (None, "ana")),
            ("backup_user", ("",)), ("restore_user", (None,)),
        ]
        for method, args in bad:
            with self.subTest(method=method, args=args):
                with self.assertRaises(ValueError):
                    getattr(self.s, method)(*args)
        self.assertEqual(self.s.get_n_largest("", 9), ["a(4)"])
        self.assertEqual(self.s.add_user("bo", 1), True)
        self.assertEqual(self.s.add_file_by("ana", "n", 0), 6)


class TestCloudRandom(unittest.TestCase):
    def test_against_reference(self):
        rng = random.Random(53)
        users = ["u1", "u2", "u3", ADMIN]
        names = [a + b for a in ("a", "ab", "b") for b in ("", "1")]
        makers = {
            "add_file": lambda: (rng.choice(names), rng.randint(0, 6)),
            "get_file_size": lambda: (rng.choice(names),),
            "delete_file": lambda: (rng.choice(names),),
            "get_n_largest": lambda: (rng.choice(["", "a", "ab", "b1", "z"]), rng.randint(0, 6)),
            "add_user": lambda: (rng.choice(users), rng.randint(5, 25)),
            "add_file_by": lambda: (rng.choice(users), rng.choice(names), rng.randint(0, 8)),
            "merge_user": lambda: (rng.choice(users), rng.choice(users)),
            "backup_user": lambda: (rng.choice(users),),
            "restore_user": lambda: (rng.choice(users),),
        }
        methods = list(makers)
        weights = [4, 1, 10, 1, 2, 12, 0.5, 3, 4]
        for trial in range(400):
            fast, slow, log = CloudStorage(), SlowStorage(), []
            for step in range(60):
                # Start with two users, so that most later calls can succeed.
                method = "add_user" if step < 2 else rng.choices(methods, weights)[0]
                args = makers[method]() if step >= 2 else (users[step], rng.randint(5, 25))
                log.append((method, args))
                self.assertEqual(getattr(fast, method)(*args), getattr(slow, method)(*args),
                                 (trial, log))
                self.assertEqual(fast.get_n_largest("", 99), slow.get_n_largest("", 99),
                                 (trial, log))
            for user in users:  # a file of size 0 reveals the capacity left
                args = (user, "probe " + user, 0)
                self.assertEqual(fast.add_file_by(*args), slow.add_file_by(*args), (trial, log))


# ---------------------------------------------------------------- the base version
class SlowFiles:
    """Reference for FileStorage: dictionaries of plain records, every total recomputed."""

    def __init__(self):
        self.rows = []   # dicts with name, owner, original and packed
        self.caps = {ADMIN: float("inf")}

    @staticmethod
    def _size(row):
        return row["original"] - row["original"] // 2 if row["packed"] else row["original"]

    def _find(self, name):
        return next((r for r in self.rows if r["name"] == name), None)

    def _used(self, user):
        return sum(self._size(r) for r in self.rows if r["owner"] == user)

    def _add(self, name, owner, original, packed=False):
        row = {"name": name, "owner": owner, "original": original, "packed": packed}
        if self._find(name) or self._used(owner) + self._size(row) > self.caps[owner]:
            return False
        self.rows.append(row)
        return True

    def add_file(self, name, size):
        return self._add(name, ADMIN, size)

    def copy_file(self, source, target):
        row = self._find(source)
        return bool(row) and self._add(target, row["owner"], row["original"], row["packed"])

    def get_file_size(self, name):
        row = self._find(name)
        return self._size(row) if row else None

    def get_creator(self, name):
        row = self._find(name)
        return row["owner"] if row else None

    def search(self, prefix, suffix):
        names = [r["name"] for r in self.rows]
        return sorted(n for n in names
                      if n[:len(prefix)] == prefix and n[max(0, len(n) - len(suffix)):] == suffix)

    def add_user(self, user, capacity):
        if user in self.caps:
            return False
        self.caps[user] = capacity
        return True

    def get_remaining(self, user):
        if user == ADMIN or user not in self.caps:
            return None
        return self.caps[user] - self._used(user)

    def add_file_by(self, user, name, size):
        if user == ADMIN or user not in self.caps or not self._add(name, user, size):
            return None
        return self.get_remaining(user)

    def update_capacity(self, user, capacity):
        if user == ADMIN or user not in self.caps or self._used(user) > capacity:
            return None
        self.caps[user] = capacity
        return self.get_remaining(user)

    def update_capacity_evicting(self, user, capacity):
        if user == ADMIN or user not in self.caps:
            return None
        self.caps[user] = capacity
        gone = []
        while self._used(user) > capacity:
            mine = [r for r in self.rows if r["owner"] == user]
            top = max(self._size(r) for r in mine)
            name = min(r["name"] for r in mine if self._size(r) == top)
            self.rows.remove(self._find(name))
            gone.append(name)
        return gone

    def compress_file(self, name):
        row = self._find(name)
        if not row or row["packed"]:
            return None
        row["packed"] = True
        return self._size(row)

    def decompress_file(self, name):
        row = self._find(name)
        if not row or not row["packed"]:
            return None
        row["packed"] = False
        if self._used(row["owner"]) > self.caps[row["owner"]]:
            row["packed"] = True
            return None
        return self._size(row)


class TestFileExamples(StorageCase):
    make = FileStorage

    def test_example_1_files_copies_and_search(self):
        self.run_calls([
            ("add_file", ("/docs/a.txt", 30), True),
            ("add_file", ("/docs/a.txt", 5), False),
            ("copy_file", ("/docs/a.txt", "/docs/b.txt"), True),
            ("copy_file", ("/docs/none", "/docs/c.txt"), False),
            ("copy_file", ("/docs/a.txt", "/docs/b.txt"), False),
            ("add_file", ("/docs/c.png", 7), True),
            ("get_file_size", ("/docs/b.txt",), 30),
            ("get_file_size", ("/docs",), None),
            ("search", ("/docs/", ".txt"), ["/docs/a.txt", "/docs/b.txt"]),
            ("search", ("", ""), ["/docs/a.txt", "/docs/b.txt", "/docs/c.png"]),
            ("search", ("/img", ".txt"), []),
        ])

    def test_example_2_capacity_and_compression(self):
        self.run_calls([
            ("add_user", ("ana", 100), True),
            ("add_file_by", ("ana", "x", 40), 60),
            ("copy_file", ("x", "y"), True),
            ("get_creator", ("y",), "ana"),
            ("copy_file", ("x", "z"), False),
            ("compress_file", ("x",), 20),
            ("compress_file", ("x",), None),
            ("get_remaining", ("ana",), 40),
            ("copy_file", ("y", "z"), True),
            ("decompress_file", ("x",), None),
            ("update_capacity", ("ana", 99), None),
            ("update_capacity", ("ana", 120), 20),
            ("decompress_file", ("x",), 40),
            ("decompress_file", ("x",), None),
            ("get_remaining", ("ana",), 0),
        ])


class TestFileEdges(StorageCase):
    make = FileStorage

    def test_empty_storage(self):
        self.run_calls([
            ("get_file_size", ("a",), None),
            ("get_creator", ("a",), None),
            ("copy_file", ("a", "b"), False),
            ("search", ("", ""), []),
            ("compress_file", ("a",), None),
            ("decompress_file", ("a",), None),
            ("get_remaining", ("ana",), None),
            ("update_capacity", ("ana", 5), None),
            ("update_capacity_evicting", ("ana", 5), None),
            ("add_file_by", ("ana", "a", 0), None),
        ])

    def test_copy_at_exact_capacity_and_one_short(self):
        for capacity, fits in ((20, True), (19, False)):
            with self.subTest(capacity=capacity):
                s = FileStorage()
                s.add_user("ana", capacity)
                s.add_file_by("ana", "a", 10)
                self.assertIs(s.copy_file("a", "b"), fits)
                self.assertEqual(s.get_remaining("ana"), 0 if fits else 9)
                self.assertEqual(s.get_file_size("b"), 10 if fits else None)

    def test_copy_onto_itself_is_refused(self):
        self.s.add_user("ana", 100)
        self.s.add_file_by("ana", "a", 10)
        self.assertIs(self.s.copy_file("a", "a"), False)
        self.assertEqual(self.s.get_remaining("ana"), 90)

    def test_administrator_has_no_limit_and_a_reserved_id(self):
        self.run_calls([
            ("add_file", ("a", 10**12), True),
            ("copy_file", ("a", "b"), True),
            ("get_creator", ("b",), ADMIN),
            ("compress_file", ("a",), 5 * 10**11),
            ("decompress_file", ("a",), 10**12),
            ("add_user", (ADMIN, 1), False),
            ("get_remaining", (ADMIN,), None),
            ("update_capacity", (ADMIN, 1), None),
            ("update_capacity_evicting", (ADMIN, 1), None),
            ("add_file_by", (ADMIN, "c", 1), None),
            ("search", ("", ""), ["a", "b"]),
        ])

    def test_copy_is_independent_and_keeps_the_compressed_state(self):
        self.s.add_user("ana", 100)
        self.s.add_file_by("ana", "a", 9)
        self.run_calls([
            ("compress_file", ("a",), 5),
            ("copy_file", ("a", "b"), True),
            ("get_remaining", ("ana",), 90),
            ("compress_file", ("b",), None),
            ("decompress_file", ("b",), 9),
            ("get_file_size", ("a",), 5),
            ("get_remaining", ("ana",), 86),
            ("decompress_file", ("a",), 9),
            ("get_remaining", ("ana",), 82),
        ])

    def test_rounding_and_repeated_compression(self):
        for size, half in ((0, 0), (1, 1), (2, 1), (3, 2), (8, 4), (9, 5)):
            name = "f%d" % size
            self.s.add_file(name, size)
            self.run_calls([
                ("decompress_file", (name,), None),
                ("compress_file", (name,), half),
                ("compress_file", (name,), None),
                ("get_file_size", (name,), half),
                ("decompress_file", (name,), size),
                ("decompress_file", (name,), None),
                ("compress_file", (name,), half),
                ("decompress_file", (name,), size),
            ])

    def test_decompress_at_exact_capacity_and_one_short(self):
        self.s.add_user("ana", 10)
        self.s.add_file_by("ana", "a", 10)
        self.run_calls([
            ("compress_file", ("a",), 5),
            ("add_file_by", ("ana", "b", 1), 4),
            ("decompress_file", ("a",), None),
            ("get_file_size", ("a",), 5),
            ("get_remaining", ("ana",), 4),
            ("compress_file", ("a",), None),  # it is still compressed
            ("update_capacity", ("ana", 11), 5),
            ("decompress_file", ("a",), 10),
            ("get_remaining", ("ana",), 0),
        ])

    def test_capacity_update_boundaries(self):
        self.s.add_user("ana", 10)
        self.s.add_file_by("ana", "a", 6)
        self.run_calls([
            ("update_capacity", ("ana", 5), None),
            ("get_remaining", ("ana",), 4),
            ("update_capacity", ("ana", 6), 0),
            ("add_file_by", ("ana", "b", 1), None),
            ("add_file_by", ("ana", "b", 0), 0),
        ])

    def test_eviction_order(self):
        self.s.add_user("ana", 100)
        for name, size in (("c", 9), ("b", 9), ("a", 4), ("d", 20), ("zero", 0)):
            self.s.add_file_by("ana", name, size)
        self.s.add_file("other", 50)
        self.run_calls([
            ("compress_file", ("d",), 10),
            ("update_capacity_evicting", ("ana", 32), []),
            ("update_capacity_evicting", ("ana", 21), ["d", "b"]),
            ("get_remaining", ("ana",), 8),
            ("get_file_size", ("b",), None),
            ("update_capacity_evicting", ("ana", 0), ["c", "a"]),
            ("search", ("", ""), ["other", "zero"]),
            ("get_remaining", ("ana",), 0),
        ])

    def test_eviction_makes_room_for_a_decompression_and_frees_names(self):
        self.s.add_user("ana", 8)
        self.run_calls([
            ("add_file_by", ("ana", "b", 7), 1),
            ("compress_file", ("b",), 4),
            ("copy_file", ("b", "a"), True),   # 4 more fit exactly
            ("decompress_file", ("b",), None),
            ("update_capacity_evicting", ("ana", 7), ["a"]),  # equal sizes go by name
            ("decompress_file", ("b",), 7),
            ("get_remaining", ("ana",), 0),
            ("add_file", ("a", 3), True),      # the deleted name can be used again
            ("get_creator", ("a",), ADMIN),
            ("compress_file", ("a",), 2),      # and it does not remember the old file
            ("decompress_file", ("a",), 3),
        ])

    def test_copy_after_a_capacity_cut_to_the_used_space(self):
        self.s.add_user("ana", 50)
        self.s.add_file_by("ana", "a", 5)
        self.s.add_file_by("ana", "zero", 0)
        self.run_calls([
            ("update_capacity", ("ana", 5), 0),
            ("copy_file", ("a", "b"), False),
            ("copy_file", ("zero", "z2"), True),
            ("search", ("", ""), ["a", "z2", "zero"]),
            ("compress_file", ("a",), 3),
            ("copy_file", ("a", "b"), False),  # 3 is more than the 2 left
        ])

    def test_search_matches_each_end_on_its_own(self):
        for name in ("aba", "ab", "ba", "xaba", "Aba"):
            self.s.add_file(name, 1)
        self.run_calls([
            ("search", ("ab", "ba"), ["aba"]),  # the two parts may overlap
            ("search", ("aba", "aba"), ["aba"]),
            ("search", ("", "ba"), ["Aba", "aba", "ba", "xaba"]),
            ("search", ("a", ""), ["ab", "aba"]),
        ])

    def test_search_includes_files_of_users(self):
        self.s.add_user("ana", 5)
        self.s.add_file_by("ana", "b.txt", 1)
        self.s.add_file("a.txt", 1)
        self.assertEqual(self.s.search("", ".txt"), ["a.txt", "b.txt"])

    def test_bad_arguments_raise_and_change_nothing(self):
        self.s.add_user("ana", 10)
        self.s.add_file_by("ana", "a", 4)
        bad = [
            ("add_file", ("", 1)), ("add_file", (None, 1)), ("add_file", ("n", -1)),
            ("add_file", ("n", True)), ("add_file", ("n", 1.5)),
            ("copy_file", ("", "n")), ("copy_file", ("a", "")), ("copy_file", ("a", 3)),
            ("get_file_size", ("",)), ("get_creator", (None,)),
            ("search", (None, "")), ("search", ("", None)),
            ("add_user", ("", 1)), ("add_user", ("bo", -1)),
            ("add_file_by", ("", "n", 1)), ("add_file_by", ("ana", "", 1)),
            ("add_file_by", ("nobody", "n", -1)),
            ("get_remaining", ("",)),
            ("update_capacity", ("ana", -1)), ("update_capacity", ("", 1)),
            ("update_capacity_evicting", ("ana", -1)), ("update_capacity_evicting", (3, 1)),
            ("compress_file", ("",)), ("decompress_file", (None,)),
        ]
        for method, args in bad:
            with self.subTest(method=method, args=args):
                with self.assertRaises(ValueError):
                    getattr(self.s, method)(*args)
        self.assertEqual(self.s.search("", ""), ["a"])
        self.assertEqual(self.s.get_remaining("ana"), 6)


class TestFileRandom(unittest.TestCase):
    def test_against_reference(self):
        rng = random.Random(4)
        users = ["u1", "u2", ADMIN]
        names = [a + b for a in ("a", "ab", "b") for b in ("", "1", "b")]
        name = lambda: rng.choice(names)
        user = lambda: rng.choice(users)
        makers = {
            "add_file": lambda: (name(), rng.randint(0, 9)),
            "copy_file": lambda: (name(), name()),
            "search": lambda: (rng.choice(["", "a", "ab"]), rng.choice(["", "b", "1", "bb"])),
            "add_user": lambda: (user(), rng.randint(5, 30)),
            "add_file_by": lambda: (user(), name(), rng.randint(0, 9)),
            "update_capacity": lambda: (user(), rng.randint(0, 30)),
            "update_capacity_evicting": lambda: (user(), rng.randint(0, 30)),
            "compress_file": lambda: (name(),),
            "decompress_file": lambda: (name(),),
        }
        methods = list(makers)
        weights = [1, 6, 1, 1, 6, 2, 2, 5, 5]
        for trial in range(400):
            fast, slow, log = FileStorage(), SlowFiles(), []
            for step in range(50):
                method = "add_user" if step < 2 else rng.choices(methods, weights)[0]
                args = makers[method]() if step >= 2 else (users[step], rng.randint(5, 30))
                log.append((method, args))
                self.assertEqual(getattr(fast, method)(*args), getattr(slow, method)(*args),
                                 (trial, log))
                for u in users:
                    self.assertEqual(fast.get_remaining(u), slow.get_remaining(u), (trial, log))
                self.assertEqual(fast.search("", ""), slow.search("", ""), (trial, log))
                for n in names:
                    self.assertEqual((fast.get_file_size(n), fast.get_creator(n)),
                                     (slow.get_file_size(n), slow.get_creator(n)), (trial, log))


if __name__ == "__main__":
    unittest.main()
