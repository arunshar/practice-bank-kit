"""Tests for f012. The reference below walks a program tree and never parses text."""
import random
import time
import unittest
from fractions import Fraction

from solution import Calculator, running_totals, total_with_precedence


# ------------------------------------------------------------ slow reference
# A program is a list of nodes: (op, "literal"), (op, [nodes]), ("CALL", name) or
# ("DEF", name, [nodes]). A function value is (body, scopes seen from its definition).

def render(node):
    if node[0] == "CALL":
        return f"CALL {node[1]}"
    if node[0] == "DEF":
        return f"DEF {node[1]} ({'; '.join(map(render, node[2]))})"
    if isinstance(node[1], list):
        return f"{node[0]} ({'; '.join(map(render, node[1]))})"
    return f"{node[0]} {node[1]}"


def check_unique(body):
    names = [n[1] for n in body if n[0] == "DEF"]
    if len(names) != len(set(names)):
        raise ValueError("duplicate")
    for n in body:
        if n[0] == "DEF":
            check_unique(n[2])


def slow_walk(nodes, x, scopes, active):
    for node in nodes:
        if node[0] == "DEF":
            continue
        if node[0] == "CALL":
            found = next((s[node[1]] for s in scopes if node[1] in s), None)
            if found is None or id(found[0]) in active:
                raise ValueError("undefined or recursive")
            x = slow_call(found, x, active)
            continue
        if isinstance(node[1], list):
            value = slow_walk(node[1], Fraction(0), scopes, active)
        else:
            value = Fraction(node[1])
        if node[0] == "ADD":
            x += value
        elif node[0] == "SUB":
            x -= value
        elif node[0] == "MULT":
            x *= value
        else:
            x /= value
    return x


def slow_call(function, x, active=frozenset()):
    body, outer = function
    local = {}
    scopes = [local] + outer
    for n in body:
        if n[0] == "DEF":
            local[n[1]] = (n[2], scopes)
    return slow_walk(body, x, scopes, active | {id(body)})


def outcome(action):
    try:
        return action()
    except (ValueError, ZeroDivisionError) as error:
        return type(error).__name__


def random_body(rng, depth, in_function):
    body = []
    for _ in range(rng.randint(0, 3)):
        roll = rng.random()
        if roll < 0.3:
            body.append(("CALL", rng.choice("fgh")))
        elif roll < 0.45 and in_function and depth:
            body.append(("DEF", rng.choice("fgh"), random_body(rng, depth - 1, True)))
        else:
            body.append(random_step(rng, depth))
    return body


def random_step(rng, depth):
    op = rng.choice(["ADD", "SUB", "MULT", "DIV"])
    if depth and rng.random() < 0.3:
        return (op, random_body(rng, depth - 1, False))
    return (op, rng.choice(["1", "2", "-3", "0.5", "+4", "7", "0"]))


# ------------------------------------------------------------ tests

class BaseProblem(unittest.TestCase):
    def test_source_commands(self):
        self.assertEqual(running_totals(["ADD 2", "SUB 5", "MULT 3", "DIV 4"]),
                         [2, -3, -9, Fraction(-9, 4)])

    def test_left_to_right(self):
        self.assertEqual(running_totals(["ADD 2", "ADD 3", "MULT 4"]), [2, 5, 20])

    def test_start_value(self):
        self.assertEqual(running_totals(["MULT 3", "MULT 4"]), [0, 0])
        self.assertEqual(running_totals(["MULT 3", "MULT 4"], start=1), [3, 12])

    def test_empty(self):
        self.assertEqual(running_totals([]), [])
        self.assertEqual(running_totals([], start=7), [])

    def test_exact_division(self):
        self.assertEqual(running_totals(["ADD 1", "DIV 3", "MULT 3"])[-1], 1)
        self.assertEqual(running_totals(["ADD 0.1", "ADD 0.2"])[-1], Fraction(3, 10))

    def test_signs_and_blanks(self):
        self.assertEqual(running_totals(["  ADD\t-2 ", "SUB +3", "ADD 007"]), [-2, -5, 2])

    def test_zero_divisor(self):
        for text in ("DIV 0", "DIV -0", "DIV 0.0"):
            with self.assertRaises(ZeroDivisionError):
                running_totals(["ADD 1", text])

    def test_malformed(self):
        bad = ["", " ", "ADD", "2", "ADD 2 3", "ADD2", "add 2", "POW 2", "ADD two", "ADD 1.",
               "ADD .5", "ADD 1e3", "ADD 1/2", "ADD 1_000", "ADD --1", "ADD - 1", "ADD \u0662",
               "ADD \u00b2", "ADD\u00a02", "ADD nan", "ADD inf", "ADD (ADD 1)", "CALL f", 5, None]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                running_totals([text])

    def test_bad_start(self):
        for start in (True, 1.5, "1", None):
            with self.subTest(start=start):
                self.assertRaises(ValueError, running_totals, [], start)
                self.assertRaises(ValueError, total_with_precedence, [], start)
                self.assertRaises(ValueError, Calculator, start)


class Precedence(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(total_with_precedence(["ADD 2", "ADD 3", "MULT 4"]), 14)
        self.assertEqual(total_with_precedence(["ADD 2", "SUB 6", "DIV 4", "MULT 3"]),
                         Fraction(-5, 2))
        self.assertEqual(total_with_precedence(["MULT 3", "ADD 1"], start=5), 16)
        self.assertEqual(total_with_precedence([], start=5), 5)

    def test_errors(self):
        self.assertRaises(ZeroDivisionError, total_with_precedence, ["ADD 1", "DIV 0"])
        self.assertRaises(ValueError, total_with_precedence, ["MOD 2"])

    def test_random_against_python_parser(self):
        rng = random.Random(12)
        signs = {"ADD": "+", "SUB": "-", "MULT": "*", "DIV": "/"}
        for _ in range(1000):
            start = rng.randint(-5, 5)
            pairs = [(rng.choice(list(signs)), rng.choice([-4, -1, 1, 2, 3, 9]))
                     for _ in range(rng.randint(0, 9))]
            text = f"Fraction({start})" + "".join(f"{signs[o]}Fraction({v})" for o, v in pairs)
            self.assertEqual(total_with_precedence([f"{o} {v}" for o, v in pairs], start),
                             eval(text))


class NestedOperands(unittest.TestCase):
    def test_nested(self):
        self.assertEqual(Calculator().run(["ADD 4", "MULT (ADD 2; ADD 3)"]), 20)
        self.assertEqual(Calculator().run(["ADD 10", "SUB (ADD 2; MULT (ADD 1; ADD 2))"]), 4)

    def test_operand_starts_at_zero_even_when_start_does_not(self):
        self.assertEqual(Calculator(1).run(["MULT (MULT 5)"]), 0)
        self.assertEqual(Calculator(1).run(["MULT (ADD 1; MULT 5)"]), 5)

    def test_empty_operand_is_zero(self):
        self.assertEqual(Calculator(9).run(["ADD ()"]), 9)
        self.assertRaises(ZeroDivisionError, Calculator(9).run, ["DIV ( )"])

    def test_zero_from_nested_operand(self):
        self.assertRaises(ZeroDivisionError, Calculator(9).run, ["DIV (ADD 2; SUB 2)"])

    def test_malformed(self):
        bad = ["", "ADD", "ADD (", "ADD (ADD 1", "ADD )", "ADD (ADD 1))", "ADD 1; ADD 2", "ADD 1;",
               "ADD (ADD 1;)", "ADD (;ADD 1)", "ADD (ADD 1 ADD 2)", "ADD (5)", "(ADD 1)", "ADD 1 2",
               "ADD (DEF f (ADD 1); CALL f)", "POW (ADD 1)", 3]
        for text in bad:
            with self.subTest(text=text):
                self.assertRaises(ValueError, Calculator().execute, text)

    def test_deep_operand(self):
        n = 20_000
        self.assertEqual(Calculator().execute("ADD (" * n + "ADD 1" + ")" * n), 1)


class Functions(unittest.TestCase):
    def test_define_and_call(self):
        c = Calculator()
        self.assertEqual(c.execute("DEF step (ADD 1; MULT 2)"), 0)
        self.assertEqual(c.execute("CALL step"), 2)
        self.assertEqual(c.execute("CALL step"), 6)
        self.assertEqual(c.total, 6)

    def test_functions_call_functions(self):
        c = Calculator(3)
        c.run(["DEF inc (ADD 1)", "DEF twice (CALL inc; CALL inc)", "DEF mix (CALL twice; MULT 10)"])
        self.assertEqual(c.execute("CALL mix"), 50)

    def test_call_inside_operand(self):
        c = Calculator(3)
        c.run(["DEF five (ADD 5)", "DEF scale (MULT (CALL five; SUB 1))"])
        self.assertEqual(c.execute("CALL scale"), 12)
        self.assertEqual(c.execute("SUB (CALL five)"), 7)

    def test_body_may_name_a_later_function(self):
        c = Calculator()
        c.execute("DEF a (CALL b)")
        self.assertRaises(ValueError, c.execute, "CALL a")
        c.execute("DEF b (ADD 5)")
        self.assertEqual(c.execute("CALL a"), 5)

    def test_undefined(self):
        self.assertRaises(ValueError, Calculator().execute, "CALL ghost")
        self.assertRaises(ValueError, Calculator().evaluate, "ghost", 1)

    def test_recursion_is_rejected(self):
        for program in (["DEF f (CALL f)"], ["DEF f (CALL g)", "DEF g (ADD 1; CALL f)"],
                        ["DEF f (ADD (CALL f))"], ["DEF f (DEF g (CALL f); CALL g)"]):
            c = Calculator(4)
            c.run(program)
            for _ in range(2):   # the second try must fail in the same way
                self.assertRaises(ValueError, c.execute, "CALL f")
            self.assertEqual(c.total, 4)

    def test_redefinition_is_rejected(self):
        c = Calculator()
        c.execute("DEF f (ADD 1)")
        self.assertRaises(ValueError, c.execute, "DEF f (ADD 2)")
        self.assertEqual(c.execute("CALL f"), 1)
        self.assertRaises(ValueError, c.execute, "DEF g (DEF h (); DEF h ())")
        self.assertRaises(ValueError, c.execute, "CALL g")

    def test_names(self):
        for name in ("ADD", "CALL", "DEF", "1f", "a-b", "\u00e9", "("):
            with self.subTest(name=name):
                self.assertRaises(ValueError, Calculator().execute, f"DEF {name} (ADD 1)")
        c = Calculator()
        c.run(["DEF _a1(ADD 1)", "DEF _A1(ADD 2)"])
        self.assertEqual(c.execute("CALL _a1"), 1)

    def test_malformed_definitions(self):
        for text in ("DEF", "DEF f", "DEF f ADD 1", "DEF f (ADD 1", "DEF f (ADD 1) x", "CALL",
                     "CALL f g", "CALL (ADD 1)", "DEF f (ADD x)", "DEF f (POW 2)"):
            with self.subTest(text=text):
                self.assertRaises(ValueError, Calculator().execute, text)

    def test_empty_function_is_identity(self):
        c = Calculator(8)
        self.assertEqual(c.run(["DEF same ()", "CALL same"]), 8)

    def test_zero_divisor_only_matters_when_called(self):
        c = Calculator(8)
        self.assertEqual(c.run(["DEF bad (ADD 1; DIV 0)", "ADD 1"]), 9)
        self.assertRaises(ZeroDivisionError, c.execute, "CALL bad")
        self.assertEqual(c.total, 9)

    def test_failed_command_keeps_total(self):
        c = Calculator(8)
        self.assertRaises(ValueError, c.run, ["ADD 1", "ADD (ADD 1; CALL ghost)"])
        self.assertEqual(c.total, 9)

    def test_evaluate_leaves_total_alone(self):
        c = Calculator(5)
        c.execute("DEF f (SUB 1; DIV 2)")
        self.assertEqual([c.evaluate("f", x) for x in (1, 2, Fraction(1, 2))],
                         [0, Fraction(1, 2), Fraction(-1, 4)])
        self.assertEqual(c.total, 5)
        for value in (True, 0.5, "1"):
            self.assertRaises(ValueError, c.evaluate, "f", value)


class NestedDefinitions(unittest.TestCase):
    def test_inner_function(self):
        c = Calculator(2)
        c.execute("DEF outer (DEF inner (MULT 3); CALL inner; ADD 1; CALL inner)")
        self.assertEqual(c.execute("CALL outer"), 21)
        self.assertRaises(ValueError, c.execute, "CALL inner")

    def test_inner_shadows_outer(self):
        c = Calculator()
        c.run(["DEF f (ADD 1)", "DEF g (DEF f (ADD 100); CALL f)", "DEF h (CALL g; CALL f)"])
        self.assertEqual(c.execute("CALL h"), 101)

    def test_scope_is_where_the_text_stands(self):
        # g calls the f that is visible at g's own definition, not the caller's f.
        c = Calculator()
        c.run(["DEF f (ADD 1)", "DEF g (CALL f)", "DEF h (DEF f (ADD 100); CALL g)"])
        self.assertEqual(c.execute("CALL h"), 1)

    def test_body_definitions_come_first(self):
        c = Calculator()
        c.run(["DEF f (ADD 1)", "DEF g (CALL f; DEF f (ADD 100))"])
        self.assertEqual(c.execute("CALL g"), 100)

    def test_inner_reached_from_operand(self):
        c = Calculator(2)
        c.execute("DEF g (DEF k (ADD 7); MULT (CALL k))")
        self.assertEqual(c.execute("CALL g"), 14)

    def test_deep_definitions(self):
        n = 20_000
        c = Calculator()
        c.execute("DEF f (" * n + "ADD 1" + "); CALL f" * (n - 1) + ")")
        self.assertEqual(c.execute("CALL f"), 1)


class Scale(unittest.TestCase):
    def test_doubling_chain(self):
        # The last call stands for 2**3000 additions, so expansion cannot finish.
        n = 3000
        c = Calculator()
        c.execute("DEF f0 (ADD 1)")
        for i in range(1, n + 1):
            c.execute(f"DEF f{i} (CALL f{i - 1}; CALL f{i - 1})")
        self.assertEqual(c.execute(f"CALL f{n}"), 2 ** n)

    def test_many_calls_of_a_long_function(self):
        c = Calculator()
        c.execute("DEF f (" + "; ".join(["ADD 1", "SUB 1"] * 5000 + ["ADD 1"]) + ")")
        begin = time.perf_counter()
        for x in range(5000):
            self.assertEqual(c.evaluate("f", x), x + 1)
        self.assertLess(time.perf_counter() - begin, 3)


class RandomPrograms(unittest.TestCase):
    def test_against_tree_walk(self):
        rng = random.Random(2026)
        seen = {"value": 0, "ValueError": 0, "ZeroDivisionError": 0}
        for _ in range(4000):
            start = rng.randint(-3, 3)
            calc, x, top = Calculator(start), Fraction(start), {}
            for _ in range(rng.randint(1, 8)):
                roll = rng.random()
                if roll < 0.45:
                    node = ("DEF", rng.choice("fgh"), random_body(rng, 2, True))
                elif roll < 0.8:
                    node = ("CALL", rng.choice("fgh"))
                else:
                    node = random_step(rng, 2)

                def slow():
                    if node[0] != "DEF":
                        return slow_walk([node], x, [top], frozenset())
                    check_unique(node[2])
                    if node[1] in top:
                        raise ValueError("duplicate")
                    top[node[1]] = (node[2], [top])
                    return x

                want = outcome(slow)
                self.assertEqual(outcome(lambda: calc.execute(render(node))), want, render(node))
                if isinstance(want, str):
                    seen[want] += 1
                else:
                    x = want
                    seen["value"] += 1
                self.assertEqual(calc.total, x)
        self.assertGreater(min(seen.values()), 200)


class Adversarial(unittest.TestCase):
    def test_call_that_failed_deep_down_works_after_the_missing_definition(self):
        # The failed try must not leave a partial result in any of the callers.
        c = Calculator(3)
        n = 5000
        for i in range(n, 0, -1):
            c.execute(f"DEF f{i} (ADD 1; CALL f{i - 1}; SUB 1)")
        self.assertRaises(ValueError, c.execute, f"CALL f{n}")
        self.assertEqual(c.total, 3)
        c.execute("DEF f0 (MULT 2)")
        self.assertEqual(c.evaluate("f1", 3), 7)
        self.assertEqual(c.execute(f"CALL f{n}"), 2 * (3 + n) - n)

    def test_zero_factor_does_not_hide_a_later_error(self):
        c = Calculator(6)
        c.run(["DEF wipe (MULT 0)", "DEF bad (CALL wipe; DIV (CALL wipe))"])
        self.assertRaises(ZeroDivisionError, c.execute, "CALL bad")
        self.assertRaises(ZeroDivisionError, c.execute, "MULT (MULT 0; DIV 0)")
        self.assertEqual(c.total, 6)
        self.assertEqual(c.execute("CALL wipe"), 0)

    def test_precedence_with_zero_and_negative_factors(self):
        self.assertEqual(total_with_precedence(["ADD 5", "MULT 0", "SUB 2", "MULT -3"], 4), 10)


if __name__ == "__main__":
    unittest.main()
