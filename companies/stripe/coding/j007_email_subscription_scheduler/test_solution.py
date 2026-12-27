"""Tests for the email subscription scheduler."""
import contextlib
import copy
import io
import random
import unittest

from solution import Email, email_timeline, format_timeline, send_emails

SCHEDULE = {"start": "Welcome", -15: "Upcoming expiration", "end": "Expired"}


def user(name, plan, start, duration):
    return {"name": name, "plan": plan, "account_date": start, "duration": duration}


def plan_change(name, day, plan):
    return {"name": name, "change_date": day, "new_plan": plan}


def renewal(name, day, extension):
    return {"name": name, "change_date": day, "extension": extension}


USERS = [user("John", "Silver", 0, 30), user("Alice", "Gold", 1, 15)]

SOURCE_OUTPUT = """\
0:  [Welcome] Subscription for John (Silver)
1:  [Welcome] Subscription for Alice (Gold)
1:  [Upcoming expiration] Subscription for Alice (Gold)
3:  [Renewed] Subscription for Alice (Gold)
5:  [Changed] Subscription for John (Gold)
15: [Upcoming expiration] Subscription for John (Gold)
16: [Upcoming expiration] Subscription for Alice (Gold)
30: [Expired] Subscription for John (Gold)
31: [Expired] Subscription for Alice (Gold)"""


def brute_force(users, schedule, changes, early):
    """Walk over every day and check every user and rule against the current end date."""
    state = {u["name"]: [u["plan"], u["account_date"] + u["duration"]] for u in users}
    horizon = 1 + sum(u["account_date"] + u["duration"] for u in users)
    horizon += sum(c.get("extension", 0) for c in changes)
    horizon += max([k for k in schedule if isinstance(k, int)] + [0])
    horizon = max([horizon] + [c["change_date"] for c in changes])
    starts = {u["name"]: u["account_date"] for u in users}
    out = []
    for day in range(horizon + 1):
        renewed_today = set()
        for kind, title in (("new_plan", "Changed"), ("extension", "Renewed")):
            for change in changes:
                name = change["name"]
                if change["change_date"] != day or kind not in change:
                    continue
                if not starts[name] <= day <= state[name][1]:
                    continue
                if kind == "new_plan":
                    state[name][0] = change[kind]
                else:
                    state[name][1] += change[kind]
                    renewed_today.add(name)
                out.append((day, title, name, state[name][0]))
        for u in users:
            name = u["name"]
            plan, end = state[name]
            for key, title in schedule.items():
                if key == "start":
                    fires = day == starts[name]
                else:
                    target = end + (0 if key == "end" else key)
                    if early == "clamp":
                        target = max(target, starts[name])
                    fires = target == day >= starts[name] and name not in renewed_today
                if fires:
                    out.append((day, title, name, plan))
    return out


class ExampleTests(unittest.TestCase):
    def test_source_example_task_3(self):
        changes = [plan_change("John", 5, "Gold"), renewal("Alice", 3, 15)]
        emails = email_timeline(USERS, SCHEDULE, changes)
        self.assertEqual(format_timeline(emails, aligned=True), SOURCE_OUTPUT.split("\n"))

    def test_task_1_printed(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            result = send_emails(USERS, SCHEDULE)
        self.assertIsNone(result)
        self.assertEqual(buffer.getvalue(), (
            "0: [Welcome] Subscription for John (Silver)\n"
            "1: [Welcome] Subscription for Alice (Gold)\n"
            "1: [Upcoming expiration] Subscription for Alice (Gold)\n"
            "15: [Upcoming expiration] Subscription for John (Silver)\n"
            "16: [Expired] Subscription for Alice (Gold)\n"
            "30: [Expired] Subscription for John (Silver)\n"))

    def test_task_2_printed(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            send_emails(USERS, SCHEDULE, [plan_change("John", 5, "Gold")])
        self.assertEqual(buffer.getvalue(), (
            "0: [Welcome] Subscription for John (Silver)\n"
            "1: [Welcome] Subscription for Alice (Gold)\n"
            "1: [Upcoming expiration] Subscription for Alice (Gold)\n"
            "5: [Changed] Subscription for John (Gold)\n"
            "15: [Upcoming expiration] Subscription for John (Gold)\n"
            "16: [Expired] Subscription for Alice (Gold)\n"
            "30: [Expired] Subscription for John (Gold)\n"))


class RuleTests(unittest.TestCase):
    def check(self, users, changes, expected, schedule=SCHEDULE, **options):
        got = email_timeline(users, schedule, changes, **options)
        self.assertEqual([tuple(email) for email in got], expected)

    def test_records_have_named_fields(self):
        email = email_timeline([user("A", "P", 2, 3)], {"end": "Bye"})[0]
        self.assertEqual(email, Email(day=5, title="Bye", name="A", plan="P"))

    def test_empty_inputs(self):
        self.assertEqual(email_timeline([], SCHEDULE), [])
        self.assertEqual(email_timeline(USERS, {}), [])
        self.assertEqual(format_timeline([]), [])
        self.assertEqual(format_timeline([], aligned=True), [])

    def test_early_email_skip_and_clamp(self):
        users = [user("Bo", "Basic", 0, 10)]
        self.check(users, [], [(0, "Welcome", "Bo", "Basic"), (10, "Expired", "Bo", "Basic")])
        self.check(users, [], [(0, "Welcome", "Bo", "Basic"),
                               (0, "Upcoming expiration", "Bo", "Basic"),
                               (10, "Expired", "Bo", "Basic")], early="clamp")

    def test_early_boundary_one_day_apart(self):
        rules = {-5: "Soon"}
        self.check([user("A", "P", 3, 5)], [], [(3, "Soon", "A", "P")], rules)
        self.check([user("A", "P", 3, 4)], [], [], rules)

    def test_same_day_change_comes_before_notifications(self):
        self.check([user("A", "Old", 0, 20)], [plan_change("A", 5, "New")], [
            (0, "Welcome", "A", "Old"), (5, "Changed", "A", "New"),
            (5, "Upcoming expiration", "A", "New"), (20, "Expired", "A", "New")])

    def test_same_day_order_across_users_and_kinds(self):
        users = [user("A", "P", 0, 9), user("B", "P", 0, 5)]
        changes = [renewal("A", 5, 1), plan_change("B", 5, "Q"), plan_change("A", 5, "R")]
        self.check(users, changes, [
            (5, "Changed", "B", "Q"), (5, "Changed", "A", "R"), (5, "Renewed", "A", "R"),
            (5, "End", "B", "Q"), (10, "End", "A", "R")], {"end": "End"})

    def test_same_day_notifications_follow_user_then_schedule_order(self):
        users = [user("Z", "P", 0, 4), user("A", "P", 0, 4)]
        self.check(users, [], [(3, "Second", "Z", "P"), (3, "Second", "A", "P"),
                               (4, "Last", "Z", "P"), (4, "Also", "Z", "P"),
                               (4, "Last", "A", "P"), (4, "Also", "A", "P")],
                   {"end": "Last", 0: "Also", -1: "Second"})

    def test_two_plan_changes_on_one_day_last_wins(self):
        changes = [plan_change("A", 2, "X"), plan_change("A", 2, "B")]
        self.check([user("A", "P", 0, 4)], changes, [
            (2, "Changed", "A", "X"), (2, "Changed", "A", "B"), (4, "End", "A", "B")],
            {"end": "End"})

    def test_two_renewals_on_one_day_add_up(self):
        self.check([user("A", "P", 0, 4)], [renewal("A", 2, 3), renewal("A", 2, 5)], [
            (2, "Renewed", "A", "P"), (2, "Renewed", "A", "P"), (12, "End", "A", "P")],
            {"end": "End"})

    def test_renewal_on_end_date_cancels_expired(self):
        # The new "Upcoming expiration" day equals the renewal day, so it is not sent either.
        self.check([user("A", "P", 1, 15)], [renewal("A", 16, 15)], [
            (1, "Welcome", "A", "P"), (1, "Upcoming expiration", "A", "P"),
            (16, "Renewed", "A", "P"), (31, "Expired", "A", "P")])

    def test_new_email_one_day_after_renewal_is_sent(self):
        self.check([user("A", "P", 1, 15)], [renewal("A", 16, 16)], [
            (1, "Welcome", "A", "P"), (1, "Upcoming expiration", "A", "P"),
            (16, "Renewed", "A", "P"), (17, "Upcoming expiration", "A", "P"),
            (32, "Expired", "A", "P")])

    def test_renewal_on_start_day_keeps_welcome(self):
        self.check([user("A", "P", 1, 15)], [renewal("A", 1, 5)], [
            (1, "Renewed", "A", "P"), (1, "Welcome", "A", "P"),
            (6, "Upcoming expiration", "A", "P"), (21, "Expired", "A", "P")])

    def test_change_on_end_date_applies_and_one_day_later_does_not(self):
        users, rules = [user("A", "P", 0, 4)], {"end": "End"}
        self.check(users, [plan_change("A", 4, "Q")],
                   [(4, "Changed", "A", "Q"), (4, "End", "A", "Q")], rules)
        self.check(users, [plan_change("A", 5, "Q")], [(4, "End", "A", "P")], rules)
        self.check(users, [renewal("A", 5, 9)], [(4, "End", "A", "P")], rules)

    def test_change_before_account_date_is_skipped(self):
        users, rules = [user("A", "P", 3, 4)], {"start": "Hi"}
        self.check(users, [plan_change("A", 2, "Q")], [(3, "Hi", "A", "P")], rules)
        self.check(users, [plan_change("A", 3, "Q")],
                   [(3, "Changed", "A", "Q"), (3, "Hi", "A", "Q")], rules)

    def test_extension_moves_expiry_past_a_later_change(self):
        changes = [plan_change("A", 20, "Q"), renewal("A", 3, 15)]
        self.check([user("A", "P", 1, 15)], changes, [
            (3, "Renewed", "A", "P"), (20, "Changed", "A", "Q"), (31, "End", "A", "Q")],
            {"end": "End"})

    def test_extension_adds_to_current_end_each_time(self):
        self.check([user("A", "P", 0, 10)], [renewal("A", 8, 10), renewal("A", 1, 5)], [
            (1, "Renewed", "A", "P"), (8, "Renewed", "A", "P"), (25, "End", "A", "P")],
            {"end": "End"})

    def test_zero_duration(self):
        self.check([user("A", "P", 7, 0)], [],
                   [(7, "Hi", "A", "P"), (7, "End", "A", "P")], {"start": "Hi", "end": "End"})

    def test_positive_offset(self):
        self.check([user("A", "P", 0, 5)], [], [(8, "Come back", "A", "P")], {3: "Come back"})

    def test_inputs_are_not_modified(self):
        users, schedule = copy.deepcopy(USERS), dict(SCHEDULE)
        changes = [plan_change("John", 5, "Gold"), renewal("Alice", 3, 15)]
        before = copy.deepcopy((users, schedule, changes))
        first = email_timeline(users, schedule, changes)
        self.assertEqual((users, schedule, changes), before)
        self.assertEqual(email_timeline(users, schedule, changes), first)

    def test_alignment_with_three_digit_days(self):
        emails = [Email(5, "T", "A", "P"), Email(120, "T", "A", "P")]
        self.assertEqual(format_timeline(emails, aligned=True), [
            "5:   [T] Subscription for A (P)", "120: [T] Subscription for A (P)"])


class ValidationTests(unittest.TestCase):
    def test_bad_users(self):
        for bad in ([user("A", "P", -1, 5)], [user("A", "P", 0, -1)], [user("A", "P", True, 5)],
                    [user("A", "P", 0, 1.5)], [user("A", "P", "0", 5)], [user(None, "P", 0, 5)],
                    [user("A", "P", 0, 5), user("A", "Q", 1, 5)], [{"name": "A", "plan": "P"}]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                email_timeline(bad, SCHEDULE)

    def test_bad_schedule_keys(self):
        for key in ("-15", "middle", True, 1.5, None):
            with self.subTest(key=key), self.assertRaises(ValueError):
                email_timeline(USERS, {key: "T"})

    def test_bad_changes(self):
        for bad in (renewal("Nobody", 3, 5), renewal("John", -1, 5), renewal("John", 3, 0),
                    renewal("John", 3, -4), {"name": "John", "change_date": 3},
                    {"name": "John", "change_date": 3, "new_plan": "X", "extension": 2},
                    {"name": "John", "new_plan": "X"}, plan_change("John", 3, None)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                email_timeline(USERS, SCHEDULE, [bad])

    def test_bad_early_option(self):
        with self.assertRaises(ValueError):
            email_timeline(USERS, SCHEDULE, early="other")


class RandomTests(unittest.TestCase):
    def test_against_day_by_day_simulation(self):
        rng = random.Random(7)
        for _ in range(3000):
            users = [user(f"U{i}", "P0", rng.randint(0, 6), rng.randint(0, 8))
                     for i in range(rng.randint(0, 3))]
            keys = rng.sample(["start", "end", -1, -2, -3, -5, -9, 0, 2], rng.randint(0, 5))
            schedule = {key: f"T{key}" for key in keys}
            changes = []
            for i in range(rng.randint(0, 6) if users else 0):
                name, day = rng.choice(users)["name"], rng.randint(0, 16)
                changes.append(plan_change(name, day, f"P{i + 1}") if rng.random() < 0.5
                               else renewal(name, day, rng.randint(1, 7)))
            early = rng.choice(["skip", "clamp"])
            got = [tuple(e) for e in email_timeline(users, schedule, changes, early=early)]
            self.assertEqual(got, brute_force(users, schedule, changes, early),
                             (users, schedule, changes, early))

    def test_large_input(self):
        users = [user(f"U{i}", "P", i % 50, 30) for i in range(2000)]
        changes = [renewal(f"U{i}", i % 50 + 5, 10) for i in range(2000)]
        got = email_timeline(users, SCHEDULE, changes)
        # Each user gets Welcome, Renewed, Upcoming expiration once and Expired once.
        self.assertEqual(len(got), 8000)
        self.assertEqual([e.day for e in got], sorted(e.day for e in got))


class AdversarialTests(unittest.TestCase):
    def test_renewal_on_account_date_replaces_clamped_emails(self):
        emails = email_timeline([user("A", "P", 4, 10)], SCHEDULE, [renewal("A", 4, 20)], early="clamp")
        self.assertEqual([(e.day, e.title) for e in emails],
                         [(4, "Renewed"), (4, "Welcome"), (19, "Upcoming expiration"), (34, "Expired")])

    def test_unsorted_renewals_depend_on_each_other(self):
        # The day 25 renewal is valid only through the day 10 renewal, which comes later in the list.
        changes = [renewal("A", 25, 5), renewal("A", 10, 15), renewal("A", 31, 9)]
        emails = email_timeline([user("A", "P", 0, 10)], {"end": "Expired"}, changes)
        self.assertEqual([(e.day, e.title) for e in emails],
                         [(10, "Renewed"), (25, "Renewed"), (30, "Expired")])

    def test_positive_offset_dies_with_a_renewal_and_not_after_expiry(self):
        schedule = {"end": "Expired", 0: "Same day", 3: "Win back"}
        emails = email_timeline([user("A", "P", 0, 5)], schedule, [renewal("A", 5, 1), renewal("A", 7, 1)])
        self.assertEqual([(e.day, e.title) for e in emails],
                         [(5, "Renewed"), (6, "Expired"), (6, "Same day"), (9, "Win back")])

    def test_far_apart_days(self):
        emails = email_timeline([user("A", "P", 10**15, 10**15)], {-1: "Soon"})
        self.assertEqual(emails, [Email(2 * 10**15 - 1, "Soon", "A", "P")])


if __name__ == "__main__":
    unittest.main()
