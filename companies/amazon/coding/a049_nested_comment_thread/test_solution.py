import contextlib
import copy
import io
import random
import unittest

from solution import (
    NestedComment,
    nested_comments,
    nested_lines,
    print_thread,
    thread_lines,
    thread_order,
)


def c(comment_id, parent, text=None, **extra):
    text = f"t{comment_id}" if text is None else text
    return {"id": comment_id, "parentCommentId": parent, "text": text, **extra}


EXAMPLE_1 = [
    c(4, 2, "Same here"),
    c(1, None, "How was the loop?"),
    c(2, 1, "Four rounds"),
    c(3, None, "Any system design?"),
    c(5, 1, "Mostly behavioral"),
    c(6, 3, "One round"),
]
EXAMPLE_1_LINES = [
    "How was the loop?",
    "  Four rounds",
    "    Same here",
    "  Mostly behavioral",
    "Any system design?",
    "  One round",
]
EXAMPLE_2 = [
    c(7, None, "First"),
    c(8, 99, "Reply to a missing comment"),
    c(9, 8, "Reply to 8"),
]


def brute_order(comments, orphans, key=None):
    """Sort comments by their path of (key, input position) from the top level.

    Return None when a ValueError is expected.
    """
    position = {comment["id"]: i for i, comment in enumerate(comments)}
    if len(position) != len(comments):
        return None
    rows = []
    for comment in comments:
        path, current, is_orphan = [], comment, False
        while True:
            i = position[current["id"]]
            path.append((key(current) if key else 0, i))
            if len(path) > len(comments):
                return None  # a loop
            parent = current["parentCommentId"]
            if parent is None:
                break
            if parent not in position:
                is_orphan = True
                break
            current = comments[position[parent]]
        if is_orphan and orphans == "error":
            return None
        if is_orphan and orphans == "skip":
            continue
        rows.append((path[::-1], comment["id"]))
    rows.sort()
    return [(len(path) - 1, cid) for path, cid in rows]


def flatten(roots):
    out, stack = [], [(0, node) for node in reversed(roots)]
    while stack:
        depth, node = stack.pop()
        out.append((depth, node.comment_id))
        stack.extend((depth + 1, reply) for reply in reversed(node.replies))
    return out


class Examples(unittest.TestCase):
    def test_example_1_both_forms(self):
        self.assertEqual(thread_lines(EXAMPLE_1), EXAMPLE_1_LINES)
        self.assertEqual(nested_lines(nested_comments(EXAMPLE_1)), EXAMPLE_1_LINES)

    def test_example_1_order(self):
        self.assertEqual(
            thread_order(EXAMPLE_1), [(0, 1), (1, 2), (2, 4), (1, 5), (0, 3), (1, 6)]
        )

    def test_example_2_policies(self):
        shown = ["First", "Reply to a missing comment", "  Reply to 8"]
        self.assertEqual(thread_lines(EXAMPLE_2), shown)
        self.assertEqual(nested_lines(nested_comments(EXAMPLE_2)), shown)
        self.assertEqual(thread_lines(EXAMPLE_2, orphans="skip"), ["First"])
        self.assertEqual(nested_lines(nested_comments(EXAMPLE_2, orphans="skip")), ["First"])
        for function in (thread_lines, nested_comments):
            with self.assertRaises(ValueError):
                function(EXAMPLE_2, orphans="error")

    def test_example_3_empty(self):
        self.assertEqual(thread_lines([]), [])
        self.assertEqual(thread_order([]), [])
        self.assertEqual(nested_comments([]), [])
        self.assertEqual(nested_lines([]), [])

    def test_example_4_loop(self):
        for policy in ("root", "skip", "error"):
            for function in (thread_lines, thread_order, nested_comments):
                with self.assertRaises(ValueError):
                    function([c(1, 2), c(2, 1)], orphans=policy)


class Printing(unittest.TestCase):
    def capture(self, *args, **kwargs):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            result = print_thread(*args, **kwargs)
        self.assertIsNone(result)
        return out.getvalue()

    def test_print(self):
        self.assertEqual(self.capture(EXAMPLE_1), "\n".join(EXAMPLE_1_LINES) + "\n")
        self.assertEqual(self.capture([]), "")

    def test_print_passes_options(self):
        data = [c(1, None), c(2, 1), c(3, 1), c(4, 77)]
        text = self.capture(data, indent="-", orphans="skip", sibling_key=lambda m: -m["id"])
        self.assertEqual(text, "t1\n-t3\n-t2\n")

    def test_bad_input_prints_nothing(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(ValueError):
            print_thread([c(1, None), c(2, 3), c(3, 2)])
        self.assertEqual(out.getvalue(), "")


class Rules(unittest.TestCase):
    def test_absent_parent_key_is_a_root(self):
        data = [{"id": 1, "text": "a"}, c(2, 1, "b")]
        self.assertEqual(thread_lines(data), ["a", "  b"])
        self.assertEqual(nested_lines(nested_comments(data)), ["a", "  b"])

    def test_zero_and_negative_ids_are_ordinary(self):
        data = [c(5, None), c(0, None), c(-1, 0), c(3, -1)]
        want = [(0, 5), (0, 0), (1, -1), (2, 3)]
        self.assertEqual(thread_order(data), want)
        self.assertEqual(flatten(nested_comments(data)), want)

    def test_zero_as_a_missing_parent(self):
        with self.assertRaises(ValueError):
            thread_order([c(1, 0)], orphans="error")
        with self.assertRaises(ValueError):
            nested_comments([c(1, 0)], orphans="error")

    def test_string_and_integer_ids_differ(self):
        data = [c(1, None), c("1", None), c("x", "1"), c("y", 1)]
        self.assertEqual(thread_order(data), [(0, 1), (1, "y"), (0, "1"), (1, "x")])

    def test_orphan_keeps_its_input_position(self):
        data = [c(1, None), c(2, 99), c(3, None)]
        self.assertEqual(thread_order(data), [(0, 1), (0, 2), (0, 3)])
        self.assertEqual(flatten(nested_comments(data)), [(0, 1), (0, 2), (0, 3)])

    def test_only_orphans_with_skip(self):
        data = [c(1, 99), c(2, 1), c(3, 2)]
        self.assertEqual(thread_order(data, orphans="skip"), [])
        self.assertEqual(nested_comments(data, orphans="skip"), [])

    def test_duplicate_ids(self):
        for data in ([c(1, None), c(1, None)], [c(1, None), c(2, 1), c(2, None)]):
            for function in (thread_lines, nested_comments):
                with self.assertRaises(ValueError):
                    function(data)

    def test_loops_beside_valid_comments(self):
        for loop in ([c(2, 2)], [c(2, 3), c(3, 4), c(4, 2), c(5, 4)]):
            for policy in ("root", "skip"):
                for function in (thread_lines, nested_comments):
                    with self.assertRaises(ValueError):
                        function([c(1, None), c(9, 99)] + loop, orphans=policy)

    def test_indent(self):
        data = [c(1, None), c(2, 1), c(3, 2)]
        self.assertEqual(thread_lines(data, indent="> "), ["t1", "> t2", "> > t3"])
        self.assertEqual(thread_lines(data, indent=""), ["t1", "t2", "t3"])
        self.assertEqual(nested_lines(nested_comments(data), indent="\t"), ["t1", "\tt2", "\t\tt3"])

    def test_text_is_kept_and_line_breaks_are_aligned(self):
        data = [c(1, None, ""), c(2, 1, " a\nb\n"), c(3, None, "x\ny")]
        want = ["", "   a\n  b\n  ", "x\ny"]
        self.assertEqual(thread_lines(data), want)
        self.assertEqual(nested_lines(nested_comments(data)), want)

    def test_sibling_key_and_ties(self):
        data = [
            c(1, None, votes=1), c(2, 1, votes=3), c(3, 1, votes=9),
            c(4, 1, votes=3), c(5, None, votes=8), c(6, 99, votes=8),
        ]
        want = [(0, 5), (0, 6), (0, 1), (1, 3), (1, 2), (1, 4)]
        self.assertEqual(thread_order(data, sibling_key=lambda m: -m["votes"]), want)

    def test_input_is_not_changed(self):
        data = copy.deepcopy(EXAMPLE_1)
        thread_lines(data, sibling_key=lambda m: -m["id"])
        nested_comments(data)
        self.assertEqual(data, EXAMPLE_1)

    def test_bad_entries(self):
        bad = [
            "text", None, {}, {"id": 1}, {"text": "a"}, c(None, None), c(True, None),
            c(1.0, None), c("", None), c([1], None), c(1, ""), c(1, False), c(1, 2.0),
            c(1, [2]), {"id": 1, "parentCommentId": None, "text": None},
            {"id": 1, "parentCommentId": None, "text": 5},
        ]
        for entry in bad:
            for function in (thread_lines, thread_order, nested_comments):
                with self.subTest(entry=entry, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function([entry])

    def test_bad_options(self):
        for function in (thread_lines, thread_order, print_thread, nested_comments):
            with self.assertRaises(ValueError):
                function([], orphans="drop")
        for function in (thread_lines, print_thread, nested_lines):
            with self.assertRaises(ValueError):
                function([], indent=2)


class Adversarial(unittest.TestCase):
    def test_digits_from_two_scripts_are_different_ids(self):
        # int() reads both strings as 1, but they are different ids.
        data = [c("1", None, "a"), c("\uff11", None, "b"), c(2, "\uff11", "c"), c(3, "1", "d")]
        want = [(0, "1"), (1, 3), (0, "\uff11"), (1, 2)]
        self.assertEqual(thread_order(data), want)
        self.assertEqual(flatten(nested_comments(data)), want)

    def test_one_pass_iterator_input(self):
        self.assertEqual(thread_lines(iter(EXAMPLE_1)), EXAMPLE_1_LINES)
        self.assertEqual(nested_lines(nested_comments(iter(EXAMPLE_1))), EXAMPLE_1_LINES)

    def test_skip_drops_a_deep_branch_and_keeps_its_neighbors(self):
        size = 20_000
        data = [c(0, None)] + [c(i, i - 1 if i > 1 else -5) for i in range(1, size)]
        data.append(c(size, 0))
        want = [(0, 0), (1, size)]
        self.assertEqual(thread_order(data, orphans="skip"), want)
        self.assertEqual(flatten(nested_comments(data, orphans="skip")), want)

    def test_very_long_loop(self):
        size = 50_000
        data = [c(i, (i + 1) % size) for i in range(size)]
        for function in (thread_order, nested_comments):
            with self.assertRaises(ValueError):
                function(data)


class Nested(unittest.TestCase):
    def test_fields(self):
        roots = nested_comments([c(2, 1, "b"), c(1, None, "a")])
        self.assertEqual(len(roots), 1)
        self.assertEqual((roots[0].comment_id, roots[0].text), (1, "a"))
        self.assertEqual([r.comment_id for r in roots[0].replies], [2])
        self.assertEqual(roots[0].replies[0].replies, [])

    def test_hand_made_objects(self):
        leaf = NestedComment(2, "b")
        root = NestedComment(1, "a", [leaf])
        self.assertEqual(nested_lines([root]), ["a", "  b"])
        leaf.replies.append(root)
        with self.assertRaises(ValueError):
            nested_lines([root])


class Large(unittest.TestCase):
    def test_deep_chain(self):
        n = 100_000
        # The replies come first in the input, so each one precedes its parent.
        data = [c(i, i - 1 if i else None) for i in range(n - 1, -1, -1)]
        want = [(i, i) for i in range(n)]
        self.assertEqual(thread_order(data), want)
        roots = nested_comments(data)
        self.assertEqual(flatten(roots), want)
        self.assertEqual(nested_lines(roots, indent="")[-1], f"t{n - 1}")
        self.assertIn("0", repr(roots[0]))

    def test_wide_thread(self):
        n = 100_000
        data = [c(0, None)] + [c(i, 0) for i in range(1, n)]
        self.assertEqual(thread_order(data), [(0, 0)] + [(1, i) for i in range(1, n)])


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(49)
        errors = valid = 0
        for _ in range(4000):
            n = rng.randint(0, 9)
            ids = rng.sample(range(-3, 12), n)
            data = []
            for i, cid in enumerate(ids):
                roll = rng.random()
                if roll < 0.25:
                    parent = None
                elif roll < 0.33:
                    parent = 50 + rng.randint(0, 2)
                elif roll < 0.36:
                    parent = rng.choice(ids)  # this can close a loop
                else:
                    parent = rng.choice(ids[:i]) if i else None
                data.append(c(cid, parent, votes=rng.randint(0, 2)))
            rng.shuffle(data)
            for policy in ("root", "skip", "error"):
                for key in (None, lambda m: m["votes"]):
                    want = brute_order(data, policy, key)
                    if want is None:
                        errors += 1
                        with self.assertRaises(ValueError):
                            thread_order(data, policy, key)
                        if key is None:
                            with self.assertRaises(ValueError):
                                nested_comments(data, policy)
                        continue
                    valid += 1
                    self.assertEqual(thread_order(data, policy, key), want)
                    lines = [". " * depth + f"t{cid}" for depth, cid in want]
                    self.assertEqual(thread_lines(data, ". ", policy, key), lines)
                    if key is None:
                        roots = nested_comments(data, policy)
                        self.assertEqual(flatten(roots), want)
                        self.assertEqual(nested_lines(roots, ". "), lines)
        self.assertGreater(errors, 500)
        self.assertGreater(valid, 5000)


if __name__ == "__main__":
    unittest.main()
