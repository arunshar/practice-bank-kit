"""Recounts every user from a plain list of accepted pairs and ranks them with a full sort."""
from __future__ import annotations

import random
import unittest

SEED = 20261211

# Ids chosen so that string order differs from numeric order and from case-blind order.
IDS = ["a", "b", "c", "A", "B", "x2", "x10", "10", "9"]
PADS = ["", "", "", " ", "  ", "\t"]


def oracle_parse(item):
    """A string needs exactly one hyphen and a non-empty id on each side. Ids are stripped."""
    if isinstance(item, str):
        if item.count("-") != 1:
            raise ValueError(item)
        left, right = item.split("-")
        left, right = left.strip(), right.strip()
        if not left or not right:
            raise ValueError(item)
        return left, right
    left, right = item
    return left.strip(), right.strip()


def oracle_normalize(a, b):
    return tuple(sorted((a, b)))


def oracle_rank(pairs, dedupe=False, allow_self=False):
    """Keep a plain list of accepted pairs, then count each user by scanning that list."""
    accepted = []
    for item in pairs:
        a, b = oracle_parse(item)
        if a == b and not allow_self:
            continue
        if dedupe and any({a, b} == set(e) for e in accepted):
            continue
        accepted.append((a, b))
    users = {u for e in accepted for u in e}
    counts = [(u, sum(1 for e in accepted if u in e)) for u in users]
    return sorted(counts, key=lambda kv: (-kv[1], kv[0]))


def oracle_top_k(pairs, k, dedupe=False, allow_self=False):
    if k <= 0:
        return []
    return oracle_rank(pairs, dedupe=dedupe, allow_self=allow_self)[:k]


class ListTracker:
    """List-backed model of the most-active-user API over distinct undirected contacts."""

    def __init__(self, allow_self=False):
        self.allow_self = allow_self
        self.edges = []

    def register(self, a, b):
        if a == b and not self.allow_self:
            return False
        if {a, b} in self.edges:
            return False
        self.edges.append({a, b})
        return True

    def contacts(self, u):
        return sum(1 for e in self.edges if u in e)

    def ranking(self):
        users = {u for e in self.edges for u in e}
        return sorted(((u, self.contacts(u)) for u in users), key=lambda kv: (-kv[1], kv[0]))

    def most_active_user(self):
        ranked = self.ranking()
        return ranked[0][0] if ranked else None

    def top_k(self, k):
        return self.ranking()[:k] if k > 0 else []


def any_order_ok(got, model, k):
    """A valid answer has the expected count sequence, distinct users and true counts."""
    want = [c for _, c in model.top_k(k)]
    got = list(got)
    if len(got) != len(want) or len(set(got)) != len(got):
        return False
    return [model.contacts(u) for u in got] == want


def padded(rng, u):
    return rng.choice(PADS) + u + rng.choice(PADS)


def random_pair(rng, users):
    a, b = rng.choice(users), rng.choice(users)
    if rng.random() < 0.6:
        return f"{padded(rng, a)}-{padded(rng, b)}"
    return (padded(rng, a), padded(rng, b))


class ActivityDifferential(unittest.TestCase):
    def same(self, got, want, label, inp):
        if got != want:
            self.fail(f"{label} seed {SEED} {inp!r}: got {got!r}, want {want!r}")

    def check_rank(self, solution, pairs):
        """Compare rank_users and top_k_users under every policy. Returns the comparison count."""
        n = 0
        for dedupe in (False, True):
            for allow_self in (False, True):
                inp = (pairs, dedupe, allow_self)
                want = oracle_rank(pairs, dedupe, allow_self)
                self.same(solution.rank_users(pairs, dedupe=dedupe, allow_self=allow_self),
                          want, "rank_users", inp)
                self.same(solution.rank_users(iter(pairs), dedupe=dedupe, allow_self=allow_self),
                          want, "rank_users iterator", inp)
                n += 2
                for k in (-1, 0, 1, 2, len(want), len(want) + 2):
                    self.same(solution.top_k_users(pairs, k, dedupe=dedupe, allow_self=allow_self),
                              oracle_top_k(pairs, k, dedupe, allow_self), "top_k_users", inp + (k,))
                    n += 1
        self.same(solution.rank_users(pairs), oracle_rank(pairs), "rank_users defaults", pairs)
        return n + 1

    def check_tracker(self, solution, rng, ops, allow_self, probe_ids):
        """Replay ops on the solution and the list model, checking every query after each step."""
        t = solution.ActivityTracker(allow_self=allow_self) if allow_self else solution.ActivityTracker()
        m = ListTracker(allow_self)
        n = 0
        done = []
        for a, b in [(None, None)] + list(ops):
            if a is not None:
                done.append((a, b))
                self.same(t.register(a, b), m.register(a, b), "register", (allow_self, done))
                n += 1
            inp = (allow_self, done)
            self.same(t.most_active_user(), m.most_active_user(), "most_active_user", inp)
            u = rng.choice(probe_ids)
            self.same(t.contacts(u), m.contacts(u), "contacts", inp + (u,))
            k = rng.randint(-1, len(probe_ids) + 1)
            self.same(t.top_k(k), m.top_k(k), "top_k", inp + (k,))
            got = t.top_k_any_order(k)
            if not any_order_ok(got, m, k):
                self.fail(f"top_k_any_order seed {SEED} {inp + (k,)!r}: got {got!r}")
            n += 4
        return n

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        # parse_pair on well-formed strings and tuples, including padded ids and self pairs.
        for item in ["A-B", " A - B ", "x10-x2", "a-a", "\tb -c", "A B-C",
                     ("x", "y"), ("A", "A"), (" A", "B"), ("p ", "\tq ")]:
            self.same(solution.parse_pair(item), oracle_parse(item), "parse_pair", item)
            checked += 1
        # parse_pair must raise ValueError on a malformed string.
        for bad in ["", "-", "--", "AB", "A-", "-B", " -B", "A- ", "A-B-C", "A--B", " - "]:
            with self.assertRaises(ValueError, msg=f"parse_pair seed {SEED} {bad!r}"):
                solution.parse_pair(bad)
            checked += 1
        for a, b in [("B", "A"), ("A", "B"), ("A", "A"), ("x10", "x2"), ("10", "9"), ("a", "B")]:
            self.same(solution.normalize(a, b), oracle_normalize(a, b), "normalize", (a, b))
            checked += 1

        # rank_users and top_k_users: empty, one pair, repeats, reversed repeats, self pairs,
        # ties, a cycle, two disconnected parts, padded tuples, a clique and a hub.
        clique = [f"{IDS[i]}-{IDS[j]}" for i in range(len(IDS)) for j in range(i + 1, len(IDS))]
        rank_samples = [
            [],
            ["A-B"],
            ["A-B", "B-C"],
            ["A-A"],
            ["A-A", "A-A", "A-B"],
            ["A-B", "B-A", "A-B", "A-C"],
            ["d-c", "b-a"],
            ["A-B", "B-C", "C-A"],
            ["a-b", "c-x2", "x10-9"],
            [("10", "9"), ("9", "x2"), "x10-10"],
            [(" A", "B"), ("B", "A")],
            clique + list(reversed(clique)),
            [("hub", f"u{i:02d}") for i in range(40)] + ["u07-hub", "u03-u04"],
        ]
        for pairs in rank_samples:
            checked += self.check_rank(solution, pairs)

        # ActivityTracker: empty state, duplicates in both directions, self pairs, an id tie
        # reached in the wrong arrival order, and a clique.
        tracker_samples = [
            [],
            [("A", "A")],
            [("A", "A"), ("A", "A"), ("A", "B")],
            [("A", "B"), ("B", "A"), ("A", "B"), ("B", "C")],
            [("Z", "m"), ("Z", "n"), ("A", "o"), ("A", "p")],
            [("Z", "Y"), ("Z", "X"), ("A", "Y")],
            [("x10", "x2"), ("10", "9"), ("9", "x2"), ("x10", "10")],
            [(IDS[j], IDS[i]) for i in range(len(IDS)) for j in range(i + 1, len(IDS))],
        ]
        probe = IDS + ["Z", "Y", "X", "m", "n", "o", "p", "C", "nobody"]
        for ops in tracker_samples:
            for allow_self in (False, True):
                checked += self.check_tracker(solution, rng, ops, allow_self, probe)

        # Random streams and trackers. The hand-picked samples above already make more than
        # 500 comparisons, so a loop that stopped at 500 in total would never run. This loop
        # counts only its own comparisons and runs until it has made at least 1000 of them
        # over at least 50 rounds.
        random_checked = 0
        rounds = 0
        while random_checked < 1000 or rounds < 50:
            rounds += 1
            users = rng.sample(IDS, rng.randint(1, len(IDS)))
            pairs = [random_pair(rng, users) for _ in range(rng.randint(0, 10))]
            random_checked += self.check_rank(solution, pairs)
            ops = [(rng.choice(users), rng.choice(users)) for _ in range(rng.randint(0, 16))]
            random_checked += self.check_tracker(solution, rng, ops, rng.random() < 0.5, IDS + ["nobody"])
        checked += random_checked

        # Random short strings for parse_pair alone. Streams never hold a malformed string,
        # because the contract does not say what rank_users does with one.
        for _ in range(60):
            n = rng.randint(0, 6)
            s = "".join(rng.choice(["A", "b", "-", " ", "x"]) for _ in range(n))
            try:
                want = oracle_parse(s)
            except ValueError:
                with self.assertRaises(ValueError, msg=f"parse_pair seed {SEED} {s!r}"):
                    solution.parse_pair(s)
            else:
                self.same(solution.parse_pair(s), want, "parse_pair", s)
            checked += 1


if __name__ == "__main__":
    unittest.main()
