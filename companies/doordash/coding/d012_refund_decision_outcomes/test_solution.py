import random
import unittest

from solution import Leaf, RefundRules, Check, compare, parse_node, parse_request, parse_value, solve

SAMPLE = """5 3
I is_late == true 2 3
L FULL_REFUND
I missing_items >= 2 4 5
L PARTIAL_REFUND
L NO_REFUND
2 is_late=true missing_items=0
2 is_late=false missing_items=3
2 is_late=false missing_items=1
"""


def refund_nodes():
    return [
        Check("is_late", "==", True, 2, 3),
        Leaf("FULL_REFUND"),
        Check("missing_items", ">=", 2, 4, 5),
        Leaf("PARTIAL_REFUND"),
        Leaf("NO_REFUND"),
    ]


def one_test(op, value):
    return RefundRules([Check("x", op, value, 2, 3), Leaf("YES"), Leaf("NO")])


def chain(tests):
    """A path of tests. Check i sends a true outcome to leaf HIT_i, and the end leaf is END."""
    nodes = []
    for i, (field, op, value) in enumerate(tests):
        nodes.append(Check(field, op, value, 2 * i + 2, 2 * i + 3))
        nodes.append(Leaf(f"HIT_{i}"))
    return nodes + [Leaf("END")]


def brute_compare(a, op, b):
    """Independent rule: tag each value with its type name, then compare the tags too."""
    if op in ("==", "!="):
        equal = (type(a).__name__, str(a)) == (type(b).__name__, str(b))
        return equal is (op == "==")
    if type(a) is not int or type(b) is not int:
        raise ValueError
    return {"<": a - b < 0, "<=": a - b <= 0, ">": a - b > 0, ">=": a - b >= 0}[op]


def brute_decide(nodes, request):
    """List every root-to-leaf path as a rule, then try the rules one by one."""
    paths = [(1, [])]
    matches = []
    while paths:
        node_id, demands = paths.pop()
        node = nodes[node_id - 1]
        if isinstance(node, Leaf):
            if all(brute_compare(request[f], op, v) is want for f, op, v, want in demands):
                matches.append(node.result)
        else:
            key = (node.field, node.op, node.value)
            paths.append((node.left, demands + [key + (True,)]))
            paths.append((node.right, demands + [key + (False,)]))
    assert len(matches) == 1
    return matches[0]


INT_FIELDS = ["a", "b"]
ANY_FIELDS = ["c", "d"]
ANY_VALUES = [True, False, 0, 1, -1, 2, "US", "VIP", "True"]


def random_nodes(rng, test_count, lean):
    """Grow a random full binary tree, then shuffle all ids except the root."""
    kids = {0: None}
    leaves = [0]
    for _ in range(test_count):
        where = len(leaves) - 1 if rng.random() < lean else rng.randrange(len(leaves))
        parent = leaves.pop(where)
        new = [len(kids), len(kids) + 1]
        kids[parent] = tuple(new)
        kids[new[0]] = kids[new[1]] = None
        rng.shuffle(new)
        leaves += new
    ids = list(range(2, len(kids) + 1))
    rng.shuffle(ids)
    ids = [1] + ids
    nodes = [None] * len(kids)
    for old, pair in kids.items():
        if pair is None:
            nodes[ids[old] - 1] = Leaf(f"R{old}")
            continue
        if rng.random() < 0.6:
            field, op = rng.choice(INT_FIELDS), rng.choice(["==", "!=", "<", "<=", ">", ">="])
            value = rng.randint(-4, 4)
        else:
            field, op = rng.choice(ANY_FIELDS), rng.choice(["==", "!="])
            value = rng.choice(ANY_VALUES)
        nodes[ids[old] - 1] = Check(field, op, value, ids[pair[0]], ids[pair[1]])
    return nodes


def random_request(rng):
    request = {f: rng.randint(-5, 5) for f in INT_FIELDS}
    request.update({f: rng.choice(ANY_VALUES) for f in ANY_FIELDS})
    return request


class ParsingTests(unittest.TestCase):
    def test_values(self):
        cases = {"true": True, "false": False, "10": 10, "-7": -7, "0": 0, "-0": 0, "007": 7,
                 "US": "US", "True": "True", "-": "-", "+5": "+5", "1.5": "1.5", "": "",
                 "--1": "--1", "1_0": "1_0", "\u0663": "\u0663", "\u00b2": "\u00b2"}
        for text, expected in cases.items():
            with self.subTest(text=text):
                got = parse_value(text)
                self.assertEqual(got, expected)
                self.assertIs(type(got), type(expected))

    def test_nodes(self):
        self.assertEqual(parse_node("L ESCALATE"), Leaf("ESCALATE"))
        self.assertEqual(parse_node("I order_value > 50 2 3"), Check("order_value", ">", 50, 2, 3))

    def test_bad_nodes(self):
        for line in ["", "L", "L A B", "X A", "I x == 1 2", "I x == 1 -2 3", "I x == 1 2 y"]:
            with self.subTest(line=line), self.assertRaises(ValueError):
                parse_node(line)

    def test_requests(self):
        self.assertEqual(parse_request("3 a=1 b=US c=true"), {"a": 1, "b": "US", "c": True})
        self.assertEqual(parse_request("2 note=x=y empty="), {"note": "x=y", "empty": ""})
        self.assertEqual(parse_request("0"), {})

    def test_bad_requests(self):
        for line in ["", "2 a=1", "1 a=1 b=2", "1 a", "1 =3", "2 a=1 a=2", "-1 a=1", "x a=1"]:
            with self.subTest(line=line), self.assertRaises(ValueError):
                parse_request(line)


class CompareTests(unittest.TestCase):
    def test_ordering_at_the_boundary(self):
        table = {"<": (True, False, False), "<=": (True, True, False), ">": (False, False, True),
                 ">=": (False, True, True), "==": (False, True, False), "!=": (True, False, True)}
        for op, expected in table.items():
            with self.subTest(op=op):
                self.assertEqual(tuple(compare(v, op, 2) for v in (1, 2, 3)), expected)

    def test_types_never_mix(self):
        for a, b in [(True, 1), (False, 0), (1, "1"), ("true", True)]:
            with self.subTest(a=a, b=b):
                self.assertIs(compare(a, "==", b), False)
                self.assertIs(compare(a, "!=", b), True)
                self.assertIs(compare(b, "==", a), False)

    def test_errors(self):
        for a, op, b in [("US", "<", 3), (True, ">=", 0), (3, ">", "US"), (1, ">", False), (1, "=", 1)]:
            with self.subTest(a=a, op=op, b=b), self.assertRaises(ValueError):
                compare(a, op, b)


class DecideTests(unittest.TestCase):
    def test_sample(self):
        self.assertEqual(solve(SAMPLE), "FULL_REFUND\nPARTIAL_REFUND\nNO_REFUND")

    def test_sample_with_windows_line_ends(self):
        self.assertEqual(solve(SAMPLE.replace("\n", "\r\n")), "FULL_REFUND\nPARTIAL_REFUND\nNO_REFUND")

    def test_order_value_example(self):
        text = ("5 4\nI country == US 3 2\nL ESCALATE\nI order_value > 50 5 4\nL NO_REFUND\nL FULL_REFUND\n"
                "2 country=US order_value=50\n2 country=US order_value=51\n"
                "2 order_value=99 country=CA\n2 country=US order_value=-5")
        self.assertEqual(solve(text).split("\n"), ["NO_REFUND", "FULL_REFUND", "ESCALATE", "NO_REFUND"])

    def test_single_leaf(self):
        self.assertEqual(solve("1 2\nL ESCALATE\n1 a=1\n1 b=2\n"), "ESCALATE\nESCALATE")
        self.assertEqual(RefundRules([Leaf("A")]).decide_all([{}, {"x": 1}]), ["A", "A"])

    def test_both_evaluators_at_the_boundary(self):
        for op in ["==", "!=", "<", "<=", ">", ">="]:
            rules = one_test(op, 2)
            requests = [{"x": v} for v in (1, 2, 3)]
            expected = ["YES" if brute_compare(r["x"], op, 2) else "NO" for r in requests]
            with self.subTest(op=op):
                self.assertEqual([rules.decide(r) for r in requests], expected)
                self.assertEqual(rules.decide_all(requests), expected)

    def test_boolean_is_not_one(self):
        rules = one_test("==", 1)
        self.assertEqual(rules.decide({"x": True}), "NO")
        self.assertEqual(rules.decide_all([{"x": True}, {"x": 1}]), ["NO", "YES"])

    def test_thresholds_that_leave_one_value(self):
        # Only x == 3 gets through both checks, for each way to write them.
        for low, high in [((">", 2), ("<", 4)), ((">=", 3), ("<=", 3)), ((">", 2), ("<=", 3))]:
            rules = RefundRules([Check("x", *low, 2, 3), Check("x", *high, 4, 5),
                                 Leaf("LOW"), Leaf("ONLY"), Leaf("HIGH")])
            requests = [{"x": v} for v in (2, 3, 4)]
            with self.subTest(low=low, high=high):
                self.assertEqual([rules.decide(r) for r in requests], ["LOW", "ONLY", "HIGH"])
                self.assertEqual(rules.decide_all(requests), ["LOW", "ONLY", "HIGH"])

    def test_same_check_twice_on_one_path(self):
        # The second check repeats the first, so its false side can never be reached.
        rules = RefundRules([Check("x", "==", "\u00e9", 2, 3), Check("x", "==", "\u00e9", 4, 5),
                             Leaf("OTHER"), Leaf("SAME"), Leaf("NEVER")])
        requests = [{"x": v} for v in ("\u00e9", "e", "", True, 0)]
        expected = ["SAME"] + ["OTHER"] * 4
        self.assertEqual([rules.decide(r) for r in requests], expected)
        self.assertEqual(rules.decide_all(requests), expected)

    def test_explain(self):
        rules = RefundRules(refund_nodes())
        self.assertEqual(rules.explain({"is_late": False, "missing_items": 2}),
                         ("PARTIAL_REFUND", [(1, False), (3, True)]))
        self.assertEqual(rules.explain({"is_late": True}), ("FULL_REFUND", [(1, True)]))
        self.assertEqual(RefundRules([Leaf("A")]).explain({}), ("A", []))

    def test_no_requests(self):
        self.assertEqual(solve("1 0\nL A\n"), "")
        self.assertEqual(RefundRules(refund_nodes()).decide_all([]), [])


class ErrorTests(unittest.TestCase):
    def test_bad_trees(self):
        a, b = Leaf("A"), Leaf("B")
        bad = {
            "no nodes": [],
            "child zero": [Check("x", "==", 1, 0, 2), a, b],
            "negative child": [Check("x", "==", 1, -1, 2), a, b],
            "child past the end": [Check("x", "==", 1, 2, 4), a, b],
            "root as child": [Check("x", "==", 1, 1, 2), a],
            "shared child": [Check("x", "==", 1, 2, 2), a],
            "unreachable leaf": [a, b],
            "detached loop": [a, Check("x", "==", 1, 3, 4), Check("x", "==", 2, 2, 5), a, b],
            "unknown operator": [Check("x", "~", 1, 2, 3), a, b],
            "ordering on text": [Check("x", "<", "US", 2, 3), a, b],
            "ordering on boolean": [Check("x", "<", True, 2, 3), a, b],
        }
        for name, nodes in bad.items():
            with self.subTest(name=name), self.assertRaises(ValueError):
                RefundRules(nodes)

    def test_bad_input_text(self):
        for text in ["", "5\n", "a 1\nL A\n1 x=1", "1 2\nL A\n1 x=1", "1 1\nL A\n1 x=1\n1 x=2", "0 1\n1 x=1"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)

    def test_missing_field_matters_only_when_tested(self):
        rules = RefundRules(refund_nodes())
        self.assertEqual(rules.decide({"is_late": True}), "FULL_REFUND")
        self.assertEqual(rules.decide_all([{"is_late": True}]), ["FULL_REFUND"])
        for call in (rules.decide, rules.explain, lambda r: rules.decide_all([r])):
            with self.assertRaises(ValueError):
                call({"is_late": False})

    def test_wrong_type_for_ordering(self):
        rules = RefundRules(refund_nodes())
        for value in ["three", True]:
            request = {"is_late": False, "missing_items": value}
            for call in (rules.decide, lambda r: rules.decide_all([r])):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    call(request)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(12)
        for round_number in range(400):
            nodes = random_nodes(rng, rng.randint(0, 25), rng.choice([0.0, 0.5, 0.95]))
            rules = RefundRules(nodes)
            requests = [random_request(rng) for _ in range(12)]
            expected = [brute_decide(nodes, r) for r in requests]
            self.assertEqual([rules.decide(r) for r in requests], expected, round_number)
            self.assertEqual([rules.explain(r)[0] for r in requests], expected, round_number)
            self.assertEqual(rules.decide_all(requests), expected, round_number)

    def test_bad_requests_fail_the_same_way(self):
        """Drop fields or break types, and check that both evaluators agree on result or error."""
        def outcome(call):
            try:
                return call()
            except ValueError:
                return "ValueError"

        rng = random.Random(34)
        failures = 0
        for _ in range(400):
            rules = RefundRules(random_nodes(rng, rng.randint(1, 20), 0.6))
            for _ in range(8):
                request = random_request(rng)
                if rng.random() < 0.5:
                    del request[rng.choice(list(request))]
                else:
                    request[rng.choice(INT_FIELDS)] = rng.choice(["US", True, False])
                one = outcome(lambda: rules.decide(request))
                failures += one == "ValueError"
                self.assertEqual(outcome(lambda: rules.decide_all([request])[0]), one)
        self.assertGreater(failures, 100)


class DeepTests(unittest.TestCase):
    HEIGHT = 10_000

    def test_equality_chain(self):
        rules = RefundRules(chain([("x", "==", i) for i in range(self.HEIGHT)]))
        requests = [{"x": 0}, {"x": 5000}, {"x": self.HEIGHT - 1}, {"x": self.HEIGHT}, {"x": -1}]
        expected = ["HIT_0", "HIT_5000", f"HIT_{self.HEIGHT - 1}", "END", "END"]
        self.assertEqual([rules.decide(r) for r in requests], expected)
        self.assertEqual(rules.decide_all(requests), expected)

    def test_many_requests_on_a_deep_chain(self):
        # 20,000 requests that all go to the bottom: 2 * 10^8 steps for a plain walk.
        rules = RefundRules(chain([("x", ">", 2 * self.HEIGHT - i) for i in range(self.HEIGHT)]))
        values = [self.HEIGHT + 1 + i % 3 for i in range(20_000)]
        expected = ["END" if v <= self.HEIGHT + 1 else f"HIT_{2 * self.HEIGHT - v + 1}" for v in values]
        self.assertEqual(rules.decide_all([{"x": v} for v in values]), expected)


if __name__ == "__main__":
    unittest.main()
