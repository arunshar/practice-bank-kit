"""Tests for a042. They import only public names from solution."""

import itertools
import random
import unittest

from solution import (
    AsteroidStream,
    asteroid_collision,
    asteroid_collision_with_damage,
    asteroid_collision_with_helper,
    collide,
    destroyed_by,
    merge_survivors,
    settle_in_place,
)

CASES = [
    # The four inputs from the source.
    ([5, 10, -5], [5, 10]),
    ([8, -8], []),
    ([10, 2, -5], [10]),
    ([-2, -1, 1, 2], [-2, -1, 1, 2]),
    # Extra cases.
    ([1, 2, 3, -9], [-9]),
    ([5, 5, -5], [5]),
    ([4, -4, -4], [-4]),
    ([], []),
    ([7], [7]),
    ([-7], [-7]),
    ([1, -2], [-2]),
    ([2, -1], [2]),
    ([3, 2, 1, -1, -2, -3], []),
    ([-5, 5], [-5, 5]),
    ([1, -2, 3, -1, -3, -4, 6], [-2, -4, 6]),
    ([9, -1, -2, -3], [9]),
]


def brute(values, rng, damage=False):
    """Resolve one randomly chosen facing pair at a time.

    Return (survivors, destroyer list). The random choice also checks that
    the order of the collisions does not matter.
    """
    line = [[i, v] for i, v in enumerate(values)]
    destroyer = [None] * len(values)
    while True:
        pairs = [k for k in range(len(line) - 1) if line[k][1] > 0 > line[k + 1][1]]
        if not pairs:
            return [v for _, v in line], destroyer
        k = rng.choice(pairs)
        (i, a), (j, b) = line[k], line[k + 1]
        if abs(a) == abs(b):
            destroyer[i], destroyer[j] = j, i
            line[k:k + 2] = []
        elif abs(a) > abs(b):
            destroyer[j] = i
            line[k:k + 2] = [[i, a - abs(b) if damage else a]]
        else:
            destroyer[i] = j
            line[k:k + 2] = [[j, b + abs(a) if damage else b]]


def in_place(values):
    copy = list(values)
    if settle_in_place(copy) is not None:
        raise AssertionError("settle_in_place must return None")
    return copy


def streamed(values):
    stream = AsteroidStream()
    for value in values:
        stream.add(value)
    return stream.survivors()


BASE_VERSIONS = [asteroid_collision, asteroid_collision_with_helper, in_place, streamed]


class TestBase(unittest.TestCase):
    def test_cases_in_every_version(self):
        for solve in BASE_VERSIONS:
            for values, expected in CASES:
                with self.subTest(solve=solve.__name__, values=values):
                    self.assertEqual(solve(values), expected)

    def test_all_short_lists(self):
        rng = random.Random(1)
        choices = [-3, -2, -1, 1, 2, 3]
        for n in range(5):
            for values in itertools.product(choices, repeat=n):
                expected = brute(values, rng)[0]
                for solve in BASE_VERSIONS:
                    self.assertEqual(solve(values), expected, (solve.__name__, values))

    def test_random_against_brute_force(self):
        rng = random.Random(42)
        for _ in range(1500):
            top = rng.choice([2, 5, 50])
            values = [rng.choice([-1, 1]) * rng.randint(1, top)
                      for _ in range(rng.randint(0, 25))]
            expected = brute(values, rng)[0]
            for solve in BASE_VERSIONS:
                self.assertEqual(solve(values), expected, (solve.__name__, values))

    def test_input_is_not_changed(self):
        for solve in (asteroid_collision, asteroid_collision_with_helper,
                      asteroid_collision_with_damage, destroyed_by):
            values = [5, 10, -5, -20]
            solve(values)
            self.assertEqual(values, [5, 10, -5, -20])

    def test_large_input(self):
        n = 100_000
        for solve in BASE_VERSIONS:
            self.assertEqual(solve([1] * n + [-2]), [-2])
            self.assertEqual(solve([1] * n + [-1] * n), [])
            self.assertEqual(solve([2] + [-1] * n), [2])

    def test_very_large_sizes(self):
        big = 10 ** 30
        self.assertEqual(asteroid_collision([big, -(big + 1)]), [-(big + 1)])

    def test_bad_entries(self):
        for solve in (asteroid_collision, asteroid_collision_with_helper,
                      asteroid_collision_with_damage, destroyed_by, streamed):
            for bad in ([0], [5, 0, -5], [1, 2.0], ["5"], [None], [True], [3, False]):
                with self.subTest(solve=solve.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        solve(bad)


class TestCollide(unittest.TestCase):
    def test_outcomes(self):
        self.assertEqual(collide(5, -3), 5)
        self.assertEqual(collide(3, -5), -5)
        self.assertIsNone(collide(4, -4))

    def test_bad_arguments(self):
        for pair in ((-3, 5), (3, 5), (-3, -5), (0, -5), (5, 0), (True, -2), (2, -1.0)):
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                collide(*pair)


class TestDamage(unittest.TestCase):
    def test_cases(self):
        for values, expected in [
            ([5, 10, -5], [5, 5]),
            ([8, -8], []),
            ([10, 2, -5], [7]),
            ([-2, -1, 1, 2], [-2, -1, 1, 2]),
            ([5, -3, -3], [-1]),
            ([5, -3, -2], []),
            ([3, 4, -10, 6], [-3, 6]),
            ([], []),
        ]:
            with self.subTest(values=values):
                self.assertEqual(asteroid_collision_with_damage(values), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(1500):
            values = [rng.choice([-1, 1]) * rng.randint(1, 9)
                      for _ in range(rng.randint(0, 20))]
            self.assertEqual(asteroid_collision_with_damage(values),
                             brute(values, rng, damage=True)[0], values)


class TestDestroyedBy(unittest.TestCase):
    def test_cases(self):
        for values, expected in [
            ([5, 10, -5], [None, None, 1]),
            ([8, -8], [1, 0]),
            ([10, 2, -5], [None, 2, 0]),
            ([-2, -1, 1, 2], [None] * 4),
            ([1, 2, 3, -9], [3, 3, 3, None]),
            ([5, 5, -5], [None, 2, 1]),
            ([4, -4, -4], [1, 0, None]),
            ([], []),
        ]:
            with self.subTest(values=values):
                self.assertEqual(destroyed_by(values), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(1500):
            values = [rng.choice([-1, 1]) * rng.randint(1, 6)
                      for _ in range(rng.randint(0, 20))]
            survivors, expected = brute(values, rng)
            result = destroyed_by(values)
            self.assertEqual(result, expected, values)
            self.assertEqual([v for v, d in zip(values, result) if d is None], survivors)


class TestInPlace(unittest.TestCase):
    def test_bad_entry_leaves_the_list_alone(self):
        for bad in ([5, -5, 0], [9, -1, "x"], [2, -3, True]):
            before = list(bad)
            with self.assertRaises(ValueError):
                settle_in_place(bad)
            self.assertEqual(bad, before)


class TestStream(unittest.TestCase):
    def test_answer_after_every_arrival(self):
        stream = AsteroidStream()
        self.assertEqual(stream.survivors(), [])
        for value, expected in [(5, [5]), (10, [5, 10]), (-5, [5, 10]),
                                (-10, [5]), (-6, [-6]), (3, [-6, 3])]:
            stream.add(value)
            self.assertEqual(stream.survivors(), expected)

    def test_returned_list_is_a_copy(self):
        stream = AsteroidStream()
        stream.add(4)
        stream.survivors().append(99)
        self.assertEqual(stream.survivors(), [4])

    def test_bad_value_changes_nothing(self):
        stream = AsteroidStream()
        stream.add(4)
        with self.assertRaises(ValueError):
            stream.add(0)
        self.assertEqual(stream.survivors(), [4])


class TestMerge(unittest.TestCase):
    def test_cases(self):
        for left, right, expected in [
            ([], [], []),
            ([5], [], [5]),
            ([], [-5], [-5]),
            ([5, 10], [-5], [5, 10]),
            ([-1, 4], [-4, 6], [-1, 6]),
            ([-1, 2, 3], [-3, -4, 5], [-1, -4, 5]),
            ([-1], [2], [-1, 2]),
            ([9], [-1, -2, 1], [9, 1]),
        ]:
            with self.subTest(left=left, right=right):
                self.assertEqual(merge_survivors(left, right), expected)

    def test_inputs_are_kept(self):
        left, right = [-1, 2], [-3, 4]
        merge_survivors(left, right)
        self.assertEqual((left, right), ([-1, 2], [-3, 4]))

    def test_unsettled_or_bad_parts(self):
        for left, right in (([5, -1], []), ([], [5, -1]), ([0], [1]), ([1], [None])):
            with self.subTest(left=left, right=right), self.assertRaises(ValueError):
                merge_survivors(left, right)

    def test_any_split_gives_the_full_answer(self):
        rng = random.Random(5)
        for _ in range(500):
            values = [rng.choice([-1, 1]) * rng.randint(1, 6)
                      for _ in range(rng.randint(0, 20))]
            cut = rng.randint(0, len(values))
            left, right = brute(values[:cut], rng)[0], brute(values[cut:], rng)[0]
            self.assertEqual(merge_survivors(left, right), brute(values, rng)[0], values)


class TestAdversarial(unittest.TestCase):
    def test_linear_time_in_the_extra_functions(self):
        n = 100_000
        self.assertEqual(asteroid_collision_with_damage([1] * n + [-n]), [])
        self.assertEqual(asteroid_collision_with_damage([1] * n + [-n - 1]), [-1])
        self.assertEqual(asteroid_collision_with_damage([n] + [-1] * (n - 1)), [1])
        self.assertEqual(destroyed_by([1] * n + [-2]), [n] * n + [None])
        self.assertEqual(destroyed_by([2] + [-1] * n), [None] + [0] * n)
        self.assertEqual(merge_survivors([1] * n, [-1] * n + [3, 4]), [3, 4])
        self.assertEqual(merge_survivors([-3] + [1] * n, [-2, 5]), [-3, -2, 5])

    def test_tie_after_several_wins_stops_there(self):
        # -4 beats 1 and 3, ties with the second 4, and must spare the first 4.
        values = [4, 4, 3, 1, -4]
        for solve in BASE_VERSIONS:
            self.assertEqual(solve(values), [4], solve.__name__)
        self.assertEqual(destroyed_by(values), [None, 4, 4, 4, 1])
        self.assertEqual(merge_survivors([4, 4, 3, 1], [-4]), [4])

    def test_text_digits_are_rejected(self):
        for bad in ("\u0665", "5", "-5"):
            for solve in (asteroid_collision, in_place, streamed, destroyed_by):
                with self.assertRaises(ValueError):
                    solve([5, bad])

    def test_merge_order_does_not_matter(self):
        rng = random.Random(420)
        for _ in range(300):
            parts = [[rng.choice([-1, 1]) * rng.randint(1, 5) for _ in range(6)]
                     for _ in range(3)]
            a, b, c = (asteroid_collision(part) for part in parts)
            one = merge_survivors(merge_survivors(a, b), c)
            two = merge_survivors(a, merge_survivors(b, c))
            self.assertEqual(one, two)
            self.assertEqual(one, brute(sum(parts, []), rng)[0])


if __name__ == "__main__":
    unittest.main()
