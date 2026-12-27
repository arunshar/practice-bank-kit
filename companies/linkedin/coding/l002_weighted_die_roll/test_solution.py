import json
import math
import random
import unittest
from fractions import Fraction

from solution import (
    AdjustableSampler,
    IntegerWeightSampler,
    RepeatedDrawSampler,
    Sampler,
    StreamPicker,
    WeightedDie,
    WeightSampler,
    draw_counts,
    expected_rejection_proposals,
    exponential_from_uniform,
    faces_for_draws,
    gaussian_pair,
    point_in_disk,
    probabilities_from_logits,
    rejection_sample,
)

LAST_DRAW = math.nextafter(1.0, 0.0)  # the largest float below 1
BAD_WEIGHTS = [[], [-0.5, 1.5], [math.nan, 1.0], [math.inf], ["0.5", 0.5], [None], [True],
               [0.0, 0.0], [10**400]]


def scan_pick(weights, u):
    """Brute force in exact arithmetic: walk the shares from left to right."""
    exact = [Fraction(w) for w in weights]
    target = Fraction(u) * sum(exact)
    seen = Fraction(0)
    for i, w in enumerate(exact):
        seen += w
        if target < seen:
            return i
    raise AssertionError("unreachable for 0 <= u < 1")


class StatsCase(unittest.TestCase):
    def assert_rates(self, counts, probs):
        """Each count must lie within 5 standard deviations of its mean."""
        n = sum(counts)
        for i, p in enumerate(probs):
            slack = 5 * math.sqrt(n * p * (1 - p))
            self.assertLessEqual(abs(counts[i] - n * p), slack + 1e-6, (i, counts, probs))

    def tally(self, draw, size, n=20000):
        counts = [0] * size
        for _ in range(n):
            counts[draw()] += 1
        return counts


class TestBase(StatsCase):
    def parsed(self, text):
        return json.loads(text)

    def test_source_example_index(self):
        self.assertEqual(Sampler([0.1, 0.2, 0.3, 0.4]).pick(0.55), 2)

    def test_source_example_faces(self):
        die = WeightedDie([0.25, 0.5, 0.25])
        self.assertEqual([die.pick(u) for u in [0.0, 0.25, 0.74, 0.75]], [1, 2, 2, 3])

    def test_source_example_json(self):
        text = '{"probabilities": [0.25, 0.5, 0.25], "draws": [0.0, 0.25, 0.74, 0.75]}'
        self.assertEqual(self.parsed(faces_for_draws(text)), [1, 2, 2, 3])

    def test_json_edges(self):
        self.assertEqual(self.parsed(faces_for_draws('{"probabilities": [1], "draws": []}')), [])
        for text in ["", "[]", "{}", '{"probabilities": [1]}', '{"probabilities": [1], "draws": [1.0]}',
                     '{"probabilities": [NaN], "draws": []}', '{"probabilities": 1, "draws": []}']:
            with self.subTest(text=text), self.assertRaises(ValueError):
                faces_for_draws(text)

    def test_deeply_nested_json(self):
        with self.assertRaises(ValueError):
            faces_for_draws("[" * 200_000)

    def test_negative_zero_draw_skips_a_leading_zero_entry(self):
        for s in [Sampler([0.0, 1.0]), WeightSampler([0, 5]), AdjustableSampler([0, 5])]:
            self.assertEqual(s.pick(-0.0), 1)

    def test_single_category(self):
        for u in [0.0, 0.5, LAST_DRAW]:
            self.assertEqual(Sampler([1.0]).pick(u), 0)
        self.assertEqual(WeightedDie([1]).roll(), 1)

    def test_zero_entries_are_never_chosen(self):
        s = Sampler([0.0, 0.0, 0.5, 0.0, 0.5, 0.0])
        self.assertEqual([s.pick(u) for u in [0.0, 0.49, 0.5, LAST_DRAW]], [2, 2, 4, 4])

    def test_last_draw_stays_in_range_when_the_float_sum_is_below_one(self):
        probs = [0.1] * 10
        # Adding 0.1 ten times, one float at a time, gives 0.9999999999999999.
        running = 0.0
        for p in probs:
            running += p
        self.assertEqual(running, LAST_DRAW)
        self.assertEqual(Sampler(probs).pick(LAST_DRAW), 9)
        self.assertEqual(Sampler(probs + [0.0]).pick(LAST_DRAW), 9)

    def test_sum_tolerance(self):
        Sampler([0.5, 0.5 + 5e-10])
        Sampler([0.5, 0.5 - 5e-10])
        for last in [0.5 + 2e-9, 0.5 - 2e-9, 0.6, 0.0]:
            with self.subTest(last=last), self.assertRaises(ValueError):
                Sampler([0.5, last])

    def test_accepted_sum_is_rescaled(self):
        # The true sum is 1 - 8e-10, so the last sliver below 1 must still be covered.
        self.assertEqual(Sampler([0.5, 0.5 - 8e-10, 0.0]).pick(1 - 1e-10), 1)

    def test_invalid_probabilities(self):
        for probs in BAD_WEIGHTS + [[1e308, 1e308]]:
            with self.subTest(probs=probs):
                with self.assertRaises(ValueError):
                    Sampler(probs)
                with self.assertRaises(ValueError):
                    WeightedDie(probs)

    def test_invalid_draws(self):
        for u in [-1e-12, 1.0, 1.5, math.nan, math.inf, "0.5", None]:
            for picker in [Sampler([1.0]), WeightedDie([1.0]), WeightSampler([2]),
                           AdjustableSampler([2])]:
                with self.subTest(u=u, picker=type(picker).__name__), self.assertRaises(ValueError):
                    picker.pick(u)

    def test_input_list_may_change_later(self):
        probs = [0.5, 0.5]
        s = Sampler(probs)
        probs[0], probs[1] = 1.0, 0.0
        self.assertEqual(s.pick(0.75), 1)

    def test_rates(self):
        probs = [0.1, 0.0, 0.2, 0.3, 0.4]
        s = Sampler(probs, random.Random(1))
        self.assert_rates(self.tally(s.sample, 5), probs)
        d = WeightedDie(probs, random.Random(2))
        self.assert_rates(self.tally(lambda: d.roll() - 1, 5), probs)

    def test_large_input(self):
        n = 100_000
        rng = random.Random(3)
        s = Sampler([1 / n] * n)
        for _ in range(n):
            i = rng.randrange(n)
            self.assertEqual(s.pick((i + 0.5) / n), i)

    def test_random_against_scan(self):
        # Integer weights with a power-of-two sum give exact probabilities, so every
        # boundary can be tested without rounding.
        rng = random.Random(4)
        for _ in range(300):
            total = 2 ** rng.randint(0, 6)
            n = rng.randint(1, 10)
            weights = [0] * n
            for _ in range(total):
                weights[rng.randrange(n)] += 1
            probs = [w / total for w in weights]
            samplers = [Sampler(probs), WeightSampler(weights), AdjustableSampler(weights)]
            exact = IntegerWeightSampler(weights)
            for t in range(total):
                want = scan_pick(weights, t / total)
                self.assertEqual(exact.pick(t), want)
                for s in samplers:
                    self.assertEqual(s.pick(t / total), want)
                    self.assertEqual(s.pick((t + 0.999) / total), want)


class TestInputVariants(StatsCase):
    def test_logits(self):
        self.assertEqual(probabilities_from_logits([5.0, 5.0]), [0.5, 0.5])
        got = probabilities_from_logits([math.log(1), math.log(2), math.log(5)])
        for g, w in zip(got, [0.125, 0.25, 0.625]):
            self.assertAlmostEqual(g, w, places=12)

    def test_extreme_logits(self):
        got = probabilities_from_logits([1000.0, 1000.0, -1000.0])
        self.assertEqual(got, [0.5, 0.5, 0.0])
        self.assertEqual(probabilities_from_logits([-5000.0]), [1.0])
        self.assertEqual(probabilities_from_logits([-1e308, 1e308]), [0.0, 1.0])

    def test_masked_logits(self):
        self.assertEqual(probabilities_from_logits([-math.inf, 3, -math.inf]), [0.0, 1.0, 0.0])

    def test_invalid_logits(self):
        for logits in [[], [math.nan], [math.inf, 0.0], [-math.inf], ["1"], [True]]:
            with self.subTest(logits=logits), self.assertRaises(ValueError):
                probabilities_from_logits(logits)

    def test_many_logits_feed_the_sampler(self):
        rng = random.Random(5)
        Sampler(probabilities_from_logits([rng.gauss(0, 10) for _ in range(20000)])).sample()

    def test_weights_with_any_sum(self):
        s = WeightSampler([1, 0, 3])
        self.assertEqual([s.pick(u) for u in [0.0, 0.2499, 0.25, LAST_DRAW]], [0, 0, 2, 2])
        self.assertEqual(WeightSampler([1e-300, 3e-300]).pick(0.25), 1)

    def test_weights_whose_sum_overflows(self):
        s = WeightSampler([1e308] * 4)
        self.assertEqual([s.pick(u) for u in [0.0, 0.25, 0.5, 0.75]], [0, 1, 2, 3])
        self.assertAlmostEqual(expected_rejection_proposals([1e308] * 4), 1.0)
        self.assertAlmostEqual(RepeatedDrawSampler([1e308] * 4).probability_of(3), 0.25)

    def test_invalid_weights(self):
        for weights in BAD_WEIGHTS:
            for build in [WeightSampler, RepeatedDrawSampler, expected_rejection_proposals,
                          rejection_sample]:
                with self.subTest(weights=weights, build=build.__name__):
                    with self.assertRaises(ValueError):
                        build(weights)

    def test_integer_weights_are_exact(self):
        big = 10**17
        s = IntegerWeightSampler([big, 0, 1])
        self.assertEqual([s.pick(t) for t in [0, big - 1, big]], [0, 0, 2])
        # The float version cannot tell the last category apart from rounding error.
        self.assertEqual(WeightSampler([big, 0, 1]).pick(LAST_DRAW), 0)

    def test_integer_weight_errors(self):
        for weights in [[], [0], [-1, 2], [1.0], [True]]:
            with self.subTest(weights=weights), self.assertRaises(ValueError):
                IntegerWeightSampler(weights)
        for ticket in [-1, 3, 1.0, True]:
            with self.subTest(ticket=ticket), self.assertRaises(ValueError):
                IntegerWeightSampler([1, 2]).pick(ticket)

    def test_integer_rates(self):
        s = IntegerWeightSampler([1, 0, 3], random.Random(6))
        self.assert_rates(self.tally(s.sample, 3), [0.25, 0.0, 0.75])

    def test_draw_counts(self):
        probs = [0.5, 0.0, 0.2, 0.3]
        counts = draw_counts(probs, 20000, random.Random(7))
        self.assertEqual((len(counts), sum(counts)), (4, 20000))
        self.assert_rates(counts, probs)
        self.assertEqual(draw_counts([1.0], 0), [0])
        for bad in [-1, 1.5, True]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                draw_counts([1.0], bad)
        with self.assertRaises(ValueError):
            draw_counts([0.5], 1)


class TestFollowUps(StatsCase):
    def test_repeated_draw_probabilities(self):
        rng = random.Random(8)
        cases = [[1], [0, 5, 0], [1, 1, 1], [0.1, 0.2, 0.3, 0.4], [1e9, 1, 1, 0]]
        for _ in range(200):
            cases.append([rng.choice([0, rng.random(), 100 * rng.random()])
                          for _ in range(rng.randint(1, 12))] + [1])
        for weights in cases:
            s = RepeatedDrawSampler(weights)
            for i, w in enumerate(weights):
                got = s.probability_of(i)
                self.assertAlmostEqual(got, w / sum(weights), places=12)
                if w == 0:
                    self.assertEqual(got, 0.0)

    def test_smallest_positive_weights(self):
        tiny = 5e-324  # the smallest positive float, so any halving would round it
        self.assertEqual([WeightSampler([tiny] * 4).pick(u) for u in [0.0, 0.25, 0.5, 0.75]],
                         [0, 1, 2, 3])
        s = RepeatedDrawSampler([tiny, 0, tiny])
        self.assertEqual([s.probability_of(i) for i in range(3)], [0.5, 0.0, 0.5])
        self.assertEqual(expected_rejection_proposals([tiny] * 3), 1.0)

    def test_repeated_draw_rates(self):
        s = RepeatedDrawSampler([8, 0, 1, 1], random.Random(9))
        self.assert_rates(self.tally(s.sample, 4), [0.8, 0.0, 0.1, 0.1])

    def test_repeated_draw_index_errors(self):
        for i in [-1, 2, 0.0, True]:
            with self.subTest(i=i), self.assertRaises(ValueError):
                RepeatedDrawSampler([1, 1]).probability_of(i)

    def test_rejection_cost(self):
        self.assertAlmostEqual(expected_rejection_proposals([0.5, 0.25, 0.25]), 1.5)
        self.assertAlmostEqual(expected_rejection_proposals([1, 1, 1, 1]), 1.0)
        self.assertAlmostEqual(expected_rejection_proposals([0, 0, 7, 0]), 4.0)

    def test_rejection_draws(self):
        rng = random.Random(10)
        weights, n = [6, 0, 1, 1], 20000
        counts, proposals = [0] * 4, 0
        for _ in range(n):
            index, used = rejection_sample(weights, rng)
            self.assertGreaterEqual(used, 1)
            counts[index] += 1
            proposals += used
        self.assert_rates(counts, [0.75, 0.0, 0.125, 0.125])
        # The mean is 3 and the variance of a geometric count is (1 - p) / p^2 = 6.
        self.assertLess(abs(proposals / n - 3.0), 5 * math.sqrt(6 / n))

    def test_stream_rates(self):
        rng = random.Random(11)

        def one_pass():
            picker = StreamPicker(rng)
            for item, weight in enumerate([1, 0, 2, 5]):
                picker.add(item, weight)
            return picker.current()

        self.assert_rates(self.tally(one_pass, 4), [0.125, 0.0, 0.25, 0.625])

    def test_stream_edges(self):
        picker = StreamPicker(random.Random(12))
        with self.assertRaises(ValueError):
            picker.current()
        picker.add("zero", 0)
        with self.assertRaises(ValueError):
            picker.current()
        picker.add("tiny", 5e-324)  # the smallest positive float
        self.assertEqual(picker.current(), "tiny")
        for seed in range(30):
            alone = StreamPicker(random.Random(seed))
            alone.add("tiny", 5e-324)
            self.assertEqual(alone.current(), "tiny")
        for bad in [-1, math.nan, math.inf, "1", None]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                picker.add("bad", bad)
        self.assertEqual(picker.current(), "tiny")
        picker.add("big", 1.7e308)
        with self.assertRaises(ValueError):
            picker.add("overflow", 1.7e308)
        self.assertEqual(picker.current(), "big")

    def test_adjustable_against_scan(self):
        rng = random.Random(13)
        for _ in range(60):
            weights = [rng.randint(0, 5) for _ in range(rng.randint(1, 9))]
            s = AdjustableSampler(weights)
            for _ in range(30):
                i = rng.randrange(len(weights))
                weights[i] = rng.randint(0, 5)
                s.set_weight(i, weights[i])
                if sum(weights) == 0:
                    with self.assertRaises(ValueError):
                        s.pick(0.5)
                    continue
                # The offset of a half keeps the draw away from rounded boundaries.
                u = (rng.randrange(sum(weights)) + 0.5) / sum(weights)
                self.assertEqual(s.pick(u), scan_pick(weights, u))
                self.assertGreater(weights[s.pick(LAST_DRAW)], 0)
                self.assertGreater(weights[s.pick(0.0)], 0)

    def test_adjustable_keeps_small_weights_after_a_huge_one(self):
        s = AdjustableSampler([1.0, 1.0])
        s.set_weight(0, 1e30)
        s.set_weight(0, 1.0)
        self.assertEqual([s.pick(0.0), s.pick(0.5)], [0, 1])

    def test_adjustable_errors_leave_the_state(self):
        s = AdjustableSampler([1, 1, 2])
        for index, weight in [(-1, 1), (3, 1), (True, 1), (0.0, 1), (0, -1), (0, math.nan),
                              (0, math.inf), (0, "1")]:
            with self.subTest(index=index, weight=weight), self.assertRaises(ValueError):
                s.set_weight(index, weight)
        self.assertEqual([s.pick(u) for u in [0.0, 0.25, 0.5]], [0, 1, 2])
        for bad in [[], [-1], [math.nan], [1e308, 1e308]]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                AdjustableSampler(bad)
        t = AdjustableSampler([1e308, 0])
        with self.assertRaises(ValueError):
            t.set_weight(1, 1e308)
        self.assertEqual(t.pick(LAST_DRAW), 0)
        with self.assertRaises(ValueError):
            AdjustableSampler([0, 0]).sample()

    def test_adjustable_never_rounds_into_a_zero_weight(self):
        # 5e-324 is the smallest positive float, so 5e-324 * LAST_DRAW rounds back up to it.
        for weights, want in [([5e-324, 0], 0), ([0, 5e-324, 0], 1), ([0, 0, 5e-324, 0, 0], 2)]:
            self.assertEqual(AdjustableSampler(weights).pick(LAST_DRAW), want)

    def test_adjustable_rates(self):
        s = AdjustableSampler([1, 1, 1], random.Random(14))
        s.set_weight(1, 0)
        s.set_weight(2, 3)
        self.assert_rates(self.tally(s.sample, 3), [0.25, 0.0, 0.75])


class TestContinuous(StatsCase):
    def test_disk_is_uniform_by_area(self):
        rng = random.Random(15)

        def cell():
            # Four quadrants times two regions: inside or outside half the radius.
            x, y = point_in_disk(3.0, rng)
            self.assertLessEqual(math.hypot(x, y), 3.0 + 1e-9)
            return 4 * (math.hypot(x, y) > 1.5) + 2 * (x > 0) + (y > 0)

        self.assert_rates(self.tally(cell, 8), [1 / 16] * 4 + [3 / 16] * 4)

    def test_disk_edges(self):
        self.assertEqual(point_in_disk(0), (0.0, 0.0))
        for bad in [-1, math.nan, math.inf, "1"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                point_in_disk(bad)

    def test_exponential(self):
        self.assertEqual(exponential_from_uniform(0.0, 2.0), 0.0)
        self.assertAlmostEqual(exponential_from_uniform(0.5, 2.0), math.log(2) / 2)
        self.assertAlmostEqual(exponential_from_uniform(1e-20, 1.0) / 1e-20, 1.0)
        for u, rate in [(1.0, 1.0), (-0.1, 1.0), (0.5, 0.0), (0.5, -1.0), (0.5, math.inf)]:
            with self.subTest(u=u, rate=rate), self.assertRaises(ValueError):
                exponential_from_uniform(u, rate)

    def test_gaussian(self):
        rng = random.Random(16)
        n = 20000
        pairs = [gaussian_pair(rng) for _ in range(n)]
        for k in (0, 1):
            values = [p[k] for p in pairs]
            self.assertLess(abs(sum(values) / n), 5 / math.sqrt(n))
            self.assertLess(abs(sum(v * v for v in values) / n - 1), 5 * math.sqrt(2 / n))
            inside = sum(abs(v) <= 1 for v in values)
            self.assert_rates([inside, n - inside], [0.682689, 0.317311])
        self.assertLess(abs(sum(a * b for a, b in pairs) / n), 5 / math.sqrt(n))


if __name__ == "__main__":
    unittest.main()
