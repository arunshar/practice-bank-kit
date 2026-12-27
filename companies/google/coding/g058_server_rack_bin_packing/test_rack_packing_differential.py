"""This file tries every set partition of a few servers and compares rack counts, packings, bounds and first fit."""
from __future__ import annotations

import itertools
import math
import random
import unittest
from fractions import Fraction

SEED = 20261211
MAX_N = 8
BIG = 10 ** 9


def _partitions(n):
    """Return every way to split servers 0..n-1 into non-empty groups, as lists of index lists."""
    if n == 0:
        return [[]]
    out = []
    for rest in _partitions(n - 1):
        for g in range(len(rest)):
            out.append([blk + [n - 1] if k == g else list(blk) for k, blk in enumerate(rest)])
        out.append([list(blk) for blk in rest] + [[n - 1]])
    return out


PARTITIONS = {}


def partitions_of(n):
    if n not in PARTITIONS:
        PARTITIONS[n] = _partitions(n)
    return PARTITIONS[n]


def group_fits(group, demands, caps):
    return all(sum(demands[i][k] for i in group) <= caps[k] for k in range(len(caps)))


def oracle_min(demands, caps):
    """Return the fewest groups over all set partitions whose groups each fit the caps, or -1."""
    if any(any(x > c for x, c in zip(d, caps)) for d in demands):
        return -1
    best = None
    for part in partitions_of(len(demands)):
        if all(group_fits(g, demands, caps) for g in part):
            if best is None or len(part) < best:
                best = len(part)
    return best


def oracle_lower_bound(demands, caps):
    """Return the largest value, over all resources, of the total demand divided by the cap and rounded up."""
    if not demands:
        return 0
    return max(math.ceil(Fraction(sum(d[k] for d in demands), caps[k])) for k in range(len(caps)))


def canonical(groups):
    return tuple(sorted(tuple(sorted(g)) for g in groups))


def first_fit(order, demands, caps):
    """Put each server, in the given order, into the earliest opened rack that still has room."""
    groups, loads = [], []
    for i in order:
        for r, load in enumerate(loads):
            if all(load[k] + demands[i][k] <= caps[k] for k in range(len(caps))):
                loads[r] = [load[k] + demands[i][k] for k in range(len(caps))]
                groups[r].append(i)
                break
        else:
            loads.append(list(demands[i]))
            groups.append([i])
    return canonical(groups)


def ffd_outcomes(demands, caps, limit=720):
    """Return every first-fit result over the orders that sort servers by largest normalized demand, high first.

    Servers with equal keys may come in any order, so this replays first fit for every
    order of each tie group. It returns None when there are more than `limit` orders.
    """
    keyed = sorted(range(len(demands)),
                   key=lambda i: max(Fraction(x, c) for x, c in zip(demands[i], caps)),
                   reverse=True)
    ties = [list(g) for _, g in itertools.groupby(
        keyed, key=lambda i: max(Fraction(x, c) for x, c in zip(demands[i], caps)))]
    if math.prod(math.factorial(len(g)) for g in ties) > limit:
        return None
    outcomes = set()
    for choice in itertools.product(*(itertools.permutations(g) for g in ties)):
        outcomes.add(first_fit([i for g in choice for i in g], demands, caps))
    return outcomes


def packing_problem(groups, demands, caps):
    """Return a short reason the grouping is not a valid packing, or None when it is valid."""
    if not isinstance(groups, list):
        return f"not a list: {groups!r}"
    for g in groups:
        if not g:
            return "empty rack"
    seen = sorted(i for g in groups for i in g)
    if seen != list(range(len(demands))):
        return f"servers placed {seen}"
    for g in groups:
        if not group_fits(g, demands, caps):
            return f"rack {g} is over a cap"
    return None


class RackPackingDifferential(unittest.TestCase):
    def check_multi(self, solution, demands, caps, want, small_values):
        """Compare every d-resource function on one input. Returns the number of comparisons."""
        tag = f"seed {SEED} {(demands, caps)!r}"
        got = solution.min_racks_multi(demands, caps)
        if got != want:
            self.fail(f"min_racks_multi {tag} got {got} want {want}")
        got = solution.min_racks_backtracking(demands, caps)
        if got != want:
            self.fail(f"min_racks_backtracking {tag} got {got} want {want}")
        groups = solution.pack_multi(demands, caps)
        if want == -1:
            if groups is not None:
                self.fail(f"pack_multi {tag} got {groups!r} want None")
        else:
            why = packing_problem(groups, demands, caps)
            if why is not None or len(groups) != want:
                self.fail(f"pack_multi {tag} got {groups!r} ({why}) want {want} racks")
        ffd = solution.first_fit_decreasing(demands, caps)
        if want == -1:
            if ffd is not None:
                self.fail(f"first_fit_decreasing {tag} got {ffd!r} want None")
        else:
            why = packing_problem(ffd, demands, caps)
            if why is not None or len(ffd) < want:
                self.fail(f"first_fit_decreasing {tag} got {ffd!r} ({why}) optimum {want}")
            outcomes = ffd_outcomes(demands, caps) if small_values else None
            if outcomes is not None and canonical(ffd) not in outcomes:
                self.fail(f"first_fit_decreasing {tag} got {ffd!r} want one of {sorted(outcomes)}")
        checked = 4
        if want != -1:
            lb = solution.lower_bound(demands, caps)
            exp = oracle_lower_bound(demands, caps)
            if lb != exp or lb > want:
                self.fail(f"lower_bound {tag} got {lb} want {exp} (optimum {want})")
            checked += 1
        return checked

    def check_two(self, solution, bw, pw, B, P):
        """Compare the base two-resource functions and the general ones on one input."""
        demands = list(zip(bw, pw))
        caps = (B, P)
        want = oracle_min(demands, caps)
        tag = f"seed {SEED} {(bw, pw, B, P)!r}"
        got = solution.min_racks(list(bw), list(pw), B, P)
        if got != want:
            self.fail(f"min_racks {tag} got {got} want {want}")
        groups = solution.pack_servers(list(bw), list(pw), B, P)
        if want == -1:
            if groups is not None:
                self.fail(f"pack_servers {tag} got {groups!r} want None")
        else:
            why = packing_problem(groups, demands, caps)
            if why is not None or len(groups) != want:
                self.fail(f"pack_servers {tag} got {groups!r} ({why}) want {want} racks")
        small = max(list(bw) + list(pw) + [B, P]) <= 1000
        return 2 + self.check_multi(solution, demands, caps, want, small)

    def check_one(self, solution, sizes, cap):
        """Compare the one-resource function and the general ones on one input."""
        want = oracle_min([(s,) for s in sizes], (cap,))
        got = solution.min_racks_1d(list(sizes), cap)
        if got != want:
            self.fail(f"min_racks_1d seed {SEED} {(sizes, cap)!r} got {got} want {want}")
        small = max(list(sizes) + [cap]) <= 1000
        return 1 + self.check_multi(solution, [(s,) for s in sizes], (cap,), want, small)

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        # The hand-picked two-resource samples cover empty input, one server, exact capacity, -1 by
        # either resource, the question's examples, duplicates and complementary shapes. They also
        # cover the case where one best load per set is not enough, and the maximum values from question.md.
        two_samples = [
            ([], [], 5, 5),
            ([3], [3], 5, 5),
            ([5], [5], 5, 5),
            ([6], [5], 5, 5),
            ([5], [6], 5, 5),
            ([11, 1], [1, 1], 10, 10),
            ([1, 1], [1, 11], 10, 10),
            ([6, 4, 5, 5], [4, 6, 5, 5], 10, 10),
            ([6, 5, 4], [6, 5, 4], 10, 10),
            ([1, 1, 1], [9, 9, 9], 100, 10),
            ([3] * 6, [3] * 6, 9, 9),
            ([1] * 7, [1] * 7, 1, 1),
            ([9, 1, 9, 1, 9, 1], [1, 9, 1, 9, 1, 9], 10, 10),
            ([1, 2, 3, 4], [4, 3, 2, 1], 10, 10),
            ([1, 2, 3, 4], [4, 3, 2, 1], 9, 10),
            ([6, 3, 1, 8, 4, 2], [3, 8, 12, 5, 2, 8], 17, 20),
            ([6] * 7, [1] * 7, 10, 10),
            ([BIG, BIG, 1], [1, 1, BIG - 1], BIG, BIG),
            ([BIG - 1, 1], [1, BIG - 1], BIG, BIG),
            ([BIG // 2] * 4, [BIG // 2] * 4, BIG, BIG),
            ([BIG] * 3, [BIG] * 3, BIG, BIG),
            ([1, BIG], [1, 1], BIG - 1, BIG),
            ([BIG // 3] * 7, [1] * 7, BIG, 2),
        ]
        for bw, pw, B, P in two_samples:
            checked += self.check_two(solution, bw, pw, B, P)

        for bw, pw in (([1, 2], [1]), ([], [1]), ([3], [])):
            with self.assertRaises(ValueError, msg=f"min_racks seed {SEED} {(bw, pw)!r}"):
                solution.min_racks(bw, pw, 5, 5)
            checked += 1

        one_samples = [
            ([], 5),
            ([5], 5),
            ([6], 5),
            ([3, 3, 3], 9),
            ([7, 5, 5, 4, 4, 3, 2], 15),
            ([1] * 7, 1),
            ([BIG, BIG], BIG),
            ([BIG - 1, 1, 2], BIG),
        ]
        for sizes, cap in one_samples:
            checked += self.check_one(solution, sizes, cap)

        multi_samples = [
            ([(5, 1, 1), (1, 5, 1), (1, 1, 5), (5, 5, 5)], (6, 6, 6)),
            ([(s, 0) for s in [7, 5, 5, 4, 4, 3, 2]], (15, 1)),
            ([(6, 1), (1, 6), (6, 1), (1, 6)], (10, 10)),
            ([(2, 2, 2)] * 5, (4, 4, 4)),
        ]
        for demands, caps in multi_samples:
            checked += self.check_multi(solution, demands, caps, oracle_min(demands, caps), True)

        while checked < 4000:
            mode = rng.random()
            if mode < 0.6:
                n = rng.randint(0, MAX_N)
                B, P = rng.randint(1, 12), rng.randint(1, 12)
                style = rng.random()
                bw, pw = [], []
                for _ in range(n):
                    if style < 0.15:
                        bw.append(rng.randint(1, B + 2))
                        pw.append(rng.randint(1, P + 2))
                    elif style < 0.4 and rng.random() < 0.5:
                        bw.append(rng.randint((B + 1) // 2, B))
                        pw.append(rng.randint(1, max(1, P // 3)))
                    elif style < 0.4:
                        bw.append(rng.randint(1, max(1, B // 3)))
                        pw.append(rng.randint((P + 1) // 2, P))
                    else:
                        bw.append(rng.randint(1, B))
                        pw.append(rng.randint(1, P))
                checked += self.check_two(solution, bw, pw, B, P)
            elif mode < 0.8:
                n = rng.randint(0, MAX_N)
                cap = rng.randint(1, 20)
                top = cap + 2 if rng.random() < 0.15 else cap
                sizes = [rng.randint(1, top) for _ in range(n)]
                checked += self.check_one(solution, sizes, cap)
            else:
                n = rng.randint(0, 6)
                caps = tuple(rng.randint(1, 9) for _ in range(3))
                over = rng.random() < 0.15
                demands = [tuple(rng.randint(1, c + (1 if over else 0)) for c in caps)
                           for _ in range(n)]
                checked += self.check_multi(solution, demands, caps, oracle_min(demands, caps), True)


if __name__ == "__main__":
    unittest.main()
