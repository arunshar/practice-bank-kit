import random
import unittest

from solution import (
    RectangleAddSums,
    RectangleSetSums,
    RectangleSums,
    answer_queries,
    run_header_text,
    run_text,
)

SAMPLE = [[3, 0, 1], [5, 6, -2], [1, 2, 0]]
SOURCE_INPUT = """2
3
1 2 3
4 5 6
5
get 0 2 1 3
set 0 1 10
get 0 2 1 3
set 0 0 -3
get 0 1 0 2
"""


def slow_sum(matrix, r1, c1, r2, c2):
    total = 0
    for r in range(r1, r2 + 1):
        for c in range(c1, c2 + 1):
            total += matrix[r][c]
    return total


def random_matrix(rng, rows, cols):
    return [[rng.randint(-20, 20) for _ in range(cols)] for _ in range(rows)]


def random_rectangle(rng, rows, cols):
    r1, r2 = sorted((rng.randrange(rows), rng.randrange(rows)))
    c1, c2 = sorted((rng.randrange(cols), rng.randrange(cols)))
    return r1, c1, r2, c2


def every_rectangle(rows, cols):
    for r1 in range(rows):
        for r2 in range(r1, rows):
            for c1 in range(cols):
                for c2 in range(c1, cols):
                    yield r1, c1, r2, c2


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        # The source prints 14 first. Its own ranges give 2 + 3 + 5 + 6 = 16.
        self.assertEqual(run_text(SOURCE_INPUT), "16\n24\n7")

    def test_example_2_queries(self):
        queries = [
            ("get", 0, 0, 1, 1),
            ("set", 1, 1, 2),
            ("get", 0, 0, 2, 2),
            ("get", 1, 1, 1, 1),
            ("set", 2, 2, -4),
            ("get", 1, 1, 2, 2),
        ]
        self.assertEqual(answer_queries(SAMPLE, queries), [14, 12, 2, -2])

    def test_example_3_header_text(self):
        text = "2 3 3\n1 2 3\n4 5 6\nget 0 1 1 2\nset 0 1 -2\nget 0 0 0 2\n"
        self.assertEqual(run_header_text(text), "16\n2")

    def test_example_4_one_cell(self):
        sums = RectangleSums([[7]])
        self.assertEqual(sums.get(0, 0, 0, 0), 7)
        sums.set(0, 0, 0)
        self.assertEqual(sums.get(0, 0, 0, 0), 0)

    def test_variant_add_example(self):
        sums = RectangleAddSums(SAMPLE)
        sums.add(0, 0, 1, 1, 10)
        self.assertEqual(sums.get(0, 0, 2, 2), 56)
        self.assertEqual(sums.get(1, 1, 2, 2), 16)

    def test_variant_set_example(self):
        sums = RectangleSetSums(SAMPLE)
        sums.set(0, 1, 2, 1, 4)
        self.assertEqual(sums.get(0, 0, 2, 2), 20)
        self.assertEqual(sums.get(1, 1, 2, 2), 6)


class BaseTests(unittest.TestCase):
    def test_every_rectangle_before_any_change(self):
        rng = random.Random(1)
        for rows, cols in [(1, 1), (1, 9), (9, 1), (5, 8), (7, 6)]:
            matrix = random_matrix(rng, rows, cols)
            sums = RectangleSums(matrix)
            for box in every_rectangle(rows, cols):
                self.assertEqual(sums.get(*box), slow_sum(matrix, *box))

    def test_set_replaces_and_does_not_add(self):
        sums = RectangleSums([[1, 2], [3, 4]])
        sums.set(0, 0, 10)
        sums.set(0, 0, 10)
        sums.set(0, 0, 5)
        self.assertEqual(sums.get(0, 0, 0, 0), 5)
        self.assertEqual(sums.get(0, 0, 1, 1), 14)

    def test_caller_matrix_is_copied(self):
        matrix = [[1, 2], [3, 4]]
        sums = RectangleSums(matrix)
        sums.set(0, 0, 100)
        self.assertEqual(matrix, [[1, 2], [3, 4]])
        matrix[1][1] = 50
        self.assertEqual(sums.get(1, 1, 1, 1), 4)
        sums.set(1, 1, 6)
        self.assertEqual(sums.get(0, 0, 1, 1), 111)

    def test_large_values(self):
        big = 10**9
        sums = RectangleSums([[big] * 50 for _ in range(50)])
        self.assertEqual(sums.get(0, 0, 49, 49), 2500 * big)

    def test_random_against_brute_force(self):
        rng = random.Random(30)
        for _ in range(150):
            rows, cols = rng.randint(1, 9), rng.randint(1, 9)
            matrix = random_matrix(rng, rows, cols)
            sums = RectangleSums(matrix)
            for _ in range(40):
                if rng.random() < 0.5:
                    r, c = rng.randrange(rows), rng.randrange(cols)
                    value = rng.randint(-20, 20)
                    matrix[r][c] = value
                    sums.set(r, c, value)
                box = random_rectangle(rng, rows, cols)
                self.assertEqual(sums.get(*box), slow_sum(matrix, *box))

    def test_practice_size(self):
        size = 300
        queries, expected = [], []
        for step in range(3000):
            queries.append(("set", step // size, step % size, 2))
            queries.append(("get", 0, 0, size - 1, size - 1))
            expected.append(size * size + step + 1)
        ones = [[1] * size for _ in range(size)]
        self.assertEqual(answer_queries(ones, queries), expected)


class ValidationTests(unittest.TestCase):
    def test_bad_matrices(self):
        for kind in (RectangleSums, RectangleAddSums, RectangleSetSums):
            for bad in ([], [[]], [[1, 2], [3]], [[1], []], [[1.5]], [[True]]):
                with self.subTest(kind=kind.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        kind(bad)

    def test_bad_rectangles(self):
        boxes = [
            (-1, 0, 0, 0),
            (0, -1, 0, 0),
            (0, 0, 2, 0),
            (0, 0, 0, 3),
            (1, 0, 0, 0),
            (0, 1, 0, 0),
            (0, 0, 0, -1),
            (0, 0, 1.0, 1),
            (False, 0, 1, 1),
        ]
        matrix = [[1, 2, 3], [4, 5, 6]]
        for box in boxes:
            with self.subTest(box=box):
                for kind in (RectangleSums, RectangleAddSums, RectangleSetSums):
                    with self.assertRaises(ValueError):
                        kind(matrix).get(*box)
                with self.assertRaises(ValueError):
                    RectangleAddSums(matrix).add(*box, 1)
                with self.assertRaises(ValueError):
                    RectangleSetSums(matrix).set(*box, 1)

    def test_bad_set_changes_nothing(self):
        sums = RectangleSums([[1, 2, 3], [4, 5, 6]])
        for bad in [(-1, 0, 9), (0, -1, 9), (2, 0, 9), (0, 3, 9), (0, 0, 1.5)]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    sums.set(*bad)
        self.assertEqual(sums.get(0, 0, 1, 2), 21)

    def test_bad_amounts_in_variants(self):
        with self.assertRaises(ValueError):
            RectangleAddSums([[1]]).add(0, 0, 0, 0, 0.5)
        with self.assertRaises(ValueError):
            RectangleSetSums([[1]]).set(0, 0, 0, 0, None)

    def test_bad_queries(self):
        for bad in [(), ("GET", 0, 0, 0, 0), ("get", 0, 0), ("set", 0, 0),
                    ("add", 0, 0, 1), ("set", 0, 0, 0, 0)]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    answer_queries([[1]], [bad])

    def test_no_queries(self):
        self.assertEqual(answer_queries([[1]], []), [])


class TextTests(unittest.TestCase):
    def test_ranges_are_half_open_rows_first(self):
        head = "2 3  1 2 3  4 5 6  1 "
        self.assertEqual(run_text(head + "get 0 1 0 3"), "6")
        self.assertEqual(run_text(head + "get 1 2 0 1"), "4")
        self.assertEqual(run_text(head + "get 0 2 2 3"), "9")
        self.assertEqual(run_text(head + "get 0 2 0 3"), "21")

    def test_empty_ranges_sum_to_zero(self):
        head = "2 3  1 2 3  4 5 6  1 "
        for query in ("get 0 0 0 3", "get 2 2 0 3", "get 0 2 1 1",
                      "get 0 2 3 3", "get 1 1 2 2"):
            with self.subTest(query=query):
                self.assertEqual(run_text(head + query), "0")

    def test_no_get_gives_empty_output(self):
        self.assertEqual(run_text("1 1 5 0"), "")
        self.assertEqual(run_text("1 1 5 1 set 0 0 1"), "")

    def test_line_breaks_do_not_matter(self):
        text = "\r\n1\t2\r\n\r\n+3\n-4 2 set 0 0 -0 get\n0 1\n0 2\r\n\r\n"
        self.assertEqual(run_text(text), "-4")

    def test_bad_text(self):
        cases = [
            "",
            "1",
            "0 1 0",
            "1 0 0",
            "1 1 5",
            "1 1 5 -1",
            "1 2 5 0",
            "2 1 5",
            "1 2 1,2 0",
            "1 2 1, 2 0",
            "1 1 x 0",
            "1 1 1_0 0",
            "1 1 \u0665 0",
            "1 1 \u00b2 0",
            "1 1 5 0 get 0 1 0 1",
            "1 1 5 1",
            "1 1 5 1 get 0 1 0",
            "1 1 5 1 sum 0 1 0 1",
            "1 1 5 1 GET 0 1 0 1",
            "1 1 5 1 get -1 1 0 1",
            "1 1 5 1 get 0 1 -1 1",
            "1 1 5 1 get 0 2 0 1",
            "1 1 5 1 get 0 1 0 2",
            "1 1 5 1 get 1 0 0 1",
            "1 1 5 1 get 0 1 1 0",
            # Empty ranges must still stay inside the matrix.
            "1 1 5 1 get -1 -1 0 1",
            "1 1 5 1 get 0 1 -1 -1",
            "1 1 5 1 get 2 2 0 1",
            "1 1 5 1 get 0 1 2 2",
            "1 1 5 1 set -1 0 2",
            "1 1 5 1 set 0 1 2",
            "1 1 5 1 set 0 0 2 7",
        ]
        for text in cases:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    run_text(text)

    def test_random_against_brute_force(self):
        rng = random.Random(35)
        for _ in range(150):
            rows, cols = rng.randint(1, 7), rng.randint(1, 7)
            matrix = random_matrix(rng, rows, cols)
            tokens = [rows, cols] + [v for row in matrix for v in row] + [25]
            expected = []
            for _ in range(25):
                if rng.random() < 0.4:
                    r, c = rng.randrange(rows), rng.randrange(cols)
                    matrix[r][c] = rng.randint(-20, 20)
                    tokens += ["set", r, c, matrix[r][c]]
                else:
                    a, b = sorted((rng.randint(0, rows), rng.randint(0, rows)))
                    c, d = sorted((rng.randint(0, cols), rng.randint(0, cols)))
                    tokens += ["get", a, b, c, d]
                    expected.append(sum(sum(row[c:d]) for row in matrix[a:b]))
            self.assertEqual(run_text(" ".join(map(str, tokens))),
                             "\n".join(map(str, expected)))


class HeaderTextTests(unittest.TestCase):
    def test_no_get_gives_empty_output(self):
        self.assertEqual(run_header_text("1 1 0\n5\n"), "")
        self.assertEqual(run_header_text("1 1 1\n5\nset 0 0 1"), "")

    def test_blank_lines_and_signs(self):
        text = "\r\n1 2 2\r\n\r\n+3  -4\r\nset 0 0 -0\r\n\r\nget 0 0 0 1\r\n"
        self.assertEqual(run_header_text(text), "-4")

    def test_bad_text(self):
        cases = [
            "",
            "1 1\n5",
            "0 1 0",
            "1 0 0",
            "1 1 -1\n5",
            "1 2 0\n5",
            "2 1 0\n5",
            "1 1 0\n5\nget 0 0 0 0",
            "1 1 1\n5",
            "1 1 0\nx",
            "1 1 0\n1_0",
            "1 1 0\n\u0665",
            "1 1 0\n\u00b2",
            "1 1 1\n5\nget 0 0 0",
            "1 1 1\n5\nsum 0 0 0 0",
            "1 1 1\n5\nget 0 0 0 -1",
        ]
        for text in cases:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    run_header_text(text)


class VariantTests(unittest.TestCase):
    def check(self, kind, method, apply, seed):
        rng = random.Random(seed)
        for _ in range(120):
            rows, cols = rng.randint(1, 9), rng.randint(1, 9)
            matrix = random_matrix(rng, rows, cols)
            original = [row[:] for row in matrix]
            sums = kind(original)
            for _ in range(30):
                r1, c1, r2, c2 = random_rectangle(rng, rows, cols)
                amount = rng.randint(-5, 5)
                getattr(sums, method)(r1, c1, r2, c2, amount)
                for r in range(r1, r2 + 1):
                    for c in range(c1, c2 + 1):
                        matrix[r][c] = apply(matrix[r][c], amount)
                for _ in range(2):
                    box = random_rectangle(rng, rows, cols)
                    self.assertEqual(sums.get(*box), slow_sum(matrix, *box))

    def test_add_random(self):
        self.check(RectangleAddSums, "add", lambda old, x: old + x, 31)

    def test_set_random(self):
        self.check(RectangleSetSums, "set", lambda old, x: x, 32)

    def test_set_to_zero_then_part(self):
        sums = RectangleSetSums([[1, 2, 3, 4]])
        sums.set(0, 0, 0, 3, 0)
        self.assertEqual(sums.get(0, 1, 0, 1), 0)
        sums.set(0, 1, 0, 2, 5)
        self.assertEqual(sums.get(0, 0, 0, 3), 10)

    def test_caller_matrix_is_copied(self):
        matrix = [[1, 2], [3, 4]]
        RectangleAddSums(matrix).add(0, 0, 1, 1, 5)
        RectangleSetSums(matrix).set(0, 0, 1, 1, 5)
        self.assertEqual(matrix, [[1, 2], [3, 4]])


class AdversarialTests(unittest.TestCase):
    def test_input_that_is_not_two_dimensional(self):
        for kind in (RectangleSums, RectangleAddSums, RectangleSetSums):
            for bad in ([1, 2], [[1], 2], [None], None, 5, ["12"]):
                with self.subTest(kind=kind.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        kind(bad)

    def test_sizes_around_powers_of_two(self):
        rng = random.Random(33)
        for rows, cols in ((7, 8), (8, 9), (16, 17), (1, 33), (32, 1)):
            matrix = random_matrix(rng, rows, cols)
            sums = RectangleSums(matrix)
            for r, c in ((0, 0), (rows - 1, cols - 1), (rows // 2, cols // 2)):
                matrix[r][c] = rng.randint(-99, 99)
                sums.set(r, c, matrix[r][c])
                for box in every_rectangle(rows, cols):
                    self.assertEqual(sums.get(*box), slow_sum(matrix, *box))

    def test_three_classes_agree_on_single_cells(self):
        rng = random.Random(34)
        matrix = random_matrix(rng, 5, 6)
        base, adds, sets = (
            RectangleSums(matrix), RectangleAddSums(matrix), RectangleSetSums(matrix)
        )
        for _ in range(300):
            r, c, value = rng.randrange(5), rng.randrange(6), rng.randint(-9, 9)
            adds.add(r, c, r, c, value - base.get(r, c, r, c))
            base.set(r, c, value)
            sets.set(r, c, r, c, value)
            box = random_rectangle(rng, 5, 6)
            self.assertEqual(adds.get(*box), base.get(*box))
            self.assertEqual(sets.get(*box), base.get(*box))


class BoundaryAdversarialTests(unittest.TestCase):
    def test_counts_that_promise_more_than_the_input_holds(self):
        for text in ("1000000000000 1 5 0", "1 1000000000000 5 0",
                     "1 1 5 1000000000000", "-1 -1 0", "1 -1 0"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                run_text(text)

    def test_last_row_and_column_toggle_back_and_forth(self):
        size = 8
        sums = RectangleSums([[0] * size for _ in range(size)])
        last = size - 1
        for value in (-10**30, 10**30, 0, -1):
            sums.set(last, last, value)
            self.assertEqual(sums.get(0, 0, last, last), value)
            self.assertEqual(sums.get(last, last, last, last), value)
            self.assertEqual(sums.get(0, 0, last - 1, last), 0)
            self.assertEqual(sums.get(0, 0, last, last - 1), 0)


if __name__ == "__main__":
    unittest.main()
