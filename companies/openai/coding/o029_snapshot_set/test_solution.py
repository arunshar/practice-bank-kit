"""Tests for o029. Run: practicebank test o029 --target solution"""

import random
import unittest

from solution import SnapshotSet, run_operations, run_operations_batch

SOURCE_INPUT = """10
ADD 5
ADD 7
SNAP
REMOVE 5
SNAP
CONTAINS 0 5
CONTAINS 1 5
SIZE 0
SIZE 1
SNAP"""
SOURCE_OUTPUT = "0\n1\ntrue\nfalse\n2\n1\n2"

LOW, HIGH = -(2**31), 2**31 - 1


def as_text(lines):
    return "\n".join([str(len(lines)), *lines])


def brute_force(lines):
    """Copy the whole set at every SNAP."""
    current, copies, out = set(), [], []
    for line in lines:
        name, *rest = line.split()
        args = [int(r) for r in rest]
        if name == "ADD":
            current.add(args[0])
        elif name == "REMOVE":
            current.discard(args[0])
        elif name == "SNAP":
            out.append(str(len(copies)))
            copies.append(frozenset(current))
        elif name == "CONTAINS":
            out.append("true" if args[1] in copies[args[0]] else "false")
        else:
            out.append(str(len(copies[args[0]])))
    return "\n".join(out)


class TestSnapshotSet(unittest.TestCase):
    def test_source_example_as_calls(self):
        s = SnapshotSet()
        s.add(5)
        s.add(7)
        self.assertEqual(s.snapshot(), 0)
        s.remove(5)
        self.assertEqual(s.snapshot(), 1)
        self.assertIs(s.contains(0, 5), True)
        self.assertIs(s.contains(1, 5), False)
        self.assertEqual((s.size(0), s.size(1)), (2, 1))
        self.assertEqual(s.snapshot(), 2)
        self.assertEqual([s.members(i) for i in range(3)], [[5, 7], [7], [7]])

    def test_empty_snapshot(self):
        s = SnapshotSet()
        self.assertEqual(s.snapshot(), 0)
        s.add(1)
        self.assertEqual(s.size(0), 0)
        self.assertFalse(s.contains(0, 1))
        self.assertEqual(s.members(0), [])
        self.assertEqual(list(s.iterate(0)), [])

    def test_repeated_add_and_missing_remove_do_nothing(self):
        s = SnapshotSet()
        s.remove(4)
        s.add(4)
        s.add(4)
        s.snapshot()
        s.add(4)
        s.snapshot()
        s.remove(4)
        s.remove(4)
        s.snapshot()
        self.assertEqual([s.size(i) for i in range(3)], [1, 1, 0])
        self.assertEqual([s.contains(i, 4) for i in range(3)], [True, True, False])

    def test_add_then_remove_between_snapshots(self):
        s = SnapshotSet()
        s.snapshot()
        s.add(3)
        s.remove(3)
        s.snapshot()
        s.add(3)
        s.snapshot()
        self.assertEqual([s.contains(i, 3) for i in range(3)], [False, False, True])
        self.assertEqual([s.members(i) for i in range(3)], [[], [], [3]])

    def test_remove_then_add_between_snapshots(self):
        s = SnapshotSet()
        s.add(3)
        s.snapshot()
        s.remove(3)
        s.add(3)
        s.snapshot()
        s.remove(3)
        s.add(3)
        s.remove(3)
        s.snapshot()
        self.assertEqual([s.contains(i, 3) for i in range(3)], [True, True, False])
        self.assertEqual([s.size(i) for i in range(3)], [1, 1, 0])

    def test_consecutive_snapshots_are_equal(self):
        s = SnapshotSet()
        s.add(1)
        self.assertEqual([s.snapshot(), s.snapshot(), s.snapshot()], [0, 1, 2])
        s.remove(1)
        self.assertEqual([s.size(i) for i in range(3)], [1, 1, 1])
        self.assertTrue(all(s.contains(i, 1) for i in range(3)))

    def test_membership_at_every_change_point(self):
        s = SnapshotSet()
        expected = []
        for i in range(40):
            if i % 3 == 0:
                s.add(9)
            elif i % 3 == 2:
                s.remove(9)
            expected.append(i % 3 != 2)
            self.assertEqual(s.snapshot(), i)
        self.assertEqual([s.contains(i, 9) for i in range(40)], expected)

    def test_negative_zero_and_extreme_values(self):
        s = SnapshotSet()
        for x in (0, -1, LOW, HIGH):
            s.add(x)
        s.snapshot()
        self.assertEqual(s.members(0), [LOW, -1, 0, HIGH])
        self.assertFalse(s.contains(0, 1))

    def test_unknown_value_is_absent(self):
        s = SnapshotSet()
        s.snapshot()
        self.assertFalse(s.contains(0, 12345))
        s.remove(12345)
        self.assertEqual(s.snapshot(), 1)
        self.assertEqual(s.members(1), [])

    def test_bad_snapshot_id(self):
        s = SnapshotSet()
        s.add(1)
        with self.assertRaises(ValueError):
            s.size(0)  # no snapshot exists yet
        s.snapshot()
        s.snapshot()
        for bad in (-1, 2, True, 0.0, "0", None):
            for call in (s.size, s.members, s.iterate, lambda sid: s.contains(sid, 1)):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    call(bad)

    def test_bad_value(self):
        s = SnapshotSet()
        s.snapshot()
        for bad in (LOW - 1, HIGH + 1, True, 1.0, "1", None):
            for call in (s.add, s.remove, lambda x: s.contains(0, x)):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    call(bad)

    def test_returned_list_is_independent(self):
        s = SnapshotSet()
        s.add(1)
        s.snapshot()
        s.members(0).append(99)
        self.assertEqual(s.members(0), [1])

    def test_iterator_survives_changes(self):
        s = SnapshotSet()
        for x in range(10):
            s.add(x)
        s.snapshot()
        it = s.iterate(0)
        seen = [next(it), next(it)]
        for x in range(10):
            s.remove(x)
            s.add(x + 100)
        s.snapshot()
        s.add(5)
        seen.extend(it)
        self.assertEqual(len(seen), 10)
        self.assertEqual(sorted(seen), list(range(10)))
        self.assertEqual(s.members(1), list(range(100, 110)))

    def test_iterator_ignores_changes_that_cancel(self):
        s = SnapshotSet()
        s.add(1)
        s.snapshot()
        it = s.iterate(0)
        for x in (1, 2, 1, 2, 1):
            s.remove(1)
            s.add(x)
            s.remove(x)
            s.add(1)
        self.assertEqual(list(it), [1])
        s.remove(1)
        self.assertEqual(s.snapshot(), 1)
        self.assertEqual((s.members(0), s.members(1)), ([1], []))

    def test_random_open_iterators_match_copies(self):
        rng = random.Random(290)
        for _ in range(100):
            s, current, open_iterators = SnapshotSet(), set(), []
            for _ in range(60):
                x, move = rng.randint(-4, 4), rng.random()
                if move < 0.4:
                    s.add(x)
                    current.add(x)
                elif move < 0.7:
                    s.remove(x)
                    current.discard(x)
                elif move < 0.85:
                    open_iterators.append((s.iterate(s.snapshot()), [], sorted(current)))
                elif open_iterators:
                    it, seen, _ = rng.choice(open_iterators)
                    seen.extend(v for v in [next(it, None)] if v is not None)
            for it, seen, want in open_iterators:
                self.assertEqual(sorted(seen + list(it)), want)

    def test_two_iterators_are_independent(self):
        s = SnapshotSet()
        s.add(1)
        s.add(2)
        s.snapshot()
        s.remove(1)
        s.snapshot()
        first, second = s.iterate(0), s.iterate(1)
        next(first)
        self.assertEqual(list(second), [2])
        self.assertEqual(len(list(first)), 1)


class TestTextForm(unittest.TestCase):
    RUNNERS = (run_operations, run_operations_batch)

    def test_source_example(self):
        for run in self.RUNNERS:
            with self.subTest(run=run.__name__):
                self.assertEqual(run(SOURCE_INPUT), SOURCE_OUTPUT)
                self.assertEqual(run(SOURCE_INPUT + "\n"), SOURCE_OUTPUT)

    def test_no_output(self):
        for run in self.RUNNERS:
            with self.subTest(run=run.__name__):
                self.assertEqual(run("1\nADD 5"), "")
                self.assertEqual(run("0"), "")

    def test_old_snapshot_after_many_changes(self):
        lines = ["ADD -3", "SNAP", "REMOVE -3", "ADD 8", "ADD 9", "SNAP",
                 "CONTAINS 0 -3", "SIZE 1", "CONTAINS 1 -3", "SIZE 0", "CONTAINS 0 8"]
        for run in self.RUNNERS:
            with self.subTest(run=run.__name__):
                self.assertEqual(run(as_text(lines)), "0\n1\ntrue\n2\nfalse\n1\nfalse")

    def test_bad_text(self):
        cases = ["", "x", "2\nSNAP", "0\nSNAP", "1\nPUSH 1", "1\nadd 1", "1\nADD", "1\nADD 1 2",
                 "1\nSNAP 0", "1\nADD +5", "1\nADD 1_0", "1\nADD \u0665", "1\nADD -", "1\nADD 1.5",
                 "2\nSNAP\nCONTAINS 0", "2\n\nSNAP",
                 f"1\nADD {HIGH + 1}", f"1\nREMOVE {LOW - 1}", f"2\nSNAP\nCONTAINS 0 {HIGH + 1}",
                 "1\nSIZE 0", "2\nSIZE 0\nSNAP", "2\nSNAP\nSIZE 1", "2\nSNAP\nSIZE -1",
                 "2\nSNAP\nCONTAINS -1 5", "\n1\nSNAP", "2\nSNAP\fSNAP", "2\nSNAP SNAP",
                 "1\nADD\u00a05", "1\u2028SNAP"]
        for run in self.RUNNERS:
            for text in cases:
                with self.subTest(run=run.__name__, text=text), self.assertRaises(ValueError):
                    run(text)


class TestRandomized(unittest.TestCase):
    def test_text_form_against_copies(self):
        rng = random.Random(29)
        for _ in range(400):
            values = rng.randint(1, 6)
            lines, snaps = [], 0
            for _ in range(rng.randint(1, 60)):
                name = rng.choice(["ADD", "ADD", "REMOVE", "SNAP", "CONTAINS", "SIZE"])
                x = rng.randint(-values, values)
                if name in ("ADD", "REMOVE"):
                    lines.append(f"{name} {x}")
                elif name == "SNAP" or snaps == 0:
                    lines.append("SNAP")
                    snaps += 1
                elif name == "CONTAINS":
                    lines.append(f"CONTAINS {rng.randrange(snaps)} {x}")
                else:
                    lines.append(f"SIZE {rng.randrange(snaps)}")
            expected = brute_force(lines)
            self.assertEqual(run_operations(as_text(lines)), expected)
            self.assertEqual(run_operations_batch(as_text(lines)), expected)

    def test_every_snapshot_in_full(self):
        rng = random.Random(92)
        for _ in range(150):
            s, current, copies = SnapshotSet(), set(), []
            for _ in range(rng.randint(1, 80)):
                x, move = rng.randint(-5, 5), rng.random()
                if move < 0.4:
                    s.add(x)
                    current.add(x)
                elif move < 0.75:
                    s.remove(x)
                    current.discard(x)
                else:
                    self.assertEqual(s.snapshot(), len(copies))
                    copies.append(set(current))
            for sid, copy in enumerate(copies):
                self.assertEqual(s.members(sid), sorted(copy))
                self.assertEqual(sorted(s.iterate(sid)), sorted(copy))
                self.assertEqual(s.size(sid), len(copy))
                self.assertEqual([s.contains(sid, x) for x in range(-6, 7)],
                                 [x in copy for x in range(-6, 7)])

    def test_largest_input(self):
        rng = random.Random(7)
        lines, snaps = [], 0
        for i in range(200_000):
            kind = i % 5
            x = rng.randint(-20, 20)
            if kind == 0:
                lines.append(f"ADD {x}")
            elif kind == 1:
                lines.append(f"REMOVE {x}")
            elif kind == 2:
                lines.append("SNAP")
                snaps += 1
            elif kind == 3:
                lines.append(f"CONTAINS {rng.randrange(snaps)} {x}")
            else:
                lines.append(f"SIZE {rng.randrange(snaps)}")
        expected = brute_force(lines)
        self.assertEqual(run_operations(as_text(lines)), expected)
        self.assertEqual(run_operations_batch(as_text(lines)), expected)


if __name__ == "__main__":
    unittest.main()
