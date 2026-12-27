import random
import unittest

from solution import SessionLog, answer_text, users_with_short_session

SOURCE = [
    (1, "alice", "signin"), (3, "bob", "signin"), (8, "alice", "signout"),
    (15, "bob", "signout"), (20, "carol", "signin"), (35, "carol", "signout"),
]
SOURCE_TEXT = (
    "6 10\n1 alice signin\n3 bob signin\n8 alice signout\n"
    "15 bob signout\n20 carol signin\n35 carol signout\n"
)


def brute_force(records, max_time):
    """For each sign-out, walk back to the same user's previous record."""
    found = []
    for i, (end, user, action) in enumerate(records):
        if action != "signout":
            continue
        for start, other, kind in reversed(records[:i]):
            if other == user:
                if kind == "signin" and end - start <= max_time and user not in found:
                    found.append(user)
                break
    return sorted(found)


def random_log(rng):
    """Build a valid log. Some users may begin with a sign-out."""
    users = ["b", "a", "B", "u10", "u2", "ab"][:rng.randint(1, 6)]
    signed_in = {u: rng.random() < 0.2 for u in users}
    now, records = 0, []
    for _ in range(rng.randint(0, 25)):
        now += rng.choice([0, 0, 1, 2, 5])
        user = rng.choice(users)
        records.append((now, user, "signout" if signed_in[user] else "signin"))
        signed_in[user] = not signed_in[user]
    return records


class BothFormsMixin:
    """The same checks run on the function and on the class."""

    def ask(self, records, max_time):
        raise NotImplementedError

    def test_source_example(self):
        self.assertEqual(self.ask(SOURCE, 10), ["alice"])

    def test_source_log_with_other_limits(self):
        self.assertEqual(self.ask(SOURCE, 6), [])
        self.assertEqual(self.ask(SOURCE, 7), ["alice"])
        self.assertEqual(self.ask(SOURCE, 12), ["alice", "bob"])
        self.assertEqual(self.ask(SOURCE, 15), ["alice", "bob", "carol"])

    def test_length_equal_to_limit_and_start_at_zero(self):
        self.assertEqual(self.ask([(0, "bob", "signin"), (5, "bob", "signout")], 5), ["bob"])
        self.assertEqual(self.ask([(0, "bob", "signin"), (6, "bob", "signout")], 5), [])

    def test_zero_length_session(self):
        self.assertEqual(self.ask([(4, "ann", "signin"), (4, "ann", "signout")], 0), ["ann"])

    def test_unfinished_session(self):
        self.assertEqual(self.ask([(0, "eve", "signin")], 100), [])

    def test_empty_log(self):
        self.assertEqual(self.ask([], 3), [])

    def test_later_session_is_short(self):
        log = [(0, "bob", "signin"), (90, "bob", "signout"),
               (91, "bob", "signin"), (92, "bob", "signout")]
        self.assertEqual(self.ask(log, 5), ["bob"])

    def test_earlier_session_is_short_and_user_listed_once(self):
        log = [(0, "bob", "signin"), (1, "bob", "signout"),
               (1, "bob", "signin"), (2, "bob", "signout"),
               (3, "bob", "signin"), (99, "bob", "signout")]
        self.assertEqual(self.ask(log, 5), ["bob"])

    def test_sign_out_without_sign_in_is_ignored(self):
        self.assertEqual(self.ask([(2, "bob", "signout")], 5), [])
        log = [(0, "bob", "signin"), (50, "bob", "signout"), (51, "bob", "signout")]
        self.assertEqual(self.ask(log, 5), [])

    def test_code_point_order(self):
        log = []
        for user in ["u2", "adam", "u10", "Zed"]:
            log += [(7, user, "signin"), (7, user, "signout")]
        self.assertEqual(self.ask(log, 0), ["Zed", "adam", "u10", "u2"])

    def test_code_point_order_outside_ascii(self):
        log = []
        for user in ["\u00e9ve", "zoe", "\u0661", "1"]:
            log += [(0, user, "signin"), (0, user, "signout")]
        self.assertEqual(self.ask(log, 0), ["1", "zoe", "\u00e9ve", "\u0661"])

    def test_ties_follow_the_listed_order(self):
        # Bob closes a long session and opens a new one at the same time as others.
        log = [(0, "bob", "signin"), (9, "amy", "signin"), (9, "bob", "signout"),
               (9, "bob", "signin"), (9, "amy", "signout"), (12, "bob", "signout")]
        self.assertEqual(self.ask(log, 0), ["amy"])
        self.assertEqual(self.ask(log, 2), ["amy"])
        self.assertEqual(self.ask(log, 3), ["amy", "bob"])

    def test_invalid_records(self):
        bad_logs = [
            [(0, "a", "signin"), (1, "a", "signin")],
            [(5, "a", "signin"), (4, "a", "signout")],
            [(-1, "a", "signin")],
            [(0, "a", "login")],
            [(0, "a", "SIGNIN")],
            [(0, "", "signin")],
        ]
        for log in bad_logs:
            with self.subTest(log=log), self.assertRaises(ValueError):
                self.ask(log, 5)

    def test_negative_limit(self):
        with self.assertRaises(ValueError):
            self.ask(SOURCE, -1)

    def test_random_against_brute_force(self):
        rng = random.Random(45)
        for _ in range(2000):
            log = random_log(rng)
            for limit in (0, rng.randint(1, 15)):
                self.assertEqual(self.ask(log, limit), brute_force(log, limit), (log, limit))


class FunctionTests(BothFormsMixin, unittest.TestCase):
    def ask(self, records, max_time):
        return users_with_short_session(records, max_time)

    def test_one_pass_input(self):
        self.assertEqual(users_with_short_session(iter(SOURCE), 10), ["alice"])

    def test_largest_size(self):
        n = 100_000
        log = [(i, f"u{i:06d}", "signin") for i in range(n)]
        log += [(n + 2 * i, f"u{i:06d}", "signout") for i in range(n)]
        # User i has length n + i, so users 0 to 10 qualify.
        self.assertEqual(users_with_short_session(log, n + 10),
                         [f"u{i:06d}" for i in range(11)])


class SessionLogTests(BothFormsMixin, unittest.TestCase):
    def ask(self, records, max_time):
        return SessionLog(records).users_within(max_time)

    def test_repeated_questions(self):
        log = SessionLog(SOURCE)
        self.assertEqual(log.users_within(15), ["alice", "bob", "carol"])
        self.assertEqual(log.users_within(0), [])
        self.assertEqual(log.users_within(15), ["alice", "bob", "carol"])


class TextTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(answer_text(SOURCE_TEXT), "alice")

    def test_several_users_and_trailing_blank_lines(self):
        text = SOURCE_TEXT.replace("6 10", "6 12") + "\n\n"
        self.assertEqual(answer_text(text), "alice bob")

    def test_no_user_gives_empty_line(self):
        self.assertEqual(answer_text("1 5\n0 eve signin\n"), "")

    def test_zero_records(self):
        self.assertEqual(answer_text("0 5\n"), "")

    def test_windows_line_ends(self):
        self.assertEqual(answer_text(SOURCE_TEXT.replace("\n", "\r\n")), "alice")

    def test_malformed_text(self):
        bad_texts = [
            "", "1\n0 a signin", "2 5\n0 a signin", "0 5\n0 a signin",
            "1 5\n0 a", "1 5\n0 a b signin", "1 -5\n0 a signin",
            "1 5\n+1 a signin", "1 5\n1_0 a signin", "1 5\n\u0663 a signin",
            "1 5\n1.5 a signin", "1 5\n0 a login", "1 \u0665\n0 a signin",
            "2 5\n0 a signin\n\n1 a signout", "1 5\n-0 a signin", " \n ",
        ]
        for text in bad_texts:
            with self.subTest(text=text), self.assertRaises(ValueError):
                answer_text(text)


if __name__ == "__main__":
    unittest.main()
