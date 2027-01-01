import json
import math
import random
import unittest
from collections import Counter
from fractions import Fraction

from solution import (
    ClassBalancedSampler,
    NoRepeatSampler,
    TemperedSampler,
    balanced_batch,
    class_probabilities,
    correction_weights,
    draw_each_once,
    load_buckets,
    pick_from_shards,
    pick_from_stream,
    row_weights,
    stratified_sample,
    summarize_shard,
    uniform_sample,
)

BAD_BUCKETS = [
    {}, {"a": []}, {"a": [], "b": []},        # nothing to draw
    {"a": "text"}, {"a": None}, {"a": {"x": 1}}, {"a": 3},
    {1: ["x"]}, {None: ["x"]},
    [["a", [1]]], None, "abc",
]


def ticket_table(buckets):
    """Brute force: a list of equally likely tickets, with one pair on each ticket."""
    rows = {label: ex for label, ex in buckets.items() if len(ex) > 0}
    per_class = math.lcm(*(len(ex) for ex in rows.values()))
    return [(label, x) for label, ex in rows.items()
            for x in ex for _ in range(per_class // len(ex))]


def exact_probabilities(buckets):
    table = ticket_table(buckets)
    return {pair: Fraction(n, len(table)) for pair, n in Counter(table).items()}


def random_buckets(rng, max_classes=5, max_size=6):
    """Random buckets with unique integer examples. At least one class is not empty."""
    while True:
        buckets, next_id = {}, 0
        for c in range(rng.randint(1, max_classes)):
            size = rng.randint(0, max_size)
            buckets[f"k{c}"] = list(range(next_id, next_id + size))
            next_id += size
        if next_id:
            return buckets


class SamplingTestCase(unittest.TestCase):
    def assert_matches(self, draws, expected):
        """Every frequency must lie within six standard deviations of its mean."""
        n, counts = len(draws), Counter(draws)
        self.assertLessEqual(set(counts), set(expected), "an unexpected result was drawn")
        for item, p in expected.items():
            p = float(p)
            slack = 6 * math.sqrt(n * p * (1 - p)) + 1e-6
            self.assertLessEqual(abs(counts[item] - n * p), slack, f"{item}: {counts[item]} of {n}")


class StratifiedSampleTest(SamplingTestCase):
    def test_source_shape(self):
        training = {"cat": ["c1", "c2", "c3", "c4"], "dog": ["d1"], "fox": ["f1", "f2"]}
        rng = random.Random(30)
        draws = [stratified_sample(training, rng) for _ in range(30_000)]
        self.assert_matches(draws, exact_probabilities(training))
        self.assert_matches([label for label, _ in draws],
                            {label: Fraction(1, 3) for label in training})

    def test_example_imbalanced(self):
        training = {"cat": ["c1", "c2", "c3", "c4"], "dog": ["d1"]}
        rng = random.Random(31)
        expected = {("cat", f"c{i}"): Fraction(1, 8) for i in range(1, 5)}
        expected[("dog", "d1")] = Fraction(1, 2)
        self.assert_matches([stratified_sample(training, rng) for _ in range(20_000)], expected)
        flat = {("cat", f"c{i}"): Fraction(1, 5) for i in range(1, 5)}
        flat[("dog", "d1")] = Fraction(1, 5)
        self.assert_matches([uniform_sample(training, rng) for _ in range(20_000)], flat)

    def test_empty_classes_are_skipped(self):
        training = {"p": [], "a": [1, 2], "b": [], "c": (3,), "q": []}
        rng = random.Random(32)
        for function, c_share in ((stratified_sample, Fraction(1, 2)), (uniform_sample, Fraction(1, 3))):
            with self.subTest(function=function.__name__):
                rest = (1 - c_share) / 2
                self.assert_matches([function(training, rng) for _ in range(15_000)],
                                    {("a", 1): rest, ("a", 2): rest, ("c", 3): c_share})

    def test_one_example_against_a_huge_class(self):
        training = {"big": list(range(5_000)), "tiny": ["t"]}
        rng = random.Random(39)
        tiny = [sum(function(training, rng)[0] == "tiny" for _ in range(10_000))
                for function in (stratified_sample, uniform_sample)]
        self.assertLess(abs(tiny[0] - 5_000), 300)  # six standard deviations
        self.assertLess(tiny[1], 20)                # the mean is 2

    def test_single_example_works_without_a_seed(self):
        example = {"id": 7}
        for function in (stratified_sample, uniform_sample):
            label, drawn = function({"only": [example]})
            self.assertEqual(label, "only")
            self.assertIs(drawn, example)

    def test_same_seed_same_result_and_input_unchanged(self):
        training = {"a": list(range(50)), "b": list(range(50))}
        for function in (stratified_sample, uniform_sample):
            runs = [[function(training, rng) for _ in range(20)]
                    for rng in (random.Random(33), random.Random(33))]
            self.assertEqual(runs[0], runs[1])
        self.assertEqual(training, {"a": list(range(50)), "b": list(range(50))})

    def test_random_buckets_against_brute_force(self):
        rng = random.Random(34)
        for case in range(25):
            training = random_buckets(rng)
            pairs = [(label, x) for label, rows in training.items() for x in rows]
            with self.subTest(case=case, training=training):
                self.assert_matches([stratified_sample(training, rng) for _ in range(3_000)],
                                    exact_probabilities(training))
                self.assert_matches([uniform_sample(training, rng) for _ in range(3_000)],
                                    {pair: Fraction(1, len(pairs)) for pair in pairs})


class LoadBucketsTest(unittest.TestCase):
    def test_valid(self):
        text = '{"cat": ["c1", {"id": [1, null]}], "": [2.5], "dog": []}'
        self.assertEqual(load_buckets(text), {"cat": ["c1", {"id": [1, None]}], "": [2.5], "dog": []})
        self.assertEqual(list(load_buckets(text)), ["cat", "", "dog"])

    def test_non_ascii_label(self):
        self.assertEqual(load_buckets('{"\\u732b": [1], "é": [2]}'), {"猫": [1], "é": [2]})

    def test_empty_object(self):
        self.assertEqual(load_buckets("{}"), {})

    def test_invalid(self):
        for text in ["", "{", '{"a": [1,]}', "[]", "[1, 2]", "3", "null", '"a"',
                     '{"a": "text"}', '{"a": null}', '{"a": {"b": [1]}}', '{"a": [1], "b": 2}',
                     None, 5, ["a"], {"a": [1]}]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                load_buckets(text)

    def test_repeated_key(self):
        for text in ['{"a": [1], "a": [2]}', '{"a": [{"x": 1, "x": 2}]}']:
            with self.subTest(text=text), self.assertRaises(ValueError):
                load_buckets(text)
        # The same key in two different objects is fine.
        self.assertEqual(load_buckets('{"a": [{"x": 1}, {"x": 2}]}'), {"a": [{"x": 1}, {"x": 2}]})

    def test_constants_that_json_does_not_allow(self):
        for word in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(word=word), self.assertRaises(ValueError):
                load_buckets('{"a": [' + word + "]}")
        self.assertEqual(load_buckets('{"a": ["NaN"]}'), {"a": ["NaN"]})

    def test_deep_nesting(self):
        with self.assertRaises(ValueError):
            load_buckets('{"a": ' + "[" * 200_000 + "]" * 200_000 + "}")


class ClassBalancedSamplerTest(SamplingTestCase):
    def test_example_imbalanced(self):
        buckets = load_buckets('{"cat": ["c1", "c2", "c3", "c4"], "dog": ["d1"]}')
        expected = {("cat", f"c{i}"): Fraction(1, 8) for i in range(1, 5)}
        expected[("dog", "d1")] = Fraction(1, 2)
        self.assertEqual(exact_probabilities(buckets), expected)
        self.assert_matches(ClassBalancedSampler(buckets, random.Random(1)).sample_batch(40_000), expected)

    def test_example_equal_entries(self):
        sampler = ClassBalancedSampler({"spam": ["x", "x", "y"]}, random.Random(2))
        self.assert_matches(sampler.sample_batch(20_000),
                            {("spam", "x"): Fraction(2, 3), ("spam", "y"): Fraction(1, 3)})

    def test_example_empty_class(self):
        sampler = ClassBalancedSampler({"a": [1, 2], "b": [], "c": [3]}, random.Random(3))
        self.assertEqual(sampler.labels, ["a", "c"])
        self.assertEqual(sampler.empty_labels, ["b"])
        self.assert_matches(sampler.sample_batch(20_000),
                            {("a", 1): Fraction(1, 4), ("a", 2): Fraction(1, 4), ("c", 3): Fraction(1, 2)})

    def test_empty_class_at_either_end(self):
        sampler = ClassBalancedSampler({"p": [], "a": [1], "b": [2], "q": []}, random.Random(4))
        self.assertEqual(sampler.empty_labels, ["p", "q"])
        self.assert_matches(sampler.sample_batch(5_000), {("a", 1): Fraction(1, 2), ("b", 2): Fraction(1, 2)})

    def test_example_single(self):
        sampler = ClassBalancedSampler(json.loads('{"only": [{"id": 7}]}'))
        for _ in range(20):
            self.assertEqual(sampler.sample(), ("only", {"id": 7}))

    def test_falsy_examples_count(self):
        sampler = ClassBalancedSampler({"": [None, 0, ""]}, random.Random(5))
        self.assert_matches(sampler.sample_batch(9_000),
                            {("", None): Fraction(1, 3), ("", 0): Fraction(1, 3), ("", ""): Fraction(1, 3)})

    def test_requests_are_independent(self):
        sampler = ClassBalancedSampler({"a": [0], "b": [1]}, random.Random(6))
        draws = [sampler.sample()[0] for _ in range(20_000)]
        pairs = list(zip(draws[::2], draws[1::2]))
        self.assert_matches(pairs, {(x, y): Fraction(1, 4) for x in "ab" for y in "ab"})

    def test_random_buckets_against_brute_force(self):
        rng = random.Random(7)
        for case in range(60):
            buckets = random_buckets(rng)
            with self.subTest(case=case, buckets=buckets):
                sampler = ClassBalancedSampler(buckets, random.Random(case))
                self.assert_matches(sampler.sample_batch(4_000), exact_probabilities(buckets))

    def test_same_seed_same_results(self):
        buckets = {"a": list(range(50)), "b": list(range(50))}
        runs = [ClassBalancedSampler(buckets, random.Random(s)).sample_batch(30) for s in (8, 8, 9)]
        self.assertEqual(runs[0], runs[1])
        self.assertNotEqual(runs[0], runs[2])

    def test_input_changes_have_no_effect(self):
        buckets = {"a": [1], "b": [2]}
        sampler = ClassBalancedSampler(buckets, random.Random(10))
        buckets["a"].append(99)
        buckets["b"].clear()
        buckets["c"] = [3]
        self.assertEqual(set(sampler.sample_batch(500)), {("a", 1), ("b", 2)})

    def test_editing_the_label_lists_has_no_effect(self):
        sampler = ClassBalancedSampler({"b": [2], "a": [1], "c": []}, random.Random(25))
        sampler.labels.sort()
        self.assertEqual(set(sampler.sample_batch(200)), {("a", 1), ("b", 2)})
        sampler.labels.clear()
        sampler.empty_labels.clear()
        self.assertEqual(set(sampler.sample_batch(200)), {("a", 1), ("b", 2)})

    def test_example_is_not_copied(self):
        example = {"id": 1}
        self.assertIs(ClassBalancedSampler({"a": (example,)}).sample()[1], example)

    def test_batch_sizes(self):
        sampler = ClassBalancedSampler({"a": [1]})
        self.assertEqual(sampler.sample_batch(0), [])
        self.assertEqual(sampler.sample_batch(3), [("a", 1)] * 3)
        for size in (-1, 1.5, "2", None, True):
            with self.subTest(size=size), self.assertRaises(ValueError):
                sampler.sample_batch(size)

    def test_large_input_is_fast(self):
        buckets = {f"k{c}": list(range(10)) for c in range(9_999)}
        buckets["big"] = list(range(10_000))
        draws = ClassBalancedSampler(buckets, random.Random(11)).sample_batch(100_000)
        self.assertEqual(len(draws), 100_000)
        self.assertLess(sum(label == "big" for label, _ in draws), 60)  # the mean is 10


class BadBucketsTest(unittest.TestCase):
    def test_every_function_rejects_bad_buckets(self):
        functions = {
            "stratified_sample": stratified_sample,
            "uniform_sample": uniform_sample,
            "ClassBalancedSampler": ClassBalancedSampler,
            "balanced_batch": lambda b: balanced_batch(b, 2),
            "NoRepeatSampler": NoRepeatSampler,
            "draw_each_once": draw_each_once,  # must raise before the first step
            "class_probabilities": lambda b: class_probabilities(b, 0.5),
            "TemperedSampler": lambda b: TemperedSampler(b, 0.5),
            "correction_weights": correction_weights,
        }
        for name, function in functions.items():
            for buckets in BAD_BUCKETS:
                with self.subTest(function=name, buckets=buckets), self.assertRaises(ValueError):
                    function(buckets)


class BalancedBatchTest(SamplingTestCase):
    def test_counts_differ_by_at_most_one(self):
        rng = random.Random(12)
        for case in range(300):
            buckets, size = random_buckets(rng), rng.randint(0, 17)
            with self.subTest(case=case, buckets=buckets, size=size):
                batch = balanced_batch(buckets, size, rng)
                self.assertEqual(len(batch), size)
                labels = [label for label, rows in buckets.items() if rows]
                counts = Counter(label for label, _ in batch)
                per_class = [counts[label] for label in labels]
                self.assertEqual(sum(per_class), size)
                self.assertLessEqual(max(per_class) - min(per_class), 1)
                for label, example in batch:
                    self.assertIn(example, buckets[label])

    def test_every_position_is_balanced(self):
        rng = random.Random(13)
        buckets = {"a": [1, 2, 3], "b": [4], "c": [5, 6]}
        expected = exact_probabilities(buckets)
        batches = [balanced_batch(buckets, 5, rng) for _ in range(8_000)]
        for position in range(5):
            with self.subTest(position=position):
                self.assert_matches([b[position] for b in batches], expected)

    def test_extra_place_is_random(self):
        rng = random.Random(14)
        draws = [balanced_batch({"a": [1], "b": [2], "c": [3]}, 1, rng)[0][0] for _ in range(6_000)]
        self.assert_matches(draws, {x: Fraction(1, 3) for x in "abc"})

    def test_bad_size(self):
        for size in (-1, 2.0, None, False):
            with self.subTest(size=size), self.assertRaises(ValueError):
                balanced_batch({"a": [1]}, size)


class NoRepeatSamplerTest(SamplingTestCase):
    def test_each_pass_covers_the_class(self):
        rng = random.Random(15)
        for case in range(60):
            buckets = random_buckets(rng)
            sampler = NoRepeatSampler(buckets, rng)
            drawn = {label: [] for label in buckets}
            for _ in range(200):
                label, example = sampler.sample()
                drawn[label].append(example)
            for label, rows in buckets.items():
                for start in range(0, len(drawn[label]), len(rows) or 1):
                    part = drawn[label][start:start + len(rows)]
                    with self.subTest(case=case, label=label, start=start):
                        self.assertEqual(len(set(part)), len(part))
                        self.assertLessEqual(set(part), set(rows))

    def test_class_stays_uniform(self):
        sampler = NoRepeatSampler({"a": list(range(9)), "b": [9], "c": []}, random.Random(16))
        expected = {("a", i): Fraction(1, 18) for i in range(9)}
        expected[("b", 9)] = Fraction(1, 2)
        self.assert_matches([sampler.sample() for _ in range(20_000)], expected)

    def test_order_within_a_pass_is_random(self):
        rng = random.Random(17)
        orders = []
        for _ in range(6_000):
            sampler = NoRepeatSampler({"a": [1, 2, 3]}, rng)
            orders.append(tuple(sampler.sample()[1] for _ in range(3)))
        self.assert_matches(orders, {(x, y, z): Fraction(1, 6) for x in (1, 2, 3) for y in (1, 2, 3)
                                     for z in (1, 2, 3) if len({x, y, z}) == 3})

    def test_input_is_not_changed(self):
        buckets = {"a": [1, 2], "b": [3]}
        sampler = NoRepeatSampler(buckets, random.Random(18))
        for _ in range(20):
            sampler.sample()
        self.assertEqual(buckets, {"a": [1, 2], "b": [3]})


class DrawEachOnceTest(SamplingTestCase):
    def test_every_pair_once(self):
        rng = random.Random(19)
        for case in range(300):
            buckets = random_buckets(rng)
            before = {label: list(rows) for label, rows in buckets.items()}
            with self.subTest(case=case, buckets=buckets):
                pairs = [(label, x) for label, rows in buckets.items() for x in rows]
                self.assertEqual(sorted(draw_each_once(buckets, rng)), sorted(pairs))
                self.assertEqual(buckets, before)

    def test_sequence_distribution(self):
        # a has two examples and b has one. The six orders do not have equal probability.
        rng = random.Random(20)
        orders = [tuple(x for _, x in draw_each_once({"a": [1, 2], "b": [3]}, rng)) for _ in range(16_000)]
        self.assert_matches(orders, {
            (3, 1, 2): Fraction(1, 4), (3, 2, 1): Fraction(1, 4),
            (1, 3, 2): Fraction(1, 8), (2, 3, 1): Fraction(1, 8),
            (1, 2, 3): Fraction(1, 8), (2, 1, 3): Fraction(1, 8),
        })


class TemperedTest(SamplingTestCase):
    def test_probabilities(self):
        buckets = {"a": [0] * 9, "e": [], "b": [0]}
        for alpha, a in ((0, 1 / 2), (0.5, 3 / 4), (1, 9 / 10)):
            with self.subTest(alpha=alpha):
                result = class_probabilities(buckets, alpha)
                self.assertEqual(list(result), ["a", "b"])
                self.assertAlmostEqual(result["a"], a)
                self.assertAlmostEqual(result["b"], 1 - a)

    def test_sampler(self):
        buckets = {"a": list(range(9)), "e": [], "b": [9]}
        for alpha, a in ((0, 1 / 2), (0.5, 3 / 4), (1, 9 / 10)):
            with self.subTest(alpha=alpha):
                sampler = TemperedSampler(buckets, alpha, random.Random(21))
                expected = {("a", i): a / 9 for i in range(9)}
                expected[("b", 9)] = 1 - a
                self.assert_matches([sampler.sample() for _ in range(20_000)], expected)

    def test_bad_alpha(self):
        for alpha in (-0.01, 1.01, math.nan, math.inf, True, "0.5", None):
            with self.subTest(alpha=alpha):
                with self.assertRaises(ValueError):
                    class_probabilities({"a": [1]}, alpha)
                with self.assertRaises(ValueError):
                    TemperedSampler({"a": [1]}, alpha)


class RowWeightsTest(unittest.TestCase):
    def test_small(self):
        self.assertEqual(row_weights(["a", "b", "a", "a", "a"]), [1 / 8, 1 / 2, 1 / 8, 1 / 8, 1 / 8])
        self.assertEqual(row_weights(["x"]), [1.0])

    def test_random_against_brute_force(self):
        rng = random.Random(22)
        for case in range(200):
            buckets = random_buckets(rng)
            rows = [(label, x) for label, ex in buckets.items() for x in ex]
            rng.shuffle(rows)
            weights = row_weights([label for label, _ in rows])
            expected = exact_probabilities(buckets)
            with self.subTest(case=case):
                self.assertEqual(len(weights), len(rows))
                self.assertAlmostEqual(math.fsum(weights), 1.0)
                for row, weight in zip(rows, weights):
                    self.assertAlmostEqual(weight, float(expected[row]))

    def test_invalid(self):
        for labels in ([], "ab", ["a", 1], [None]):
            with self.subTest(labels=labels), self.assertRaises(ValueError):
                row_weights(labels)


class StreamTest(SamplingTestCase):
    def test_distribution_for_any_order(self):
        buckets = {"a": [1, 2, 3, 4], "b": [5], "c": [6, 7]}
        records = [(label, x) for label, rows in buckets.items() for x in rows]
        rng = random.Random(23)
        for name, order in (("grouped", records), ("reversed", records[::-1]),
                            ("mixed", records[::2] + records[1::2])):
            with self.subTest(order=name):
                draws = [pick_from_stream(iter(order), rng) for _ in range(12_000)]
                self.assert_matches(draws, exact_probabilities(buckets))

    def test_none_and_unhashable_examples(self):
        self.assertEqual(pick_from_stream([("a", None)]), ("a", None))
        self.assertEqual(pick_from_stream([["a", {"id": 1}]]), ("a", {"id": 1}))

    def test_invalid(self):
        for records in ([], [("a",)], [("a", 1, 2)], ["ab"], [(1, "x")], [("a", 1), None]):
            with self.subTest(records=records), self.assertRaises(ValueError):
                pick_from_stream(records)


class ShardTest(SamplingTestCase):
    def test_summary(self):
        summary = summarize_shard([("a", 1), ("b", 5), ("a", 1)], random.Random(35))
        self.assertEqual(summary, {"a": (2, 1), "b": (1, 5)})
        self.assertEqual(summarize_shard([]), {})
        for records in ([("a",)], ["ab"], [(1, "x")], [("a", 1), None]):
            with self.subTest(records=records), self.assertRaises(ValueError):
                summarize_shard(records)

    def test_held_example_is_uniform(self):
        rng = random.Random(36)
        draws = [summarize_shard([("a", i) for i in range(4)], rng)["a"] for _ in range(12_000)]
        self.assert_matches(draws, {(4, i): Fraction(1, 4) for i in range(4)})

    def test_shard_sizes_do_not_bias_the_result(self):
        # Example: one cat in the first shard, nine in the second, and a dog in the third.
        shards = [[("cat", 0)], [("cat", i) for i in range(1, 10)], [("dog", 10)], []]
        rng = random.Random(37)
        draws = [pick_from_shards([summarize_shard(s, rng) for s in shards], rng)
                 for _ in range(20_000)]
        expected = {("cat", i): Fraction(1, 20) for i in range(10)}
        expected[("dog", 10)] = Fraction(1, 2)
        self.assert_matches(draws, expected)

    def test_random_splits_against_brute_force(self):
        rng = random.Random(38)
        for case in range(12):
            buckets = random_buckets(rng, max_classes=3, max_size=5)
            shards = [[] for _ in range(rng.randint(1, 4))]
            for label, rows in buckets.items():
                for x in rows:
                    rng.choice(shards).append((label, x))
            with self.subTest(case=case, shards=shards):
                draws = [pick_from_shards((summarize_shard(s, rng) for s in shards), rng)
                         for _ in range(4_000)]
                self.assert_matches(draws, exact_probabilities(buckets))

    def test_lonely_record_does_not_win_half_of_its_class(self):
        # A uniform choice between the two shards would return -1 in half of the draws.
        rng = random.Random(40)
        large, small = [("cat", i) for i in range(200)], [("cat", -1)]
        hits = sum(pick_from_shards([summarize_shard(s, rng) for s in (small, large)], rng)[1] == -1
                   for _ in range(4_000))
        self.assertLess(hits, 50)  # the mean is about 20
        self.assertGreater(hits, 0)

    def test_nothing_to_draw(self):
        for summaries in ([], [{}], [{}, {}]):
            with self.subTest(summaries=summaries), self.assertRaises(ValueError):
                pick_from_shards(summaries)


class CorrectionWeightsTest(unittest.TestCase):
    def test_small(self):
        weights = correction_weights({"a": [0] * 9, "e": [], "b": [0]})
        self.assertEqual(list(weights), ["a", "b"])
        self.assertAlmostEqual(weights["a"], 1.8)
        self.assertAlmostEqual(weights["b"], 0.2)

    def test_expected_loss_matches_the_dataset_mean(self):
        rng = random.Random(24)
        for case in range(200):
            buckets = random_buckets(rng)
            table = ticket_table(buckets)
            loss = {pair: rng.uniform(0, 5) for pair in table}
            weights = correction_weights(buckets)
            balanced = math.fsum(weights[pair[0]] * loss[pair] for pair in table) / len(table)
            with self.subTest(case=case):
                self.assertAlmostEqual(balanced, math.fsum(loss.values()) / len(loss))


if __name__ == "__main__":
    unittest.main()
