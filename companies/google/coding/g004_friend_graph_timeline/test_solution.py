"""Tests for g004. Run with: practicebank test g004 --target solution"""

import random
import unittest
from collections import deque

from solution import (
    DSU,
    RollbackDSU,
    TimelineConnectivity,
    earliest_all_connected,
    earliest_connected_within_k,
    max_friend_hops,
    snapshot_graph,
)

BASE = [(1, "A", "B", "friend"), (5, "B", "C", "friend")]


# ---------------------------------------------------------------------------
# Brute force references, written independently of solution.py
# ---------------------------------------------------------------------------


def brute_graph(n, events, t):
    """Replay the stably sorted log up to time t into a dict of sets."""
    labels = {}
    for _, a, b, _ in events:
        for p in (a, b):
            labels.setdefault(p, len(labels))
    adj = {i: set() for i in range(n)}
    for ts, a, b, act in sorted(events, key=lambda e: e[0]):
        if ts > t or a == b:
            continue
        u, v = labels[a], labels[b]
        if act == "friend":
            adj[u].add(v)
            adj[v].add(u)
        else:
            adj[u].discard(v)
            adj[v].discard(u)
    return adj, labels


def brute_reach(adj, s):
    seen = {s}
    q = deque([s])
    while q:
        u = q.popleft()
        for w in adj[u]:
            if w not in seen:
                seen.add(w)
                q.append(w)
    return seen


def brute_connected_pair(n, events, t, x, y):
    if x == y:
        return True
    adj, labels = brute_graph(n, events, t)
    if x not in labels or y not in labels:
        return False
    return labels[y] in brute_reach(adj, labels[x])


def brute_components(n, events, t):
    adj, _ = brute_graph(n, events, t)
    seen, count = set(), 0
    for s in range(n):
        if s not in seen:
            count += 1
            seen |= brute_reach(adj, s)
    return count


def floyd(n, events, t):
    adj, _ = brute_graph(n, events, t)
    inf = float("inf")
    d = [[0 if i == j else (1 if j in adj[i] else inf) for j in range(n)] for i in range(n)]
    for k in range(n):
        for i in range(n):
            for j in range(n):
                if d[i][k] + d[k][j] < d[i][j]:
                    d[i][j] = d[i][k] + d[k][j]
    return d


def brute_earliest_connected(n, events, stable=False):
    if n <= 1:
        return 0
    times = sorted({e[0] for e in events})
    good = [brute_components(n, events, t) == 1 for t in times]
    if not stable:
        for t, g in zip(times, good):
            if g:
                return t
        return None
    ans = None
    for t, g in zip(reversed(times), reversed(good)):
        if not g:
            break
        ans = t
    return ans


def brute_within_k(n, events, k):
    if n <= 1:
        return 0
    times = sorted({e[0] for e in events})
    ans = None
    for t in reversed(times):
        d = floyd(n, events, t)
        worst = max(max(row) for row in d)
        if worst > k:
            break
        ans = t
    return ans


def brute_max_hops(n, events, t):
    d = floyd(n, events, t)
    return max((x for row in d for x in row if x != float("inf")), default=0)


def random_log(rng, n, m, tmax, allow_unfriend=True):
    people = list(range(n))
    out = []
    for _ in range(m):
        a, b = rng.choice(people), rng.choice(people)
        act = "unfriend" if allow_unfriend and rng.random() < 0.35 else "friend"
        out.append((rng.randint(0, tmax), a, b, act))
    return out


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestRecordExamples(unittest.TestCase):
    def test_base_example(self):
        self.assertEqual(earliest_all_connected(3, BASE), 5)

    def test_followup1_example(self):
        tc = TimelineConnectivity(3, BASE)
        self.assertEqual(tc.are_connected_at([(0, "A", "C"), (5, "A", "C")]), [False, True])


class TestBase(unittest.TestCase):
    def test_empty_log(self):
        self.assertIsNone(earliest_all_connected(3, []))

    def test_single_person(self):
        self.assertEqual(earliest_all_connected(1, []), 0)

    def test_never_connected(self):
        self.assertIsNone(earliest_all_connected(4, [(1, 0, 1, "friend"), (2, 2, 3, "friend")]))

    def test_isolated_person_counts(self):
        self.assertIsNone(earliest_all_connected(3, [(1, "A", "B", "friend")]))

    def test_unsorted_input_and_large_times(self):
        big = 10**18
        ev = [(big, "B", "C", "friend"), (7, "A", "B", "friend")]
        self.assertEqual(earliest_all_connected(3, ev), big)

    def test_ties_at_same_time(self):
        ev = [(3, 0, 1, "friend"), (3, 1, 2, "friend"), (9, 0, 2, "friend")]
        self.assertEqual(earliest_all_connected(3, ev), 3)

    def test_self_loop_and_duplicates(self):
        ev = [(1, 0, 0, "friend"), (2, 0, 1, "friend"), (3, 0, 1, "friend"), (4, 1, 2, "friend")]
        self.assertEqual(earliest_all_connected(3, ev), 4)

    def test_rejects_unfriend_and_too_many_people(self):
        with self.assertRaises(ValueError):
            earliest_all_connected(2, [(1, 0, 1, "unfriend")])
        with self.assertRaises(ValueError):
            earliest_all_connected(2, [(1, 0, 1, "friend"), (2, 1, 2, "friend")])
        with self.assertRaises(ValueError):
            earliest_all_connected(2, [(1, 0, 1, "poke")])


class TestDSU(unittest.TestCase):
    def test_dsu(self):
        d = DSU(4)
        self.assertTrue(d.union(0, 1))
        self.assertFalse(d.union(1, 0))
        self.assertEqual(d.components, 3)

    def test_rollback(self):
        d = RollbackDSU(4)
        mark = d.snapshot()
        d.union(0, 1)
        d.union(1, 0)
        d.union(2, 3)
        self.assertEqual(d.components, 2)
        d.rollback(mark)
        self.assertEqual(d.components, 4)
        self.assertNotEqual(d.find(0), d.find(1))


class TestDynamic(unittest.TestCase):
    def test_unfriend_breaks_group(self):
        ev = [(1, "A", "B", "friend"), (2, "B", "C", "friend"), (4, "A", "B", "unfriend"), (6, "A", "C", "friend")]
        tc = TimelineConnectivity(3, ev)
        self.assertEqual(tc.components_timeline(), [(1, 2), (2, 1), (4, 2), (6, 1)])
        self.assertEqual(tc.earliest_all_connected(), 2)
        self.assertEqual(tc.earliest_all_connected(stable=True), 6)
        self.assertEqual(tc.are_connected_at([(3, "A", "C"), (4, "A", "C"), (100, "A", "B")]), [True, False, True])

    def test_friend_unfriend_same_time_cancels(self):
        ev = [(1, 0, 1, "friend"), (1, 0, 1, "unfriend")]
        tc = TimelineConnectivity(2, ev)
        self.assertEqual(tc.earliest_all_connected(), None)
        ev2 = [(1, 0, 1, "unfriend"), (1, 0, 1, "friend")]
        self.assertEqual(TimelineConnectivity(2, ev2).earliest_all_connected(), 1)

    def test_empty_and_unknown_people(self):
        tc = TimelineConnectivity(3, [])
        self.assertEqual(tc.are_connected_at([(5, "X", "X"), (5, "X", "Y")]), [True, False])
        self.assertIsNone(tc.earliest_all_connected())
        self.assertEqual(TimelineConnectivity(1, []).earliest_all_connected(stable=True), 0)

    def test_long_timeline_no_recursion_issue(self):
        n = 50
        ev = [(t, t % n, (t + 1) % n, "friend" if t % 3 else "unfriend") for t in range(20000)]
        tc = TimelineConnectivity(n, ev)
        timeline = tc.components_timeline()
        self.assertEqual(len(timeline), 20000)
        for t in (0, 777, 19999):
            self.assertEqual(timeline[t][1], brute_components(n, ev, t))

    def test_random_against_brute(self):
        rng = random.Random(4004)
        for _ in range(120):
            n = rng.randint(1, 7)
            ev = random_log(rng, n, rng.randint(0, 25), 15)
            tc = TimelineConnectivity(n, ev)
            qs = [(rng.randint(-1, 17), rng.randrange(n), rng.randrange(n)) for _ in range(15)]
            got = tc.are_connected_at(qs)
            want = [brute_connected_pair(n, ev, t, x, y) for t, x, y in qs]
            self.assertEqual(got, want)
            for t, c in tc.components_timeline():
                self.assertEqual(c, brute_components(n, ev, t))
            self.assertEqual(tc.earliest_all_connected(), brute_earliest_connected(n, ev))
            self.assertEqual(tc.earliest_all_connected(stable=True), brute_earliest_connected(n, ev, True))

    def test_random_friend_only_matches_base(self):
        rng = random.Random(77)
        for _ in range(100):
            n = rng.randint(1, 8)
            ev = random_log(rng, n, rng.randint(0, 20), 30, allow_unfriend=False)
            self.assertEqual(earliest_all_connected(n, ev), brute_earliest_connected(n, ev))
            self.assertEqual(TimelineConnectivity(n, ev).earliest_all_connected(), brute_earliest_connected(n, ev))


class TestHops(unittest.TestCase):
    def test_path(self):
        ev = [(1, "A", "B", "friend"), (2, "B", "C", "friend"), (3, "C", "D", "friend")]
        self.assertEqual(max_friend_hops(4, ev), 3)
        self.assertEqual(max_friend_hops(4, ev, source="B"), 2)
        self.assertEqual(max_friend_hops(4, ev, at_time=2), 2)
        self.assertEqual(max_friend_hops(4, ev, source="Z"), 0)
        self.assertEqual(max_friend_hops(4, []), 0)

    def test_snapshot_graph_unfriend(self):
        adj, ids = snapshot_graph(2, [(1, "A", "B", "friend"), (2, "A", "B", "unfriend")])
        self.assertEqual(adj[ids["A"]], set())

    def test_random_hops(self):
        rng = random.Random(9)
        for _ in range(80):
            n = rng.randint(1, 7)
            ev = random_log(rng, n, rng.randint(0, 20), 10)
            t = rng.randint(0, 10)
            self.assertEqual(max_friend_hops(n, ev, at_time=t), brute_max_hops(n, ev, t))


class TestWithinK(unittest.TestCase):
    def test_star_then_shortcut(self):
        ev = [(1, 0, 1, "friend"), (2, 1, 2, "friend"), (3, 2, 3, "friend"), (4, 0, 3, "friend")]
        self.assertEqual(earliest_connected_within_k(4, ev, 3), 3)
        self.assertEqual(earliest_connected_within_k(4, ev, 2), 4)
        self.assertIsNone(earliest_connected_within_k(4, ev, 1))

    def test_unfriend_version(self):
        ev = [(1, 0, 1, "friend"), (2, 1, 2, "friend"), (3, 0, 1, "unfriend"), (5, 0, 2, "friend")]
        self.assertEqual(earliest_connected_within_k(3, ev, 2), 5)

    def test_edge_cases(self):
        self.assertEqual(earliest_connected_within_k(1, [], 0), 0)
        self.assertIsNone(earliest_connected_within_k(2, [], 5))

    def test_random_against_floyd(self):
        rng = random.Random(123)
        for trial in range(120):
            n = rng.randint(1, 6)
            ev = random_log(rng, n, rng.randint(0, 18), 12, allow_unfriend=trial % 2 == 0)
            k = rng.randint(0, 5)
            self.assertEqual(earliest_connected_within_k(n, ev, k), brute_within_k(n, ev, k))


class TestAdversarialReview(unittest.TestCase):
    """Added in the adversarial review: same-time order, re-friend and scale."""

    def test_unfriend_then_refriend_same_time(self):
        log = [(1, "A", "B", "friend"), (2, "A", "B", "unfriend"), (2, "A", "B", "friend")]
        tc = TimelineConnectivity(2, log)
        self.assertEqual(tc.are_connected_at([(1, "A", "B"), (2, "A", "B"), (3, "A", "B")]),
                         [True, True, True])
        adj, ids = snapshot_graph(2, log)
        self.assertIn(ids["B"], adj[ids["A"]])

    def test_disconnect_and_reconnect_stable_answer(self):
        log = [(1, 0, 1, "friend"), (2, 0, 1, "unfriend"), (5, 1, 0, "friend")]
        tc = TimelineConnectivity(2, log)
        self.assertEqual(tc.earliest_all_connected(), 1)
        self.assertEqual(tc.earliest_all_connected(stable=True), 5)
        self.assertEqual(earliest_connected_within_k(2, log, 1), 5)

    def test_k_zero_needs_single_person(self):
        self.assertIsNone(earliest_connected_within_k(2, [(1, 0, 1, "friend")], 0))
        self.assertEqual(earliest_connected_within_k(1, [], 0), 0)

    def test_large_chain_with_churn(self):
        n = 3000
        log = [(i, i, i + 1, "friend") for i in range(n - 1)]
        log += [(n + i, i, i + 1, "unfriend") for i in range(0, n - 1, 2)]
        self.assertEqual(earliest_all_connected(n, log[: n - 1]), n - 2)
        tc = TimelineConnectivity(n, log)
        timeline = tc.components_timeline()
        self.assertEqual(timeline[n - 2][1], 1)
        self.assertEqual(timeline[-1][1], 1 + len(range(0, n - 1, 2)))
        self.assertEqual(tc.are_connected_at([(n - 2, 0, n - 1), (10**9, 0, n - 1)]), [True, False])


if __name__ == "__main__":
    unittest.main()
