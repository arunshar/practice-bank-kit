"""Tests for b063. The brute forces below share no code with the solution."""

import random
import unittest
from fractions import Fraction
from itertools import permutations

from solution import (
    boxes_that_settle,
    chance_one_draw_settles,
    fewest_draws,
    possible_assignments,
    solve_boxes,
)

LABELS = ("RR", "WW", "RW")


# ---------------------------------------------------------------- brute-force helpers


def canon(text):
    return "".join(sorted(text))


def brute_worlds(labels, every_label_wrong=True):
    """Build the orders box by box, and drop an order as soon as it breaks a rule."""
    names = [canon(label) for label in labels]
    partial = [()]
    for label in names:
        partial = [
            done + (name,)
            for done in partial
            for name in names
            if name not in done and not (every_label_wrong and name == label)
        ]
    return sorted(partial)


def can_settle(worlds, drawn, budget):
    """Say whether `budget` more draws are sure to leave one world. It uses no memo.

    `drawn` holds the balls that came out of each box so far.
    """

    def fits(world, seen):
        return all(
            have.count(color) >= out.count(color)
            for have, out in zip(world, seen)
            for color in set(out)
        )

    left = [world for world in worlds if fits(world, drawn)]
    if len(left) <= 1:
        return True
    if budget == 0:
        return False
    colors = {color for world in left for box in world for color in box}
    for box in range(len(drawn)):
        if len(drawn[box]) == len(left[0][box]):
            continue
        # A color that no world allows leaves an empty list, and that counts as settled.
        if all(
            can_settle(
                left,
                drawn[:box] + (drawn[box] + color,) + drawn[box + 1 :],
                budget - 1,
            )
            for color in colors
        ):
            return True
    return False


def brute_fewest(worlds):
    worlds = sorted(set(worlds))
    budget = 0
    while not can_settle(worlds, ("",) * len(worlds[0]), budget):
        budget += 1
    return budget


def brute_chance(labels, box):
    """Try every world and every physical ball, and see which worlds would remain."""
    worlds = brute_worlds(labels)
    wins = total = 0
    for world in worlds:
        for ball in range(len(world[box])):
            total += 1
            color = world[box][ball]
            wins += [w for w in worlds if w[box].count(color) > 0] == [world]
    return Fraction(wins, total)


def random_labels(rng):
    """Two to four boxes with one to three balls each, in up to three colors."""
    while True:
        size = rng.randint(1, 3)
        count = rng.randint(2, 4 if size < 3 else 3)
        colors = "RWB"[: rng.randint(2, 3)]
        labels = [
            "".join(rng.choice(colors) for _ in range(size)) for _ in range(count)
        ]
        if len({canon(label) for label in labels}) == count:
            return labels


# ------------------------------------------------------------------------- base puzzle


class BasePuzzle(unittest.TestCase):
    def test_example_red_ball(self):
        self.assertEqual(solve_boxes(LABELS, lambda box: "R"), ("WW", "RW", "RR"))

    def test_example_white_ball(self):
        self.assertEqual(solve_boxes(LABELS, lambda box: "W"), ("RW", "RR", "WW"))

    def test_example_shuffled_labels(self):
        truth = ("RR", "WW", "RW")
        self.assertEqual(
            solve_boxes(["RW", "RR", "WW"], lambda box: truth[box][0]), truth
        )

    def test_every_order_every_truth_every_ball(self):
        cases = 0
        for labels in permutations(LABELS):
            for truth in permutations(LABELS):
                if any(a == b for a, b in zip(truth, labels)):
                    continue
                for ball in (0, 1):
                    asked = []

                    def draw(box):
                        asked.append(box)
                        return truth[box][ball]

                    self.assertEqual(solve_boxes(labels, draw), truth)
                    self.assertEqual(asked, [labels.index("RW")])
                    cases += 1
        self.assertEqual(cases, 24)

    def test_letter_order_in_a_label_does_not_matter(self):
        self.assertEqual(
            solve_boxes(["WR", "RR", "WW"], lambda box: "R"), ("RR", "WW", "RW")
        )

    def test_bad_labels(self):
        for labels in (
            [],
            ["RR", "WW"],
            ["RR", "WW", "WW"],
            ["RW", "WR", "RR"],
            ["RR", "WW", "RB"],
            ["RR", "WW", "R"],
            ["RR", "WW", ""],
            ["rr", "ww", "rw"],
            ["RR", "WW", "RW", "RR"],
            ["RR", "WW", None],
            None,
            5,
            "RW",
            {"RR", "WW", "RW"},
        ):
            with self.subTest(labels=labels):
                with self.assertRaises(ValueError):
                    solve_boxes(labels, lambda box: "R")

    def test_bad_drawn_color(self):
        for color in ("B", "", "RR", "r", None, 0, ["R"]):
            with self.subTest(color=color):
                with self.assertRaises(ValueError):
                    solve_boxes(LABELS, lambda box: color)


# ---------------------------------------------------------------- which box is decisive


class OpeningDraw(unittest.TestCase):
    def test_two_assignments_remain_before_the_draw(self):
        self.assertEqual(
            possible_assignments(LABELS), [("RW", "RR", "WW"), ("WW", "RW", "RR")]
        )

    def test_only_the_mixed_label_settles(self):
        for labels in permutations(LABELS):
            self.assertEqual(boxes_that_settle(labels), [labels.index("RW")])

    def test_chances(self):
        self.assertEqual(chance_one_draw_settles(LABELS, 0), Fraction(1, 4))
        self.assertEqual(chance_one_draw_settles(LABELS, 1), Fraction(1, 4))
        self.assertEqual(chance_one_draw_settles(LABELS, 2), Fraction(1))

    def test_box_index_is_checked(self):
        for box in (-1, 3, True, 1.0, "0", None):
            with self.subTest(box=box):
                with self.assertRaises(ValueError):
                    chance_one_draw_settles(LABELS, box)

    def test_one_box_cannot_have_a_wrong_label(self):
        self.assertEqual(possible_assignments(["RR"]), [])
        with self.assertRaises(ValueError):
            boxes_that_settle(["RR"])
        with self.assertRaises(ValueError):
            chance_one_draw_settles(["RR"], 0)

    def test_two_boxes_need_no_draw(self):
        self.assertEqual(possible_assignments(["R", "W"]), [("W", "R")])
        self.assertEqual(boxes_that_settle(["R", "W"]), [0, 1])

    def test_question_examples_with_other_box_sets(self):
        self.assertEqual(boxes_that_settle(["RR", "WW", "BB"]), [0, 1, 2])
        for box in range(3):
            self.assertEqual(
                chance_one_draw_settles(["RB", "RW", "BW"], box), Fraction(1, 2)
            )

    def test_general_labels_are_checked(self):
        for labels in ([], ["RR", "R"], ["RW", "WR"], ["", "R"], [1, 2], "RW", 5):
            with self.subTest(labels=labels):
                with self.assertRaises(ValueError):
                    possible_assignments(labels)


# ------------------------------------------------------------------------ several draws


class FewestDraws(unittest.TestCase):
    def test_wrong_labels_need_one_draw(self):
        self.assertEqual(fewest_draws(possible_assignments(LABELS)), 1)

    def test_useless_labels_need_four_draws(self):
        self.assertEqual(
            fewest_draws(possible_assignments(LABELS, every_label_wrong=False)), 4
        )

    def test_partly_wrong_labels(self):
        def wrong(order):
            return sum(true != label for true, label in zip(order, LABELS))

        everything = possible_assignments(LABELS, every_label_wrong=False)
        self.assertEqual(
            sorted(wrong(order) for order in everything), [0, 2, 2, 2, 3, 3]
        )
        self.assertEqual(fewest_draws([o for o in everything if wrong(o) >= 1]), 3)
        self.assertEqual(fewest_draws([o for o in everything if wrong(o) == 2]), 2)

    def test_other_box_sets(self):
        for labels, count, settle, draws in (
            (["RR", "WW", "BB"], 2, [0, 1, 2], 1),
            (["RB", "RW", "BW"], 2, [], 2),
            (["RRR", "RWW", "WWW"], 2, [1], 1),
            (["RRR", "RRW", "RWW", "WWW"], 9, [], 6),
        ):
            with self.subTest(labels=labels):
                assignments = possible_assignments(labels)
                self.assertEqual(len(assignments), count)
                self.assertEqual(boxes_that_settle(labels), settle)
                self.assertEqual(fewest_draws(assignments), draws)

    def test_one_assignment_needs_no_draw(self):
        self.assertEqual(fewest_draws([("RR", "WW")]), 0)

    def test_same_assignment_twice_counts_once(self):
        self.assertEqual(fewest_draws([("RW", "RR"), ("WR", "RR")]), 0)

    def test_a_drawn_ball_stays_out(self):
        # The first ball can be red both times, and then the second ball must decide.
        self.assertEqual(fewest_draws([("RR",), ("RW",)]), 2)

    def test_boxes_of_different_sizes(self):
        # Box 1 is the same in both worlds, so only the two balls of box 0 help.
        self.assertEqual(fewest_draws([("RR", "W"), ("RW", "W")]), 2)
        self.assertEqual(fewest_draws([("RR", "W"), ("RW", "B")]), 1)

    def test_bad_input(self):
        for worlds in ([], [("RR",), ("R",)], [("R", "W"), ("R",)], ["RR"], [(1, 2)]):
            with self.subTest(worlds=worlds):
                with self.assertRaises(ValueError):
                    fewest_draws(worlds)


# ----------------------------------------------------------------------- randomized tests


class Randomized(unittest.TestCase):
    def test_labels_against_brute_force(self):
        rng = random.Random(63)
        for _ in range(300):
            labels = random_labels(rng)
            worlds = brute_worlds(labels)
            self.assertEqual(possible_assignments(labels), worlds, labels)
            self.assertEqual(
                possible_assignments(labels, every_label_wrong=False),
                brute_worlds(labels, every_label_wrong=False),
                labels,
            )
            chances = [brute_chance(labels, box) for box in range(len(labels))]
            self.assertEqual(
                [chance_one_draw_settles(labels, box) for box in range(len(labels))],
                chances,
                labels,
            )
            self.assertEqual(
                boxes_that_settle(labels),
                [box for box, chance in enumerate(chances) if chance == 1],
                labels,
            )

    def test_fewest_draws_against_brute_force(self):
        rng = random.Random(1063)
        for _ in range(250):
            size, boxes = rng.choice([(1, 2), (1, 3), (2, 2), (2, 3), (3, 2)])
            worlds = [
                tuple(
                    "".join(rng.choice("RWB") for _ in range(size))
                    for _ in range(boxes)
                )
                for _ in range(rng.randint(1, 5))
            ]
            expected = brute_fewest([tuple(map(canon, world)) for world in worlds])
            self.assertEqual(fewest_draws(worlds), expected, worlds)


if __name__ == "__main__":
    unittest.main()
