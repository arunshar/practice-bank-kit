"""Tests for h027. They import only from the module `solution`."""
import random
import unittest

from solution import ObjectManager


class NaiveManager:
    """Brute force: one flat list of rows, searched in full by every call."""

    FOREVER = 10 ** 9

    def __init__(self):
        self.rows = []   # (object_id, field, value, range of valid times)

    def set_value(self, object_id, field, value, start_time=None, duration=None):
        first = 0 if start_time is None else start_time
        last = self.FOREVER if duration is None else first + duration
        self.delete_value(object_id, field)
        self.rows.append((object_id, field, value, range(first, last)))

    def _drop(self, keep):
        before = len(self.rows)
        self.rows = [row for row in self.rows if keep(row)]
        return before - len(self.rows)

    def delete_value(self, object_id, field):
        return self._drop(lambda row: row[:2] != (object_id, field)) > 0

    def delete_object(self, object_id):
        return self._drop(lambda row: row[0] != object_id) > 0

    def get_value(self, object_id, field, timestamp=None):
        for o, f, value, times in self.rows:
            if (o, f) == (object_id, field) and (timestamp is None or timestamp in times):
                return value
        return None

    def scan_by_prefix(self, object_id, prefix, timestamp=None):
        return sorted((f, v) for o, f, v, times in self.rows
                      if o == object_id and f[:len(prefix)] == prefix
                      and (timestamp is None or timestamp in times))

    def remove_expired(self, timestamp):
        return self._drop(lambda row: row[3][-1] >= timestamp)

    def list_valid(self, timestamp):
        return sorted((o, f, v) for o, f, v, times in self.rows if timestamp in times)


class QuestionExamples(unittest.TestCase):
    def test_example_1_basic_and_prefix(self):
        m = ObjectManager()
        self.assertIsNone(m.set_value("home1", "city", "Rome"))
        m.set_value("home1", "cost", "90")
        m.set_value("home1", "c", "x")
        m.set_value("home2", "city", "Oslo")
        self.assertEqual(m.get_value("home1", "city"), "Rome")
        self.assertIsNone(m.get_value("home1", "beds"))
        self.assertIsNone(m.get_value("home9", "city"))
        self.assertEqual(m.scan_by_prefix("home1", "c"),
                         [("c", "x"), ("city", "Rome"), ("cost", "90")])
        self.assertEqual(m.scan_by_prefix("home1", "ci"), [("city", "Rome")])
        self.assertEqual(m.scan_by_prefix("home1", "city2"), [])
        self.assertIs(m.delete_value("home1", "city"), True)
        self.assertIs(m.delete_value("home1", "city"), False)
        self.assertIs(m.delete_object("home1"), True)
        self.assertIs(m.delete_object("home1"), False)
        self.assertEqual(m.get_value("home2", "city"), "Oslo")

    def load_example_2(self):
        m = ObjectManager()
        m.set_value("home1", "city", "Rome")
        m.set_value("home1", "promo", "10%", 5, 10)
        m.set_value("home1", "price", "80", 20, 5)
        m.set_value("home2", "badge", "new", 0, 15)
        return m

    def test_example_2_windows(self):
        m = self.load_example_2()
        for time, expected in {4: None, 5: "10%", 14: "10%", 15: None}.items():
            with self.subTest(time=time):
                self.assertEqual(m.get_value("home1", "promo", time), expected)
        self.assertEqual(m.get_value("home1", "promo"), "10%")
        self.assertEqual(m.scan_by_prefix("home1", "p", 14), [("promo", "10%")])
        self.assertEqual(m.scan_by_prefix("home1", "p", 15), [])
        self.assertEqual(m.scan_by_prefix("home1", "p"), [("price", "80"), ("promo", "10%")])

    def test_example_3_list_and_cleanup(self):
        m = self.load_example_2()
        self.assertEqual(m.list_valid(14), [("home1", "city", "Rome"), ("home1", "promo", "10%"),
                                            ("home2", "badge", "new")])
        self.assertEqual(m.remove_expired(14), 0)
        self.assertEqual(m.remove_expired(15), 2)
        self.assertEqual(m.remove_expired(15), 0)
        self.assertIsNone(m.get_value("home1", "promo"))
        self.assertEqual(m.get_value("home1", "price"), "80")
        self.assertIs(m.delete_object("home2"), False)
        self.assertEqual(m.list_valid(20), [("home1", "city", "Rome"), ("home1", "price", "80")])


class EdgeCases(unittest.TestCase):
    def test_empty_manager(self):
        m = ObjectManager()
        self.assertEqual(m.list_valid(0), [])
        self.assertEqual(m.remove_expired(0), 0)
        self.assertEqual(m.scan_by_prefix("a", ""), [])
        self.assertIs(m.delete_value("a", "f"), False)

    def test_empty_string_is_a_value(self):
        m = ObjectManager()
        m.set_value("a", "f", "", 3, 1)
        self.assertEqual(m.get_value("a", "f"), "")
        self.assertEqual(m.get_value("a", "f", 3), "")
        self.assertEqual(m.scan_by_prefix("a", "f", 3), [("f", "")])
        self.assertEqual(m.list_valid(3), [("a", "f", "")])

    def test_one_unit_window_and_touching_windows(self):
        m = ObjectManager()
        m.set_value("a", "f", "x", 3, 1)
        m.set_value("a", "g", "y", 4, 1)
        self.assertEqual([m.list_valid(t) for t in (2, 3, 4, 5)],
                         [[], [("a", "f", "x")], [("a", "g", "y")], []])

    def test_start_time_zero_is_a_real_start(self):
        m = ObjectManager()
        m.set_value("a", "f", "x", 0, 1)
        self.assertEqual(m.get_value("a", "f", 0), "x")
        self.assertIsNone(m.get_value("a", "f", 1))

    def test_start_without_duration_never_expires(self):
        m = ObjectManager()
        m.set_value("a", "f", "x", 7)
        self.assertIsNone(m.get_value("a", "f", 6))
        self.assertEqual(m.get_value("a", "f", 10 ** 12), "x")
        self.assertEqual(m.remove_expired(10 ** 12), 0)

    def test_cleanup_keeps_future_and_plain_fields(self):
        m = ObjectManager()
        m.set_value("a", "plain", "1")
        m.set_value("a", "future", "2", 100, 5)
        self.assertEqual(m.remove_expired(50), 0)
        self.assertEqual(m.scan_by_prefix("a", ""), [("future", "2"), ("plain", "1")])

    def test_overwrite_replaces_value_and_window(self):
        m = ObjectManager()
        m.set_value("a", "f", "old", 0, 5)
        m.set_value("a", "f", "new")
        self.assertEqual(m.get_value("a", "f", 99), "new")
        self.assertEqual(m.remove_expired(99), 0)
        m.set_value("a", "f", "later", 200, 5)
        self.assertIsNone(m.get_value("a", "f", 99))
        self.assertEqual(m.get_value("a", "f"), "later")

    def test_empty_objects_disappear(self):
        m = ObjectManager()
        m.set_value("a", "f", "x")
        m.delete_value("a", "f")
        self.assertIs(m.delete_object("a"), False)
        m.set_value("b", "f", "x", 0, 1)
        self.assertEqual(m.remove_expired(1), 1)
        self.assertIs(m.delete_object("b"), False)

    def test_deletes_ignore_the_window(self):
        m = ObjectManager()
        m.set_value("a", "past", "x", 0, 1)
        m.set_value("a", "future", "y", 50, 1)
        self.assertIs(m.delete_value("a", "past"), True)
        self.assertIs(m.delete_value("a", "future"), True)

    def test_times_may_go_back(self):
        m = ObjectManager()
        m.set_value("a", "f", "x", 5, 5)
        self.assertEqual(m.list_valid(20), [])
        self.assertEqual(m.list_valid(6), [("a", "f", "x")])
        m.remove_expired(20)
        self.assertEqual(m.list_valid(6), [])

    def test_prefix_and_order(self):
        m = ObjectManager()
        for f in ("b", "a10", "a2", "B", "a", "a*", "\u00e9", "ba"):
            m.set_value("o", f, "v")
        self.assertEqual([f for f, _ in m.scan_by_prefix("o", "")],
                         ["B", "a", "a*", "a10", "a2", "b", "ba", "\u00e9"])
        self.assertEqual([f for f, _ in m.scan_by_prefix("o", "a")], ["a", "a*", "a10", "a2"])
        self.assertEqual([f for f, _ in m.scan_by_prefix("o", "a*")], ["a*"])

    def test_list_is_ordered_by_object_then_field(self):
        m = ObjectManager()
        for o, f in (("b", "a"), ("a", "z"), ("a", "b"), ("B", "q")):
            m.set_value(o, f, "v")
        self.assertEqual([row[:2] for row in m.list_valid(0)],
                         [("B", "q"), ("a", "b"), ("a", "z"), ("b", "a")])

    def test_results_are_copies(self):
        m = ObjectManager()
        m.set_value("a", "f", "x")
        m.scan_by_prefix("a", "").clear()
        m.list_valid(0).clear()
        self.assertEqual(m.list_valid(0), [("a", "f", "x")])


class Adversarial(unittest.TestCase):
    def test_cleanup_at_the_exact_end_with_mixed_fields(self):
        m = ObjectManager()
        m.set_value("a", "ends9", "1", 0, 9)
        m.set_value("a", "ends10", "2", 9, 1)
        m.set_value("a", "ends11", "3", 10, 1)
        m.set_value("a", "open", "4", 11)
        self.assertEqual(m.remove_expired(10), 2)
        self.assertEqual(m.scan_by_prefix("a", ""), [("ends11", "3"), ("open", "4")])
        self.assertEqual(m.list_valid(10), [("a", "ends11", "3")])

    def test_non_ascii_digits_and_case_do_not_match(self):
        m = ObjectManager()
        m.set_value("a", "\u0663x", "arabic")
        m.set_value("a", "3x", "ascii")
        m.set_value("a", "Ax", "upper")
        self.assertEqual(m.scan_by_prefix("a", "3"), [("3x", "ascii")])
        self.assertEqual(m.scan_by_prefix("a", "\u0663"), [("\u0663x", "arabic")])
        self.assertEqual(m.scan_by_prefix("a", "a"), [])

    def test_rejected_overwrite_keeps_the_old_window(self):
        m = ObjectManager()
        m.set_value("a", "f", "x", 2, 3)
        with self.assertRaises(ValueError):
            m.set_value("a", "f", "y", None, 9)
        self.assertEqual([m.get_value("a", "f", t) for t in (1, 2, 4, 5)], [None, "x", "x", None])

    def test_object_can_be_created_again_after_cleanup(self):
        m = ObjectManager()
        m.set_value("a", "f", "x", 0, 1)
        self.assertEqual(m.remove_expired(5), 1)
        m.set_value("a", "f", "y", 0, 1)
        self.assertEqual(m.get_value("a", "f", 0), "y")
        self.assertEqual(m.remove_expired(5), 1)


class BadArguments(unittest.TestCase):
    def test_value_errors_change_nothing(self):
        m = ObjectManager()
        m.set_value("a", "f", "x", 1, 2)
        calls = [
            lambda: m.set_value("", "f", "y"),
            lambda: m.set_value("a", "", "y"),
            lambda: m.set_value(1, "f", "y"),
            lambda: m.set_value("a", "f", None),
            lambda: m.set_value("a", "f", "y", -1, 2),
            lambda: m.set_value("a", "f", "y", 1, 0),
            lambda: m.set_value("a", "f", "y", 1, -3),
            lambda: m.set_value("a", "f", "y", True, 2),
            lambda: m.set_value("a", "f", "y", False, 2),
            lambda: m.set_value("a", "f", "y", 1.5, 2),
            lambda: m.set_value("a", "f", "y", None, 2),
            lambda: m.set_value("new", "f", "y", 1, 0),
            lambda: m.get_value("", "f"),
            lambda: m.get_value("a", ""),
            lambda: m.get_value("a", "f", -1),
            lambda: m.delete_value("a", ""),
            lambda: m.delete_object(""),
            lambda: m.scan_by_prefix("a", None),
            lambda: m.scan_by_prefix("", "a"),
            lambda: m.scan_by_prefix("a", "f", "1"),
            lambda: m.remove_expired(-1),
            lambda: m.remove_expired(None),
            lambda: m.list_valid(-1),
            lambda: m.list_valid(True),
        ]
        for i, call in enumerate(calls):
            with self.subTest(call=i):
                self.assertRaises(ValueError, call)
        self.assertEqual(m.list_valid(1), [("a", "f", "x")])
        self.assertIs(m.delete_object("new"), False)


class RandomAgainstBruteForce(unittest.TestCase):
    def test_random_calls(self):
        rng = random.Random(27)
        names = ["a", "ab", "abc", "b", "ba", "B"]
        for _ in range(300):
            fast, slow = ObjectManager(), NaiveManager()
            for step in range(60):
                obj, field = rng.choice("xyz"), rng.choice(names)
                time = rng.randrange(14)
                maybe = rng.choice([None, time])
                window = rng.choice([(), (time,), (time, rng.randint(1, 5)), (time, rng.randint(1, 5))])
                name, args = rng.choice([
                    ("set_value", (obj, field, str(step), *window)),
                    ("set_value", (obj, field, str(step), *window)),
                    ("set_value", (obj, field, str(step), *window)),
                    ("get_value", (obj, field, maybe)),
                    ("delete_value", (obj, field)),
                    ("delete_object", (obj,)) if rng.random() < 0.3 else ("list_valid", (time,)),
                    ("scan_by_prefix", (obj, rng.choice(["", *names]), maybe)),
                    ("remove_expired", (time,)),
                    ("list_valid", (time,)),
                ])
                self.assertEqual(getattr(fast, name)(*args), getattr(slow, name)(*args), (name, args))
            for time in range(20):
                self.assertEqual(fast.list_valid(time), slow.list_valid(time))


if __name__ == "__main__":
    unittest.main()
