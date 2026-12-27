"""Tests for g017. Run: practicebank test g017 --target solution"""

import random
import unittest
from typing import Dict, List, Optional, Set, Tuple

from solution import ActivityTracker, normalize, parse_pair, rank_users, top_k_users


def brute_rank(pairs, dedupe=False, allow_self=False) -> List[Tuple[str, int]]:
    """Recount from scratch with plain lists and a full sort."""
    accepted: List[Tuple[str, str]] = []
    for item in pairs:
        a, b = item.split("-") if isinstance(item, str) else item
        a, b = a.strip(), b.strip()
        if a == b and not allow_self:
            continue
        if dedupe and any(sorted(e) == sorted((a, b)) for e in accepted):
            continue
        accepted.append((a, b))
    counts: Dict[str, int] = {}
    for a, b in accepted:
        for u in {a, b}:
            counts[u] = counts.get(u, 0) + 1
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))


def brute_most_active(pairs, allow_self=False) -> Optional[str]:
    ranked = brute_rank(pairs, dedupe=True, allow_self=allow_self)
    return ranked[0][0] if ranked else None


class TestParsing(unittest.TestCase):
    def test_parse_string_and_tuple(self):
        self.assertEqual(parse_pair("A-B"), ("A", "B"))
        self.assertEqual(parse_pair(" A - B "), ("A", "B"))
        self.assertEqual(parse_pair(("x", "y")), ("x", "y"))

    def test_parse_malformed(self):
        for bad in ["AB", "A-", "-B", "A-B-C"]:
            with self.assertRaises(ValueError):
                parse_pair(bad)

    def test_normalize(self):
        self.assertEqual(normalize("B", "A"), ("A", "B"))
        self.assertEqual(normalize("A", "B"), ("A", "B"))

    def test_differential_tuple_strip(self):
        # Found by the seeded differential test. Ids are stripped for tuples too, so (" A", "B") gives ("A", "B").
        self.assertEqual(parse_pair((" A", "B")), ("A", "B"))


class TestRankUsers(unittest.TestCase):
    def test_record_example(self):
        # The record's example stream: A-B then B-C.
        self.assertEqual(rank_users(["A-B", "B-C"]), [("B", 2), ("A", 1), ("C", 1)])

    def test_empty(self):
        self.assertEqual(rank_users([]), [])
        self.assertEqual(top_k_users([], 3), [])

    def test_single_pair(self):
        self.assertEqual(rank_users(["A-B"]), [("A", 1), ("B", 1)])

    def test_repeats_counted_without_dedupe(self):
        self.assertEqual(rank_users(["A-B", "B-A", "A-C"]), [("A", 3), ("B", 2), ("C", 1)])

    def test_dedupe_follow_up(self):
        self.assertEqual(
            rank_users(["A-B", "B-A", "A-C"], dedupe=True), [("A", 2), ("B", 1), ("C", 1)]
        )

    def test_self_pair_ignored_by_default(self):
        self.assertEqual(rank_users(["A-A", "B-C"]), [("B", 1), ("C", 1)])

    def test_self_pair_allowed_counts_once(self):
        self.assertEqual(rank_users(["A-A", "A-B"], allow_self=True), [("A", 2), ("B", 1)])
        self.assertEqual(
            rank_users(["A-A", "A-A"], allow_self=True, dedupe=True), [("A", 1)]
        )

    def test_ties_by_user_id(self):
        self.assertEqual(rank_users(["d-c", "b-a"]), [("a", 1), ("b", 1), ("c", 1), ("d", 1)])

    def test_top_k(self):
        pairs = ["A-B", "B-C", "B-D", "C-D"]
        self.assertEqual(top_k_users(pairs, 2), [("B", 3), ("C", 2)])
        self.assertEqual(top_k_users(pairs, 0), [])
        self.assertEqual(top_k_users(pairs, 99), rank_users(pairs))

    def test_large_values(self):
        pairs = [("hub", f"u{i:05d}") for i in range(20000)]
        ranked = rank_users(pairs)
        self.assertEqual(ranked[0], ("hub", 20000))
        self.assertEqual(ranked[1], ("u00000", 1))


class TestAdversarial(unittest.TestCase):
    def test_duplicate_does_not_steal_winner(self):
        t = ActivityTracker()
        t.register("B", "C")
        t.register("B", "D")
        for _ in range(50):
            self.assertFalse(t.register("C", "B"))
        self.assertEqual(t.most_active_user(), "B")
        self.assertEqual(t.top_k(1), [("B", 2)])

    def test_tie_broken_by_id_not_arrival(self):
        # Z reaches 2 first, then A also reaches 2 and must win the tie.
        t = ActivityTracker()
        t.register("Z", "m")
        t.register("Z", "n")
        t.register("A", "o")
        t.register("A", "p")
        self.assertEqual(t.most_active_user(), "A")
        self.assertEqual(t.top_k(2), [("A", 2), ("Z", 2)])

    def test_large_dense_clique(self):
        users = [f"u{i:03d}" for i in range(120)]
        t = ActivityTracker()
        for i in range(len(users)):
            for j in range(i + 1, len(users)):
                t.register(users[j], users[i])
        self.assertEqual(len(t.edges), 120 * 119 // 2)
        self.assertEqual(t.most_active_user(), "u000")
        self.assertEqual(t.top_k(3), [(u, 119) for u in users[:3]])
        cs = [t.count[u] for u in t.order]
        self.assertEqual(cs, sorted(cs, reverse=True))


class TestActivityTracker(unittest.TestCase):
    def test_empty_state(self):
        t = ActivityTracker()
        self.assertIsNone(t.most_active_user())
        self.assertEqual(t.top_k(3), [])
        self.assertEqual(t.contacts("A"), 0)

    def test_basic_and_duplicates(self):
        t = ActivityTracker()
        self.assertTrue(t.register("A", "B"))
        self.assertFalse(t.register("B", "A"))  # same undirected contact
        self.assertFalse(t.register("A", "B"))
        self.assertTrue(t.register("B", "C"))
        self.assertEqual(t.most_active_user(), "B")
        self.assertEqual(t.contacts("B"), 2)
        self.assertEqual(t.top_k(3), [("B", 2), ("A", 1), ("C", 1)])

    def test_tie_prefers_smaller_id(self):
        t = ActivityTracker()
        t.register("Z", "Y")
        self.assertEqual(t.most_active_user(), "Y")
        t.register("Z", "X")  # Z now 2
        self.assertEqual(t.most_active_user(), "Z")
        t.register("A", "Y")  # Y now 2, smaller than Z
        self.assertEqual(t.most_active_user(), "Y")

    def test_self_policy(self):
        t = ActivityTracker()
        self.assertFalse(t.register("A", "A"))
        self.assertIsNone(t.most_active_user())
        s = ActivityTracker(allow_self=True)
        self.assertTrue(s.register("A", "A"))
        self.assertFalse(s.register("A", "A"))
        self.assertEqual(s.contacts("A"), 1)
        self.assertEqual(s.most_active_user(), "A")

    def test_changing_k(self):
        t = ActivityTracker()
        for a, b in [("A", "B"), ("A", "C"), ("A", "D"), ("B", "C"), ("E", "F")]:
            t.register(a, b)
        self.assertEqual(t.top_k(1), [("A", 3)])
        self.assertEqual(t.top_k(3), [("A", 3), ("B", 2), ("C", 2)])
        self.assertEqual(t.top_k(4), [("A", 3), ("B", 2), ("C", 2), ("D", 1)])
        self.assertEqual(len(t.top_k(100)), 6)
        self.assertEqual(set(t.top_k_any_order(3)), {"A", "B", "C"})

    def test_internal_invariants_after_hub(self):
        t = ActivityTracker()
        for i in range(5000):
            t.register("hub", f"u{i}")
        self.assertEqual(t.most_active_user(), "hub")
        self.assertEqual(t.top_k(2), [("hub", 5000), ("u0", 1)])

    def test_randomized_against_brute(self):
        rng = random.Random(17)
        for trial in range(150):
            users = [chr(ord("a") + i) for i in range(rng.randint(1, 8))]
            allow_self = trial % 2 == 0
            t = ActivityTracker(allow_self=allow_self)
            pairs: List[Tuple[str, str]] = []
            for _ in range(rng.randint(0, 30)):
                a, b = rng.choice(users), rng.choice(users)
                pairs.append((a, b))
                t.register(a, b)
                self.assertEqual(t.most_active_user(), brute_most_active(pairs, allow_self))
                expected = brute_rank(pairs, dedupe=True, allow_self=allow_self)
                k = rng.randint(0, len(users) + 1)
                self.assertEqual(t.top_k(k), expected[:k])
                # order must stay sorted by count descending.
                cs = [t.count[u] for u in t.order]
                self.assertEqual(cs, sorted(cs, reverse=True))
            for dedupe in (False, True):
                self.assertEqual(
                    rank_users(pairs, dedupe=dedupe, allow_self=allow_self),
                    brute_rank(pairs, dedupe=dedupe, allow_self=allow_self),
                )
                k = rng.randint(0, 5)
                self.assertEqual(
                    top_k_users(pairs, k, dedupe=dedupe, allow_self=allow_self),
                    brute_rank(pairs, dedupe=dedupe, allow_self=allow_self)[:k],
                )


if __name__ == "__main__":
    unittest.main()
