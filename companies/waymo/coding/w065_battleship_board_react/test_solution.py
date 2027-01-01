"""Tests for w065. They import only public names from the solution module."""

import json
import random
import unittest

from solution import BattleshipBoard, FiringBoard, LargeFleetBoard, SavedBoard, Ship

BOAT = Ship("boat", ((0, 0), (0, 1)))
RAFT = Ship("raft", ((2, 2),))
CYCLE = ("empty", "red", "white")


def random_fleet(rng, rows, cols):
    """Ships that lie in a straight line and do not overlap."""
    free = {(r, c) for r in range(rows) for c in range(cols)}
    fleet = []
    for number in range(rng.randrange(5)):
        length, row, col = rng.randrange(1, 4), rng.randrange(rows), rng.randrange(cols)
        across = rng.random() < 0.5
        cells = tuple((row, col + i) if across else (row + i, col) for i in range(length))
        if set(cells) <= free:
            free -= set(cells)
            fleet.append(Ship(f"ship{number}", cells))
    return fleet


class BoardTests(unittest.TestCase):
    kinds = (BattleshipBoard, LargeFleetBoard, SavedBoard)

    def test_example_1(self):
        # cell clicked, new marker, boat, raft, status line
        steps = [
            ((0, 0), "red", "alive", "alive", "Ships sunk: 0 of 2"),
            ((0, 1), "red", "sunk", "alive", "Ships sunk: 1 of 2"),
            ((1, 3), "red", "sunk", "alive", "Ships sunk: 1 of 2"),
            ((2, 2), "red", "sunk", "sunk", "Ships sunk: 2 of 2"),
            ((0, 1), "white", "alive", "sunk", "Ships sunk: 1 of 2"),
            ((0, 1), "empty", "alive", "sunk", "Ships sunk: 1 of 2"),
            ((0, 1), "red", "sunk", "sunk", "Ships sunk: 2 of 2"),
        ]
        for kind in self.kinds:
            with self.subTest(kind=kind.__name__):
                board = kind(3, 4, [BOAT, RAFT])
                self.assertEqual(board.status_text(), "Ships sunk: 0 of 2")
                for cell, marker, boat, raft, line in steps:
                    self.assertEqual(board.click(*cell), marker)
                    self.assertEqual(board.marker(*cell), marker)
                    self.assertEqual(board.ship_status(), {"boat": boat, "raft": raft})
                    self.assertEqual(list(board.ship_status()), ["boat", "raft"])
                    self.assertEqual(board.status_text(), line)

    def test_no_ships_and_smallest_board(self):
        for kind in self.kinds:
            board = kind(1, 1, [])
            self.assertEqual([board.click(0, 0) for _ in range(4)], ["red", "white", "empty", "red"])
            self.assertEqual((board.ship_status(), board.status_text()), ({}, "Ships sunk: 0 of 0"))

    def test_length(self):
        self.assertEqual((BOAT.length, RAFT.length), (2, 1))

    def test_markers_is_a_copy_and_rows_are_separate(self):
        board = BattleshipBoard(2, 2, [])
        board.markers()[0][0] = "red"
        board.click(1, 0)
        self.assertEqual(board.markers(), [["empty", "empty"], ["red", "empty"]])

    def test_bad_cells(self):
        for kind in self.kinds + (FiringBoard,):
            board = kind(3, 4, [BOAT])
            for cell in ((-1, 0), (0, -1), (3, 0), (0, 4), (True, 0), (0, 1.0), ("0", 0)):
                with self.assertRaises(ValueError):
                    board.click(*cell)
                with self.assertRaises(ValueError):
                    board.marker(*cell)
            self.assertEqual(board.markers(), [["empty"] * 4] * 3)

    def test_bad_size_or_fleet(self):
        for rows, cols in ((0, 3), (3, 0), (-1, 3), (1.5, 3), (True, 3), ("3", 3)):
            with self.assertRaises(ValueError):
                BattleshipBoard(rows, cols, [])
        bad_fleets = [
            [Ship("a", ())],
            [Ship("", ((0, 0),))],
            [Ship("a", ((0, 0),)), Ship("a", ((1, 1),))],
            [Ship("a", ((0, 0),)), Ship("b", ((0, 0),))],
            [Ship("a", ((0, 0), (0, 0)))],
            [Ship("a", ((3, 0),))],
            [Ship("a", ((0, 4),))],
            [Ship("a", ((0, -1),))],
        ]
        for fleet in bad_fleets:
            with self.subTest(fleet=fleet), self.assertRaises(ValueError):
                BattleshipBoard(3, 4, fleet)

    def test_random_against_click_counts(self):
        rng = random.Random(65)
        for _ in range(150):
            rows, cols = rng.randrange(1, 6), rng.randrange(1, 6)
            fleet = random_fleet(rng, rows, cols)
            boards = [kind(rows, cols, fleet) for kind in self.kinds]
            clicks = [[0] * cols for _ in range(rows)]
            before = {ship.ship_id: "alive" for ship in fleet}
            for _ in range(60):
                # Prefer ship cells, so that ships really sink and come back.
                cells = [cell for ship in fleet for cell in ship.cells]
                near = cells and rng.random() < 0.7
                row, col = rng.choice(cells) if near else (rng.randrange(rows), rng.randrange(cols))
                clicks[row][col] += 1
                markers = [[CYCLE[n % 3] for n in line] for line in clicks]
                status = {
                    ship.ship_id: "sunk" if all(clicks[r][c] % 3 == 1 for r, c in ship.cells) else "alive"
                    for ship in fleet
                }
                for board in boards:
                    self.assertEqual(board.click(row, col), markers[row][col])
                    self.assertEqual(board.markers(), markers)
                    self.assertEqual(board.ship_status(), status)
                    sunk = list(status.values()).count("sunk")
                    self.assertEqual(board.status_text(), f"Ships sunk: {sunk} of {len(fleet)}")
                changed = [name for name in status if status[name] != before[name]]
                self.assertEqual(boards[1].changed_ship(), changed[0] if changed else None)
                before = status


class FiringTests(unittest.TestCase):
    def test_example_2(self):
        board = FiringBoard(3, 4, [BOAT, RAFT])
        shots = [
            ((1, 1), "white", "Ships sunk: 0 of 2"),
            ((0, 0), "red", "Ships sunk: 0 of 2"),
            ((0, 0), "red", "Ships sunk: 0 of 2"),
            ((0, 1), "red", "Ships sunk: 1 of 2"),
            ((1, 1), "white", "Ships sunk: 1 of 2"),
        ]
        for cell, marker, line in shots:
            self.assertEqual(board.click(*cell), marker)
            self.assertEqual(board.status_text(), line)
            self.assertFalse(board.is_over())
        self.assertEqual(board.click(2, 2), "red")
        self.assertTrue(board.is_over())
        self.assertEqual(board.click(2, 3), "empty")
        self.assertEqual(board.click(2, 2), "red")

    def test_board_without_ships_never_ends(self):
        board = FiringBoard(1, 2, [])
        self.assertEqual([board.click(0, 0), board.click(0, 1)], ["white", "white"])
        self.assertFalse(board.is_over())

    def test_random(self):
        rng = random.Random(7)
        for _ in range(200):
            rows, cols = rng.randrange(1, 5), rng.randrange(1, 5)
            fleet = random_fleet(rng, rows, cols)
            ship_cells = {cell for ship in fleet for cell in ship.cells}
            board, shot = FiringBoard(rows, cols, fleet), set()
            for _ in range(40):
                cell = rng.randrange(rows), rng.randrange(cols)
                if not ship_cells or not ship_cells <= shot:
                    shot.add(cell)
                want = "empty" if cell not in shot else "red" if cell in ship_cells else "white"
                self.assertEqual(board.click(*cell), want)
                self.assertEqual(board.is_over(), bool(ship_cells) and ship_cells <= shot)
                self.assertEqual(
                    board.ship_status(),
                    {s.ship_id: "sunk" if set(s.cells) <= shot else "alive" for s in fleet},
                )


class SavedTests(unittest.TestCase):
    def test_round_trip(self):
        board = SavedBoard(3, 4, [BOAT, RAFT])
        for cell in ((0, 0), (0, 1), (1, 1), (1, 1)):
            board.click(*cell)
        fresh = SavedBoard(3, 4, [BOAT, RAFT])
        self.assertTrue(fresh.restore(board.save()))
        self.assertEqual(fresh.markers(), board.markers())
        self.assertEqual(fresh.ship_status(), {"boat": "sunk", "raft": "alive"})
        fresh.click(0, 0)
        self.assertEqual(board.marker(0, 0), "red")

    def test_damaged_text_changes_nothing(self):
        board = SavedBoard(2, 2, [])
        board.click(0, 0)
        good = json.loads(board.save())
        bad = ["", "{", "[]", "null", "[" * 100000, None, "{}"]
        bad += [json.dumps({**good, "markers": m}) for m in
                (None, [], ["R."], ["R.", ".."] * 2, ["R.", "."], ["R.", "..."], ["R.", ".x"], ["R.", 5])]
        bad += [json.dumps({**good, "version": 2}), json.dumps({"markers": ["R.", ".."]})]
        other = SavedBoard(2, 3, [])
        bad.append(other.save())
        for text in bad:
            with self.subTest(text=str(text)[:60]):
                self.assertFalse(board.restore(text))
                self.assertEqual(board.markers(), [["red", "empty"], ["empty", "empty"]])


class AdversarialTests(unittest.TestCase):
    def test_rejected_click_changes_nothing(self):
        board = LargeFleetBoard(3, 4, [BOAT, RAFT])
        board.click(2, 2)
        before = board.markers()
        for cell in ((3, 0), (-1, -1), (0, 4)):
            with self.assertRaises(ValueError):
                board.click(*cell)
        self.assertEqual(board.changed_ship(), "raft")
        self.assertEqual((board.markers(), board.status_text()), (before, "Ships sunk: 1 of 2"))

    def test_fleet_from_an_iterator_with_bent_and_split_ships(self):
        cells = [[0, 0], [1, 1], [0, 2]]  # no straight line, and lists in place of tuples
        for kind in (BattleshipBoard, LargeFleetBoard, SavedBoard, FiringBoard):
            board = kind(2, 3, iter([Ship("bent", cells), Ship("dot", ((0, 1),))]))
            for row, col in ((0, 0), (0, 2)):
                board.click(row, col)
            self.assertEqual(board.ship_status(), {"bent": "alive", "dot": "alive"})
            board.click(1, 1)
            self.assertEqual(board.ship_status(), {"bent": "sunk", "dot": "alive"})
        cells.append([1, 0])  # the board must not follow later changes of this list
        self.assertEqual(board.status_text(), "Ships sunk: 1 of 2")


if __name__ == "__main__":
    unittest.main()
