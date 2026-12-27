"""Tests for g015. Run: practicebank test g015 --target solution"""

import random
import sys
import unittest

from solution import (
    AND,
    NOT,
    OR,
    XOR,
    DynamicBooleanTree,
    Node,
    evaluate,
    flip_results,
    flip_results_brute,
    flip_results_from_string,
    flip_results_path,
    leaf,
    parse_expression,
)

T, F = True, False
SOLVERS = (flip_results, flip_results_path, flip_results_brute)


# --- Independent brute force, written here and not imported ----------------
def ref_eval(node):
    if node.op == "LEAF":
        return node.value
    if node.op == "NOT":
        return not ref_eval(node.left)
    a, b = ref_eval(node.left), ref_eval(node.right)
    return {"AND": a and b, "OR": a or b, "XOR": a != b}[node.op]


def ref_leaves(node, acc):
    if node.op == "LEAF":
        acc.append(node)
    else:
        ref_leaves(node.left, acc)
        if node.right is not None:
            ref_leaves(node.right, acc)
    return acc


def ref_flips(root):
    if root is None:
        return []
    out = []
    for lf in ref_leaves(root, []):
        lf.value = not lf.value
        out.append(ref_eval(root))
        lf.value = not lf.value
    return out


def random_tree(rng, n_leaves):
    """Build a random valid tree with n_leaves leaves and some NOT nodes."""
    nodes = [leaf(rng.random() < 0.5) for _ in range(n_leaves)]
    while len(nodes) > 1:
        if rng.random() < 0.25:
            k = rng.randrange(len(nodes))
            nodes[k] = NOT(nodes[k])
            continue
        i = rng.randrange(len(nodes) - 1)
        op = rng.choice(("AND", "OR", "XOR"))
        nodes[i : i + 2] = [Node(op, nodes[i], nodes[i + 1])]
    if rng.random() < 0.3:
        nodes[0] = NOT(nodes[0])
    return nodes[0]


def snapshot(root):
    return [lf.value for lf in ref_leaves(root, [])]


class TestExamples(unittest.TestCase):
    def example_tree(self):
        # XOR(OR(False, True), AND(True, NOT(True))) from the record.
        return XOR(OR(leaf(F), leaf(T)), AND(leaf(T), NOT(leaf(T))))

    def test_record_example_value(self):
        self.assertIs(evaluate(self.example_tree()), True)

    def test_record_example_flips(self):
        for solver in SOLVERS:
            with self.subTest(solver=solver.__name__):
                self.assertEqual(solver(self.example_tree()), [T, F, T, F])

    def test_record_example_string(self):
        text = "XOR(OR(False, True), AND(True, NOT(True)))"
        self.assertEqual(flip_results_from_string(text), [T, F, T, F])

    def test_leaves_restored(self):
        root = self.example_tree()
        before = snapshot(root)
        for solver in SOLVERS:
            solver(root)
            self.assertEqual(snapshot(root), before)


class TestEdgeCases(unittest.TestCase):
    def test_empty(self):
        for solver in SOLVERS:
            self.assertEqual(solver(None), [])
        self.assertIsNone(evaluate(None))
        self.assertIsNone(parse_expression("   "))

    def test_single_leaf(self):
        for solver in SOLVERS:
            self.assertEqual(solver(leaf(T)), [F])
            self.assertEqual(solver(leaf(F)), [T])

    def test_not_chain(self):
        root = NOT(NOT(NOT(leaf(T))))
        for solver in SOLVERS:
            self.assertEqual(solver(root), [T])

    def test_and_blocks(self):
        # AND(F, F): neither single flip changes the root.
        for solver in SOLVERS:
            self.assertEqual(solver(AND(leaf(F), leaf(F))), [F, F])
            self.assertEqual(solver(AND(leaf(T), leaf(T))), [F, F])
            self.assertEqual(solver(AND(leaf(T), leaf(F))), [F, T])

    def test_or_blocks(self):
        for solver in SOLVERS:
            self.assertEqual(solver(OR(leaf(T), leaf(T))), [T, T])
            self.assertEqual(solver(OR(leaf(F), leaf(F))), [T, T])
            self.assertEqual(solver(OR(leaf(T), leaf(F))), [F, T])

    def test_xor_always_passes(self):
        root = XOR(XOR(leaf(T), leaf(T)), leaf(F))
        for solver in SOLVERS:
            self.assertEqual(solver(root), [T, T, T])

    def test_deep_skewed_tree_no_recursion_error(self):
        depth = sys.getrecursionlimit() * 3
        node = leaf(T)
        for k in range(depth):
            node = XOR(node, leaf(F)) if k % 2 else NOT(node)
        res = flip_results(node)
        base = evaluate(node)
        self.assertEqual(len(res), depth // 2 + 1)
        self.assertTrue(all(r == (not base) for r in res))  # XOR/NOT always pass
        self.assertEqual(flip_results_path(node), res)

    def test_parser_case_and_aliases(self):
        root = parse_expression("and(t, Or(0, 1))")
        self.assertIs(evaluate(root), True)
        self.assertEqual(flip_results(root), [F, T, F])

    def test_parser_errors(self):
        for bad in ("AND(True)", "NOT(True, False)", "AND(True, False", "True)",
                    "FOO(True)", "True False", "AND True, False)", "AND(,True)"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    parse_expression(bad)

    def test_invalid_tree_rejected(self):
        with self.assertRaises(ValueError):
            flip_results(Node("AND", leaf(T)))
        with self.assertRaises(ValueError):
            flip_results(Node("NOT", leaf(T), leaf(F)))
        with self.assertRaises(ValueError):
            flip_results(Node("NAND", leaf(T), leaf(F)))


class TestAdversarial(unittest.TestCase):
    def test_block_below_xor_chain(self):
        # An AND with a False sibling stops every flip in the left subtree,
        # even though XOR nodes above would pass any change.
        blocked = AND(OR(leaf(T), leaf(F)), leaf(F))
        root = XOR(XOR(blocked, leaf(T)), leaf(F))
        base = evaluate(root)
        want = [base, base, not base, not base, not base]
        for solver in SOLVERS:
            with self.subTest(solver=solver.__name__):
                self.assertEqual(solver(root), want)

    def test_same_value_leaves_keep_order(self):
        # Leaves with equal values must still map to their own positions.
        root = OR(AND(leaf(T), leaf(T)), AND(leaf(T), leaf(F)))
        for solver in SOLVERS:
            self.assertEqual(solver(root), [F, F, T, T])

    def test_large_balanced_tree(self):
        level = [leaf(i % 3 == 0) for i in range(1 << 14)]
        ops = ("AND", "OR", "XOR")
        k = 0
        while len(level) > 1:
            level = [Node(ops[(k + j) % 3], level[2 * j], level[2 * j + 1]) for j in range(len(level) // 2)]
            k += 1
        root = level[0]
        self.assertEqual(flip_results(root), flip_results_path(root))
        self.assertEqual(len(flip_results(root)), 1 << 14)


class TestDynamic(unittest.TestCase):
    def test_permanent_flips(self):
        root = XOR(OR(leaf(F), leaf(T)), AND(leaf(T), NOT(leaf(T))))
        dyn = DynamicBooleanTree(root)
        self.assertIs(dyn.root_value(), True)
        self.assertIs(dyn.flip(1), False)  # OR(F, F) = F, XOR(F, F) = F
        self.assertIs(dyn.flip(3), True)   # AND(T, T) = T, XOR(F, T) = T
        self.assertIs(dyn.flip(1), False)  # OR back to T, XOR(T, T) = F
        self.assertEqual(ref_eval(root), dyn.root_value())

    def test_random_dynamic_matches_reference(self):
        rng = random.Random(15)
        for _ in range(100):
            root = random_tree(rng, rng.randint(1, 30))
            dyn = DynamicBooleanTree(root)
            n = len(dyn.leaves)
            for _ in range(20):
                got = dyn.flip(rng.randrange(n))
                self.assertEqual(got, ref_eval(root))


class TestRandomized(unittest.TestCase):
    def test_against_reference(self):
        rng = random.Random(2026)
        for trial in range(400):
            root = random_tree(rng, rng.randint(1, 40))
            want = ref_flips(root)
            for solver in SOLVERS:
                with self.subTest(trial=trial, solver=solver.__name__):
                    self.assertEqual(solver(root), want)

    def test_large_tree_fast(self):
        rng = random.Random(7)
        root = random_tree(rng, 20000)
        self.assertEqual(flip_results(root), flip_results_path(root))


if __name__ == "__main__":
    unittest.main()
