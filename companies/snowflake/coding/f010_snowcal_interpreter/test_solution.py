import random
import unittest

from solution import (
    SnowCalSession,
    run_program,
    run_program_int64,
    run_program_modulo,
)


def simulate(program):
    """Execute every line literally, one step at a time (valid programs only)."""
    main, bodies = [], {}
    target = main
    for line in program:
        word, _, argument = line.partition(" ")
        if word == "FUN":
            target = bodies[argument] = []
        elif word == "END":
            target = main
        else:
            target.append((word, argument))
    x = 0
    stack = [iter(main)]
    while stack:
        step = next(stack[-1], None)
        if step is None:
            stack.pop()
        elif step[0] == "INV":
            stack.append(iter(bodies[step[1]]))
        elif step[0] == "ADD":
            x += int(step[1])
        else:
            x *= int(step[1])
    return x


def random_program(rng, in_order):
    """Build a valid program without call cycles.

    With in_order, every definition comes before all lines that call it.
    """
    names = [f"F{i}" for i in range(rng.randint(0, 5))]

    def lines(count, callable_names):
        out = []
        for _ in range(count):
            kind = rng.choice(["ADD", "MUL", "INV"])
            if kind == "INV" and callable_names:
                out.append("INV " + rng.choice(callable_names))
            else:
                out.append(f"{'MUL' if kind == 'MUL' else 'ADD'} {rng.randint(-4, 4)}")
        return out

    blocks = []
    for i, name in enumerate(names):
        body = lines(rng.randint(0, 4), names[:i])
        blocks.append([f"FUN {name}", *body, "END"])
    main = [[line] for line in lines(rng.randint(0, 8), names)]
    pieces = blocks + main
    if not in_order:
        rng.shuffle(pieces)
    return [line for piece in pieces for line in piece]


SOURCE_CASES = [
    (["MUL 2", "ADD 3"], 3),
    (["FUN INCREMENT", "ADD 1", "END", "INV INCREMENT", "MUL 2", "ADD 3"], 5),
    (
        ["FUN INCREMENT", "ADD 1", "END", "FUN INCREMENT2", "ADD 1", "MUL 2",
         "END", "MUL 2", "INV INCREMENT2", "ADD 3", "INV INCREMENT"],
        6,
    ),
]
CALL_FIRST = ["INV F", "MUL 3", "FUN F", "ADD 2", "END"]
CALL_INSIDE = ["FUN A", "ADD 1", "END", "FUN B", "INV A", "MUL 2", "INV A",
               "END", "INV B"]

BROKEN = {
    "unknown command": ["SUB 1"],
    "lowercase command": ["add 1"],
    "empty line": [""],
    "missing operand": ["ADD"],
    "missing operand after space": ["MUL "],
    "missing name": ["FUN", "END"],
    "two spaces": ["ADD  1"],
    "trailing space": ["ADD 1 "],
    "extra argument": ["ADD 1 2"],
    "END with argument": ["FUN F", "END F"],
    "END with trailing space": ["FUN F", "END "],
    "plus sign": ["ADD +1"],
    "lone minus": ["ADD -"],
    "two minus signs": ["ADD --1"],
    "underscore": ["ADD 1_0"],
    "decimal": ["ADD 1.5"],
    "word operand": ["MUL X"],
    "Arabic-Indic digit": ["ADD \u0663"],
    "superscript digit": ["ADD \u00b2"],
    "above range": ["ADD 1000000001"],
    "below range": ["MUL -1000000001"],
    "very long operand": ["ADD " + "9" * 5000],
    "very long negative operand": ["MUL -" + "9" * 5000],
    "not text": [7],
    "tab in name": ["FUN A\tB", "END"],
    "nested definition": ["FUN A", "FUN B", "END", "END"],
    "END alone": ["END"],
    "END twice": ["FUN A", "END", "END"],
    "duplicate name": ["FUN A", "END", "FUN A", "END"],
}
BROKEN_WHOLE_PROGRAM = {
    "never closed": ["ADD 1", "FUN A", "ADD 1"],
    "unknown function": ["INV A"],
    "unknown function in unused body": ["FUN A", "INV B", "END"],
    "wrong case in name": ["FUN a", "END", "INV A"],
}


class RunProgramTest(unittest.TestCase):
    def test_source_examples(self):
        for program, expected in SOURCE_CASES:
            with self.subTest(program=program):
                self.assertEqual(run_program(program), expected)

    def test_added_examples(self):
        self.assertEqual(run_program(["FUN F", "ADD 7", "END"]), 0)
        self.assertEqual(run_program(CALL_FIRST), 6)
        self.assertEqual(run_program(CALL_INSIDE), 3)

    def test_empty_program_and_empty_body(self):
        self.assertEqual(run_program([]), 0)
        self.assertEqual(run_program(["FUN F", "END", "ADD 4", "INV F"]), 4)

    def test_order_inside_a_body_matters(self):
        self.assertEqual(
            run_program(["FUN F", "ADD 3", "MUL 5", "END", "ADD 1", "INV F"]), 20)
        self.assertEqual(
            run_program(["FUN F", "MUL 5", "ADD 3", "END", "ADD 1", "INV F"]), 8)

    def test_order_with_an_inner_call(self):
        # F maps 1 to (1 * 2 + 3) * 5 + 7.
        program = ["FUN G", "ADD 3", "MUL 5", "END",
                   "FUN F", "MUL 2", "INV G", "ADD 7", "END", "ADD 1", "INV F"]
        self.assertEqual(run_program(program), 32)

    def test_multiply_by_zero_and_negative_values(self):
        self.assertEqual(run_program(["ADD 9", "MUL 0", "ADD -4", "MUL -3"]), 12)
        self.assertEqual(run_program(["ADD -0", "ADD 007"]), 7)

    def test_very_many_leading_zeros(self):
        zeros = "0" * 5000
        self.assertEqual(run_program([f"ADD {zeros}12", f"MUL -{zeros}3"]), -36)
        self.assertEqual(run_program([f"ADD {zeros}", f"ADD -{zeros}"]), 0)

    def test_small_answer_from_large_multipliers(self):
        program = ["FUN F0", "MUL 3", "ADD -2", "END"]
        for i in range(1, 13):
            program += [f"FUN F{i}", f"INV F{i - 1}", f"INV F{i - 1}", "END"]
        self.assertEqual(run_program(program + ["ADD 1", "INV F12"]), 1)
        self.assertEqual(run_program(program + ["INV F12", "MUL 0"]), 0)

    def test_operand_range_ends_are_valid(self):
        self.assertEqual(
            run_program(["ADD 1000000000", "MUL -1000000000"]), -(10 ** 18))

    def test_name_may_equal_a_command(self):
        self.assertEqual(
            run_program(["FUN ADD", "ADD 2", "END", "FUN END", "MUL 3", "END",
                         "INV ADD", "INV END"]), 6)

    def test_names_are_case_sensitive(self):
        self.assertEqual(
            run_program(["FUN f", "ADD 1", "END", "FUN F", "ADD 10", "END",
                         "INV f"]), 1)

    def test_input_is_not_changed(self):
        program = list(SOURCE_CASES[2][0])
        copy = list(program)
        run_program(program)
        self.assertEqual(program, copy)

    def test_broken_programs(self):
        for label, program in {**BROKEN, **BROKEN_WHOLE_PROGRAM}.items():
            with self.subTest(label=label):
                with self.assertRaises(ValueError):
                    run_program(program)

    def test_reachable_cycles_raise(self):
        loop = ["FUN A", "INV B", "END", "FUN B", "MUL 0", "INV A", "END"]
        for program in (
            ["FUN A", "INV A", "END", "INV A"],
            loop + ["INV A"],
            loop + ["FUN C", "INV B", "END", "INV C"],
        ):
            with self.subTest(program=program):
                with self.assertRaises(ValueError):
                    run_program(program)

    def test_unreached_cycle_is_ignored(self):
        self.assertEqual(run_program(["FUN A", "INV A", "END", "ADD 5"]), 5)

    def test_shared_callee_is_not_a_cycle(self):
        program = ["FUN D", "INV B", "INV C", "INV B", "END",
                   "FUN B", "INV A", "END", "FUN C", "INV A", "END",
                   "FUN A", "ADD 1", "END", "INV D"]
        self.assertEqual(run_program(program), 3)

    def test_large_body_called_many_times(self):
        program = ["FUN F"] + ["ADD 1"] * 4999 + ["END"] + ["INV F"] * 4999
        self.assertEqual(len(program), 10_000)
        self.assertEqual(run_program(program), 4999 ** 2)

    def test_doubling_calls(self):
        program = ["FUN F0", "ADD 1", "END"]
        for i in range(1, 2400):
            program += [f"FUN F{i}", f"INV F{i - 1}", f"INV F{i - 1}", "END"]
        program.append("INV F2399")
        self.assertLessEqual(len(program), 10_000)
        self.assertEqual(run_program(program), 2 ** 2399)

    def test_deep_call_chain(self):
        last = 3331
        blocks = [[f"FUN F{i}", f"INV F{i + 1}", "END"] for i in range(last)]
        blocks.append([f"FUN F{last}", "ADD 2", "END"])
        for order in (blocks, blocks[::-1]):
            program = [line for block in order for line in block] + ["INV F0"]
            self.assertLessEqual(len(program), 10_000)
            self.assertEqual(run_program(program), 2)

    def test_random_against_literal_execution(self):
        rng = random.Random(10)
        for _ in range(3000):
            program = random_program(rng, in_order=False)
            self.assertEqual(run_program(program), simulate(program), program)


class ModuloTest(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(run_program_modulo(["ADD -1"], 7), 6)
        self.assertEqual(run_program_modulo(["ADD 7"], 7), 0)
        self.assertEqual(run_program_modulo(["ADD 5"], 1), 0)
        self.assertEqual(run_program_modulo(CALL_INSIDE, 2), 1)

    def test_invalid_modulus(self):
        for modulus in (0, -3, 2.0, True, None):
            with self.subTest(modulus=modulus):
                with self.assertRaises(ValueError):
                    run_program_modulo(["ADD 1"], modulus)

    def test_broken_program(self):
        with self.assertRaises(ValueError):
            run_program_modulo(["INV A"], 5)

    def test_random(self):
        rng = random.Random(11)
        for _ in range(1000):
            program = random_program(rng, in_order=False)
            modulus = rng.randint(1, 30)
            self.assertEqual(
                run_program_modulo(program, modulus), simulate(program) % modulus)

    def test_answer_too_large_to_write_out(self):
        # The exact answer is 3 ** (2 ** 2000).
        program = ["FUN F0", "MUL 3", "END"]
        for i in range(1, 2001):
            program += [f"FUN F{i}", f"INV F{i - 1}", f"INV F{i - 1}", "END"]
        program += ["ADD 1", "INV F2000"]
        prime = 1_000_000_007
        expected = pow(3, pow(2, 2000, prime - 1), prime)
        self.assertEqual(run_program_modulo(program, prime), expected)


class Int64Test(unittest.TestCase):
    def test_edges(self):
        # 2 ** 62 is reached by doubling, then the top edge by adding.
        to_2_62 = ["ADD 1"] + ["MUL 2"] * 62
        max_program = to_2_62 + ["ADD -1", "MUL 2", "ADD 1"]
        self.assertEqual(run_program_int64(max_program), 2 ** 63 - 1)
        self.assertEqual(run_program_int64(max_program + ["ADD 1"]), -(2 ** 63))
        self.assertEqual(run_program_int64(to_2_62 + ["MUL 4"]), 0)
        self.assertEqual(run_program_int64(["ADD -1"]), -1)

    def test_random(self):
        rng = random.Random(12)
        for _ in range(500):
            program = ["ADD 1"]
            for _ in range(rng.randint(1, 8)):
                word = rng.choice(["ADD", "MUL"])
                program.append(f"{word} {rng.randint(-10 ** 9, 10 ** 9)}")
            exact = simulate(program)
            wrapped = (exact + 2 ** 63) % 2 ** 64 - 2 ** 63
            self.assertEqual(run_program_int64(program), wrapped)


class SessionTest(unittest.TestCase):
    def test_source_examples(self):
        for program, expected in SOURCE_CASES:
            session = SnowCalSession()
            for line in program:
                session.execute(line)
            self.assertEqual(session.value, expected)

    def test_value_between_lines(self):
        session = SnowCalSession()
        seen = [session.value]
        for line in ["ADD 2", "FUN F", "MUL 5", "ADD 1", "END", "INV F", "INV F"]:
            session.execute(line)
            seen.append(session.value)
        self.assertEqual(seen, [0, 2, 2, 2, 2, 2, 11, 56])

    def test_call_needs_a_closed_definition(self):
        session = SnowCalSession()
        with self.assertRaises(ValueError):
            session.execute("INV F")
        session.execute("FUN F")
        with self.assertRaises(ValueError):
            session.execute("INV F")

    def test_failed_line_changes_nothing(self):
        session = SnowCalSession()
        session.execute("ADD 1")
        with self.assertRaises(ValueError):
            session.execute("END")
        session.execute("FUN F")
        session.execute("ADD 2")
        for bad in ("FUN G", "FUN F", "INV G", "ADD x", "NOPE"):
            with self.assertRaises(ValueError):
                session.execute(bad)
        session.execute("MUL 3")
        session.execute("END")
        with self.assertRaises(ValueError):
            session.execute("FUN F")
        self.assertEqual(session.value, 1)
        session.execute("INV F")
        self.assertEqual(session.value, 9)

    def test_broken_lines(self):
        for label, program in BROKEN.items():
            with self.subTest(label=label):
                session = SnowCalSession()
                with self.assertRaises(ValueError):
                    for line in program:
                        session.execute(line)

    def test_sessions_are_independent(self):
        first, second = SnowCalSession(), SnowCalSession()
        for line in ("FUN F", "ADD 1", "END", "INV F"):
            first.execute(line)
        self.assertEqual(second.value, 0)
        with self.assertRaises(ValueError):
            second.execute("INV F")

    def test_random_prefixes(self):
        rng = random.Random(13)
        for _ in range(500):
            program = random_program(rng, in_order=True)
            session = SnowCalSession()
            is_open = False
            for i, line in enumerate(program, 1):
                session.execute(line)
                is_open = line.startswith("FUN ") or (is_open and line != "END")
                if not is_open:
                    self.assertEqual(session.value, simulate(program[:i]))


if __name__ == "__main__":
    unittest.main()
