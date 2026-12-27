import random
import unittest

from solution import LEFT, RIGHT, STATUSES, Board, BottomBoard, Task, visible_rows


def sample():
    return [
        Task("a", "Write spec", "todo"),
        Task("b", "Build API", "in_progress"),
        Task("c", "Fix login", "todo"),
        Task("d", "Set up CI", "done"),
        Task("e", "Add tests", "in_progress"),
    ]


def layout(board):
    return {s: [t.id for t in board.tasks_in(s)] for s in board.statuses}


class SharedRules:
    """Rules that both boards must follow."""

    make = None

    def test_grouping_keeps_input_order(self):
        self.assertEqual(layout(self.make(sample())),
                         {"todo": ["a", "c"], "in_progress": ["b", "e"], "done": ["d"]})

    def test_controls_are_hidden_at_the_edges(self):
        board = self.make(sample())
        self.assertEqual(board.controls("a"), (RIGHT,))
        self.assertEqual(board.controls("b"), (LEFT, RIGHT))
        self.assertEqual(board.controls("d"), (LEFT,))

    def test_controls_follow_the_task(self):
        board = self.make(sample()).move("a", RIGHT)
        self.assertEqual(board.controls("a"), (LEFT, RIGHT))
        self.assertEqual(board.move("a", RIGHT).controls("a"), (LEFT,))
        self.assertEqual(board.move("a", LEFT).controls("a"), (RIGHT,))

    def test_move_past_an_edge_returns_same_board(self):
        board = self.make(sample())
        before = layout(board)
        self.assertIs(board.move("a", LEFT), board)
        self.assertIs(board.move("d", RIGHT), board)
        self.assertEqual(layout(board), before)

    def test_move_changes_status_and_keeps_title(self):
        moved = self.make(sample()).move("d", LEFT)
        self.assertIn(Task("d", "Set up CI", "in_progress"), moved.tasks_in("in_progress"))
        self.assertEqual(moved.tasks_in("done"), ())

    def test_old_board_is_unchanged(self):
        board = self.make(sample())
        before = {s: board.tasks_in(s) for s in STATUSES}
        after = board.move("b", RIGHT)
        self.assertIsNot(after, board)
        self.assertEqual({s: board.tasks_in(s) for s in STATUSES}, before)
        self.assertEqual(board.controls("b"), (LEFT, RIGHT))

    def test_input_list_is_not_kept(self):
        tasks = sample()
        board = self.make(tasks)
        tasks.clear()
        self.assertEqual(layout(board)["todo"], ["a", "c"])

    def test_two_moves_of_one_task(self):
        board = self.make(sample()).move("a", RIGHT).move("a", RIGHT)
        self.assertNotIn("a", layout(board)["todo"] + layout(board)["in_progress"])
        self.assertEqual(layout(board)["done"].count("a"), 1)

    def test_unmoved_tasks_are_same_objects(self):
        board = self.make(sample())
        after = board.move("a", RIGHT)
        old = {t.id: t for s in STATUSES for t in board.tasks_in(s)}
        for status in STATUSES:
            for task in after.tasks_in(status):
                if task.id != "a":
                    self.assertIs(task, old[task.id])

    def test_empty_board(self):
        self.assertEqual(layout(self.make([])), {s: [] for s in STATUSES})

    def test_one_status_has_no_controls(self):
        board = self.make([Task("x", "", "only")], ["only"])
        self.assertEqual(board.controls("x"), ())
        self.assertIs(board.move("x", LEFT), board)
        self.assertIs(board.move("x", RIGHT), board)

    def test_custom_statuses(self):
        names = ["backlog", "doing", "review", "shipped"]
        board = self.make([Task("x", "", "backlog")], names)
        for expected in names[1:]:
            board = board.move("x", RIGHT)
            self.assertEqual([s for s in names if board.tasks_in(s)], [expected])
        self.assertEqual(board.controls("x"), (LEFT,))

    def test_bad_construction(self):
        a = Task("a", "", "todo")
        for tasks, statuses in [
            ([a, a], STATUSES),
            ([a, Task("a", "", "done")], STATUSES),
            ([Task("a", "", "blocked")], STATUSES),
            ([Task("", "", "todo")], STATUSES),
            ([Task(-1, "", "todo")], STATUSES),
            ([], []),
            ([a], ["todo", "todo"]),
        ]:
            with self.subTest(tasks=tasks, statuses=statuses), self.assertRaises(ValueError):
                self.make(tasks, statuses)

    def test_bad_calls(self):
        board = self.make(sample())
        for call in (
            lambda: board.move("zz", RIGHT),
            lambda: board.move(-1, RIGHT),
            lambda: board.move("a", "up"),
            lambda: board.move("a", -1),
            lambda: board.controls("zz"),
            lambda: board.controls(0),
            lambda: board.tasks_in("blocked"),
            lambda: board.tasks_in(-1),
        ):
            with self.assertRaises(ValueError):
                call()


class BoardTest(SharedRules, unittest.TestCase):
    make = Board

    def test_example_1(self):
        board = Board(sample()).move("a", RIGHT)
        self.assertEqual(layout(board), {"todo": ["c"], "in_progress": ["a", "b", "e"], "done": ["d"]})

    def test_moving_back_restores_the_place(self):
        board = Board(sample())
        self.assertEqual(layout(board.move("a", RIGHT).move("a", LEFT)), layout(board))


class BottomBoardTest(SharedRules, unittest.TestCase):
    make = BottomBoard

    def test_example_2(self):
        board = BottomBoard(sample()).move("a", RIGHT)
        self.assertEqual(layout(board), {"todo": ["c"], "in_progress": ["b", "e", "a"], "done": ["d"]})
        board = board.move("b", LEFT)
        self.assertEqual(layout(board), {"todo": ["c", "b"], "in_progress": ["e", "a"], "done": ["d"]})
        board = board.move("a", LEFT)
        self.assertEqual(layout(board), {"todo": ["c", "b", "a"], "in_progress": ["e"], "done": ["d"]})

    def test_ignored_click_does_not_reorder(self):
        board = BottomBoard(sample())
        self.assertEqual(board.move("a", LEFT).ids_in("todo"), ("a", "c"))

    def test_ids_match_tasks_and_reject_unknown_status(self):
        board = BottomBoard(sample()).move("e", RIGHT)
        self.assertEqual(board.ids_in("done"), ("d", "e"))
        self.assertEqual(tuple(t.id for t in board.tasks_in("done")), ("d", "e"))
        with self.assertRaises(ValueError):
            board.ids_in("blocked")

    def test_untouched_column_is_same_object(self):
        board = BottomBoard(sample())
        self.assertIs(board.move("a", RIGHT).ids_in("done"), board.ids_in("done"))
        self.assertIs(board.move("d", LEFT).ids_in("todo"), board.ids_in("todo"))

    def test_hundred_thousand_tasks(self):
        n = 100_000
        board = BottomBoard(Task(f"t{i}", "", STATUSES[i % 3]) for i in range(n))
        after = board.move("t0", RIGHT).move("t0", RIGHT)
        self.assertEqual(after.ids_in("done")[-1], "t0")
        self.assertEqual(sum(len(after.ids_in(s)) for s in STATUSES), n)
        self.assertEqual(after.ids_in("in_progress"), board.ids_in("in_progress"))


class RandomBoardTest(unittest.TestCase):
    def test_both_boards_against_brute_force(self):
        rng = random.Random(27)
        for _ in range(150):
            names = ["s%d" % i for i in range(rng.randint(1, 5))]
            tasks = [Task(f"t{i}", f"n{i}", rng.choice(names)) for i in range(rng.randint(1, 9))]
            base, bottom = Board(tasks, names), BottomBoard(tasks, names)
            # The brute force keeps (task id, column number, time of the last change).
            rows = {t.id: [names.index(t.status), i - len(tasks)] for i, t in enumerate(tasks)}
            order = [t.id for t in tasks]
            for clock in range(25):
                task_id, direction = rng.choice(order), rng.choice([LEFT, RIGHT])
                base, bottom = base.move(task_id, direction), bottom.move(task_id, direction)
                target = rows[task_id][0] + (1 if direction == RIGHT else -1)
                if 0 <= target < len(names):
                    rows[task_id] = [target, clock]
                for k, name in enumerate(names):
                    members = [i for i in order if rows[i][0] == k]
                    self.assertEqual([t.id for t in base.tasks_in(name)], members)
                    self.assertEqual([t.id for t in bottom.tasks_in(name)],
                                     sorted(members, key=lambda i: rows[i][1]))
                expected = tuple(d for d, ok in ((LEFT, rows[task_id][0] > 0),
                                                 (RIGHT, rows[task_id][0] < len(names) - 1)) if ok)
                self.assertEqual(base.controls(task_id), expected)
                self.assertEqual(bottom.controls(task_id), expected)


class VisibleRowsTest(unittest.TestCase):
    def test_example_3(self):
        self.assertEqual(visible_rows(0, 600, 60, 100_000), (0, 10))
        self.assertEqual(visible_rows(30, 600, 60, 100_000), (0, 11))
        self.assertEqual(visible_rows(60, 600, 60, 100_000), (1, 11))
        self.assertEqual(visible_rows(6000, 600, 60, 100_000, 3), (97, 113))

    def test_ends_of_the_column(self):
        self.assertEqual(visible_rows(0, 600, 60, 4), (0, 4))
        self.assertEqual(visible_rows(400, 100, 50, 10, 5), (3, 10))
        self.assertEqual(visible_rows(0, 100, 50, 10, 5), (0, 7))

    def test_scroll_outside_the_range(self):
        self.assertEqual(visible_rows(-40, 100, 50, 10), (0, 2))
        self.assertEqual(visible_rows(9999, 100, 50, 10), (8, 10))
        self.assertEqual(visible_rows(9999, 600, 60, 4), (0, 4))

    def test_nothing_to_draw(self):
        self.assertEqual(visible_rows(0, 600, 60, 0, 3), (0, 0))
        self.assertEqual(visible_rows(100, 0, 60, 10, 3), (0, 0))

    def test_bad_sizes(self):
        for args in [(0, 10, 0, 5), (0, 10, -1, 5), (0, -1, 10, 5), (0, 10, 10, -1),
                     (0, 10, 10, 5, -1), (0.5, 10, 10, 5), (0, 10, True, 5)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                visible_rows(*args)

    def test_random_against_pixel_scan(self):
        rng = random.Random(100_000)
        for _ in range(1500):
            height, total = rng.randint(1, 6), rng.randint(0, 9)
            view, extra = rng.randint(0, 25), rng.randint(0, 3)
            scroll = rng.randint(-10, 70)
            top = max(0, min(scroll, total * height - view))
            rows = sorted({p // height for p in range(top, top + view) if p < total * height})
            expected = (max(rows[0] - extra, 0), min(rows[-1] + 1 + extra, total)) if rows else (0, 0)
            self.assertEqual(visible_rows(scroll, view, height, total, extra), expected)

class AdversarialTest(unittest.TestCase):
    def test_equal_titles_and_lookalike_ids(self):
        # Titles repeat, and one id uses a non-ASCII digit that looks like 1.
        tasks = [Task("1", "same", "todo"), Task("\u0661", "same", "todo"), Task(" 1", "same", "todo")]
        for make in (Board, BottomBoard):
            board = make(tasks).move("\u0661", RIGHT)
            self.assertEqual(layout(board), {"todo": ["1", " 1"], "in_progress": ["\u0661"], "done": []})

    def test_round_trip_ends_at_the_bottom(self):
        board = BottomBoard(sample()).move("a", RIGHT).move("a", LEFT)
        self.assertEqual(board.ids_in("todo"), ("c", "a"))
        self.assertEqual(board.ids_in("in_progress"), ("b", "e"))

    def test_two_moves_from_one_old_board_are_independent(self):
        board = BottomBoard(sample())
        first, second = board.move("b", LEFT), board.move("b", RIGHT)
        self.assertEqual(first.ids_in("todo"), ("a", "c", "b"))
        self.assertEqual(second.ids_in("done"), ("d", "b"))
        self.assertEqual(second.ids_in("todo"), ("a", "c"))
        self.assertEqual(board.ids_in("in_progress"), ("b", "e"))

    def test_viewport_ends_exactly_on_a_row_edge(self):
        self.assertEqual(visible_rows(59, 61, 60, 10), (0, 2))
        self.assertEqual(visible_rows(59, 62, 60, 10), (0, 3))
        self.assertEqual(visible_rows(0, 1, 60, 1), (0, 1))


if __name__ == "__main__":
    unittest.main()
