import os
import random
import tempfile
import unittest
from fractions import Fraction
from itertools import product

from solution import (earliest_finish_time, extract_time_and_mem_cost, infer_costs,
                      operator_counts, peak_values_held, predict_time, program_cost)

SOURCE = """res1 = var1 + var2
res2 = var3 - var4
res3 = res2 + var5
res  = res1 + res3
"""
PRACTICE = [("x = y", 1), ("t = u + v", 2), ("a = b + c\nd = a - c\ne = d", 5),
            ("w = x * y", 6), ("p = q * r\ns = p / q", 12)]
COSTS = {"+": 1, "-": 1, "*": 5, "/": 5, "=": 1}
OPS = "+-*/="


def random_lines(rng, size):
    """Return tuples (target, op or None, operands) over a small name pool."""
    pool = ["a", "b", "c", "d", "7"]
    out = []
    for _ in range(size):
        op = rng.choice(["+", "-", "*", "/", None])
        args = [rng.choice(pool) for _ in range(1 if op is None else 2)]
        out.append((rng.choice(pool[:4]), op, args))
    return out


def render(lines):
    return "\n".join(f"{t} = {(' ' + op + ' ').join(a) if op else a[0]}" for t, op, a in lines)


def rank(rows):
    rows = [[Fraction(v) for v in r] for r in rows]
    found = 0
    for col in range(len(rows[0]) if rows else 0):
        hit = next((i for i in range(found, len(rows)) if rows[i][col]), None)
        if hit is None:
            continue
        rows[found], rows[hit] = rows[hit], rows[found]
        for i in range(found + 1, len(rows)):
            f = rows[i][col] / rows[found][col]
            rows[i] = [a - f * b for a, b in zip(rows[i], rows[found])]
        found += 1
    return found


def vector(lines):
    return [sum(op == s for _, op, _ in lines) for s in OPS[:4]] + [len(lines)]


class CostTests(unittest.TestCase):
    def test_source_file_from_disk(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "instruction1.txt")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(SOURCE)
            self.assertEqual(extract_time_and_mem_cost(path), (8, 9))

    def test_practice_table(self):
        for text, total in PRACTICE:
            self.assertEqual(program_cost(text)[0], total, text)

    def test_memory_counts_names_once_and_skips_literals(self):
        self.assertEqual(program_cost("a = a + 1\na = 2 * a")[1], 1)
        self.assertEqual(program_cost("a=b/c"), (6, 3))

    def test_empty_blank_and_unicode_minus(self):
        self.assertEqual(program_cost(""), (0, 0))
        self.assertEqual(program_cost("\n  \n"), (0, 0))
        self.assertEqual(program_cost("a = b \u2212 c"), (2, 3))

    def test_bad_lines(self):
        for bad in ["a + b", "a == b", "= b", "a =", "a = b +", "a = -3", "a = b + c + d",
                    "1 = b", "a = b % c", "a = 2x", "a = \u0663", "# note"]:
            with self.assertRaises(ValueError, msg=bad):
                program_cost(bad)

    def test_custom_and_bad_costs(self):
        self.assertEqual(program_cost("a = b * c", {"*": 0, "=": 0})[0], 0)
        for table in ({"=": 1}, {"*": 1}, {"*": -1, "=": 1}, {}):
            with self.assertRaises(ValueError):
                program_cost("a = b * c", table)

    def test_counts(self):
        self.assertEqual(operator_counts(SOURCE), {"+": 3, "-": 1, "*": 0, "/": 0, "=": 4})


class InferTests(unittest.TestCase):
    def test_practice_table_fixes_all_costs(self):
        self.assertEqual(infer_costs(PRACTICE), COSTS)

    def test_assignment_cannot_be_split_without_a_copy_line(self):
        samples = [("a = b + c", 2), ("a = b * c", 6)]
        self.assertEqual(infer_costs(samples), {})
        self.assertEqual(predict_time(samples, "x = y + z\nq = r * s\nm = n * o"), 14)
        self.assertIsNone(predict_time(samples, "x = y"))
        self.assertIsNone(predict_time(samples, "x = y - z"))

    def test_no_samples_and_fraction(self):
        self.assertEqual(infer_costs([]), {})
        self.assertEqual(predict_time([], ""), 0)
        self.assertEqual(infer_costs([("a = b\nc = d", 3)]), {"=": Fraction(3, 2)})

    def test_contradictions(self):
        for samples in ([("a = b", 1), ("c = d", 2)], [("", 1)],
                        [("a = b", 3), ("a = b + c", 2), ("x = y + z", 4)]):
            with self.assertRaises(ValueError):
                infer_costs(samples)
            with self.assertRaises(ValueError):
                predict_time(samples, "a = b")

    def test_negative_cost(self):
        samples = [("a = b", 2), ("a = b + c", 1)]
        with self.assertRaises(ValueError):
            infer_costs(samples)
        with self.assertRaises(ValueError):
            predict_time(samples, "a = b")

    def test_negative_time(self):
        # Two add lines total 10, and one add line plus one multiply line total 1.
        samples = [("a = b + c\nd = e + f", 10), ("a = b + c\nd = e * f", 1)]
        self.assertEqual(infer_costs(samples), {})
        with self.assertRaises(ValueError):
            predict_time(samples, "a = b * c")

    def test_zero_total_is_allowed(self):
        self.assertEqual(infer_costs([("a = b", 0)]), {"=": 0})
        self.assertEqual(predict_time([("a = b", 0)], "c = d"), 0)

    def test_random_against_rank(self):
        rng = random.Random(128)
        for _ in range(300):
            truth = {s: rng.randint(0, 6) for s in OPS}
            programs = [random_lines(rng, rng.randint(1, 4)) for _ in range(rng.randint(1, 6))]
            samples = [(render(p), sum(truth["="] + truth.get(op, 0) for _, op, _ in p))
                       for p in programs]
            matrix = [vector(p) for p in programs]
            unit = {s: [int(i == j) for j in range(5)] for i, s in enumerate(OPS)}
            expected = {s: truth[s] for s in OPS if rank(matrix + [unit[s]]) == rank(matrix)}
            self.assertEqual(infer_costs(samples), expected)
            query = random_lines(rng, rng.randint(1, 4))
            known = rank(matrix + [vector(query)]) == rank(matrix)
            want = sum(truth["="] + truth.get(op, 0) for _, op, _ in query) if known else None
            self.assertEqual(predict_time(samples, render(query)), want)

    def test_small_grid_agrees(self):
        fits = []
        for c in product(range(7), repeat=5):
            table = dict(zip(OPS, c))
            if all(program_cost(t, table)[0] == n for t, n in PRACTICE):
                fits.append(table)
        self.assertEqual(fits, [COSTS])


def brute_finish(lines, costs):
    def finish(i):
        deps = []
        for name in lines[i][2]:
            earlier = [j for j in range(i) if lines[j][0] == name]
            if earlier:
                deps.append(finish(earlier[-1]))
        return max(deps, default=0) + costs["="] + costs.get(lines[i][1], 0)
    return max((finish(i) for i in range(len(lines))), default=0)


def read_later(lines, point, name):
    for target, _, args in lines[point:]:
        if name in args:
            return True
        if target == name:
            return False
    return name == lines[-1][0]


def brute_peak(lines):
    best = 0
    for point in range(len(lines) + 1):
        held = {n for n in "abcd" if read_later(lines, point, n)}
        best = max(best, len(held))
        if point:
            best = max(best, len(held | {lines[point - 1][0]}))
    return best


class VariantTests(unittest.TestCase):
    def test_source_file(self):
        self.assertEqual(earliest_finish_time(SOURCE, COSTS), 6)
        self.assertEqual(peak_values_held(SOURCE), 5)

    def test_edges(self):
        self.assertEqual(earliest_finish_time("", COSTS), 0)
        self.assertEqual(peak_values_held(""), 0)
        self.assertEqual(peak_values_held("a = 1"), 1)
        self.assertEqual(peak_values_held("c = a + b"), 2)
        # The unread result d needs its own slot beside a and b.
        self.assertEqual(peak_values_held("d = 1\nc = a + b"), 3)
        # Reusing a name after a read creates no waiting.
        self.assertEqual(earliest_finish_time("b = a + a\na = c * c", COSTS), 6)

    def test_long_chain(self):
        text = "\n".join(f"v{i + 1} = v{i} + 1" for i in range(5000))
        self.assertEqual(earliest_finish_time(text, COSTS), 10000)
        self.assertEqual(peak_values_held(text), 1)

    def test_random(self):
        rng = random.Random(7)
        for _ in range(500):
            lines = random_lines(rng, rng.randint(1, 7))
            text = render(lines)
            self.assertEqual(earliest_finish_time(text, COSTS), brute_finish(lines, COSTS), text)
            self.assertEqual(peak_values_held(text), brute_peak(lines), text)


class FileAndScaleTests(unittest.TestCase):
    def test_byte_order_mark_and_windows_line_ends(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "instruction2.txt")
            with open(path, "wb") as handle:
                handle.write(b"\xef\xbb\xbfa = b * c\r\nd = a\r\n")
            self.assertEqual(extract_time_and_mem_cost(path), (7, 4))

    def test_many_held_names(self):
        # Every input stays held until its one read, so the held set is large.
        n = 40000
        text = "\n".join(f"s{i + 1} = s{i} + x{i}" for i in range(n))
        self.assertEqual(peak_values_held(text), n + 1)

if __name__ == "__main__":
    unittest.main()
