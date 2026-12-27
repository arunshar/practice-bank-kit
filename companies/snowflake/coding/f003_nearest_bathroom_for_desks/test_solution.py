import copy
import itertools
import random
import tracemalloc
import unittest

from solution import (
    NearestTargetStream,
    assigned_cake,
    best_assignment,
    closest_pairs_first,
    closest_person_cake,
    desk_distances,
    desk_distances_with_obstacles,
    fill_gate_distances,
    nearest_cake_from,
    nearest_opposite_distances,
    nearest_target_distances,
    overwrite_with_distances,
    shortest_path,
)

E = 2147483647
INF = float("inf")


# --- brute-force helpers -------------------------------------------------


def cells_with(grid, wanted):
    return [
        (r, c)
        for r, row in enumerate(grid)
        for c, value in enumerate(row)
        if value == wanted
    ]


def relax(open_cells, sources, no_pass=()):
    """Repeat full sweeps until no distance gets smaller.

    no_pass holds cells where a trip may start but which it may not cross.
    """
    best = {cell: INF for cell in open_cells}
    for cell in sources:
        best[cell] = 0
    moved = True
    while moved:
        moved = False
        for r, c in open_cells:
            for near in ((r, c + 1), (r + 1, c), (r, c - 1), (r - 1, c)):
                if near in best and near not in no_pass:
                    if best[near] + 1 < best[r, c]:
                        best[r, c] = best[near] + 1
                        moved = True
    return best


def finite(value):
    return -1 if value == INF else value


def random_grid(rng, values, weights):
    rows, cols = rng.randint(1, 6), rng.randint(1, 6)
    return [rng.choices(values, weights, k=cols) for _ in range(rows)]


def people_and_cakes(cells):
    people = [i for i, v in enumerate(cells) if v == 1]
    cakes = [i for i, v in enumerate(cells) if v == 2]
    return people, cakes


def total(pairs):
    return sum(abs(a - b) for a, b in pairs)


# --- grid problems -------------------------------------------------------


class DeskTests(unittest.TestCase):
    def test_example_two_bathrooms(self):
        grid = [list("B__D"), list("_D__"), list("D__B")]
        before = copy.deepcopy(grid)
        self.assertEqual(desk_distances(grid), {(0, 3): 2, (1, 1): 2, (2, 0): 2})
        self.assertEqual(grid, before)

    def test_example_walk_past_a_desk(self):
        self.assertEqual(desk_distances(["BDD"]), {(0, 1): 1, (0, 2): 2})

    def test_example_no_bathroom(self):
        self.assertEqual(desk_distances(["D_", "_D"]), {(0, 0): -1, (1, 1): -1})

    def test_empty_grid_and_no_desks(self):
        for grid in ([], [[]], ["B"], ["_"], ["B_", "_B"]):
            self.assertEqual(desk_distances(grid), {})

    def test_no_wrap_around_the_edges(self):
        self.assertEqual(desk_distances(["B__D"]), {(0, 3): 3})
        self.assertEqual(desk_distances(["B", "_", "_", "D"]), {(3, 0): 3})

    def test_corner_touch_is_two_steps(self):
        self.assertEqual(desk_distances(["B_", "_D"]), {(1, 1): 2})

    def test_bad_input(self):
        for bad in (["BD", "B"], ["B", "BD"], ["B#D"], ["b"], ["BX"], [["B", 0]],
                    [["B", ""]], [["BD"]], [["B", None]]):
            with self.assertRaises(ValueError):
                desk_distances(bad)

    def test_letters_that_only_look_right(self):
        for bad in (["\uff22D"], ["\u0412D"], ["B D"], ["B\u00a0D"]):
            with self.assertRaises(ValueError):
                desk_distances(bad)

    def test_large_open_grid(self):
        size = 300
        grid = [["_"] * size for _ in range(size)]
        grid[0][0] = "B"
        grid[-1][-1] = "D"
        self.assertEqual(
            desk_distances(grid), {(size - 1, size - 1): 2 * size - 2}
        )

    def test_random_against_brute_force(self):
        rng = random.Random(3)
        for _ in range(500):
            grid = random_grid(rng, "BD_", rng.choice([(1, 3, 6), (1, 1, 1), (0, 1, 1)]))
            baths = cells_with(grid, "B")
            expected = {
                (r, c): min((abs(r - a) + abs(c - b) for a, b in baths), default=-1)
                for r, c in cells_with(grid, "D")
            }
            self.assertEqual(desk_distances(grid), expected)


class ObstacleTests(unittest.TestCase):
    def test_example_around_a_wall(self):
        grid = ["B#D", "_#_", "___"]
        self.assertEqual(desk_distances_with_obstacles(grid), {(0, 2): 6})

    def test_example_desks_block(self):
        grid = ["BDD", "___"]
        self.assertEqual(
            desk_distances_with_obstacles(grid), {(0, 1): 1, (0, 2): 2}
        )
        self.assertEqual(
            desk_distances_with_obstacles(grid, desks_block=True),
            {(0, 1): 1, (0, 2): 4},
        )

    def test_unreachable(self):
        self.assertEqual(desk_distances_with_obstacles(["B#D"]), {(0, 2): -1})
        self.assertEqual(
            desk_distances_with_obstacles(["BDD"], desks_block=True),
            {(0, 1): 1, (0, 2): -1},
        )
        self.assertEqual(
            desk_distances_with_obstacles(["B#", "#D"]), {(1, 1): -1}
        )

    def test_empty_and_bad_input(self):
        self.assertEqual(desk_distances_with_obstacles([]), {})
        self.assertEqual(desk_distances_with_obstacles([[]]), {})
        for bad in (["B#", "D"], ["B?"]):
            with self.assertRaises(ValueError):
                desk_distances_with_obstacles(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(4)
        for _ in range(500):
            grid = random_grid(rng, "BD_#", rng.choice([(1, 3, 5, 3), (1, 5, 1, 1)]))
            baths, desks = cells_with(grid, "B"), cells_with(grid, "D")
            walkable = baths + desks + cells_with(grid, "_")
            for block in (False, True):
                best = relax(walkable, baths, set(desks) if block else ())
                self.assertEqual(
                    desk_distances_with_obstacles(grid, block),
                    {desk: finite(best[desk]) for desk in desks},
                )


class OverwriteTests(unittest.TestCase):
    def check(self, rows, expected):
        grid = [list(row) for row in rows]
        first_row = grid[0] if grid else None
        self.assertIsNone(overwrite_with_distances(grid))
        self.assertEqual(grid, expected)
        if grid:
            self.assertIs(grid[0], first_row)

    def test_example(self):
        self.check(
            ["B__D", "_D__", "D__B"], [[0, 1, 2, 2], [1, 2, 2, 1], [2, 2, 1, 0]]
        )

    def test_every_direction(self):
        self.check(["_B"], [[1, 0]])
        self.check(["B_"], [[0, 1]])
        self.check(["_", "B"], [[1], [0]])
        self.check(["B", "_"], [[0], [1]])

    def test_no_bathroom_and_empty(self):
        self.check(["D_", "__"], [[-1, -1], [-1, -1]])
        self.check([], [])
        self.check([""], [[]])

    def test_extra_memory_does_not_grow_with_the_row(self):
        grid = [["_"] * 100_000]  # No bathroom, so every cell is reset at the end.
        tracemalloc.start()
        try:
            overwrite_with_distances(grid)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertEqual(grid, [[-1] * 100_000])
        self.assertLess(peak, 100_000)

    def test_bad_input_changes_nothing(self):
        for bad in ([["B", "_"], ["_"]], [["B", "_"], ["_", "#"]]):
            before = copy.deepcopy(bad)
            with self.assertRaises(ValueError):
                overwrite_with_distances(bad)
            self.assertEqual(bad, before)

    def test_random_against_brute_force(self):
        rng = random.Random(5)
        for _ in range(500):
            grid = random_grid(rng, "BD_", rng.choice([(1, 3, 8), (0, 1, 1)]))
            baths = cells_with(grid, "B")
            expected = [
                [
                    min((abs(r - a) + abs(c - b) for a, b in baths), default=-1)
                    for c in range(len(row))
                ]
                for r, row in enumerate(grid)
            ]
            self.check(grid, expected)


class GateTests(unittest.TestCase):
    def check(self, rooms, expected):
        self.assertIsNone(fill_gate_distances(rooms))
        self.assertEqual(rooms, expected)

    def test_example(self):
        self.check(
            [[E, 0, E, E], [E, -1, -1, E], [E, E, E, 0]],
            [[1, 0, 1, 2], [2, -1, -1, 1], [3, 2, 1, 0]],
        )

    def test_cut_off_no_gate_and_empty(self):
        self.check([[0, -1, E]], [[0, -1, E]])
        self.check([[E, E], [E, E]], [[E, E], [E, E]])
        self.check([], [])
        self.check([[]], [[]])

    def test_bad_input_changes_nothing(self):
        for bad in ([[0, E], [E]], [[0, E], [E, 5]], [[0, E], [E, False]]):
            before = copy.deepcopy(bad)
            with self.assertRaises(ValueError):
                fill_gate_distances(bad)
            self.assertEqual(bad, before)

    def test_long_corridor(self):
        self.check([[0] + [E] * 49999], [list(range(50000))])

    def test_random_against_brute_force(self):
        rng = random.Random(6)
        for _ in range(400):
            rooms = random_grid(rng, [-1, 0, E], rng.choice([(3, 1, 6), (5, 1, 5)]))
            gates = cells_with(rooms, 0)
            best = relax(gates + cells_with(rooms, E), gates)
            expected = [
                [
                    -1 if v == -1 else (E if best[r, c] == INF else best[r, c])
                    for c, v in enumerate(row)
                ]
                for r, row in enumerate(rooms)
            ]
            self.check(rooms, expected)


class PathTests(unittest.TestCase):
    def check_path(self, grid, start, target, steps):
        path = shortest_path(grid, start, target)
        self.assertEqual(len(path), steps + 1)
        self.assertEqual((path[0], path[-1]), (start, target))
        for (r, c), (a, b) in zip(path, path[1:]):
            self.assertEqual(abs(r - a) + abs(c - b), 1)
        for r, c in path:
            self.assertEqual(grid[r][c], 0)

    def test_example(self):
        grid = [[0, 1, 0], [0, 1, 0], [0, 0, 0]]
        self.assertEqual(
            shortest_path(grid, (0, 0), (0, 2)),
            [(0, 0), (1, 0), (2, 0), (2, 1), (2, 2), (1, 2), (0, 2)],
        )

    def test_start_is_target(self):
        self.assertEqual(shortest_path([[0]], (0, 0), (0, 0)), [(0, 0)])
        self.assertEqual(shortest_path([[1]], (0, 0), (0, 0)), [])

    def test_no_path(self):
        self.assertEqual(shortest_path([[0, 1, 0]], (0, 0), (0, 2)), [])
        self.assertEqual(shortest_path([[1, 0]], (0, 0), (0, 1)), [])
        self.assertEqual(shortest_path([[0, 1]], (0, 0), (0, 1)), [])

    def test_bad_input(self):
        good = [[0, 0], [0, 0]]
        for cell in ((-1, 0), (0, -1), (2, 0), (0, 2)):
            with self.assertRaises(ValueError):
                shortest_path(good, cell, (0, 0))
            with self.assertRaises(ValueError):
                shortest_path(good, (0, 0), cell)
        for bad in ([[0, 0], [0]], [[0, 2]], [[0, True]], []):
            with self.assertRaises(ValueError):
                shortest_path(bad, (0, 0), (0, 0))

    def test_long_corridor(self):
        self.check_path([[0] * 5000], (0, 0), (0, 4999), 4999)

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(500):
            grid = random_grid(rng, [0, 1], (3, 1))
            free = cells_with(grid, 0)
            if not free:
                continue
            start, target = rng.choice(free), rng.choice(free)
            steps = relax(free, [target])[start]
            if steps == INF:
                self.assertEqual(shortest_path(grid, start, target), [])
            else:
                self.check_path(grid, start, target, steps)


# --- line problems -------------------------------------------------------


class ClosestPairTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(closest_person_cake([0, 1, 0, 0, 2, 0, 1]), 2)

    def test_edges(self):
        self.assertEqual(closest_person_cake([1, 0, 0, 2]), 3)
        self.assertEqual(closest_person_cake([2, 0, 0, 1]), 3)
        self.assertEqual(closest_person_cake([2, 1]), 1)
        self.assertEqual(closest_person_cake([1, 0, 2, 0, 0, 0, 1]), 2)

    def test_missing_kind(self):
        for cells in ([], [0], [1], [2, 2], [1, 0, 1]):
            self.assertEqual(closest_person_cake(cells), -1)

    def test_bad_values(self):
        for bad in ([3], [-1], [1, True], [1, "2"], [1, 2.0]):
            with self.assertRaises(ValueError):
                closest_person_cake(bad)
            with self.assertRaises(ValueError):
                nearest_opposite_distances(bad)

    def test_nearest_opposite_example(self):
        self.assertEqual(
            nearest_opposite_distances([0, 1, 0, 0, 2, 0, 1]),
            [None, 3, None, None, 2, None, 2],
        )
        self.assertEqual(nearest_opposite_distances([1, 0, 1]), [-1, None, -1])
        self.assertEqual(nearest_opposite_distances([]), [])

    def test_random_against_brute_force(self):
        rng = random.Random(8)
        for _ in range(800):
            cells = rng.choices([0, 1, 2], (4, 1, 1), k=rng.randint(0, 12))
            people, cakes = people_and_cakes(cells)
            self.assertEqual(
                closest_person_cake(cells),
                min((abs(p - c) for p in people for c in cakes), default=-1),
            )
            others = {1: cakes, 2: people}
            self.assertEqual(
                nearest_opposite_distances(cells),
                [
                    None if v == 0
                    else min((abs(i - j) for j in others[v]), default=-1)
                    for i, v in enumerate(cells)
                ],
            )


class TargetTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(nearest_target_distances("abcab", "c"), [2, 1, 0, 1, 2])
        self.assertEqual(
            nearest_target_distances("caabbac", "c"), [0, 1, 2, 3, 2, 1, 0]
        )

    def test_target_at_either_end_missing_and_empty(self):
        self.assertEqual(nearest_target_distances("cab", "c"), [0, 1, 2])
        self.assertEqual(nearest_target_distances("abc", "c"), [2, 1, 0])
        self.assertEqual(nearest_target_distances("ab", "c"), [-1, -1])
        self.assertEqual(nearest_target_distances("", "c"), [])

    def test_random_against_brute_force(self):
        rng = random.Random(9)
        for _ in range(600):
            text = "".join(rng.choices("abc", (3, 3, 1), k=rng.randint(0, 12)))
            spots = [i for i, v in enumerate(text) if v == "c"]
            self.assertEqual(
                nearest_target_distances(text, "c"),
                [min((abs(i - j) for j in spots), default=-1)
                 for i in range(len(text))],
            )


class StreamTests(unittest.TestCase):
    def test_example(self):
        stream = NearestTargetStream("c")
        self.assertEqual(
            [stream.push(v) for v in "abcabbc"],
            [[], [], [(0, 2), (1, 1), (2, 0)], [(3, 1)], [], [(4, 2)],
             [(5, 1), (6, 0)]],
        )
        self.assertEqual(stream.finish(), [])

    def test_finish_reports_open_answers(self):
        stream = NearestTargetStream("c")
        self.assertEqual(
            [stream.push(v) for v in "cab"], [[(0, 0)], [(1, 1)], []]
        )
        self.assertEqual(stream.finish(), [(2, 2)])

    def test_no_target_and_empty(self):
        stream = NearestTargetStream("c")
        self.assertEqual([stream.push(v) for v in "ab"], [[], []])
        self.assertEqual(stream.finish(), [(0, -1), (1, -1)])
        self.assertEqual(NearestTargetStream("c").finish(), [])

    def test_use_after_finish(self):
        stream = NearestTargetStream("c")
        stream.finish()
        with self.assertRaises(ValueError):
            stream.push("a")
        with self.assertRaises(ValueError):
            stream.finish()

    def test_random_answers_are_right_and_as_early_as_possible(self):
        rng = random.Random(10)

        def nearest(text, i):
            return min((abs(i - j) for j, v in enumerate(text) if v == "c"),
                       default=-1)

        for _ in range(400):
            text = "".join(rng.choices("abc", (3, 3, 1), k=rng.randint(0, 14)))
            stream = NearestTargetStream("c")
            seen = []
            for end in range(1, len(text) + 1):
                seen += stream.push(text[end - 1])
                prefix = text[:end]
                # An answer is final when a target right now changes nothing.
                final = [
                    (i, nearest(prefix, i))
                    for i in range(end)
                    if nearest(prefix, i) == nearest(prefix + "c", i)
                ]
                self.assertEqual(seen, final)
            seen += stream.finish()
            self.assertEqual(seen, [(i, nearest(text, i)) for i in range(len(text))])


class StartTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(nearest_cake_from([0, 1, 0, 0, 0, 1], 3), 2)
        self.assertEqual(nearest_cake_from([1, 0, 0, 0], 3), 3)
        self.assertEqual(nearest_cake_from([0, 0, 0, 1], 0), 3)
        self.assertEqual(nearest_cake_from([0, 1], 1), 0)
        self.assertEqual(nearest_cake_from([0, 0], 1), -1)

    def test_no_wrap_to_the_end(self):
        self.assertEqual(nearest_cake_from([0, 0, 0, 1, 1], 0), 3)

    def test_bad_input(self):
        for cells, start in (([0, 1], -1), ([0, 1], 2), ([], 0), ([0, 2], 0)):
            with self.assertRaises(ValueError):
                nearest_cake_from(cells, start)

    def test_random_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(500):
            cells = rng.choices([0, 1], (4, 1), k=rng.randint(1, 10))
            start = rng.randrange(len(cells))
            self.assertEqual(
                nearest_cake_from(cells, start),
                min((abs(start - i) for i, v in enumerate(cells) if v), default=-1),
            )


# --- matching ------------------------------------------------------------


def brute_assignment(cells):
    """Smallest (total, cake list) over every ordered choice of cakes."""
    people, cakes = people_and_cakes(cells)
    if len(people) > len(cakes):
        return None
    _, chosen = min(
        (total(zip(people, option)), option)
        for option in itertools.permutations(cakes, len(people))
    )
    return dict(zip(people, chosen))


def brute_pairs(cells):
    people, cakes = people_and_cakes(cells)
    pairs = []
    while people and cakes:
        _, p, c = min((abs(p - c), p, c) for p in people for c in cakes)
        pairs.append((p, c))
        people.remove(p)
        cakes.remove(c)
    return pairs


class AssignmentTests(unittest.TestCase):
    def test_source_example_greedy_is_worse(self):
        cells = [1, 0, 2, 1, 0, 2]  # people at 0 and 3, cakes at 2 and 5
        self.assertEqual(best_assignment(cells), {0: 2, 3: 5})
        self.assertEqual(total(best_assignment(cells).items()), 4)
        self.assertEqual(closest_pairs_first(cells), [(3, 2), (0, 5)])
        self.assertEqual(total(closest_pairs_first(cells)), 6)
        self.assertEqual(assigned_cake(cells, 0), 2)
        self.assertEqual(assigned_cake(cells, 3), 5)

    def test_more_people_than_cakes(self):
        self.assertIsNone(best_assignment([1, 2, 1]))
        self.assertEqual(assigned_cake([1, 2, 1], 0), -1)
        self.assertEqual(closest_pairs_first([1, 2, 1]), [(0, 1)])

    def test_nobody_and_empty(self):
        for cells in ([], [0], [2, 0, 2]):
            self.assertEqual(best_assignment(cells), {})
            self.assertEqual(closest_pairs_first(cells), [])

    def test_ties(self):
        self.assertEqual(best_assignment([2, 1, 2]), {1: 0})
        self.assertEqual(best_assignment([1, 1, 2, 2]), {0: 2, 1: 3})
        self.assertEqual(closest_pairs_first([2, 1, 2]), [(1, 0)])
        self.assertEqual(closest_pairs_first([1, 2, 1, 2]), [(0, 1), (2, 3)])

    def test_far_cake_is_needed_by_a_crowd(self):
        # Three people share the left end, so one of them must take a far cake.
        cells = [2, 1, 1, 1, 0, 0, 2, 0, 0, 2]
        self.assertEqual(best_assignment(cells), {1: 0, 2: 6, 3: 9})
        self.assertEqual(closest_pairs_first(cells), [(1, 0), (3, 6), (2, 9)])

    def test_bad_person_index(self):
        cells = [0, 1, 2, 1, 2]
        for person in (-1, -2, 5, 0, 2):
            with self.assertRaises(ValueError):
                assigned_cake(cells, person)

    def test_bad_values(self):
        for bad in ([1, 3], [True, 2], [1, -1]):
            for function in (best_assignment, closest_pairs_first):
                with self.assertRaises(ValueError):
                    function(bad)
            with self.assertRaises(ValueError):
                assigned_cake(bad, 0)

    def test_four_people_five_cakes(self):
        rng = random.Random(12)
        for _ in range(150):
            cells = [1] * 4 + [2] * 5 + [0] * rng.randint(0, 6)
            rng.shuffle(cells)
            self.assertEqual(best_assignment(cells), brute_assignment(cells))

    def test_random_against_brute_force(self):
        rng = random.Random(13)
        for _ in range(800):
            cells = rng.choices([0, 1, 2], (2, 2, 3), k=rng.randint(0, 10))
            expected = brute_assignment(cells)
            self.assertEqual(best_assignment(cells), expected)
            for person in people_and_cakes(cells)[0]:
                self.assertEqual(
                    assigned_cake(cells, person),
                    -1 if expected is None else expected[person],
                )
            self.assertEqual(closest_pairs_first(cells), brute_pairs(cells))

    def test_long_line(self):
        half = 20000
        cells = [1] * half + [2] * half
        pairs = closest_pairs_first(cells)
        self.assertEqual(pairs[0], (half - 1, half))
        self.assertEqual(pairs[-1], (0, 2 * half - 1))
        self.assertEqual(len(pairs), half)


if __name__ == "__main__":
    unittest.main()
