import random
import time
import unittest
from fractions import Fraction

from solution import (
    RingTracker,
    find_direct_links,
    fraud_ring_size,
    ring_size_within,
    ring_size_without_trusted,
    rings_to_block,
    should_block_by_rows,
    should_block_custom,
    should_block_ring,
)

ROWS = [
    "ana,dev1,card1,90",
    "ben,dev1,card2,0",
    "cam,dev3,card2,60",
    "dee,dev4,card4,95",
    "ana,dev5,card5,90",
    "eli,dev5,card6,78",
    "fay,card4,dev4,20",
]
SCORES = {"ana": 90, "ben": 0, "cam": 60, "dee": 95, "eli": 78, "fay": 20}


def cut(rows, fields):
    """Keep only the first fields of each row, which gives the Task 1 or Task 2 format."""
    return [",".join(row.split(",")[:fields]) for row in rows]


def rescore(rows, **changes):
    """Return the rows with new scores for the named users."""
    parts = [row.split(",") for row in rows]
    return [",".join(p[:3] + [str(changes.get(p[0], p[3]))]) for p in parts]


PLAIN = cut(ROWS, 3)


def slow_links(lines, kinds):
    """User -> users that share an identifier, by comparing all pairs of lines."""
    rows = [line.split(",") for line in lines]
    links = {row[0]: set() for row in rows}
    for a in rows:
        for b in rows:
            if a[0] != b[0] and any(a[k] and a[k] == b[k] for k in range(1, 1 + kinds)):
                links[a[0]].add(b[0])
    return links


def slow_ring(lines, target, rounds=None):
    """Grow a set by whole rounds until it stops changing or rounds run out."""
    links = slow_links(lines, 2)
    if target not in links:
        return set()
    ring = {target}
    while rounds is None or rounds > 0:
        bigger = ring.union(*(links[user] for user in ring))
        if bigger == ring:
            break
        ring = bigger
        if rounds is not None:
            rounds -= 1
    return ring


def slow_answer(values):
    """The Task 3 rule with exact fractions. Zero scores are trusted users."""
    values = [v for v in values if v]
    return "true" if values and Fraction(sum(values), len(values)) > 75 else "false"


def random_lines(rng, users, count):
    pool = rng.randint(2, 12)

    def pick():
        # The same text pool for both columns checks that the kinds stay apart.
        return "" if rng.random() < 0.3 else "v" + str(rng.randrange(pool))

    return [f"{rng.choice(users)},{pick()},{pick()}" for _ in range(count)]


class SourceExampleTests(unittest.TestCase):
    def test_task_1(self):
        rows = ["Alice,D1", "Bob,D1", "Charlie,D2", "David,D3", "Eve,D1"]
        self.assertEqual(find_direct_links(rows, "Alice"), ["Bob", "Eve"])

    def test_task_2(self):
        rows = ["Alice,D1,CC1", "Bob,D1,CC2", "Charlie,D2,CC2", "David,D3,CC3", "Eve,D3,CC4"]
        self.assertEqual(fraud_ring_size(rows, "Alice"), 3)
        self.assertEqual(fraud_ring_size(rows, "Eve"), 2)

    def test_task_3(self):
        rows = ["Alice,D1,CC1,90", "Bob,D1,CC2,0", "Charlie,D2,CC2,80"]
        self.assertEqual(should_block_ring(rows, "Alice"), "true")


class TaskTests(unittest.TestCase):
    def test_direct_links_use_devices_and_one_step(self):
        devices = cut(ROWS, 2)
        self.assertEqual(find_direct_links(devices, "ana"), ["ben", "eli"])
        self.assertEqual(find_direct_links(devices, "ben"), ["ana"])
        self.assertEqual(find_direct_links(devices, "dee"), [])

    def test_ring_size(self):
        for user in ("ana", "ben", "cam", "eli"):
            self.assertEqual(fraud_ring_size(PLAIN, user), 4)
        for user in ("dee", "fay"):
            self.assertEqual(fraud_ring_size(PLAIN, user), 1)

    def test_block_decision(self):
        # The counted scores are 90, 60 and 78, so the average is 76.
        for user in ("ana", "ben", "cam", "eli", "dee"):
            self.assertEqual(should_block_ring(ROWS, user), "true")
        self.assertEqual(should_block_ring(ROWS, "fay"), "false")

    def test_average_of_exactly_75_does_not_block(self):
        self.assertEqual(should_block_ring(rescore(ROWS, cam=57), "ana"), "false")
        self.assertEqual(should_block_ring(rescore(ROWS, cam=58), "ana"), "true")
        self.assertEqual(should_block_ring(["a,d,c,75"], "a"), "false")
        self.assertEqual(should_block_ring(["a,d,c,76"], "a"), "true")

    def test_average_is_not_rounded(self):
        # The average is 75.33, which is above 75.
        self.assertEqual(should_block_ring(["a,d,,75", "b,d,,75", "c,d,,76"], "a"), "true")
        # The average is 74.67, which rounds to 75 and stays below it.
        self.assertEqual(should_block_ring(["a,d,,75", "b,d,,75", "c,d,,74"], "a"), "false")

    def test_trusted_bridge_between_two_risky_users(self):
        rows = ["a,d1,c1,100", "t,d1,c2,0", "b,d2,c2,60"]
        self.assertEqual(should_block_ring(rows, "a"), "true")
        self.assertEqual(should_block_ring(rows, "b"), "true")
        self.assertEqual(should_block_ring(rows, "t"), "true")
        # Without the bridge, b is alone with a score of 60.
        self.assertEqual(should_block_ring([rows[0], rows[2]], "b"), "false")

    def test_all_trusted(self):
        self.assertEqual(should_block_ring(["a,d,c,0", "b,d,x,0"], "a"), "false")
        self.assertEqual(should_block_ring(["a,d,c,0"], "a"), "false")

    def test_each_user_counts_once(self):
        # Per user the average is (90 + 50) / 2 = 70. Per row it is 80.
        rows = ["a,d,,90", "a,d,,90", "a,x,,90", "b,d,,50"]
        self.assertEqual(should_block_ring(rows, "a"), "false")

    def test_target_not_in_the_log(self):
        for name in ("zed", "dev1", ""):
            self.assertEqual(find_direct_links(cut(ROWS, 2), name), [])
            self.assertEqual(fraud_ring_size(PLAIN, name), 0)
            self.assertEqual(should_block_ring(ROWS, name), "false")
        self.assertEqual(find_direct_links([], "ana"), [])
        self.assertEqual(fraud_ring_size([], "ana"), 0)
        self.assertEqual(should_block_ring([], "ana"), "false")


class EdgeTests(unittest.TestCase):
    def test_empty_identifiers_match_nothing(self):
        lines = ["a,,", "b,,", "c, , "]
        self.assertEqual(fraud_ring_size(lines, "a"), 1)
        self.assertEqual(find_direct_links(["a,", "b,"], "a"), [])
        self.assertEqual(ring_size_within(lines, "a", 5), 1)

    def test_spaces_are_removed_and_case_matters(self):
        lines = [" a , D1 ", "b,D1", "c,d1"]
        self.assertEqual(find_direct_links(lines, "a"), ["b"])
        self.assertEqual(find_direct_links(lines, "c"), [])

    def test_results_use_character_order(self):
        self.assertEqual(find_direct_links(["t,d", "b,d", "Z,d", "a,d", "a,d"], "t"), ["Z", "a", "b"])

    def test_one_user_joins_two_groups_through_two_rows(self):
        lines = ["a,d1,", "b,,c1", "x,d1,", "x,,c1"]
        self.assertEqual(fraud_ring_size(lines, "a"), 3)

    def test_same_text_in_two_columns_does_not_link(self):
        lines = ["a,same,", "b,,same"]
        self.assertEqual([fraud_ring_size(lines, u) for u in "ab"], [1, 1])

    def test_two_big_groups_join_late(self):
        # The last line joins both groups, and it names only identifiers seen before.
        lines = [f"a{i},left," for i in range(5)] + [f"b{i},,right" for i in range(3)]
        self.assertEqual(fraud_ring_size(lines, "a4"), 5)
        lines.append("b0,left,right")
        for user in ("a4", "b2", "b0"):
            self.assertEqual(fraud_ring_size(lines, user), 8)
        self.assertEqual([ring_size_within(lines, "b2", k) for k in (0, 1, 2)], [1, 3, 8])

    def test_input_is_not_changed(self):
        rows = list(ROWS)
        should_block_ring(rows, "ana")
        rings_to_block(rows)
        self.assertEqual(rows, ROWS)


class VariantTests(unittest.TestCase):
    def test_without_trusted(self):
        sizes = [ring_size_without_trusted(ROWS, u) for u in ("ana", "cam", "ben", "zed")]
        self.assertEqual(sizes, [2, 1, 1, 0])
        # The two others share the device with each other, so they stay linked.
        self.assertEqual(ring_size_without_trusted(["t,d,,0", "a,d,,9", "b,d,,9"], "a"), 2)

    def test_trusted_user_on_a_device_that_others_share(self):
        rows = ["t,d,,0", "a,d,,80", "b,d,,90", "t,x,k,0", "c,x,k,60"]
        self.assertEqual([ring_size_without_trusted(rows, u) for u in "abct"], [2, 2, 1, 1])
        self.assertEqual([fraud_ring_size(cut(rows, 3), u) for u in "abct"], [4, 4, 4, 4])
        self.assertEqual(rings_to_block(rows), [["a", "b", "c", "t"]])  # the average is 76.67

    def test_late_trusted_bridge_changes_the_decision(self):
        tracker = RingTracker()
        tracker.add("a,d1,c1,100")
        tracker.add("b,d2,c2,40")
        self.assertEqual([tracker.should_block(u) for u in "abt"], ["true", "false", "false"])
        tracker.add("t,d1,c2,0")  # one trusted user joins both rings, and the average is 70
        self.assertEqual([tracker.should_block(u) for u in "abt"], ["false"] * 3)
        self.assertEqual(tracker.ring_size("t"), 3)

    def test_by_rows(self):
        self.assertEqual(should_block_by_rows(ROWS, "ana"), "true")  # 318 / 4 = 79.5
        mixed = [row if i != 4 else "ana,dev5,card5,30" for i, row in enumerate(ROWS)]
        self.assertEqual(should_block_by_rows(mixed, "ana"), "false")  # 258 / 4 = 64.5
        self.assertEqual(should_block_by_rows(["a,d,,90", "a,d,,90", "a,x,,90", "b,d,,50"], "a"), "true")
        self.assertEqual(should_block_by_rows(["a,d,,70", "a,d,,80"], "a"), "false")
        self.assertEqual(should_block_by_rows(ROWS, "zed"), "false")

    def test_within_degrees(self):
        sizes = [ring_size_within(PLAIN, "cam", k) for k in (0, 1, 2, 3, 6)]
        self.assertEqual(sizes, [1, 2, 3, 4, 4])
        self.assertEqual(ring_size_within(PLAIN, "zed", 3), 0)
        for bad in (-1, 1.0, True, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ring_size_within(PLAIN, "ana", bad)

    def test_rings_to_block(self):
        self.assertEqual(rings_to_block(ROWS), [["ana", "ben", "cam", "eli"], ["dee"]])
        self.assertEqual(rings_to_block(rescore(ROWS, cam=57)), [["dee"]])
        self.assertEqual(rings_to_block([]), [])

    def test_tracker(self):
        tracker = RingTracker()
        seen = []
        for row in ROWS:
            tracker.add(row)
            seen.append((tracker.ring_size("ana"), tracker.should_block("ana")))
        self.assertEqual(seen, [(1, "true"), (2, "true"), (3, "false"), (3, "false"),
                                (3, "false"), (4, "true"), (4, "true")])
        self.assertEqual((tracker.ring_size("zed"), tracker.should_block("zed")), (0, "false"))

    def test_tracker_rejects_without_change(self):
        tracker = RingTracker()
        tracker.add("a,d1,,80")
        for bad in ("a,d2,,81", "b,d1,80", "b,d1,,", ",d1,,80", "b,d1,,101"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                tracker.add(bad)
        self.assertEqual(tracker.ring_size("a"), 1)
        tracker.add("b,d2,,10")  # d2 is still free after the rejected row
        self.assertEqual(tracker.ring_size("a"), 1)
        self.assertEqual(tracker.should_block("a"), "true")
        tracker.add("a,d2,,80")
        self.assertEqual((tracker.ring_size("b"), tracker.should_block("b")), (2, "false"))

    def test_custom_rule(self):
        call = should_block_custom
        self.assertIs(call(PLAIN, "ana", SCORES, ["ben"], 76), True)  # a tie blocks
        self.assertIs(call(PLAIN, "ana", SCORES, ["ben"], 77), False)
        self.assertIs(call(PLAIN, "ana", SCORES, [], 57), True)  # 228 / 4 = 57
        self.assertIs(call(PLAIN, "ana", SCORES, [], 58), False)
        self.assertIs(call(PLAIN, "ana", SCORES, ["ana", "ben", "cam", "eli"], 0), False)
        self.assertIs(call(PLAIN, "zed", SCORES, [], 0), False)
        self.assertIs(call(PLAIN, "dee", {"dee": 5}, [], 5), True)
        with self.assertRaises(ValueError):
            call(PLAIN, "ana", {"ana": 5}, ["ben"], 50)
        with self.assertRaises(ValueError):
            call(PLAIN, "ana", SCORES, "ben", 50)
        for bad in (-1, 101, 50.0, True, "50", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    call(PLAIN, "ana", SCORES, [], bad)
                with self.assertRaises(ValueError):
                    call(PLAIN, "ana", {**SCORES, "ana": bad}, [], 50)


class ValidationTests(unittest.TestCase):
    def test_wrong_field_count(self):
        calls = [(find_direct_links, 2), (fraud_ring_size, 3), (should_block_ring, 4)]
        for call, fields in calls:
            for other in (1, 2, 3, 4):
                if other != fields:
                    with self.subTest(call=call.__name__, other=other), self.assertRaises(ValueError):
                        call(cut(ROWS, other), "ana")

    def test_bad_rows(self):
        for bad in ("", ",d,c", " ,d,c", None, 7):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                fraud_ring_size(["a,d,c", bad], "a")
        with self.assertRaises(ValueError):
            fraud_ring_size("a,d,c", "a")

    def test_bad_score_text(self):
        # The fifth to seventh are an Arabic-Indic digit, a superscript and an underscore.
        for bad in ("", "-1", "+5", "101", "\u0665", "\u00b2", "1_0", "5.0", "9" * 5000, "0050"):
            with self.subTest(bad=bad[:9]), self.assertRaises(ValueError):
                should_block_ring([f"a,d,c,{bad}"], "a")
        self.assertEqual(should_block_ring(["a,d,c,100"], "a"), "true")

    def test_conflicting_scores(self):
        rows = ["a,d,c,80", "z,x,y,10", "z,x,y,11"]
        for call in (should_block_ring, ring_size_without_trusted):
            with self.subTest(call=call.__name__), self.assertRaises(ValueError):
                call(rows, "a")
        with self.assertRaises(ValueError):
            rings_to_block(rows)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(35)
        users = [f"u{i}" for i in range(9)]
        for _ in range(600):
            lines = random_lines(rng, users, rng.randint(1, 14))
            present = sorted({line.split(",")[0] for line in lines})
            target = rng.choice(present + ["nobody"])
            scores = {user: rng.choice([0, 0, 74, 75, 76, rng.randint(1, 100)]) for user in users}
            rows = [f"{line},{scores[line.split(',')[0]]}" for line in lines]
            ring = slow_ring(lines, target)

            self.assertEqual(find_direct_links(cut(rows, 2), target),
                             sorted(slow_links(lines, 1).get(target, ())))
            self.assertEqual(fraud_ring_size(lines, target), len(ring))
            self.assertEqual(should_block_ring(rows, target), slow_answer([scores[u] for u in ring]))
            for limit in range(4):
                self.assertEqual(ring_size_within(lines, target, limit),
                                 len(slow_ring(lines, target, limit)))

            kept = [line for line in lines if scores[line.split(",")[0]]]
            alone = target in present and scores[target] == 0
            self.assertEqual(ring_size_without_trusted(rows, target),
                             1 if alone else len(slow_ring(kept, target)))

            all_rings = {tuple(sorted(slow_ring(lines, user))) for user in present}
            self.assertEqual(rings_to_block(rows), [
                list(g) for g in sorted(all_rings) if slow_answer([scores[u] for u in g]) == "true"])

            points = [rng.randint(0, 100) for _ in lines]
            used = [p for line, p in zip(lines, points) if line.split(",")[0] in ring]
            self.assertEqual(should_block_by_rows([f"{a},{p}" for a, p in zip(lines, points)], target),
                             slow_answer(used))

            trusted = [user for user in users if rng.random() < 0.3]
            values = [scores[user] for user in ring if user not in trusted]
            threshold = rng.randint(0, 100)
            if values and rng.random() < 0.5:
                threshold = min(100, sum(values) // len(values) + rng.randint(0, 1))
            self.assertEqual(should_block_custom(lines, target, scores, trusted, threshold),
                             bool(values) and Fraction(sum(values), len(values)) >= threshold)

    def test_tracker_against_batch(self):
        rng = random.Random(53)
        users = [f"u{i}" for i in range(8)]
        for _ in range(120):
            lines = random_lines(rng, users, 12)
            scores = {user: rng.choice([0, 75, 76, rng.randint(1, 100)]) for user in users}
            tracker = RingTracker()
            for end, line in enumerate(lines, 1):
                tracker.add(f"{line},{scores[line.split(',')[0]]}")
                for user in {row.split(",")[0] for row in lines[:end]}:
                    ring = slow_ring(lines[:end], user)
                    self.assertEqual(tracker.ring_size(user), len(ring))
                    self.assertEqual(tracker.should_block(user), slow_answer([scores[u] for u in ring]))


class ScaleTests(unittest.TestCase):
    def test_long_chain_and_shared_device(self):
        n = 20_000
        # User i shares a device with one neighbor and a card with the other,
        # so the links form one chain of n users.
        chain = []
        for i in range(n):
            left, right = f"k{i // 2}", f"k{(i + 1) // 2}"
            chain.append(f"u{i},{left},c{right}")
        star = [f"u{i},same,same" for i in range(n)]
        start = time.perf_counter()
        self.assertEqual(fraud_ring_size(chain, "u0"), n)
        self.assertEqual(ring_size_within(chain, "u0", 6), 7)
        self.assertEqual(ring_size_within(chain, "u0", n), n)
        self.assertEqual(fraud_ring_size(star, "u5"), n)
        self.assertEqual(ring_size_within(star, "u5", 6), n)
        self.assertLess(time.perf_counter() - start, 4)


if __name__ == "__main__":
    unittest.main()
