"""Tests for t018. Everything under test comes from the module solution."""

import os
import random
import subprocess
import sys
import tracemalloc
import unittest

from solution import (
    map_split,
    partition_for,
    reduce_key,
    top_k_distinct_per_key,
    top_k_in_rounds,
    top_k_items_per_key,
    top_k_per_key,
    top_k_with_sql,
)

SPLITS = [
    [("a", 5), ("b", 2), ("a", 9), ("a", 1)],
    [("a", 7), ("b", 8), ("c", 4)],
    [("a", 9), ("b", 2)],
]
BAD_COUNTS = [0, -1, 1.0, True, None, "2"]
BAD_RECORDS = [
    ("a",), ("a", 1, 2), "ab", None, (1, 2), (None, 2),
    ("a", "2"), ("a", None), ("a", float("nan")), ("a", True),
]


def brute(splits, k, distinct=False):
    """Collect everything, sort everything, then cut."""
    groups = {}
    for split in splits:
        for key, value in split:
            groups.setdefault(key, []).append(value)
    return {
        key: sorted(set(v) if distinct else v, reverse=True)[:k]
        for key, v in groups.items()
    }


def random_splits(rng):
    keys = ["", "a", "b", "key", "\u00e9"]
    high = rng.choice([2, 10, 1000])
    return [
        [(rng.choice(keys), rng.randint(-high, high))
         for _ in range(rng.randint(0, 25))]
        for _ in range(rng.randint(0, 9))
    ]


class BaseTests(unittest.TestCase):
    def test_question_examples(self):
        self.assertEqual(
            top_k_per_key(SPLITS, 2), {"a": [9, 9], "b": [8, 2], "c": [4]})
        self.assertEqual(
            top_k_per_key(SPLITS, 1), {"a": [9], "b": [8], "c": [4]})
        self.assertEqual(
            top_k_per_key(SPLITS, 10),
            {"a": [9, 9, 7, 5, 1], "b": [8, 2, 2], "c": [4]})
        self.assertEqual(
            top_k_per_key([[("x", -5), ("x", -2), ("x", -9)]], 2),
            {"x": [-2, -5]})
        self.assertEqual(top_k_per_key([[], []], 3), {})
        self.assertEqual(
            sorted(map_split(SPLITS[0], 2)), [("a", 5), ("a", 9), ("b", 2)])
        self.assertEqual(reduce_key([5, 9, 7, 9], 2), [9, 9])

    def test_empty_inputs(self):
        self.assertEqual(top_k_per_key([], 1), {})
        self.assertEqual(map_split([], 1), [])
        self.assertEqual(reduce_key([], 1), [])

    def test_reading_once_is_enough(self):
        splits = (iter(split) for split in SPLITS)
        self.assertEqual(top_k_per_key(splits, 2, 3), brute(SPLITS, 2))
        self.assertEqual(reduce_key(iter([1, 3, 2]), 2), [3, 2])

    def test_reducer_accepts_values_that_no_map_task_trimmed(self):
        self.assertEqual(reduce_key(range(1000), 3), [999, 998, 997])

    def test_map_output_is_exactly_what_can_matter(self):
        split = [("hot", v) for v in range(500)] + [("cold", 1)]
        self.assertEqual(
            sorted(map_split(split, 3)),
            [("cold", 1), ("hot", 497), ("hot", 498), ("hot", 499)])
        self.assertEqual(sorted(map_split([("a", 4)] * 5, 3)), [("a", 4)] * 3)

    def test_input_is_not_changed(self):
        split = [("a", 1), ("a", 3), ("a", 2)]
        top_k_per_key([split], 1)
        self.assertEqual(split, [("a", 1), ("a", 3), ("a", 2)])

    def test_number_types(self):
        big = 2 ** 70
        inf = float("inf")
        split = [("a", big), ("a", inf), ("a", 0.5), ("a", -inf), ("a", big + 1)]
        self.assertEqual(top_k_per_key([split], 3), {"a": [inf, big + 1, big]})

    def test_keys_are_compared_exactly(self):
        split = [("a", 1), ("A", 2), ("a ", 3), ("\u00e9", 4), ("e\u0301", 5)]
        self.assertEqual(top_k_per_key([split], 1, 4),
                         {key: [value] for key, value in split})

    def test_bad_input(self):
        for bad in BAD_COUNTS:
            with self.subTest(count=bad):
                with self.assertRaises(ValueError):
                    top_k_per_key([], bad)
                with self.assertRaises(ValueError):
                    top_k_per_key([], 1, bad)
                with self.assertRaises(ValueError):
                    map_split([], bad)
                with self.assertRaises(ValueError):
                    reduce_key([], bad)
                with self.assertRaises(ValueError):
                    partition_for("a", bad)
        for bad in BAD_RECORDS:
            with self.subTest(record=bad):
                with self.assertRaises(ValueError):
                    map_split([bad], 1)
                with self.assertRaises(ValueError):
                    top_k_per_key([[("a", 9)], [("a", 8), bad]], 1)
        for bad in (float("nan"), "1", None, True):
            with self.assertRaises(ValueError):
                reduce_key([5, bad], 1)
        with self.assertRaises(ValueError):
            partition_for(7, 2)

    def test_random(self):
        rng = random.Random(18)
        for _ in range(600):
            splits = random_splits(rng)
            k = rng.randint(1, 8)
            expected = brute(splits, k)
            self.assertEqual(
                top_k_per_key(splits, k, rng.randint(1, 6)), expected)
            for split in splits:
                sent = brute([split], k)
                self.assertEqual(
                    sorted(map_split(split, k)),
                    sorted((key, v) for key, vs in sent.items() for v in vs))


class PartitionTests(unittest.TestCase):
    def test_range_and_use_of_every_reducer(self):
        for count in (1, 2, 7):
            owners = {partition_for(f"key{i}", count) for i in range(500)}
            self.assertEqual(owners, set(range(count)))

    def test_same_owner_in_every_process(self):
        code = ("from solution import partition_for\n"
                "print([partition_for(f'key{i}', 97) for i in range(50)])")
        here = os.path.dirname(os.path.abspath(__file__))
        outputs = set()
        for seed in ("1", "2"):
            env = dict(os.environ, PYTHONHASHSEED=seed,
                       PYTHONDONTWRITEBYTECODE="1")
            outputs.add(subprocess.run(
                [sys.executable, "-c", code], cwd=here, env=env, check=True,
                capture_output=True, text=True).stdout)
        self.assertEqual(len(outputs), 1)


class DistinctTests(unittest.TestCase):
    def test_question_example(self):
        self.assertEqual(top_k_distinct_per_key(SPLITS, 2),
                         {"a": [9, 7], "b": [8, 2], "c": [4]})

    def test_repeats_inside_one_split(self):
        self.assertEqual(
            top_k_distinct_per_key([[("a", 9), ("a", 9), ("a", 9), ("a", 1)]], 2),
            {"a": [9, 1]})

    def test_value_that_was_pushed_out_does_not_return(self):
        split = [("a", v) for v in (1, 2, 3, 1, 2, 4, 2, 3, 1)]
        self.assertEqual(top_k_distinct_per_key([split, split], 2), {"a": [4, 3]})

    def test_a_long_split_is_not_stored(self):
        # One split may not fit in memory, so only k values per key may stay.
        def records(count):
            return (("hot", i * 7919 % 100_003) for i in range(count))

        for run in (lambda: top_k_distinct_per_key([records(100_000)], 3),
                    lambda: top_k_per_key([records(100_000)], 3)):
            tracemalloc.start()
            try:
                answer = run()
                peak = tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
            self.assertEqual(answer, brute([records(100_000)], 3))
            self.assertLess(peak, 200_000)

    def test_equal_int_and_float_count_once(self):
        self.assertEqual(
            top_k_distinct_per_key([[("a", 1)], [("a", 1.0), ("a", 0)]], 2),
            {"a": [1, 0]})

    def test_bad_input_and_empty(self):
        self.assertEqual(top_k_distinct_per_key([], 1), {})
        for bad in BAD_COUNTS:
            with self.assertRaises(ValueError):
                top_k_distinct_per_key([], bad)
        for bad in BAD_RECORDS:
            with self.assertRaises(ValueError):
                top_k_distinct_per_key([[bad]], 1)

    def test_random(self):
        rng = random.Random(181)
        for _ in range(500):
            splits, k = random_splits(rng), rng.randint(1, 8)
            self.assertEqual(
                top_k_distinct_per_key(splits, k), brute(splits, k, True))


class ItemTests(unittest.TestCase):
    def test_question_example(self):
        splits = [[("a", 9, "pear"), ("a", 5, "fig")],
                  [("a", 9, "apple"), ("a", 9, "plum")]]
        self.assertEqual(top_k_items_per_key(splits, 2),
                         {"a": [(9, "apple"), (9, "pear")]})

    def test_prefix_and_repeated_items(self):
        splits = [[("a", 1, "ab"), ("a", 1, "a")], [("a", 1, ""), ("a", 1, "a")]]
        self.assertEqual(top_k_items_per_key(splits, 3),
                         {"a": [(1, ""), (1, "a"), (1, "a")]})

    def test_bad_input_and_empty(self):
        self.assertEqual(top_k_items_per_key([[]], 1), {})
        for bad in BAD_COUNTS:
            with self.assertRaises(ValueError):
                top_k_items_per_key([], bad)
        for bad in [("a", 1), (1, 1, "x"), ("a", "1", "x"), ("a", 1, 2),
                    ("a", float("nan"), "x")]:
            with self.assertRaises(ValueError):
                top_k_items_per_key([[bad]], 1)

    def test_random(self):
        rng = random.Random(182)
        for _ in range(500):
            splits = [
                [(rng.choice("xy"), rng.randint(0, 3),
                  "".join(rng.choices("ab", k=rng.randint(0, 3))))
                 for _ in range(rng.randint(0, 12))]
                for _ in range(rng.randint(0, 5))]
            k = rng.randint(1, 6)
            groups = {}
            for key, score, item in (r for split in splits for r in split):
                groups.setdefault(key, []).append((score, item))
            expected = {key: sorted(v, key=lambda p: (-p[0], p[1]))[:k]
                        for key, v in groups.items()}
            self.assertEqual(top_k_items_per_key(splits, k), expected)


class RoundsTests(unittest.TestCase):
    def test_question_example(self):
        self.assertEqual(top_k_in_rounds(SPLITS, 2, 2),
                         ({"a": [9, 9], "b": [8, 2], "c": [4]}, 2))

    def test_round_counts(self):
        cases = [(0, 2, 0), (1, 2, 0), (2, 2, 1), (3, 2, 2), (4, 2, 2),
                 (5, 2, 3), (9, 3, 2), (10, 3, 3), (10, 10, 1), (11, 10, 2)]
        for count, fan_in, rounds in cases:
            with self.subTest(count=count, fan_in=fan_in):
                splits = [[("a", i)] for i in range(count)]
                answer, used = top_k_in_rounds(splits, 2, fan_in)
                self.assertEqual(used, rounds)
                self.assertEqual(answer, brute(splits, 2))

    def test_single_split_is_ordered(self):
        self.assertEqual(top_k_in_rounds([[("a", 1), ("a", 3), ("a", 2)]], 3, 2),
                         ({"a": [3, 2, 1]}, 0))

    def test_empty_splits_count(self):
        self.assertEqual(top_k_in_rounds([[], [], []], 1, 2), ({}, 2))

    def test_bad_input(self):
        for bad in BAD_COUNTS:
            with self.assertRaises(ValueError):
                top_k_in_rounds([], bad, 2)
        for bad in BAD_COUNTS + [1]:
            with self.assertRaises(ValueError):
                top_k_in_rounds([], 1, bad)
        for bad in BAD_RECORDS:
            with self.assertRaises(ValueError):
                top_k_in_rounds([[bad]], 1, 2)

    def test_random(self):
        rng = random.Random(183)
        for _ in range(300):
            splits, k = random_splits(rng), rng.randint(1, 6)
            self.assertEqual(top_k_in_rounds(splits, k, rng.randint(2, 4))[0],
                             brute(splits, k))


class SqlTests(unittest.TestCase):
    def test_question_example(self):
        records = [record for split in SPLITS for record in split]
        self.assertEqual(top_k_with_sql(records, 2),
                         {"a": [9, 9], "b": [8, 2], "c": [4]})

    def test_limits_and_empty(self):
        top, low = 2 ** 63 - 1, -(2 ** 63)
        self.assertEqual(top_k_with_sql([("a", low), ("a", top)], 2 ** 80),
                         {"a": [top, low]})
        self.assertEqual(top_k_with_sql([], 1), {})
        for value in (top + 1, low - 1):
            with self.assertRaises(ValueError):
                top_k_with_sql([("a", value)], 1)

    def test_unusual_keys_and_mixed_numbers(self):
        big = 2 ** 53
        records = [("", 1), ("a\0b", 2), ("a", 3), ("a\0c", 4), ("A", 5),
                   ("n", big), ("n", big + 1), ("n", float(big) + 2), ("n", 0.5)]
        self.assertEqual(top_k_with_sql(records, 3), brute([records], 3))
        self.assertEqual(top_k_per_key([records], 3, 5), brute([records], 3))

    def test_bad_input(self):
        for bad in BAD_COUNTS:
            with self.assertRaises(ValueError):
                top_k_with_sql([], bad)
        for bad in BAD_RECORDS:
            with self.assertRaises(ValueError):
                top_k_with_sql([bad], 1)

    def test_random(self):
        rng = random.Random(184)
        for _ in range(200):
            splits, k = random_splits(rng), rng.randint(1, 6)
            records = [record for split in splits for record in split]
            self.assertEqual(top_k_with_sql(records, k), brute(splits, k))


if __name__ == "__main__":
    unittest.main()
