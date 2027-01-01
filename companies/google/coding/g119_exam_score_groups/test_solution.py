import random
import unittest

from solution import ScoreReport, count_exam_groups, count_grade_bands

# All four examples come from the source.
SOURCE = [
    ([50, 80, 81, 99, 30, 77, 67], [1, 4, 2]),
    ([30, 30, 49], [3, 0, 0]),
    ([0, 100], [1, 0, 1]),
    ([81, 90, 23, 44, 51, 50, 80, 49], [3, 3, 2]),
]

# One letter per score from 0 to 100, written out from the statement.
LETTERS = "F" * 50 + "P" * 31 + "H" * 20


def brute(results):
    """Turn each score into its letter and count each letter."""
    text = "".join(LETTERS[score] for score in results)
    return [text.count(letter) for letter in "FPH"]


def brute_bands(results, starts):
    edges = [0, *starts, 101]
    return [
        sum(low <= score < high for score in results)
        for low, high in zip(edges, edges[1:])
    ]


def random_scores(rng):
    # Many scores sit next to a limit.
    near = [0, 48, 49, 50, 51, 79, 80, 81, 82, 100]
    return [
        rng.choice(near) if rng.random() < 0.5 else rng.randint(0, 100)
        for _ in range(rng.randint(0, 100))
    ]


class BaseTests(unittest.TestCase):
    def test_source_examples(self):
        for results, answer in SOURCE:
            with self.subTest(results=results):
                self.assertEqual(brute(results), answer)
                self.assertEqual(count_exam_groups(results), answer)

    def test_every_score_alone(self):
        for score, letter in enumerate(LETTERS):
            expected = [int(letter == group) for group in "FPH"]
            self.assertEqual(count_exam_groups([score]), expected, score)

    def test_sizes(self):
        self.assertEqual(count_exam_groups([]), [0, 0, 0])
        self.assertEqual(count_exam_groups([80] * 100), [0, 100, 0])
        self.assertEqual(count_exam_groups(range(101)), [50, 31, 20])

    def test_bad_input(self):
        for bad in (-1, 101, 50.0, True, "50", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    count_exam_groups([60, bad])
                with self.assertRaises(ValueError):
                    count_grade_bands([60, bad], [50])
                with self.assertRaises(ValueError):
                    ScoreReport([60, bad])

    def test_input_that_can_be_read_only_once(self):
        for results, answer in SOURCE:
            self.assertEqual(count_exam_groups(iter(results)), answer)
            self.assertEqual(count_grade_bands(iter(results), (50, 81)), answer)
            self.assertEqual(ScoreReport(iter(results)).groups(), answer)

    def test_random(self):
        rng = random.Random(119)
        for _ in range(500):
            results = random_scores(rng)
            expected = brute(results)
            self.assertEqual(count_exam_groups(results), expected)
            self.assertEqual(count_grade_bands(results, [50, 81]), expected)
            self.assertEqual(ScoreReport(results).groups(), expected)


class BandTests(unittest.TestCase):
    def test_small_cases(self):
        results = [59, 60, 69, 70, 80, 89, 90, 100, 0]
        self.assertEqual(count_grade_bands(results, [60, 70, 80, 90]), [2, 2, 1, 2, 2])
        self.assertEqual(count_grade_bands(results, []), [9])
        self.assertEqual(count_grade_bands(results, [0]), [0, 9])
        self.assertEqual(count_grade_bands(results, [100]), [8, 1])
        self.assertEqual(count_grade_bands([], [50]), [0, 0])

    def test_bad_starts(self):
        for starts in ([50, 50], [81, 50], [-1], [101], [50.0]):
            with self.subTest(starts=starts), self.assertRaises(ValueError):
                count_grade_bands([60], starts)

    def test_random(self):
        rng = random.Random(9)
        for _ in range(500):
            results = random_scores(rng)
            starts = sorted(rng.sample(range(101), rng.randint(0, 6)))
            self.assertEqual(
                count_grade_bands(results, starts), brute_bands(results, starts)
            )


class ReportTests(unittest.TestCase):
    def test_small_cases(self):
        report = ScoreReport([0, 49, 50, 80, 81, 100])
        self.assertEqual(report.groups(), [2, 2, 2])
        self.assertEqual(report.groups(0, 100), [0, 6, 0])
        self.assertEqual(report.groups(50, 50), [2, 1, 3])
        self.assertEqual(report.groups(100, 100), [5, 1, 0])
        self.assertEqual(report.groups(0, 0), [0, 1, 5])
        self.assertEqual(ScoreReport([]).groups(), [0, 0, 0])

    def test_every_pair_of_limits(self):
        # Each score from 0 to 100 appears once, so the counts are easy to state.
        report = ScoreReport(range(101))
        for low in range(101):
            for high in range(low, 101):
                self.assertEqual(
                    report.groups(low, high), [low, high - low + 1, 100 - high]
                )

    def test_bad_limits(self):
        report = ScoreReport([60])
        for limits in ((81, 80), (-1, 80), (50, 101), (50.0, 80)):
            with self.subTest(limits=limits), self.assertRaises(ValueError):
                report.groups(*limits)

    def test_random(self):
        rng = random.Random(10)
        for _ in range(300):
            results = random_scores(rng)
            low, high = sorted(rng.choices(range(101), k=2))
            expected = [
                sum(score < low for score in results),
                sum(low <= score <= high for score in results),
                sum(score > high for score in results),
            ]
            self.assertEqual(ScoreReport(results).groups(low, high), expected)


if __name__ == "__main__":
    unittest.main()
