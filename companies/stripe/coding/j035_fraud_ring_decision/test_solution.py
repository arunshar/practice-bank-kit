import random
import time
import unittest
from fractions import Fraction

from solution import (
    RingTracker,
    direct_links,
    ring_size,
    ring_size_within,
    ring_size_without_trusted,
    rings_to_block,
    should_block,
    should_block_by_transactions,
)

LINES = [
    "T1,ana,a@x.test,dev1,card1",
    "T2,ben,b@x.test,dev1,card2",
    "T3,cam,c@x.test,dev3,card2",
    "T4,dee,d@x.test,dev4,card4",
    "T5,ana,a2@x.test,dev5,card5",
    "T6,eli,,dev5,card6",
    "T7,fay,dev4,dev7,card7",
]
SCORES = {"ana": 90, "ben": 80, "cam": 70, "dee": 95, "eli": 10, "fay": 20}
SCORED = [f"{line},{score}" for line, score in zip(LINES, [90, 80, 70, 95, 30, 10, 20])]


def slow_links(lines):
    """User -> users that share an identifier, by comparing all pairs of lines."""
    rows = [line.split(",") for line in lines]
    links = {row[1]: set() for row in rows}
    for a in rows:
        for b in rows:
            if a[1] != b[1] and any(a[k] and a[k] == b[k] for k in (2, 3, 4)):
                links[a[1]].add(b[1])
    return links


def slow_ring(lines, target, rounds=None):
    """Grow a set by whole rounds until it stops changing or rounds run out."""
    links = slow_links(lines)
    ring = {target}
    while rounds is None or rounds > 0:
        bigger = ring.union(*(links[user] for user in ring))
        if bigger == ring:
            break
        ring = bigger
        if rounds is not None:
            rounds -= 1
    return ring


def slow_average_block(values, threshold):
    return bool(values) and Fraction(sum(values), len(values)) >= threshold


def random_lines(rng, users, count):
    pool = rng.randint(2, 12)

    def pick(prefix):
        return "" if rng.random() < 0.35 else prefix + str(rng.randrange(pool))

    # The same prefix for every kind checks that the kinds stay apart.
    return [f"T{i},{rng.choice(users)},{pick('v')},{pick('v')},{pick('v')}"
            for i in range(count)]


class ExampleTests(unittest.TestCase):
    def test_direct_links(self):
        self.assertEqual(direct_links(LINES, "ana"), ["ben", "eli"])
        self.assertEqual(direct_links(LINES, "ben"), ["ana", "cam"])
        self.assertEqual(direct_links(LINES, "dee"), [])

    def test_ring_size(self):
        for user in ("ana", "ben", "cam", "eli"):
            self.assertEqual(ring_size(LINES, user), 4)
        self.assertEqual(ring_size(LINES, "dee"), 1)
        self.assertEqual(ring_size(LINES, "fay"), 1)

    def test_should_block(self):
        self.assertIs(should_block(LINES, "ana", SCORES, ["eli"], 80), True)
        self.assertIs(should_block(LINES, "ana", SCORES, ["eli"], 81), False)
        self.assertIs(should_block(LINES, "ana", SCORES, [], 80), False)
        everyone = ["ana", "ben", "cam", "eli"]
        self.assertIs(should_block(LINES, "ana", SCORES, everyone, 0), False)

    def test_without_trusted(self):
        self.assertEqual(ring_size_without_trusted(LINES, "ana", ["ben"]), 2)
        self.assertEqual(ring_size_without_trusted(LINES, "cam", ["ben"]), 1)
        self.assertEqual(ring_size_without_trusted(LINES, "ana", []), 4)
        self.assertEqual(ring_size_without_trusted(LINES, "ben", ["ben"]), 1)

    def test_by_transactions(self):
        self.assertIs(should_block_by_transactions(SCORED, "ana", ["eli"], 67), True)
        self.assertIs(should_block_by_transactions(SCORED, "ana", ["eli"], 68), False)

    def test_within_degrees(self):
        sizes = [ring_size_within(LINES, "cam", k) for k in (0, 1, 2, 3, 6)]
        self.assertEqual(sizes, [1, 2, 3, 4, 4])

    def test_rings_to_block(self):
        self.assertEqual(rings_to_block(LINES, SCORES, ["eli"], 80),
                         [["ana", "ben", "cam", "eli"], ["dee"]])
        self.assertEqual(rings_to_block(LINES, SCORES, ["eli"], 96), [])

    def test_tracker(self):
        tracker = RingTracker(SCORES, ["eli"], 80)
        sizes = []
        blocks = []
        for line in LINES:
            tracker.add(line)
            sizes.append(tracker.ring_size("ana"))
            blocks.append(tracker.should_block("ana"))
        self.assertEqual(sizes, [1, 2, 3, 3, 3, 4, 4])
        self.assertEqual(blocks, [True] * 7)
        self.assertFalse(tracker.should_block("fay"))


class EdgeTests(unittest.TestCase):
    def test_empty_identifiers_match_nothing(self):
        lines = ["1,a,,,", "2,b,,,", "3,c,, ,"]
        self.assertEqual(ring_size(lines, "a"), 1)
        self.assertEqual(direct_links(lines, "a"), [])
        self.assertEqual(ring_size_within(lines, "a", 5), 1)

    def test_spaces_are_removed_and_case_matters(self):
        lines = [" 1 , a , E@x , , ", "2,b,E@x,,", "3,c,e@x,,"]
        self.assertEqual(direct_links(lines, "a"), ["b"])
        self.assertEqual(ring_size(lines, "c"), 1)

    def test_one_user_joins_two_groups_through_two_transactions(self):
        lines = ["1,a,,d1,", "2,b,,,c1", "3,x,,d1,", "4,x,,,c1"]
        self.assertEqual(ring_size(lines, "a"), 3)
        self.assertEqual(ring_size_without_trusted(lines, "a", ["x"]), 1)

    def test_shared_identifier_survives_when_its_trusted_user_is_ignored(self):
        lines = ["1,t,,d1,", "2,a,,d1,", "3,b,,d1,"]
        self.assertEqual(ring_size_without_trusted(lines, "a", ["t"]), 2)

    def test_trusted_user_still_links_in_the_base_rule(self):
        # The bridge t is trusted. Members a (100) and b (0) average 50.
        lines = ["1,a,,d1,", "2,t,,d1,c1", "3,b,,,c1"]
        scores = {"a": 100, "b": 0}
        self.assertTrue(should_block(lines, "a", scores, ["t"], 50))
        self.assertFalse(should_block(lines, "a", scores, ["t"], 51))

    def test_trusted_target_is_judged_by_the_others(self):
        lines = ["1,a,,d1,", "2,t,,d1,"]
        self.assertTrue(should_block(lines, "t", {"a": 60, "t": 0}, ["t"], 60))

    def test_average_is_per_user_not_per_transaction(self):
        lines = ["1,a,,d1,", "2,a,,d1,", "3,a,,d1,", "4,b,,d1,"]
        self.assertFalse(should_block(lines, "a", {"a": 100, "b": 0}, [], 51))
        scored = ["1,a,,d1,,100", "2,a,,d1,,100", "3,a,,d1,,100", "4,b,,d1,,0"]
        self.assertTrue(should_block_by_transactions(scored, "a", [], 75))
        self.assertFalse(should_block_by_transactions(scored, "a", [], 76))

    def test_average_is_not_rounded(self):
        lines = ["1,a,,d,", "2,b,,d,", "3,c,,d,"]
        # The average is 79.67, which is below 80.
        self.assertFalse(should_block(lines, "a", {"a": 80, "b": 80, "c": 79}, [], 80))
        self.assertTrue(should_block(lines, "a", {"a": 80, "b": 80, "c": 79}, [], 79))

    def test_ring_of_one_and_zero_threshold(self):
        self.assertTrue(should_block(["1,a,,,"], "a", {"a": 0}, [], 0))
        self.assertFalse(should_block(["1,a,,,"], "a", {"a": 0}, ["a"], 0))
        self.assertTrue(should_block(["1,a,,,"], "a", {"a": 100}, [], 100))
        self.assertFalse(should_block_by_transactions(["1,a,,,,9"], "a", ["a"], 0))

    def test_two_big_groups_join_late(self):
        # The last line joins both groups, and it names only identifiers seen before.
        lines = [f"a{i},a{i},,left," for i in range(5)] + [f"b{i},b{i},,,right" for i in range(3)]
        self.assertEqual(ring_size(lines, "a4"), 5)
        lines.append("x,b0,,left,right")
        for user in ("a4", "b2", "b0"):
            self.assertEqual(ring_size(lines, user), 8)
        self.assertEqual([ring_size_within(lines, "b2", k) for k in (0, 1, 2)], [1, 3, 8])
        scores = {f"a{i}": 0 for i in range(5)} | {f"b{i}": 80 for i in range(3)}
        self.assertTrue(should_block(lines, "a0", scores, [], 30))
        self.assertFalse(should_block(lines, "a0", scores, [], 31))

    def test_trusted_names_and_scores_outside_the_data_change_nothing(self):
        lines = ["1,a,,d1,", "2,b,,d1,"]
        self.assertTrue(should_block(lines, "a", {"a": 40, "b": 60, "ghost": 0}, ["zed"], 50))
        self.assertEqual(ring_size_without_trusted(lines, "a", ["zed"]), 2)

    def test_same_text_in_two_kinds_does_not_link(self):
        lines = ["1,a,same,,", "2,b,,same,", "3,c,,,same"]
        self.assertEqual([ring_size(lines, u) for u in "abc"], [1, 1, 1])
        self.assertEqual(direct_links(lines, "b"), [])

    def test_no_transactions(self):
        self.assertEqual(rings_to_block([], {}, [], 50), [])
        with self.assertRaises(ValueError):
            ring_size([], "a")

    def test_missing_scores(self):
        lines = ["1,a,,d1,", "2,b,,d1,", "3,z,,,"]
        with self.assertRaises(ValueError):
            should_block(lines, "a", {"a": 5}, [], 50)
        self.assertFalse(should_block(lines, "a", {"a": 5}, ["b"], 50))
        with self.assertRaises(ValueError):
            rings_to_block(lines, {"a": 5}, ["b"], 50)

    def test_input_is_not_changed(self):
        lines, scores, trusted = list(LINES), dict(SCORES), ["eli"]
        should_block(lines, "ana", scores, trusted, 80)
        rings_to_block(lines, scores, trusted, 80)
        self.assertEqual((lines, scores, trusted), (LINES, SCORES, ["eli"]))


class ValidationTests(unittest.TestCase):
    def test_bad_strings(self):
        for bad in ("", "1,a,e,d", "1,a,e,d,c,9", ",a,e,d,c", "1, ,e,d,c", None, 7):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ring_size(["9,a,,,", bad], "a")

    def test_repeated_transaction_id_and_bare_string(self):
        with self.assertRaises(ValueError):
            ring_size(["1,a,,,", "1,b,,,"], "a")
        with self.assertRaises(ValueError):
            ring_size("1,a,,,", "a")

    def test_unknown_target(self):
        calls = [
            lambda: direct_links(LINES, "zed"),
            lambda: ring_size(LINES, "zed"),
            lambda: ring_size(LINES, "dev1"),
            lambda: should_block(LINES, "zed", SCORES, [], 50),
            lambda: ring_size_without_trusted(LINES, "zed", ["zed"]),
            lambda: ring_size_within(LINES, "zed", 1),
            lambda: should_block_by_transactions(SCORED, "zed", [], 50),
        ]
        for number, call in enumerate(calls):
            with self.subTest(number=number), self.assertRaises(ValueError):
                call()

    def test_bad_scores_and_thresholds(self):
        for bad in (-1, 101, 50.0, True, "50", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    should_block(LINES, "ana", SCORES, [], bad)
                with self.assertRaises(ValueError):
                    should_block(LINES, "ana", {**SCORES, "ana": bad}, [], 50)
                with self.assertRaises(ValueError):
                    RingTracker(SCORES, [], bad)

    def test_bad_score_text(self):
        # The last three are an Arabic-Indic digit, a superscript and an underscore.
        for bad in ("", "-1", "+5", "101", "5.0", "\u0665", "\u00b2", "1_0"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                should_block_by_transactions([f"1,a,,,,{bad}"], "a", [], 0)
        self.assertTrue(should_block_by_transactions(["1,a,,,,100"], "a", [], 100))

    def test_bare_string_as_trusted(self):
        with self.assertRaises(ValueError):
            should_block(LINES, "ana", SCORES, "eli", 80)

    def test_bad_degrees(self):
        for bad in (-1, 1.0, True, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ring_size_within(LINES, "ana", bad)

    def test_tracker_rejects_without_change(self):
        tracker = RingTracker({"a": 10, "b": 90}, [], 50)
        tracker.add("1,a,,d1,")
        for bad in ("1,b,,d1,", "2,nobody,,d1,", "3,b,d1", "4,,,d1,"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                tracker.add(bad)
        self.assertEqual(tracker.ring_size("a"), 1)
        with self.assertRaises(ValueError):
            tracker.ring_size("nobody")
        with self.assertRaises(ValueError):
            tracker.should_block("b")
        tracker.add("2,b,,d1,")  # id 2 is still free after the rejection
        self.assertEqual(tracker.ring_size("a"), 2)
        self.assertTrue(tracker.should_block("a"))


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(35)
        users = [f"u{i}" for i in range(9)]
        for _ in range(500):
            lines = random_lines(rng, users, rng.randint(1, 14))
            present = sorted({line.split(",")[1] for line in lines})
            target = rng.choice(present)
            scores = {user: rng.randint(0, 100) for user in users}
            trusted = [user for user in users if rng.random() < 0.3]
            ring = slow_ring(lines, target)
            values = [scores[user] for user in ring if user not in trusted]
            # Half of the time, sit exactly on or next to the average.
            threshold = rng.randint(0, 100)
            if values and rng.random() < 0.5:
                near = sum(values) // len(values) + rng.randint(0, 1)
                threshold = min(100, near)
            expected = slow_average_block(values, threshold)

            self.assertEqual(direct_links(lines, target), sorted(slow_links(lines)[target]))
            self.assertEqual(ring_size(lines, target), len(ring))
            self.assertEqual(should_block(lines, target, scores, trusted, threshold), expected)
            for limit in range(4):
                self.assertEqual(ring_size_within(lines, target, limit),
                                 len(slow_ring(lines, target, limit)))

            if target in trusted:
                kept_size = 1
            else:
                kept = [line for line in lines if line.split(",")[1] not in trusted]
                kept_size = len(slow_ring(kept, target))
            self.assertEqual(ring_size_without_trusted(lines, target, trusted), kept_size)

            all_rings = {tuple(sorted(slow_ring(lines, user))) for user in present}
            blocked = [list(group) for group in sorted(all_rings) if slow_average_block(
                [scores[u] for u in group if u not in trusted], threshold)]
            self.assertEqual(rings_to_block(lines, scores, trusted, threshold), blocked)

            points = [rng.randint(0, 100) for _ in lines]
            scored = [f"{line},{p}" for line, p in zip(lines, points)]
            used = [p for line, p in zip(lines, points)
                    if line.split(",")[1] in ring and line.split(",")[1] not in trusted]
            self.assertEqual(should_block_by_transactions(scored, target, trusted, threshold),
                             slow_average_block(used, threshold))

    def test_tracker_against_batch(self):
        rng = random.Random(53)
        users = [f"u{i}" for i in range(8)]
        for _ in range(120):
            lines = random_lines(rng, users, 12)
            scores = {user: rng.randint(0, 100) for user in users}
            trusted = [user for user in users if rng.random() < 0.3]
            threshold = rng.randint(20, 80)
            tracker = RingTracker(scores, trusted, threshold)
            for end, line in enumerate(lines, 1):
                tracker.add(line)
                for user in {row.split(",")[1] for row in lines[:end]}:
                    ring = slow_ring(lines[:end], user)
                    values = [scores[u] for u in ring if u not in trusted]
                    self.assertEqual(tracker.ring_size(user), len(ring))
                    self.assertEqual(tracker.should_block(user),
                                     slow_average_block(values, threshold))


class ScaleTests(unittest.TestCase):
    def test_long_chain_and_shared_device(self):
        n = 20_000
        # User i shares a device with user i - 1 and a card with user i + 1, or
        # the other way round, so the links form one chain of n users.
        chain = []
        for i in range(n):
            left, right = f"k{i // 2}", f"k{(i + 1) // 2}"
            chain.append(f"{i},u{i},,{left},c{right}")
        star = [f"{i},u{i},,same,same" for i in range(n)]
        start = time.perf_counter()
        self.assertEqual(ring_size(chain, "u0"), n)
        self.assertEqual(ring_size_within(chain, "u0", 6), 7)
        self.assertEqual(ring_size_within(chain, "u0", n), n)
        self.assertEqual(ring_size(star, "u5"), n)
        self.assertEqual(ring_size_within(star, "u5", 6), n)
        self.assertLess(time.perf_counter() - start, 8)


if __name__ == "__main__":
    unittest.main()
