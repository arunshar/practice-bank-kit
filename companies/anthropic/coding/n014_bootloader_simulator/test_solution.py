import random
import time
import unittest

from solution import (
    BAD_JUMP,
    HALTED,
    LOOPED,
    find_repairs,
    parse_program,
    run_program,
    run_with_local_fix,
)

# Example 1: the local rule works, and only one swap works.
EX1 = [("plus", 5), ("next", 0), ("plus", 3), ("jump", -2),
       ("jump", 2), ("plus", 100), ("plus", 10)]
# Example 2: the local rule fails, and swapping line 0 works.
EX2 = [("next", 4), ("plus", 2), ("jump", -1), ("jump", -3), ("plus", 7)]
# Example 3: two different swaps work.
EX3 = [("plus", 5), ("next", 4), ("plus", 3), ("jump", -2), ("plus", 10)]
# Example 4: a plus line closes the loop.
EX4 = [("jump", 3), ("next", 5), ("plus", 1), ("jump", -2)]


def brute_run(program):
    """Run for at most len(program) + 1 steps. Return (status, value)."""
    line = value = 0
    for _ in range(len(program) + 1):
        if line >= len(program):
            return "halted", value
        if line < 0:
            return "bad_jump", value
        op, n = program[line]
        if op == "plus":
            value += n
        line += n if op == "jump" else 1
    return "looped", None


def brute_repairs(program):
    if brute_run(program)[0] == "halted":
        return []
    found = []
    for i, (op, n) in enumerate(program):
        if op == "plus":
            continue
        changed = list(program)
        changed[i] = ("next" if op == "jump" else "jump", n)
        status, value = brute_run(changed)
        if status == "halted":
            found.append((i, value))
    return found


def random_program(rng):
    size = rng.randint(0, 9)
    return [(rng.choice(["plus", "next", "jump", "jump"]), rng.randint(-5, 5))
            for _ in range(size)]


class ParseTests(unittest.TestCase):
    def test_signs_and_spacing(self):
        self.assertEqual(parse_program("plus +5\nnext  0\r\n jump -2\n\n"),
                         [("plus", 5), ("next", 0), ("jump", -2)])

    def test_empty_text(self):
        self.assertEqual(parse_program(""), [])
        self.assertEqual(parse_program("\n \n"), [])

    def test_bad_lines(self):
        for text in ["plus", "plus 1 2", "add 1", "PLUS 1", "plus x", "plus 1.5",
                     "plus --1", "plus +", "plus \u0663", "plus \uff11", "plus \u22121", "plus 1_0",
                     "plus 1\n\nplus 2", "\nplus 1"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_program(text)


class RunTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(run_program(EX1), (LOOPED, 8, 1, 3))
        self.assertEqual(run_program(EX2), (LOOPED, 2, 1, 2))
        self.assertEqual(run_program(EX3), (LOOPED, 8, 1, 3))
        self.assertEqual(run_program(EX4), (LOOPED, 1, 3, 2))

    def test_empty_program_halts(self):
        self.assertEqual(run_program([]), (HALTED, 0, None, None))

    def test_plain_halt(self):
        self.assertEqual(run_program([("plus", 2), ("plus", -7)]), (HALTED, -5, None, 1))

    def test_jump_exactly_past_end_and_beyond(self):
        self.assertEqual(run_program([("jump", 2), ("plus", 1)]), (HALTED, 0, None, 0))
        self.assertEqual(run_program([("jump", 9), ("plus", 1)]), (HALTED, 0, None, 0))

    def test_jump_to_last_line_still_runs_it(self):
        self.assertEqual(run_program([("jump", 2), ("plus", 1), ("plus", 4)]),
                         (HALTED, 4, None, 2))

    def test_jump_zero_is_a_loop(self):
        self.assertEqual(run_program([("jump", 0)]), (LOOPED, 0, 0, 0))

    def test_jump_to_line_zero_is_a_loop(self):
        self.assertEqual(run_program([("plus", 1), ("jump", -1)]), (LOOPED, 1, 0, 1))

    def test_jump_before_start_does_not_wrap(self):
        self.assertEqual(run_program([("plus", 1), ("jump", -2), ("plus", 9)]),
                         (BAD_JUMP, 1, None, 1))

    def test_bad_program(self):
        for bad in ([("mul", 1)], [("plus", "1")], [("plus", 1.0)], [("plus", True)]):
            for function in (run_program, run_with_local_fix, find_repairs):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    function(bad)


class LocalFixTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(run_with_local_fix(EX1), ((HALTED, 18, None, 6), 3))
        self.assertEqual(run_with_local_fix(EX2), ((LOOPED, 2, 0, 3), 2))
        self.assertEqual(run_with_local_fix(EX3), ((HALTED, 18, None, 4), 3))
        self.assertEqual(run_with_local_fix(EX4), ((LOOPED, 1, 3, 2), None))

    def test_value_is_not_the_sum_of_all_plus_lines(self):
        self.assertEqual(sum(n for op, n in EX1 if op == "plus"), 118)
        self.assertEqual(run_with_local_fix(EX1).run.accumulator, 18)

    def test_next_acts_as_jump(self):
        program = [("jump", 2), ("next", 3), ("jump", -1), ("plus", 9)]
        self.assertEqual(run_with_local_fix(program), ((HALTED, 0, None, 1), 1))

    def test_no_flip_when_program_halts(self):
        self.assertEqual(run_with_local_fix([("plus", 3)]), ((HALTED, 3, None, 0), None))

    def test_flip_that_lands_on_a_visited_line(self):
        # Line 1 is a next whose operand points back at line 0.
        program = [("jump", 2), ("next", -1), ("jump", -1)]
        self.assertEqual(run_with_local_fix(program), ((LOOPED, 0, 0, 1), 1))

    def test_flip_that_leaves_the_start(self):
        program = [("jump", 2), ("next", -4), ("jump", -1)]
        self.assertEqual(run_with_local_fix(program), ((BAD_JUMP, 0, None, 1), 1))

    def test_flip_happens_only_once(self):
        # A second flip at line 3 would halt with 7, so one flip must stop.
        program = [("plus", 3), ("jump", -1), ("plus", 4), ("jump", -1)]
        self.assertEqual(run_with_local_fix(program), ((LOOPED, 7, 2, 3), 1))


class FindRepairsTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(find_repairs(EX1), [(3, 18)])
        self.assertEqual(find_repairs(EX2), [(0, 7)])
        self.assertEqual(find_repairs(EX3), [(1, 5), (3, 18)])
        self.assertEqual(find_repairs(EX4), [(1, 0), (3, 0)])

    def test_nothing_to_repair(self):
        self.assertEqual(find_repairs([]), [])
        self.assertEqual(find_repairs([("jump", 1)]), [])

    def test_no_single_swap_helps(self):
        self.assertEqual(find_repairs([("plus", 3), ("jump", -1), ("jump", 0)]), [])

    def test_repairs_a_jump_before_the_start(self):
        self.assertEqual(find_repairs([("plus", 1), ("jump", -2), ("plus", 9)]), [(1, 10)])

    def test_swap_that_leaves_the_start_is_not_a_repair(self):
        # Swapping line 1 moves before line 0. Only the swap at line 2 ends the program.
        program = [("plus", 4), ("next", -5), ("jump", -2), ("plus", 1)]
        self.assertEqual(find_repairs(program), [(2, 5)])

    def test_swapped_line_is_met_again_on_the_new_path(self):
        # Swapping line 0 leads to line 2, which returns to the swapped line.
        program = [("next", 2), ("jump", -1), ("jump", -2)]
        self.assertEqual(find_repairs(program), [])

    def test_huge_operands(self):
        big = 10 ** 30
        self.assertEqual(run_program([("plus", big), ("jump", big)]), (HALTED, big, None, 1))
        self.assertEqual(run_program([("jump", -big)]), (BAD_JUMP, 0, None, 0))
        self.assertEqual(find_repairs([("jump", -big), ("plus", -big)]), [(0, -big)])

    def test_input_is_not_changed(self):
        program = list(EX2)
        find_repairs(program)
        run_with_local_fix(program)
        self.assertEqual(program, EX2)

    def test_random_against_brute_force(self):
        rng = random.Random(14)
        seen = {"halted": 0, "looped": 0, "bad_jump": 0}
        ambiguous = local_ok = local_fails = 0
        for _ in range(20000):
            program = random_program(rng)
            status, value = brute_run(program)
            seen[status] += 1
            result = run_program(program)
            self.assertEqual(result.status, status, program)
            if status != "looped":
                self.assertEqual(result.accumulator, value, program)
            expected = brute_repairs(program)
            self.assertEqual(find_repairs(program), expected, program)
            ambiguous += len(expected) > 1

            run, flipped = run_with_local_fix(program)
            if status == "looped" and run.status == HALTED:
                # A local fix that halts must be one of the valid swaps.
                self.assertIn((flipped, run.accumulator), expected, program)
                local_ok += 1
            elif status == "looped" and expected:
                local_fails += 1
            elif status != "looped":
                self.assertEqual((run, flipped), (result, None))
        for count in (*seen.values(), ambiguous, local_ok, local_fails):
            self.assertGreater(count, 100)  # every case really occurs

    def test_large_program(self):
        size = 100_000
        program = [("plus", 1)] + [("next", 2)] * (size - 2) + [("jump", 1 - size)]
        # Most swaps only skip one line and still loop. Line size - 2 jumps
        # exactly past the end, and the last line falls past the end.
        start = time.perf_counter()
        self.assertEqual(find_repairs(program), [(size - 2, 1), (size - 1, 1)])
        self.assertEqual(run_program(program), (LOOPED, 1, 0, size - 1))
        self.assertLess(time.perf_counter() - start, 5)

    def test_many_repairs_share_a_long_tail(self):
        half = 20_000
        # Lines 0 to half - 1 all jump to line half + 1 when swapped.
        program = [("next", half + 1 - i) for i in range(half)]
        program += [("jump", -half)] + [("plus", 1)] * half
        start = time.perf_counter()
        self.assertEqual(find_repairs(program), [(i, half) for i in range(half + 1)])
        self.assertLess(time.perf_counter() - start, 5)


if __name__ == "__main__":
    unittest.main()
