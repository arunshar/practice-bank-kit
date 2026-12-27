"""Tests for g067. Run: practicebank test g067 --target solution"""

import random
import unittest
from typing import Dict, Optional, Set

from solution import (
    BasicSheet,
    EagerSheet,
    LazySheet,
    expand_range,
    normalize,
    parse_formula,
)


def brute_eval(raw: Dict[str, object], cell: str, path: Optional[Set[str]] = None) -> int:
    """Naive recursive evaluator with no memo. Raises ValueError on a cycle."""
    path = path or set()
    if cell in path:
        raise ValueError("cycle")
    v = raw.get(cell, 0)
    if isinstance(v, int):
        return v
    const, refs = parse_formula(v)  # type: ignore[arg-type]
    return const + sum(s * brute_eval(raw, r, path | {cell}) for s, r in refs)


class TestBasic(unittest.TestCase):
    def test_example(self) -> None:
        s = BasicSheet()
        s.set_cell("A1", 5)
        self.assertEqual(s.get_cell("A1"), 5)
        self.assertEqual(s.get_cell("Z9"), 0)
        s.set_cell("A1", 7)
        self.assertEqual(s.get_cell("A1"), 7)

    def test_case_and_large(self) -> None:
        s = BasicSheet()
        s.set_cell("ab12", 10**30)
        self.assertEqual(s.get_cell("AB12"), 10**30)

    def test_bad_name(self) -> None:
        with self.assertRaises(ValueError):
            BasicSheet().set_cell("1A", 3)
        with self.assertRaises(ValueError):
            BasicSheet().get_cell("A0")


class TestParser(unittest.TestCase):
    def test_parse(self) -> None:
        self.assertEqual(parse_formula("=A1+B2-3"), (-3, [(1, "A1"), (1, "B2")]))
        self.assertEqual(parse_formula("= 4 - a1"), (4, [(-1, "A1")]))

    def test_bad(self) -> None:
        for bad in ["=", "=A1+", "=A1++B1", "=A1*B1", "=+"]:
            with self.assertRaises(ValueError, msg=bad):
                parse_formula(bad)

    def test_range(self) -> None:
        self.assertEqual(sorted(expand_range("B2", "A1")), ["A1", "A2", "B1", "B2"])
        self.assertEqual(normalize("az3"), "AZ3")
        self.assertEqual(expand_range("Z1", "AA1"), ["Z1", "AA1"])


class SheetContract:
    """Shared tests for LazySheet and EagerSheet."""

    cls = LazySheet

    def test_part2_example(self) -> None:
        s = self.cls()
        s.set_cell("A1", 5)
        s.set_cell("B1", "=A1+3")
        s.set_cell("C1", "=A1+B1-1")
        self.assertEqual(s.get_cell("C1"), 12)
        s.set_cell("A1", 10)
        self.assertEqual(s.get_cell("C1"), 22)

    def test_part3_example(self) -> None:
        s = self.cls()
        s.set_cell("A1", 1)
        s.set_cell("B1", "=A1+A1")
        s.set_cell("C1", "=B1+A1")
        self.assertEqual(s.get_cell("C1"), 3)
        s.set_cell("A1", 4)
        self.assertEqual(s.get_cell("C1"), 12)

    def test_empty_sheet(self) -> None:
        self.assertEqual(self.cls().get_cell("A1"), 0)

    def test_unset_reference(self) -> None:
        s = self.cls()
        s.set_cell("A1", "=B7+2")
        self.assertEqual(s.get_cell("A1"), 2)
        s.set_cell("B7", 5)
        self.assertEqual(s.get_cell("A1"), 7)

    def test_overwrite_formula_with_int(self) -> None:
        s = self.cls()
        s.set_cell("A1", 1)
        s.set_cell("B1", "=A1")
        s.set_cell("B1", 9)
        s.set_cell("A1", 100)
        self.assertEqual(s.get_cell("B1"), 9)

    def test_sum_range(self) -> None:
        s = self.cls()
        for i, c in enumerate(["A1", "A2", "B1", "B2"], 1):
            s.set_cell(c, i)
        s.set_cell("C1", "=SUM(A1:B2)+1")
        self.assertEqual(s.get_cell("C1"), 11)

    def test_diamond_and_large_values(self) -> None:
        s = self.cls()
        s.set_cell("A1", 10**20)
        s.set_cell("B1", "=A1")
        s.set_cell("C1", "=A1")
        s.set_cell("D1", "=B1+C1")
        self.assertEqual(s.get_cell("D1"), 2 * 10**20)

    def test_long_chain(self) -> None:
        s = self.cls()
        s.set_cell("A1", 1)
        for i in range(2, 3001):
            s.set_cell(f"A{i}", f"=A{i-1}+1")
        self.assertEqual(s.get_cell("A3000"), 3000)


class TestLazy(SheetContract, unittest.TestCase):
    cls = LazySheet

    def test_cycle_on_read(self) -> None:
        s = LazySheet()
        s.set_cell("A1", 5)
        s.set_cell("B1", "=A1+3")
        s.set_cell("C1", "=A1+B1-1")
        s.set_cell("A1", "=C1")
        with self.assertRaises(ValueError):
            s.get_cell("A1")

    def test_self_cycle(self) -> None:
        s = LazySheet()
        s.set_cell("A1", "=A1")
        with self.assertRaises(ValueError):
            s.get_cell("A1")


class TestEager(SheetContract, unittest.TestCase):
    cls = EagerSheet

    def test_cycle_rejected_and_state_kept(self) -> None:
        s = EagerSheet()
        s.set_cell("A1", 1)
        s.set_cell("B1", "=A1+A1")
        s.set_cell("C1", "=B1+A1")
        s.set_cell("A1", 4)
        with self.assertRaises(ValueError):
            s.set_cell("A1", "=C1")
        self.assertEqual(s.get_cell("A1"), 4)
        self.assertEqual(s.get_cell("C1"), 12)
        s.set_cell("A1", 2)  # edges were not corrupted
        self.assertEqual(s.get_cell("C1"), 6)

    def test_self_cycle_rejected(self) -> None:
        s = EagerSheet()
        with self.assertRaises(ValueError):
            s.set_cell("A1", "=A1+1")
        self.assertEqual(s.get_cell("A1"), 0)

    def test_breaking_edge_allows_former_cycle(self) -> None:
        s = EagerSheet()
        s.set_cell("B1", "=A1")
        s.set_cell("B1", 3)  # drops the B1 -> A1 edge
        s.set_cell("A1", "=B1")
        self.assertEqual(s.get_cell("A1"), 3)


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self) -> None:
        rng = random.Random(67)
        cells = [f"{c}{r}" for c in "ABC" for r in range(1, 4)]
        for _ in range(200):
            lazy, eager = LazySheet(), EagerSheet()
            raw: Dict[str, object] = {}
            for _ in range(25):
                cell = rng.choice(cells)
                if rng.random() < 0.4:
                    val: object = rng.randint(-50, 50)
                else:
                    k = rng.randint(1, 3)
                    terms = [rng.choice(cells) for _ in range(k)]
                    ops = [rng.choice("+-") for _ in range(k)]
                    body = "".join(o + t for o, t in zip(ops, terms))
                    val = "=" + str(rng.randint(0, 9)) + body
                trial = dict(raw)
                trial[cell] = val
                cyclic = False
                try:
                    for c in cells:
                        brute_eval(trial, c)
                except ValueError:
                    cyclic = True
                if cyclic:
                    with self.assertRaises(ValueError):
                        eager.set_cell(cell, val)  # type: ignore[arg-type]
                    continue  # keep all models on the acyclic history
                raw = trial
                lazy.set_cell(cell, val)  # type: ignore[arg-type]
                eager.set_cell(cell, val)  # type: ignore[arg-type]
                for c in cells:
                    want = brute_eval(raw, c)
                    self.assertEqual(lazy.get_cell(c), want)
                    self.assertEqual(eager.get_cell(c), want)


class TestAdversarial(unittest.TestCase):
    """Added in adversarial review."""

    def test_range_containing_self_is_cycle(self) -> None:
        s = EagerSheet()
        s.set_cell("A1", 3)
        with self.assertRaises(ValueError):
            s.set_cell("B2", "=SUM(A1:B2)")
        self.assertEqual(s.get_cell("B2"), 0)
        lazy = LazySheet()
        lazy.set_cell("B2", "=SUM(A1:B2)")
        with self.assertRaises(ValueError):
            lazy.get_cell("B2")

    def test_formula_swap_drops_old_edge(self) -> None:
        s = EagerSheet()
        s.set_cell("A1", "=B1")
        s.set_cell("A1", "=C1+1")  # A1 no longer reads B1
        s.set_cell("B1", "=A1")  # legal now
        s.set_cell("C1", 5)
        self.assertEqual(s.get_cell("B1"), 6)
        with self.assertRaises(ValueError):
            s.set_cell("C1", "=B1")  # C1 -> B1 -> A1 -> C1

    def test_wide_fan_out_recomputes_once(self) -> None:
        s = EagerSheet()
        s.set_cell("A1", 1)
        for i in range(1, 501):
            s.set_cell(f"B{i}", "=A1")
        terms = "+".join(f"B{i}" for i in range(1, 501))
        s.set_cell("C1", "=" + terms)
        s.set_cell("A1", 7)
        self.assertEqual(s.get_cell("C1"), 3500)
        self.assertEqual(LazySheet().get_cell("C1"), 0)

    def test_rejected_write_on_formula_cell_keeps_old_formula(self) -> None:
        s = EagerSheet()
        s.set_cell("A1", 2)
        s.set_cell("B1", "=A1+1")
        with self.assertRaises(ValueError):
            s.set_cell("A1", "=B1")
        s.set_cell("A1", 10)
        self.assertEqual(s.get_cell("B1"), 11)


if __name__ == "__main__":
    unittest.main()
