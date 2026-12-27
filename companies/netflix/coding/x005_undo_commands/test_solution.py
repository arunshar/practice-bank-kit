import random
import time
import unittest

from solution import (
    BoundedCommandSystem,
    CommandExecutor,
    CommandSystem,
    RedoCommandSystem,
    ReversibleCommand,
)


class BruteForce:
    """Scan the whole history, newest first. Covers the base problem and the variants."""

    def __init__(self, max_history=None):
        self.max_history = max_history
        self.rows = []  # [command, set of tags, is active]
        self.redo_rows = []

    def execute(self, command, tags):
        self.rows.append([command, set(tags), True])
        self.redo_rows = []
        active = [row for row in self.rows if row[2]]
        if self.max_history is not None and len(active) > self.max_history:
            self.rows.remove(active[0])

    def _undo_where(self, matches):
        for row in reversed(self.rows):
            if row[2] and matches(row[1]):
                row[2] = False
                self.redo_rows.append(row)
                return row[0]
        return None

    def undo(self, tag=None):
        return self._undo_where(lambda tags: tag is None or tag in tags)

    def undo_any(self, wanted):
        return self._undo_where(lambda tags: bool(tags & set(wanted)))

    def redo(self):
        if not self.redo_rows:
            return None
        row = self.redo_rows.pop()
        row[2] = True
        return row[0]


class SharedRules:
    """Rules of the base problem. The classes below run them on three systems."""

    system_class = None

    def test_source_example_1(self):
        system = self.system_class()
        system.execute("A", ["x"])
        system.execute("B", ["y"])
        system.execute("C", ["x", "y"])
        self.assertEqual(system.undo(), "C")
        self.assertEqual(system.undo("x"), "A")
        self.assertEqual(system.undo("y"), "B")

    def test_source_example_2(self):
        system = self.system_class()
        system.execute("c1", ["a"])
        system.execute("c2", ["b", "a"])
        system.execute("c3", [])
        self.assertEqual(system.undo(), "c3")
        self.assertEqual(system.undo("a"), "c2")
        self.assertEqual(system.undo("a"), "c1")
        self.assertIsNone(system.undo())

    def test_example_3_middle_of_history(self):
        system = self.system_class()
        system.execute("A", ["x"])
        system.execute("B", ["x", "y"])
        system.execute("C", ["z"])
        self.assertEqual(system.undo("y"), "B")
        self.assertIsNone(system.undo("y"))
        self.assertEqual(system.undo("x"), "A")
        self.assertEqual(system.undo(), "C")
        self.assertIsNone(system.undo())

    def test_empty_system_and_unknown_tag(self):
        system = self.system_class()
        self.assertIsNone(system.undo())
        self.assertIsNone(system.undo("x"))
        system.execute("A", ["x"])
        self.assertIsNone(system.undo("other"))
        self.assertEqual(system.undo(), "A")

    def test_command_without_tags_is_reached_only_without_a_tag(self):
        system = self.system_class()
        system.execute("A", [])
        self.assertIsNone(system.undo("A"))
        self.assertEqual(system.undo(), "A")

    def test_repeated_tag_counts_once(self):
        system = self.system_class()
        system.execute("A", ["x"])
        system.execute("B", ["x", "x"])
        self.assertEqual(system.undo("x"), "B")
        self.assertEqual(system.undo("x"), "A")
        self.assertIsNone(system.undo("x"))

    def test_same_text_twice_is_two_commands(self):
        system = self.system_class()
        system.execute("A", ["x"])
        system.execute("A", ["y"])
        self.assertEqual(system.undo("x"), "A")
        self.assertIsNone(system.undo("x"))
        self.assertEqual(system.undo("y"), "A")
        self.assertIsNone(system.undo())

    def test_empty_strings_are_ordinary_values(self):
        system = self.system_class()
        system.execute("", [""])
        system.execute("B", ["x"])
        self.assertEqual(system.undo(""), "")
        self.assertEqual(system.undo(), "B")

    def test_tags_are_case_sensitive(self):
        system = self.system_class()
        system.execute("A", ["X"])
        self.assertIsNone(system.undo("x"))
        self.assertEqual(system.undo("X"), "A")

    def test_execute_after_undo(self):
        system = self.system_class()
        system.execute("A", ["x"])
        system.execute("B", ["x"])
        self.assertEqual(system.undo(), "B")
        system.execute("C", ["x"])
        self.assertEqual(system.undo("x"), "C")
        self.assertEqual(system.undo("x"), "A")

    def test_later_change_to_the_tag_list_has_no_effect(self):
        system = self.system_class()
        tags = ["x"]
        system.execute("A", tags)
        tags[0] = "y"
        self.assertIsNone(system.undo("y"))
        self.assertEqual(system.undo("x"), "A")

    def test_bad_input_raises_and_changes_nothing(self):
        system = self.system_class()
        system.execute("A", ["x"])
        for command, tags in ((7, ["x"]), (None, []), ("B", "xy"), ("B", ["x", 3]), ("B", None)):
            with self.assertRaises(ValueError):
                system.execute(command, tags)
        with self.assertRaises(ValueError):
            system.undo(3)
        self.assertEqual(system.undo("x"), "A")
        self.assertIsNone(system.undo())

    def test_random_against_brute_force(self):
        rng = random.Random(5)
        for _ in range(150):
            system, brute = self.system_class(), BruteForce()
            for step in range(rng.randint(1, 60)):
                if rng.random() < 0.55:
                    tags = [rng.choice("abcd") for _ in range(rng.randint(0, 4))]
                    system.execute(f"c{step}", tags)
                    brute.execute(f"c{step}", tags)
                else:
                    tag = rng.choice([None, "a", "b", "c", "d", "e"])
                    self.assertEqual(system.undo(tag), brute.undo(tag))

    def test_one_hundred_thousand_calls(self):
        # The "old" commands lie under a long run of commands with other tags.
        system = self.system_class()
        start = time.perf_counter()
        for i in range(25_000):
            system.execute(f"old{i}", ["old", "all"])
        for i in range(25_000):
            system.execute(f"new{i}", ["new", "all"])
        for i in reversed(range(25_000)):
            self.assertEqual(system.undo("old"), f"old{i}")
        for i in reversed(range(25_000)):
            self.assertEqual(system.undo("all"), f"new{i}")
        self.assertIsNone(system.undo())
        self.assertLess(time.perf_counter() - start, 3.0)


class BaseRules(SharedRules, unittest.TestCase):
    system_class = CommandSystem


class BoundedRules(SharedRules, unittest.TestCase):
    system_class = BoundedCommandSystem  # without a limit


class RedoRules(SharedRules, unittest.TestCase):
    system_class = RedoCommandSystem


class RaiseWhenEmpty(unittest.TestCase):
    def test_raises_only_when_nothing_matches(self):
        system = CommandSystem(raise_when_empty=True)
        with self.assertRaises(ValueError):
            system.undo()
        system.execute("A", ["x"])
        with self.assertRaises(ValueError):
            system.undo("y")
        with self.assertRaises(ValueError):
            system.undo_any(["y", "z"])
        self.assertEqual(system.undo("x"), "A")
        with self.assertRaises(ValueError):
            system.undo("x")


class UndoAny(unittest.TestCase):
    def test_example(self):
        system = CommandSystem()
        system.execute("A", ["x"])
        system.execute("B", ["y"])
        system.execute("C", ["z"])
        self.assertEqual(system.undo_any(["x", "y"]), "B")
        self.assertEqual(system.undo_any(["x", "y"]), "A")
        self.assertIsNone(system.undo_any(["x", "y"]))
        self.assertEqual(system.undo(), "C")

    def test_no_tags_match_nothing(self):
        system = CommandSystem()
        system.execute("A", [])
        self.assertIsNone(system.undo_any([]))
        with self.assertRaises(ValueError):
            system.undo_any("ab")
        self.assertEqual(system.undo(), "A")

    def test_random_mix(self):
        rng = random.Random(55)
        for _ in range(200):
            system, brute = CommandSystem(), BruteForce()
            for step in range(40):
                roll = rng.random()
                tags = rng.sample("abcde", rng.randint(0, 3))
                if roll < 0.5:
                    system.execute(f"c{step}", tags)
                    brute.execute(f"c{step}", tags)
                elif roll < 0.75:
                    self.assertEqual(system.undo_any(tags), brute.undo_any(tags))
                else:
                    tag = rng.choice([None, "a", "b"])
                    self.assertEqual(system.undo(tag), brute.undo(tag))


class Bounded(unittest.TestCase):
    def test_example(self):
        system = BoundedCommandSystem(max_history=2)
        system.execute("A", ["x"])
        system.execute("B", ["y"])
        system.execute("C", ["x"])
        self.assertEqual(system.undo("x"), "C")
        self.assertIsNone(system.undo("x"))
        self.assertEqual(system.undo(), "B")

    def test_undone_command_frees_its_place(self):
        system = BoundedCommandSystem(max_history=2)
        system.execute("A", ["x"])
        system.execute("B", ["y"])
        self.assertEqual(system.undo("y"), "B")
        system.execute("C", ["z"])
        self.assertEqual(system.undo("x"), "A")

    def test_limit_of_one_and_bad_limits(self):
        system = BoundedCommandSystem(max_history=1)
        system.execute("A", [])
        system.execute("B", [])
        self.assertEqual(system.undo(), "B")
        self.assertIsNone(system.undo())
        for bad in (0, -1, 1.5, True, "2"):
            with self.assertRaises(ValueError):
                BoundedCommandSystem(max_history=bad)

    def test_random_against_brute_force(self):
        rng = random.Random(505)
        for _ in range(300):
            limit = rng.randint(1, 6)
            system, brute = BoundedCommandSystem(limit), BruteForce(limit)
            for step in range(50):
                if rng.random() < 0.65:
                    tags = rng.sample("abc", rng.randint(0, 3))
                    system.execute(f"c{step}", tags)
                    brute.execute(f"c{step}", tags)
                else:
                    tag = rng.choice([None, "a", "b", "c"])
                    self.assertEqual(system.undo(tag), brute.undo(tag))


class Redo(unittest.TestCase):
    def test_example(self):
        system = RedoCommandSystem()
        system.execute("A", ["x"])
        system.execute("B", ["y"])
        self.assertEqual(system.undo("x"), "A")
        self.assertEqual(system.redo(), "A")
        self.assertEqual(system.undo(), "B")
        self.assertEqual(system.undo(), "A")

    def test_new_command_clears_redo(self):
        system = RedoCommandSystem()
        self.assertIsNone(system.redo())
        system.execute("A", [])
        system.undo()
        system.execute("B", [])
        self.assertIsNone(system.redo())
        self.assertEqual(system.undo(), "B")
        self.assertIsNone(system.undo())

    def test_failed_undo_adds_nothing_to_redo(self):
        system = RedoCommandSystem()
        system.execute("A", ["x"])
        self.assertIsNone(system.undo("y"))
        self.assertIsNone(system.redo())

    def test_random_against_brute_force(self):
        rng = random.Random(5005)
        for _ in range(400):
            system, brute = RedoCommandSystem(), BruteForce()
            for step in range(60):
                roll = rng.random()
                if step < 8 or roll < 0.12:
                    tags = rng.sample("abc", rng.randint(0, 3))
                    system.execute(f"c{step}", tags)
                    brute.execute(f"c{step}", tags)
                elif roll < 0.6:
                    tag = rng.choice([None, "a", "b", "c"])
                    self.assertEqual(system.undo(tag), brute.undo(tag))
                else:
                    self.assertEqual(system.redo(), brute.redo())


class Executor(unittest.TestCase):
    @staticmethod
    def add(state, name, key, amount):
        def change(delta):
            state[key] = state.get(key, 0) + delta

        return ReversibleCommand(name, lambda: change(amount), lambda: change(-amount))

    def test_example(self):
        state = {}
        executor = CommandExecutor()
        executor.execute(self.add(state, "raise budget", "budget", 10), ["money"])
        executor.execute(self.add(state, "raise bid", "bid", 2), ["money", "auction"])
        executor.execute(self.add(state, "more ads", "ads", 1), [])
        self.assertEqual(state, {"budget": 10, "bid": 2, "ads": 1})
        self.assertEqual(executor.undo("money"), "raise bid")
        self.assertEqual(state, {"budget": 10, "bid": 0, "ads": 1})
        self.assertIsNone(executor.undo("auction"))
        self.assertEqual(executor.undo(), "more ads")
        self.assertEqual(executor.undo(), "raise budget")
        self.assertEqual(state, {"budget": 0, "bid": 0, "ads": 0})
        self.assertIsNone(executor.undo())

    def test_failed_apply_is_not_recorded(self):
        def fail():
            raise RuntimeError("no")

        executor = CommandExecutor()
        with self.assertRaises(RuntimeError):
            executor.execute(ReversibleCommand("bad", fail, fail), ["x"])
        self.assertIsNone(executor.undo())
        self.assertIsNone(executor.undo("x"))

    def test_failed_revert_keeps_the_command_active(self):
        attempts = []

        def revert():
            attempts.append(1)
            if len(attempts) == 1:
                raise RuntimeError("try again")

        executor = CommandExecutor()
        executor.execute(ReversibleCommand("A", lambda: None, revert), ["x"])
        with self.assertRaises(RuntimeError):
            executor.undo("x")
        self.assertEqual(executor.undo("x"), "A")
        self.assertIsNone(executor.undo())
        self.assertEqual(len(attempts), 2)

    def test_bad_tags_do_not_run_the_command(self):
        state = {}
        executor = CommandExecutor()
        with self.assertRaises(ValueError):
            executor.execute(self.add(state, "A", "k", 1), "xy")
        self.assertEqual(state, {})


class Adversarial(unittest.TestCase):
    def test_long_run_of_undone_ids_in_every_other_stack(self):
        for system in (CommandSystem(), BoundedCommandSystem(), RedoCommandSystem()):
            system.execute("first", ["x", "y"])
            for i in range(3_000):
                system.execute(f"c{i}", ["x", "y"])
            for i in reversed(range(3_000)):
                self.assertEqual(system.undo("x"), f"c{i}")
            self.assertEqual(system.undo("y"), "first")
            self.assertIsNone(system.undo())

    def test_redo_after_the_id_left_its_stack(self):
        system = RedoCommandSystem()
        system.execute("A", ["x"])
        system.execute("B", ["x"])
        self.assertEqual(system.undo("x"), "B")
        self.assertEqual(system.undo("x"), "A")  # This drops B from the front.
        self.assertIsNone(system.undo("x"))
        self.assertEqual(system.redo(), "A")
        self.assertEqual(system.redo(), "B")
        self.assertIsNone(system.redo())
        self.assertEqual([system.undo("x"), system.undo("x")], ["B", "A"])

    def test_undo_any_keeps_the_losing_commands(self):
        system = CommandSystem()
        system.execute("A", ["x"])
        system.execute("B", ["y", "x"])
        system.execute("C", ["y"])
        self.assertEqual(system.undo_any(["x", "y", "x"]), "C")
        self.assertEqual(system.undo("x"), "B")
        self.assertEqual(system.undo_any(["y", "x"]), "A")

    def test_command_that_records_another_command(self):
        executor = CommandExecutor()
        inner = ReversibleCommand("inner", lambda: None, lambda: None)
        outer = ReversibleCommand("outer", lambda: executor.execute(inner, ["t"]), lambda: None)
        executor.execute(outer, ["t"])
        self.assertEqual([executor.undo("t"), executor.undo()], ["outer", "inner"])


if __name__ == "__main__":
    unittest.main()
