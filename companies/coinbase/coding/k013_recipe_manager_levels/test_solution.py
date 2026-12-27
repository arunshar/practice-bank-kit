import random
import tracemalloc
import unittest

from solution import CompactRecipeSystem, RecipeError, RecipeSystem

BOTH = (RecipeSystem, CompactRecipeSystem)


class SlowModel:
    """A brute force that replays all recorded changes from the start."""

    def __init__(self, rollback_adds_version, max_versions):
        self.adds = rollback_adds_version
        self.limit = max_versions
        self.logs = []      # Version v is a full list of changes at index v - 1.
        self.current = []   # The list of changes that leads to the current state.
        self.history = []

    def state(self):
        pairs = []
        for name, size in self.current:
            pairs = [pair for pair in pairs if pair[0] != name]
            if size is not None:
                pairs.append((name, size))
        return pairs

    def change(self, action, name, size):
        known = any(name == other for other, _ in self.state())
        if known == (action == "ADD") or len(self.logs) == self.limit:
            return None
        self.current = self.current + [(name, size)]
        self.logs.append(self.current)
        self.history.append((len(self.logs), action, name))
        return len(self.logs)

    def rollback(self, version):
        if version < 1 or version > len(self.logs):
            return None
        if not self.adds:
            self.current = self.logs[version - 1]
            return version
        if len(self.logs) == self.limit:
            return None
        self.current = self.logs[version - 1]
        self.logs.append(self.current)
        self.history.append((len(self.logs), "ROLLBACK", str(version)))
        return len(self.logs)


class Base(unittest.TestCase):
    def each(self):
        for cls in BOTH:
            with self.subTest(cls=cls.__name__):
                yield cls

    def check_lines(self, system, table):
        for command, expected in table:
            line = system.execute(command)
            if expected is None:
                self.assertTrue(line.startswith("ERROR: "), (command, line))
            else:
                self.assertEqual(line, expected, command)


class ExampleTests(Base):
    COMMANDS = ['ADD "Pasta" 5', 'GET "Pasta"', 'UPDATE "Pasta" 10', 'DELETE "Pasta"',
                'SEARCH "Pas"', "LIST SORT size", 'ADDUSER "Alice"', "ROLLBACK 1"]

    def test_example_1(self):
        for cls in self.each():
            system = cls()
            self.assertEqual(system.run_commands(self.COMMANDS),
                             ["version 1", "5", "version 2", "version 3", "(none)",
                              "(none)", "user added", "version 1"])
            self.assertEqual(system.execute('GET "Pasta"'), "5")

    def test_example_1_when_a_rollback_is_a_version(self):
        for cls in self.each():
            system = cls(rollback_adds_version=True)
            self.assertEqual(system.run_commands(self.COMMANDS)[-1], "version 4")
            self.assertEqual(system.get_recipe("Pasta"), 5)
            self.assertEqual(system.version_history(),
                             [(1, "ADD", "Pasta"), (2, "UPDATE", "Pasta"),
                              (3, "DELETE", "Pasta"), (4, "ROLLBACK", "1")])

    def test_example_2(self):
        for cls in self.each():
            self.check_lines(cls(), [
                ('ADD "Tomato Soup" 4', "version 1"),
                ("ADD Pasta 7", "version 2"),
                ('ADD "Onion soup" 4', "version 3"),
                ("SEARCH SOUP", '"Onion soup", "Tomato Soup"'),
                ("LIST SORT size", '"Onion soup" 4, "Tomato Soup" 4, "Pasta" 7'),
                ("LIST SORT name", '"Onion soup" 4, "Pasta" 7, "Tomato Soup" 4'),
                ("ADD Pasta 9", None),
                ("GET pasta", None),
            ])

    def test_example_3(self):
        for cls in self.each():
            self.check_lines(cls(), [
                ("ADD Pasta 5", "version 1"), ("UPDATE Pasta 10", "version 2"),
                ("ROLLBACK 1", "version 1"), ("UPDATE Pasta 99", "version 3"),
                ("ROLLBACK 1", "version 1"), ("GET Pasta", "5"),
                ("ROLLBACK 2", "version 2"), ("GET Pasta", "10"),
                ("ROLLBACK 4", None),
            ])


class RecipeTests(Base):
    def test_missing_recipe(self):
        for cls in self.each():
            system = cls()
            for call in (lambda: system.get_recipe("x"), lambda: system.delete_recipe("x"),
                         lambda: system.update_recipe("x", 1)):
                self.assertRaises(RecipeError, call)
            self.assertEqual(system.version_history(), [])

    def test_error_is_a_value_error(self):
        self.assertTrue(issubclass(RecipeError, ValueError))

    def test_failed_add_keeps_the_old_size(self):
        for cls in self.each():
            system = cls()
            system.add_recipe("a", 1)
            self.assertRaises(RecipeError, system.add_recipe, "a", 2)
            self.assertEqual(system.get_recipe("a"), 1)
            self.assertEqual(len(system.version_history()), 1)

    def test_name_rules(self):
        for cls in self.each():
            system = cls()
            system.add_recipe("n" * 100, 1)
            for bad in ("", "n" * 101, 'a"b', None, 5):
                self.assertRaises(RecipeError, system.add_recipe, bad, 1)
                self.assertRaises(RecipeError, system.add_user, bad)
            system.add_user("u" * 100)

    def test_size_rules(self):
        for cls in self.each():
            system = cls()
            system.add_recipe("zero", 0)
            system.add_recipe("top", 10**9)
            for bad in (-1, 10**9 + 1, 1.0, "3", None, True):
                self.assertRaises(RecipeError, system.add_recipe, "x", bad)
                self.assertRaises(RecipeError, system.update_recipe, "zero", bad)
            self.assertEqual(system.list_recipes("size"), [("zero", 0), ("top", 10**9)])

    def test_same_size_update_is_a_version(self):
        for cls in self.each():
            system = cls()
            system.add_recipe("a", 1)
            self.assertEqual(system.update_recipe("a", 1), 2)

    def test_search(self):
        for cls in self.each():
            system = cls()
            for name in ("b pie", "Apple Pie", "Straße", "tart"):
                system.add_recipe(name, 1)
            self.assertEqual(system.search_recipes("PIE"), ["Apple Pie", "b pie"])
            self.assertEqual(system.search_recipes("STRASSE"), ["Straße"])
            self.assertEqual(system.search_recipes(""), ["Apple Pie", "Straße", "b pie", "tart"])
            self.assertEqual(system.search_recipes("e p"), ["Apple Pie"])
            self.assertEqual(system.search_recipes("zzz"), [])
            self.assertRaises(RecipeError, system.search_recipes, None)

    def test_sizes_sort_as_numbers(self):
        for cls in self.each():
            system = cls()
            for name, size in (("a", 10), ("b", 9), ("C", 10)):
                system.add_recipe(name, size)
            self.assertEqual(system.list_recipes("size"), [("b", 9), ("C", 10), ("a", 10)])
            self.assertEqual(system.list_recipes("name"), [("C", 10), ("a", 10), ("b", 9)])
            self.assertRaises(RecipeError, system.list_recipes, "color")


class VersionTests(Base):
    def test_bad_version_ids(self):
        for cls in self.each():
            system = cls()
            self.assertRaises(RecipeError, system.rollback, 1)
            system.add_recipe("a", 1)
            system.add_recipe("b", 2)
            for bad in (0, -1, -2, 3, True, 1.0, "1", None):
                self.assertRaises(RecipeError, system.rollback, bad)
            self.assertEqual(system.list_recipes("name"), [("a", 1), ("b", 2)])

    def test_a_stored_version_never_changes(self):
        for adds in (False, True):
            for cls in self.each():
                system = cls(rollback_adds_version=adds)
                system.add_recipe("a", 1)
                system.rollback(1)
                system.update_recipe("a", 50)
                system.add_recipe("b", 2)
                system.delete_recipe("a")
                system.rollback(1)
                self.assertEqual(system.list_recipes("name"), [("a", 1)])

    def test_later_versions_stay_after_a_rollback(self):
        for cls in self.each():
            system = cls()
            system.add_recipe("a", 1)     # 1
            system.add_recipe("b", 2)     # 2
            system.rollback(1)
            self.assertEqual(system.add_recipe("c", 3), 3)
            system.rollback(2)
            self.assertEqual(system.list_recipes("name"), [("a", 1), ("b", 2)])
            system.rollback(3)
            self.assertEqual(system.list_recipes("name"), [("a", 1), ("c", 3)])
            self.assertEqual(system.rollback(3), 3)
            self.assertEqual(system.list_recipes("name"), [("a", 1), ("c", 3)])

    def test_rollback_far_forward(self):
        for cls in self.each():
            system = cls()
            system.add_recipe("a", 1)
            for size in (2, 3, 4):
                system.update_recipe("a", size)
            system.rollback(1)
            self.assertEqual(system.get_recipe("a"), 1)
            system.rollback(4)
            self.assertEqual(system.get_recipe("a"), 4)
            system.rollback(2)
            self.assertEqual(system.get_recipe("a"), 2)

    def test_users_stay_and_make_no_version(self):
        for cls in self.each():
            system = cls()
            system.add_recipe("a", 1)
            system.add_user("bo")
            system.add_user("Ana")
            system.add_user("ana")
            self.assertRaises(RecipeError, system.add_user, "bo")
            system.rollback(1)
            self.assertEqual(system.list_users(), ["Ana", "ana", "bo"])
            self.assertEqual(system.version_history(), [(1, "ADD", "a")])

    def test_default_limit_is_1000(self):
        for cls in self.each():
            system = cls()
            system.add_recipe("a", 0)
            for size in range(1, 1000):
                system.update_recipe("a", size)
            self.assertRaises(RecipeError, system.update_recipe, "a", 7)
            self.assertRaises(RecipeError, system.add_recipe, "b", 7)
            self.assertRaises(RecipeError, system.delete_recipe, "a")
            self.assertEqual(system.list_recipes("name"), [("a", 999)])
            self.assertEqual(system.rollback(1), 1)
            self.assertEqual(system.get_recipe("a"), 0)
            system.add_user("bo")

    def test_rollback_that_needs_a_version_in_a_full_history(self):
        for cls in self.each():
            system = cls(rollback_adds_version=True, max_versions=3)
            system.add_recipe("a", 1)
            system.update_recipe("a", 2)
            self.assertEqual(system.rollback(1), 3)
            self.assertRaises(RecipeError, system.rollback, 2)
            self.assertEqual(system.get_recipe("a"), 1)
            self.assertEqual(len(system.version_history()), 3)

    def test_bad_limits(self):
        for cls in self.each():
            for bad in (0, -1, 2.0, True):
                self.assertRaises(RecipeError, cls, False, bad)

    def test_limit_of_one_version(self):
        for adds in (False, True):
            for cls in self.each():
                system = cls(adds, 1)
                self.assertEqual(system.add_recipe("a", 1), 1)
                self.assertRaises(RecipeError, system.delete_recipe, "a")
                if adds:
                    self.assertRaises(RecipeError, system.rollback, 1)
                else:
                    self.assertEqual(system.rollback(1), 1)
                self.assertEqual(system.list_recipes("name"), [("a", 1)])

    def test_rollback_across_deep_branches(self):
        for cls in self.each():
            system = cls(max_versions=5000)
            system.add_recipe("a", 0)                      # 1
            for size in range(1, 2000):
                system.update_recipe("a", size)            # 2 to 2000
            system.rollback(1)
            system.delete_recipe("a")                      # 2001
            for size in range(2000):
                system.add_recipe(f"b{size}", size)        # 2002 to 4001
            system.rollback(2000)
            self.assertEqual(system.list_recipes("name"), [("a", 1999)])
            system.rollback(4001)
            self.assertEqual(len(system.list_recipes("size")), 2000)
            system.rollback(2001)
            self.assertEqual(system.list_recipes("size"), [])

    def test_returned_lists_are_copies(self):
        for cls in self.each():
            system = cls()
            system.add_recipe("a", 1)
            system.version_history().clear()
            system.list_recipes("name").clear()
            self.assertEqual(system.version_history(), [(1, "ADD", "a")])
            self.assertEqual(system.list_recipes("name"), [("a", 1)])


class CommandTests(Base):
    def test_bad_commands(self):
        bad = ["", "   ", "ADD", "ADD a", "ADD a 1 2", "add a 1", "GET", "LIST size",
               "LIST SORT", "LIST SORT SIZE", "LIST SORT color", "ADDUSER", "ROLLBACK",
               'ADD "a 1', 'ADD a 1 "', 'ADD a" 1', 'ADD "a"1', 'ADD "" 1', "ADD a -1", "ADD a +1",
               "ADD a 1.5", "ADD a \u00b2", "ADD a \u0663", "ADD a " + "9" * 5000,
               "ADD a 1000000001", "ROLLBACK -1", "ROLLBACK 0", "ROLLBACK x", "FOO a"]
        for cls in self.each():
            system = cls()
            self.check_lines(system, [(command, None) for command in bad])
            self.assertEqual(system.version_history(), [])
            self.assertEqual(system.list_users(), [])

    def test_loose_spacing_and_leading_zeros(self):
        for cls in self.each():
            system = cls()
            self.check_lines(system, [
                ('  ADD   "two  spaces"\t007 ', "version 1"),
                ('GET "two  spaces"', "7"),
                ("ADD Grandma's 000", "version 2"),
                ("ADD x " + "0" * 5000 + "3", "version 3"),
                ("GET x", "3"),
                ("ROLLBACK 01", "version 1"),
                ('SEARCH ""', '"two  spaces"'),
            ])

    def test_other_white_space_and_commands_that_are_not_text(self):
        for cls in self.each():
            system = cls()
            self.check_lines(system, [
                ("ADD a\u00a0b 5", None),
                ('ADD "a\u00a0b" 5', "version 1"),
                (None, None),
                (7, None),
                ("LIST SORT name", '"a\u00a0b" 5'),
            ])

    def test_an_error_does_not_stop_the_run(self):
        for cls in self.each():
            lines = cls().run_commands(["GET a", "ADD a 1", "GET a"])
            self.assertTrue(lines[0].startswith("ERROR: "))
            self.assertEqual(lines[1:], ["version 1", "1"])
            self.assertEqual(cls().run_commands([]), [])


class LargeTests(Base):
    def test_memory_of_one_version_in_the_compact_system(self):
        system = CompactRecipeSystem(max_versions=10_000)
        for i in range(3000):
            system.add_recipe(f"r{i}", i)
        tracemalloc.start()
        for i in range(300):
            system.update_recipe("r0", i)
        used, _ = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        self.assertLess(used, 1_000_000)  # 300 full copies need tens of megabytes.
        system.rollback(1)
        self.assertEqual(system.list_recipes("name"), [("r0", 0)])

    def test_random_against_brute_force(self):
        rng = random.Random(13)
        names = ["Pie", "pie", "Apple Pie", "soup", "Soup pot"]
        for _ in range(150):
            adds, limit = rng.random() < 0.5, rng.choice([5, 20, 60])
            model = SlowModel(adds, limit)
            systems = [cls(adds, limit) for cls in BOTH]
            for _ in range(50):
                kind = rng.choice(["ADD", "ADD", "UPDATE", "DELETE", "ROLLBACK", "ROLLBACK"])
                name, size = rng.choice(names), rng.randrange(4)
                if kind == "ROLLBACK":
                    version = rng.randint(-1, len(model.logs) + 1)
                    want = model.rollback(version)
                    command = f"ROLLBACK {version}"
                elif kind == "DELETE":
                    want, command = model.change(kind, name, None), f'DELETE "{name}"'
                else:
                    want, command = model.change(kind, name, size), f'{kind} "{name}" {size}'
                pairs = model.state()
                word = rng.choice(["PIE", "s", "p", " "])
                for system in systems:
                    line = system.execute(command)
                    if want is None:
                        self.assertTrue(line.startswith("ERROR: "), command)
                    else:
                        self.assertEqual(line, f"version {want}")
                    self.assertEqual(system.list_recipes("name"), sorted(pairs))
                    self.assertEqual(system.list_recipes("size"),
                                     sorted(pairs, key=lambda pair: (pair[1], pair[0])))
                    self.assertEqual(system.search_recipes(word),
                                     sorted(n for n, _ in pairs if word.lower() in n.lower()))
                    self.assertEqual(system.version_history(), model.history)


if __name__ == "__main__":
    unittest.main()
