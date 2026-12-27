import random
import unittest

from solution import GrowingVector, OneWayVector, SimpleVector, Vector


def read_all(vector):
    return [vector.get(i) for i in range(len(vector))]


def all_kinds():
    """One empty vector of each kind, with several small values of k."""
    yield "simple", SimpleVector()
    yield "growing", GrowingVector()
    for k in (1, 2, 3, 4, 7, 100):
        yield f"vector k={k}", Vector(k)
        yield f"one-way k={k}", OneWayVector(k)


class ExampleTests(unittest.TestCase):
    def test_example_1_shift(self):
        for name, v in all_kinds():
            with self.subTest(name):
                v.add(0, "b")
                v.add(0, "a")
                v.add(2, "d")
                v.add(2, "c")
                self.assertEqual(read_all(v), ["a", "b", "c", "d"])
                self.assertEqual(len(v), 4)

    def test_example_2_head_insert_moves_everything(self):
        for name, v in all_kinds():
            with self.subTest(name):
                for i, val in enumerate(["p", "q", "r", "s", "t"]):
                    v.add(i, val)
                self.assertEqual(v.get(2), "r")
                v.add(0, "new")
                self.assertEqual(read_all(v), ["new", "p", "q", "r", "s", "t"])

    def test_example_3_bad_calls(self):
        for name, v in all_kinds():
            with self.subTest(name):
                with self.assertRaises(ValueError):
                    v.get(0)
                v.add(0, "x")
                for bad in (-1, 1):
                    with self.assertRaises(ValueError):
                        v.get(bad)
                for bad in (-1, 2):
                    with self.assertRaises(ValueError):
                        v.add(bad, "y")
                self.assertEqual(read_all(v), ["x"])


class EdgeTests(unittest.TestCase):
    def test_empty(self):
        for name, v in all_kinds():
            with self.subTest(name):
                self.assertEqual(len(v), 0)
                with self.assertRaises(ValueError):
                    v.add(1, "x")
                self.assertEqual(len(v), 0)

    def test_wrong_types_change_nothing(self):
        for name, v in all_kinds():
            with self.subTest(name):
                v.add(0, "a")
                v.add(1, "b")
                for bad in (True, 1.0, "1", None):
                    with self.assertRaises(ValueError):
                        v.get(bad)
                    with self.assertRaises(ValueError):
                        v.add(bad, "z")
                for bad in (None, 5, b"z"):
                    with self.assertRaises(ValueError):
                        v.add(0, bad)
                self.assertEqual(read_all(v), ["a", "b"])

    def test_bad_k(self):
        for cls in (Vector, OneWayVector):
            for bad in (0, -1, True, 2.0, None):
                with self.subTest(cls=cls.__name__, k=bad):
                    with self.assertRaises(ValueError):
                        cls(bad)

    def test_empty_and_repeated_strings(self):
        for name, v in all_kinds():
            with self.subTest(name):
                for val in ("", "a", "", "a"):
                    v.add(0, val)
                self.assertEqual(read_all(v), ["a", "", "a", ""])

    def test_every_insert_position_at_every_small_size(self):
        """Covers head, middle, append and both sides of each multiple of k."""
        for size in range(10):
            for index in range(size + 1):
                for name, v in all_kinds():
                    with self.subTest(name, size=size, index=index):
                        expected = [str(i) for i in range(size)]
                        for i, val in enumerate(expected):
                            v.add(i, val)
                        read_all(v)
                        v.add(index, "new")
                        expected.insert(index, "new")
                        self.assertEqual(read_all(v), expected)

    def test_head_inserts_only(self):
        """Every saved position is wrong after each call, so one missed repair shows up."""
        for name, v in all_kinds():
            with self.subTest(name):
                for size in range(1, 40):
                    v.add(0, str(size))
                    self.assertEqual(read_all(v), [str(i) for i in range(size, 0, -1)])

    def test_rejected_calls_and_adds_keep_the_step_count(self):
        for v in (Vector(4), OneWayVector(4), GrowingVector()):
            with self.subTest(type(v).__name__):
                for i in range(10):
                    v.add(i, "caf\u00e9 \u0663")
                self.assertEqual(v.get(7), "caf\u00e9 \u0663")
                steps = v.last_read_steps
                for bad in (-1, 10, 10**30, "\u0663"):
                    with self.assertRaises(ValueError):
                        v.get(bad)
                v.add(0, "x")
                self.assertEqual(v.last_read_steps, steps)

    def test_long_sequence(self):
        for v in (Vector(50), OneWayVector(50), GrowingVector()):
            with self.subTest(type(v).__name__):
                for i in range(5000):
                    v.add(i, str(i))
                self.assertEqual(v.get(4999), "4999")
                self.assertEqual(v.get(2500), "2500")


class ReadWorkTests(unittest.TestCase):
    def test_zero_before_any_read(self):
        for v in (Vector(3), OneWayVector(3), GrowingVector()):
            self.assertEqual(v.last_read_steps, 0)

    def test_fixed_k_read_makes_fewer_than_k_moves(self):
        rng = random.Random(1)
        for k in (1, 2, 5, 8):
            v = Vector(k)
            for size in range(120):
                v.add(rng.randint(0, size), "x")
                for i in range(len(v)):
                    v.get(i)
                    self.assertLess(v.last_read_steps, k)

    def test_one_way_second_read_makes_fewer_than_k_moves(self):
        rng = random.Random(2)
        v = OneWayVector(6)
        for size in range(100):
            v.add(rng.randint(0, size), "x")
            v.get(size)
            for i in range(len(v)):
                v.get(i)
                self.assertLess(v.last_read_steps, 6)

    def test_one_way_keeps_what_is_left_of_the_insert(self):
        v = OneWayVector(4)
        for i in range(20):
            v.add(i, str(i))
        v.get(19)
        v.add(9, "new")
        v.get(9)
        self.assertLess(v.last_read_steps, 4)
        v.get(20)
        self.assertEqual(v.last_read_steps, 12)  # from index 8, the last one still known

    def test_growing_k_stays_near_the_square_root(self):
        v = GrowingVector()
        for size in range(1, 1100):
            v.add(size // 2, "x")
            self.assertGreaterEqual(v.k * v.k, size)
            self.assertLess(v.k * v.k, 4 * size)
            v.get(size - 1)
            self.assertLess(v.last_read_steps, v.k)

    def test_growing_k_changes_just_past_a_square(self):
        v = GrowingVector()
        seen = []
        for size in range(1, 18):
            v.add(0, "x")
            seen.append(v.k)
        self.assertEqual(seen, [1] + [2] * 3 + [4] * 12 + [8])


class RandomTests(unittest.TestCase):
    def test_against_a_python_list(self):
        rng = random.Random(32)
        for trial in range(12):
            for name, v in all_kinds():
                expected = []
                for step in range(60):
                    n = len(expected)
                    index = rng.choice([0, n, rng.randint(0, n)])
                    val = f"{trial}-{step}"
                    v.add(index, val)
                    expected.insert(index, val)
                    # Sometimes read one place only, so stale state can survive to a later insert.
                    if rng.random() < 0.5:
                        self.assertEqual(read_all(v), expected, name)
                    else:
                        i = rng.randrange(n + 1)
                        self.assertEqual(v.get(i), expected[i], name)
                self.assertEqual(read_all(v), expected, name)


if __name__ == "__main__":
    unittest.main()
