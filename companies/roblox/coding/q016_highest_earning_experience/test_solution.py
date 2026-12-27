import random
import unittest

from solution import (
    ProfitBoard,
    ProfitTracker,
    SteadyProfitTracker,
    WindowedProfitTracker,
    run_operations,
)

SAME_CONTRACT = (ProfitTracker, ProfitBoard, SteadyProfitTracker)


def ranked(totals):
    """Brute force: every name, best first."""
    return sorted(totals, key=lambda name: (-totals[name], name))


def best(totals):
    order = ranked(totals)
    return order[0] if order else None


class Examples(unittest.TestCase):
    def test_example_1_leader_changes(self):
        ops = [["update", "Obby", 50], ["update", "Tycoon", 70], ["top"],
               ["update", "Obby", 30], ["top"], ["update", "Obby", -40], ["top"]]
        self.assertEqual(run_operations(ops), ["Tycoon", "Obby", "Tycoon"])

    def test_example_2_empty_and_negative(self):
        ops = [["top"], ["update", "Maze", -5], ["top"], ["update", "Race", -2], ["top"]]
        self.assertEqual(run_operations(ops), [None, "Maze", "Race"])

    def test_example_3_ties(self):
        ops = [["update", "Pets", 10], ["update", "Pet", 10], ["top"],
               ["update", "Zoo", 0], ["update", "Pet", -10], ["update", "Pets", -10], ["top"]]
        self.assertEqual(run_operations(ops), ["Pet", "Pet"])

    def test_example_4_top_k(self):
        board = ProfitBoard()
        for name, delta in [("a", 5), ("b", 9), ("c", 5), ("d", 1)]:
            board.update(name, delta)
        self.assertEqual(board.top_k(3), ["b", "a", "c"])
        board.remove("b")
        self.assertEqual(board.top_k(10), ["a", "c", "d"])

    def test_example_5_window(self):
        tracker = WindowedProfitTracker(10)
        tracker.update(0, "a", 100)
        tracker.update(4, "b", 30)
        self.assertEqual(tracker.top(9), "a")
        self.assertEqual(tracker.top(10), "b")
        self.assertIsNone(tracker.top(14))


class SharedContract(unittest.TestCase):
    def test_empty(self):
        for cls in SAME_CONTRACT:
            with self.subTest(cls=cls.__name__):
                self.assertIsNone(cls().top())

    def test_zero_delta_registers_a_new_name(self):
        for cls in SAME_CONTRACT:
            with self.subTest(cls=cls.__name__):
                tracker = cls()
                tracker.update("loss", -1)
                tracker.update("new", 0)
                self.assertEqual(tracker.top(), "new")
                tracker.update("new", 0)
                self.assertEqual(tracker.top(), "new")

    def test_query_does_not_change_state(self):
        for cls in SAME_CONTRACT:
            with self.subTest(cls=cls.__name__):
                tracker = cls()
                tracker.update("a", 2)
                tracker.update("b", 1)
                self.assertEqual([tracker.top() for _ in range(3)], ["a"] * 3)

    def test_total_returns_to_an_old_value(self):
        for cls in SAME_CONTRACT:
            with self.subTest(cls=cls.__name__):
                tracker = cls()
                tracker.update("b", 6)
                tracker.update("a", 5)
                for delta, expected in [(4, "a"), (-4, "b"), (4, "a"), (-9, "b")]:
                    tracker.update("a", delta)
                    self.assertEqual(tracker.top(), expected)

    def test_tie_uses_code_point_order(self):
        for cls in SAME_CONTRACT:
            with self.subTest(cls=cls.__name__):
                tracker = cls()
                for name in ("b", "a", "Z", "aa"):
                    tracker.update(name, 3)
                self.assertEqual(tracker.top(), "Z")

    def test_bad_input_raises_and_changes_nothing(self):
        for cls in SAME_CONTRACT:
            with self.subTest(cls=cls.__name__):
                tracker = cls()
                for name, delta in [("", 1), (None, 1), (7, 1), ("x", 1.5), ("x", True),
                                    ("x", "3"), ("x", None)]:
                    with self.assertRaises(ValueError):
                        tracker.update(name, delta)
                self.assertIsNone(tracker.top())

    def test_large_totals_stay_exact(self):
        for cls in SAME_CONTRACT:
            with self.subTest(cls=cls.__name__):
                tracker = cls()
                tracker.update("a", 10**18)
                tracker.update("b", 10**18 + 1)
                self.assertEqual(tracker.top(), "b")

    def test_random_against_scan(self):
        rng = random.Random(16)
        for cls in SAME_CONTRACT:
            for _ in range(150):
                tracker, totals = cls(), {}
                names = ["n%d" % i for i in range(rng.randint(1, 8))]
                for _ in range(80):
                    if rng.random() < 0.6:
                        name, delta = rng.choice(names), rng.randint(-3, 3)
                        tracker.update(name, delta)
                        totals[name] = totals.get(name, 0) + delta
                    else:
                        self.assertEqual(tracker.top(), best(totals), cls.__name__)
                self.assertEqual(tracker.top(), best(totals), cls.__name__)

    def test_leader_keeps_falling_on_large_input(self):
        # Each round sinks the leader, so the answers list the names from best to worst.
        n = 15000
        values = list(range(n))
        random.Random(5).shuffle(values)
        for cls in SAME_CONTRACT:
            with self.subTest(cls=cls.__name__):
                tracker = cls()
                for value in values:
                    tracker.update("e%d" % value, value)
                seen = []
                for _ in range(n):
                    name = tracker.top()
                    seen.append(name)
                    tracker.update(name, -n)
                self.assertEqual(seen, ["e%d" % v for v in range(n - 1, -1, -1)])


class RunOperations(unittest.TestCase):
    def test_no_operations(self):
        self.assertEqual(run_operations([]), [])

    def test_bad_shapes(self):
        for op in (["update", "a"], ["update", "a", 1, 2], ["top", 1], ["pop"], [], "top", None):
            with self.subTest(op=op), self.assertRaises(ValueError):
                run_operations([op])


class Board(unittest.TestCase):
    def test_total_and_remove(self):
        board = ProfitBoard()
        board.update("a", 5)
        board.update("a", -7)
        self.assertEqual(board.total("a"), -2)
        board.remove("a")
        self.assertIsNone(board.top())
        self.assertEqual(board.top_k(2), [])
        self.assertEqual(board.record_count(), 0)
        board.update("a", 1)
        self.assertEqual(board.total("a"), 1)

    def test_unknown_names(self):
        board = ProfitBoard()
        for name in ("ghost", "", None):
            with self.assertRaises(ValueError):
                board.total(name)
            with self.assertRaises(ValueError):
                board.remove(name)

    def test_bad_k(self):
        board = ProfitBoard()
        board.update("a", 1)
        for k in (0, -1, 1.0, True, None):
            with self.subTest(k=k), self.assertRaises(ValueError):
                board.top_k(k)

    def test_top_k_has_no_duplicates(self):
        board = ProfitBoard()
        for name, delta in [("a", 5), ("b", 1), ("c", 0), ("a", 1), ("a", -1)]:
            board.update(name, delta)
        self.assertEqual(board.top_k(2), ["a", "b"])
        self.assertEqual(board.top_k(3), ["a", "b", "c"])

    def test_records_stay_bounded_without_queries(self):
        board = ProfitBoard()
        board.update("a", 1)
        board.update("b", 1)
        for _ in range(1000):
            board.update("a", 1)
            self.assertLessEqual(board.record_count(), 4)
        self.assertEqual(board.top(), "a")

    def test_random_against_scan(self):
        rng = random.Random(61)
        for _ in range(200):
            board, totals = ProfitBoard(), {}
            for _ in range(100):
                name, roll = rng.choice("abcdefg"), rng.random()
                if roll < 0.55:
                    delta = rng.randint(-3, 3)
                    board.update(name, delta)
                    totals[name] = totals.get(name, 0) + delta
                elif roll < 0.75 and name in totals:
                    board.remove(name)
                    del totals[name]
                else:
                    k = rng.randint(1, 9)
                    self.assertEqual(board.top_k(k), ranked(totals)[:k])
                self.assertLessEqual(board.record_count(), 2 * len(totals))


class Window(unittest.TestCase):
    def test_expired_loss_raises_a_total(self):
        tracker = WindowedProfitTracker(5)
        tracker.update(0, "a", -10)
        tracker.update(1, "a", 3)
        tracker.update(1, "b", 2)
        self.assertEqual(tracker.top(4), "b")
        self.assertEqual(tracker.top(5), "a")

    def test_expired_name_does_not_stay_at_zero(self):
        tracker = WindowedProfitTracker(5)
        tracker.update(0, "a", 10)
        tracker.update(3, "b", -4)
        self.assertEqual(tracker.top(5), "b")

    def test_window_of_one_and_equal_times(self):
        tracker = WindowedProfitTracker(1)
        tracker.update(7, "a", 1)
        tracker.update(7, "b", 2)
        self.assertEqual(tracker.top(7), "b")
        self.assertIsNone(tracker.top(8))

    def test_bad_input(self):
        for window in (0, -1, 2.5, True, None):
            with self.subTest(window=window), self.assertRaises(ValueError):
                WindowedProfitTracker(window)
        tracker = WindowedProfitTracker(5)
        tracker.update(10, "a", 1)
        with self.assertRaises(ValueError):
            tracker.top(9)
        with self.assertRaises(ValueError):
            tracker.update(9, "b", 5)
        for time, name, delta in [(20, "", 1), (20, "b", 1.5), (20.0, "b", 1), (True, "b", 1)]:
            with self.assertRaises(ValueError):
                tracker.update(time, name, delta)
        self.assertEqual(tracker.top(14), "a")  # the failed calls did not move the clock

    def test_random_against_scan(self):
        rng = random.Random(116)
        for _ in range(200):
            window = rng.randint(1, 8)
            tracker, events, now = WindowedProfitTracker(window), [], rng.randint(-5, 5)
            for _ in range(60):
                now += rng.choice((0, 0, 1, 1, 3))
                if rng.random() < 0.6:
                    name, delta = rng.choice("abcd"), rng.randint(-3, 3)
                    tracker.update(now, name, delta)
                    events.append((now, name, delta))
                else:
                    totals = {}
                    for time, name, delta in events:
                        if now - time < window:
                            totals[name] = totals.get(name, 0) + delta
                    self.assertEqual(tracker.top(now), best(totals))


class Adversarial(unittest.TestCase):
    def test_removed_name_returns_with_its_old_total(self):
        # The records of the first life match the new total and must not count twice.
        board = ProfitBoard()
        for name, delta in [("a", 5), ("b", 4), ("c", 3), ("d", 2)]:
            board.update(name, delta)
        board.remove("a")
        self.assertEqual(board.top_k(1), ["b"])
        board.update("a", 5)
        board.remove("a")
        board.update("a", 5)
        self.assertEqual(board.top_k(4), ["a", "b", "c", "d"])
        self.assertEqual(board.top_k(4), ["a", "b", "c", "d"])

    def test_names_are_compared_as_plain_strings(self):
        # An Arabic-Indic digit, a space and a two-digit label get no special treatment.
        for cls in SAME_CONTRACT:
            with self.subTest(cls=cls.__name__):
                tracker = cls()
                for name in ("\u0663", "3", "10", "-1"):
                    tracker.update(name, 0)
                self.assertEqual(tracker.top(), "-1")
                tracker.update("-1", -1)
                self.assertEqual(tracker.top(), "10")
                tracker.update("10", -1)
                self.assertEqual(tracker.top(), "3")
                tracker.update(" ", 0)
                self.assertEqual(tracker.top(), " ")

    def test_window_keeps_a_name_whose_live_updates_cancel(self):
        tracker = WindowedProfitTracker(5)
        tracker.update(0, "a", 4)
        tracker.update(1, "a", -4)
        tracker.update(1, "b", -1)
        self.assertEqual(tracker.top(4), "a")
        self.assertEqual(tracker.top(5), "b")
        self.assertIsNone(tracker.top(6))


if __name__ == "__main__":
    unittest.main()
