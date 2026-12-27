import random
import unittest

from solution import ExpiringSet, TimedSet, TimeMap, run_commands


class FakeClock:
    """A clock that moves only when a test moves it."""

    def __init__(self, start=0):
        self.now = start

    def __call__(self):
        return self.now


def script(*commands):
    return "\n".join([str(len(commands)), *commands]) + "\n"


class SlowModel:
    """Brute force: keep every command and replay the history of one element."""

    def __init__(self):
        self.log = []

    def add(self, x, t, ttl):
        self.log.append((x, t + ttl))

    def remove(self, x, t):
        self.log.append((x, None))

    def contains(self, x, t):
        for name, expiry in reversed(self.log):
            if name == x:
                return expiry is not None and t < expiry
        return False

    def size(self, t):
        return sum(self.contains(x, t) for x in {name for name, _ in self.log})


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        text = script("ADD a 0 5", "CONTAINS a 4", "CONTAINS a 5",
                      "ADD a 6 10", "CONTAINS a 15")
        self.assertEqual(run_commands(text), ["true", "false", "true"])

    def test_shorter_overwrite_example(self):
        text = script("ADD a 0 100", "ADD a 1 2", "CONTAINS a 2", "CONTAINS a 3")
        self.assertEqual(run_commands(text), ["true", "false"])

    def test_remove_example(self):
        text = script("ADD a 0 5", "REMOVE a 1", "REMOVE b 1", "CONTAINS a 2")
        self.assertEqual(run_commands(text), ["false"])


class TimedSetTests(unittest.TestCase):
    def test_boundaries(self):
        s = TimedSet()
        s.add("a", 10, 5)
        self.assertTrue(s.contains("a", 10))
        self.assertTrue(s.contains("a", 14))
        self.assertFalse(s.contains("a", 15))
        self.assertFalse(s.contains("a", 16))

    def test_zero_lifetime_is_never_present(self):
        s = TimedSet()
        s.add("a", 0, 0)
        self.assertFalse(s.contains("a", 0))
        s.add("b", 1, 50)
        s.add("b", 2, 0)
        self.assertFalse(s.contains("b", 2))
        self.assertEqual(s.size(2), 0)

    def test_longer_overwrite_survives_old_expiry(self):
        s = TimedSet()
        s.add("a", 0, 5)
        s.add("a", 1, 100)
        self.assertTrue(s.contains("a", 5))
        self.assertEqual(s.size(100), 1)
        self.assertEqual(s.size(101), 0)

    def test_add_remove_add_with_equal_expiry(self):
        s = TimedSet()
        s.add("a", 0, 10)
        s.remove("a", 1)
        s.add("a", 2, 8)
        self.assertTrue(s.contains("a", 9))
        self.assertFalse(s.contains("a", 10))

    def test_remove_only_touches_its_element(self):
        s = TimedSet()
        s.add("a", 0, 10)
        s.add("b", 0, 10)
        s.remove("a", 0)
        s.remove("zzz", 0)
        self.assertFalse(s.contains("a", 0))
        self.assertTrue(s.contains("b", 0))

    def test_size_counts_live_elements(self):
        s = TimedSet()
        self.assertEqual(s.size(0), 0)
        for name, ttl in (("a", 1), ("b", 2), ("c", 3)):
            s.add(name, 0, ttl)
        self.assertEqual([s.size(t) for t in range(5)], [3, 2, 1, 0, 0])

    def test_very_large_times(self):
        s = TimedSet()
        s.add("a", 10**9, 10**12)
        self.assertTrue(s.contains("a", 10**9 + 10**12 - 1))
        self.assertFalse(s.contains("a", 10**9 + 10**12))

    def test_expired_elements_are_freed(self):
        s = TimedSet()
        for i in range(1000):
            s.add(f"k{i}", 0, 5)
        s.contains("other", 5)
        self.assertLessEqual(s.records(), 8)

    def test_repeated_adds_stay_bounded(self):
        s = TimedSet()
        for i in range(1000):
            s.add("a", i, 10**9)
            self.assertLessEqual(s.records(), 2 * 1 + 8)

    def test_bound_holds_after_removes(self):
        s = TimedSet()
        for i in range(500):
            s.add(f"k{i}", 0, 100)
        for i in range(500):
            s.remove(f"k{i}", 0)
            self.assertLessEqual(s.records(), 2 * (499 - i) + 8)

    def test_bound_holds_while_others_expire(self):
        s = TimedSet()
        for i in range(100):
            s.add(f"long{i}", 0, 10**6)
        for i in range(100):
            s.remove(f"long{i}", 0)
            s.add(f"short{i}", 0, 1 + i)
        for t in range(1, 102):
            live = s.size(t)
            self.assertLessEqual(s.records(), 2 * live + 8)

    def test_earlier_time_is_rejected(self):
        calls = (
            lambda s: s.add("a", 4, 1),
            lambda s: s.contains("a", 4),
            lambda s: s.remove("a", 4),
            lambda s: s.size(4),
        )
        for first in (lambda s: s.contains("a", 5), lambda s: s.size(5),
                      lambda s: s.remove("a", 5), lambda s: s.add("b", 5, 1)):
            for later in calls:
                s = TimedSet()
                first(s)
                with self.assertRaises(ValueError):
                    later(s)

    def test_bad_values_raise_and_change_nothing(self):
        s = TimedSet()
        s.add("a", 1, 5)
        bad = (
            lambda: s.add("a", 50, -1),
            lambda: s.add("a", -1, 5),
            lambda: s.add("a", 50, 1.5),
            lambda: s.add(7, 50, 5),
            lambda: s.contains("a", -1),
            lambda: s.contains(None, 50),
            lambda: s.remove(7, 50),
            lambda: s.size(True),
        )
        for call in bad:
            with self.assertRaises(ValueError):
                call()
        self.assertTrue(s.contains("a", 2))

    def test_random_against_brute_force(self):
        rng = random.Random(200)
        for _ in range(300):
            fast, slow, t = TimedSet(), SlowModel(), 0
            for _ in range(80):
                t += rng.choice((0, 0, 1, 1, 2, 7))
                x = rng.choice("abcdefghijkl"[: rng.randint(1, 12)])
                op = rng.choice(("add", "add", "add", "contains", "remove", "size"))
                if op == "add":
                    ttl = rng.choice((0, 1, 2, 5, 20, 1000))
                    fast.add(x, t, ttl)
                    slow.add(x, t, ttl)
                elif op == "remove":
                    fast.remove(x, t)
                    slow.remove(x, t)
                elif op == "contains":
                    self.assertEqual(fast.contains(x, t), slow.contains(x, t))
                else:
                    self.assertEqual(fast.size(t), slow.size(t))
                self.assertLessEqual(fast.records(), 2 * slow.size(t) + 8)


class ClockTests(unittest.TestCase):
    def test_fake_clock_drives_expiry(self):
        clock = FakeClock(100)
        s = ExpiringSet(clock)
        s.add("a", 5)
        clock.now = 104
        self.assertTrue(s.contains("a"))
        self.assertEqual(s.size(), 1)
        clock.now = 105
        self.assertFalse(s.contains("a"))
        self.assertEqual(s.size(), 0)

    def test_remove(self):
        s = ExpiringSet(FakeClock())
        s.add("a", 5)
        s.remove("a")
        s.remove("a")
        self.assertFalse(s.contains("a"))

    def test_clock_going_backwards_is_rejected(self):
        clock = FakeClock(10)
        s = ExpiringSet(clock)
        s.add("a", 5)
        clock.now = 9
        with self.assertRaises(ValueError):
            s.contains("a")


class AdversarialTests(unittest.TestCase):
    def test_identical_adds_do_not_pile_up_or_expire_early(self):
        s = TimedSet()
        for _ in range(1000):
            s.add("a", 0, 10)
            self.assertLessEqual(s.records(), 10)
        self.assertEqual((s.size(9), s.size(10), s.records()), (1, 0, 0))

    def test_rejected_calls_do_not_move_the_time(self):
        s = TimedSet()
        s.add("a", 0, 5)
        for call in (lambda: s.contains(7, 100), lambda: s.add("b", 100, -1),
                     lambda: s.remove(None, 100)):
            with self.assertRaises(ValueError):
                call()
        self.assertTrue(s.contains("a", 4))  # a moved clock would reject this time


class ParserTests(unittest.TestCase):
    def test_blank_lines_and_no_queries(self):
        self.assertEqual(run_commands("\n1\n\nADD a 0 5\n\n"), [])

    def test_largest_input(self):
        commands = [f"ADD k{i} {i} 3" for i in range(50000)]
        commands += ["CONTAINS k49999 50001"] * 49999 + ["CONTAINS k49999 50002"]
        out = run_commands(script(*commands))
        self.assertEqual((len(out), out[0], out[-1]), (50000, "true", "false"))

    def test_malformed_input(self):
        bad = (
            "",
            "0\n",
            "2\nADD a 0 5\n",
            "1\nADD a 0 5\nCONTAINS a 0\n",
            "1 1\nADD a 0 5\n",
            script("ADD a 0"),
            script("CONTAINS a"),
            script("REMOVE a 0 1"),
            script("PUSH a 0"),
            script("ADD a 0 -5"),
            script("ADD a +1 5"),
            script("ADD a 1_0 5"),
            script("CONTAINS a \u0665"),
            script("CONTAINS a 5", "CONTAINS a 4"),
        )
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    run_commands(text)


class TimeMapTests(unittest.TestCase):
    def test_reads_latest_value_not_after_time(self):
        m = TimeMap()
        self.assertEqual(m.get("k", 5), "")
        m.set("k", "one", 2)
        m.set("k", "two", 6)
        self.assertEqual([m.get("k", t) for t in (1, 2, 5, 6, 9)],
                         ["", "one", "one", "two", "two"])

    def test_timestamps_must_increase_per_key(self):
        m = TimeMap()
        m.set("k", "one", 3)
        m.set("other", "x", 1)
        for t in (3, 2, -1):
            with self.assertRaises(ValueError):
                m.set("k", "two", t)
        with self.assertRaises(ValueError):
            m.get("k", -1)
        self.assertEqual(m.get("k", 3), "one")

    def test_random_against_brute_force(self):
        rng = random.Random(981)
        for _ in range(100):
            m, log, t = TimeMap(), [], 0
            for step in range(60):
                key = rng.choice(("x", "y"))
                t += rng.randint(1, 3)
                if rng.random() < 0.5:
                    m.set(key, f"v{step}", t)
                    log.append((key, f"v{step}", t))
                else:
                    ask = rng.randint(0, t + 2)
                    found = [v for k, v, at in log if k == key and at <= ask]
                    self.assertEqual(m.get(key, ask), found[-1] if found else "")


if __name__ == "__main__":
    unittest.main()
