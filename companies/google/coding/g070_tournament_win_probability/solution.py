"""g070: Tournament win probability by bracket round.

Fixed knockout bracket. Team i plays team i^1 in round 1. In round r (1-based),
the block of size 2^r containing i splits into two halves of size 2^(r-1), and
i meets a survivor from the half that does not contain i.

win[r][i] = win[r-1][i] * sum_{j in opposite half} win[r-1][j] * P[i][j]

Round r costs N * 2^(r-1) multiply-adds, because each of the N teams scans an
opposite half of size 2^(r-1). The sum over all rounds is N * (N - 1) = O(N^2).
"""

from __future__ import annotations

import random
from typing import List, Sequence

Matrix = Sequence[Sequence[float]]


def _check_power_of_two(n: int) -> int:
    """Return log2(n) or raise ValueError if n is not a positive power of two."""
    if n < 1 or n & (n - 1):
        raise ValueError(f"N must be a positive power of two, got {n}")
    return n.bit_length() - 1


def survival_table(P: Matrix) -> List[List[float]]:
    """Return table[r][i] = probability that team i survives the first r rounds.

    table[0] is all ones. table[n][i] is the championship probability.
    Time O(N^2), space O(N log N) for the full table.
    """
    n_teams = len(P)
    rounds = _check_power_of_two(n_teams)
    table: List[List[float]] = [[1.0] * n_teams]
    for r in range(1, rounds + 1):
        prev = table[-1]
        half = 1 << (r - 1)
        cur = [0.0] * n_teams
        for i in range(n_teams):
            if prev[i] == 0.0:
                continue
            # The opposite half: flip bit (r-1) of i and take that aligned block.
            start = (i ^ half) & ~(half - 1)
            row = P[i]
            s = 0.0
            for j in range(start, start + half):
                s += prev[j] * row[j]
            cur[i] = prev[i] * s
        table.append(cur)
    return table


def tournament_win_probability(P: Matrix, t: int) -> float:
    """Base problem: probability that team t wins the whole bracket."""
    n_teams = len(P)
    if not 0 <= t < n_teams:
        raise ValueError("t out of range")
    return survival_table(P)[-1][t]


def all_win_probabilities(P: Matrix) -> List[float]:
    """Variant A: championship probability for every team (sums to 1)."""
    return survival_table(P)[-1]


def round_survival(P: Matrix, t: int) -> List[float]:
    """Variant B: [P(t survives round 1), ..., P(t survives round n)]."""
    n_teams = len(P)
    if not 0 <= t < n_teams:
        raise ValueError("t out of range")
    table = survival_table(P)
    return [table[r][t] for r in range(1, len(table))]


def pad_with_byes(P: Matrix) -> List[List[float]]:
    """Variant C helper: pad P to the next power of two with bye teams.

    A real team beats a bye with probability 1. A bye beats nothing. When two
    byes meet, the 'winner' is a bye whose survival is irrelevant because no
    real team's probability depends on a bye's win chance against a real team
    (that chance is 0). Bye-vs-bye entries are set to 0.5 for symmetry.
    """
    n = len(P)
    if n < 1:
        raise ValueError("need at least one team")
    size = 1
    while size < n:
        size <<= 1
    out = [[0.0] * size for _ in range(size)]
    for i in range(size):
        for j in range(size):
            if i == j:
                continue
            if i < n and j < n:
                out[i][j] = float(P[i][j])
            elif i < n:
                out[i][j] = 1.0
            elif j < n:
                out[i][j] = 0.0
            else:
                out[i][j] = 0.5
    return out


def win_probability_with_byes(P: Matrix, t: int) -> float:
    """Variant C: any N >= 1, byes fill the bracket after the last real team."""
    if not 0 <= t < len(P):
        raise ValueError("t out of range")
    return tournament_win_probability(pad_with_byes(P), t)


def simulate_win_probability(
    P: Matrix, t: int, trials: int = 100_000, seed: int | None = 0
) -> float:
    """Variant D: Monte Carlo estimate. Standard error is at most 0.5/sqrt(trials)."""
    n_teams = len(P)
    _check_power_of_two(n_teams)
    rng = random.Random(seed)
    wins = 0
    for _ in range(trials):
        alive = list(range(n_teams))
        while len(alive) > 1:
            nxt = []
            for k in range(0, len(alive), 2):
                a, b = alive[k], alive[k + 1]
                nxt.append(a if rng.random() < P[a][b] else b)
            alive = nxt
        if alive[0] == t:
            wins += 1
    return wins / trials


def parse_input(text: str) -> tuple[List[List[float]], int]:
    """Parse the practice format: 'N t' then N rows of N floats."""
    tokens = text.split()
    n, t = int(tokens[0]), int(tokens[1])
    vals = [float(x) for x in tokens[2 : 2 + n * n]]
    if len(vals) != n * n:
        raise ValueError("matrix is incomplete")
    P = [vals[r * n : (r + 1) * n] for r in range(n)]
    return P, t


def solve(text: str) -> str:
    """Full I/O wrapper: returns the answer with ten decimals."""
    P, t = parse_input(text)
    return f"{tournament_win_probability(P, t):.10f}"
