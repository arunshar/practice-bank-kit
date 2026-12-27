import io
import random
import time
import unittest

from solution import (
    BOX_STYLE,
    PARENT_FIRST,
    SPACE_STYLE,
    SUBTASK_FIRST,
    TaskRow,
    detect_layout,
    grouped_lines,
    parse_rows,
    print_tree,
    task_lines,
    tree_lines,
)

SOURCE_ROWS = """01/01/2025,task,T1,cook dinner
01/01/2025,subtask,T1,T2,buy groceries
"""

ONE_LEVEL = """01/02/2025,subtask,S1,T1,buy groceries
01/01/2025,task,T1,cook dinner
01/01/2025,task,T2,clean house
01/03/2025,subtask,S3,T2,vacuum
01/03/2025,subtask,S2,T1,chop onions
01/04/2025,task,T3,rest
"""

NESTED = """01/05/2025,subtask,S5,S1,find coupons
01/02/2025,subtask,S1,T1,buy groceries
01/01/2025,task,T1,cook dinner
01/05/2025,subtask,S4,S1,write list
01/03/2025,subtask,S2,T1,chop onions
01/05/2025,subtask,S6,S2,sharpen knife
01/01/2025,task,T2,clean house
01/05/2025,subtask,S7,S5,check drawer
"""


def to_csv(rows, layout=SUBTASK_FIRST):
    """rows: (id, parent or None, name) triples."""
    out = []
    for row_id, parent, name in rows:
        if parent is None:
            out.append(f"d,task,{row_id},{name}")
        elif layout == SUBTASK_FIRST:
            out.append(f"d,subtask,{row_id},{parent},{name}")
        else:
            out.append(f"d,subtask,{parent},{row_id},{name}")
    return "\n".join(out)


def random_rows(rng, count):
    """A random forest in random input order. Labels do not reveal the structure."""
    labels = [f"X{n}" for n in range(count)]
    rng.shuffle(labels)
    rows = []
    for i, label in enumerate(labels):
        root = i == 0 or rng.random() < 0.25
        rows.append((label, None if root else labels[rng.randrange(i)], f"name {label}"))
    rng.shuffle(rows)
    return rows


def brute_tree(rows):
    """Rescan all rows at every node, and build each line from its chain of ancestors."""
    def kids(parent):
        return [r for r in rows if r[1] == parent]

    def is_last(row):
        return kids(row[1])[-1] is row

    by_id = {r[0]: r for r in rows}
    lines = []

    def visit(row):
        label = f"{row[0]} - {row[2]}"
        if row[1] is not None:
            label = ("└─ " if is_last(row) else "├─ ") + label
            up = by_id[row[1]]
            while up[1] is not None:
                label = ("   " if is_last(up) else "│  ") + label
                up = by_id[up[1]]
        lines.append(label)
        for kid in kids(row[0]):
            visit(kid)

    for root in kids(None):
        visit(root)
    return lines


class ParseTests(unittest.TestCase):
    def test_source_rows_in_the_parent_first_layout(self):
        self.assertEqual(parse_rows(SOURCE_ROWS, PARENT_FIRST), [
            TaskRow("01/01/2025", "T1", None, "cook dinner"),
            TaskRow("01/01/2025", "T2", "T1", "buy groceries"),
        ])

    def test_default_layout_puts_the_subtask_id_first(self):
        self.assertEqual(parse_rows("d,subtask,S1,T1,x"), [TaskRow("d", "S1", "T1", "x")])

    def test_spaces_blank_lines_crlf_and_bom(self):
        text = "\ufeff d , task , T1 , cook dinner \r\n\r\n   \r\nd,subtask,S1,T1,shop\r\n"
        self.assertEqual(parse_rows(text), [
            TaskRow("d", "T1", None, "cook dinner"), TaskRow("d", "S1", "T1", "shop")])

    def test_extra_columns_are_ignored(self):
        text = "d,task,T1,cook,high,,x\nd,subtask,S1,T1,shop,low"
        self.assertEqual([r.name for r in parse_rows(text)], ["cook", "shop"])

    def test_quoted_name_keeps_its_comma_and_quotes(self):
        text = 'd,task,T1,"milk, eggs"\nd,task,T2, "say ""hi"""'
        self.assertEqual([r.name for r in parse_rows(text)], ["milk, eggs", 'say "hi"'])

    def test_empty_date_is_allowed(self):
        self.assertEqual(parse_rows(",task,T1,a"), [TaskRow("", "T1", None, "a")])

    def test_empty_input(self):
        for text in ("", "\n", "  \n\n"):
            self.assertEqual(parse_rows(text), [])

    def test_bad_rows(self):
        bad = [
            "d", "d,epic,T1,a", "d,Task,T1,a", "d,,T1,a", "date,type,id,name",
            "d,task,T1", "d,task", "d,subtask,S1,T1", ",,,",
            "d,task,,a", "d,task,T1,", "d,task,T1,  ", "d,subtask,,T1,a", "d,subtask,S1,,a",
            "d,subtask,S1,T1,", 'd,task,T1,"open', 'd,task,T1,"two\nlines"',
        ]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_rows(text)

    def test_unknown_layout(self):
        for call in (parse_rows, grouped_lines, tree_lines):
            with self.subTest(call=call), self.assertRaises(ValueError):
                call("", "id_last")


class TaskLineTests(unittest.TestCase):
    def test_source_rows(self):
        self.assertEqual(task_lines(SOURCE_ROWS), ["T1 - cook dinner"])

    def test_input_order_and_no_subtasks(self):
        self.assertEqual(
            task_lines(ONE_LEVEL), ["T1 - cook dinner", "T2 - clean house", "T3 - rest"])
        self.assertEqual(task_lines("d,task,T10,b\nd,task,T9,a"), ["T10 - b", "T9 - a"])

    def test_empty_and_only_subtasks(self):
        self.assertEqual(task_lines(""), [])
        self.assertEqual(task_lines("d,subtask,S1,T1,x"), [])

    def test_duplicate_task(self):
        with self.assertRaises(ValueError):
            task_lines("d,task,T1,a\nd,task,T1,a")


class GroupedTests(unittest.TestCase):
    def test_source_rows(self):
        self.assertEqual(grouped_lines(SOURCE_ROWS, PARENT_FIRST),
                         ["T1:", "  T2 - buy groceries"])

    def test_source_output_shape(self):
        text = to_csv([
            ("subtask 1", "parent task 1", "name"), ("parent task 1", None, "p"),
            ("parent task 2", None, "q"), ("subtask 3", "parent task 2", "name"),
            ("subtask 2", "parent task 1", "name"), ("subtask 4", "parent task 2", "name"),
        ])
        self.assertEqual(grouped_lines(text), [
            "parent task 1:", "  subtask 1 - name", "  subtask 2 - name",
            "parent task 2:", "  subtask 3 - name", "  subtask 4 - name"])

    def test_child_before_parent_and_task_without_subtasks(self):
        self.assertEqual(grouped_lines(ONE_LEVEL), [
            "T1:", "  S1 - buy groceries", "  S2 - chop onions",
            "T2:", "  S3 - vacuum",
            "T3:"])

    def test_errors(self):
        for text in (
            "d,subtask,S1,T9,x",                                      # missing parent
            NESTED,                                                   # parent is a subtask
            "d,task,T1,a\nd,subtask,S1,T1,x\nd,subtask,S1,T1,y",      # duplicate subtask
            "d,task,T1,a\nd,subtask,T1,T1,x",                         # subtask reuses a task ID
        ):
            with self.subTest(text=text), self.assertRaises(ValueError):
                grouped_lines(text)

    def test_empty(self):
        self.assertEqual(grouped_lines(""), [])


class TreeTests(unittest.TestCase):
    def test_source_rows(self):
        self.assertEqual(tree_lines(SOURCE_ROWS, PARENT_FIRST),
                         ["T1 - cook dinner", "└─ T2 - buy groceries"])

    def test_source_rows_in_the_wrong_layout(self):
        with self.assertRaises(ValueError):
            tree_lines(SOURCE_ROWS, SUBTASK_FIRST)

    def test_one_level(self):
        self.assertEqual(tree_lines(ONE_LEVEL), [
            "T1 - cook dinner",
            "├─ S1 - buy groceries",
            "└─ S2 - chop onions",
            "T2 - clean house",
            "└─ S3 - vacuum",
            "T3 - rest"])

    def test_nested(self):
        self.assertEqual(tree_lines(NESTED), [
            "T1 - cook dinner",
            "├─ S1 - buy groceries",
            "│  ├─ S5 - find coupons",
            "│  │  └─ S7 - check drawer",
            "│  └─ S4 - write list",
            "└─ S2 - chop onions",
            "   └─ S6 - sharpen knife",
            "T2 - clean house"])

    def test_styles(self):
        text = to_csv([("a", None, "A"), ("b", "a", "B"), ("c", "b", "C"),
                       ("d", "a", "D"), ("e", "d", "E")])
        self.assertEqual(tree_lines(text, style=SPACE_STYLE), [
            "a - A", "  b - B", "    c - C", "  d - D", "    e - E"])
        ascii_style = ("+-- ", "`-- ", "|   ", "    ")
        self.assertEqual(tree_lines(text, style=ascii_style), [
            "a - A", "+-- b - B", "|   `-- c - C", "`-- d - D", "    `-- e - E"])
        self.assertEqual(tree_lines(text, style=BOX_STYLE), tree_lines(text))

    def test_missing_parent(self):
        text = "d,subtask,S2,S1,y\nd,task,T1,a\nd,subtask,S1,T9,x\nd,subtask,S3,T1,z"
        with self.assertRaises(ValueError):
            tree_lines(text)
        self.assertEqual(tree_lines(text, orphans="root"), [
            "T1 - a", "└─ S3 - z", "S1 - x", "└─ S2 - y"])
        with self.assertRaises(ValueError):
            tree_lines(text, orphans="drop")

    def test_loops(self):
        for rows in (
            [("s", "s", "self")],
            [("t", None, "ok"), ("s", "s", "self")],
            [("t", None, "ok"), ("a", "b", "x"), ("b", "a", "y")],
            [("t", None, "ok"), ("a", "b", "x"), ("b", "a", "y"), ("c", "a", "z")],
        ):
            for orphans in ("error", "root"):
                with self.subTest(rows=rows, orphans=orphans), self.assertRaises(ValueError):
                    tree_lines(to_csv(rows), orphans=orphans)

    def test_duplicate_ids(self):
        for rows in (
            [("t", None, "a"), ("t", None, "a")],
            [("t", None, "a"), ("s", "t", "x"), ("s", "t", "x")],
            [("t", None, "a"), ("u", None, "b"), ("t", "u", "x")],
        ):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                tree_lines(to_csv(rows))

    def test_ids_are_exact_text(self):
        text = to_csv([("1", None, "a"), ("01", "1", "b"), ("t", None, "c"), ("T", "t", "d")])
        self.assertEqual(tree_lines(text), ["1 - a", "└─ 01 - b", "t - c", "└─ T - d"])

    def test_empty(self):
        self.assertEqual(tree_lines(""), [])

    def test_deep_chain(self):
        depth = 3000
        rows = [("n0", None, "x")] + [(f"n{i}", f"n{i - 1}", "x") for i in range(1, depth)]
        lines = tree_lines(to_csv(rows[::-1]))
        self.assertEqual(len(lines), depth)
        self.assertEqual(lines[-1], "   " * (depth - 2) + f"└─ n{depth - 1} - x")

    def test_wide_input_is_fast(self):
        count = 60_000
        rows = [(f"c{i}", f"r{i % 100}", "x") for i in range(count)]
        rows += [(f"r{i}", None, "x") for i in range(100)]
        text = to_csv(rows)
        start = time.perf_counter()
        lines = tree_lines(text)
        self.assertLess(time.perf_counter() - start, 5)
        self.assertEqual(len(lines), count + 100)
        self.assertEqual(sum(line.startswith("└─ ") for line in lines), 100)


class LayoutTests(unittest.TestCase):
    def test_both_layouts(self):
        self.assertEqual(detect_layout(SOURCE_ROWS), PARENT_FIRST)
        self.assertEqual(detect_layout(ONE_LEVEL), SUBTASK_FIRST)
        self.assertEqual(detect_layout(NESTED), SUBTASK_FIRST)

    def test_no_subtasks(self):
        self.assertEqual(detect_layout(""), SUBTASK_FIRST)
        self.assertEqual(detect_layout("d,task,T1,a"), SUBTASK_FIRST)

    def test_no_evidence_or_mixed_evidence(self):
        for text in ("d,subtask,S1,T1,x", "d,task,T1,a\nd,subtask,S1,S2,x",
                     "d,task,T1,a\nd,subtask,S1,T1,x\nd,subtask,T1,S2,y"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                detect_layout(text)


class PrintTests(unittest.TestCase):
    def test_stream(self):
        out = io.StringIO()
        print_tree(io.StringIO(SOURCE_ROWS), out, PARENT_FIRST)
        self.assertEqual(out.getvalue(), "T1 - cook dinner\n└─ T2 - buy groceries\n")

    def test_empty_and_invalid_write_nothing(self):
        out = io.StringIO()
        print_tree(io.StringIO(""), out)
        with self.assertRaises(ValueError):
            print_tree(io.StringIO("d,task,T1,a\nd,subtask,S1,T9,x"), out)
        self.assertEqual(out.getvalue(), "")


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(600):
            rows = random_rows(rng, rng.randint(1, 14))
            layout = rng.choice((SUBTASK_FIRST, PARENT_FIRST))
            text = to_csv(rows, layout)
            with self.subTest(text=text):
                self.assertEqual(tree_lines(text, layout), brute_tree(rows))
                self.assertEqual(task_lines(text),
                                 [f"{r[0]} - {r[2]}" for r in rows if r[1] is None])
                if any(r[1] is not None for r in rows):
                    self.assertEqual(detect_layout(text), layout)

    def test_grouped_against_brute_force(self):
        rng = random.Random(12)
        for _ in range(300):
            tasks = [f"T{i}" for i in range(rng.randint(1, 4))]
            rows = [(t, None, "task") for t in tasks]
            rows += [(f"S{i}", rng.choice(tasks), "sub") for i in range(rng.randint(0, 8))]
            rng.shuffle(rows)
            expected = []
            for task in rows:
                if task[1] is None:
                    expected.append(f"{task[0]}:")
                    expected += [f"  {r[0]} - sub" for r in rows if r[1] == task[0]]
            self.assertEqual(grouped_lines(to_csv(rows)), expected)


class AdversarialTests(unittest.TestCase):
    def test_bar_stops_at_the_right_depth(self):
        # A last child under a middle child under a last child mixes both kinds of prefix.
        text = to_csv([("T", None, "t"), ("A", "T", "a"), ("B", "A", "b"), ("C", "A", "c"),
                       ("D", "B", "d"), ("E", "D", "e")])
        self.assertEqual(tree_lines(text), [
            "T - t", "└─ A - a", "   ├─ B - b", "   │  └─ D - d", "   │     └─ E - e", "   └─ C - c"])

    def test_odd_ids_stay_distinct_text(self):
        text = "d,task,-1,neg\nd,subtask,0,-1,zero\nd,subtask,\u0660,-1,arabic zero"
        self.assertEqual(tree_lines(text), ["-1 - neg", "├─ 0 - zero", "└─ \u0660 - arabic zero"])

    def test_commas_only_and_space_after_quote(self):
        for bad in ("d,task,T1,a\n,,,\n", 'd,task,T1,"a, b" ,x'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                tree_lines(bad)

    def test_loop_beside_a_valid_tree(self):
        text = to_csv([("T", None, "t"), ("A", "T", "a"), ("X", "Y", "x"), ("Y", "X", "y"), ("Z", "X", "z")])
        for orphans in ("error", "root"):
            with self.assertRaises(ValueError):
                tree_lines(text, orphans=orphans)


if __name__ == "__main__":
    unittest.main()
