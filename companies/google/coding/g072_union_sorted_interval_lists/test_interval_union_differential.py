"""Mark every covered point on a doubled grid of ranked endpoints and read off the covered runs."""
from __future__ import annotations

import copy
import random
import unittest

SEED = 20261211


def oracle_union(intervals, closed=True):
    """Return the union as sorted tuples by marking covered points one at a time.

    Endpoints are replaced by their rank among the distinct endpoint values, which keeps
    every comparison the same and lets huge values work. Each rank r becomes grid point
    2r, and 2r + 1 stands for the gap between rank r and rank r + 1. A closed [s, e]
    covers grid points 2s through 2e. A half-open [s, e) covers only its inside, grid
    points 2s + 1 through 2e - 1, so an empty [s, s) covers nothing. Every maximal run
    of covered grid points is one output interval.
    """
    pairs = [(iv[0], iv[1]) for iv in intervals]
    values = sorted({v for pair in pairs for v in pair})
    rank = {v: i for i, v in enumerate(values)}
    covered = set()
    for s, e in pairs:
        rs, re = rank[s], rank[e]
        if closed:
            covered.update(range(2 * rs, 2 * re + 1))
        else:
            covered.update(range(2 * rs + 1, 2 * re))
    runs = []
    for p in sorted(covered):
        if runs and runs[-1][1] == p - 1:
            runs[-1][1] = p
        else:
            runs.append([p, p])
    if closed:
        return [(values[lo // 2], values[hi // 2]) for lo, hi in runs]
    return [(values[(lo - 1) // 2], values[(hi + 1) // 2]) for lo, hi in runs]


def random_list(rng, closed, scale=1, offset=0):
    """Build one start-sorted list with no internal overlap for the given endpoint rule.

    Closed lists keep a gap of at least one between neighbors. Half-open lists may touch.
    Starts always strictly increase, and point intervals are allowed.
    """
    out = []
    cur = rng.randint(-6, 4)
    for _ in range(rng.randint(0, 5)):
        length = rng.choice([0, 0, 1, 2, 3, 5])
        gap = rng.randint(1 if closed else 0, 3)
        if length == 0 and gap == 0:
            gap = 1
        s, e = cur * scale + offset, (cur + length) * scale + offset
        out.append((s, e) if rng.random() < 0.5 else [s, e])
        cur += length + gap
    return out


def random_loose(rng):
    """Build an unsorted list of intervals that may overlap, repeat, or be points."""
    out = []
    for _ in range(rng.randint(0, 8)):
        if out and rng.random() < 0.2:
            out.append(list(rng.choice(out)))
            continue
        s = rng.randint(-8, 8)
        out.append([s, s + rng.choice([0, 0, 1, 2, 3, 6])])
    return out


def counting(src, counter, k):
    """Yield the items of `src` and count how many the consumer has pulled."""
    for iv in src:
        counter[k] += 1
        yield iv


class IntervalUnionDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        big = 10**18

        def check_all(lists, closed):
            nonlocal checked
            before = copy.deepcopy(lists)
            flat = [iv for lst in lists for iv in lst]
            expected = oracle_union(flat, closed)
            if len(lists) == 2:
                got = solution.union_two(lists[0], lists[1], closed=closed)
                if got != expected:
                    self.fail(f"union_two closed={closed} got {got} want {expected} seed {SEED} {lists!r}")
                checked += 1
            got = solution.union_k(lists, closed=closed)
            if got != expected:
                self.fail(f"union_k closed={closed} got {got} want {expected} seed {SEED} {lists!r}")
            got = list(solution.union_stream((iter(lst) for lst in lists), closed=closed))
            if got != expected:
                self.fail(f"union_stream closed={closed} got {got} want {expected} seed {SEED} {lists!r}")
            shuffled = flat[:]
            rng.shuffle(shuffled)
            got = solution.merge_unsorted(shuffled, closed=closed)
            if got != expected:
                self.fail(f"merge_unsorted closed={closed} got {got} want {expected} seed {SEED} {shuffled!r}")
            if lists != before:
                self.fail(f"inputs were modified closed={closed} seed {SEED} {before!r}")
            checked += 4

        def check_lazy(lists):
            # A closed stream may read at most one interval past the first one that
            # starts after the first output ends, plus one current interval per source.
            nonlocal checked
            expected = oracle_union([iv for lst in lists for iv in lst], True)
            counter = [0] * len(lists)
            gen = solution.union_stream([counting(lst, counter, k) for k, lst in enumerate(lists)])
            first = next(gen, None)
            if first != (expected[0] if expected else None):
                self.fail(f"union_stream first got {first} seed {SEED} {lists!r}")
            if first is not None:
                for k, lst in enumerate(lists):
                    bound = sum(1 for iv in lst if iv[0] <= first[1]) + 2
                    if counter[k] > bound:
                        self.fail(f"union_stream read {counter[k]} items from source {k} "
                                  f"before its first output, bound {bound}, seed {SEED} {lists!r}")
                rest = list(gen)
                if [first] + rest != expected:
                    self.fail(f"union_stream lazy got {[first] + rest} seed {SEED} {lists!r}")
            checked += 2

        samples = [
            [[], []],
            [[[3, 5]], []],
            [[], [[3, 5]]],
            [[[1, 3], [5, 9]], [[2, 4], [10, 12]]],
            [[[1, 2], [6, 8]], [[2, 6]]],
            [[[0, 10]], [[1, 2], [3, 4], [5, 6]]],
            [[[1, 2], [4, 6]], [[1, 2], [4, 6]]],
            [[[1, 5]], [[1, 2]]],
            [[[1, 2]], [[1, 5]]],
            [[[2, 2]], [[2, 2]]],
            [[[1, 2]], [[2, 2], [3, 3]]],
            [[[-5, -3]], [[-3, -1]]],
            [[[-9, -7], [-2, 0]], [[-7, -2]]],
            # Each list keeps a gap between its own intervals, so it is valid in both modes.
            [[[0, 2], [4, 6], [8, 10]], [[1, 4], [5, 9]]],
            [[[-big, 0]], [[0, big]]],
            [[[-big, -big], [big, big]], [[-big, big]]],
        ]
        for lists in samples:
            check_all(lists, True)
            check_all(lists, False)
        for lists in ([], [[]], [[], [], []], [[[7, 7]]], [[[1, 2]], [], [[2, 3]], [[0, 0]]]):
            check_all(lists, True)
            check_all(lists, False)
        # These lists hold touching intervals such as [1, 5) and [5, 9). They are disjoint
        # when half-open, but they overlap when closed, so they run in half-open mode only.
        half_open_only = [
            [[[0, 2], [4, 6], [8, 10]], [[1, 5], [5, 9]]],
            [[[1, 3], [3, 5]], []],
            [[[1, 3], [3, 5]], [[2, 4]]],
            [[[0, 0], [1, 1]], [[0, 1]]],
            [[[3, 3]], [[1, 2]]],
        ]
        for lists in half_open_only:
            check_all(lists, False)
        for loose in ([[8, 10], [1, 3], [2, 6], [15, 18]], [[4, 4], [1, 4]], [[2, 2], [2, 2]]):
            for closed in (True, False):
                got = solution.merge_unsorted(loose, closed=closed)
                if got != oracle_union(loose, closed):
                    self.fail(f"merge_unsorted closed={closed} got {got} seed {SEED} {loose!r}")
                checked += 1
        check_lazy([[(0, 0), (2, 2), (4, 4), (6, 6), (8, 8)], [(1, 1)]])
        check_lazy([[(0, 3), (5, 6)], [(1, 2), (4, 4), (9, 9)], []])

        while checked < 500:
            closed = rng.random() < 0.5
            if rng.random() < 0.15:
                scale, offset = 10**15, rng.choice([-big, 0, big])
            else:
                scale, offset = 1, 0
            k = rng.choice([1, 2, 2, 2, 3, 4])
            lists = [random_list(rng, closed, scale, offset) for _ in range(k)]
            check_all(lists, closed)
            if closed:
                check_all(lists, False)
            if closed and rng.random() < 0.3:
                check_lazy([[tuple(iv) for iv in lst] for lst in lists])
            loose = random_loose(rng)
            for mode in (True, False):
                got = solution.merge_unsorted(copy.deepcopy(loose), closed=mode)
                if got != oracle_union(loose, mode):
                    self.fail(f"merge_unsorted closed={mode} got {got} seed {SEED} {loose!r}")
                checked += 1


if __name__ == "__main__":
    unittest.main()
