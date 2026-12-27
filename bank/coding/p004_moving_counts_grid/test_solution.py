import random
import unittest

from solution import FleetGrid


class PlainFleet:
    """The oracle: one dictionary and a full scan for every question."""

    def __init__(self, cell_size):
        self.size = cell_size
        self.last = {}

    def report(self, scooter, t, x, y):
        if scooter in self.last and self.last[scooter][0] >= t:
            return False
        self.last[scooter] = (t, x, y)
        return True

    def remove(self, scooter):
        return self.last.pop(scooter, None) is not None

    def count(self, x1, y1, x2, y2):
        return sum(
            x1 <= x <= x2 and y1 <= y <= y2 for _, x, y in self.last.values()
        )

    def occupied_cells(self):
        return len({
            ((x - x % self.size), (y - y % self.size))
            for _, x, y in self.last.values()
        })


class FleetGridTest(unittest.TestCase):
    def test_example(self):
        for fleet in (FleetGrid(10), PlainFleet(10)):
            self.assertTrue(fleet.report("a", 1, 3, 4))
            self.assertTrue(fleet.report("b", 1, 12, 4))
            self.assertTrue(fleet.report("c", 1, -1, -1))
            self.assertEqual(fleet.occupied_cells(), 3)
            self.assertEqual(fleet.count(0, 0, 12, 9), 2)
            self.assertTrue(fleet.report("a", 5, 25, 4))
            self.assertFalse(fleet.report("a", 3, 0, 0))
            self.assertEqual(fleet.count(0, 0, 12, 9), 1)
            self.assertEqual(fleet.count(-1, -1, 25, 4), 3)
            self.assertTrue(fleet.remove("b"))
            self.assertFalse(fleet.remove("b"))
            self.assertEqual(fleet.occupied_cells(), 2)

    def test_empty_index_and_reversed_rectangle(self):
        grid = FleetGrid(5)
        self.assertEqual(grid.count(-100, -100, 100, 100), 0)
        self.assertEqual(grid.occupied_cells(), 0)
        grid.report(1, 0, 3, 3)
        self.assertEqual(grid.count(4, 0, 2, 9), 0)
        self.assertEqual(grid.count(0, 9, 9, 0), 0)

    def test_equal_time_is_ignored(self):
        grid = FleetGrid(5)
        self.assertTrue(grid.report(1, 7, 0, 0))
        self.assertFalse(grid.report(1, 7, 9, 9))
        self.assertEqual(grid.count(0, 0, 0, 0), 1)

    def test_remove_also_forgets_the_time(self):
        grid = FleetGrid(5)
        grid.report(1, 100, 0, 0)
        self.assertTrue(grid.remove(1))
        self.assertTrue(grid.report(1, 5, 20, 20))
        self.assertEqual(grid.count(20, 20, 20, 20), 1)

    def test_move_inside_one_cell(self):
        grid = FleetGrid(10)
        grid.report(1, 0, 1, 1)
        grid.report(1, 1, 8, 8)
        self.assertEqual(grid.count(0, 0, 5, 5), 0)
        self.assertEqual(grid.count(5, 5, 9, 9), 1)
        self.assertEqual(grid.occupied_cells(), 1)

    def test_rectangle_of_exactly_one_cell(self):
        grid = FleetGrid(10)
        for name, (x, y) in enumerate(
            [(0, 0), (9, 9), (10, 5), (-1, 5), (5, 10), (5, -1)]
        ):
            grid.report(name, 0, x, y)
        self.assertEqual(grid.count(0, 0, 9, 9), 2)
        self.assertEqual(grid.count(0, 0, 8, 8), 1)
        self.assertEqual(grid.count(-1, -1, 10, 10), 6)

    def test_huge_rectangle_and_long_trip(self):
        grid = FleetGrid(1)
        far = 10 ** 9
        for step in range(5000):
            grid.report("traveler", step, step * 1000 - far, step)
        self.assertEqual(grid.occupied_cells(), 1)
        self.assertEqual(grid.count(-far, -far, far, far), 1)

    def test_random_against_oracle(self):
        rng = random.Random(4404)
        for cell_size in (1, 3, 7, 50):
            grid, plain = FleetGrid(cell_size), PlainFleet(cell_size)
            for _ in range(5000):
                action = rng.random()
                if action < 0.6:
                    call = ("report", rng.randrange(40), rng.randrange(500),
                            rng.randrange(-30, 31), rng.randrange(-30, 31))
                elif action < 0.75:
                    call = ("remove", rng.randrange(40))
                elif action < 0.97:
                    call = ("count", *(rng.randrange(-35, 36) for _ in range(4)))
                    if rng.random() < 0.8:
                        _, x1, y1, x2, y2 = call
                        call = ("count", min(x1, x2), min(y1, y2),
                                max(x1, x2), max(y1, y2))
                else:
                    call = ("occupied_cells",)
                name, *args = call
                self.assertEqual(
                    getattr(grid, name)(*args), getattr(plain, name)(*args), call
                )


if __name__ == "__main__":
    unittest.main()
