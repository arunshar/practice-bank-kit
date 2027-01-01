"""Tests for u120. They import only public names from the module `solution`."""
import random
import unittest

from solution import (
    min_knight_moves,
    min_knight_moves_huge,
    min_knight_moves_with_blocked,
    shortest_knight_route,
)

JUMPS = [(a, b) for a in range(-2, 3) for b in range(-2, 3) if abs(a * b) == 2]


def brute_distances(radius, blocked=()):
    """Spread from (0, 0) over a window of the board, one move count at a time."""
    size = range(-radius, radius + 1)
    free = {(r, c) for r in size for c in size} - set(blocked)
    found = {}
    circle = {(0, 0)} & free
    moves = 0
    while circle:
        for square in circle:
            found[square] = moves
        moves += 1
        circle = {(r + a, c + b) for r, c in circle for a, b in JUMPS} & free - set(found)
    return found


# A route that leaves this window and comes back to within 12 needs at least 16 moves, and
# every answer within 12 is at most 9. So the window cannot change these answers.
OPEN_BOARD = brute_distances(20)
EXAMPLES = [(2, 1, 1), (5, 5, 4), (0, 0, 0), (1, 1, 2), (1, 0, 3), (2, 2, 4), (-2, -1, 1),
            (0, -3, 3), (4, 0, 2)]
BAD_NUMBERS = (1.0, "1", None, True, [1])


class TestOpenBoard(unittest.TestCase):
    FORMS = (min_knight_moves, min_knight_moves_huge,
             lambda x, y: min_knight_moves_with_blocked(x, y, []),
             lambda x, y: len(shortest_knight_route(x, y)) - 1)

    def test_examples(self):
        for solve in self.FORMS:
            for x, y, want in EXAMPLES:
                with self.subTest(x=x, y=y):
                    self.assertEqual(solve(x, y), want)

    def test_every_near_target(self):
        for solve in self.FORMS:
            for x in range(-12, 13):
                for y in range(-12, 13):
                    self.assertEqual(solve(x, y), OPEN_BOARD[(x, y)], (x, y))

    def test_source_limits(self):
        cases = [(300, 0, 150), (0, -300, 150), (150, 150, 100), (-150, 150, 100),
                 (200, -100, 100), (299, 1, 150), (-1, -299, 150)]
        for solve in self.FORMS:
            for x, y, want in cases:
                with self.subTest(x=x, y=y):
                    self.assertEqual(solve(x, y), want)

    def test_random_targets_agree(self):
        rng = random.Random(120)
        for _ in range(15):
            x = rng.randint(-150, 150)
            y = rng.randint(-(150 - abs(x)), 150 - abs(x))
            values = {solve(x, y) for solve in self.FORMS}
            self.assertEqual(len(values), 1, (x, y, values))

    def test_bad_input(self):
        for solve in self.FORMS:
            for bad in BAD_NUMBERS:
                with self.subTest(bad=bad):
                    with self.assertRaises(ValueError):
                        solve(bad, 0)
                    with self.assertRaises(ValueError):
                        solve(0, bad)


class TestHuge(unittest.TestCase):
    def test_every_value_is_one_more_than_its_best_neighbor(self):
        # Together with the value 0 at (0, 0), this property fixes every distance.
        for x in range(-40, 41):
            for y in range(-40, 41):
                if (x, y) != (0, 0):
                    best = min(min_knight_moves_huge(x + a, y + b) for a, b in JUMPS)
                    self.assertEqual(min_knight_moves_huge(x, y), best + 1, (x, y))

    def test_very_large_values(self):
        big = 10**18
        self.assertEqual(min_knight_moves_huge(2 * big, 0), big)
        self.assertEqual(min_knight_moves_huge(-3 * big, 3 * big), 2 * big)
        # A float cannot hold this odd value, so float division would be wrong.
        self.assertEqual(min_knight_moves_huge(0, big - 5), 5 * 10**17 - 1)


    def test_far_values_agree_with_their_neighbors(self):
        # The ratio of the coordinates decides which bound counts, so test near 2 to 1.
        big = 10**18
        rng = random.Random(1201)
        points = [(2 * big + d, big + e) for d in range(-3, 4) for e in range(-3, 4)]
        points += [(rng.randint(-big, big), rng.randint(-big, big)) for _ in range(200)]
        for x, y in points:
            best = min(min_knight_moves_huge(x + a, y + b) for a, b in JUMPS)
            self.assertEqual(min_knight_moves_huge(x, y), best + 1, (x, y))


class TestRoute(unittest.TestCase):
    def check(self, x, y):
        route = shortest_knight_route(x, y)
        self.assertEqual(route[0], (0, 0))
        self.assertEqual(route[-1], (x, y))
        for (r1, c1), (r2, c2) in zip(route, route[1:]):
            self.assertIn((r2 - r1, c2 - c1), JUMPS)

    def test_start_is_the_target(self):
        self.assertEqual(shortest_knight_route(0, 0), [(0, 0)])

    def test_every_near_target(self):
        for x in range(-9, 10):
            for y in range(-9, 10):
                self.check(x, y)

    def test_far_targets(self):
        for x, y in ((300, 0), (-100, 200), (4000, -3999)):
            self.check(x, y)


class TestBlocked(unittest.TestCase):
    def test_examples(self):
        solve = min_knight_moves_with_blocked
        self.assertEqual(solve(1, 1, [(2, -1)]), 2)
        self.assertEqual(solve(1, 1, [(2, -1), (-1, 2)]), 4)
        self.assertEqual(solve(2, 1, [(1, 0), (1, 1), (2, 0)]), 1)

    def test_shut_in_start_or_target(self):
        around_start = JUMPS
        around_target = [(20 + a, 20 + b) for a, b in JUMPS]
        self.assertEqual(min_knight_moves_with_blocked(20, 20, around_start), -1)
        self.assertEqual(min_knight_moves_with_blocked(20, 20, around_target), -1)
        one_way_in = around_target[1:]
        self.assertEqual(min_knight_moves_with_blocked(20, 20, one_way_in) % 2, 0)
        self.assertGreaterEqual(min_knight_moves_with_blocked(20, 20, one_way_in), 14)

    def test_long_wall_forces_a_detour(self):
        # A wall of two full rows cannot be jumped, so the knight goes around one end.
        walls = [(r, c) for r in (3, 4) for c in range(-6, 7)]
        want = brute_distances(20, walls)[(7, 0)]
        self.assertEqual(want, 9)
        self.assertEqual(min_knight_moves(7, 0), 5)
        self.assertEqual(min_knight_moves_with_blocked(7, 0, walls), want)

    def test_shut_in_region_of_two_squares(self):
        region = [(0, 0), (2, 1)]
        walls = {(r + a, c + b) for r, c in region for a, b in JUMPS} - set(region)
        self.assertEqual(min_knight_moves_with_blocked(2, 1, walls), 1)
        self.assertEqual(min_knight_moves_with_blocked(5, 5, walls), -1)

    def test_blocked_ends(self):
        self.assertEqual(min_knight_moves_with_blocked(2, 1, [(0, 0)]), -1)
        self.assertEqual(min_knight_moves_with_blocked(2, 1, [(2, 1)]), -1)
        self.assertEqual(min_knight_moves_with_blocked(0, 0, [(0, 0)]), -1)

    def test_repeats_lists_and_generators(self):
        walls = [[2, -1], [-1, 2], [2, -1]]
        self.assertEqual(min_knight_moves_with_blocked(1, 1, walls), 4)
        self.assertEqual(walls, [[2, -1], [-1, 2], [2, -1]])
        self.assertEqual(min_knight_moves_with_blocked(1, 1, (w for w in walls)), 4)

    def test_bad_blocked_squares(self):
        for bad in ((1,), (1, 2, 3), (1.0, 2), (True, 2), "12", None, 5):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                min_knight_moves_with_blocked(2, 1, [bad])

    def test_random_against_brute_force(self):
        rng = random.Random(1200)
        near = [(r, c) for r in range(-3, 4) for c in range(-3, 4)]
        unreachable = 0
        for _ in range(120):
            walls = rng.sample(near, rng.randint(5, 40))
            x, y = rng.choice(near)
            want = brute_distances(14, walls).get((x, y), -1)
            # A route that leaves the window and returns needs at least 12 moves.
            self.assertLessEqual(want, 12)
            unreachable += want == -1
            self.assertEqual(min_knight_moves_with_blocked(x, y, walls), want, (x, y, walls))
        self.assertGreater(unreachable, 10)


if __name__ == "__main__":
    unittest.main()
