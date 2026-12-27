import random
import unittest

from solution import (
    ScoreStream,
    best_start,
    max_game_score,
    max_game_score_constant_space,
    max_game_score_with_stop,
    solve_input,
)


def brute_runs(values, k):
    """Walk every run step by step and keep its partial sums."""
    runs = []
    for start in range(len(values)):
        total, partial = 0, []
        for i in range(start, len(values), k):
            total += values[i]
            partial.append(total)
        runs.append(partial)
    return runs


def brute_best(values, k):
    scores = [run[-1] for run in brute_runs(values, k)]
    return max(scores), scores.index(max(scores))


def brute_stop(values, k):
    return max(max(run) for run in brute_runs(values, k))


def stream_of(values, k):
    stream = ScoreStream(k)
    for value in values:
        stream.add(value)
    return stream


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(max_game_score([2, -3, 4, 6, 1], 2), 7)
        self.assertEqual(best_start([2, -3, 4, 6, 1], 2), (7, 0))
        self.assertEqual(solve_input("5 2\n2 -3 4 6 1\n"), "7")

    def test_my_examples(self):
        self.assertEqual(max_game_score([-5, -2, -9], 1), -9)
        self.assertEqual(max_game_score([10, -20], 1), -10)
        self.assertEqual(max_game_score([4, 9, 1], 3), 9)
        self.assertEqual(max_game_score_with_stop([10, -20], 1), 10)


class EdgeTests(unittest.TestCase):
    def test_single_value(self):
        self.assertEqual(max_game_score([-7], 1), -7)
        self.assertEqual(max_game_score_with_stop([-7], 1), -7)

    def test_k_around_n(self):
        values = [1, 2, 3]
        self.assertEqual(max_game_score(values, 2), 4)  # one jump fits, 1 + 3
        self.assertEqual(max_game_score(values, 3), 3)
        self.assertEqual(max_game_score(values, 100), 3)
        self.assertEqual(stream_of(values, 100).best(), 3)

    def test_first_index_is_included(self):
        self.assertEqual(max_game_score([100, -1, 5], 2), 105)
        self.assertEqual(max_game_score_with_stop([100, -1, 5], 2), 105)

    def test_tie_takes_smallest_start(self):
        self.assertEqual(best_start([3, 0, 3], 3), (3, 0))
        self.assertEqual(best_start([1, 5, 0, 5], 4), (5, 1))
        self.assertEqual(best_start([0, 0, 0], 1), (0, 0))

    def test_large_sums(self):
        values = [10**9] * 100000
        self.assertEqual(max_game_score(values, 1), 10**14)
        self.assertEqual(max_game_score([-(10**9)] * 100000, 1), -(10**9))

    def test_input_is_not_changed(self):
        values = [1, 2, 3, 4]
        max_game_score(values, 1)
        max_game_score_with_stop(values, 1)
        self.assertEqual(values, [1, 2, 3, 4])

    def test_tuple_input(self):
        self.assertEqual(max_game_score((2, -3, 4, 6, 1), 2), 7)

    def test_bad_arguments(self):
        for func in (max_game_score, max_game_score_with_stop, best_start):
            for values, k in (([], 1), ([1], 0), ([1, 2], -1)):
                with self.subTest(func=func.__name__, values=values, k=k):
                    with self.assertRaises(ValueError):
                        func(values, k)

    def test_stream(self):
        with self.assertRaises(ValueError):
            ScoreStream(0)
        with self.assertRaises(ValueError):
            ScoreStream(-2)
        stream = ScoreStream(2)
        with self.assertRaises(ValueError):
            stream.best()
        for value, expected in zip([2, -3, 4, 6, 1], [2, 2, 6, 6, 7]):
            stream.add(value)
            self.assertEqual(stream.best(), expected)

    def test_text_input(self):
        self.assertEqual(solve_input("  3   1\n-1 -2 -3  "), "-3")
        bad = [
            "", "3", "2 1\n1", "1 1\n1 2", "1 0\n1", "0 1\n",
            "1 1\n+1", "1 1\n1_0", "1 1\n-", "1 1\n1.5", "1 1\n\u0663",
        ]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve_input(text)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(65)
        for _ in range(3000):
            n = rng.randint(1, 12)
            k = rng.randint(1, n + 2)
            values = [rng.randint(-6, 6) for _ in range(n)]
            with self.subTest(values=values, k=k):
                expected = brute_best(values, k)
                self.assertEqual(best_start(values, k), expected)
                self.assertEqual(max_game_score(values, k), expected[0])
                self.assertEqual(max_game_score_with_stop(values, k), brute_stop(values, k))
                stream = ScoreStream(k)
                for end, value in enumerate(values, 1):
                    stream.add(value)
                    self.assertEqual(stream.best(), brute_best(values[:end], k)[0])


class AdversarialTests(unittest.TestCase):
    def test_constant_space_matches_brute_force(self):
        rng = random.Random(650)
        for _ in range(3000):
            n = rng.randint(1, 12)
            k = rng.randint(1, n + 3)
            values = [rng.randint(-6, 6) for _ in range(n)]
            with self.subTest(values=values, k=k):
                self.assertEqual(
                    max_game_score_constant_space(values, k), brute_best(values, k)[0]
                )

    def test_constant_space_edges(self):
        self.assertEqual(max_game_score_constant_space([-5, -2, -9], 1), -9)
        self.assertEqual(max_game_score_constant_space([0], 10**18), 0)
        self.assertEqual(max_game_score_constant_space([10**9] * 100000, 1), 10**14)
        for values, k in (([], 1), ([1], 0)):
            with self.assertRaises(ValueError):
                max_game_score_constant_space(values, k)

    def test_long_single_chain_does_not_recurse(self):
        values = [1] * 200000
        self.assertEqual(max_game_score(values, 1), 200000)
        self.assertEqual(max_game_score_with_stop(values, 1), 200000)

    def test_non_ascii_digits_in_header(self):
        for text in ("\uff11 1\n5", "1 \uff11\n5", "1 1\n\u00b2"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve_input(text)


if __name__ == "__main__":
    unittest.main()
