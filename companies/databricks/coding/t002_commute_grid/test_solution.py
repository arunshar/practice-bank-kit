import random
import unittest

from solution import (
    best_switching_trip,
    find_optimal_commute,
    find_optimal_commute_with_switching,
    find_optimal_commute_with_turns,
)

NAMES = ["walk", "bike", "bus", "taxi"]
MOVES = [(0, 1), (1, 0), (0, -1), (-1, 0)]


def simple_routes(grid):
    """Every route from S to D that repeats no cell and uses at least one numbered cell."""
    rows, cols = len(grid), len(grid[0])
    start = next((r, c) for r in range(rows) for c in range(cols) if grid[r][c] == "S")
    routes = []

    def walk(route):
        r, c = route[-1]
        for dr, dc in MOVES:
            nr, nc = r + dr, c + dc
            if not (0 <= nr < rows and 0 <= nc < cols) or (nr, nc) in route:
                continue
            cell = grid[nr][nc]
            if cell == "D":
                if len(route) > 1:
                    routes.append(route + [(nr, nc)])
            elif cell != "X":
                walk(route + [(nr, nc)])

    walk([start])
    return routes


def price(grid, route, times, costs, step_penalty=(0, 0), turn_penalty=(0, 0)):
    """(time, cost, switches, last digit) of a route."""
    digits = [int(grid[r][c]) for r, c in route[1:-1]]
    switches = sum(a != b for a, b in zip(digits, digits[1:]))
    moves = [(b[0] - a[0], b[1] - a[1]) for a, b in zip(route, route[1:])]
    turns = sum(a != b for a, b in zip(moves, moves[1:]))
    time = sum(times[d - 1] for d in digits) + switches * step_penalty[0] + turns * turn_penalty[0]
    cost = sum(costs[d - 1] for d in digits) + switches * step_penalty[1] + turns * turn_penalty[1]
    return time, cost, switches, digits[-1]


def random_grid(rng, k, max_rows=3, max_cols=4):
    rows, cols = rng.randint(1, max_rows), rng.randint(2, max_cols)
    alphabet = "".join(str(d + 1) for d in range(k))
    grid = [[rng.choice(alphabet * 3 + "X") for _ in range(cols)] for _ in range(rows)]
    s, d = rng.sample([(r, c) for r in range(rows) for c in range(cols)], 2)
    grid[s[0]][s[1]] = "S"
    grid[d[0]][d[1]] = "D"
    return grid


class BaseProblem(unittest.TestCase):
    def test_source_example(self):
        grid = [["S", "1", "1", "1", "D"], ["2", "2", "2", "2", "X"]]
        self.assertEqual(find_optimal_commute(grid, ["bike", "bus"], [5, 3], [2, 1]), "bike")

    def test_time_tie_goes_to_lower_total_cost(self):
        self.assertEqual(find_optimal_commute(["S1D", "222"], ["taxi", "bus"], [6, 2], [9, 1]), "bus")
        self.assertEqual(find_optimal_commute(["S1D", "222"], ["taxi", "bus"], [6, 2], [2, 1]), "taxi")

    def test_full_tie_goes_to_smaller_digit(self):
        self.assertEqual(find_optimal_commute(["2D", "S1"], ["a", "b"], [4, 4], [7, 7]), "a")
        self.assertEqual(find_optimal_commute(["1D", "S2"], ["a", "b"], [4, 4], [7, 7]), "a")

    def test_total_time_decides_and_not_block_count(self):
        self.assertEqual(find_optimal_commute(["S1D", "222"], ["walk", "bus"], [10, 3], [1, 50]), "bus")

    def test_no_single_mode_is_enough(self):
        self.assertEqual(find_optimal_commute(["S12D"], ["bike", "bus"], [5, 3], [2, 1]), "")

    def test_walled_in_and_no_numbered_cells(self):
        self.assertEqual(find_optimal_commute(["S1XD"], ["a"], [1], [1]), "")
        self.assertEqual(find_optimal_commute(["SX", "XD"], ["a"], [1], [1]), "")

    def test_home_next_to_office(self):
        self.assertEqual(find_optimal_commute(["SD"], ["bike"], [5], [2]), "")
        # The longer route through numbered cells still counts.
        self.assertEqual(find_optimal_commute(["SD", "11"], ["bike"], [5], [2]), "bike")
        # Digit 2 touches both S and D, and digit 1 never leaves S.
        self.assertEqual(find_optimal_commute(["1SD", "X22"], ["a", "b"], [1, 9], [1, 9]), "b")
        # A 1-cell beside S is not a trip, because nobody re-enters S.
        self.assertEqual(find_optimal_commute(["1SD"], ["a"], [1], [1]), "")

    def test_shortest_route_within_a_mode(self):
        # Digit 1 has a 3-block route (12 minutes) and a 7-block route. Digit 2 needs 15 minutes.
        grid = ["22222",
                "S111D",
                "1XXX1",
                "11111"]
        self.assertEqual(find_optimal_commute(grid, ["a", "b"], [4, 3], [1, 1]), "a")
        grid = ["S11", "2X1", "22D"]
        self.assertEqual(find_optimal_commute(grid, ["a", "b"], [3, 3], [2, 1]), "b")

    def test_nobody_passes_through_home_or_office(self):
        # Digit 1 continues only behind S, and digit 2 touches only the far side of D.
        self.assertEqual(find_optimal_commute(["11S2D2"], ["a", "b"], [1, 5], [1, 5]), "b")
        self.assertEqual(find_optimal_commute(["S1XD2"], ["a", "b"], [1, 1], [1, 1]), "")
        # The corner cell (1, 1) is a diagonal neighbor of S and must not count as one step.
        self.assertEqual(find_optimal_commute(["SX", "X1", "XD"], ["a"], [1], [1]), "")

    def test_all_four_modes_and_a_late_winner(self):
        # Digit 1 needs one block, digit 4 needs nine, and digit 3 never leaves its corner.
        grid = ["44444",
                "4X1X4",
                "4S1D4",
                "XX3XX"]
        for times, costs, expected in [([10, 1, 1, 1], [1] * 4, "taxi"),
                                       ([8, 1, 1, 1], [9] * 4, "walk"),
                                       # A time tie at 9 minutes, so the total cost decides.
                                       ([9, 1, 1, 1], [8, 1, 1, 1], "walk"),
                                       ([9, 1, 1, 1], [10, 1, 1, 1], "taxi"),
                                       ([9, 1, 1, 1], [9, 1, 1, 1], "walk")]:
            self.assertEqual(find_optimal_commute(grid, NAMES, times, costs), expected)

    def test_repeated_names_stay_separate(self):
        self.assertEqual(find_optimal_commute(["S12D"], ["bus", "bus"], [1, 1], [1, 1]), "")

    def test_input_is_not_changed(self):
        grid = [["S", "1", "D"]]
        find_optimal_commute(grid, ["a"], [1], [1])
        self.assertEqual(grid, [["S", "1", "D"]])

    def test_long_winding_street(self):
        # A single corridor that snakes through a 101 x 101 grid.
        grid = []
        for r in range(101):
            if r % 2 == 0:
                grid.append(["1"] * 101)
            else:
                row = ["X"] * 101
                row[100 if r % 4 == 1 else 0] = "1"
                grid.append(row)
        grid[0][0], grid[100][100] = "S", "D"
        self.assertEqual(find_optimal_commute(grid, ["a"], [1], [1]), "a")
        trip = best_switching_trip(grid, ["a"], [1], [2], 0, 0)
        self.assertEqual((trip.time, trip.cost), (51 * 101 + 50 - 2, 2 * (51 * 101 + 50 - 2)))

    def test_random_against_brute_force(self):
        rng = random.Random(2)
        for _ in range(1500):
            k = rng.randint(1, 3)
            grid = random_grid(rng, k)
            times = [rng.randint(1, 4) for _ in range(k)]
            costs = [rng.randint(1, 3) for _ in range(k)]
            priced = [price(grid, p, times, costs) for p in simple_routes(grid)]
            options = [(t, c, d) for t, c, switches, d in priced if switches == 0]
            expected = NAMES[min(options)[2] - 1] if options else ""
            self.assertEqual(find_optimal_commute(grid, NAMES[:k], times, costs), expected, grid)
            # Two other settings must agree with the base rule.
            self.assertEqual(
                find_optimal_commute_with_switching(grid, NAMES[:k], times, costs, 1, 1, 0), expected)
            self.assertEqual(
                find_optimal_commute_with_turns(grid, NAMES[:k], times, costs, 0, 0), expected)


class Switching(unittest.TestCase):
    def test_one_switch(self):
        args = (["S12D"], ["bike", "bus"], [5, 3], [2, 1], 4, 1)
        trip = best_switching_trip(*args)
        self.assertEqual(tuple(trip), (12, 4, 1, "bus", [(0, 0), (0, 1), (0, 2), (0, 3)]))
        self.assertEqual(find_optimal_commute_with_switching(*args), "bus")
        self.assertEqual(find_optimal_commute_with_switching(*args, 1), "bus")
        self.assertEqual(find_optimal_commute_with_switching(*args, 0), "")
        self.assertIsNone(best_switching_trip(*args, 0))

    def test_cap_boundary(self):
        args = (["S1212D"], ["a", "b"], [1, 1], [1, 1], 0, 0)
        self.assertIsNone(best_switching_trip(*args, 2))
        self.assertEqual(best_switching_trip(*args, 3).switches, 3)

    def test_slower_arrival_with_spare_switches_matters(self):
        # The fast way to the middle cell uses the only switch, but digit 3 needs one as well.
        grid = ["S213D", "111XX"]
        args = (grid, ["a", "b", "c"], [10, 1, 1], [1, 1, 1], 0, 0)
        self.assertEqual(best_switching_trip(*args, 1)[:3], (41, 5, 1))
        self.assertEqual(best_switching_trip(*args, 2)[:3], (12, 3, 2))
        self.assertEqual(best_switching_trip(*args)[:3], (12, 3, 2))

    def test_penalty_can_make_a_detour_better(self):
        grid = ["S121D", "11111"]
        args = (grid, ["a", "b"], [2, 1], [1, 1])
        self.assertEqual(best_switching_trip(*args, 0, 0)[:3], (5, 3, 2))
        self.assertEqual(best_switching_trip(*args, 5, 0)[:3], (10, 5, 0))

    def test_full_size_grid_with_a_cap(self):
        # The first row alternates between two digits, and the second row is slow but steady.
        grid = ["S" + "12" * 49 + "D", "3" * 100]
        args = (grid, ["a", "b", "c"], [1, 1, 2], [1, 1, 1], 0, 0)
        self.assertEqual(best_switching_trip(*args)[:3], (98, 98, 97))
        self.assertEqual(best_switching_trip(*args, 97)[:3], (98, 98, 97))
        # One switch fewer: drop to the steady row for part of the way.
        capped = best_switching_trip(*args, 96)
        self.assertGreater(capped.time, 98)
        self.assertLessEqual(capped.switches, 96)
        self.assertEqual(best_switching_trip(*args, 0)[:4], (200, 100, 0, "c"))
        self.assertEqual(best_switching_trip(*args, 10**9)[:3], (98, 98, 97))

    def test_ties(self):
        # Same time, so the lower cost wins although it needs a switch.
        self.assertEqual(best_switching_trip(["S12D", "3333"], ["a", "b", "c"],
                                             [2, 2, 1], [1, 1, 9], 0, 0)[:3], (4, 2, 1))
        # Same time and cost, so fewer switches win.
        self.assertEqual(best_switching_trip(["112", "SXD", "333"], ["a", "b", "c"],
                                             [1, 1, 1], [1, 1, 1], 0, 0)[2:4], (0, "c"))
        # Everything is equal, so the smaller last digit wins.
        self.assertEqual(find_optimal_commute_with_switching(
            ["S2", "1D"], ["a", "b"], [1, 1], [1, 1], 0, 0), "a")

    def test_home_next_to_office_and_unreachable(self):
        self.assertIsNone(best_switching_trip(["SD"], ["a"], [1], [1], 0, 0))
        self.assertIsNone(best_switching_trip(["1SD"], ["a"], [1], [1], 0, 0))
        self.assertEqual(find_optimal_commute_with_switching(["S1X2D"], ["a", "b"], [1, 1], [1, 1], 0, 0), "")

    def test_random_against_brute_force(self):
        rng = random.Random(20)
        for _ in range(1500):
            k = rng.randint(1, 4)
            grid = random_grid(rng, k)
            times = [rng.randint(1, 6) for _ in range(k)]
            costs = [rng.randint(1, 3) for _ in range(k)]
            penalty = (rng.randint(0, 3), rng.randint(0, 3))
            cap = rng.choice([None, 0, 1, 2, 3])
            options = [price(grid, p, times, costs, step_penalty=penalty) for p in simple_routes(grid)]
            options = [o for o in options if cap is None or o[2] <= cap]
            args = (grid, NAMES[:k], times, costs, *penalty, cap)
            trip = best_switching_trip(*args)
            if not options:
                self.assertIsNone(trip, args)
                self.assertEqual(find_optimal_commute_with_switching(*args), "")
                continue
            t, c, s, d = min(options)
            self.assertEqual(tuple(trip[:4]), (t, c, s, NAMES[d - 1]), args)
            self.assertEqual(find_optimal_commute_with_switching(*args), NAMES[d - 1])
            self.assertIn(trip.path, simple_routes(grid))
            self.assertEqual(price(grid, trip.path, times, costs, step_penalty=penalty), (t, c, s, d))


class Turns(unittest.TestCase):
    GRID = ["S222D", "11111"]
    ARGS = (GRID, ["bike", "bus"], [1, 2], [1, 1])

    def test_penalty_changes_the_winner(self):
        self.assertEqual(find_optimal_commute_with_turns(*self.ARGS, 0, 0), "bike")
        self.assertEqual(find_optimal_commute_with_turns(*self.ARGS, 1, 0), "bus")

    def test_turn_cost_breaks_a_time_tie(self):
        args = (self.GRID, ["bike", "bus"], [3, 5], [1, 2])
        self.assertEqual(find_optimal_commute_with_turns(*args, 0, 0), "bike")  # tie at 15, 5 against 6
        self.assertEqual(find_optimal_commute_with_turns(*args, 0, 1), "bus")  # 7 against 6

    def test_move_into_office_can_be_a_turn(self):
        # Bike turns twice, and its second turn is the move into D. It needs 7 minutes against 6.
        # Forgetting that turn gives a tie at 6 minutes, which bike would win on cost.
        self.assertEqual(find_optimal_commute_with_turns(
            self.GRID, ["bike", "bus"], [1, 2], [1, 3], 1, 0), "bus")

    def test_direction_of_arrival_matters(self):
        # Digit 1 reaches the cell (1, 2) equally early from the left and from above.
        # Only the arrival from above can go on to D without another turn.
        grid = ["2S1",
                "211",
                "2X1",
                "22D"]
        # Digit 1 needs 3 * 3 + 5 = 14 minutes, and digit 2 needs 5 * 1 + 2 * 5 = 15.
        self.assertEqual(find_optimal_commute_with_turns(grid, ["a", "b"], [3, 1], [1, 1], 5, 0), "a")

    def test_unreachable_and_adjacent(self):
        self.assertEqual(find_optimal_commute_with_turns(["S12D"], ["a", "b"], [1, 1], [1, 1], 1, 1), "")
        self.assertEqual(find_optimal_commute_with_turns(["SD"], ["a"], [1], [1], 1, 1), "")

    def test_random_against_brute_force(self):
        rng = random.Random(200)
        for _ in range(3000):
            k = rng.randint(1, 3)
            grid = random_grid(rng, k, 4, 4)
            times = [rng.randint(1, 5) for _ in range(k)]
            costs = [rng.randint(1, 3) for _ in range(k)]
            penalty = (rng.randint(0, 4), rng.randint(0, 3))
            options = []
            for digit in range(1, k + 1):
                only = [[x if x in "SD" or x == str(digit) else "X" for x in row] for row in grid]
                for p in simple_routes(only):
                    t, c, _, d = price(grid, p, times, costs, turn_penalty=penalty)
                    options.append((t, c, d))
            expected = NAMES[min(options)[2] - 1] if options else ""
            self.assertEqual(find_optimal_commute_with_turns(grid, NAMES[:k], times, costs, *penalty),
                             expected, (grid, times, costs, penalty))


class BadInput(unittest.TestCase):
    def check(self, grid, modes=("a", "b"), times=(1, 1), costs=(1, 1)):
        for call in (lambda: find_optimal_commute(grid, modes, times, costs),
                     lambda: best_switching_trip(grid, modes, times, costs, 1, 1),
                     lambda: find_optimal_commute_with_turns(grid, modes, times, costs, 1, 1)):
            with self.assertRaises(ValueError):
                call()

    def test_grid_shape_and_endpoints(self):
        for grid in ([], [[]], ["S1D", "1"], ["S"], ["11"], ["1D"], ["SSD"], ["SDD"]):
            self.check(grid)

    def test_labels(self):
        # Digit 0 would read the last mode, and digit 3 is above k.
        for label in ("0", "3", "-1", "", "12", "s", " ", "\u0661", "\u00b2"):
            self.check([["S", label, "D"]])

    def test_lists(self):
        self.check(["S1D"], modes=(), times=(), costs=())
        self.check(["S1D"], times=(1,))
        self.check(["S1D"], costs=(1, 1, 1))
        self.check(["S1D"], times=(0, 1))
        self.check(["S1D"], costs=(1, -1))
        self.check(["S1D"], times=(1.5, 1))
        self.check(["S1D"], modes=["m"] * 10, times=[1] * 10, costs=[1] * 10)

    def test_penalties_and_cap(self):
        args = (["S1D"], ["a"], [1], [1])
        for penalties in ((-1, 0), (0, -1), (0, 0, -1), (0, 0, 1.5)):
            with self.assertRaises(ValueError):
                best_switching_trip(*args, *penalties)
            with self.assertRaises(ValueError):
                find_optimal_commute_with_switching(*args, *penalties)
        for penalties in ((-1, 0), (0, -1)):
            with self.assertRaises(ValueError):
                find_optimal_commute_with_turns(*args, *penalties)


if __name__ == "__main__":
    unittest.main()
