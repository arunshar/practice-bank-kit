"""Cut the number line at every endpoint and call two intervals in conflict when they cover a common piece."""
from __future__ import annotations

import random
import unittest

SEED = 20261211
BIG = 10**9


def _rank(intervals):
    """Number every distinct endpoint by its position in sorted order."""
    coords = sorted({v for iv in intervals for v in iv})
    return {v: i for i, v in enumerate(coords)}


def _half_open_pieces(iv, rank):
    """Piece i is the stretch from endpoint i up to endpoint i + 1. A start at or after the end covers none."""
    return set(range(rank[iv[0]], rank[iv[1]]))


def _closed_cells(iv, rank):
    """Endpoint i is cell 2i, and the open gap after it is cell 2i + 1."""
    return set(range(2 * rank[iv[0]], 2 * rank[iv[1]] + 1))


def oracle_overlaps(x, y):
    rank = _rank([x, y])
    return bool(_half_open_pieces(x, rank) & _half_open_pieces(y, rank))


def oracle_closed_overlaps(x, y):
    rank = _rank([x, y])
    return bool(_closed_cells(x, rank) & _closed_cells(y, rank))


def oracle_conflicts(target, intervals):
    return [iv for iv in intervals if oracle_overlaps(target, iv)]


def oracle_first(target, intervals):
    hits = oracle_conflicts(target, intervals)
    return hits[0] if hits else None


def oracle_closed_any(target, intervals):
    return any(oracle_closed_overlaps(target, iv) for iv in intervals)


class CalendarModel:
    """A plain list of accepted bookings, checked one by one for a shared piece."""

    def __init__(self):
        self.stored = []

    def book(self, start, end):
        if any(oracle_overlaps((start, end), iv) for iv in self.stored):
            return False
        self.stored.append((start, end))
        return True

    def bookings(self):
        return sorted(self.stored)


def format_input(target, intervals):
    lines = [f"{target[0]} {target[1]}", str(len(intervals))]
    lines += [f"{a} {b}" for a, b in intervals]
    return "\n".join(lines) + "\n"


def valid_interval(rng, lo, hi):
    """An interval with start < end inside [lo, hi], sometimes very wide."""
    if rng.random() < 0.1:
        return (rng.choice([0, lo]), rng.choice([hi, BIG]))
    a = rng.randint(lo, hi - 1)
    return (a, min(hi, a + rng.randint(1, 6)))


def degenerate_interval(rng, lo, hi):
    """An empty interval [a, a) or a reversed one, which the contract says holds no point."""
    a = rng.randint(lo, hi)
    return (a, rng.randint(lo, a))


class IntervalConflictDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def expect(got, want, label, inp):
            nonlocal checked
            if got != want:
                self.fail(f"{label} seed {SEED} {inp!r}: got {got!r}, want {want!r}")
            checked += 1

        def check_scan(target, intervals, as_iterator=False):
            """Check overlaps, has_conflict, first_conflict and all_conflicts on one input."""
            nonlocal checked
            inp = (target, intervals)
            snapshot = list(intervals)
            for iv in intervals:
                want = oracle_overlaps(target, iv)
                expect(solution.overlaps(target, iv), want, "overlaps", (target, iv))
                expect(solution.overlaps(iv, target), want, "overlaps swapped", (iv, target))
            src = (lambda: iter(list(intervals))) if as_iterator else (lambda: intervals)
            got = solution.has_conflict(target, src())
            if type(got) is not bool:
                self.fail(f"has_conflict type seed {SEED} {inp!r}: got {got!r}, want a bool")
            expect(got, bool(oracle_conflicts(target, intervals)), "has_conflict", inp)
            expect(solution.first_conflict(target, src()), oracle_first(target, intervals),
                   "first_conflict", inp)
            expect(solution.all_conflicts(target, src()), oracle_conflicts(target, intervals),
                   "all_conflicts", inp)
            if intervals != snapshot:
                self.fail(f"input changed seed {SEED} {inp!r}: was {snapshot!r}")

        def check_index(intervals, targets, as_iterator=False):
            snapshot = list(intervals)
            idx = solution.ConflictIndex(iter(list(intervals)) if as_iterator else intervals)
            for t in targets:
                expect(idx.query(t), bool(oracle_conflicts(t, intervals)), "ConflictIndex.query",
                       (intervals, t))
            if intervals != snapshot:
                self.fail(f"index input changed seed {SEED} {intervals!r}: was {snapshot!r}")

        def check_closed(target, intervals):
            expect(solution.has_conflict_closed(target, intervals), oracle_closed_any(target, intervals),
                   "has_conflict_closed", (target, intervals))

        def check_calendar(requests):
            cal = solution.Calendar()
            model = CalendarModel()
            for i, (a, b) in enumerate(requests):
                expect(cal.book(a, b), model.book(a, b), "Calendar.book", requests[:i + 1])
            expect(cal.bookings(), model.bookings(), "Calendar.bookings", requests)

        def check_solve(target, intervals):
            text = format_input(target, intervals)
            want = "true" if oracle_conflicts(target, intervals) else "false"
            expect(solution.solve(text), want, "solve", text)

        def check_truncated(text):
            nonlocal checked
            try:
                got = solution.solve(text)
            except ValueError:
                checked += 1
                return
            except Exception as exc:
                self.fail(f"truncated solve seed {SEED} {text!r}: raised {type(exc).__name__}: {exc}, "
                          "want ValueError")
            self.fail(f"truncated solve seed {SEED} {text!r}: returned {got!r}, want ValueError")

        # Hand-picked edge samples.
        scan_samples = [
            ((3, 5), [(1, 3), (5, 7), (8, 10)]),
            ((3, 6), [(1, 4), (6, 8), (9, 10)]),
            ((4, 8), [(1, 4), (8, 12)]),
            ((0, 10), []),
            ((2, 3), [(0, 5)]),
            ((0, 5), [(2, 3)]),
            ((5, 6), [(0, 5)]),
            ((0, 1), [(1, 5)]),
            ((1, 2), [(1, 2)]),
            ((1, 4), [(1, 4), (1, 4), (0, 1), (0, 1)]),
            ((3, 7), [(1, 4), (6, 8), (2, 3), (9, 10)]),
            ((8, 10), [(1, 5), (2, 6), (4, 9)]),
            ((9, 10), [(1, 5), (2, 6), (4, 9)]),
            ((50, 60), [(0, 100), (10, 20), (30, 40)]),
            ((100, 200), [(0, 100), (10, 20), (30, 40)]),
            ((BIG - 1, BIG), [(0, BIG)]),
            ((0, BIG - 1), [(BIG - 1, BIG)]),
            ((0, BIG), [(0, BIG)]),
            ((0, BIG), [(BIG - 1, BIG), (0, 1)]),
            ((BIG - 1, BIG), [(i, i + 1) for i in range(0, 40, 2)]),
            ((5, 5), [(3, 7)]),
            ((7, 3), [(3, 7), (0, 10)]),
            ((3, 7), [(5, 5), (6, 4), (7, 9)]),
            ((3, 7), [(5, 5), (4, 6)]),
        ]
        for target, intervals in scan_samples:
            check_scan(target, intervals)
            check_scan(target, intervals, as_iterator=True)

        index_samples = [
            ([], [(0, 10), (5, 5)]),
            ([(1, 3), (3, 5)], [(2, 4), (5, 7), (0, 1), (4, 6), (3, 3), (0, 3), (5, 5)]),
            ([(0, 100), (10, 20), (30, 40)], [(50, 60), (100, 200), (99, 100), (40, 50)]),
            ([(3, 7)], [(5, 5), (7, 3), (6, 7), (7, 8)]),
            ([(5, 5), (8, 2)], [(3, 7), (0, 10)]),
            ([(0, BIG), (BIG - 1, BIG)], [(BIG - 1, BIG), (0, 1)]),
            ([(i, i + 1) for i in range(0, 40, 2)] + [(0, BIG)], [(BIG - 1, BIG), (41, 42)]),
            ([(i, i + 1) for i in range(0, 40, 2)], [(BIG - 1, BIG), (41, 42), (1, 2), (39, 41)]),
            ([(4, 6), (4, 6), (1, 9), (2, 3)], [(9, 10), (0, 1), (8, 9), (6, 8)]),
        ]
        for intervals, targets in index_samples:
            check_index(intervals, targets)
            check_index(intervals, targets, as_iterator=True)

        closed_samples = [
            ((3, 5), [(1, 3)]),
            ((4, 5), [(1, 3)]),
            ((0, 1), []),
            ((1, 3), [(3, 5), (6, 8)]),
            ((5, 6), [(0, 4), (7, 9)]),
            ((BIG - 1, BIG), [(0, BIG - 1)]),
            ((0, BIG - 2), [(BIG - 1, BIG)]),
            ((2, 4), [(2, 4), (2, 4)]),
        ]
        for target, intervals in closed_samples:
            check_closed(target, intervals)

        calendar_samples = [
            [],
            [(10, 20), (15, 25), (20, 30), (5, 10), (5, 6), (29, 31)],
            [(0, BIG), (BIG - 1, BIG), (0, 1), (5, 6)],
            [(BIG - 1, BIG), (0, BIG - 1), (0, BIG)],
            [(3, 5), (3, 5), (1, 3), (5, 7), (2, 6)],
        ]
        for requests in calendar_samples:
            check_calendar(requests)

        solve_samples = [
            ((3, 5), [(1, 3), (5, 7), (8, 10)]),
            ((3, 6), [(1, 4), (6, 8), (9, 10)]),
            ((4, 8), [(1, 4), (8, 12)]),
            ((0, 1), []),
            ((BIG - 1, BIG), [(0, BIG)]),
            ((0, BIG - 1), [(BIG - 1, BIG)]),
        ]
        for target, intervals in solve_samples:
            check_solve(target, intervals)
        check_truncated("3 5\n2\n1 3\n")
        check_truncated("3 5\n1\n")
        check_truncated("3 5\n1\n4\n")

        # Seeded random small inputs, near zero or near the largest allowed value.
        rounds = 0
        while rounds < 400 or checked < 500:
            rounds += 1
            lo, hi = rng.choice([(0, 24), (BIG - 24, BIG)])
            valid = [valid_interval(rng, lo, hi) for _ in range(rng.randint(0, 7))]
            if valid and rng.random() < 0.3:
                valid.insert(rng.randrange(len(valid) + 1), rng.choice(valid))
            target = valid_interval(rng, lo, hi)

            messy = list(valid)
            for _ in range(rng.randint(0, 2)):
                messy.insert(rng.randrange(len(messy) + 1), degenerate_interval(rng, lo, hi))
            scan_target = degenerate_interval(rng, lo, hi) if rng.random() < 0.1 else target
            check_scan(scan_target, messy, as_iterator=rng.random() < 0.3)

            queries = [target] + [valid_interval(rng, lo, hi) for _ in range(3)]
            if rng.random() < 0.3:
                queries.append(degenerate_interval(rng, lo, hi))
            check_index(messy, queries, as_iterator=rng.random() < 0.3)

            check_closed(target, valid)
            check_solve(target, valid)
            if valid and rng.random() < 0.25:
                tokens = format_input(target, valid).split()
                drop = rng.randint(1, 2 * len(valid))
                check_truncated(" ".join(tokens[:len(tokens) - drop]))

            if rng.random() < 0.5:
                check_calendar([valid_interval(rng, lo, hi) for _ in range(rng.randint(1, 8))])

        self.assertGreaterEqual(checked, 500)


if __name__ == "__main__":
    unittest.main()
