"""Tests for o033. Run: practicebank test o033 --target solution"""

import random
import unittest

from solution import (
    largest_family,
    largest_organism,
    largest_organism_fixed_targets,
    largest_organism_long_row,
    round_history,
)

ALL_ANSWERS = (
    largest_organism,
    largest_organism_fixed_targets,
    largest_family,
    largest_organism_long_row,
)


def row(text):
    """Turn "A5 B3" into [("A", 5), ("B", 3)]."""
    return [(word[0], int(word[1:])) for word in text.split()]


def reference_history(organisms):
    """Follow the rules literally: delete at once and search for neighbors again."""
    cells = [{"f": f, "s": s, "ate": False} for f, s in organisms]
    history = [list(organisms)]
    while True:
        for cell in cells:
            cell["ate"] = False
        changed = False
        for cell in list(cells):
            here = [k for k, other in enumerate(cells) if other is cell]
            if not here:
                continue                      # it was eaten earlier in this round
            for k in (here[0] - 1, here[0] + 1):
                if k < 0 or k >= len(cells):
                    continue
                target = cells[k]
                if target["ate"] or target["f"] == cell["f"]:
                    continue
                if target["s"] < cell["s"]:
                    cell["s"] += target["s"]
                    cell["ate"] = True
                    del cells[k]
                    changed = True
                    break
        if not changed:
            return history
        history.append([(c["f"], c["s"]) for c in cells])


def reference_fixed_final(organisms):
    """Return the final row when targets are named at the start of each round."""
    current = list(organisms)
    while True:
        plans = []
        for i, (family, size) in enumerate(current):
            options = [
                k for k in (i - 1, i + 1)
                if 0 <= k < len(current)
                and current[k][0] != family and current[k][1] < size
            ]
            if options:
                plans.append((i, options[0]))
        if not plans:
            return current
        eaters, gone = {}, set()
        for i, k in plans:
            if i not in gone and k not in gone and k not in eaters:
                eaters[i] = current[k][1]
                gone.add(k)
        current = [
            (f, s + eaters.get(i, 0))
            for i, (f, s) in enumerate(current) if i not in gone
        ]


def leftmost_largest(final):
    best = final[0]
    for organism in final[1:]:
        if organism[1] > best[1]:
            best = organism
    return f"{best[0]} {best[1]}"


def family_answer(final):
    order = []
    for f, _ in final:
        if f not in order:
            order.append(f)
    totals = [sum(s for g, s in final if g == f) for f in order]
    k = totals.index(max(totals))
    return f"{order[k]} {totals[k]}"


class ExampleTests(unittest.TestCase):
    CASES = [
        (["A5 B3 C4", "A8 C4", "A12"], "A 12"),
        (["A1 B3 C5", "B4 C5", "C9"], "C 9"),
        (["A4 A1 B2 A1", "A4 B3 A1", "A7 A1"], "A 7"),
        (["A1 A1 B2 A5", "A1 B3 A5", "B4 A5", "A9"], "A 9"),
        (["A2 B3 A4 B2", "B5 A6", "A11"], "A 11"),
        (["A3 A2 B2"], "A 3"),
    ]

    def test_examples(self):
        for rows, answer in self.CASES:
            with self.subTest(start=rows[0]):
                start = row(rows[0])
                self.assertEqual(round_history(start), [row(r) for r in rows])
                self.assertEqual(largest_organism(start), answer)
                self.assertEqual(largest_organism_long_row(start), answer)

    def test_fixed_targets_example(self):
        self.assertEqual(largest_organism_fixed_targets(row("A2 B3 A4 B2")), "B 9")

    def test_family_example(self):
        start = row("C6 C2 A2 A2 A2 A2 A2")
        self.assertEqual(largest_organism(start), "C 6")
        self.assertEqual(largest_family(start), "A 10")


class EdgeTests(unittest.TestCase):
    def test_single_organism(self):
        for answer in ALL_ANSWERS:
            self.assertEqual(answer([("Q", 7)]), "Q 7")
        self.assertEqual(round_history([("Q", 7)]), [[("Q", 7)]])

    def test_eaten_organism_does_not_eat_later_in_the_round(self):
        self.assertEqual(round_history(row("A5 B3 C1")), [row("A5 B3 C1"), row("A8 C1"), row("A9")])

    def test_growth_does_not_reach_a_new_target_in_the_same_round(self):
        # B grows to 5 and could then eat C, but only in the next round.
        self.assertEqual(round_history(row("A2 B3 C4")), [row("A2 B3 C4"), row("B5 C4"), row("B9")])

    def test_family_may_be_a_letter_outside_ascii(self):
        for answer in ALL_ANSWERS:
            self.assertEqual(answer([("\u00e9", 3), ("e", 2)]), "\u00e9 5")

    def test_equal_sizes_do_not_eat(self):
        self.assertEqual(round_history(row("A4 B4")), [row("A4 B4")])

    def test_same_family_does_not_eat(self):
        self.assertEqual(round_history(row("A9 A1")), [row("A9 A1")])

    def test_ends_of_the_row_are_not_neighbors(self):
        start = row("A9 A5 B5 B1")
        self.assertEqual(round_history(start), [start])
        self.assertEqual(largest_organism_long_row(start), "A 9")
        self.assertEqual(largest_organism_fixed_targets(start), "A 9")

    def test_two_separate_meals_in_one_round(self):
        self.assertEqual(round_history(row("A5 B1 C1 D9"))[1], row("A6 D10"))

    def test_leftmost_wins_a_tie(self):
        start = row("B4 A4")
        for answer in ALL_ANSWERS:
            self.assertEqual(answer(start), "B 4")

    def test_case_matters_in_family(self):
        for answer in ALL_ANSWERS:
            self.assertEqual(answer(row("a3 A2")), "a 5")

    def test_largest_at_the_start_can_lose(self):
        start = row("B3 C2 A4")
        self.assertEqual(largest_organism(start), "B 9")
        self.assertEqual(largest_organism_long_row(start), "B 9")

    def test_large_sizes_stay_exact(self):
        big = 10**30
        self.assertEqual(largest_organism([("A", big + 1), ("B", big)]), f"A {2 * big + 1}")

    def test_input_is_not_changed(self):
        start = row("A5 B3 C4")
        for function in ALL_ANSWERS + (round_history,):
            function(start)
            self.assertEqual(start, row("A5 B3 C4"))

    def test_history_rows_are_separate_from_the_input(self):
        start = row("A3 A2")
        round_history(start)[0].append(("Z", 1))
        self.assertEqual(start, row("A3 A2"))


class ValidationTests(unittest.TestCase):
    def test_bad_rows(self):
        bad = [
            [],
            [("A", 0)],
            [("A", -3)],
            [("A", 2), ("B", -1)],
            [("A", 1.5)],
            [("A", True)],
            [("A", "3")],
            [("", 1)],
            [("AB", 1)],
            [("7", 1)],
            [("\u0663", 1)],
            [(" ", 1)],
            [(1, 1)],
        ]
        for function in ALL_ANSWERS + (round_history,):
            for organisms in bad:
                with self.subTest(function=function.__name__, organisms=organisms):
                    with self.assertRaises(ValueError):
                        function(organisms)


class RandomTests(unittest.TestCase):
    def test_against_the_literal_rules(self):
        rng = random.Random(33)
        for _ in range(6000):
            n = rng.randint(1, 20)
            top = rng.choice([2, 4, 10, 50])
            letters = rng.choice(["AB", "ABC", "ABCDEFG"])
            start = [(rng.choice(letters), rng.randint(1, top)) for _ in range(n)]
            history = reference_history(start)
            self.assertEqual(round_history(start), history, start)
            expected = leftmost_largest(history[-1])
            self.assertEqual(largest_organism(start), expected, start)
            self.assertEqual(largest_organism_long_row(start), expected, start)
            self.assertEqual(largest_family(start), family_answer(history[-1]), start)
            self.assertEqual(
                largest_organism_fixed_targets(start),
                leftmost_largest(reference_fixed_final(start)),
                start,
            )

    def test_final_row_is_stable_and_keeps_the_total(self):
        rng = random.Random(34)
        for _ in range(500):
            start = [(rng.choice("ABC"), rng.randint(1, 9)) for _ in range(20)]
            history = round_history(start)
            self.assertLessEqual(len(history), len(start))
            final = history[-1]
            self.assertEqual(sum(s for _, s in final), sum(s for _, s in start))
            for (f, s), (g, t) in zip(final, final[1:]):
                self.assertTrue(f == g or s == t)


class LongRowTests(unittest.TestCase):
    def test_one_meal_per_round(self):
        n = 200_000
        start = [("A", 10)] + [("BC"[k % 2], 1) for k in range(n - 1)]
        self.assertEqual(largest_organism_long_row(start), f"A {n + 9}")

    def test_medium_random_rows(self):
        rng = random.Random(35)
        for _ in range(20):
            start = [(rng.choice("ABCD"), rng.randint(1, 1000)) for _ in range(400)]
            self.assertEqual(largest_organism_long_row(start), largest_organism(start))


if __name__ == "__main__":
    unittest.main()
