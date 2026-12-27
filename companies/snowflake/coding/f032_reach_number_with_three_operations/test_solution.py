import random
import unittest

from solution import func, replay, short_sequence, shortest_sequence


def run(start, operations):
    """Independent replay, so the checks do not depend on the code under test."""
    values = [start]
    for name in operations:
        n = values[-1]
        values.append({"add": n + 2, "dub": n * 2, "split": n // 2}[name])
    return values


def brute_distance(a, b, limit=None):
    """Fewest operations, found level by level with no pruning at all."""
    level, seen, steps = {a}, {a}, 0
    while b not in level:
        following = set()
        for n in level:
            for m in (n + 2, n * 2, n // 2):
                if m >= 1 and m not in seen and (limit is None or m <= limit):
                    following.add(m)
        seen |= following
        level = following
        steps += 1
        if not level:
            raise AssertionError("target not reachable")
    return steps


class Base(unittest.TestCase):
    def check(self, a, b, operations):
        self.assertIsInstance(operations, list)
        values = run(a, operations)
        self.assertEqual(values[-1], b, (a, b, operations))
        self.assertGreaterEqual(min(values), 1, (a, b, operations))
        return values


class ReplayTests(unittest.TestCase):
    def test_question_examples(self):
        self.assertEqual(replay(10, ["split", "add"]), [10, 5, 7])
        self.assertEqual(replay(3, ["dub", "add"]), [3, 6, 8])

    def test_no_operations(self):
        self.assertEqual(replay(4, []), [4])

    def test_split_rounds_down_and_reaches_one(self):
        self.assertEqual(replay(3, ["split"]), [3, 1])
        self.assertEqual(replay(2, ["split"]), [2, 1])

    def test_split_of_one_is_rejected(self):
        with self.assertRaises(ValueError):
            replay(1, ["split"])
        with self.assertRaises(ValueError):
            replay(1, ["split", "add"])

    def test_bad_input(self):
        for start in (0, -4, True, 2.0):
            with self.assertRaises(ValueError):
                replay(start, [])
        with self.assertRaises(ValueError):
            replay(3, ["halve"])


class FuncTests(Base):
    def test_question_examples(self):
        for a, b in ((10, 7), (3, 8), (5, 5), (1, 2)):
            self.check(a, b, func(a, b))

    def test_equal_needs_nothing(self):
        for n in (1, 2, 5, 64):
            self.assertEqual(func(n, n), [])

    def test_every_small_pair(self):
        for a in range(1, 70):
            for b in range(1, 70):
                self.check(a, b, func(a, b))

    def test_random_pairs(self):
        rng = random.Random(32)
        for _ in range(200):
            a, b = rng.randint(1, 10**12), rng.randint(1, 3000)
            self.check(a, b, func(a, b))

    def test_huge_start_and_no_value_above_the_larger_input(self):
        for a, b in ((2**5000, 1), (2**5000 - 1, 2), (3 * 2**5000, 3), (1, 5000), (2, 4999)):
            self.assertLessEqual(max(self.check(a, b, func(a, b))), max(a, b))

    def test_bad_input(self):
        for a, b in ((0, 3), (3, 0), (-2, 5), (5, -2), (True, 3), (3, 2.0), ("3", 4)):
            with self.assertRaises(ValueError):
                func(a, b)


class ShortTests(Base):
    def check_short(self, a, b):
        operations = short_sequence(a, b)
        self.check(a, b, operations)
        self.assertLessEqual(len(operations), a.bit_length() + 2 * b.bit_length())

    def test_equal_needs_nothing(self):
        for n in (1, 2, 5, 64):
            self.assertEqual(short_sequence(n, n), [])

    def test_every_small_pair(self):
        for a in range(1, 130):
            for b in range(1, 130):
                self.check_short(a, b)

    def test_large_values(self):
        rng = random.Random(320)
        for bits in (31, 64, 200, 2000):
            for _ in range(10):
                self.check_short(rng.getrandbits(bits) + 1, rng.getrandbits(bits) + 1)
            self.check_short(1, 2**bits - 1)
            self.check_short(1, 2**bits)
            self.check_short(2**bits - 1, 1)

    def test_bad_input(self):
        for a, b in ((0, 3), (3, 0), (-2, 5), (True, 3), (3, 2.0)):
            with self.assertRaises(ValueError):
                short_sequence(a, b)


class ShortestTests(Base):
    def test_question_examples(self):
        self.assertEqual(shortest_sequence(10, 7), ["split", "add"])
        self.assertEqual(shortest_sequence(3, 8), ["dub", "add"])
        self.assertEqual(shortest_sequence(5, 5), [])
        self.assertEqual(len(shortest_sequence(2, 9)), 5)
        self.assertEqual(len(shortest_sequence(2, 9, limit=9)), 5)
        self.assertEqual(len(shortest_sequence(1, 23)), 8)
        self.assertEqual(len(shortest_sequence(1, 23, limit=23)), 11)

    def test_every_small_pair_against_brute_force(self):
        for a in range(1, 41):
            for b in range(1, 41):
                operations = shortest_sequence(a, b)
                self.check(a, b, operations)
                self.assertEqual(len(operations), brute_distance(a, b), (a, b))

    def test_limit_against_brute_force(self):
        rng = random.Random(33)
        for _ in range(500):
            a, b = rng.randint(1, 90), rng.randint(1, 90)
            limit = max(a, b) + rng.choice((0, 0, 1, 2, 10, 100))
            operations = shortest_sequence(a, b, limit)
            self.assertLessEqual(max(self.check(a, b, operations)), limit)
            self.assertEqual(len(operations), brute_distance(a, b, limit), (a, b, limit))

    def test_tightest_limits(self):
        self.assertEqual(shortest_sequence(1, 1, limit=1), [])
        self.assertEqual(shortest_sequence(2, 1, limit=2), ["split"])
        self.assertEqual(shortest_sequence(1, 3, limit=3), ["add"])

    def test_a_long_way_down(self):
        self.assertEqual(shortest_sequence(2**60, 1), ["split"] * 60)

    def test_a_value_equal_to_the_limit_is_allowed(self):
        self.assertEqual(shortest_sequence(4, 8, limit=8), ["dub"])

    def test_bad_input(self):
        for args in ((0, 3), (3, 0), (True, 3), (3, 9, 8), (9, 3, 8), (3, 4, 0), (1, 1, True)):
            with self.assertRaises(ValueError):
                shortest_sequence(*args)


if __name__ == "__main__":
    unittest.main()
