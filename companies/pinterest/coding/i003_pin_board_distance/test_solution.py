"""Tests for i003: Pin and board graph distance."""

import random
import time
import unittest

from solution import (
    BOARD_MOVES,
    MAX_LINK_WEIGHT,
    NO_PATH,
    PIN_HOPS,
    are_connected,
    board_distance,
    mixed_cost_distance,
    pin_distance,
    shortest_path_score,
    weighted_board_distance,
)

BOARDS = [
    ("travel", ["mountain", "lake", "hotel"]),
    ("decor", ["house", "pond", "hotel"]),
    ("doodle", ["picasso", "lake"]),
    ("cars", ["byd", "xpeng"]),
]
INF = float("inf")


def all_pairs(nodes, links):
    """Brute force: Floyd-Warshall over one-way (from, to, cost) links."""
    dist = {(a, b): 0 if a == b else INF for a in nodes for b in nodes}
    for a, b, cost in links:
        dist[a, b] = min(dist[a, b], cost)
    for k in nodes:
        for a in nodes:
            for b in nodes:
                dist[a, b] = min(dist[a, b], dist[a, k] + dist[k, b])
    return dist


def pin_links(entries):
    return [(a, b, 1) for _, pins in entries for a in pins for b in pins if a != b]


def closest(dist, left, right):
    best = min((dist[a, b] for a in left for b in right), default=INF)
    return -1 if best == INF else best


def random_entries(rng):
    pins = [f"p{i}" for i in range(rng.randint(1, 9))]
    entries = [
        (f"b{i}", [rng.choice(pins) for _ in range(rng.randint(0, 3))])
        for i in range(rng.randint(2, 7))
    ]
    entries.append(("b0", [rng.choice(pins)]))  # A repeated board name.
    return entries


def merged(entries):
    boards = {}
    for board, pins in entries:
        boards.setdefault(board, set()).update(pins)
    return boards


class PinDistanceTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(pin_distance(BOARDS, "mountain", "lake"), 1)
        self.assertEqual(pin_distance(BOARDS, "mountain", "house"), 2)
        self.assertEqual(pin_distance(BOARDS, "pond", "picasso"), 3)

    def test_connected(self):
        self.assertIs(are_connected(BOARDS, "pond", "picasso"), True)
        self.assertIs(are_connected(BOARDS, "mountain", "byd"), False)
        self.assertIs(are_connected(BOARDS, "byd", "byd"), True)

    def test_same_pin_and_no_path(self):
        self.assertEqual(NO_PATH, -1)
        self.assertEqual(pin_distance(BOARDS, "lake", "lake"), 0)
        self.assertEqual(pin_distance([("solo", ["a"])], "a", "a"), 0)
        self.assertEqual(pin_distance(BOARDS, "xpeng", "lake"), -1)

    def test_repeated_pins_and_boards(self):
        entries = [("x", ["a", "a", "b"]), ("x", ["c"])]
        self.assertEqual(pin_distance(entries, "a", "c"), 1)

    def test_pin_and_board_may_share_a_name(self):
        entries = [("a", ["b", "c"]), ("b", ["a", "d"])]
        self.assertEqual(pin_distance(entries, "b", "a"), -1)
        self.assertEqual(board_distance(entries, "a", "b"), -1)

    def test_names_are_case_sensitive(self):
        self.assertEqual(pin_distance([("x", ["a"]), ("y", ["A"])], "a", "A"), -1)

    def test_bad_input(self):
        for bad in ("travel", "nope", "", "  ", None, 3):
            with self.subTest(pin=bad):
                with self.assertRaises(ValueError):
                    pin_distance(BOARDS, bad, "lake")
                with self.assertRaises(ValueError):
                    pin_distance(BOARDS, "lake", bad)
                with self.assertRaises(ValueError):
                    are_connected(BOARDS, bad, bad)
        for entries in ([("x", "abc")], [("", ["a"])], [("x", ["a", ""])], [(1, ["a"])]):
            with self.subTest(entries=entries):
                with self.assertRaises(ValueError):
                    pin_distance(entries, "a", "a")

    def test_long_chain(self):
        entries = [(f"b{i}", [f"p{i}", f"p{i + 1}"]) for i in range(5000)]
        self.assertEqual(pin_distance(entries, "p0", "p5000"), 5000)
        self.assertEqual(board_distance(entries, "b0", "b4999"), 4998)

    def test_one_huge_board(self):
        entries = [("big", [f"p{i}" for i in range(20000)]), ("far", ["q"])]
        begin = time.perf_counter()
        self.assertEqual(pin_distance(entries, "p0", "q"), -1)
        self.assertLess(time.perf_counter() - begin, 3.0)


    def test_overlapping_huge_boards(self):
        # Every pin sits on 20 boards of 5,000 pins, so a repeated scan of the
        # boards would take about 500 million steps.
        pins = [f"p{i}" for i in range(5000)]
        entries = [(f"b{i}", pins) for i in range(20)] + [("far", ["q"])]
        begin = time.perf_counter()
        self.assertIs(are_connected(entries, "p0", "q"), False)
        self.assertLess(time.perf_counter() - begin, 3.0)


class BoardDistanceTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(board_distance(BOARDS, "travel", "decor"), 0)
        self.assertEqual(board_distance(BOARDS, "decor", "doodle"), 1)
        self.assertEqual(board_distance(BOARDS, "decor", "cars"), -1)

    def test_same_and_empty_board(self):
        entries = [("x", ["a"]), ("empty", [])]
        self.assertEqual(board_distance(entries, "x", "x"), 0)
        self.assertEqual(board_distance(entries, "x", "empty"), -1)
        self.assertEqual(board_distance(entries, "empty", "x"), -1)
        self.assertEqual(board_distance(entries, "empty", "empty"), -1)

    def test_closest_pin_is_not_the_first_one(self):
        entries = [
            ("s", ["s1", "s2"]), ("m1", ["s1", "x"]), ("m2", ["x", "t1"]),
            ("m3", ["s2", "t2"]), ("t", ["t1", "t2"]),
        ]
        self.assertEqual(board_distance(entries, "s", "t"), 1)

    def test_unknown_board(self):
        for bad in ("lake", "", None):
            with self.assertRaises(ValueError):
                board_distance(BOARDS, bad, "cars")
            with self.assertRaises(ValueError):
                board_distance(BOARDS, "cars", bad)

    def test_random_against_brute_force(self):
        rng = random.Random(3)
        for _ in range(300):
            entries = random_entries(rng)
            boards = merged(entries)
            pins = sorted(set().union(*boards.values()))
            dist = all_pairs(pins, pin_links(boards.items()))
            for _ in range(6):
                a, b = rng.choice(pins), rng.choice(pins)
                want = closest(dist, [a], [b])
                self.assertEqual(pin_distance(entries, a, b), want)
                self.assertEqual(are_connected(entries, a, b), want != -1)
                x, y = rng.choice(sorted(boards)), rng.choice(sorted(boards))
                self.assertEqual(
                    board_distance(entries, x, y), closest(dist, boards[x], boards[y])
                )


class ScoreTests(unittest.TestCase):
    def test_both_units(self):
        boards = dict(BOARDS)
        cases = [
            ("lake", "lake", 0, 0), ("mountain", "lake", 1, 0),
            ("mountain", "house", 2, 1), ("pond", "picasso", 3, 2),
        ]
        for start, end, hops, moves in cases:
            with self.subTest(start=start, end=end):
                self.assertEqual(shortest_path_score(boards, start, end), hops)
                self.assertEqual(shortest_path_score(boards, start, end, PIN_HOPS), hops)
                self.assertEqual(shortest_path_score(boards, start, end, BOARD_MOVES), moves)

    def test_unreachable_value(self):
        boards = dict(BOARDS)
        for unit in (PIN_HOPS, BOARD_MOVES):
            self.assertEqual(shortest_path_score(boards, "lake", "byd", unit), -1)
            self.assertIsNone(shortest_path_score(boards, "lake", "byd", unit, None))
            self.assertEqual(shortest_path_score(boards, "lake", "byd", unit, -9), -9)

    def test_bad_arguments(self):
        boards = dict(BOARDS)
        with self.assertRaises(ValueError):
            shortest_path_score(boards, "lake", "hotel", "miles")
        for bad in (0, 5, "none"):
            with self.assertRaises(ValueError):
                shortest_path_score(boards, "lake", "hotel", PIN_HOPS, bad)
        with self.assertRaises(ValueError):
            shortest_path_score(boards, "lake", "nope")


class WeightedTests(unittest.TestCase):
    ENTRIES = [("s", ["a", "b"]), ("t", ["d", "e"]), ("other", ["c"]), ("none", [])]

    def test_more_hops_can_cost_less(self):
        links = [("a", "d", 10), ("b", "c", 2), ("c", "e", 3)]
        self.assertEqual(weighted_board_distance(self.ENTRIES, links, "s", "t"), 5)
        self.assertEqual(weighted_board_distance(self.ENTRIES, links, "t", "s"), 5)

    def test_shared_pin_parallel_links_and_no_path(self):
        self.assertEqual(weighted_board_distance(self.ENTRIES, [], "s", "s"), 0)
        self.assertEqual(weighted_board_distance(self.ENTRIES, [], "s", "t"), -1)
        self.assertEqual(weighted_board_distance(self.ENTRIES, [], "s", "none"), -1)
        links = [("a", "d", 4), ("d", "a", 1.5)]
        self.assertEqual(weighted_board_distance(self.ENTRIES, links, "s", "t"), 1.5)
        self.assertEqual(
            weighted_board_distance(self.ENTRIES, [("a", "d", 0)], "s", "t"), 0
        )

    def test_bad_input(self):
        for weight in (-1, INF, float("nan"), "2", "\uff12", None, True, 1e101, 10 ** 400):
            with self.subTest(weight=weight):
                with self.assertRaises(ValueError):
                    weighted_board_distance(self.ENTRIES, [("a", "d", weight)], "s", "t")
        with self.assertRaises(ValueError):
            weighted_board_distance(self.ENTRIES, [("a", "zz", 1)], "s", "t")
        with self.assertRaises(ValueError):
            weighted_board_distance(self.ENTRIES, [], "s", "zz")

    def test_largest_weights_do_not_hide_a_route(self):
        links = [("a", "c", MAX_LINK_WEIGHT), ("c", "d", MAX_LINK_WEIGHT)]
        self.assertEqual(
            weighted_board_distance(self.ENTRIES, links, "s", "t"), 2 * MAX_LINK_WEIGHT
        )

    def test_later_link_lowers_a_waiting_cost(self):
        # The target e is first pushed at 9, and it may only be returned at 3.
        links = [("a", "e", 9), ("a", "c", 1), ("c", "e", 2), ("a", "a", 0)]
        self.assertEqual(weighted_board_distance(self.ENTRIES, links, "s", "t"), 3)

    def test_random_against_brute_force(self):
        rng = random.Random(33)
        for _ in range(300):
            entries = random_entries(rng)
            boards = merged(entries)
            pins = sorted(set().union(*boards.values()))
            links = [
                (rng.choice(pins), rng.choice(pins), rng.randint(0, 9))
                for _ in range(rng.randint(0, 14))
            ]
            dist = all_pairs(pins, links + [(b, a, w) for a, b, w in links])
            for x in boards:
                for y in boards:
                    self.assertEqual(
                        weighted_board_distance(entries, links, x, y),
                        closest(dist, boards[x], boards[y]),
                    )


class MixedCostTests(unittest.TestCase):
    def test_first_sight_is_not_final(self):
        links = [("s", "t", 1), ("s", "a", 0), ("a", "t", 0)]
        self.assertEqual(mixed_cost_distance(links, "s", "t"), 0)

    def test_links_are_one_way(self):
        self.assertEqual(mixed_cost_distance([("a", "b", 1)], "a", "b"), 1)
        self.assertEqual(mixed_cost_distance([("a", "b", 1)], "b", "a"), -1)
        self.assertEqual(mixed_cost_distance([], "a", "a"), 0)
        self.assertEqual(mixed_cost_distance([], "a", "b"), -1)

    def test_bad_input(self):
        for cost in (2, -1, 0.5, 1.0, True, None):
            with self.subTest(cost=cost):
                with self.assertRaises(ValueError):
                    mixed_cost_distance([("a", "b", cost)], "a", "b")
        with self.assertRaises(ValueError):
            mixed_cost_distance([("a", "", 1)], "a", "b")
        with self.assertRaises(ValueError):
            mixed_cost_distance([], None, "b")

    def test_random_against_brute_force(self):
        rng = random.Random(333)
        for _ in range(300):
            nodes = [f"n{i}" for i in range(rng.randint(1, 8))]
            links = [
                (rng.choice(nodes), rng.choice(nodes), rng.randint(0, 1))
                for _ in range(rng.randint(0, 16))
            ]
            dist = all_pairs(nodes, links)
            for a in nodes:
                for b in nodes:
                    self.assertEqual(
                        mixed_cost_distance(links, a, b), closest(dist, [a], [b])
                    )

    def test_agrees_with_board_distance(self):
        # Entering a board costs 1 and leaving it costs 0. The start and goal
        # nodes connect to the pins of the two boards at no cost.
        rng = random.Random(3333)
        for _ in range(200):
            entries = random_entries(rng)
            boards = merged(entries)
            x, y = rng.choice(sorted(boards)), rng.choice(sorted(boards))
            links = [("START", "pin:" + p, 0) for p in boards[x]]
            links += [("pin:" + p, "GOAL", 0) for p in boards[y]]
            for board, pins in boards.items():
                links += [("pin:" + p, "board:" + board, 1) for p in pins]
                links += [("board:" + board, "pin:" + p, 0) for p in pins]
            self.assertEqual(
                mixed_cost_distance(links, "START", "GOAL"), board_distance(entries, x, y)
            )


if __name__ == "__main__":
    unittest.main()
