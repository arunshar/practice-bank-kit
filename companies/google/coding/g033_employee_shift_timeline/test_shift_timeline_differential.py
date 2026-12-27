"""Rebuilds each timeline piece by scanning every shift at the piece start, and answers each query by a direct scan."""
from __future__ import annotations

import random
import unittest

SEED = 20261211
TOP = 10**9

# String order differs from numeric order here ("E10" < "E9", "10" < "9", "B" < "b").
STR_IDS = ["E1", "E2", "E9", "E10", "A", "B", "b", "10", "9"]
# Every one of these has a distinct int value, so int is a valid ID order for them.
NUM_IDS = ["0", "1", "2", "9", "10", "11", "25", "100"]
# Two employees may share a name, so "Al" appears twice.
NAMES = ["Al", "Bo", "Cy", "Di", "Al", "Ed"]


def len_key(employee_id):
    """A custom ID order: shorter IDs first, then string order. It never ties two IDs."""
    return (len(employee_id), employee_id)


def member_order(key):
    if key is None:
        return lambda member: member[0]
    return lambda member: key(member[0])


def oracle_at(shifts, t, key=None):
    """Everyone whose half-open shift [start, end) contains t, sorted by employee ID."""
    on = [(eid, name) for eid, name, start, end in shifts if start <= t < end]
    return tuple(sorted(on, key=member_order(key)))


def oracle_pieces(shifts, key=None):
    """Split at every start and end time and keep the pieces where someone is on duty."""
    times = sorted({t for _eid, _name, start, end in shifts for t in (start, end)})
    out = []
    for a, b in zip(times, times[1:]):
        members = oracle_at(shifts, a, key)
        if members:
            out.append((a, b, members))
    return out


def oracle_line(piece):
    a, b, members = piece
    roster = ",".join(f"{eid}:{name}" for eid, name in members)
    return f"{a} {b} {len(members)} {roster}"


def oracle_union(shifts):
    """Glue covered pieces whose ends touch, since a touch leaves no uncovered time."""
    spans = []
    for a, b, _members in oracle_pieces(shifts):
        if spans and spans[-1][1] == a:
            spans[-1] = (spans[-1][0], b)
        else:
            spans.append((a, b))
    return spans


def oracle_compress(pieces):
    """Glue neighboring pieces only when they touch and list exactly the same roster."""
    out = []
    for a, b, members in pieces:
        if out and out[-1][1] == a and out[-1][2] == members:
            out[-1] = (out[-1][0], b, members)
        else:
            out.append((a, b, members))
    return out


def oracle_max(shifts):
    """The busiest moment is at some shift start, so count heads at every start."""
    return max((len(oracle_at(shifts, start)) for _eid, _name, start, _end in shifts), default=0)


def rows(segments):
    return [(seg.start, seg.end, tuple(tuple(m) for m in seg.members)) for seg in segments]


def random_shifts(rng, ids, horizon):
    """Each employee gets non-overlapping shifts that may touch end to start."""
    shifts = []
    for eid in rng.sample(ids, rng.randint(0, min(6, len(ids)))):
        name = rng.choice(NAMES)
        t = rng.randint(0, horizon - 1)
        for _ in range(rng.randint(1, 3)):
            if t >= horizon:
                break
            end = rng.randint(t + 1, min(horizon, t + 6))
            if rng.random() < 0.15:
                name = rng.choice(NAMES)  # records for one ID may disagree on the name (A4)
            shifts.append((eid, name, t, end))
            t = end + rng.choice([0, 0, 1, 2])
    rng.shuffle(shifts)
    return shifts


def to_text(shifts, trailing_newline):
    lines = [str(len(shifts))] + [f"{eid} {name} {start} {end}" for eid, name, start, end in shifts]
    return "\n".join(lines) + ("\n" if trailing_newline else "")


EXAMPLE = [("E1", "Alice", 1, 5), ("E2", "Bob", 3, 7), ("E3", "Carol", 5, 8)]


class ShiftTimelineDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def feed(shifts):
            """Hand over a fresh copy, sometimes as a one-pass iterator (the API takes an Iterable)."""
            return iter(list(shifts)) if rng.random() < 0.2 else list(shifts)

        def check_all(shifts, key=None):
            nonlocal checked
            kw = {} if key is None else {"id_key": key}
            tag = f"seed {SEED} {shifts!r} key {getattr(key, '__name__', key)}"
            want = oracle_pieces(shifts, key)

            got = solution.coverage_timeline(feed(shifts), **kw)
            if rows(got) != want:
                self.fail(f"coverage_timeline {tag}: got {rows(got)!r} want {want!r}")
            if [seg.count for seg in got] != [len(m) for _a, _b, m in want]:
                self.fail(f"Segment.count {tag}")
            if solution.format_timeline(got) != [oracle_line(p) for p in want]:
                self.fail(f"format_timeline {tag}")
            heap = solution.coverage_timeline_heap(feed(shifts), **kw)
            if rows(heap) != want:
                self.fail(f"coverage_timeline_heap {tag}: got {rows(heap)!r} want {want!r}")
            checked += 4

            counts = [(a, b, len(m)) for a, b, m in want]
            if [tuple(x) for x in solution.count_timeline(feed(shifts))] != counts:
                self.fail(f"count_timeline {tag}")
            if solution.max_on_duty(feed(shifts)) != oracle_max(shifts):
                self.fail(f"max_on_duty {tag}")
            if [tuple(x) for x in solution.merged_coverage(feed(shifts))] != oracle_union(shifts):
                self.fail(f"merged_coverage {tag}")
            built = [solution.Segment(a, b, m) for a, b, m in want]
            if rows(solution.compress_timeline(built)) != oracle_compress(want):
                self.fail(f"compress_timeline {tag}")
            checked += 4

            index = solution.OnDutyIndex(feed(shifts), **kw)
            times = {t for _eid, _name, start, end in shifts for t in (start, end)}
            queries = {-1} | {q for t in times for q in (t - 1, t, t + 1)}
            for q in sorted(queries):
                if tuple(tuple(m) for m in index.at(q)) != oracle_at(shifts, q, key):
                    self.fail(f"OnDutyIndex.at({q}) {tag}")
                checked += 1

            if key is None:
                for trailing in (False, True):
                    text = to_text(shifts, trailing)
                    if [tuple(x) for x in solution.parse_input(text)] != list(shifts):
                        self.fail(f"parse_input seed {SEED} {text!r}")
                    if solution.solve(text) != "\n".join(oracle_line(p) for p in want):
                        self.fail(f"solve seed {SEED} {text!r}")
                    checked += 2

        # Hand-picked edge samples first.
        edges = [
            ([], None),
            ([("7", "Zed", 0, 1)], None),
            (EXAMPLE, None),
            ([("A", "a", 1, 2), ("B", "b", 5, 6)], None),  # a gap prints nothing
            ([("A", "a", 1, 3), ("A", "a", 3, 5)], None),  # same employee back to back (A2)
            ([("A", "a", 1, 3), ("A", "z", 3, 5)], None),  # name from the active record (A4)
            ([("C", "c", 2, 4), ("A", "a", 2, 4), ("B", "b", 2, 4)], None),  # full ties
            ([("A", "a", 0, 10), ("B", "b", 10, 20)], None),  # handoff at one instant
            ([("E2", "Al", 0, 3), ("E1", "Al", 1, 4)], None),  # shared name, distinct IDs
            ([("10", "ten", 0, 2), ("9", "nine", 0, 2)], None),  # "10" sorts before "9"
            ([("10", "ten", 0, 2), ("9", "nine", 0, 2)], int),
            ([("100", "h", 0, 4), ("9", "n", 2, 6), ("10", "t", 2, 3)], len_key),
            ([("X", "x", 0, TOP), ("Y", "y", TOP - 1, TOP)], None),  # maximum times
            ([("X", "x", 0, TOP)], None),
            ([(f"E{k}", f"N{k}", k, 10 - k) for k in range(5)], None),  # nested shifts
            ([("A", "a", 0, 2), ("B", "b", 2, 4), ("A", "a", 4, 6), ("B", "b", 7, 8)], None),
        ]
        for shifts, key in edges:
            check_all(shifts, key)

        for text in ("", "\n", "   ", "0", "0\n"):  # no records prints nothing (A5)
            if list(solution.parse_input(text)) != [] or solution.solve(text) != "":
                self.fail(f"empty text seed {SEED} {text!r}")
            checked += 1

        ids = ["E10", "E9", "E1", "b", "B", "A", "10", "9"]
        if sorted(ids, key=solution.default_id_key) != sorted(ids):
            self.fail(f"default_id_key seed {SEED} {ids!r}")
        checked += 1

        roster_a = (("A", "a"),)
        roster_b = (("B", "b"),)
        roster_a2 = (("A", "z"),)
        compress_edges = [
            [],
            [(1, 2, roster_a), (3, 4, roster_a)],  # same roster but a gap: stays split
            [(1, 2, roster_a), (2, 3, roster_a), (3, 4, roster_a)],
            [(1, 2, roster_a), (2, 3, roster_b), (3, 4, roster_a)],
            [(1, 3, roster_a), (3, 5, roster_a2)],  # same ID, different name: stays split
        ]
        for pieces in compress_edges:
            built = [solution.Segment(a, b, m) for a, b, m in pieces]
            if rows(solution.compress_timeline(built)) != oracle_compress(pieces):
                self.fail(f"compress_timeline seed {SEED} {pieces!r}")
            checked += 1

        # A record with start >= end raises an error (A6), and test_solution.py pins it to ValueError.
        bad_inputs = [
            [("A", "a", 3, 3)],
            [("A", "a", 5, 2)],
            [("A", "a", 1, 2), ("B", "b", 4, 4)],
            [("X", "x", TOP, TOP)],
        ]
        for bad in bad_inputs:
            calls = [
                ("coverage_timeline", lambda: solution.coverage_timeline(list(bad))),
                ("coverage_timeline_heap", lambda: solution.coverage_timeline_heap(list(bad))),
                ("count_timeline", lambda: solution.count_timeline(list(bad))),
                ("max_on_duty", lambda: solution.max_on_duty(list(bad))),
                ("merged_coverage", lambda: solution.merged_coverage(list(bad))),
                ("OnDutyIndex", lambda: solution.OnDutyIndex(list(bad))),
                ("solve", lambda: solution.solve(to_text(bad, True))),
            ]
            for name, call in calls:
                with self.assertRaises(ValueError, msg=f"{name} seed {SEED} {bad!r}"):
                    call()
                checked += 1

        # Random small inputs.
        cases = 0
        while checked < 500 or cases < 1000:
            numeric = rng.random() < 0.35
            horizon = rng.randint(1, 14)
            shifts = random_shifts(rng, NUM_IDS if numeric else STR_IDS, horizon)
            if rng.random() < 0.2:  # slide the whole case up against the 10^9 ceiling
                shifts = [(e, n, s + TOP - horizon, t + TOP - horizon) for e, n, s, t in shifts]
            if numeric:
                key = rng.choice([None, int, len_key])
            else:
                key = rng.choice([None, None, len_key])
            check_all(shifts, key)
            cases += 1


if __name__ == "__main__":
    unittest.main()
