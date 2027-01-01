import random
import time
import unittest

from solution import GridBoard, PlaneBoard, SeparateReplaceBoard, run_commands


class PlaneBoardTest(unittest.TestCase):
    def test_source_example(self):
        text = "7\nADD 0 0 2 2\nADD 1 1 3 3\nCOUNT 1 1\nUNDO\nCOUNT 1 1\nUNDO\nCOUNT 1 1\n"
        self.assertEqual(run_commands(text), [2, 1, 0])

    def test_every_border_point_counts(self):
        board = PlaneBoard()
        board.add(-2, -1, 2, 1)
        for x in range(-3, 4):
            for y in range(-2, 3):
                expected = 1 if abs(x) <= 2 and abs(y) <= 1 else 0
                self.assertEqual(board.count(x, y), expected, (x, y))

    def test_corner_order_does_not_matter(self):
        for corners in [(0, 0, 4, 2), (4, 2, 0, 0), (0, 2, 4, 0), (4, 0, 0, 2)]:
            board = PlaneBoard()
            board.add(*corners)
            self.assertEqual([board.count(3, 1), board.count(1, 3)], [1, 0])

    def test_touching_rectangles_share_the_edge(self):
        board = PlaneBoard()
        board.add(0, 0, 2, 2)
        board.add(2, 0, 4, 2)
        self.assertEqual([board.count(1, 1), board.count(2, 1), board.count(3, 1)], [1, 2, 1])

    def test_zero_size_and_duplicates(self):
        board = PlaneBoard()
        board.add(5, 5, 5, 5)
        board.add(5, 5, 5, 5)
        board.add(5, 0, 5, 9)
        self.assertEqual([board.count(5, 5), board.count(5, 9), board.count(6, 5)], [3, 1, 0])

    def test_undo_skips_counts_and_reports_empty(self):
        board = PlaneBoard()
        self.assertIs(board.undo(), False)
        board.add(0, 0, 1, 1)
        board.count(0, 0)
        self.assertIs(board.undo(), True)
        self.assertIs(board.undo(), False)
        board.add(0, 0, 1, 1)
        self.assertEqual(board.count(0, 0), 1)

    def test_large_coordinates(self):
        big = 10**9
        self.assertEqual(
            run_commands(f"3\nADD {big} {-big} {-big} {big}\nCOUNT {-big} {big}\nCOUNT 0 {big + 1}"),
            [1, 0],
        )

    def test_bad_coordinates(self):
        board = PlaneBoard()
        for bad in (1.5, True, "1", None):
            with self.assertRaises(ValueError):
                board.add(0, 0, bad, 1)
            with self.assertRaises(ValueError):
                board.count(bad, 0)
            with self.assertRaises(ValueError):
                board.count(0, bad)
        self.assertIs(board.undo(), False)

    def test_malformed_text(self):
        bad_texts = [
            "", "0", "x\nUNDO", "2\nUNDO", "1\nUNDO\nUNDO", "1 1\nUNDO", "1\nundo", "1\nUNDO 1",
            "1\nADD 1 2 3", "1\nADD 1 2 3 4 5", "1\nCOUNT 1", "1\nCOUNT 1 \u0662",
            "1\nCOUNT 1 1_0", "1\nCOUNT 1 -", "1\nCOUNT 1 --1", "1\nCOUNT 1 +1", "1\nMOVE 1 2",
            "1\nMOVE 1 2 3 4", "1\nUNDO 1 2 3 4", "1\nADD 1 2", "1\nCOUNT 1 2 3 4",
        ]
        for text in bad_texts:
            with self.subTest(text=text), self.assertRaises(ValueError):
                run_commands(text)

    def test_blank_lines_and_no_counts(self):
        self.assertEqual(run_commands("\n2\n\nUNDO\nADD 0 0 1 1\n\n"), [])

    def test_random_against_live_list(self):
        rng = random.Random(21)
        for _ in range(100):
            board, live = PlaneBoard(), []
            for _ in range(60):
                action = rng.random()
                if action < 0.45:
                    corners = [rng.randint(-4, 4) for _ in range(4)]
                    board.add(*corners)
                    x1, y1, x2, y2 = corners
                    points = {
                        (x, y)
                        for x in range(min(x1, x2), max(x1, x2) + 1)
                        for y in range(min(y1, y2), max(y1, y2) + 1)
                    }
                    live.append(points)
                elif action < 0.7:
                    self.assertIs(board.undo(), bool(live))
                    live = live[:-1]
                x, y = rng.randint(-5, 5), rng.randint(-5, 5)
                self.assertEqual(board.count(x, y), sum((x, y) in p for p in live))


class CountsMixin:
    def counts(self, board, rows, cols):
        return [[board.count_at(r, c) for c in range(cols)] for r in range(rows)]


class GridBoardTest(CountsMixin, unittest.TestCase):

    def test_bank_example(self):
        board = GridBoard(4, 5)
        board.add("A", 0, 0, 1, 2)
        board.add("B", 1, 1, 3, 3)
        self.assertEqual(board.count_at(1, 2), 2)
        board.add("A", 3, 3, 3, 4)
        self.assertEqual((board.count_at(1, 2), board.count_at(3, 3)), (1, 2))
        self.assertIs(board.remove("C"), False)
        self.assertIs(board.undo(), True)
        self.assertEqual((board.count_at(1, 2), board.count_at(3, 3)), (2, 1))
        self.assertEqual(board.remove_at(1, 1), {"A", "B"})
        self.assertEqual(board.count_at(1, 1), 0)
        self.assertIs(board.undo(), True)
        self.assertEqual(board.count_at(1, 1), 2)
        self.assertEqual([board.undo(), board.undo(), board.undo()], [True, True, False])
        self.assertEqual(self.counts(board, 4, 5), [[0] * 5 for _ in range(4)])

    def test_exact_cells_and_corner_order(self):
        for corners in [(1, 1, 2, 3), (2, 3, 1, 1), (1, 3, 2, 1), (2, 1, 1, 3)]:
            board = GridBoard(4, 5)
            board.add("a", *corners)
            self.assertEqual(board.get("a"), (1, 1, 2, 3))
            self.assertEqual(
                self.counts(board, 4, 5),
                [[0, 0, 0, 0, 0], [0, 1, 1, 1, 0], [0, 1, 1, 1, 0], [0, 0, 0, 0, 0]],
            )

    def test_neighbours_share_no_cell(self):
        board = GridBoard(1, 4)
        board.add("a", 0, 0, 0, 1)
        board.add("b", 0, 2, 0, 3)
        self.assertEqual(self.counts(board, 1, 4), [[1, 1, 1, 1]])
        self.assertEqual(board.remove_at(0, 1), {"a"})

    def test_failed_calls_do_not_use_an_undo(self):
        board = GridBoard(3, 3)
        self.assertIs(board.undo(), False)
        board.add("a", 0, 0, 1, 1)
        self.assertIs(board.remove("b"), False)
        self.assertEqual(board.remove_at(2, 2), set())
        self.assertEqual(board.get("a"), (0, 0, 1, 1))
        self.assertIs(board.undo(), True)
        self.assertIsNone(board.get("a"))
        self.assertIs(board.undo(), False)

    def test_adding_a_known_id_replaces_the_old_rectangle(self):
        board = GridBoard(3, 3)
        board.add("a", 0, 0, 1, 1)
        board.add("a", 1, 1, 2, 2)
        self.assertEqual(self.counts(board, 3, 3), [[0, 0, 0], [0, 1, 1], [0, 1, 1]])
        self.assertEqual(board.remove_at(0, 0), set())
        board.add("a", 1, 1, 2, 2)  # the same rectangle again is still one change
        self.assertEqual(board.count_at(1, 1), 1)
        board.undo()
        self.assertEqual(board.get("a"), (1, 1, 2, 2))
        board.undo()
        self.assertEqual(board.get("a"), (0, 0, 1, 1))

    def test_undo_restores_the_version_before_each_change(self):
        board = GridBoard(1, 6)
        board.add("a", 0, 0, 0, 0)
        board.add("a", 0, 1, 0, 2)
        board.remove("a")
        board.add("a", 0, 5, 0, 5)
        seen = [board.get("a")]
        while board.undo():
            seen.append(board.get("a"))
        self.assertEqual(seen, [(0, 5, 0, 5), None, (0, 1, 0, 2), (0, 0, 0, 0), None])

    def test_batch_is_one_step_and_keeps_others(self):
        board = GridBoard(3, 3)
        board.add("a", 0, 0, 1, 1)
        board.add("b", 1, 1, 2, 2)
        board.add("c", 2, 0, 2, 0)
        before = self.counts(board, 3, 3)
        self.assertEqual(board.remove_at(1, 1), {"a", "b"})
        self.assertEqual(self.counts(board, 3, 3), [[0, 0, 0], [0, 0, 0], [1, 0, 0]])
        board.undo()
        self.assertEqual(self.counts(board, 3, 3), before)
        board.undo()
        self.assertEqual([board.get(i) is not None for i in "abc"], [True, True, False])

    def test_full_undo_after_every_kind_of_change_on_border_cells(self):
        board = GridBoard(3, 4)
        board.add("", 0, 0, 2, 3)  # the empty id is legal
        board.add("x", 2, 3, 2, 3)
        states = [self.counts(board, 3, 4)]
        board.add("x", 0, 3, 2, 3)
        states.append(self.counts(board, 3, 4))
        self.assertEqual(board.remove_at(0, 3), {"", "x"})
        board.add("x", 0, 0, 0, 0)  # the id is free again
        states.append([[0] * 4 for _ in range(3)])
        board.undo()
        while states:
            self.assertEqual(self.counts(board, 3, 4), states.pop())
            board.undo()
        self.assertEqual(board.get(""), (0, 0, 2, 3))
        self.assertIsNone(board.get("x"))

    def test_a_replaced_rectangle_leaves_the_batch_of_its_old_cell(self):
        # "a" moves away from the cell, so the batch there must not touch it. Undo brings
        # the changes back one at a time, and the failed calls in between do not count.
        board = GridBoard(2, 4)
        board.add("a", 0, 0, 1, 1)
        board.add("b", 0, 1, 0, 2)
        board.add("a", 1, 3, 1, 3)
        self.assertEqual(board.remove_at(0, 1), {"b"})
        self.assertEqual(board.remove_at(0, 1), set())
        self.assertIs(board.remove("b"), False)
        self.assertEqual(self.counts(board, 2, 4), [[0, 0, 0, 0], [0, 0, 0, 1]])
        self.assertIs(board.undo(), True)
        self.assertEqual(self.counts(board, 2, 4), [[0, 1, 1, 0], [0, 0, 0, 1]])
        self.assertIs(board.undo(), True)
        self.assertEqual(self.counts(board, 2, 4), [[1, 2, 1, 0], [1, 1, 0, 0]])
        self.assertEqual(board.remove_at(0, 1), {"a", "b"})

    def test_undone_batch_can_be_removed_again(self):
        board = GridBoard(2, 2)
        board.add("a", 0, 0, 1, 1)
        board.add("b", 1, 1, 0, 0)
        for _ in range(3):
            self.assertEqual(board.remove_at(1, 0), {"a", "b"})
            self.assertIs(board.undo(), True)
            self.assertEqual(board.count_at(1, 0), 2)

    def test_returned_set_is_not_shared_state(self):
        board = GridBoard(1, 1)
        board.add("a", 0, 0, 0, 0)
        board.remove_at(0, 0).clear()
        board.undo()
        self.assertEqual(board.count_at(0, 0), 1)

    def test_invalid_arguments_change_nothing(self):
        board = GridBoard(2, 3)
        board.add("a", 0, 0, 1, 1)
        before = self.counts(board, 2, 3)
        for bad in [(-1, 0), (0, -1), (2, 0), (0, 3), (0.0, 0), (True, 0), (0, None)]:
            with self.subTest(bad=bad):
                for call in (
                    lambda: board.count_at(*bad),
                    lambda: board.remove_at(*bad),
                    lambda: board.add("b", 0, 0, *bad),
                    lambda: board.add("a", *bad, 0, 0),
                ):
                    with self.assertRaises(ValueError):
                        call()
        for call in (
            lambda: board.add(1, 0, 0, 0, 0),
            lambda: board.add(None, 0, 0, 0, 0),
            lambda: board.remove(1),
            lambda: board.get(1),
        ):
            with self.assertRaises(ValueError):
                call()
        self.assertEqual(self.counts(board, 2, 3), before)
        self.assertEqual([board.undo(), board.undo()], [True, False])

    def test_invalid_sizes(self):
        for size in [(0, 1), (1, 0), (-1, 2), (1.0, 1), (True, 1), (1, 1.0), (1, True), (2, -1)]:
            with self.subTest(size=size), self.assertRaises(ValueError):
                GridBoard(*size)

    def test_counts_stay_fast_with_many_rectangles(self):
        board = GridBoard(5, 5)
        for i in range(5000):
            board.add(str(i), 0, 0, 4, 4)
        start = time.perf_counter()
        for i in range(100_000):
            self.assertEqual(board.count_at(i % 5, 2), 5000)
            if time.perf_counter() - start > 4:
                self.fail("count_at depends on the number of rectangles")

    def test_random_against_snapshots(self):
        # The model stores full copies of {id: set of cells}, one per change.
        rng = random.Random(210)
        rows, cols = 4, 5
        for _ in range(150):
            board, states = GridBoard(rows, cols), [{}]
            for _ in range(50):
                now = states[-1]
                rect_id = rng.choice("abcdef")
                r1, r2 = rng.randrange(rows), rng.randrange(rows)
                c1, c2 = rng.randrange(cols), rng.randrange(cols)
                cells = {
                    (r, c)
                    for r in range(min(r1, r2), max(r1, r2) + 1)
                    for c in range(min(c1, c2), max(c1, c2) + 1)
                }
                action = rng.choice(["add", "add", "add", "remove", "remove_at", "undo"])
                if action == "add":
                    board.add(rect_id, r1, c1, r2, c2)
                    states.append({**now, rect_id: cells})
                elif action == "remove":
                    ok = rect_id in now
                    self.assertIs(board.remove(rect_id), ok)
                    if ok:
                        states.append({k: v for k, v in now.items() if k != rect_id})
                elif action == "remove_at":
                    hit = {k for k, v in now.items() if (r1, c1) in v}
                    self.assertEqual(board.remove_at(r1, c1), hit)
                    if hit:
                        states.append({k: v for k, v in now.items() if k not in hit})
                else:
                    self.assertIs(board.undo(), len(states) > 1)
                    if len(states) > 1:
                        states.pop()
                expected = [
                    [sum((r, c) in v for v in states[-1].values()) for c in range(cols)]
                    for r in range(rows)
                ]
                self.assertEqual(self.counts(board, rows, cols), expected)


class SeparateReplaceBoardTest(CountsMixin, unittest.TestCase):
    """The bank's own variant: add refuses a known id, and replace refuses an unknown one."""

    def test_refused_calls_change_nothing_and_use_no_undo(self):
        board = SeparateReplaceBoard(3, 3)
        self.assertIs(board.replace("a", 0, 0, 0, 0), False)
        self.assertIs(board.add("a", 0, 0, 1, 1), True)
        self.assertIs(board.add("a", 2, 2, 2, 2), False)
        self.assertEqual(self.counts(board, 3, 3), [[1, 1, 0], [1, 1, 0], [0, 0, 0]])
        self.assertIs(board.replace("a", 1, 1, 2, 2), True)
        self.assertEqual(self.counts(board, 3, 3), [[0, 0, 0], [0, 1, 1], [0, 1, 1]])
        self.assertIs(board.undo(), True)
        self.assertEqual(board.get("a"), (0, 0, 1, 1))
        self.assertEqual([board.undo(), board.undo()], [True, False])

    def test_remove_at_frees_the_id(self):
        board = SeparateReplaceBoard(2, 2)
        board.add("a", 0, 0, 1, 1)
        self.assertEqual(board.remove_at(1, 1), {"a"})
        self.assertIs(board.replace("a", 0, 0, 0, 0), False)
        self.assertIs(board.add("a", 0, 1, 0, 1), True)
        self.assertEqual(self.counts(board, 2, 2), [[0, 1], [0, 0]])

    def test_bad_arguments_raise_before_the_id_is_looked_up(self):
        board = SeparateReplaceBoard(2, 2)
        board.add("a", 0, 0, 0, 0)
        for call in (
            lambda: board.add("a", 0, 0, 2, 0),
            lambda: board.replace("missing", 0, 0, 0, -1),
            lambda: board.replace(None, 0, 0, 0, 0),
        ):
            with self.assertRaises(ValueError):
                call()
        self.assertEqual([board.undo(), board.undo()], [True, False])


if __name__ == "__main__":
    unittest.main()
