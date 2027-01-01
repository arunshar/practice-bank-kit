"""Tests for p123: TF-IDF vectors for a small corpus."""

import math
import random
import unittest

import numpy as np

from solution import fit_transform, fit_transform_dense, similarity, tokenize, transform

SOURCE_CORPUS = [
    "the cat sat on the mat",
    "a dog chased the cat",
    "dogs and cats are pets",
]
LOW = math.log(4 / 3) + 1  # smoothed idf of a word in 2 of 3 documents
HIGH = math.log(4 / 2) + 1  # smoothed idf of a word in 1 of 3 documents


def brute_words(text):
    """Read one character at a time."""
    words, current = [], ""
    for char in text.lower() + " ":
        if char in "abcdefghijklmnopqrstuvwxyz0123456789":
            current += char
        elif current:
            words.append(current)
            current = ""
    return words


def brute_fit(corpus, tf="count", idf="smoothed", normalize=True):
    """Apply the definitions with full scans and no counters."""
    documents = [brute_words(text) for text in corpus]
    n = len(documents)
    weights = {}
    for word in {word for document in documents for word in document}:
        df = sum(1 for document in documents if word in document)
        weights[word] = (math.log((1 + n) / (1 + df)) + 1 if idf == "smoothed"
                         else math.log(n / df))
    vectors = []
    for document in documents:
        vector = {}
        for word in document:
            times = sum(1 for other in document if other == word)
            factor = {"count": times, "frequency": times / len(document),
                      "log": 1 + math.log(times)}[tf]
            if weights[word] != 0:
                vector[word] = factor * weights[word]
        if normalize:
            norm = math.sqrt(sum(value**2 for value in vector.values()))
            vector = {word: value / norm for word, value in vector.items()}
        vectors.append(vector)
    return weights, vectors


class VectorCase(unittest.TestCase):
    def assertVector(self, actual, expected):
        self.assertEqual(set(actual), set(expected))
        for word, weight in expected.items():
            self.assertAlmostEqual(actual[word], weight, places=12, msg=word)


class TokenizeTests(unittest.TestCase):
    def test_words(self):
        self.assertEqual(tokenize("The cat, the DOG."), ["the", "cat", "the", "dog"])
        self.assertEqual(tokenize("iOS 26.1 isn't a-b_c"),
                         ["ios", "26", "1", "isn", "t", "a", "b", "c"])

    def test_first_and_last_letters_and_digits(self):
        self.assertEqual(tokenize("AZ az 09 a0z9 `{/:@["), ["az", "az", "09", "a0z9"])

    def test_no_words(self):
        for text in ("", "   ", "?!\n"):
            self.assertEqual(tokenize(text), [])

    def test_other_characters_separate_words(self):
        # U+0663 is an Arabic-Indic digit and U+00B2 is a superscript 2.
        self.assertEqual(tokenize("caf\u00e9s x\u0663y 5\u00b2"), ["caf", "s", "x", "y", "5"])

    def test_bad_type(self):
        for bad in (None, 5, b"cat", ["cat"]):
            with self.assertRaises(ValueError):
                tokenize(bad)


class FitTests(VectorCase):
    def test_source_corpus_idf(self):
        idf, _ = fit_transform(SOURCE_CORPUS)
        once = {"sat", "on", "mat", "a", "dog", "chased", "dogs", "and", "cats", "are", "pets"}
        self.assertVector(idf, {"the": LOW, "cat": LOW, **dict.fromkeys(once, HIGH)})
        self.assertLess(idf["the"], idf["pets"])

    def test_source_corpus_vectors(self):
        _, vectors = fit_transform(SOURCE_CORPUS)
        norm = math.sqrt((2 * LOW) ** 2 + LOW**2 + 3 * HIGH**2)
        self.assertVector(vectors[0], {
            "the": 2 * LOW / norm, "cat": LOW / norm,
            "sat": HIGH / norm, "on": HIGH / norm, "mat": HIGH / norm,
        })
        self.assertAlmostEqual(vectors[0]["the"], 0.6266, places=4)
        self.assertVector(vectors[2], dict.fromkeys(
            ("dogs", "and", "cats", "are", "pets"), 1 / math.sqrt(5)))

    def test_repeats_in_one_document_count_once_for_idf(self):
        idf, _ = fit_transform(["cat cat cat", "dog"])
        self.assertEqual(idf["cat"], idf["dog"])

    def test_word_in_every_document(self):
        corpus = ["cat dog", "cat bird"]
        idf, vectors = fit_transform(corpus)
        self.assertEqual(idf["cat"], 1.0)
        self.assertIn("cat", vectors[0])
        idf, vectors = fit_transform(corpus, idf="textbook")
        self.assertEqual(idf["cat"], 0.0)
        self.assertVector(vectors[0], {"dog": 1.0})

    def test_only_common_words_with_textbook_idf(self):
        idf, vectors = fit_transform(["cat cat", "cat"], idf="textbook")
        self.assertEqual((idf, vectors), ({"cat": 0.0}, [{}, {}]))
        self.assertEqual(fit_transform(["cat dog"], idf="textbook")[1], [{}])

    def test_empty_document_and_empty_corpus(self):
        idf, vectors = fit_transform(["", "cat", "?!"])
        self.assertVector(idf, {"cat": HIGH})  # Empty documents still count in N.
        self.assertEqual(vectors, [{}, {"cat": 1.0}, {}])
        self.assertEqual(fit_transform([]), ({}, []))
        self.assertEqual(fit_transform([], idf="textbook"), ({}, []))

    def test_every_vector_has_length_one(self):
        for tf in ("count", "frequency", "log"):
            _, vectors = fit_transform(SOURCE_CORPUS, tf=tf)
            for vector in vectors:
                self.assertAlmostEqual(similarity(vector, vector), 1.0, places=12)

    def test_tf_options_without_normalization(self):
        corpus = ["cat cat cat dog", "bird"]
        weight = math.log(3 / 2) + 1
        for tf, cat, dog in (("count", 3, 1), ("frequency", 3 / 4, 1 / 4),
                             ("log", 1 + math.log(3), 1)):
            with self.subTest(tf=tf):
                _, vectors = fit_transform(corpus, tf=tf, normalize=False)
                self.assertVector(vectors[0], {"cat": cat * weight, "dog": dog * weight})

    def test_normalization_hides_the_difference_of_count_and_frequency(self):
        _, by_count = fit_transform(SOURCE_CORPUS, tf="count")
        _, by_frequency = fit_transform(SOURCE_CORPUS, tf="frequency")
        for first, second in zip(by_count, by_frequency):
            self.assertVector(first, second)

    def test_bad_input(self):
        for function in (fit_transform, fit_transform_dense):
            for bad in ("the cat", ["cat", None], ["cat", 3], [["cat"]], [b"cat"]):
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function(bad)
        for options in ({"tf": "raw"}, {"tf": None}, {"idf": "sklearn"}, {"idf": None}):
            for corpus in ([], ["cat"]):
                with self.subTest(options=options, corpus=corpus):
                    with self.assertRaises(ValueError):
                        fit_transform(corpus, **options)

    def test_word_inside_a_longer_word_is_not_counted(self):
        # Only whole words count, so a substring search gives "cat" a frequency of 3.
        corpus = ["cats", "concatenate cat", "cat"]
        idf, vectors = fit_transform(corpus)
        self.assertVector(idf, {"cats": HIGH, "concatenate": HIGH, "cat": LOW})
        self.assertVector(vectors[0], {"cats": 1.0})

    def test_repeating_a_whole_text_keeps_its_direction(self):
        short = "cat dog dog"
        _, vectors = fit_transform([short, " ".join([short] * 3000), "bird"])
        self.assertVector(vectors[1], vectors[0])
        _, vectors = fit_transform([short, " ".join([short] * 3000), "bird"], tf="log")
        self.assertNotAlmostEqual(vectors[1]["cat"], vectors[0]["cat"], places=2)

    def test_random_against_brute_force(self):
        rng = random.Random(123)
        words = ["cat", "Cat", "dog", "the", "a", "x1", "dogs", "...", "caf\u00e9"]
        for _ in range(400):
            corpus = [" ".join(rng.choices(words, k=rng.randint(0, 8)))
                      for _ in range(rng.randint(0, 6))]
            options = {"tf": rng.choice(["count", "frequency", "log"]),
                       "idf": rng.choice(["smoothed", "textbook"]),
                       "normalize": rng.random() < 0.5}
            with self.subTest(corpus=corpus, options=options):
                idf, vectors = fit_transform(corpus, **options)
                brute_idf, brute_vectors = brute_fit(corpus, **options)
                self.assertVector(idf, brute_idf)
                self.assertEqual(len(vectors), len(brute_vectors))
                for vector, expected in zip(vectors, brute_vectors):
                    self.assertVector(vector, expected)


class TransformTests(VectorCase):
    def test_document_of_the_corpus_gives_its_own_vector(self):
        idf, vectors = fit_transform(SOURCE_CORPUS)
        for text, vector in zip(SOURCE_CORPUS, vectors):
            self.assertVector(transform(text, idf), vector)

    def test_unknown_words_are_left_out(self):
        idf, _ = fit_transform(SOURCE_CORPUS)
        norm = math.hypot(LOW, HIGH)
        self.assertVector(transform("Cat! zebra pets zebra", idf),
                          {"cat": LOW / norm, "pets": HIGH / norm})
        self.assertEqual(transform("zebra", idf), {})
        self.assertEqual(transform("", idf), {})
        self.assertEqual(transform("cat", {}), {})

    def test_bad_type(self):
        with self.assertRaises(ValueError):
            transform(None, {"cat": 1.0})


class SimilarityTests(unittest.TestCase):
    def test_source_corpus(self):
        _, vectors = fit_transform(SOURCE_CORPUS)
        self.assertAlmostEqual(similarity(vectors[0], vectors[1]), 0.3506, places=4)
        self.assertEqual(similarity(vectors[0], vectors[1]), similarity(vectors[1], vectors[0]))
        self.assertEqual(similarity(vectors[0], vectors[2]), 0.0)
        self.assertEqual(similarity(vectors[1], vectors[2]), 0.0)

    def test_empty_vector(self):
        self.assertEqual(similarity({}, {"cat": 1.0}), 0.0)
        self.assertEqual(similarity({}, {}), 0.0)

    def test_plain_dot_product(self):
        self.assertEqual(similarity({"a": 2.0, "b": 3.0}, {"b": 5.0, "c": 7.0, "d": 1.0}), 15.0)


class DenseTests(unittest.TestCase):
    def test_source_corpus(self):
        words, matrix = fit_transform_dense(SOURCE_CORPUS)
        self.assertEqual(words, ["a", "and", "are", "cat", "cats", "chased", "dog", "dogs",
                                 "mat", "on", "pets", "sat", "the"])
        self.assertEqual(matrix.shape, (3, 13))
        np.testing.assert_allclose(np.diag(matrix @ matrix.T), 1.0)
        self.assertAlmostEqual((matrix @ matrix.T)[0, 1], 0.3506, places=4)

    def test_no_words_and_no_documents(self):
        words, matrix = fit_transform_dense([])
        self.assertEqual((words, matrix.shape), ([], (0, 0)))
        words, matrix = fit_transform_dense(["", "?"])
        self.assertEqual((words, matrix.shape), ([], (2, 0)))
        words, matrix = fit_transform_dense(["", "cat"])
        np.testing.assert_array_equal(matrix, [[0.0], [1.0]])

    def test_random_against_the_dictionaries(self):
        rng = random.Random(321)
        words = ["cat", "dog", "the", "a", "x1", "dogs"]
        for _ in range(200):
            corpus = [" ".join(rng.choices(words, k=rng.randint(0, 8)))
                      for _ in range(rng.randint(0, 6))]
            _, vectors = brute_fit(corpus)
            vocabulary, matrix = fit_transform_dense(corpus)
            self.assertEqual(vocabulary, sorted({word for vector in vectors for word in vector}))
            expected = [[vector.get(word, 0.0) for word in vocabulary] for vector in vectors]
            np.testing.assert_allclose(
                matrix, np.array(expected).reshape(len(corpus), len(vocabulary)), atol=1e-12)


if __name__ == "__main__":
    unittest.main()
