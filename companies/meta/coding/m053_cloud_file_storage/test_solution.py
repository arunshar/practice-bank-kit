import random
import unittest

from solution import CloudStorage


class SlowStorage:
    """Reference: one flat list of [name, size, owner], with every total recomputed."""

    def __init__(self):
        self.files = []
        self.users = {}    # id -> capacity
        self.backups = {}  # id -> list of (name, size)

    def _find(self, name):
        return next((f for f in self.files if f[0] == name), None)

    def _left(self, user):
        return self.users[user] - sum(f[1] for f in self.files if f[2] == ("user", user))

    def add_file(self, name, size):
        if self._find(name):
            return False
        self.files.append([name, size, ("nobody",)])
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
        if user not in self.users or self._find(name) or self._left(user) < size:
            return None
        self.files.append([name, size, ("user", user)])
        return self._left(user)

    def merge_user(self, one, two):
        if one == two or one not in self.users or two not in self.users:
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
        if user not in self.users or user not in self.backups:
            return None
        self.files = [f for f in self.files if f[2] != ("user", user)]
        count = 0
        for name, size in self.backups[user]:
            if not self._find(name):
                self.files.append([name, size, ("user", user)])
                count += 1
        return count


class StorageCase(unittest.TestCase):
    def setUp(self):
        self.s = CloudStorage()

    def run_calls(self, calls):
        for step, (method, args, expected) in enumerate(calls):
            with self.subTest(step=step, method=method, args=args):
                got = getattr(self.s, method)(*args)
                self.assertEqual(got, expected)
                self.assertIs(type(got), type(expected))  # keeps 0, False and None apart


class TestExamples(StorageCase):
    def test_example_1_files_and_ranking(self):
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

    def test_example_2_capacity(self):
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

    def test_example_3_merge(self):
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

    def test_example_4_backup(self):
        self.run_calls([
            ("add_user", ("ana", 100), True),
            ("add_user", ("bo", 100), True),
            ("restore_user", ("ana",), None),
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


class TestEdges(StorageCase):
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

    def test_unowned_files_use_no_capacity(self):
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
            ("restore_user", ("ana",), None),  # the backup of bo did not move
            ("add_user", ("bo", 3), True),
            ("restore_user", ("bo",), None),
            ("add_file_by", ("bo", "c", 1), 2),
            ("delete_file", ("b",), 4),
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

    def test_restore_skips_unowned_name_and_can_retry(self):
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


class TestRandom(unittest.TestCase):
    def test_against_reference(self):
        rng = random.Random(53)
        users = ["u1", "u2", "u3"]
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


if __name__ == "__main__":
    unittest.main()
