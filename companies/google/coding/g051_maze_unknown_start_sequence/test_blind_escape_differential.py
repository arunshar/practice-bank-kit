"""Try every short command string and simulate each walker cell by cell, for small blind mazes."""
from __future__ import annotations

import random
import unittest

SEED = 20261211
CAP = 9
ORDER = "UDLR"
DIRS = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}

EXAMPLE = [
    "##########",
    "#..#..E..#",
    "#..#.....#",
    "#..##..#.#",
    "#......#.#",
    "##########",
]


def step(grid, cell, ch):
    """Move one cell. A wall or the maze edge leaves the walker where it was."""
    r, c = cell
    dr, dc = DIRS[ch]
    nr, nc = r + dr, c + dc
    if 0 <= nr < len(grid) and 0 <= nc < len(grid[0]) and grid[nr][nc] != "#":
        return (nr, nc)
    return cell


def cells_of(grid, chars):
    return [(r, c) for r, row in enumerate(grid) for c, ch in enumerate(row) if ch in chars]


def oracle_simulate(grid, start, seq):
    cell = start
    if grid[cell[0]][cell[1]] == "E":
        return True
    for ch in seq:
        cell = step(grid, cell, ch)
        if grid[cell[0]][cell[1]] == "E":
            return True
    return False


def oracle_valid(grid, seq):
    return all(oracle_simulate(grid, s, seq) for s in cells_of(grid, "."))


def reach(grid, start):
    """Every cell one walker can visit, found by applying all moves until no new cell appears."""
    seen = {start}
    grew = True
    while grew:
        grew = False
        for cell in list(seen):
            for ch in ORDER:
                nxt = step(grid, cell, ch)
                if nxt not in seen:
                    seen.add(nxt)
                    grew = True
    return frozenset(seen)


def oracle_escapable(grid):
    return all(any(grid[r][c] == "E" for r, c in reach(grid, s)) for s in cells_of(grid, "."))


def run_walkers(grid, starts, seq, absorb):
    """Positions after `seq`. With `absorb`, a walker that touches an exit becomes None."""
    state = tuple(None if absorb and grid[s[0]][s[1]] == "E" else s for s in starts)
    for ch in seq:
        state = advance(grid, state, ch, absorb)
    return state


def advance(grid, state, ch, absorb):
    out = []
    for w in state:
        if w is None:
            out.append(None)
            continue
        n = step(grid, w, ch)
        out.append(None if absorb and grid[n[0]][n[1]] == "E" else n)
    return tuple(out)


def live_count(state):
    return len({w for w in state if w is not None})


def enumerate_shortest(grid, starts, k, absorb, cap=CAP):
    """Try every command string of length 0, 1, ..., cap and return the first whose final
    walker positions hold at most k distinct live cells.

    A string whose walker states repeat can be cut shorter, so the search skips such strings.
    That keeps every shortest string. Returns None when no string up to `cap` works.
    """
    init = run_walkers(grid, starts, "", absorb)
    # One lookup table per command gives the same result as advance() for each walker, only faster.
    table = {}
    for ch in ORDER:
        row = {None: None}
        for cell in set(w for w in init if w is not None) | set(cells_of(grid, ".E")):
            row[cell] = advance(grid, (cell,), ch, absorb)[0]
        table[ch] = row

    def search(state, depth, path):
        if depth == 0:
            return "" if live_count(state) <= k else None
        for ch in ORDER:
            row = table[ch]
            nxt = tuple(row[w] for w in state)
            if nxt in path:
                continue
            path.add(nxt)
            sub = search(nxt, depth - 1, path)
            path.discard(nxt)
            if sub is not None:
                return ch + sub
        return None

    for length in range(cap + 1):
        found = search(init, length, {init})
        if found is not None:
            return found
    return None


def oracle_shortest(grid, starts, k, absorb):
    """Verdict on the shortest string that leaves at most k distinct live walker cells.

    ("none", None): more than k start components can never reach an exit, so no string exists.
    ("len", L): the shortest string has length L <= CAP.
    ("long", None): every walker can reach an exit, so a string exists, but none fits in CAP.
    ("open", None): no string fits in CAP and this oracle cannot decide whether one exists.
    """
    stuck = set()
    escapes = True
    for s in starts:
        if absorb and grid[s[0]][s[1]] == "E":
            continue
        comp = reach(grid, s)
        if not (absorb and any(grid[r][c] == "E" for r, c in comp)):
            stuck.add(comp)
            escapes = False
    if len(stuck) > k:
        return ("none", None)
    found = enumerate_shortest(grid, starts, k, absorb)
    if found is not None:
        return ("len", len(found))
    if absorb and escapes:
        return ("long", None)
    return ("open", None)


def random_grid(rng):
    while True:
        h, w = rng.randint(1, 5), rng.randint(1, 5)
        if h * w <= 16:
            break
    wall_p = rng.choice([0.0, 0.15, 0.3, 0.45])
    cells = [["#" if rng.random() < wall_p else "." for _ in range(w)] for _ in range(h)]
    exits = rng.choice([0, 1, 1, 1, 1, 1, 2, 2])
    every = [(r, c) for r in range(h) for c in range(w)]
    for r, c in rng.sample(every, min(exits, len(every))):
        cells[r][c] = "E"
    return ["".join(row) for row in cells]


def random_seq(rng, longest=8):
    return "".join(rng.choice(ORDER) for _ in range(rng.randint(0, longest)))


def as_text(grid):
    return f"{len(grid)} {len(grid[0])}\n" + "\n".join(grid) + "\n"


class BlindEscapeDifferential(unittest.TestCase):
    def setUp(self):
        self.undecided = 0

    def verdict_check(self, got, verdict, verify, label, inp):
        """Compare one solution answer with an oracle verdict. Returns 1 when decided, else 0."""
        status, length = verdict
        if status == "none":
            ok = got is None
        elif got is None:
            if status == "open":
                self.undecided += 1
                return 0
            ok = False
        else:
            ok = isinstance(got, str) and set(got) <= set(ORDER) and verify(got)
            if ok:
                ok = len(got) == length if status == "len" else len(got) > CAP
        if not ok:
            self.fail(f"{label} seed {SEED} {inp!r}: got {got!r}, oracle {verdict}")
        return 1

    def check_grid(self, solution, grid, rng):
        checked = 0
        floors = cells_of(grid, ".")
        exits = cells_of(grid, "E")
        walkable = floors + exits
        walls = cells_of(grid, "#")

        # The base problem is checked through the function and through the text wrapper.
        verdict = oracle_shortest(grid, floors, 0, True)
        valid = lambda s: oracle_valid(grid, s)  # noqa: E731
        got = solution.shortest_escape_sequence(grid)
        checked += self.verdict_check(got, verdict, valid, "shortest_escape_sequence", grid)
        text = as_text(grid)
        out = solution.solve(text)
        checked += self.verdict_check(None if out == "-1" else out, verdict, valid, "solve", text)
        if list(solution.parse_maze(text)) != grid:
            self.fail(f"parse_maze seed {SEED} {text!r}")
        checked += 1

        if solution.is_escapable(grid) != oracle_escapable(grid):
            self.fail(f"is_escapable seed {SEED} {grid!r}")
        checked += 1

        # The greedy follow-up returns None exactly when no string exists, else a valid string that is never shorter.
        greedy = solution.greedy_escape_sequence(grid)
        if verdict[0] == "none":
            ok = greedy is None
        else:
            ok = isinstance(greedy, str) and set(greedy) <= set(ORDER) and oracle_valid(grid, greedy)
            ok = ok and len(greedy) >= (verdict[1] if verdict[0] == "len" else CAP + 1)
        if not ok:
            self.fail(f"greedy_escape_sequence seed {SEED} {grid!r}: got {greedy!r}, oracle {verdict}")
        checked += 1

        # In the synchronizing variant, E is plain floor and nothing escapes.
        floor_grid = [row.replace("E", ".") for row in grid]
        sync_verdict = oracle_shortest(floor_grid, walkable, 1, False)
        merges = lambda s: live_count(run_walkers(floor_grid, walkable, s, False)) <= 1  # noqa: E731
        got = solution.shortest_synchronizing_sequence(grid)
        checked += self.verdict_check(got, sync_verdict, merges, "shortest_synchronizing_sequence", grid)

        # Random command strings check single walkers and whole-maze validity.
        for _ in range(2):
            seq = random_seq(rng)
            if walkable:
                start = rng.choice(walkable)
                if solution.simulate(grid, start, seq) != oracle_simulate(grid, start, seq):
                    self.fail(f"simulate seed {SEED} {(grid, start, seq)!r}")
                checked += 1
            if solution.is_valid_sequence(grid, seq) != oracle_valid(grid, seq):
                self.fail(f"is_valid_sequence seed {SEED} {(grid, seq)!r}")
            checked += 1

        # BeliefMaze gives each floor cell its own bit, gives exits no bit, and rejects walls.
        bm = solution.BeliefMaze(grid)
        single = {cell: bm.mask_of([cell]) for cell in floors}
        union = 0
        ok = bm.mask_of(exits) == 0
        for m in single.values():
            ok = ok and m > 0 and m & (m - 1) == 0 and not union & m
            union |= m
        ok = ok and union == bm.full_mask == bm.mask_of(floors)
        if not ok:
            self.fail(f"BeliefMaze masks seed {SEED} {grid!r}")
        checked += 1
        if walls and rng.random() < 0.3:
            with self.assertRaises(ValueError, msg=f"mask_of wall seed {SEED} {grid!r}"):
                bm.mask_of([rng.choice(walls)])
            checked += 1

        def mask(cells):
            m = 0
            for cell in cells:
                m |= single.get(cell, 0)
            return m

        subset = [cell for cell in floors if rng.random() < 0.5]
        for d, ch in enumerate(ORDER):
            image = {step(grid, cell, ch) for cell in subset}
            want = mask(cell for cell in image if grid[cell[0]][cell[1]] != "E")
            if bm.apply(mask(subset), d) != want:
                self.fail(f"BeliefMaze.apply seed {SEED} {(grid, subset, ch)!r}")
            checked += 1

        for k in (0, 1):
            starts = [cell for cell in floors if rng.random() < 0.6]
            got = bm.bfs(mask(starts), k)
            reached = lambda s, st=starts, kk=k: live_count(run_walkers(grid, st, s, True)) <= kk  # noqa: E731
            checked += self.verdict_check(
                got, oracle_shortest(grid, starts, k, True), reached, "BeliefMaze.bfs", (grid, starts, k)
            )

        # The known-subset variant allows exits and repeated cells among the starts.
        if walkable:
            starts = [rng.choice(walkable) for _ in range(rng.randint(0, 4))]
            got = solution.shortest_escape_sequence(grid, starts=starts)
            rescued = lambda s, st=starts: all(oracle_simulate(grid, c, s) for c in st)  # noqa: E731
            checked += self.verdict_check(
                got, oracle_shortest(grid, starts, 0, True), rescued, "starts variant", (grid, starts)
            )
        if walls and rng.random() < 0.3:
            with self.assertRaises(ValueError, msg=f"starts on a wall seed {SEED} {grid!r}"):
                solution.shortest_escape_sequence(grid, starts=[rng.choice(walls)])
            checked += 1

        # A text whose rows do not match the stated size is rejected.
        if len(grid) >= 2:
            with self.assertRaises(ValueError, msg=f"missing row seed {SEED} {grid!r}"):
                solution.parse_maze(f"{len(grid)} {len(grid[0])}\n" + "\n".join(grid[:-1]))
            checked += 1
        if len(grid[0]) >= 2:
            short = list(grid)
            short[-1] = short[-1][:-1]
            with self.assertRaises(ValueError, msg=f"short row seed {SEED} {grid!r}"):
                solution.parse_maze(f"{len(grid)} {len(grid[0])}\n" + "\n".join(short))
            checked += 1
        return checked

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        # The worked example from question.md: shortest length 13.
        got = solution.shortest_escape_sequence(EXAMPLE)
        if not (isinstance(got, str) and len(got) == 13 and oracle_valid(EXAMPLE, got)):
            self.fail(f"example seed {SEED} {EXAMPLE!r}: got {got!r}")
        out = solution.solve(as_text(EXAMPLE))
        if not (len(out) == 13 and oracle_valid(EXAMPLE, out)):
            self.fail(f"example solve seed {SEED} {EXAMPLE!r}: got {out!r}")
        checked += 2
        for text, want in (("1 5\n....E\n", "RRRR"), ("1 3\n.#E\n", "-1"), ("1 1\nE\n", "")):
            if solution.solve(text) != want:
                self.fail(f"question example seed {SEED} {text!r}")
            checked += 1
        if solution.shortest_synchronizing_sequence(["..."]) != "LL":
            self.fail(f"sync example seed {SEED} {['...']!r}")
        checked += 1

        samples = [
            ["E"],
            ["."],
            ["#"],
            [".E"],
            ["E."],
            ["E", "."],
            ["....E"],
            [".#E"],
            [".E."],
            ["E...E"],
            ["E.E"],
            ["..", ".."],
            ["#.", ".E"],
            ["E#", "#."],
            ["...", ".#.", "..E"],
            [".#.", "#E#", ".#."],
            ["E....", ".....", ".....", "....."],
            [".........E"],
            ["."] * 9 + ["E"],
            ["#" * 10] * 9 + ["#" * 9 + "E"],
            ["." + "#" * 9] * 9 + ["E" + "#" * 9],
        ]
        for grid in samples:
            checked += self.check_grid(solution, grid, rng)

        grids = 0
        while checked < 500 or grids < 200:
            checked += self.check_grid(solution, random_grid(rng), rng)
            grids += 1
        self.assertGreaterEqual(checked, 500)


if __name__ == "__main__":
    unittest.main()
