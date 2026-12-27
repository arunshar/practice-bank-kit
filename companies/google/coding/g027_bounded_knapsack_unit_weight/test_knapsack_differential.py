"""Try every vector of copy counts on small inputs and keep the best total that fits."""
from __future__ import annotations

import itertools
import random
import unittest

SEED = 20261211


def oracle_profile(items):
    """Map each possible number of copies taken to the best total with exactly that many copies."""
    best = {}
    for combo in itertools.product(*[range(c + 1) for _, c in items]):
        copies = sum(combo)
        total = sum(v * k for (v, _), k in zip(items, combo))
        if copies not in best or total > best[copies]:
            best[copies] = total
    return best


def oracle_at_most(profile, W, weight=1):
    """Best total when every copy weighs `weight` and the combined weight is at most W."""
    return max(total for copies, total in profile.items() if weight * copies <= W)


def oracle_exact(profile, W):
    """Best total when exactly W copies are taken, or None when no choice has W copies."""
    return profile.get(W)


def oracle_general(items, W):
    """Best total over every count vector whose summed weight is at most W."""
    best = 0
    for combo in itertools.product(*[range(c + 1) for _, _, c in items]):
        if sum(w * k for (_, w, _), k in zip(items, combo)) <= W:
            best = max(best, sum(v * k for (v, _, _), k in zip(items, combo)))
    return best


def choice_problem(items, W, want, answer):
    """Describe what is wrong with a choose_copies answer, or return None when it is valid."""
    total, taken = answer
    taken = list(taken)
    if total != want:
        return f"total {total} but the best is {want}"
    if len(taken) != len(items):
        return f"{len(taken)} counts for {len(items)} types"
    for (_, c), k in zip(items, taken):
        if not 0 <= k <= c:
            return f"count {k} is outside 0..{c}"
    if sum(taken) > W:
        return f"{sum(taken)} copies exceed W = {W}"
    if sum(v * k for (v, _), k in zip(items, taken)) != total:
        return "the counts do not add up to the reported total"
    return None


EDGE_ITEMS = [
    [],
    [(4, 3)],
    [(9, 5)],
    [(0, 3)],
    [(-3, 2)],
    [(5, 0)],
    [(5, 2), (3, 4), (8, 1)],
    [(7, 3), (7, 2), (1, 10)],
    [(4, 2)] * 6,
    [(-3, 4), (0, 2), (2, 1)],
    [(10, 0), (1, 1)],
    [(10, 2), (1, 5), (3, 4)],
    [(-1, 2), (-5, 1), (0, 0)],
    [(10**18, 2), (-(10**18), 3), (10**18 - 1, 1)],
]
EDGE_W = (0, 1, 2, 4, 9, 25)

EDGE_GENERAL = [
    ([], 0),
    ([], 5),
    ([(10, 2, 1), (6, 1, 2)], 2),
    ([(5, 3, 2)], 2),
    ([(5, 3, 2)], 6),
    ([(0, 1, 3), (-2, 1, 2)], 4),
    ([(10**18, 1, 2), (1, 5, 3)], 7),
    ([(4, 2, 3), (4, 2, 3), (3, 1, 1)], 5),
]

# Hand-worked answers for counts too large to enumerate. There are 10**18 copies of
# value 10**9, 10**18 copies of value 7 and 3 copies of value 1.
BIG = 10**18
HUGE_ITEMS = [(10**9, BIG), (7, BIG), (1, 3)]
HUGE_W = BIG + 5
HUGE_WANT = 10**9 * BIG + 7 * 5


class KnapsackDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def unit_case(items, W, seed, k, capacities):
            """Compare every unit-weight function on one item list."""
            nonlocal checked
            profile = oracle_profile(items)
            want = oracle_at_most(profile, W)
            case = (items, W, seed)
            got = solution.max_value(list(items), W, seed=seed)
            if got != want:
                self.fail(f"max_value seed {SEED} {case!r} got {got!r} want {want!r}")
            got = solution.max_value_sorted(list(items), W)
            if got != want:
                self.fail(f"max_value_sorted seed {SEED} {(items, W)!r} got {got!r} want {want!r}")
            got = solution.max_value_dp(list(items), W)
            if got != want:
                self.fail(f"max_value_dp seed {SEED} {(items, W)!r} got {got!r} want {want!r}")
            problem = choice_problem(items, W, want, solution.choose_copies(list(items), W, seed=seed))
            if problem:
                self.fail(f"choose_copies seed {SEED} {case!r}: {problem}")
            want_exact = oracle_exact(profile, W)
            got = solution.max_value_exact(list(items), W, seed=seed)
            if got != want_exact:
                self.fail(f"max_value_exact seed {SEED} {case!r} got {got!r} want {want_exact!r}")
            want_k = oracle_at_most(profile, W, weight=k)
            got = solution.max_value_equal_weight(list(items), W, k, seed=seed)
            if got != want_k:
                self.fail(f"max_value_equal_weight seed {SEED} {(items, W, k, seed)!r} got {got!r} want {want_k!r}")
            checked += 6
            cq = solution.CapacityQuery(list(items))
            for cap in capacities:
                want_cap = oracle_at_most(profile, cap)
                got = cq.query(cap)
                if got != want_cap:
                    self.fail(f"CapacityQuery seed {SEED} {(items, capacities, cap)!r} got {got!r} want {want_cap!r}")
                checked += 1

        def general_case(items, W):
            nonlocal checked
            want = oracle_general(items, W)
            got = solution.bounded_knapsack(list(items), W)
            if got != want:
                self.fail(f"bounded_knapsack seed {SEED} {(items, W)!r} got {got!r} want {want!r}")
            checked += 1

        for items in EDGE_ITEMS:
            for W in EDGE_W:
                unit_case(items, W, seed=W, k=1 + W % 3, capacities=(0, W, W + 3))
        for items, W in EDGE_GENERAL:
            general_case(items, W)

        # Huge counts, checked against the hand-worked answers above.
        self.assertEqual(solution.max_value(list(HUGE_ITEMS), HUGE_W, seed=1), HUGE_WANT)
        self.assertEqual(solution.max_value_sorted(list(HUGE_ITEMS), HUGE_W), HUGE_WANT)
        problem = choice_problem(HUGE_ITEMS, HUGE_W, HUGE_WANT,
                                 solution.choose_copies(list(HUGE_ITEMS), HUGE_W, seed=1))
        if problem:
            self.fail(f"choose_copies seed {SEED} {(HUGE_ITEMS, HUGE_W)!r}: {problem}")
        self.assertEqual(solution.CapacityQuery(list(HUGE_ITEMS)).query(HUGE_W), HUGE_WANT)
        self.assertEqual(solution.max_value_equal_weight(list(HUGE_ITEMS), 2 * HUGE_W, 2, seed=1), HUGE_WANT)
        self.assertEqual(solution.max_value_exact(list(HUGE_ITEMS), 2 * BIG + 3, seed=1),
                         10**9 * BIG + 7 * BIG + 3)
        self.assertIsNone(solution.max_value_exact(list(HUGE_ITEMS), 2 * BIG + 4, seed=1))
        checked += 7

        # The contract says a negative W or a negative count raises ValueError,
        # and the tests say an equal weight of 0 does too.
        error_calls = [
            ("max_value W", lambda: solution.max_value([(1, 1)], -1, seed=0)),
            ("max_value count", lambda: solution.max_value([(1, -1)], 1, seed=0)),
            ("max_value_sorted W", lambda: solution.max_value_sorted([(1, 1)], -1)),
            ("max_value_sorted count", lambda: solution.max_value_sorted([(3, 2), (1, -1)], 4)),
            ("max_value_dp W", lambda: solution.max_value_dp([(1, 1)], -1)),
            ("max_value_dp count", lambda: solution.max_value_dp([(1, -1)], 1)),
            ("choose_copies W", lambda: solution.choose_copies([(1, 1)], -2, seed=0)),
            ("choose_copies count", lambda: solution.choose_copies([(2, 1), (1, -3)], 1, seed=0)),
            ("max_value_exact W", lambda: solution.max_value_exact([(1, 1)], -1, seed=0)),
            ("max_value_exact count", lambda: solution.max_value_exact([(1, -1)], 0, seed=0)),
            ("equal_weight k", lambda: solution.max_value_equal_weight([(5, 2)], 4, 0, seed=0)),
            ("equal_weight W", lambda: solution.max_value_equal_weight([(5, 2)], -1, 1, seed=0)),
            ("equal_weight count", lambda: solution.max_value_equal_weight([(5, -2)], 4, 2, seed=0)),
            ("CapacityQuery count", lambda: solution.CapacityQuery([(5, 2), (4, -1)])),
            ("CapacityQuery W", lambda: solution.CapacityQuery([(5, 2)]).query(-1)),
            ("bounded_knapsack W", lambda: solution.bounded_knapsack([(5, 1, 2)], -1)),
            ("bounded_knapsack count", lambda: solution.bounded_knapsack([(5, 1, -2)], 3)),
        ]
        for name, call in error_calls:
            with self.assertRaises(ValueError, msg=f"{name} seed {SEED}"):
                call()
            checked += 1

        edge_checked = checked
        while checked < max(500, edge_checked + 500):
            n = rng.randint(0, 6)
            cmax = 4 if n <= 4 else 2
            style = rng.randrange(3)
            if style == 0:
                pool = [-2, 0, 3, 3, 5, 5, 9]
                values = [rng.choice(pool) for _ in range(n)]
            elif style == 1:
                values = [rng.randint(-6, 12) for _ in range(n)]
            else:
                values = [rng.randint(-(10**18), 10**18) for _ in range(n)]
            items = [(v, rng.randint(0, cmax)) for v in values]
            copies = sum(c for _, c in items)
            W = rng.randint(0, copies + 2)
            capacities = [0, copies, copies + 1] + [rng.randint(0, copies + 2) for _ in range(2)]
            rng.shuffle(capacities)
            unit_case(items, W, seed=rng.randrange(10**6), k=rng.randint(1, 4), capacities=capacities)

            gitems = [(rng.randint(-3, 12), rng.randint(1, 4), rng.randint(0, 3))
                      for _ in range(rng.randint(0, 4))]
            general_case(gitems, rng.randint(0, 14))


if __name__ == "__main__":
    unittest.main()
