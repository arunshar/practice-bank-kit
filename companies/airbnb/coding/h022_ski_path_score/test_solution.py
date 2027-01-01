"""Tests for h022: Ski path with the best score."""

import random
import unittest
from itertools import combinations_with_replacement

from solution import (
    MOST_ITEMS,
    best_ski_path,
    max_ski_score,
    max_ski_score_to_ends,
    max_ski_score_with_limit,
    max_team_score,
    max_team_score_small,
)

REPORTED_TRAVEL = [["start", "3", "A"], ["A", "4", "B"], ["B", "5", "END1"]]
REPORTED_POINTS = [["A", "5"], ["B", "6"], ["END1", "3"]]

TRAVEL = [
    ["start", "2", "ridge"],
    ["start", "4", "bowl"],
    ["ridge", "1", "glade"],
    ["ridge", "2", "END_lodge"],
    ["bowl", "3", "glade"],
    ["bowl", "4", "END_lodge"],
    ["glade", "7", "END_village"],
]
POINTS = [["ridge", "5"], ["bowl", "8"], ["glade", "4"], ["END_lodge", "3"], ["END_village", "10"]]


def all_paths(travel, points, start):
    """Yield (names, positions in travel) for every path to an END spot, by plain enumeration."""
    stack = [([start], [])]
    while stack:
        names, used = stack.pop()
        if names[-1][:3] == "END":
            yield names, used
        for i, (source, _, target) in enumerate(travel):
            if source == names[-1]:
                stack.append((names + [target], used + [i]))


def path_score(travel, points, names, used):
    reward = {name: int(value) for name, value in points}
    return sum(reward.get(n, 0) for n in names) - sum(int(travel[i][1]) for i in used)


def brute_team(travel, points, skiers, start, share_costs=False):
    """Try every choice of one path for each skier."""
    reward = {name: int(value) for name, value in points}
    best = None
    for team in combinations_with_replacement(list(all_paths(travel, points, start)), skiers):
        spots = {name for names, _ in team for name in names}
        paid = [i for _, used in team for i in used]
        if share_costs:
            paid = set(paid)
        score = sum(reward.get(n, 0) for n in spots) - sum(int(travel[i][1]) for i in paid)
        best = score if best is None else max(best, score)
    return best


def random_case(rng, most=7, low_reward=-3):
    """Return a small random graph without cycles, in shuffled order."""
    names = ["start", "a", "b", "END1", "c", "END2", "d"][: rng.randint(1, most)]
    rng.shuffle(names)
    density = rng.choice([0.2, 0.5, 0.8])
    travel = []
    for i, source in enumerate(names):
        for target in names[i + 1:]:
            while rng.random() < density:
                travel.append([source, str(rng.randint(-2, 6)), target])
                if rng.random() < 0.8:
                    break
    rng.shuffle(travel)
    points = [[n, str(rng.randint(low_reward, 6))] for n in names if rng.random() < 0.8]
    rng.shuffle(points)
    return travel, points


class ExampleTests(unittest.TestCase):
    def test_example_1_from_the_source(self):
        self.assertEqual(max_ski_score(REPORTED_TRAVEL, REPORTED_POINTS), 2)
        self.assertEqual(
            best_ski_path(REPORTED_TRAVEL, REPORTED_POINTS), (2, ["start", "A", "B", "END1"])
        )

    def test_example_2(self):
        self.assertEqual(max_ski_score(TRAVEL, POINTS), 9)

    def test_example_3_negative_best(self):
        self.assertEqual(max_ski_score([["start", "10", "END1"]], [["END1", "2"]]), -8)

    def test_example_4_no_path(self):
        self.assertIsNone(max_ski_score([["start", "3", "low"]], [["low", "1"]]))

    def test_example_5_through_an_end(self):
        travel = [["start", "1", "END_hut"], ["END_hut", "3", "END2"]]
        self.assertEqual(max_ski_score(travel, [["END_hut", "2"], ["END2", "9"]]), 7)


class ScoreTests(unittest.TestCase):
    def test_empty_input(self):
        self.assertIsNone(max_ski_score([], []))
        self.assertIsNone(max_ski_score([], [["END1", "5"]]))

    def test_start_can_be_an_end(self):
        self.assertEqual(max_ski_score([], [], start="END"), 0)
        self.assertEqual(max_ski_score([["END", "3", "low"]], [["END", "4"]], start="END"), 4)

    def test_start_reward_counts_when_it_is_listed(self):
        self.assertEqual(max_ski_score([["start", 1, "END"]], [["start", 5], ["END", 1]]), 5)

    def test_missing_rewards_are_zero(self):
        self.assertEqual(max_ski_score([["start", 1, "a"], ["a", 1, "END"]], []), -2)

    def test_end_rule_is_a_prefix_and_case_matters(self):
        for name, answer in (("END", -1), ("ENDING", -1), ("end1", None), ("theEND", None)):
            self.assertEqual(max_ski_score([["start", 1, name]], []), answer, name)

    def test_other_start_name(self):
        self.assertEqual(max_ski_score([["START", "1", "END"]], [["END", "3"]], "START"), 2)

    def test_parallel_runs(self):
        travel = [["start", "5", "END"], ["start", "2", "END"], ["start", "9", "END"]]
        self.assertEqual(max_ski_score(travel, []), -2)

    def test_spots_that_start_cannot_reach_do_not_help(self):
        travel = [["other", 0, "END"], ["start", 1, "END"], ["top", 0, "start"]]
        points = [["other", 100], ["END", 1], ["top", 50], ["END2", 70]]
        self.assertEqual(max_ski_score(travel, points), 0)

    def test_late_improvement_reaches_later_spots(self):
        travel = [["start", 0, "c"], ["c", 0, "END"], ["start", 0, "a"], ["a", 0, "b"], ["b", 0, "c"]]
        self.assertEqual(max_ski_score(travel, [["a", 1], ["b", 9]]), 10)

    def test_arguments_are_not_changed(self):
        travel, points = [list(r) for r in TRAVEL], [list(p) for p in POINTS]
        for call in (max_ski_score, best_ski_path):
            call(travel, points)
        max_ski_score_with_limit(travel, points, 2)
        max_team_score(travel, points, 2)
        max_team_score_small(travel, points, 2)
        self.assertEqual((travel, points), (TRAVEL, POINTS))

    def test_very_large_numbers(self):
        big = 10**30
        travel = [["start", str(-big), "a"], ["a", "0", "END"], ["start", str(1 - big), "END"]]
        points = [["start", str(-big)], ["END", "1"]]
        self.assertEqual(max_ski_score(travel, points), 1)
        self.assertEqual(best_ski_path(travel, points), (1, ["start", "a", "END"]))
        self.assertEqual(max_ski_score_with_limit(travel, points, 1), 0)

    def test_long_chain(self):
        size = 50_000
        names = ["start"] + [f"n{i:05d}" for i in range(size)] + ["END"]
        travel = [[a, "1", b] for a, b in zip(names, names[1:])]
        points = [[name, "2"] for name in names[1:]]
        answer = size + 1
        self.assertEqual(max_ski_score(travel, points), answer)
        self.assertEqual(best_ski_path(travel, points), (answer, names))
        self.assertEqual(max_ski_score_with_limit(travel, points, size + 1), answer)

    def test_many_paths(self):
        # 200 diamonds in a row give 2 ** 200 paths.
        travel, points, here = [], [], "start"
        for i in range(200):
            there = f"m{i}" if i < 199 else "END"
            points += [[f"a{i}", 3], [f"b{i}", 1]]
            for side in "ab":
                travel += [[here, 1, f"{side}{i}"], [f"{side}{i}", 0, there]]
            here = there
        self.assertEqual(max_ski_score(travel, points), 400)


class AdversarialTests(unittest.TestCase):
    def test_a_costly_first_run_can_still_win(self):
        # Every greedy step prefers the left side, and the order of the rows is reversed.
        travel = [
            ["d", 0, "END"], ["c", 0, "END"], ["b", 9, "d"], ["a", 0, "c"],
            ["start", 8, "b"], ["start", 0, "a"],
        ]
        points = [["a", 3], ["c", 3], ["d", 30]]
        self.assertEqual(max_ski_score(travel, points), 13)
        self.assertEqual(best_ski_path(travel, points), (13, ["start", "b", "d", "END"]))
        self.assertEqual(max_team_score(travel, points, 2), 19)
        self.assertEqual(max_team_score_small(travel, points, 2), 19)

    def test_skiers_undo_an_earlier_choice(self):
        # One skier takes a and b. Two skiers collect more when they swap the second half.
        travel = [
            ["start", 0, "a"], ["start", 0, "c"], ["a", 0, "b"], ["a", 2, "d"],
            ["c", 0, "b"], ["b", 0, "END"], ["d", 0, "END"],
        ]
        points = [["a", 10], ["b", 10], ["c", 7], ["d", 9]]
        for skiers, answer in ((1, 20), (2, 34), (3, 34)):
            with self.subTest(skiers=skiers):
                self.assertEqual(max_team_score(travel, points, skiers), answer)
                self.assertEqual(max_team_score_small(travel, points, skiers), answer)


class EndsTests(unittest.TestCase):
    def test_named_ends(self):
        self.assertEqual(max_ski_score_to_ends(TRAVEL, POINTS, ["glade"]), 6)
        self.assertEqual(max_ski_score_to_ends(TRAVEL, POINTS, {"start", "bowl", "bowl"}), 4)
        self.assertEqual(max_ski_score_to_ends(TRAVEL, POINTS, ["start"]), 0)
        self.assertEqual(max_ski_score_to_ends(TRAVEL, POINTS, ["nowhere", "glade"]), 6)
        self.assertIsNone(max_ski_score_to_ends(TRAVEL, POINTS, []))

    def test_one_string_is_refused(self):
        with self.assertRaises(ValueError):
            max_ski_score_to_ends(TRAVEL, POINTS, "glade")


class PathTests(unittest.TestCase):
    def test_example_2(self):
        self.assertEqual(
            best_ski_path(TRAVEL, POINTS), (9, ["start", "ridge", "glade", "END_village"])
        )

    def test_no_path(self):
        self.assertIsNone(best_ski_path([["END", 0, "start"]], []))

    def test_tie_takes_the_smaller_name(self):
        travel = [["start", 0, "b"], ["start", 0, "a"], ["b", 0, "END"], ["a", 0, "END"]]
        for order in (travel, travel[::-1]):
            self.assertEqual(
                best_ski_path(order, [["a", 1], ["b", 1]]), (1, ["start", "a", "END"])
            )

    def test_tie_prefers_stopping_early(self):
        travel = [["start", 0, "END1"], ["END1", 3, "END2"]]
        self.assertEqual(best_ski_path(travel, [["END2", 3]]), (0, ["start", "END1"]))

    def test_tie_is_not_about_length(self):
        travel = [["start", 0, "END"], ["start", 0, "A"], ["A", 0, "END"]]
        self.assertEqual(best_ski_path(travel, []), (0, ["start", "A", "END"]))


class LimitTests(unittest.TestCase):
    def test_example_2(self):
        expected = {0: None, 1: None, 2: 4, 3: 9, 10**18: 9}
        for limit, answer in expected.items():
            with self.subTest(limit=limit):
                self.assertEqual(max_ski_score_with_limit(TRAVEL, POINTS, limit), answer)

    def test_limit_zero(self):
        travel, points = [["END", 0, "END2"]], [["END", 4], ["END2", 9]]
        self.assertEqual(max_ski_score_with_limit(travel, points, 0, "END"), 4)
        self.assertEqual(max_ski_score_with_limit(travel, points, 1, "END"), 13)

    def test_fewer_runs_than_the_limit(self):
        travel = [["start", 1, "END"], ["start", 0, "a"], ["a", 0, "END"]]
        self.assertEqual(max_ski_score_with_limit(travel, [["a", -9], ["END", 5]], 2), 4)

    def test_bad_limit(self):
        for limit in (-1, 1.0, "2", None, True):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                max_ski_score_with_limit(TRAVEL, POINTS, limit)


class TeamTests(unittest.TestCase):
    def test_example_2(self):
        for skiers, answer in ((1, 9), (2, 12), (3, 8)):
            with self.subTest(skiers=skiers):
                self.assertEqual(max_team_score(TRAVEL, POINTS, skiers), answer)
                self.assertEqual(max_team_score_small(TRAVEL, POINTS, skiers), answer)
        self.assertEqual(max_team_score_small(TRAVEL, POINTS, 3, share_costs=True), 12)

    def test_repeating_the_best_single_path_is_not_enough(self):
        # The best single path is start, a, c, END for 14. After it, the second skier can
        # add only 8. The best team sends one skier through a and d and one through b and c.
        travel = [
            ["start", 0, "a"], ["start", 0, "b"], ["a", 1, "c"], ["b", 1, "c"],
            ["c", 0, "END"], ["a", 9, "d"], ["d", 0, "END"],
        ]
        points = [["a", 10], ["b", 9], ["c", 5], ["d", 12]]
        self.assertEqual(max_ski_score(travel, points), 14)
        self.assertEqual(max_team_score(travel, points, 2), 26)

    def test_no_path_and_start_as_end(self):
        for solve in (max_team_score, max_team_score_small):
            self.assertIsNone(solve([["start", 1, "a"]], [], 3))
            self.assertEqual(solve([], [["END", 4]], 3, "END"), 4)

    def test_many_skiers(self):
        # Two skiers collect everything. Every other skier pays 4 for the cheapest path.
        skiers = 10**12
        self.assertEqual(max_team_score(TRAVEL, POINTS, skiers), 12 - 4 * (skiers - 2))

    def test_negative_reward(self):
        travel, points = [["start", 0, "a"], ["a", 1, "END"]], [["a", -5], ["END", 1]]
        self.assertEqual(max_team_score_small(travel, points, 2), -6)
        with self.assertRaises(ValueError):
            max_team_score(travel, points, 2)

    def test_size_limit_of_the_small_version(self):
        names = ["start"] + [f"n{i}" for i in range(MOST_ITEMS - 2)] + ["END"]
        travel = [[a, 1, b] for a, b in zip(names, names[1:])]
        self.assertEqual(max_team_score_small(travel, [], 2), -2 * (MOST_ITEMS - 1))
        with self.assertRaises(ValueError):
            max_team_score_small(travel, [["extra", 1]], 2)
        with self.assertRaises(ValueError):
            max_team_score_small(travel, [], 2, share_costs=True)

    def test_bad_team_size(self):
        for skiers in (0, -1, 1.5, True, "2"):
            for solve in (max_team_score, max_team_score_small):
                with self.subTest(skiers=skiers), self.assertRaises(ValueError):
                    solve(TRAVEL, POINTS, skiers)

    def test_random_against_enumeration(self):
        rng = random.Random(220)
        for _ in range(500):
            travel, points = random_case(rng, most=6, low_reward=rng.choice([-3, 0]))
            if len(travel) > 9:
                continue
            skiers = rng.randint(1, 3)
            expected = brute_team(travel, points, skiers, "start")
            self.assertEqual(
                max_team_score_small(travel, points, skiers), expected, (travel, points, skiers)
            )
            if all(int(reward) >= 0 for _, reward in points):
                self.assertEqual(
                    max_team_score(travel, points, skiers), expected, (travel, points, skiers)
                )
            self.assertEqual(
                max_team_score_small(travel, points, skiers, share_costs=True),
                brute_team(travel, points, skiers, "start", share_costs=True),
                (travel, points, skiers),
            )


class ValidationTests(unittest.TestCase):
    def check(self, travel, points, start="start"):
        calls = (
            lambda: max_ski_score(travel, points, start),
            lambda: best_ski_path(travel, points, start),
            lambda: max_ski_score_with_limit(travel, points, 3, start),
            lambda: max_ski_score_to_ends(travel, points, ["END"], start),
            lambda: max_team_score(travel, points, 2, start),
            lambda: max_team_score_small(travel, points, 2, start),
        )
        for call in calls:
            with self.assertRaises(ValueError):
                call()

    def test_cycles(self):
        self.check([["start", 1, "a"], ["a", 1, "b"], ["b", 1, "a"]], [])
        self.check([["start", 1, "END"], ["a", 1, "b"], ["b", 1, "a"]], [])
        self.check([["start", 1, "END"], ["a", 1, "a"]], [])

    def test_bad_numbers(self):
        for bad in (1.5, "1.5", "", " 3", "x", "\u0663", None, True):
            with self.subTest(bad=bad):
                self.check([["start", 1, "END"]], [["END", bad]])
                self.check([["start", bad, "END"]], [])

    def test_bad_rows_and_names(self):
        self.check([["start", 1]], [])
        self.check([["start", 1, "END", 2]], [])
        for name in (7, None, ["END"]):
            self.check([["start", 1, name]], [])
            self.check([["start", 1, "END"]], [[name, 1]])
            self.check([], [], start=name)
        self.check([["start", 1, "END"]], [["END", 1], ["END", 1]])

    def test_signs_in_strings(self):
        self.assertEqual(max_ski_score([["start", "-3", "END"]], [["END", "+4"]]), 7)


class RandomTests(unittest.TestCase):
    def test_against_enumeration(self):
        rng = random.Random(22)
        for _ in range(1500):
            travel, points = random_case(rng)
            scored = [
                (path_score(travel, points, names, used), names)
                for names, used in all_paths(travel, points, "start")
            ]
            with self.subTest(travel=travel, points=points):
                if scored:
                    top = max(score for score, _ in scored)
                    names = min(path for score, path in scored if score == top)
                    self.assertEqual(max_ski_score(travel, points), top)
                    self.assertEqual(best_ski_path(travel, points), (top, names))
                else:
                    self.assertIsNone(max_ski_score(travel, points))
                    self.assertIsNone(best_ski_path(travel, points))
                for limit in range(4):
                    short = [score for score, path in scored if len(path) - 1 <= limit]
                    self.assertEqual(
                        max_ski_score_with_limit(travel, points, limit), max(short, default=None)
                    )


if __name__ == "__main__":
    unittest.main()
