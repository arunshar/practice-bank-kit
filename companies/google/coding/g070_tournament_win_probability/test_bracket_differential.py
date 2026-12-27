"""Enumerate every way the bracket matches can go and add up the chance of each outcome."""
from __future__ import annotations

import itertools
import math
import random
import re
import unittest

SEED = 20261211
TOL = 1e-10


def enumerate_brackets(P, size):
    """Yield (probability, rounds) for every pattern of match results.

    The field is teams 0 to len(P) - 1 followed by byes (None) up to `size`.
    rounds[r] lists who is still in after r rounds. A team facing a bye goes
    through with chance 1, and two byes produce a bye.
    """
    entrants = list(range(len(P))) + [None] * (size - len(P))

    def walk(alive, prob, history):
        if len(alive) == 1:
            yield prob, history
            return
        options = []
        for k in range(0, len(alive), 2):
            a, b = alive[k], alive[k + 1]
            if a is None:
                options.append([(b, 1.0)])
            elif b is None:
                options.append([(a, 1.0)])
            else:
                options.append([(a, P[a][b]), (b, P[b][a])])
        for pick in itertools.product(*options):
            p = prob
            nxt = []
            for winner, chance in pick:
                p *= chance
                nxt.append(winner)
            yield from walk(nxt, p, history + [nxt])

    yield from walk(entrants, 1.0, [entrants])


def oracle_table(P):
    """table[r][i] is the total chance of every outcome where team i is still in after r rounds."""
    n = len(P)
    table = None
    for prob, history in enumerate_brackets(P, n):
        if table is None:
            table = [[0.0] * n for _ in history]
        for r, alive in enumerate(history):
            for i in alive:
                table[r][i] += prob
    return table


def oracle_certain_table(P):
    """Play a bracket whose every match result is certain (entries 0 or 1) round by round."""
    n = len(P)
    alive = list(range(n))
    rows = [set(alive)]
    while len(alive) > 1:
        alive = [a if P[a][b] == 1.0 else b for a, b in zip(alive[0::2], alive[1::2])]
        rows.append(set(alive))
    return [[1.0 if i in row else 0.0 for i in range(n)] for row in rows]


def next_power_of_two(n):
    size = 1
    while size < n:
        size *= 2
    return size


def oracle_with_byes(P, t):
    """Chance that real team t is the last one standing once byes fill the field."""
    total = 0.0
    for prob, history in enumerate_brackets(P, next_power_of_two(len(P))):
        if history[-1][0] == t:
            total += prob
    return total


def random_matrix(rng, n, kind):
    P = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            if kind == "uniform":
                p = rng.random()
            elif kind == "grid":
                p = rng.choice([0.0, 0.25, 0.5, 0.75, 1.0])
            else:
                p = float(rng.random() < 0.5)
            P[i][j], P[j][i] = p, 1.0 - p
    return P


def to_text(P, t):
    return f"{len(P)} {t}\n" + "\n".join(" ".join(repr(x) for x in row) for row in P) + "\n"


def is_certain(P):
    return all(P[i][j] in (0.0, 1.0) for i in range(len(P)) for j in range(len(P)) if i != j)


def close_rows(got, want):
    if len(got) != len(want):
        return False
    return all(abs(g - w) <= TOL for g, w in zip(got, want))


EX1 = [
    [0, 0.6, 0.5, 0.4],
    [0.4, 0, 0.7, 0.8],
    [0.5, 0.3, 0, 0.55],
    [0.6, 0.2, 0.45, 0],
]


def _ordered(n, reverse=False):
    """The lower index always wins, or the higher one when reverse is set."""
    return [[0.0 if i == j else float((i < j) != reverse) for j in range(n)] for i in range(n)]


def _never_wins(n, loser):
    P = [[0.0 if i == j else 0.5 for j in range(n)] for i in range(n)]
    for j in range(n):
        if j != loser:
            P[loser][j], P[j][loser] = 0.0, 1.0
    return P


def _cycle4():
    # 0 beats 1, 1 beats 2, 2 beats 3, 3 beats 0, 0 beats 2 and 1 beats 3, all with certainty.
    P = [[0.0] * 4 for _ in range(4)]
    for a, b in [(0, 1), (1, 2), (2, 3), (3, 0), (0, 2), (1, 3)]:
        P[a][b], P[b][a] = 1.0, 0.0
    return P


class BracketDifferential(unittest.TestCase):
    def _check_power_of_two_field(self, solution, P, table, ts):
        n = len(P)
        got = solution.survival_table(P)
        if len(got) != len(table) or any(not close_rows(g, w) for g, w in zip(got, table)):
            self.fail(f"survival_table seed {SEED} {P!r}")
        if not close_rows(solution.all_win_probabilities(P), table[-1]):
            self.fail(f"all_win_probabilities seed {SEED} {P!r}")
        checked = 2
        for t in ts:
            if abs(solution.tournament_win_probability(P, t) - table[-1][t]) > TOL:
                self.fail(f"tournament_win_probability seed {SEED} {(P, t)!r}")
            want_rounds = [table[r][t] for r in range(1, len(table))]
            if not close_rows(solution.round_survival(P, t), want_rounds):
                self.fail(f"round_survival seed {SEED} {(P, t)!r}")
            checked += 2
        return checked

    def _check_text(self, solution, P, t, want):
        text = to_text(P, t)
        parsed_P, parsed_t = solution.parse_input(text)
        if parsed_t != t or parsed_P != [[float(x) for x in row] for row in P]:
            self.fail(f"parse_input seed {SEED} {text!r}")
        out = solution.solve(text)
        if not re.fullmatch(r"\d\.\d{10}", out) or abs(float(out) - want) > 1e-9:
            self.fail(f"solve seed {SEED} {text!r} gave {out!r}, want {want!r}")
        return 2

    def _check_byes(self, solution, P):
        n = len(P)
        size = next_power_of_two(n)
        Q = solution.pad_with_byes(P)
        ok = len(Q) == size and all(len(row) == size for row in Q)
        for i in range(size):
            for j in range(size):
                if not ok or i == j:
                    continue
                if i < n and j < n:
                    ok = Q[i][j] == P[i][j]
                elif i < n:
                    ok = Q[i][j] == 1.0
                elif j < n:
                    ok = Q[i][j] == 0.0
                else:
                    # question.md fixes no value for a match between two byes, because no real
                    # team depends on it. The padded field must still be a valid matrix, so the
                    # two entries lie in [0, 1] and add up to 1.
                    ok = 0.0 <= Q[i][j] <= 1.0 and abs(Q[i][j] + Q[j][i] - 1.0) <= 1e-12
        if not ok:
            self.fail(f"pad_with_byes seed {SEED} {P!r}")
        for t in range(n):
            if abs(solution.win_probability_with_byes(P, t) - oracle_with_byes(P, t)) > TOL:
                self.fail(f"win_probability_with_byes seed {SEED} {(P, t)!r}")
        return 1 + n

    def _check_simulation(self, solution, P, t, trials, seed, exact):
        first = solution.simulate_win_probability(P, t, trials=trials, seed=seed)
        again = solution.simulate_win_probability(P, t, trials=trials, seed=seed)
        wins = first * trials
        if first != again or not 0.0 <= first <= 1.0 or abs(wins - round(wins)) > 1e-6:
            self.fail(f"simulate shape seed {SEED} {(P, t, trials, seed)!r} gave {first!r} then {again!r}")
        if is_certain(P):
            if first != exact:
                self.fail(f"simulate certain seed {SEED} {(P, t, trials, seed)!r} gave {first!r}")
        elif abs(first - exact) > 5 * 0.5 / math.sqrt(trials):
            self.fail(f"simulate far seed {SEED} {(P, t, trials, seed)!r} gave {first!r}, exact {exact!r}")
        return 1

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        # Hand-picked power-of-two fields, checked against full enumeration.
        samples = [
            [[0.0]],
            [[0, 0.7], [0.3, 0]],
            EX1,
            [[0.0 if i == j else 0.5 for j in range(8)] for i in range(8)],
            _ordered(8),
            _ordered(8, reverse=True),
            _never_wins(4, 2),
            _never_wins(8, 5),
            _cycle4(),
            random_matrix(rng, 16, "uniform"),
        ]
        for P in samples:
            table = oracle_table(P)
            checked += self._check_power_of_two_field(solution, P, table, range(len(P)))
            checked += self._check_text(solution, P, 0, table[-1][0])
            checked += self._check_text(solution, P, len(P) - 1, table[-1][-1])
            checked += self._check_simulation(solution, P, len(P) - 1, 400, 3, table[-1][-1])

        # Worked values from question.md, as an anchor for the oracle itself.
        self.assertAlmostEqual(oracle_table(EX1)[-1][0], 0.273, places=12)
        self.assertEqual(solution.solve(to_text(EX1, 0)), "0.2730000000")
        checked += 1

        # Large fields with a result known for certain: every match is decided, or every match is a coin flip.
        big = random_matrix(rng, 512, "certain")
        checked += self._check_power_of_two_field(
            solution, big, oracle_certain_table(big), [0, 1, 255, 256, 511, rng.randrange(512)]
        )
        perm = list(range(256))
        rng.shuffle(perm)
        ranked = [[0.0 if i == j else float(perm[i] < perm[j]) for j in range(256)] for i in range(256)]
        checked += self._check_power_of_two_field(
            solution, ranked, oracle_certain_table(ranked), [perm.index(0), 0, 255]
        )
        flips = [[0.0 if i == j else 0.5 for j in range(256)] for i in range(256)]
        coin_table = [[1.0 / (1 << r)] * 256 for r in range(9)]
        checked += self._check_power_of_two_field(solution, flips, coin_table, [0, 100, 255])

        # Documented errors: a field size that is not a power of two, and a team index past the end.
        for n in (3, 5, 6):
            with self.assertRaises(ValueError, msg=f"non power of two seed {SEED} n={n}"):
                solution.tournament_win_probability(random_matrix(rng, n, "uniform"), 0)
            checked += 1
        with self.assertRaises(ValueError, msg=f"empty field seed {SEED}"):
            solution.survival_table([])
        with self.assertRaises(ValueError, msg=f"t out of range seed {SEED}"):
            solution.tournament_win_probability(EX1, 4)
        checked += 2

        # Byes: hand-picked fields of every size from 1 to 9.
        bye_samples = [
            [[0.0]],
            [[0, 0.6, 0.5], [0.4, 0, 0.7], [0.5, 0.3, 0]],
            EX1,
            _never_wins(3, 2),
            _ordered(5, reverse=True),
            random_matrix(rng, 6, "grid"),
            random_matrix(rng, 7, "certain"),
            random_matrix(rng, 9, "uniform"),
        ]
        for P in bye_samples:
            checked += self._check_byes(solution, P)

        # Random small fields until at least 500 comparisons are made.
        rounds = 0
        while checked < 500:
            rounds += 1
            kind = rng.choice(["uniform", "grid", "certain"])
            n = rng.choice([1, 2, 2, 4, 4, 8, 8])
            P = random_matrix(rng, n, kind)
            table = oracle_table(P)
            t = rng.randrange(n)
            checked += self._check_power_of_two_field(solution, P, table, [t, rng.randrange(n)])
            checked += self._check_text(solution, P, t, table[-1][t])
            if rounds % 4 == 0:
                trials = rng.choice([200, 500, 1000])
                checked += self._check_simulation(
                    solution, P, t, trials, rng.randrange(10**6), table[-1][t]
                )
            m = rng.randint(1, 9)
            checked += self._check_byes(solution, random_matrix(rng, m, rng.choice(["uniform", "grid", "certain"])))


if __name__ == "__main__":
    unittest.main()
