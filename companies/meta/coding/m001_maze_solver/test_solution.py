"""Tests for m001. Run: practicebank test m001 --target solution"""
import random
import unittest

from solution import (
    find_route,
    get_affected_area,
    get_neighbors,
    min_energy,
    min_steps,
    min_steps_binary,
    min_steps_with_bombs,
    min_steps_with_gates,
    min_steps_with_keys,
    render_path,
)

MOVES = ((-1, 0), (1, 0), (0, -1), (0, 1))


# ------------------------------------------------------------ slow reference models

def slow_plain(rows, wall, start, target):
    """Try every simple path."""
    best = [-1]

    def walk(cell, seen):
        if cell == target:
            if best[0] == -1 or len(seen) - 1 < best[0]:
                best[0] = len(seen) - 1
            return
        for dr, dc in MOVES:
            r, c = cell[0] + dr, cell[1] + dc
            if 0 <= r < len(rows) and 0 <= c < len(rows[0]) and rows[r][c] != wall and (r, c) not in seen:
                walk((r, c), seen | {(r, c)})

    walk(start, frozenset([start]))
    return best[0]


def slow_full(grid, radius=2, shape="square", forced=True):
    """Simulate whole worlds: the position, the keys held and the current maze itself."""
    height, width = len(grid), len(grid[0])
    start = next((r, c) for r in range(height) for c in range(width) if grid[r][c] == "S")
    worlds = {(start, frozenset(), tuple(grid))}
    seen = set(worlds)
    steps = 0
    while worlds:
        if any(maze[r][c] == "E" for (r, c), _, maze in worlds):
            return steps
        following = set()
        for (r, c), keys, maze in worlds:
            for dr, dc in MOVES:
                gate = {">": 1, "<": -1}.get(maze[r][c])
                if gate is not None:
                    if forced and (dr, dc) != (0, gate):
                        continue
                    if not forced and (dr, dc) == (0, -gate):
                        continue
                nr, nc = r + dr, c + dc
                if not (0 <= nr < height and 0 <= nc < width) or maze[nr][nc] == "#":
                    continue
                symbol = maze[nr][nc]
                if symbol in "ABCDF" and symbol.lower() not in keys:
                    continue
                new_keys = keys | {symbol} if symbol in "abcdef" else keys
                new_maze = maze
                if symbol == "@":
                    new_maze = tuple(
                        "".join(
                            "." if ch == "#" and in_blast(i - nr, j - nc, radius, shape) else ch
                            for j, ch in enumerate(row)
                        )
                        for i, row in enumerate(maze)
                    )
                world = ((nr, nc), new_keys, new_maze)
                if world not in seen:
                    seen.add(world)
                    following.add(world)
        worlds = following
        steps += 1
    return -1


def in_blast(dr, dc, radius, shape):
    if shape == "square":
        return max(abs(dr), abs(dc)) <= radius
    return abs(dr) + abs(dc) <= radius and (dr == 0 or dc == 0)


def slow_energy(costs, start, target):
    """Relax every edge until nothing changes."""
    best = {start: 0}
    changed = True
    while changed:
        changed = False
        for (r, c), total in list(best.items()):
            for dr, dc in MOVES:
                nr, nc = r + dr, c + dc
                if 0 <= nr < len(costs) and 0 <= nc < len(costs[0]) and costs[nr][nc] is not None:
                    new = total + costs[nr][nc]
                    if new < best.get((nr, nc), 10**9):
                        best[(nr, nc)] = new
                        changed = True
    return best.get(target, -1)


def random_maze(rng, height, width, symbols):
    cells = [rng.choice(symbols) for _ in range(height * width)]
    s, e = rng.sample(range(height * width), 2)
    cells[s], cells[e] = "S", "E"
    return ["".join(cells[i * width:(i + 1) * width]) for i in range(height)]


class RenderTests(unittest.TestCase):
    def test_start_and_end_keep_their_symbols(self):
        self.assertEqual(render_path(["S..", "##.", "..E"], [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2)]),
                         ["S**", "##*", "..E"])

    def test_empty_path_and_input_untouched(self):
        grid = ["S.E"]
        self.assertEqual(render_path(grid, []), ["S.E"])
        render_path(grid, [(0, 0), (0, 1), (0, 2)])
        self.assertEqual(grid, ["S.E"])

    def test_mark_covers_other_symbols_and_repeats(self):
        self.assertEqual(render_path(["aS>AE"], [(0, 1), (0, 0), (0, 1), (0, 2), (0, 3), (0, 4)]), ["*S**E"])

    def test_bad_cells(self):
        for cell in ((-1, 0), (0, -1), (1, 0), (0, 3)):
            with self.subTest(cell=cell), self.assertRaises(ValueError):
                render_path(["S.E"], [cell])


class PlainTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(min_steps(["S..", "##.", "..T"], target="T"), 4)
        self.assertEqual(min_steps(["S#", "#T"], target="T"), -1)
        self.assertEqual(min_steps_binary(["0001", "1101", "0000"], (0, 0), (2, 3)), 5)

    def test_unreachable_in_an_open_area_terminates(self):
        self.assertEqual(min_steps(["S...", "....", "..##", "..#E"]), -1)

    def test_edges(self):
        self.assertEqual(min_steps(["SE"]), 1)
        self.assertEqual(min_steps(["S", "E"]), 1)
        self.assertEqual(min_steps_binary(["0"], (0, 0), (0, 0)), 0)

    def test_no_wrap_around_the_border(self):
        self.assertEqual(min_steps(["..S", "###", "E.."]), -1)
        self.assertEqual(min_steps(["#.S", "E.#"]), 3)

    def test_long_snake(self):
        height = 201
        rows = []
        for r in range(height):
            if r % 2 == 0:
                rows.append("0" * 200)
            else:
                rows.append("1" * 199 + "0" if r % 4 == 1 else "0" + "1" * 199)
        # 101 full rows of 199 moves, and 200 moves down.
        self.assertEqual(min_steps_binary(rows, (0, 0), (200, 199)), 101 * 199 + 200)

    def test_large_open_maze(self):
        self.assertEqual(min_steps_binary(["0" * 700] * 700, (0, 0), (699, 699)), 1398)

    def test_bad_input(self):
        bad = [[], [""], ["S.", "E"], ["S.."], ["..E"], ["SSE"], ["SEE"], ["S?E"], ["S>E"]]
        for grid in bad:
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                min_steps(grid)
        for target in ("", "S", "#", ".", "TT"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                min_steps(["S.E"], target=target)

    def test_bad_binary_input(self):
        maze = ["001", "000"]
        for start, target in (((-1, 0), (0, 0)), ((0, 0), (0, -1)), ((2, 0), (0, 0)),
                              ((0, 0), (0, 3)), ((0, 2), (0, 0)), ((0, 0), (0, 2))):
            with self.subTest(start=start, target=target), self.assertRaises(ValueError):
                min_steps_binary(maze, start, target)
        for rows in ([], [""], ["00", "0"], ["02"], ["0\u0661"]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                min_steps_binary(rows, (0, 0), (0, 0))

    def test_random_against_all_simple_paths(self):
        rng = random.Random(101)
        for _ in range(400):
            height, width = rng.randint(1, 4), rng.randint(2, 4)
            grid = random_maze(rng, height, width, "..#")
            cells = {ch: (r, c) for r, row in enumerate(grid) for c, ch in enumerate(row)}
            expected = slow_plain(grid, "#", cells["S"], cells["E"])
            self.assertEqual(min_steps(grid), expected, grid)
            binary = ["".join("1" if ch == "#" else "0" for ch in row) for row in grid]
            self.assertEqual(min_steps_binary(binary, cells["S"], cells["E"]), expected, grid)


class GateTests(unittest.TestCase):
    def test_neighbors(self):
        grid = ["...", ".>.", "S#E"]
        self.assertEqual(get_neighbors(grid, (1, 1)), [(1, 2)])
        self.assertEqual(get_neighbors(grid, (1, 1), forced=False), [(0, 1), (1, 2)])
        self.assertEqual(get_neighbors(grid, (0, 1)), [(1, 1), (0, 0), (0, 2)])
        self.assertEqual(get_neighbors(grid, (0, 0)), [(1, 0), (0, 1)])
        self.assertEqual(get_neighbors(["S<#E"], (0, 1)), [(0, 0)])
        self.assertEqual(get_neighbors(["S>#E"], (0, 1)), [])

    def test_neighbors_bad_cell(self):
        for cell in ((-1, 0), (0, -1), (1, 0), (0, 3), (0, 1)):
            with self.subTest(cell=cell), self.assertRaises(ValueError):
                get_neighbors(["S#E"], cell)

    def test_gate_blocks_the_direct_route(self):
        self.assertEqual(min_steps_with_gates(["S>E"]), 2)
        self.assertEqual(min_steps_with_gates(["S<E"]), -1)
        self.assertEqual(min_steps_with_gates(["S<E", "..."]), 4)

    def test_gate_can_be_entered_from_any_side(self):
        self.assertEqual(min_steps_with_gates(["S#.", ">.E"]), 3)
        self.assertEqual(min_steps_with_gates(["E<S"]), 2)

    def test_the_two_gate_rules_differ(self):
        grid = ["S>#", "#E#"]
        self.assertEqual(min_steps_with_gates(grid), -1)
        self.assertEqual(min_steps_with_gates(grid, forced=False), 2)

    def test_bad_input(self):
        for grid in ([], ["S.", "E"], ["SaE"], ["S>."], ["S@E"]):
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                min_steps_with_gates(grid)

    def test_random(self):
        rng = random.Random(202)
        for _ in range(500):
            grid = random_maze(rng, rng.randint(1, 5), rng.randint(2, 5), "...#><")
            for forced in (True, False):
                self.assertEqual(min_steps_with_gates(grid, forced), slow_full(grid, forced=forced), grid)


class KeyTests(unittest.TestCase):
    def test_turn_back_with_a_key(self):
        self.assertEqual(min_steps_with_keys(["a.S.A.E"]), 8)

    def test_two_pairs(self):
        self.assertEqual(min_steps_with_keys(["bAS.a", "B####", "E...."]), 8)

    def test_missing_key(self):
        self.assertEqual(min_steps_with_keys(["SAE"]), -1)
        self.assertEqual(min_steps_with_keys(["bSAE"]), -1)

    def test_key_is_reusable(self):
        self.assertEqual(min_steps_with_keys(["SaAAE"]), 4)

    def test_letter_e(self):
        # Key "e" is allowed and useless, because "E" is the exit.
        self.assertEqual(min_steps_with_keys(["SeE"]), 2)
        self.assertEqual(min_steps_with_keys(["S.E"]), 2)

    def test_walking_past_a_door_is_optional(self):
        self.assertEqual(min_steps_with_keys(["SAE", "..."]), 4)

    def test_gate_and_key_together(self):
        self.assertEqual(min_steps_with_keys(["a<SAE"]), -1)
        self.assertEqual(min_steps_with_keys(["a<SAE", "...##"]), 8)

    def test_six_keys_large(self):
        grid = ["." * 60 for _ in range(60)]
        grid[0] = "S" + grid[0][1:]
        grid[30] = "#" * 30 + "F" + "#" * 29
        grid[59] = "." * 59 + "E"
        for i, key in enumerate("abcde"):
            grid[10 + i] = grid[10 + i][:5 * i] + key + grid[10 + i][5 * i + 1:]
        grid[20] = "." * 59 + "f"
        grid[40] = "ABCD" + "." * 56
        # S to f is 79, f to the door F is 39, and F to E is 58.
        self.assertEqual(min_steps_with_keys(grid), 176)

    def test_bad_input(self):
        for grid in ([], ["S.", "E"], ["SgE"], ["SGE"], ["S@E"], ["S.."], ["SE.E"], ["S\u00aaE"]):
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                min_steps_with_keys(grid)

    def test_random(self):
        rng = random.Random(303)
        for _ in range(700):
            grid = random_maze(rng, rng.randint(1, 5), rng.randint(3, 5), "....##aAbB><eF")
            self.assertEqual(min_steps_with_keys(grid), slow_full(grid), grid)


class BombTests(unittest.TestCase):
    def test_area(self):
        self.assertEqual(len(get_affected_area(9, 9, (4, 4))), 25)
        self.assertEqual(get_affected_area(3, 3, (0, 0), 1), [(0, 0), (0, 1), (1, 0), (1, 1)])
        self.assertEqual(get_affected_area(5, 5, (2, 2), 1, "plus"), [(1, 2), (2, 1), (2, 2), (2, 3), (3, 2)])
        self.assertEqual(get_affected_area(1, 5, (0, 4), 2, "plus"), [(0, 2), (0, 3), (0, 4)])
        self.assertEqual(get_affected_area(5, 5, (2, 2), 0), [(2, 2)])

    def test_area_bad_input(self):
        for args in ((0, 3, (0, 0)), (3, 0, (0, 0)), (3, 3, (-1, 0)), (3, 3, (0, 3)),
                     (3, 3, (0, 0), -1), (3, 3, (0, 0), 1, "circle")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                get_affected_area(*args)

    def test_radius_boundary(self):
        self.assertEqual(min_steps_with_bombs(["S@##E"]), 4)
        self.assertEqual(min_steps_with_bombs(["S@###E"]), -1)
        self.assertEqual(min_steps_with_bombs(["S@##E"], radius=1), -1)

    def test_shape_matters(self):
        # The wall below the top right corner is diagonal to the bomb.
        corner = ["S@.", "AA#", "##E"]
        self.assertEqual(min_steps_with_bombs(corner, 1, "square"), 4)
        self.assertEqual(min_steps_with_bombs(corner, 1, "plus"), -1)
        grid = ["S@.", "###", "##E"]
        self.assertEqual(min_steps_with_bombs(grid, 2, "square"), 4)
        self.assertEqual(min_steps_with_bombs(grid, 2, "plus"), 4)

    def test_walls_stay_down(self):
        # The bomb is a detour to the left, and the wall is crossed later.
        self.assertEqual(min_steps_with_bombs(["@S#E"]), 4)

    def test_only_entered_bombs_explode(self):
        # The second bomb lies inside the first blast, but closed doors keep the walker out.
        self.assertEqual(min_steps_with_bombs(["S@A@#E", "...A##", "....##"]), -1)
        # Two bombs in a row are entered one after the other.
        self.assertEqual(min_steps_with_bombs(["S@##@##E"]), 7)

    def test_doors_survive_the_blast(self):
        self.assertEqual(min_steps_with_bombs(["S@AE"]), -1)

    def test_no_bomb_is_the_keys_part(self):
        self.assertEqual(min_steps_with_bombs(["a.S.A.E"]), 8)

    def test_many_bombs_with_one_blast(self):
        # All 24 bombs clear the same wall, so the search must not track them one by one.
        grid = ["S" + "@" * 5 + "#E", "@" * 6 + "##", "@" * 6 + "##", "@" * 7 + "#"]
        self.assertEqual(sum(row.count("@") for row in grid), 24)
        self.assertEqual(min_steps_with_bombs(grid, radius=8), 7)
        self.assertEqual(min_steps_with_bombs(grid, radius=0), -1)

    def test_later_bomb_reaches_further(self):
        # Neighboring bombs clear different walls. Only the second one opens the last wall.
        self.assertEqual(min_steps_with_bombs(["S@@##E"]), 5)
        self.assertEqual(min_steps_with_bombs(["S@.##E"]), -1)

    def test_key_behind_a_blasted_wall_and_a_way_back(self):
        # The bomb opens the wall at column 2, the key lies behind it, and the door is far right.
        self.assertEqual(min_steps_with_bombs(["a.#@SAE"]), 10)

    def test_bad_input(self):
        for args in ((["S@E"], -1), (["S@E"], 1, "circle"), (["S.E"], 1, "circle"), (["S*E"],), (["S@."],)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                min_steps_with_bombs(*args)

    def test_random(self):
        rng = random.Random(404)
        for _ in range(700):
            grid = random_maze(rng, rng.randint(1, 5), rng.randint(3, 5), "..#####@aA>")
            radius, shape = rng.randint(0, 2), rng.choice(["square", "plus"])
            self.assertEqual(min_steps_with_bombs(grid, radius, shape),
                             slow_full(grid, radius, shape), (grid, radius, shape))


class RouteTests(unittest.TestCase):
    def test_route_revisits_cells(self):
        self.assertEqual(find_route(["aSAE"]), [(0, 1), (0, 0), (0, 1), (0, 2), (0, 3)])
        self.assertIsNone(find_route(["S#E"]))

    def test_very_long_corridor_there_and_back(self):
        # The key is 3000 moves to the left. A recursive search would fail here.
        grid = ["a" + "." * 2999 + "SAE"]
        self.assertEqual(len(find_route(grid)) - 1, 6002)

    def test_random_routes_are_legal(self):
        rng = random.Random(505)
        for _ in range(300):
            grid = random_maze(rng, 4, 5, "...###@aA<")
            route = find_route(grid)
            expected = slow_full(grid)
            if route is None:
                self.assertEqual(expected, -1, grid)
                continue
            self.assertEqual(len(route) - 1, expected, grid)
            opened, keys = set(), set()
            self.assertEqual(grid[route[0][0]][route[0][1]], "S")
            self.assertEqual(grid[route[-1][0]][route[-1][1]], "E")
            for (r, c), (nr, nc) in zip(route, route[1:]):
                self.assertEqual(abs(r - nr) + abs(c - nc), 1)
                if grid[r][c] == "<":
                    self.assertEqual((nr, nc), (r, c - 1))
                symbol = grid[nr][nc]
                self.assertTrue(symbol != "#" or (nr, nc) in opened, grid)
                self.assertTrue(symbol != "A" or "a" in keys, grid)
                if symbol == "a":
                    keys.add("a")
                if symbol == "@":
                    opened |= {(i, j) for i in range(4) for j in range(5) if in_blast(i - nr, j - nc, 2, "square")}


class EnergyTests(unittest.TestCase):
    def test_longer_route_can_be_cheaper(self):
        costs = [[0, 9, 0], [1, 1, 1]]
        self.assertEqual(min_energy(costs, (0, 0), (0, 2)), 3)

    def test_edges(self):
        self.assertEqual(min_energy([[7]], (0, 0), (0, 0)), 0)
        self.assertEqual(min_energy([[7, 5]], (0, 0), (0, 1)), 5)
        self.assertEqual(min_energy([[7, 5]], (0, 1), (0, 0)), 7)
        self.assertEqual(min_energy([[1, None, 1]], (0, 0), (0, 2)), -1)
        self.assertEqual(min_energy([[0, 0, 0]], (0, 0), (0, 2)), 0)

    def test_bad_input(self):
        for args in (([], (0, 0), (0, 0)), ([[1, 2], [1]], (0, 0), (0, 1)), ([[1, -1]], (0, 0), (0, 0)),
                     ([[1, 1]], (0, -1), (0, 0)), ([[1, 1]], (0, 0), (0, 2)),
                     ([[None, 1]], (0, 0), (0, 1)), ([[1, None]], (0, 0), (0, 1))):
            with self.subTest(args=args), self.assertRaises(ValueError):
                min_energy(*args)

    def test_random(self):
        rng = random.Random(606)
        for _ in range(400):
            height, width = rng.randint(1, 5), rng.randint(1, 5)
            costs = [[rng.choice([None, 0, 1, 2, 5, 9]) for _ in range(width)] for _ in range(height)]
            start = (rng.randrange(height), rng.randrange(width))
            target = (rng.randrange(height), rng.randrange(width))
            for r, c in (start, target):
                if costs[r][c] is None:
                    costs[r][c] = 3
            self.assertEqual(min_energy(costs, start, target), slow_energy(costs, start, target), costs)


if __name__ == "__main__":
    unittest.main()
