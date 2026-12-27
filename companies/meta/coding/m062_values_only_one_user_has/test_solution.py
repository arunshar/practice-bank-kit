"""Tests for m062: values that only the current user has."""
import copy
import random
import sqlite3
import unittest

from solution import (
    ExclusiveValueTracker,
    all_exclusive_values,
    exclusive_values_query,
    solve_text,
    values_only_user_has,
)

SOURCE_TEXT = "alice\n3\nalice 4 1 2 3 5\nbob 3 2 4 6\ncarol 2 3 7\n"
SOURCE_MAP = {"alice": [1, 2, 3, 5], "bob": [2, 4, 6], "carol": [3, 7]}


def brute(current, user_values):
    """Check each value against each other user by direct scanning."""
    answer = []
    for value in user_values[current]:
        taken = any(
            value in list(values)
            for user, values in user_values.items()
            if user != current
        )
        if not taken and value not in answer:
            answer.append(value)
    answer.sort()
    return answer


def random_map(rng):
    users = ["u%d" % i for i in range(rng.randint(1, 5))]
    rng.shuffle(users)
    return {
        user: [rng.randint(-6, 6) for _ in range(rng.randint(0, 6))]
        for user in users
    }


def run_sql(current, rows):
    connection = sqlite3.connect(":memory:")
    try:
        connection.execute("CREATE TABLE user_values (user_id TEXT, value INTEGER)")
        connection.executemany("INSERT INTO user_values VALUES (?, ?)", rows)
        found = connection.execute(
            exclusive_values_query(), {"current_user": current}
        ).fetchall()
    finally:
        connection.close()
    return [row[0] for row in found]


class BaseTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(values_only_user_has("alice", SOURCE_MAP), [1, 5])

    def test_no_other_user_and_repeats(self):
        self.assertEqual(values_only_user_has("a", {"a": [9, -2, 9, 4]}), [-2, 4, 9])

    def test_everything_shared(self):
        self.assertEqual(values_only_user_has("a", {"a": [1, 2], "b": [2, 1, 3]}), [])

    def test_current_user_owns_nothing(self):
        self.assertEqual(values_only_user_has("a", {"a": [], "b": [1]}), [])

    def test_values_of_others_do_not_matter(self):
        self.assertEqual(values_only_user_has("a", {"a": [5], "b": [8, 8]}), [5])

    def test_current_user_position(self):
        self.assertEqual(
            values_only_user_has("a", {"b": [1], "a": [1, 2, 3], "c": [3]}), [2]
        )
        self.assertEqual(
            values_only_user_has("a", {"b": [1], "c": [3], "a": [1, 2, 3]}), [2]
        )

    def test_numeric_order_and_limits(self):
        values = [10, 9, 100, -10**9, 10**9, 0, -5]
        self.assertEqual(
            values_only_user_has("a", {"a": values}),
            [-10**9, -5, 0, 9, 10, 100, 10**9],
        )

    def test_names_match_exactly(self):
        self.assertEqual(values_only_user_has("Al", {"Al": [1, 2], "al": [1]}), [2])

    def test_missing_user(self):
        for data in ({}, {"b": [1]}):
            with self.assertRaises(ValueError):
                values_only_user_has("a", data)

    def test_input_is_not_changed(self):
        data = {"a": {1, 2, 3}, "b": {2}, "c": [3, 3]}
        before = copy.deepcopy(data)
        self.assertEqual(values_only_user_has("a", data), [1])
        all_exclusive_values(data)
        self.assertEqual(data, before)

    def test_random_against_brute_force(self):
        rng = random.Random(62)
        for _ in range(1500):
            data = random_map(rng)
            for user in data:
                self.assertEqual(
                    values_only_user_has(user, data), brute(user, data), (user, data)
                )

    def test_full_size(self):
        # One user owns 100001 values, and 99999 others own one value each.
        data = {"me": list(range(100001, 0, -1))}
        for i in range(1, 100000):
            data["u%d" % i] = [i]
        self.assertEqual(values_only_user_has("me", data), [100000, 100001])


class TextTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(solve_text(SOURCE_TEXT), "1 5")

    def test_empty_answer(self):
        self.assertEqual(solve_text("a\n2\na 1 4\nb 1 4\n"), "")

    def test_zero_values_and_negatives(self):
        self.assertEqual(solve_text("a\n2\nb 0\na 3 7 -7 -10"), "-10 -7 7")

    def test_windows_line_ends_and_final_blank_lines(self):
        self.assertEqual(solve_text("a\r\n1\r\na 1 3\r\n\r\n\n"), "3")

    def test_name_made_of_digits(self):
        self.assertEqual(solve_text("7\n2\n7 2 7 1\n8 1 1"), "7")

    def test_repeated_name_is_one_user(self):
        self.assertEqual(solve_text("a\n3\na 1 1\nb 1 2\na 3 1 2 3"), "1 3")
        self.assertEqual(solve_text("a\n3\nb 1 1\na 2 1 2\nb 1 2"), "")

    def test_bad_text(self):
        bad = [
            "",
            "a",
            "a b\n1\na 0",
            "\n1\na 0",
            "a\n1 1\na 0",
            "a\n2\na 1 1",             # n is too large
            "a\n1\na 1 1\nb 1 1",      # n is too small
            "a\n-1\na 0",
            "a\nx\na 0",
            "a\n1\na",                 # k is missing
            "a\n1\na 2 1",             # k is too large
            "a\n1\na 1 1 2",           # k is too small
            "a\n1\na -1",
            "a\n1\na 1 1.5",
            "a\n1\na 1 -",
            "a\n1\na 1 --1",
            "a\n1\na 1 +1",
            "a\n1\na 1 1_0",
            "a\n1\na 1 \u0663",        # Arabic-Indic digit three
            "a\n1\na 1 \u00b2",        # superscript two
            "a\n2\na 1 1\n\nb 1 1",    # blank line in the middle
            "a\n1\nb 1 1",             # current user has no line
        ]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve_text(text)

    def test_random_round_trip(self):
        rng = random.Random(620)
        for _ in range(300):
            data = random_map(rng)
            current = rng.choice(list(data))
            lines = [current, str(len(data))]
            for user, values in data.items():
                lines.append(" ".join([user, str(len(values))] + [str(v) for v in values]))
            expected = " ".join(str(v) for v in brute(current, data))
            self.assertEqual(solve_text("\n".join(lines)), expected)


class AllUsersTests(unittest.TestCase):
    def test_source_data(self):
        self.assertEqual(
            all_exclusive_values(SOURCE_MAP),
            {"alice": [1, 5], "bob": [4, 6], "carol": [7]},
        )

    def test_empty_and_repeats(self):
        self.assertEqual(all_exclusive_values({}), {})
        self.assertEqual(
            all_exclusive_values({"a": [2, 2, 1], "b": [], "c": [3, 3]}),
            {"a": [1, 2], "b": [], "c": [3]},
        )

    def test_three_owners_do_not_make_a_value_exclusive(self):
        self.assertEqual(
            all_exclusive_values({"a": [1], "b": [1], "c": [1]}),
            {"a": [], "b": [], "c": []},
        )

    def test_random_against_brute_force(self):
        rng = random.Random(621)
        for _ in range(1500):
            data = random_map(rng)
            expected = {user: brute(user, data) for user in data}
            self.assertEqual(all_exclusive_values(data), expected)


class TrackerTests(unittest.TestCase):
    def test_share_and_unshare(self):
        tracker = ExclusiveValueTracker()
        tracker.add("a", 1)
        self.assertEqual(tracker.exclusive_values("a"), [1])
        tracker.add("b", 1)
        tracker.add("c", 1)
        for user in "abc":
            self.assertEqual(tracker.exclusive_values(user), [])
        tracker.remove("a", 1)
        self.assertEqual(tracker.exclusive_values("b"), [])
        tracker.remove("b", 1)
        self.assertEqual(tracker.exclusive_values("c"), [1])
        tracker.remove("c", 1)
        self.assertEqual(tracker.exclusive_values("c"), [])
        tracker.add("a", 1)
        self.assertEqual(tracker.exclusive_values("a"), [1])

    def test_adding_twice_changes_nothing(self):
        tracker = ExclusiveValueTracker()
        tracker.add("a", 1)
        tracker.add("a", 1)
        self.assertEqual(tracker.exclusive_values("a"), [1])
        tracker.remove("a", 1)
        self.assertEqual(tracker.exclusive_values("a"), [])

    def test_errors_change_nothing(self):
        tracker = ExclusiveValueTracker()
        with self.assertRaises(ValueError):
            tracker.exclusive_values("a")
        tracker.add("a", 1)
        for user, value in (("b", 1), ("a", 2)):
            with self.assertRaises(ValueError):
                tracker.remove(user, value)
        with self.assertRaises(ValueError):
            tracker.exclusive_values("b")
        self.assertEqual(tracker.exclusive_values("a"), [1])

    def test_random_against_brute_force(self):
        rng = random.Random(622)
        for _ in range(100):
            tracker = ExclusiveValueTracker()
            data = {}
            for _ in range(80):
                user = rng.choice("abcd")
                value = rng.randint(-3, 3)
                if value in data.get(user, []) and rng.random() < 0.7:
                    tracker.remove(user, value)
                    data[user].remove(value)
                else:
                    tracker.add(user, value)
                    owned = data.setdefault(user, [])
                    if value not in owned:
                        owned.append(value)
                for known in data:
                    self.assertEqual(
                        tracker.exclusive_values(known), brute(known, data)
                    )


class SqlTests(unittest.TestCase):
    def test_source_data(self):
        rows = [(user, v) for user, values in SOURCE_MAP.items() for v in values]
        self.assertEqual(run_sql("alice", rows), [1, 5])

    def test_repeated_rows(self):
        self.assertEqual(run_sql("a", [("a", 3), ("a", 3), ("b", 4)]), [3])

    def test_nulls_are_ignored(self):
        rows = [("a", 1), ("a", 2), ("a", None), ("b", None), (None, 1), ("b", 2)]
        self.assertEqual(run_sql("a", rows), [1])

    def test_unknown_user_gives_no_rows(self):
        self.assertEqual(run_sql("z", [("a", 1)]), [])

    def test_random_against_brute_force(self):
        rng = random.Random(623)
        for _ in range(200):
            data = random_map(rng)
            rows = [(user, v) for user, values in data.items() for v in values]
            rng.shuffle(rows)
            current = rng.choice(list(data))
            self.assertEqual(run_sql(current, rows), brute(current, data))


class AdversarialTests(unittest.TestCase):
    def test_zero_is_an_ordinary_value(self):
        self.assertEqual(values_only_user_has("a", {"a": [0, -1], "b": [-1]}), [0])
        self.assertEqual(values_only_user_has("a", {"a": [0], "b": [0]}), [])
        self.assertEqual(all_exclusive_values({"a": [0], "b": []}), {"a": [0], "b": []})
        self.assertEqual(solve_text("a\n2\na 2 -0 1\nb 1 1"), "0")

    def test_empty_user_name_is_a_real_user(self):
        data = {"": [1, 2], "b": [2]}
        self.assertEqual(values_only_user_has("", data), [1])
        self.assertEqual(all_exclusive_values(data), {"": [1], "b": []})

    def test_counts_must_use_ascii_digits(self):
        for text in ("a\n\u0661\na 1 1", "a\n1\na \u0661 1", "a\n1\na 1 \uff11"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve_text(text)

    def test_full_size_text(self):
        # Neighbors share one value, so only the first and last keep one.
        n = 100_000
        lines = ["u0", str(n)]
        lines += ["u%d 2 %d %d" % (i, i, i + 1) for i in range(n)]
        self.assertEqual(solve_text("\n".join(lines)), "0")
        lines[0] = "u50000"
        self.assertEqual(solve_text("\n".join(lines)), "")

    def test_tracker_owner_returns_after_losing_everything(self):
        tracker = ExclusiveValueTracker()
        tracker.add("a", 0)
        tracker.remove("a", 0)
        tracker.add("b", 0)
        tracker.add("a", 0)
        self.assertEqual(tracker.exclusive_values("a"), [])
        self.assertEqual(tracker.exclusive_values("b"), [])
        tracker.remove("b", 0)
        self.assertEqual(tracker.exclusive_values("a"), [0])
        with self.assertRaises(ValueError):
            tracker.remove("b", 0)


if __name__ == "__main__":
    unittest.main()
