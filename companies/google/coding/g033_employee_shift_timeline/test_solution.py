import random
import unittest

from solution import (
    OnDutyIndex,
    Segment,
    compress_timeline,
    count_timeline,
    coverage_timeline,
    coverage_timeline_heap,
    format_timeline,
    max_on_duty,
    merged_coverage,
    parse_input,
    solve,
)


def brute_timeline(shifts):
    """O(m^2) reference: test every gap between neighboring boundary times."""
    times = sorted({t for _i, _n, s, e in shifts for t in (s, e)})
    out = []
    for a, b in zip(times, times[1:]):
        members = sorted(
            {(eid, name) for eid, name, s, e in shifts if s <= a and b <= e}
        )
        if members:
            out.append(Segment(a, b, tuple(members)))
    return out


def brute_union(shifts):
    covered = sorted({t for _i, _n, s, e in shifts for t in range(s, e)})
    out = []
    for t in covered:
        if out and out[-1][1] == t:
            out[-1][1] = t + 1
        else:
            out.append([t, t + 1])
    return [tuple(x) for x in out]


def random_shifts(rng, n_emp, per_emp, horizon):
    """Each employee gets non-overlapping shifts, as the problem guarantees."""
    shifts = []
    for k in range(n_emp):
        eid, name = f"E{k}", f"N{k}"
        cuts = sorted(rng.sample(range(horizon + 1), min(2 * per_emp, horizon + 1)))
        for j in range(0, len(cuts) - 1, 2):
            if rng.random() < 0.8:
                shifts.append((eid, name, cuts[j], cuts[j + 1]))
    rng.shuffle(shifts)
    return shifts


EXAMPLE = [("E1", "Alice", 1, 5), ("E2", "Bob", 3, 7), ("E3", "Carol", 5, 8)]
EXAMPLE_OUT = [
    "1 3 1 E1:Alice",
    "3 5 2 E1:Alice,E2:Bob",
    "5 7 2 E2:Bob,E3:Carol",
    "7 8 1 E3:Carol",
]


class TestBase(unittest.TestCase):
    def test_reported_example(self):
        self.assertEqual(format_timeline(coverage_timeline(EXAMPLE)), EXAMPLE_OUT)
        self.assertEqual(format_timeline(coverage_timeline_heap(EXAMPLE)), EXAMPLE_OUT)

    def test_text_io(self):
        text = "3\nE1 Alice 1 5\nE2 Bob 3 7\nE3 Carol 5 8\n"
        self.assertEqual(parse_input(text), EXAMPLE)
        self.assertEqual(solve(text), "\n".join(EXAMPLE_OUT))

    def test_empty(self):
        self.assertEqual(coverage_timeline([]), [])
        self.assertEqual(coverage_timeline_heap([]), [])
        self.assertEqual(solve(""), "")
        self.assertEqual(merged_coverage([]), [])
        self.assertEqual(max_on_duty([]), 0)

    def test_single(self):
        out = format_timeline(coverage_timeline([("7", "Zed", 0, 1)]))
        self.assertEqual(out, ["0 1 1 7:Zed"])

    def test_gap_prints_nothing(self):
        shifts = [("A", "a", 1, 2), ("B", "b", 5, 6)]
        self.assertEqual(format_timeline(coverage_timeline(shifts)), ["1 2 1 A:a", "5 6 1 B:b"])

    def test_touching_handoff_same_employee(self):
        # One employee ends at 3 and starts again at 3: still on duty, listed once.
        shifts = [("A", "a", 1, 3), ("A", "a", 3, 5)]
        self.assertEqual(format_timeline(coverage_timeline(shifts)), ["1 3 1 A:a", "3 5 1 A:a"])
        self.assertEqual(format_timeline(coverage_timeline_heap(shifts)), ["1 3 1 A:a", "3 5 1 A:a"])

    def test_ties_same_start_and_end(self):
        shifts = [("C", "c", 2, 4), ("A", "a", 2, 4), ("B", "b", 2, 4)]
        self.assertEqual(format_timeline(coverage_timeline(shifts)), ["2 4 3 A:a,B:b,C:c"])

    def test_large_values(self):
        shifts = [("X", "x", 0, 10**9), ("Y", "y", 10**9 - 1, 10**9)]
        self.assertEqual(
            format_timeline(coverage_timeline(shifts)),
            [f"0 {10**9 - 1} 1 X:x", f"{10**9 - 1} {10**9} 2 X:x,Y:y"],
        )

    def test_numeric_id_key(self):
        shifts = [("10", "ten", 0, 2), ("9", "nine", 0, 2)]
        self.assertEqual(format_timeline(coverage_timeline(shifts)), ["0 2 2 10:ten,9:nine"])
        self.assertEqual(
            format_timeline(coverage_timeline(shifts, id_key=int)), ["0 2 2 9:nine,10:ten"]
        )

    def test_rejects_bad_interval(self):
        with self.assertRaises(ValueError):
            coverage_timeline([("A", "a", 3, 3)])


class TestVariants(unittest.TestCase):
    def test_merged_coverage(self):
        self.assertEqual(merged_coverage(EXAMPLE), [(1, 8)])
        self.assertEqual(merged_coverage([("A", "a", 1, 3), ("B", "b", 3, 4), ("C", "c", 6, 7)]),
                         [(1, 4), (6, 7)])

    def test_compress(self):
        shifts = [("A", "a", 1, 3), ("A", "a", 3, 5), ("B", "b", 5, 6)]
        out = format_timeline(compress_timeline(coverage_timeline(shifts)))
        self.assertEqual(out, ["1 5 1 A:a", "5 6 1 B:b"])

    def test_count_timeline(self):
        self.assertEqual(count_timeline(EXAMPLE), [(1, 3, 1), (3, 5, 2), (5, 7, 2), (7, 8, 1)])
        self.assertEqual(max_on_duty(EXAMPLE), 2)

    def test_point_queries(self):
        idx = OnDutyIndex(EXAMPLE)
        self.assertEqual(idx.at(0), ())
        self.assertEqual(idx.at(1), (("E1", "Alice"),))
        self.assertEqual(idx.at(5), (("E2", "Bob"), ("E3", "Carol")))
        self.assertEqual(idx.at(8), ())


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(33)
        for _ in range(400):
            shifts = random_shifts(rng, rng.randint(0, 7), rng.randint(1, 4), rng.randint(1, 25))
            expected = brute_timeline(shifts)
            self.assertEqual(coverage_timeline(shifts), expected)
            self.assertEqual(coverage_timeline_heap(shifts), expected)
            self.assertEqual(
                count_timeline(shifts), [(s.start, s.end, s.count) for s in expected]
            )
            self.assertEqual(merged_coverage(shifts), brute_union(shifts))
            idx = OnDutyIndex(shifts)
            for t in range(-1, 27):
                want = tuple(sorted({(i, n) for i, n, s, e in shifts if s <= t < e}))
                self.assertEqual(idx.at(t), want)

    def test_larger_input_runs_fast(self):
        rng = random.Random(7)
        shifts = random_shifts(rng, 300, 20, 100000)
        a = coverage_timeline(shifts)
        b = coverage_timeline_heap(shifts)
        self.assertEqual(a, b)
        self.assertEqual([(s.start, s.end, s.count) for s in a], count_timeline(shifts))


class TestAdversarial(unittest.TestCase):
    def test_nested_shifts_quadratic_output(self):
        m = 60
        shifts = [(f"E{k:03d}", f"N{k}", k, 2 * m - k) for k in range(m)]
        got = coverage_timeline(shifts)
        self.assertEqual(got, brute_timeline(shifts))
        self.assertEqual(coverage_timeline_heap(shifts), got)
        self.assertEqual(len(got), 2 * m - 1)
        self.assertEqual(max(seg.count for seg in got), m)

    def test_mass_end_and_start_at_same_time(self):
        leavers = [(f"A{k:04d}", "a", 0, 10) for k in range(500)]
        joiners = [(f"B{k:04d}", "b", 10, 20) for k in range(500)]
        got = coverage_timeline(leavers + joiners)
        self.assertEqual([(s.start, s.end, s.count) for s in got], [(0, 10, 500), (10, 20, 500)])
        self.assertTrue(all(eid.startswith("B") for eid, _ in got[1].members))
        self.assertEqual(coverage_timeline_heap(leavers + joiners), got)

    def test_heap_version_honors_numeric_key(self):
        shifts = [("10", "ten", 0, 4), ("9", "nine", 2, 6), ("100", "hun", 2, 3)]
        want = coverage_timeline(shifts, id_key=int)
        self.assertEqual(coverage_timeline_heap(shifts, id_key=int), want)
        self.assertEqual(format_timeline(want)[1], "2 3 3 9:nine,10:ten,100:hun")


if __name__ == "__main__":
    unittest.main()
