import math
import random
import unittest
from fractions import Fraction

from solution import ImageIndex, most_similar, most_similar_batched


def identity(images):
    return [list(image) for image in images]


def channel_means(images):
    return [
        [sum(sum(row) for row in ch) / sum(len(row) for row in ch) for ch in image]
        for image in images
    ]


class Recorder:
    """An extractor that remembers the size of every call."""

    def __init__(self):
        self.calls = []

    def __call__(self, images):
        self.calls.append(len(images))
        return identity(images)


def brute_force(query, corpus, top_k):
    """Exact ranking for integer vectors, with no floating point."""

    def key(i):
        dot = sum(a * b for a, b in zip(query, corpus[i]))
        q2 = sum(a * a for a in query)
        c2 = sum(b * b for b in corpus[i])
        # sign(cos) * cos^2 has the same order as cos and is rational.
        value = Fraction(dot * abs(dot), q2 * c2) if q2 and c2 else Fraction(0)
        return (-value, i)

    return sorted(range(len(corpus)), key=key)[:top_k]


EX1 = [[0, 1], [1, 0], [1, 1], [-1, 0]]
RED = [[[9, 9]], [[0, 0]], [[0, 0]]]
GREEN = [[[0, 0]], [[9, 9]], [[0, 0]]]
ORANGE = [[[8, 8]], [[4, 4]], [[0, 0]]]
DARK_RED = [[[2, 4]], [[0, 0]], [[0, 0]]]


class ExampleTests(unittest.TestCase):
    def test_example_one(self):
        self.assertEqual(most_similar([1, 0], EX1, identity, top_k=3), [1, 2, 0])

    def test_default_is_the_single_best(self):
        self.assertEqual(most_similar([1, 0], EX1, identity), [1])
        self.assertEqual(ImageIndex(EX1, identity).search([1, 0]), [1])
        self.assertEqual(most_similar_batched([[1, 0]], EX1, identity), [[1]])

    def test_example_two(self):
        corpus = [GREEN, ORANGE, DARK_RED]
        self.assertEqual(most_similar(RED, corpus, channel_means, 3), [2, 1, 0])
        self.assertEqual(
            most_similar_batched([RED, GREEN], corpus, channel_means, 2),
            [[2, 1], [0, 1]],
        )


class RuleTests(unittest.TestCase):
    def test_length_of_an_embedding_does_not_matter(self):
        # A raw dot product or a raw L2 distance would pick the other image.
        self.assertEqual(most_similar([1, 0], [[10, 10], [1, 0]], identity), [1])
        self.assertEqual(most_similar([10, 0], [[9, 3], [1, 0]], identity), [1])

    def test_ties_go_to_the_lower_index(self):
        corpus = [[0, 1], [2, 0], [5, 0], [1, 0]]
        self.assertEqual(most_similar([1, 0], corpus, identity, 3), [1, 2, 3])

    def test_ties_between_parallel_embeddings_survive_rounding_error(self):
        # The second score is one unit in the last place higher before rounding.
        corpus = [[1, 3, 3], [3, 9, 9]]
        self.assertEqual(most_similar([1, 2, 3], corpus, identity, 2), [0, 1])

    def test_close_scores_are_not_ties(self):
        corpus = [[100000, 2], [100000, 1]]
        self.assertEqual(most_similar([1, 0], corpus, identity, 2), [1, 0])

    def test_zero_embeddings_score_zero(self):
        corpus = [[-1, 0], [0, 0], [1, 0]]
        self.assertEqual(most_similar([1, 0], corpus, identity, 3), [2, 1, 0])
        self.assertEqual(most_similar([0, 0], corpus, identity, 3), [0, 1, 2])

    def test_huge_values_do_not_overflow(self):
        corpus = [[0.0, 1e200], [1e200, 1e200]]
        self.assertEqual(most_similar([1e200, 0.0], corpus, identity), [1])

    def test_large_top_k_returns_everything_in_all_three(self):
        self.assertEqual(most_similar([1, 0], EX1, identity, 99), [1, 2, 0, 3])
        self.assertEqual(ImageIndex(EX1, identity).search([1, 0], 99), [1, 2, 0, 3])
        self.assertEqual(
            most_similar_batched([[1, 0]], EX1, identity, 99), [[1, 2, 0, 3]]
        )

    def test_empty_inputs(self):
        recorder = Recorder()
        self.assertEqual(most_similar([1, 0], [], recorder, 3), [])
        self.assertEqual(ImageIndex([], recorder).search([1, 0]), [])
        self.assertEqual(most_similar_batched([[1], [2]], [], identity), [[], []])
        self.assertEqual(most_similar_batched([], EX1, identity), [])
        self.assertNotIn(0, recorder.calls)

    def test_bad_top_k(self):
        for bad in (0, -1, 1.5, True, None):
            with self.subTest(top_k=bad):
                with self.assertRaises(ValueError):
                    most_similar([1, 0], EX1, identity, bad)
                with self.assertRaises(ValueError):
                    most_similar_batched([[1, 0]], EX1, identity, bad)
                with self.assertRaises(ValueError):
                    ImageIndex(EX1, identity).search([1, 0], bad)
                with self.assertRaises(ValueError):
                    ImageIndex([], identity).search([1, 0], bad)

    def test_bad_batch_size(self):
        for bad in (0, -1, 2.0, True):
            with self.subTest(batch_size=bad):
                with self.assertRaises(ValueError):
                    most_similar([1, 0], EX1, identity, batch_size=bad)

    def test_bad_extractor_output(self):
        nan, inf = math.nan, math.inf
        bad_corpora = [
            [[1, 0], [1]],
            [[]],
            [[nan, 0]],
            [[inf, 0]],
            [[1.7e308, 1.7e308]],
            [[1, 0, 0]],  # longer than the query embedding
        ]
        for corpus in bad_corpora:
            with self.subTest(corpus=corpus), self.assertRaises(ValueError):
                most_similar([1, 0], corpus, identity)
        with self.assertRaises(ValueError):
            most_similar([1, 0], EX1, lambda images: identity(images)[:-1])
        with self.assertRaises(ValueError):
            most_similar([1, 0], EX1, lambda images: identity(images) + [[1, 0]])


class CallTests(unittest.TestCase):
    def test_index_runs_the_extractor_on_the_corpus_once(self):
        recorder = Recorder()
        index = ImageIndex(EX1, recorder)
        self.assertEqual(recorder.calls, [4])
        index.search([1, 0])
        index.search([0, 1])
        self.assertEqual(recorder.calls, [4, 1, 1])

    def test_one_call_for_all_images_by_default(self):
        recorder = Recorder()
        most_similar_batched([[1, 0], [0, 1], [1, 1]], EX1, recorder)
        self.assertEqual(recorder.calls, [4, 3])

    def test_batch_size_is_respected_and_keeps_order(self):
        corpus = [[1, k] for k in range(7)]
        recorder = Recorder()
        got = most_similar([1, 0], corpus, recorder, 7, batch_size=3)
        self.assertEqual(got, list(range(7)))
        self.assertEqual(recorder.calls, [3, 3, 1, 1])
        recorder.calls.clear()
        most_similar_batched(corpus[:5], corpus, recorder, batch_size=4)
        self.assertEqual(recorder.calls, [4, 3, 4, 1])

    def test_later_corpus_changes_do_not_affect_the_index(self):
        corpus = [[1, 0], [0, 1]]
        index = ImageIndex(corpus, identity)
        corpus[0] = [0, 1]
        corpus.append([1, 0])
        self.assertEqual(index.search([1, 0], 5), [0, 1])


class RandomTests(unittest.TestCase):
    def test_against_exact_brute_force(self):
        rng = random.Random(104)

        def vector(d):
            return [rng.randint(-3, 3) for _ in range(d)]

        for _ in range(600):
            d = rng.randint(1, 4)
            corpus = [vector(d) for _ in range(rng.randint(0, 12))]
            queries = [vector(d) for _ in range(rng.randint(1, 3))]
            top_k = rng.randint(1, 14)
            size = rng.choice([None, 1, 3, 20])
            expected = [brute_force(q, corpus, top_k) for q in queries]
            self.assertEqual(
                most_similar_batched(queries, corpus, identity, top_k, batch_size=size),
                expected,
            )
            index = ImageIndex(corpus, identity, batch_size=size)
            self.assertEqual(index.search(queries[0], top_k), expected[0])
            self.assertEqual(
                most_similar(queries[0], corpus, identity, top_k), expected[0]
            )


class AdversarialTests(unittest.TestCase):
    def test_tiny_values_keep_their_angle(self):
        tiny = 5e-324  # the smallest positive float
        corpus = [[tiny, tiny], [1, 0]]
        self.assertEqual(most_similar([1, 0], corpus, identity, 2), [1, 0])
        self.assertEqual(most_similar([tiny, tiny], [[1, 0], [1, 1]], identity, 2), [1, 0])

    def test_duplicate_queries_and_images(self):
        corpus = [[0, 1], [1, 0], [0, 1], [1, 0]]
        self.assertEqual(
            most_similar_batched([[1, 0], [1, 0], [0, 1]], corpus, identity, 3),
            [[1, 3, 0], [1, 3, 0], [0, 2, 1]])


if __name__ == "__main__":
    unittest.main()
