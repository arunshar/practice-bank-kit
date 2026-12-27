import math
import random
import unittest
from fractions import Fraction

from solution import (
    ace_curve,
    adaptive_calibration_error,
    averaged_ace,
    cross_entropy,
    expected_calibration_error,
    loss_bounds,
    reliability_bins,
    sliding_window_ace,
    top_label_ace,
)

PROBS = [[0.9, 0.1], [0.8, 0.2], [0.3, 0.7], [0.1, 0.9]]
LABELS = [0, 1, 1, 0]


def random_batch(rng, n, k, levels=None):
    """Random rows. A small levels value makes many equal probabilities."""
    rows = []
    for _ in range(n):
        if levels:
            raw = [rng.randint(0, levels) for _ in range(k)]
            raw[rng.randrange(k)] += 1
        else:
            raw = [rng.expovariate(1.0) for _ in range(k)]
        rows.append([value / sum(raw) for value in raw])
    return rows, [rng.randrange(k) for _ in range(n)]


def brute_gaps(pairs, num_bins):
    """Exact gaps from the definition. Ranks come from counting, not sorting."""
    n = len(pairs)
    used = min(n, num_bins)
    ranks = [
        sum(1 for j in range(n) if (pairs[j][0], j) < (pairs[i][0], i)) for i in range(n)
    ]
    gaps = []
    for r in range(used):
        inside = [
            pairs[i] for i in range(n) if r * n // used <= ranks[i] < (r + 1) * n // used
        ]
        total = sum((Fraction(hit) - Fraction(p) for p, hit in inside), Fraction(0))
        gaps.append(abs(total) / len(inside))
    return gaps


def brute_ace(probs, labels, num_bins, threshold=None):
    scores = []
    for k in range(len(probs[0])):
        pairs = [
            (row[k], int(y == k))
            for row, y in zip(probs, labels)
            if threshold is None or row[k] > threshold
        ]
        if pairs:
            gaps = brute_gaps(pairs, num_bins)
            scores.append(sum(gaps) / len(gaps))
    return float(sum(scores) / len(scores))


class LossBoundsTest(unittest.TestCase):
    def test_ten_classes(self):
        low, high = loss_bounds(10, True)
        self.assertEqual(low, 0.0)
        self.assertAlmostEqual(high, 2.302585092994046)
        low, high = loss_bounds(10, False)
        self.assertAlmostEqual(low, 0.6931471805599453)
        self.assertEqual(high, math.inf)

    def test_two_classes_meet_at_log_two(self):
        self.assertEqual(loss_bounds(2, True)[1], loss_bounds(2, False)[0])

    def test_bounds_are_reached(self):
        sure = [0.0] * 9 + [1.0]
        self.assertEqual(cross_entropy(sure, 9), loss_bounds(10, True)[0])
        self.assertEqual(cross_entropy(sure, 0), loss_bounds(10, False)[1])
        self.assertAlmostEqual(cross_entropy([0.1] * 10, 0), loss_bounds(10, True)[1])
        tie = [0.5, 0.5] + [0.0] * 8
        self.assertAlmostEqual(cross_entropy(tie, 1), loss_bounds(10, False)[0])

    def test_random_rows_stay_inside(self):
        rng = random.Random(1)
        seen = {True: 0, False: 0}
        for _ in range(3000):
            k = rng.randint(2, 12)
            (row,), (label,) = random_batch(rng, 1, k, rng.choice([None, 2]))
            correct = row.index(max(row)) == label
            low, high = loss_bounds(k, correct)
            loss = cross_entropy(row, label)
            self.assertLessEqual(low - 1e-12, loss)
            self.assertLessEqual(loss, high + 1e-12)
            seen[correct] += 1
        self.assertGreater(min(seen.values()), 100)

    def test_bad_input(self):
        for bad in (1, 0, -3, 2.5, True):
            with self.assertRaises(ValueError):
                loss_bounds(bad, True)
        for label in (-1, 2, 0.0, True):
            with self.assertRaises(ValueError):
                cross_entropy([0.5, 0.5], label)


class BinsTest(unittest.TestCase):
    def test_uneven_sizes(self):
        bins = reliability_bins([0.7, 0.1, 0.5, 0.3, 0.9], [1, 0, 0, 1, 1], 2)
        self.assertEqual([b.count for b in bins], [2, 3])
        self.assertAlmostEqual(bins[0].mean_confidence, 0.2)
        self.assertAlmostEqual(bins[0].hit_rate, 0.5)
        self.assertAlmostEqual(bins[0].gap, 0.3)
        self.assertAlmostEqual(bins[1].mean_confidence, 0.7)
        self.assertAlmostEqual(bins[1].hit_rate, 2 / 3)

    def test_sizes_never_differ_by_more_than_one(self):
        for n in range(1, 30):
            for r in range(1, 35):
                counts = [b.count for b in reliability_bins([i / n for i in range(n)], [0] * n, r)]
                self.assertEqual(sum(counts), n)
                self.assertEqual(len(counts), min(n, r))
                self.assertLessEqual(max(counts) - min(counts), 1)

    def test_ties_keep_input_order(self):
        bins = reliability_bins([0.5] * 4, [1, 1, 0, 0], 2)
        self.assertEqual([b.hit_rate for b in bins], [1.0, 0.0])

    def test_bad_input(self):
        for confidences, hits, num_bins in (
            ([], [], 2), ([0.5], [1, 0], 2), ([0.5], [2], 2), ([0.5], [-1], 2),
            ([1.5], [1], 2), ([-0.1], [1], 2), ([math.nan], [1], 2),
            ([0.5], [1], 0), ([0.5], [1], -1), ([0.5], [1], 1.5),
        ):
            with self.subTest(confidences=confidences, hits=hits, num_bins=num_bins):
                with self.assertRaises(ValueError):
                    reliability_bins(confidences, hits, num_bins)


class AceTest(unittest.TestCase):
    def test_examples(self):
        for num_bins, want in ((1, 0.025), (2, 0.325), (4, 0.525), (10, 0.525)):
            with self.subTest(num_bins=num_bins):
                got = adaptive_calibration_error(PROBS, LABELS, num_bins)
                self.assertAlmostEqual(got, want)

    def test_perfect_and_worst(self):
        sure = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
        self.assertEqual(adaptive_calibration_error(sure, [0, 1, 2], 3), 0.0)
        self.assertEqual(adaptive_calibration_error([[1.0, 0.0]], [1], 5), 1.0)

    def test_uniform_rows_ten_classes(self):
        rows = [[0.1] * 10 for _ in range(10)]
        labels = list(range(10))
        self.assertAlmostEqual(adaptive_calibration_error(rows, labels, 1), 0.0)
        self.assertAlmostEqual(adaptive_calibration_error(rows, labels, 10), 0.18)

    def test_tied_scores_depend_on_input_order(self):
        rows = [[0.5, 0.5]] * 4
        self.assertAlmostEqual(adaptive_calibration_error(rows, [0, 0, 1, 1], 2), 0.5)
        self.assertAlmostEqual(adaptive_calibration_error(rows, [0, 1, 0, 1], 2), 0.0)

    def test_order_does_not_matter_without_ties(self):
        rng = random.Random(2)
        rows, labels = random_batch(rng, 60, 4)
        base = adaptive_calibration_error(rows, labels, 7)
        order = list(range(60))
        rng.shuffle(order)
        moved = adaptive_calibration_error([rows[i] for i in order], [labels[i] for i in order], 7)
        self.assertAlmostEqual(base, moved)

    def test_input_is_not_changed(self):
        rows, labels = [list(row) for row in PROBS], list(LABELS)
        adaptive_calibration_error(rows, labels, 2)
        self.assertEqual((rows, labels), (PROBS, LABELS))

    def test_threshold(self):
        self.assertAlmostEqual(adaptive_calibration_error(PROBS, LABELS, 2, 0.15), 0.4375)
        # A probability equal to the threshold is dropped, and class 1 vanishes here.
        rows = [[0.75, 0.25], [0.875, 0.125]]
        self.assertAlmostEqual(adaptive_calibration_error(rows, [0, 0], 1, 0.25), 0.1875)
        # A threshold of 0 drops exact zeros. No threshold keeps them.
        rows = [[1.0, 0.0], [0.5, 0.5]]
        self.assertAlmostEqual(adaptive_calibration_error(rows, [0, 0], 1, 0.0), 0.375)
        self.assertAlmostEqual(adaptive_calibration_error(rows, [0, 0], 1), 0.25)
        with self.assertRaises(ValueError):
            adaptive_calibration_error([[0.5, 0.5]], [0], 1, 0.5)
        for bad in (-0.1, 1.0, math.nan):
            with self.assertRaises(ValueError):
                adaptive_calibration_error(PROBS, LABELS, 2, bad)

    def test_bad_input(self):
        for probs, labels, num_bins in (
            ([], [], 2), (PROBS, LABELS[:3], 2), (PROBS, [0, 1, 1, -1], 2),
            (PROBS, [0, 1, 1, 2], 2), (PROBS, [0, 1, 1, 0.0], 2), (PROBS, LABELS, 0),
            ([[0.5, 0.4]], [0], 1), ([[1.2, -0.2]], [0], 1), ([[math.nan, 1.0]], [0], 1),
            ([[1.0]], [0], 1), ([[0.5, 0.5], [0.2, 0.3, 0.5]], [0, 0], 1),
        ):
            with self.subTest(probs=probs, labels=labels, num_bins=num_bins):
                with self.assertRaises(ValueError):
                    adaptive_calibration_error(probs, labels, num_bins)

    def test_values_that_are_not_numbers(self):
        # "\u0660.\u0665" is 0.5 in Arabic-Indic digits, and float() can read it.
        for bad in ("0.5", "\u0660.\u0665", b"0.5", None, True, 10**400):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    adaptive_calibration_error([[bad, 0.5]], [0], 1)
                with self.assertRaises(ValueError):
                    reliability_bins([bad], [1], 1)
                if bad is not None:  # None means that no threshold is used
                    with self.assertRaises(ValueError):
                        adaptive_calibration_error(PROBS, LABELS, 2, bad)
        for bad in ("0", "\u0660", None):
            with self.assertRaises(ValueError):
                adaptive_calibration_error([[0.5, 0.5]], [bad], 1)

    def test_rounding_limits_of_a_row(self):
        self.assertEqual(adaptive_calibration_error([[1.0000005, 0.0]], [0], 1), 0.0)
        self.assertAlmostEqual(adaptive_calibration_error([[0.5, 0.49995]], [0], 1), 0.499975)
        for row in ([1.00001, 0.0], [0.5, 0.4998], [-1e-9, 1.0]):
            with self.assertRaises(ValueError):
                adaptive_calibration_error([row], [0], 1)

    def test_every_row_repeated_keeps_the_score(self):
        # Copies stay next to each other in the order, so each bin doubles.
        rng = random.Random(7)
        rows, labels = random_batch(rng, 24, 3)
        for bins in (1, 2, 5, 24):
            self.assertAlmostEqual(
                adaptive_calibration_error(rows + rows, labels + labels, bins),
                brute_ace(rows + rows, labels + labels, bins),
            )
        for bins in (1, 2, 3, 24):  # these divide 24, so the edges line up
            self.assertAlmostEqual(
                adaptive_calibration_error(rows + rows, labels + labels, bins),
                adaptive_calibration_error(rows, labels, bins),
            )

    def test_random_against_brute_force(self):
        rng = random.Random(41)
        for trial in range(400):
            rows, labels = random_batch(
                rng, rng.randint(1, 24), rng.randint(2, 5), rng.choice([None, 2, 4])
            )
            bins = rng.randint(1, 30)
            limit = rng.choice([None, 0.0, 0.1])
            with self.subTest(trial=trial):
                self.assertAlmostEqual(
                    adaptive_calibration_error(rows, labels, bins, limit),
                    brute_ace(rows, labels, bins, limit),
                    places=10,
                )


class VariantsTest(unittest.TestCase):
    def test_top_label(self):
        self.assertAlmostEqual(top_label_ace(PROBS, LABELS, 2), 0.325)
        # Class 0 wins the tie, so the first row is a hit and the second is a miss.
        self.assertAlmostEqual(top_label_ace([[0.5, 0.5]], [0], 1), 0.5)
        rows = [[0.5, 0.5], [0.5, 0.5], [1.0, 0.0]]
        self.assertAlmostEqual(top_label_ace(rows, [1, 1, 0], 3), 1 / 3)

    def test_expected_calibration_error(self):
        self.assertAlmostEqual(expected_calibration_error(PROBS, LABELS, 5), 0.475)
        self.assertEqual(expected_calibration_error([[1.0, 0.0]], [0], 10), 0.0)
        # 0.5 is an edge, and it belongs to the upper bin together with 0.75.
        rows = [[0.5, 0.5], [0.75, 0.25]]
        self.assertAlmostEqual(expected_calibration_error(rows, [1, 0], 2), 0.125)

    def test_curve_matches_single_calls(self):
        rng = random.Random(3)
        rows, labels = random_batch(rng, 50, 3)
        counts = [8, 1, 50, 99, 8]
        curve = ace_curve(rows, labels, counts)
        for got, count in zip(curve, counts, strict=True):
            self.assertAlmostEqual(got, brute_ace(rows, labels, count))
        self.assertAlmostEqual(averaged_ace(rows, labels, counts), sum(curve) / 5)
        self.assertEqual(ace_curve(rows, labels, []), [])
        with self.assertRaises(ValueError):
            averaged_ace(rows, labels, [])
        with self.assertRaises(ValueError):
            ace_curve(rows, labels, [3, 0])

    def test_sliding_window(self):
        self.assertAlmostEqual(sliding_window_ace(PROBS, LABELS, 2), 0.4)
        self.assertAlmostEqual(sliding_window_ace(PROBS, LABELS, 1), 0.525)
        for window in (4, 9):  # one full window equals a single bin
            self.assertAlmostEqual(sliding_window_ace(PROBS, LABELS, window), 0.025)
        with self.assertRaises(ValueError):
            sliding_window_ace(PROBS, LABELS, 0)

    def test_sliding_window_random(self):
        rng = random.Random(5)
        for _ in range(60):
            n, k = rng.randint(1, 20), rng.randint(2, 4)
            rows, labels = random_batch(rng, n, k, rng.choice([None, 3]))
            width = rng.randint(1, n)
            total = 0.0
            for c in range(k):
                pairs = sorted((rows[i][c], i, int(labels[i] == c)) for i in range(n))
                runs = [pairs[s:s + width] for s in range(n - width + 1)]
                total += sum(abs(sum(h - p for p, _, h in run)) / width for run in runs) / len(runs)
            self.assertAlmostEqual(sliding_window_ace(rows, labels, width), total / k)


if __name__ == "__main__":
    unittest.main()
