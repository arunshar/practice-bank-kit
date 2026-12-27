"""Replay-the-log checks for the friend timeline."""
from __future__ import annotations

import random
import unittest

SEED = 20261211


def _ids_and_edges(n, events, at_time=None):
    ordered = sorted(events, key=lambda e: e[0])
    ids = {}
    for _, a, b, _ in ordered:
        for p in (a, b):
            if p not in ids:
                ids[p] = len(ids)
    edges = set()
    snaps = []
    i = 0
    while i < len(ordered):
        t = ordered[i][0]
        while i < len(ordered) and ordered[i][0] == t:
            _, a, b, action = ordered[i]
            i += 1
            if at_time is not None and t > at_time:
                continue
            if a == b or a not in ids or b not in ids:
                continue
            key = (min(ids[a], ids[b]), max(ids[a], ids[b]))
            if action == "friend":
                edges.add(key)
            else:
                edges.discard(key)
        if at_time is None or t <= at_time:
            snaps.append((t, set(edges)))
    return ids, snaps


def _components(n, edges):
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    comps = n
    for u, v in edges:
        a, b = find(u), find(v)
        if a != b:
            parent[a] = b
            comps -= 1
    return comps, find


def oracle_earliest(n, events):
    if n <= 1:
        return 0
    _, snaps = _ids_and_edges(n, events)
    for t, edges in snaps:
        comps, _ = _components(n, edges)
        if comps == 1:
            return t
    return None


def oracle_connected(n, events, queries):
    ids, snaps = _ids_and_edges(n, events)
    out = []
    for t, x, y in queries:
        if x == y:
            out.append(True)
            continue
        if x not in ids or y not in ids:
            out.append(False)
            continue
        edges = set()
        for ts, snap in snaps:
            if ts <= t:
                edges = snap
            else:
                break
        _, find = _components(n, edges)
        out.append(find(ids[x]) == find(ids[y]))
    return out


def oracle_hops(n, events, source=None, at_time=None):
    ids, snaps = _ids_and_edges(n, events, at_time)
    edges = snaps[-1][1] if snaps else set()
    if at_time is not None:
        edges = set()
        for ts, snap in snaps:
            if ts <= at_time:
                edges = snap
    adj = [set() for _ in range(n)]
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)

    def dist(src):
        seen = {src: 0}
        q = [src]
        for u in q:
            for w in adj[u]:
                if w not in seen:
                    seen[w] = seen[u] + 1
                    q.append(w)
        return max(seen.values()) if seen else 0

    if source is not None:
        if source not in ids:
            return 0
        return dist(ids[source])
    if n == 0:
        return 0
    return max(dist(s) for s in range(n))


class FriendsDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        explicit = [
            (0, []),
            (1, []),
            (3, [(1, 0, 1, "friend"), (5, 1, 2, "friend")]),
            (3, [(1, 0, 1, "friend"), (1, 0, 1, "unfriend")]),
            (4, [(2, 0, 1, "friend")]),
        ]
        for n, events in explicit:
            friends = [e for e in events if e[3] == "friend"]
            self.assertEqual(solution.earliest_all_connected(n, friends), oracle_earliest(n, friends))
            checked += 1
        while checked < 500:
            n = rng.randint(0, 5)
            events = []
            if n:
                for _ in range(rng.randint(0, 6)):
                    a = rng.randrange(n)
                    b = rng.randrange(n)
                    events.append((rng.randint(0, 6), a, b, rng.choice(("friend", "unfriend"))))
            friends = [e for e in events if e[3] == "friend"]
            if solution.earliest_all_connected(n, friends) != oracle_earliest(n, friends):
                self.fail(f"earliest seed {SEED} {(n, friends)}")
            tc = solution.TimelineConnectivity(n, events)
            queries = []
            for _ in range(rng.randint(0, 4)):
                if n == 0:
                    break
                queries.append((rng.randint(-1, 8), rng.randrange(n), rng.randrange(n)))
            if tc.are_connected_at(queries) != oracle_connected(n, events, queries):
                self.fail(f"connected seed {SEED} {(n, events, queries)}")
            if tc.earliest_all_connected() != oracle_earliest(n, events):
                self.fail(f"timeline earliest seed {SEED} {(n, events)}")
            if n:
                source = rng.randrange(n)
                at = rng.choice((None, rng.randint(0, 6)))
                if solution.max_friend_hops(n, events, source, at) != oracle_hops(n, events, source, at):
                    self.fail(f"hops seed {SEED} {(n, events, source, at)}")
            checked += 4


if __name__ == "__main__":
    unittest.main()
