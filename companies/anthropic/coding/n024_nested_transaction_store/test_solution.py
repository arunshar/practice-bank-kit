import random
import unittest

from solution import (
    NO_TRANSACTION_TEXT,
    NO_VALUE_TEXT,
    NoTransactionError,
    TransactionStore,
    run_commands,
)


class CopyOracle:
    """Brute force: copy everything at begin and scan everything in count."""

    def __init__(self):
        self.data = {}
        self.saved = []

    def set(self, key, value):
        self.data[key] = value

    def get(self, key):
        return self.data.get(key)

    def delete(self, key):
        return self.data.pop(key, None) is not None

    def count(self, value):
        return sum(1 for held in self.data.values() if held == value)

    def begin(self):
        self.saved.append(dict(self.data))

    def rollback(self):
        self.data = self.saved.pop()

    def commit(self):
        self.saved.pop()

    def commit_all(self):
        self.saved.clear()


class TestExamples(unittest.TestCase):
    def test_example_1_counts(self):
        s = TransactionStore()
        s.set("a", 10)
        s.set("b", 10)
        self.assertEqual(s.count(10), 2)
        self.assertEqual(s.count(20), 0)
        s.set("b", 30)
        self.assertEqual(s.count(10), 1)
        self.assertIs(s.delete("a"), True)
        self.assertIsNone(s.get("a"))
        self.assertEqual(s.count(10), 0)

    def test_example_2_nested_rollback(self):
        s = TransactionStore()
        s.set("a", 1)
        s.begin()
        s.set("a", 2)
        s.begin()
        s.delete("a")
        self.assertIsNone(s.get("a"))
        s.rollback()
        self.assertEqual(s.get("a"), 2)
        s.rollback()
        self.assertEqual(s.get("a"), 1)
        self.assertEqual((s.count(1), s.count(2)), (1, 0))
        with self.assertRaises(NoTransactionError):
            s.rollback()

    def test_example_3_commit_then_parent_rollback(self):
        s = TransactionStore()
        s.set("a", 1)
        s.begin()
        s.begin()
        s.set("a", 5)
        s.set("b", 5)
        s.commit()
        self.assertEqual(s.count(5), 2)
        s.rollback()
        self.assertEqual(s.get("a"), 1)
        self.assertIsNone(s.get("b"))
        self.assertEqual(s.count(5), 0)

    SCRIPT = ["SET a 1", "BEGIN", "SET a 2", "BEGIN", "SET b 2", "COUNT 2",
              "COMMIT", "ROLLBACK", "GET a", "GET b", "COUNT 2"]

    def test_example_4_commit_closes_one(self):
        self.assertEqual(run_commands(self.SCRIPT), ["2", "1", "NULL", "0"])

    def test_example_4_commit_closes_all(self):
        self.assertEqual(run_commands(self.SCRIPT, commit_closes_all=True),
                         ["2", "NO TRANSACTION", "2", "2", "2"])


class TestStore(unittest.TestCase):
    def setUp(self):
        self.s = TransactionStore()

    def test_empty_store(self):
        self.assertIsNone(self.s.get("x"))
        self.assertEqual(self.s.count("x"), 0)
        self.assertIs(self.s.delete("x"), False)

    def test_closing_nothing_raises_and_changes_nothing(self):
        self.s.set("a", 1)
        for close in (self.s.commit, self.s.commit_all, self.s.rollback):
            with self.assertRaises(NoTransactionError):
                close()
        self.assertEqual((self.s.get("a"), self.s.count(1)), (1, 1))

    def test_commit_uses_up_the_transaction(self):
        self.s.begin()
        self.s.set("a", 1)
        self.s.commit()
        with self.assertRaises(NoTransactionError):
            self.s.rollback()
        self.assertEqual(self.s.get("a"), 1)

    def test_empty_transactions(self):
        self.s.set("a", 1)
        self.s.begin()
        self.s.begin()
        self.s.commit()
        self.s.rollback()
        self.assertEqual((self.s.get("a"), self.s.count(1)), (1, 1))

    def test_same_value_twice_counts_once(self):
        self.s.set("a", 1)
        self.s.set("a", 1)
        self.assertEqual(self.s.count(1), 1)

    def test_many_writes_to_one_key_restore_the_first_value(self):
        self.s.set("a", 0)
        self.s.begin()
        for i in range(1, 6):
            self.s.set("a", i)
        self.s.delete("a")
        self.s.set("a", 9)
        self.s.rollback()
        self.assertEqual(self.s.get("a"), 0)
        self.assertEqual([self.s.count(v) for v in (0, 5, 9)], [1, 0, 0])

    def test_new_key_disappears_on_rollback(self):
        self.s.begin()
        self.s.set("a", 1)
        self.s.rollback()
        self.assertIs(self.s.delete("a"), False)
        self.assertEqual(self.s.count(1), 0)

    def test_deleted_key_returns_on_rollback(self):
        self.s.set("a", 1)
        self.s.begin()
        self.s.delete("a")
        self.s.rollback()
        self.assertEqual((self.s.get("a"), self.s.count(1)), (1, 1))

    def test_delete_of_missing_key_then_set(self):
        self.s.begin()
        self.assertIs(self.s.delete("a"), False)
        self.s.set("a", 1)
        self.s.rollback()
        self.assertIsNone(self.s.get("a"))

    def test_parent_value_wins_when_child_touched_fewer_keys(self):
        self.s.set("a", "base")
        self.s.begin()
        for key, value in (("a", "parent"), ("b", "p"), ("c", "p")):
            self.s.set(key, value)
        self.s.begin()
        self.s.set("a", "child")
        self.s.commit()
        self.s.rollback()
        self.assertEqual(self.s.get("a"), "base")

    def test_parent_value_wins_when_child_touched_more_keys(self):
        self.s.set("a", "base")
        self.s.begin()
        self.s.set("a", "parent")
        self.s.begin()
        for key in "abcd":
            self.s.set(key, "child")
        self.s.commit()
        self.assertEqual(self.s.count("child"), 4)
        self.s.rollback()
        self.assertEqual([self.s.get(k) for k in "abcd"],
                         ["base", None, None, None])
        self.assertEqual(self.s.count("child"), 0)

    def test_commit_all(self):
        self.s.begin()
        self.s.set("a", 1)
        self.s.begin()
        self.s.set("b", 1)
        self.s.commit_all()
        with self.assertRaises(NoTransactionError):
            self.s.rollback()
        self.assertEqual(self.s.count(1), 2)

    def test_falsy_values_are_real_values(self):
        for value in (0, "", False, ()):
            with self.subTest(value=value):
                s = TransactionStore()
                s.set("a", value)
                s.begin()
                s.set("a", "other")
                s.rollback()
                self.assertEqual(s.get("a"), value)
                self.assertEqual(s.count(value), 1)
                self.assertIs(s.delete("a"), True)

    def test_equal_values_share_a_count(self):
        self.s.set("a", 1)
        self.s.set("b", 1.0)
        self.s.set("c", True)
        self.assertEqual(self.s.count(1), 3)
        self.s.delete("a")
        self.assertEqual(self.s.count(True), 2)

    def test_none_is_rejected(self):
        self.s.set("a", 1)
        with self.assertRaises(ValueError):
            self.s.set("a", None)
        self.assertEqual((self.s.get("a"), self.s.count(1)), (1, 1))
        self.assertEqual(self.s.count(None), 0)

    def test_bad_arguments_leave_the_store_unchanged(self):
        self.s.set("a", 1)
        self.s.begin()
        with self.assertRaises(TypeError):
            self.s.set("a", [1])
        with self.assertRaises(TypeError):
            self.s.set(["a"], 1)
        self.assertEqual((self.s.get("a"), self.s.count(1)), (1, 1))
        self.s.rollback()
        self.assertEqual((self.s.get("a"), self.s.count(1)), (1, 1))

    def test_deep_nesting(self):
        depth = 50_000
        for i in range(depth):
            self.s.begin()
            self.s.set("k", i)
        for _ in range(depth // 2):
            self.s.commit()
        self.assertEqual(self.s.get("k"), depth - 1)
        self.s.rollback()
        self.assertEqual(self.s.get("k"), depth // 2 - 2)
        for _ in range(depth // 2 - 1):
            self.s.rollback()
        self.assertIsNone(self.s.get("k"))


class CountedKey:
    """A key that counts how often any key is hashed."""

    hashes = 0

    def __init__(self, number):
        self.number = number

    def __hash__(self):
        CountedKey.hashes += 1
        return hash(self.number)

    def __eq__(self, other):
        return self.number == other.number


class TestAdversarial(unittest.TestCase):
    def test_large_child_commits_up_through_many_levels(self):
        # Copying the large log at each level would hash 2,000 keys 500 times.
        s = TransactionStore()
        for level in range(500):
            s.begin()
            s.set(("level", level), level)
        s.begin()
        keys = [CountedKey(i) for i in range(2_000)]
        for key in keys:
            s.set(key, "new")
        CountedKey.hashes = 0
        for _ in range(500):
            s.commit()
        self.assertLess(CountedKey.hashes, 20_000)
        s.rollback()
        self.assertEqual((s.count("new"), s.count(499), s.get(keys[0])), (0, 0, None))

    def test_child_undoes_the_parent_and_commits(self):
        s = TransactionStore()
        s.set("a", 1)
        s.begin()
        s.delete("a")
        s.begin()
        s.set("a", 1)
        s.commit()
        self.assertEqual(s.count(1), 1)
        s.commit()
        self.assertEqual((s.get("a"), s.count(1)), (1, 1))

    def test_failed_set_then_child_commit_and_rollback(self):
        s = TransactionStore()
        s.begin()
        for bad in (None, [1]):
            with self.assertRaises((TypeError, ValueError)):
                s.set("a", bad)
        s.begin()
        s.set("a", 2)
        s.commit()
        s.rollback()
        self.assertEqual((s.get("a"), s.count(2)), (None, 0))

    def test_text_values_that_look_alike(self):
        # An Arabic-Indic one, a padded one and a negative zero are all different words.
        lines = ["SET a 1", "SET b \u0661", "SET c 01", "SET d -0", "SET e 0"]
        lines += [f"COUNT {v}" for v in ("1", "\u0661", "01", "-0", "0")]
        self.assertEqual(run_commands(lines), ["1"] * 5)


class TestCommands(unittest.TestCase):
    def test_output_words(self):
        self.assertEqual((NO_VALUE_TEXT, NO_TRANSACTION_TEXT),
                         ("NULL", "NO TRANSACTION"))
        self.assertEqual(run_commands(["GET a", "ROLLBACK", "COMMIT", "COUNT a"]),
                         ["NULL", "NO TRANSACTION", "NO TRANSACTION", "0"])

    def test_end_blank_lines_and_delete(self):
        self.assertEqual(
            run_commands(["SET a x", "", "  ", "DELETE a", "DELETE a", "GET a",
                          "END", "GET a", "NONSENSE"]),
            ["NULL"])
        self.assertEqual(run_commands([]), [])

    def test_bad_commands(self):
        for line in ("set a 1", "SET a", "SET a 1 2", "GET", "BEGIN now", "HELP"):
            with self.subTest(line=line), self.assertRaises(ValueError):
                run_commands([line])


class TestRandom(unittest.TestCase):
    def test_against_copy_oracle(self):
        rng = random.Random(24)
        keys, values = "abcdef", [0, 1, 2, 3]
        for _ in range(400):
            store, oracle = TransactionStore(), CopyOracle()
            for _ in range(80):
                op = rng.choices(
                    ["set", "delete", "begin", "commit", "rollback", "commit_all"],
                    [8, 3, 4, 2, 2, 0.2])[0]
                if op == "set":
                    key, value = rng.choice(keys), rng.choice(values)
                    store.set(key, value)
                    oracle.set(key, value)
                elif op == "delete":
                    key = rng.choice(keys)
                    self.assertEqual(store.delete(key), oracle.delete(key))
                elif op != "begin" and not oracle.saved:
                    with self.assertRaises(NoTransactionError):
                        getattr(store, op)()
                else:
                    getattr(store, op)()
                    getattr(oracle, op)()
                self.assertEqual([store.get(k) for k in keys],
                                 [oracle.get(k) for k in keys])
                self.assertEqual([store.count(v) for v in values],
                                 [oracle.count(v) for v in values])


if __name__ == "__main__":
    unittest.main()
