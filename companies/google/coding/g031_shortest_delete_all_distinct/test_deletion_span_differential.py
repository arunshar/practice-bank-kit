"""Try every block and every set of positions to delete, and keep the shortest one that leaves no value too often."""
from __future__ import annotations

import itertools
import random
import unittest

SEED = 20261211


def _counts_ok(rest, k):
    counts = {}
    for v in rest:
        counts[v] = counts.get(v, 0) + 1
    return all(c <= k for c in counts.values())


def oracle_span(seq, k=1):
    items = list(seq)
    n = len(items)
    valid = []
    for i in range(n + 1):
        for j in range(i, n + 1):
            if _counts_ok(items[:i] + items[j:], k):
                valid.append((j - i, i, j))
    length, i, j = min(valid)
    return (i, j)


def oracle_any_positions(seq):
    items = list(seq)
    n = len(items)
    for removed in range(n + 1):
        for drop in itertools.combinations(range(n), removed):
            dropped = set(drop)
            rest = [items[p] for p in range(n) if p not in dropped]
            if _counts_ok(rest, 1):
                return removed
    raise AssertionError("removing everything always works")


class DeletionSpanDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def compare(seq, k):
            nonlocal checked
            before = list(seq)
            want_span = oracle_span(seq, 1)
            want_len = want_span[1] - want_span[0]
            want_span_k = oracle_span(seq, k)
            want_len_k = want_span_k[1] - want_span_k[0]
            got = solution.shortest_deletion_span(seq)
            if got != want_span:
                self.fail(f"span seed {SEED} {seq!r} got {got!r} want {want_span!r}")
            got = solution.shortest_deletion_length(seq)
            if got != want_len:
                self.fail(f"length seed {SEED} {seq!r} got {got!r} want {want_len!r}")
            got = solution.shortest_deletion_span_k(seq, k)
            if got != want_span_k:
                self.fail(f"span_k seed {SEED} {(seq, k)!r} got {got!r} want {want_span_k!r}")
            got = solution.shortest_deletion_span_k(seq)
            if got != want_span:
                self.fail(f"span_k default seed {SEED} {seq!r} got {got!r} want {want_span!r}")
            got = solution.shortest_deletion_length_k(seq, k)
            if got != want_len_k:
                self.fail(f"length_k seed {SEED} {(seq, k)!r} got {got!r} want {want_len_k!r}")
            if len(seq) <= 9:
                want_any = oracle_any_positions(seq)
                got = solution.min_deletions_any_positions(seq)
                if got != want_any:
                    self.fail(f"any positions seed {SEED} {seq!r} got {got!r} want {want_any!r}")
                checked += 1
            if list(seq) != before:
                self.fail(f"input changed seed {SEED} {before!r}")
            checked += 5

        big = 10**18
        samples = [
            ("", 1),
            ("z", 1),
            ("zz", 1),
            ("aA", 1),
            ("abab", 1),
            ("abcabc", 2),
            ("abcd", 3),
            ("aabb", 1),
            ("abca", 2),
            ("aaaa", 2),
            ("abcdeaxyz", 1),
            ("abxxxcd", 1),
            ("abzzzzzzcd", 3),
            ("aabbaabb", 2),
            ("abc", 5),
            ("éeé", 1),
            ([], 1),
            ([7], 1),
            ([-1, -1], 1),
            ([big, -big, 7, big, 3], 1),
            ([0, -0, 0], 2),
            ([-big, -big, -big, big], 3),
            ((1, 2, 1, 2, 1), 2),
        ]
        for seq, k in samples:
            compare(seq, k)

        for bad_k in (0, -1):
            with self.assertRaises(ValueError, msg=f"k {bad_k} seed {SEED}"):
                solution.shortest_deletion_span_k("abc", bad_k)
            checked += 1

        # Each input makes five or six comparisons, so 500 comparisons alone would mean only
        # about 60 random inputs. The second bound keeps at least 600 random inputs.
        cases = 0
        while checked < 500 or cases < 600:
            cases += 1
            n = rng.randint(0, 10)
            k = rng.randint(1, 4)
            if rng.random() < 0.6:
                alphabet = "abcdeA"[: rng.randint(1, 6)]
                seq = "".join(rng.choice(alphabet) for _ in range(n))
            else:
                pool = [-big, -3, -1, 0, 2, 2, big][: rng.randint(1, 7)]
                seq = [rng.choice(pool) for _ in range(n)]
            compare(seq, k)


if __name__ == "__main__":
    unittest.main()
