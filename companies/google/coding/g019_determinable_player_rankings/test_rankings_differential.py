"""Walk every result chain from every player and enumerate orders to check rankings on small inputs."""
from __future__ import annotations

import itertools
import random
import unittest

SEED = 20261211


def oracle_reach(n, results):
    """Map each player to the set of players it is inferred to beat by following results."""
    out = {p: [] for p in range(1, n + 1)}
    for winner, loser in results:
        out[winner].append(loser)
    reach = {}
    for start in range(1, n + 1):
        seen = set()
        stack = list(out[start])
        while stack:
            v = stack.pop()
            if v not in seen:
                seen.add(v)
                stack.extend(out[v])
        reach[start] = seen
    return reach


def oracle_has_cycle(n, results):
    reach = oracle_reach(n, results)
    return any(p in reach[p] for p in range(1, n + 1))


def oracle_players(n, results):
    reach = oracle_reach(n, results)
    return [
        p
        for p in range(1, n + 1)
        if all(q in reach[p] or p in reach[q] for q in range(1, n + 1) if q != p)
    ]


def oracle_ranks(n, results):
    reach = oracle_reach(n, results)
    return [
        (p, 1 + sum(1 for q in range(1, n + 1) if p in reach[q]))
        for p in oracle_players(n, results)
    ]


def oracle_full_ranking(n, results):
    """The order is fixed when every player is determinable. Strongest first."""
    if len(oracle_players(n, results)) != n:
        return None
    reach = oracle_reach(n, results)
    return sorted(range(1, n + 1), key=lambda p: sum(1 for q in range(1, n + 1) if p in reach[q]))


def oracle_unique_order(n, results):
    """Try every order of the players. Return the only one that obeys all results, else None."""
    found = None
    for order in itertools.permutations(range(1, n + 1)):
        pos = {p: i for i, p in enumerate(order)}
        if all(pos[w] < pos[l] for w, l in results):
            if found is not None:
                return None
            found = list(order)
    return found


def oracle_closure(n, results):
    reach = oracle_reach(n, results)
    beats = [sum(1 << (j - 1) for j in reach[v]) for v in range(1, n + 1)]
    beaten_by = [
        sum(1 << (j - 1) for j in range(1, n + 1) if v in reach[j]) for v in range(1, n + 1)
    ]
    return beats, beaten_by


def oracle_solve(n, results):
    ids = oracle_players(n, results)
    return f"{len(ids)}\n{' '.join(map(str, ids))}"


def to_text(n, results, trailing):
    lines = [f"{n} {len(results)}"] + [f"{w} {l}" for w, l in results]
    return "\n".join(lines) + ("\n" if trailing else "")


def random_dag(rng, n):
    perm = list(range(1, n + 1))
    rng.shuffle(perm)
    pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    edges = []
    if rng.random() < 0.5:
        edges += [(i, i + 1) for i in range(n - 1) if rng.random() < 0.85]
    edges += rng.sample(pairs, rng.randint(0, len(pairs)))
    if edges:
        edges += [rng.choice(edges) for _ in range(rng.randint(0, 2))]
    rng.shuffle(edges)
    return [(perm[i], perm[j]) for i, j in edges]


def random_digraph(rng, n):
    """Arbitrary pairs of valid IDs. Self matches and cycles are allowed."""
    return [(rng.randint(1, n), rng.randint(1, n)) for _ in range(rng.randint(1, n + 2))]


class RankingsDifferential(unittest.TestCase):
    def _check_dag(self, solution, n, results, trailing=True):
        case = (n, results)
        checked = 0
        expected = oracle_players(n, results)
        if solution.determinable_players(n, list(results)) != expected:
            self.fail(f"determinable_players seed {SEED} {case!r}")
        checked += 1
        if solution.determinable_floyd_bitset(n, list(results)) != expected:
            self.fail(f"determinable_floyd_bitset seed {SEED} {case!r}")
        checked += 1
        beats, beaten_by = solution.closure(n, list(results))
        if (list(beats), list(beaten_by)) != oracle_closure(n, results):
            self.fail(f"closure seed {SEED} {case!r}")
        checked += 1
        if list(solution.determinable_ranks(n, list(results))) != oracle_ranks(n, results):
            self.fail(f"determinable_ranks seed {SEED} {case!r}")
        checked += 1
        got_full = solution.full_ranking(n, list(results))
        if got_full != oracle_full_ranking(n, results):
            self.fail(f"full_ranking seed {SEED} {case!r}")
        checked += 1
        if n <= 6:
            if got_full != oracle_unique_order(n, results):
                self.fail(f"full_ranking against every order seed {SEED} {case!r}")
            checked += 1
        if solution.has_contradiction(n, list(results)) is not False:
            self.fail(f"has_contradiction on a DAG seed {SEED} {case!r}")
        checked += 1
        if solution.solve(to_text(n, results, trailing)) != oracle_solve(n, results):
            self.fail(f"solve seed {SEED} {case!r}")
        checked += 1
        return checked

    def _check_cyclic(self, solution, n, results):
        case = (n, results)
        if solution.has_contradiction(n, list(results)) is not True:
            self.fail(f"has_contradiction seed {SEED} {case!r}")
        with self.assertRaises(solution.ContradictionError, msg=f"determinable_players seed {SEED} {case!r}"):
            solution.determinable_players(n, list(results))
        with self.assertRaises(solution.ContradictionError, msg=f"closure seed {SEED} {case!r}"):
            solution.closure(n, list(results))
        return 3

    def _check_incremental(self, solution, n, adds):
        inc = solution.IncrementalRanking(n)
        if inc.determinable() != oracle_players(n, []):
            self.fail(f"incremental empty seed {SEED} {(n, [])!r}")
        checked = 1
        edges = []
        for w, l in adds:
            if w == l or w in oracle_reach(n, edges)[l]:
                with self.assertRaises(
                    solution.ContradictionError,
                    msg=f"incremental add seed {SEED} {(n, edges, (w, l))!r}",
                ):
                    inc.add(w, l)
                return checked + 1
            edges.append((w, l))
            inc.add(w, l)
            if inc.determinable() != oracle_players(n, edges):
                self.fail(f"incremental seed {SEED} {(n, edges)!r}")
            checked += 1
        return checked

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        perm500 = list(range(1, 501))
        rng.shuffle(perm500)
        sparse500 = [(perm500[i], perm500[i + 1]) for i in range(499) if rng.random() < 0.97]
        for _ in range(1200):
            i = rng.randrange(500)
            j = rng.randrange(500)
            if i != j:
                sparse500.append((perm500[min(i, j)], perm500[max(i, j)]))
        perm40 = list(range(1, 41))
        rng.shuffle(perm40)
        dag_samples = [
            (1, []),
            (2, []),
            (2, [(2, 1)]),
            (3, []),
            (5, [(1, 2), (2, 3), (3, 4), (4, 5), (1, 3)]),
            (5, [(4, 3), (4, 2), (3, 2), (1, 2), (2, 5)]),
            (3, [(1, 2), (1, 2), (2, 3)]),
            (5, [(1, j) for j in range(2, 6)]),
            (5, [(j, 1) for j in range(2, 6)]),
            (4, [(1, 2), (1, 3), (2, 4), (3, 4)]),
            (6, [(1, 2), (2, 3), (4, 5), (5, 6)]),
            (8, [(i + 1, i) for i in range(1, 8)] + [(8, 7), (8, 7)]),
            (8, [(i, j) for i in range(1, 9) for j in range(i + 1, 9)]),
            (40, [(perm40[i], perm40[j]) for i in range(40) for j in range(i + 1, 40)]),
            (500, [(perm500[i], perm500[i + 1]) for i in range(499)]),
            (500, sparse500),
        ]
        for n, results in dag_samples:
            checked += self._check_dag(solution, n, results)

        cyclic_samples = [
            (3, [(1, 2), (2, 3), (3, 1)]),
            (2, [(1, 1)]),
            (2, [(2, 2)]),
            (2, [(1, 2), (2, 1)]),
            (5, [(1, 2), (2, 3), (3, 4), (4, 5), (5, 2)]),
            (6, [(1, 2), (2, 3), (4, 5), (5, 6), (6, 4)]),
        ]
        for n, results in cyclic_samples:
            checked += self._check_cyclic(solution, n, results)

        with self.assertRaises(ValueError, msg=f"out of range seed {SEED} {(2, [(1, 3)])!r}"):
            solution.determinable_players(2, [(1, 3)])
        with self.assertRaises(ValueError, msg=f"out of range seed {SEED} {(2, [(3, 1)])!r}"):
            solution.determinable_players(2, [(3, 1)])
        checked += 2

        checked += self._check_incremental(solution, 4, [(1, 2), (3, 4), (2, 3), (4, 1)])
        checked += self._check_incremental(solution, 3, [(1, 2), (1, 2), (2, 2)])
        checked += self._check_incremental(solution, 1, [(1, 1)])

        rounds = 0
        while checked < 500 or rounds < 250:
            rounds += 1
            n = rng.randint(1, 7)
            results = random_dag(rng, n)
            checked += self._check_dag(solution, n, results, trailing=rng.random() < 0.5)

            n = rng.randint(1, 6)
            results = random_digraph(rng, n)
            if oracle_has_cycle(n, results):
                checked += self._check_cyclic(solution, n, results)
            else:
                checked += self._check_dag(solution, n, results)

            n = rng.randint(1, 7)
            perm = list(range(1, n + 1))
            rng.shuffle(perm)
            adds = []
            for _ in range(rng.randint(1, n * (n - 1) // 2 + 2)):
                if n > 1 and rng.random() < 0.85:
                    i, j = sorted(rng.sample(range(n), 2))
                    adds.append((perm[i], perm[j]))
                else:
                    adds.append((rng.randint(1, n), rng.randint(1, n)))
            checked += self._check_incremental(solution, n, adds)


if __name__ == "__main__":
    unittest.main()
