"""Tests for m039. The brute force keeps a plain list and scans it."""

import random
import unittest
from collections import Counter
from fractions import Fraction

from solution import (
    MAX_OPERATIONS,
    RepeatingRandomContainer,
    UniqueRandomContainer,
    run_operations,
)

POP = object()  # marks a pop in a script of operations


def exact_distribution(script, unique):
    """Brute force: exact probability of every sequence of popped values."""
    states = {((), ()): Fraction(1)}  # (stored values, results so far) -> probability
    for step in script:
        following = Counter()
        for (stored, results), chance in states.items():
            if step is not POP:
                keep = stored if unique and step in stored else stored + (step,)
                following[(keep, results)] += chance
            elif not stored:
                following[(stored, results + (None,))] += chance
            else:
                for i, value in enumerate(stored):
                    rest = stored[:i] + stored[i + 1:]
                    following[(rest, results + (value,))] += chance / len(stored)
        states = following
    totals = Counter()
    for (_, results), chance in states.items():
        totals[results] += chance
    return totals


def play(container, script):
    results = []
    for step in script:
        if step is POP:
            results.append(container.pop_random())
        else:
            container.insert(step)
    return tuple(results)


class DistributionMixin:
    def check_distribution(self, factory, script, unique, seed, trials=12_000):
        exact = exact_distribution(script, unique)
        rng = random.Random(seed)
        seen = Counter(play(factory(rng), script) for _ in range(trials))
        self.assertLessEqual(set(seen), set(exact), "an outcome that cannot happen")
        for outcome, chance in exact.items():
            p = float(chance)
            # Five standard deviations, plus one count for rounding.
            slack = 5 * (trials * p * (1 - p)) ** 0.5 + 1
            self.assertLessEqual(abs(seen[outcome] - trials * p), slack, outcome)


class UniqueTests(DistributionMixin, unittest.TestCase):
    def test_empty_returns_none(self):
        box = UniqueRandomContainer()
        self.assertIsNone(box.pop_random())
        self.assertIsNone(box.pop_random())
        self.assertEqual(len(box), 0)

    def test_repeat_insert_does_nothing(self):
        box = UniqueRandomContainer(random.Random(1))
        self.assertIs(box.insert(7), True)
        self.assertIs(box.insert(7), False)
        self.assertEqual(len(box), 1)
        self.assertEqual(box.pop_random(), 7)
        self.assertIsNone(box.pop_random())

    def test_single_element_can_return_after_removal(self):
        box = UniqueRandomContainer(random.Random(2))
        for _ in range(5):
            self.assertIs(box.insert(7), True)
            self.assertIn(7, box)
            self.assertEqual(box.pop_random(), 7)
            self.assertNotIn(7, box)
            self.assertEqual(len(box), 0)

    def test_falsy_elements_are_real_elements(self):
        box = UniqueRandomContainer(random.Random(3))
        for value in (0, "", ()):
            self.assertTrue(box.insert(value))
        popped = [box.pop_random() for _ in range(3)]
        self.assertCountEqual(popped, [0, "", ()])
        self.assertIsNone(box.pop_random())

    def test_equal_values_are_one_element(self):
        box = UniqueRandomContainer()
        self.assertTrue(box.insert(1))
        self.assertFalse(box.insert(1.0))
        self.assertIs(type(box.pop_random()), int)

    def test_rejected_elements_leave_no_trace(self):
        box = UniqueRandomContainer()
        with self.assertRaises(ValueError):
            box.insert(None)
        with self.assertRaises(TypeError):
            box.insert([1])
        self.assertEqual(len(box), 0)
        self.assertIsNone(box.pop_random())

    def test_drain_returns_every_element_once(self):
        box = UniqueRandomContainer(random.Random(4))
        for value in range(1000):
            box.insert(value)
        self.assertEqual(sorted(box.pop_random() for _ in range(1000)), list(range(1000)))
        self.assertIsNone(box.pop_random())

    def test_containers_do_not_share_state(self):
        first, second = UniqueRandomContainer(), UniqueRandomContainer()
        first.insert(1)
        self.assertEqual(len(second), 0)
        self.assertIsNone(second.pop_random())

    def test_discard(self):
        box = UniqueRandomContainer(random.Random(5))
        self.assertIs(box.discard("a"), False)
        for value in "abcd":
            box.insert(value)
        self.assertIs(box.discard("a"), True)  # oldest
        self.assertIs(box.discard("a"), False)
        self.assertIs(box.discard("d"), True)  # newest
        self.assertEqual(len(box), 2)
        self.assertCountEqual([box.pop_random(), box.pop_random()], ["b", "c"])
        self.assertIsNone(box.pop_random())

    def test_uniform_for_two(self):
        self.check_distribution(UniqueRandomContainer, [1, 2, POP], True, 10)

    def test_uniform_after_mixed_operations(self):
        scripts = [
            [1, 2, 3, 4, POP, POP],
            [1, 2, 3, POP, 4, 5, POP],
            [1, 2, POP, 1, 3, POP, POP, POP],
            [1, 1, 1, 2, POP],
        ]
        for seed, script in enumerate(scripts):
            with self.subTest(seed=seed):
                self.check_distribution(UniqueRandomContainer, script, True, 20 + seed)

    def test_uniform_after_discard(self):
        rng = random.Random(30)
        seen = Counter()
        for _ in range(12_000):
            box = UniqueRandomContainer(rng)
            for value in range(5):
                box.insert(value)
            box.discard(1)
            seen[box.pop_random()] += 1
        self.assertEqual(set(seen), {0, 2, 3, 4})
        for count in seen.values():
            self.assertLess(abs(count - 3000), 5 * 47.5)

    def test_random_scripts_against_exact_distribution(self):
        maker = random.Random(39)
        for case in range(8):
            script = [maker.choice([1, 2, 3, 4, POP]) for _ in range(7)] + [POP]
            with self.subTest(case=case):
                self.check_distribution(
                    UniqueRandomContainer, script, True, 100 + case, trials=6000)

    def test_random_operations_against_list_model(self):
        maker = random.Random(40)
        for case in range(300):
            box, model = UniqueRandomContainer(random.Random(case)), []
            for _ in range(60):
                roll, value = maker.random(), maker.randrange(-6, 7)
                if roll < 0.45:
                    self.assertEqual(box.insert(value), value not in model)
                    if value not in model:
                        model.append(value)
                elif roll < 0.8:
                    got = box.pop_random()
                    if model:
                        self.assertIn(got, model)
                        model.remove(got)
                    else:
                        self.assertIsNone(got)
                else:
                    self.assertEqual(box.discard(value), value in model)
                    if value in model:
                        model.remove(value)
                self.assertEqual(len(box), len(model))
                for candidate in range(-6, 7):
                    self.assertEqual(candidate in box, candidate in model)


class ScriptedIndex:
    """Stands in for random.Random and picks the first or the last index."""

    def __init__(self, pick_last):
        self.pick_last = pick_last

    def randrange(self, stop):
        return stop - 1 if self.pick_last else 0


class AdversarialTests(unittest.TestCase):
    def test_first_and_last_picks_leave_no_trace(self):
        for pick_last in (False, True):
            with self.subTest(pick_last=pick_last):
                box = UniqueRandomContainer(ScriptedIndex(pick_last))
                for value in (0, -1, -2):
                    box.insert(value)
                gone = box.pop_random()
                self.assertEqual(gone, -2 if pick_last else 0)
                self.assertNotIn(gone, box)
                self.assertTrue(box.insert(gone))
                self.assertFalse(box.insert(gone))
                self.assertCountEqual([box.pop_random() for _ in range(4)], [0, -1, -2, None])

    def test_discard_of_a_moved_element(self):
        box = UniqueRandomContainer(ScriptedIndex(False))
        for value in "abc":
            box.insert(value)
        self.assertEqual(box.pop_random(), "a")  # "c" moves into the first slot
        self.assertTrue(box.discard("c"))
        self.assertEqual([box.pop_random(), box.pop_random()], ["b", None])

    def test_text_token_none_is_an_element(self):
        self.assertEqual(run_operations("3\ninsert None\npopRandom\npopRandom"), "None\nNone")
        self.assertEqual(run_operations("4\ninsert None\ninsert 5\npopRandom\npopRandom")
                         .count("None"), 1)

    def test_count_with_thousands_of_digits(self):
        with self.assertRaises(ValueError):
            run_operations("9" * 5000 + "\npopRandom")


class RepeatingTests(DistributionMixin, unittest.TestCase):
    def test_empty_and_none(self):
        box = RepeatingRandomContainer()
        self.assertIsNone(box.pop_random())
        with self.assertRaises(ValueError):
            box.insert(None)
        self.assertEqual(len(box), 0)

    def test_every_copy_comes_back(self):
        box = RepeatingRandomContainer(random.Random(6))
        for value in [7, 7, 8, 7]:
            box.insert(value)
        self.assertEqual(len(box), 4)
        self.assertEqual(sorted(box.pop_random() for _ in range(4)), [7, 7, 7, 8])
        self.assertIsNone(box.pop_random())

    def test_unhashable_elements(self):
        box = RepeatingRandomContainer(random.Random(7))
        box.insert([1])
        box.insert([1])
        self.assertEqual([box.pop_random(), box.pop_random()], [[1], [1]])

    def test_copies_weight_the_choice(self):
        scripts = [
            [1, 1, 1, 2, POP],
            [1, 1, 2, POP, 2, 3, POP],
            [1, 2, 3, 4, POP, POP],
        ]
        for seed, script in enumerate(scripts):
            with self.subTest(seed=seed):
                self.check_distribution(
                    RepeatingRandomContainer, script, False, 50 + seed)


class TextTests(unittest.TestCase):
    def test_source_example(self):
        text = "5\ninsert 10\ninsert 20\ninsert 30\npopRandom\npopRandom\n"
        self.assertEqual(run_operations(text), "20\n30")

    def test_small_cases(self):
        self.assertEqual(run_operations("1\npopRandom"), "None")
        self.assertEqual(run_operations("1\ninsert 5"), "")
        self.assertEqual(
            run_operations("4\ninsert 7\ninsert 7\npopRandom\npopRandom"), "7\nNone")
        self.assertEqual(
            run_operations("4\ninsert 7\npopRandom\ninsert 7\npopRandom"), "7\n7")

    def test_tokens_are_text_and_blank_lines_are_ignored(self):
        out = run_operations("\n4\ninsert 1\n\ninsert 01\npopRandom\npopRandom\n\n")
        self.assertCountEqual(out.split("\n"), ["1", "01"])

    def test_same_seed_repeats(self):
        text = "40\n" + "\n".join(f"insert {i}" for i in range(20)) + "\npopRandom" * 20
        self.assertEqual(run_operations(text, seed=9), run_operations(text, seed=9))

    def test_largest_input(self):
        half = MAX_OPERATIONS // 2
        text = (f"{MAX_OPERATIONS}\n" + "\n".join(f"insert {i}" for i in range(half))
                + "\npopRandom" * half)
        out = run_operations(text).split("\n")
        self.assertEqual(sorted(map(int, out)), list(range(half)))

    def test_bad_text(self):
        too_many = MAX_OPERATIONS + 1
        bad = [
            "", "\n", "x", "0", "-1\npopRandom", "+1\npopRandom", "1.0\npopRandom",
            "\u0661\npopRandom",  # Arabic-Indic digit one
            "1 1\npopRandom", "2\npopRandom", "1\npopRandom\npopRandom",
            "1\ninsert", "1\ninsert 1 2", "1\npopRandom 1", "1\npoprandom", "1\nremove 1",
            f"{too_many}" + "\npopRandom" * too_many,
        ]
        for text in bad:
            with self.subTest(text=text[:30]):
                with self.assertRaises(ValueError):
                    run_operations(text)


if __name__ == "__main__":
    unittest.main()
