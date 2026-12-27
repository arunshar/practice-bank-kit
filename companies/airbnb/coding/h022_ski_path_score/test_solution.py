"""Tests for h022: Ski path with the best score."""

import random
import unittest

from solution import best_ski_path, max_ski_score, max_ski_score_with_limit

REWARDS = {"START": 0, "ridge": 5, "bowl": 8, "glade": 4, "lodge": 3, "village": 10}
EDGES = [
    ("START", "ridge", 2),
    ("START", "bowl", 4),
    ("ridge", "glade", 1),
    ("ridge", "lodge", 2),
    ("bowl", "glade", 3),
    ("bowl", "lodge", 4),
    ("glade", "village", 7),
]
ENDS = ["lodge", "village"]


def all_paths(rewards, edges, start, ends):
    """Yield (score, names) for every path, by plain enumeration."""
    stack = [(rewards[start], [start])]
    while stack:
        score, names = stack.pop()
        if names[-1] in ends:
            yield score, names
        for source, target, cost in edges:
            if source == names[-1]:
                stack.append((score - cost + rewards[target], names + [target]))


def random_case(rng):
    """Return a small random graph without cycles, in shuffled order."""
    names = list("abcdefg")[: rng.randint(1, 7)]
    rng.shuffle(names)
    rewards = {name: rng.randint(-3, 6) for name in names}
    density = rng.choice([0.2, 0.5, 0.8])
    edges = []
    for i, source in enumerate(names):
        for target in names[i + 1:]:
            while rng.random() < density:
                edges.append((source, target, rng.randint(-2, 6)))
                if rng.random() < 0.8:
                    break
    rng.shuffle(edges)
    rewards = dict(sorted(rewards.items(), key=lambda _: rng.random()))
    start = names[0] if rng.random() < 0.7 else rng.choice(names)
    ends = [name for name in names if rng.random() < 0.4]
    return rewards, edges, start, ends


class ExampleTests(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(max_ski_score(REWARDS, EDGES, "START", ENDS), 9)

    def test_example_2_negative_best(self):
        self.assertEqual(
            max_ski_score({"START": 1, "END": 2}, [("START", "END", 10)], "START", ["END"]), -7
        )

    def test_example_3_no_path(self):
        self.assertIsNone(max_ski_score({"START": 1, "END": 2}, [], "START", ["END"]))

    def test_example_4_start_is_an_end(self):
        self.assertEqual(
            max_ski_score({"START": 4, "low": 1}, [("START", "low", 3)], "START", ["START", "low"]), 4
        )

    def test_example_5_through_an_end(self):
        rewards = {"START": 0, "hut": 2, "END": 9}
        edges = [("START", "hut", 1), ("hut", "END", 3)]
        self.assertEqual(max_ski_score(rewards, edges, "START", ["hut", "END"]), 7)


class ScoreTests(unittest.TestCase):
    def test_single_node(self):
        self.assertEqual(max_ski_score({"S": -2}, [], "S", ["S"]), -2)
        self.assertIsNone(max_ski_score({"S": -2}, [], "S", []))

    def test_score_zero_is_not_none(self):
        self.assertEqual(max_ski_score({"S": 0}, [], "S", ["S"]), 0)

    def test_parallel_edges_and_repeated_ends(self):
        edges = [("S", "E", 5), ("S", "E", 2), ("S", "E", 9)]
        self.assertEqual(max_ski_score({"S": 1, "E": 1}, edges, "S", ["E", "E"]), 0)

    def test_nodes_that_start_cannot_reach_do_not_help(self):
        rewards = {"S": 0, "other": 100, "E": 1}
        edges = [("other", "E", 0), ("S", "E", 1)]
        self.assertEqual(max_ski_score(rewards, edges, "S", ["E", "other"]), 0)

    def test_node_before_start_is_ignored(self):
        rewards = {"top": 50, "S": 1, "E": 1}
        edges = [("top", "S", 0), ("S", "E", 0)]
        self.assertEqual(max_ski_score(rewards, edges, "S", ["E"]), 2)

    def test_late_improvement_reaches_later_nodes(self):
        rewards = {"S": 0, "a": 1, "b": 9, "c": 0, "E": 0}
        edges = [("S", "c", 0), ("c", "E", 0), ("S", "a", 0), ("a", "b", 0), ("b", "c", 0)]
        self.assertEqual(max_ski_score(rewards, edges, "S", ["E"]), 10)

    def test_arguments_are_not_changed(self):
        rewards, edges, ends = dict(REWARDS), list(EDGES), list(ENDS)
        max_ski_score(rewards, edges, "START", ends)
        best_ski_path(rewards, edges, "START", ends)
        max_ski_score_with_limit(rewards, edges, "START", ends, 2)
        self.assertEqual((rewards, edges, ends), (REWARDS, EDGES, ENDS))

    def test_long_chain(self):
        size = 50_000
        names = [f"n{i:05d}" for i in range(size)]
        rewards = {name: 2 for name in names}
        edges = [(names[i], names[i + 1], 1) for i in range(size - 1)]
        self.assertEqual(max_ski_score(rewards, edges, names[0], [names[-1]]), size + 1)
        self.assertEqual(
            best_ski_path(rewards, edges, names[0], [names[-1]]), (size + 1, names)
        )
        self.assertEqual(
            max_ski_score_with_limit(rewards, edges, names[0], [names[-1]], size), size + 1
        )

    def test_many_paths(self):
        # 200 diamonds in a row give 2 ** 200 paths.
        rewards, edges = {"m0": 0}, []
        for i in range(200):
            rewards.update({f"a{i}": 3, f"b{i}": 1, f"m{i + 1}": 0})
            for side in "ab":
                edges.append((f"m{i}", f"{side}{i}", 1))
                edges.append((f"{side}{i}", f"m{i + 1}", 0))
        self.assertEqual(max_ski_score(rewards, edges, "m0", ["m200"]), 400)


class AdversarialTests(unittest.TestCase):
    def test_negative_costs_and_very_large_numbers(self):
        big = 10**30
        rewards = {"S": -big, "a": 0, "E": 1}
        edges = [("S", "a", -big), ("a", "E", 0), ("S", "E", -big + 1)]
        self.assertEqual(max_ski_score(rewards, edges, "S", {"E"}), 1)
        self.assertEqual(best_ski_path(rewards, edges, "S", {"E"}), (1, ["S", "a", "E"]))
        self.assertEqual(max_ski_score_with_limit(rewards, edges, "S", {"E"}, 1), 0)

    def test_equal_parallel_edges_do_not_repeat_a_node(self):
        edges = [("S", "E", 1), ("S", "E", 1)]
        self.assertEqual(best_ski_path({"S": 0, "E": 0}, edges, "S", ["E"]), (-1, ["S", "E"]))

    def test_huge_limit_stops_early(self):
        self.assertEqual(
            max_ski_score_with_limit(REWARDS, EDGES, "START", ENDS, 10**18), 9
        )

    def test_end_before_start_is_not_reachable(self):
        rewards = {"top": 9, "S": 0}
        for call in (max_ski_score, best_ski_path):
            self.assertIsNone(call(rewards, [("top", "S", 0)], "S", ["top"]))
        self.assertIsNone(max_ski_score_with_limit(rewards, [("top", "S", 0)], "S", ["top"], 5))


class PathTests(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(
            best_ski_path(REWARDS, EDGES, "START", ENDS),
            (9, ["START", "ridge", "glade", "village"]),
        )

    def test_no_path(self):
        self.assertIsNone(best_ski_path({"S": 1, "E": 2}, [("E", "S", 0)], "S", ["E"]))

    def test_tie_takes_the_smaller_name(self):
        rewards = {"S": 0, "a": 1, "b": 1, "E": 0}
        edges = [("S", "b", 0), ("S", "a", 0), ("b", "E", 0), ("a", "E", 0)]
        for order in (edges, edges[::-1]):
            self.assertEqual(best_ski_path(rewards, order, "S", ["E"]), (1, ["S", "a", "E"]))

    def test_tie_prefers_stopping_early(self):
        rewards = {"S": 2, "E": 3}
        self.assertEqual(best_ski_path(rewards, [("S", "E", 3)], "S", ["S", "E"]), (2, ["S"]))

    def test_tie_is_not_about_length(self):
        rewards = {"S": 0, "a": 0, "z": 0}
        edges = [("S", "z", 0), ("S", "a", 0), ("a", "z", 0)]
        self.assertEqual(best_ski_path(rewards, edges, "S", ["z"]), (0, ["S", "a", "z"]))


class LimitTests(unittest.TestCase):
    def test_example_1(self):
        expected = {0: None, 1: None, 2: 4, 3: 9, 100: 9}
        for limit, answer in expected.items():
            with self.subTest(limit=limit):
                self.assertEqual(
                    max_ski_score_with_limit(REWARDS, EDGES, "START", ENDS, limit), answer
                )

    def test_limit_zero(self):
        rewards = {"S": 4, "E": 9}
        edges = [("S", "E", 0)]
        self.assertEqual(max_ski_score_with_limit(rewards, edges, "S", ["S", "E"], 0), 4)
        self.assertIsNone(max_ski_score_with_limit(rewards, edges, "S", ["E"], 0))

    def test_fewer_runs_than_the_limit(self):
        rewards = {"S": 0, "a": -9, "E": 5}
        edges = [("S", "E", 1), ("S", "a", 0), ("a", "E", 0)]
        self.assertEqual(max_ski_score_with_limit(rewards, edges, "S", ["E"], 2), 4)

    def test_bad_limit(self):
        for limit in (-1, 1.0, "2", None, True):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                max_ski_score_with_limit(REWARDS, EDGES, "START", ENDS, limit)


class ValidationTests(unittest.TestCase):
    def check(self, rewards, edges, start, ends):
        with self.assertRaises(ValueError):
            max_ski_score(rewards, edges, start, ends)
        with self.assertRaises(ValueError):
            best_ski_path(rewards, edges, start, ends)
        with self.assertRaises(ValueError):
            max_ski_score_with_limit(rewards, edges, start, ends, 3)

    def test_cycles(self):
        rewards = {"S": 0, "a": 0, "b": 0, "E": 0}
        self.check(rewards, [("S", "a", 1), ("a", "b", 1), ("b", "a", 1)], "S", ["E"])
        self.check(rewards, [("S", "E", 1), ("a", "b", 1), ("b", "a", 1)], "S", ["E"])
        self.check(rewards, [("S", "E", 1), ("a", "a", 1)], "S", ["E"])

    def test_unknown_names(self):
        rewards = {"S": 0, "E": 0}
        self.check(rewards, [("S", "x", 1)], "S", ["E"])
        self.check(rewards, [("x", "E", 1)], "S", ["E"])
        self.check(rewards, [], "x", ["E"])
        self.check(rewards, [], "S", ["E", "x"])
        self.check({}, [], "S", [])

    def test_ends_as_one_string(self):
        self.check({"S": 0, "E": 0}, [("S", "E", 1)], "S", "E")

    def test_wrong_number_types(self):
        for bad in (1.5, "1", None, True):
            with self.subTest(bad=bad):
                self.check({"S": 0, "E": bad}, [("S", "E", 1)], "S", ["E"])
                self.check({"S": 0, "E": 0}, [("S", "E", bad)], "S", ["E"])


class RandomTests(unittest.TestCase):
    def test_against_enumeration(self):
        rng = random.Random(22)
        for _ in range(1500):
            rewards, edges, start, ends = random_case(rng)
            paths = list(all_paths(rewards, edges, start, ends))
            with self.subTest(rewards=rewards, edges=edges, start=start, ends=ends):
                if paths:
                    top = max(score for score, _ in paths)
                    names = min(path for score, path in paths if score == top)
                    self.assertEqual(max_ski_score(rewards, edges, start, ends), top)
                    self.assertEqual(best_ski_path(rewards, edges, start, ends), (top, names))
                else:
                    self.assertIsNone(max_ski_score(rewards, edges, start, ends))
                    self.assertIsNone(best_ski_path(rewards, edges, start, ends))
                for limit in range(4):
                    short = [score for score, path in paths if len(path) - 1 <= limit]
                    self.assertEqual(
                        max_ski_score_with_limit(rewards, edges, start, ends, limit),
                        max(short, default=None),
                    )


if __name__ == "__main__":
    unittest.main()
