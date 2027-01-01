import math
import random
import unittest
from fractions import Fraction

from solution import (
    TextIndex,
    build_vocab,
    compute_idf,
    cosine_similarity,
    cosine_sparse,
    similarity_search,
    tfidf_vector,
    tokenize,
    vectorize,
    vectorize_sparse,
)

CORPUS = [
    "the cat sat on the mat",
    "a dog chased the cat",
    "dogs and cats are pets",
    "the weather is nice today",
]


def brute_order(query, corpus):
    """Rank by the exact squared cosine, which is a fraction of integers."""
    known = {t for text in corpus for t in tokenize(text)}
    wanted = [t for t in tokenize(query) if t in known]
    keys = []
    for index, text in enumerate(corpus):
        tokens = tokenize(text)
        dot = sum(wanted.count(t) * tokens.count(t) for t in known)
        norms = (sum(wanted.count(t) ** 2 for t in known)
                 * sum(tokens.count(t) ** 2 for t in known))
        square = Fraction(dot * dot, norms) if norms else Fraction(0)
        keys.append((-square, index))
    return [(index, math.sqrt(-square)) for square, index in sorted(keys)]


def random_text(rng, words, longest=7):
    return " ".join(rng.choice(words) for _ in range(rng.randint(0, longest)))


class ResultCase(unittest.TestCase):
    def assertResults(self, actual, expected):
        self.assertEqual([i for i, _ in actual], [i for i, _ in expected])
        for (_, a), (_, b) in zip(actual, expected):
            self.assertAlmostEqual(a, b, places=10)


class TokenizeTests(unittest.TestCase):
    def test_case_punctuation_and_digits(self):
        self.assertEqual(tokenize("The cat, the DOG."), ["the", "cat", "the", "dog"])
        self.assertEqual(tokenize("iOS 18.2-beta"), ["ios", "18", "2", "beta"])
        self.assertEqual(tokenize("don't"), ["don", "t"])

    def test_empty(self):
        for text in ("", "   ", "?!..."):
            self.assertEqual(tokenize(text), [])

    def test_only_ascii_letters_and_digits_count(self):
        self.assertEqual(tokenize("caf\u00e9 \u0663 x_y"), ["caf", "x", "y"])


class VectorTests(unittest.TestCase):
    def test_vocab(self):
        self.assertEqual(build_vocab(["b a", "C a"]), {"a": 0, "b": 1, "c": 2})
        self.assertEqual(list(build_vocab(["b a", "C a"])), ["a", "b", "c"])
        self.assertEqual(build_vocab([]), {})
        self.assertEqual(len(build_vocab(CORPUS)), 17)

    def test_vectorize(self):
        vocab = {"a": 0, "b": 1, "c": 2}
        self.assertEqual(vectorize("c a C zebra", vocab), [1.0, 0.0, 2.0])
        self.assertEqual(vectorize("", vocab), [0.0, 0.0, 0.0])
        self.assertEqual(vectorize("a", {}), [])

    def test_cosine(self):
        self.assertAlmostEqual(cosine_similarity([1, 0], [1, 1]), 1 / math.sqrt(2))
        self.assertAlmostEqual(cosine_similarity([1, 2], [-2, -4]), -1.0)
        self.assertEqual(cosine_similarity([1, 0], [0, 3]), 0.0)

    def test_cosine_zero_and_empty(self):
        self.assertEqual(cosine_similarity([0, 0], [1, 2]), 0.0)
        self.assertEqual(cosine_similarity([1, 2], [0, 0]), 0.0)
        self.assertEqual(cosine_similarity([], []), 0.0)

    def test_cosine_length_mismatch(self):
        for a, b in (([1], [1, 2]), ([], [1]), ([1, 2], [1])):
            with self.assertRaises(ValueError):
                cosine_similarity(a, b)


class SearchTests(ResultCase):
    def test_source_example(self):
        expected = [(1, 2 / math.sqrt(15)), (2, 1 / math.sqrt(15)), (0, 1 / math.sqrt(24))]
        self.assertResults(similarity_search("cat and dog", CORPUS, top_k=3), expected)
        self.assertResults(TextIndex(CORPUS).search("cat and dog", top_k=3), expected)

    def test_default_top_k_is_five(self):
        corpus = ["x"] * 7
        self.assertEqual(similarity_search("x", corpus), [(i, 1.0) for i in range(5)])
        self.assertEqual(TextIndex(corpus).search("x"), [(i, 1.0) for i in range(5)])

    def test_zero_scores_fill_the_list_in_index_order(self):
        for search in (similarity_search, lambda q, c, k: TextIndex(c).search(q, k)):
            self.assertEqual(search("weather", ["a", "weather", "b", ""], 3),
                             [(1, 1.0), (0, 0.0), (2, 0.0)])
            self.assertEqual(search("zebra", ["a", "b"], 5), [(0, 0.0), (1, 0.0)])
            self.assertEqual(search("", ["a", "b"], 1), [(0, 0.0)])
            self.assertEqual(search("a", [], 3), [])

    def test_ties_use_the_lower_index(self):
        # These three texts point in one direction, but their lengths differ.
        corpus = ["b", "a c c a c c a c c", "a c c", "c a c c a c"]
        for search in (similarity_search, lambda q, c, k: TextIndex(c).search(q, k)):
            result = search("a c", corpus, 4)
            self.assertEqual([i for i, _ in result], [1, 2, 3, 0])
            self.assertEqual(len({score for _, score in result[:3]}), 1)

    def test_same_text_scores_exactly_one(self):
        for text in CORPUS:
            best = similarity_search(text, CORPUS, 1)[0]
            self.assertEqual(best, (CORPUS.index(text), 1.0))

    def test_unknown_query_words_do_not_change_the_result(self):
        self.assertEqual(similarity_search("cat zebra quark", CORPUS, 4),
                         similarity_search("cat", CORPUS, 4))
        self.assertEqual(TextIndex(CORPUS, True).search("cat zebra", 4),
                         TextIndex(CORPUS, True).search("cat", 4))

    def test_bad_top_k(self):
        for bad in (0, -1, 1.0, True, None, "3"):
            for call in (lambda: similarity_search("a", ["a"], bad),
                         lambda: similarity_search("a", [], bad),
                         lambda: TextIndex(["a"]).search("a", bad)):
                with self.subTest(bad=bad):
                    with self.assertRaises(ValueError):
                        call()

    def test_random_against_exact_ranking(self):
        rng = random.Random(110)
        for _ in range(500):
            words = ["ant", "bee", "cow", "dog", "elk"][:rng.randint(1, 5)]
            corpus = [random_text(rng, words) for _ in range(rng.randint(0, 7))]
            query = random_text(rng, words + ["zebra"])
            top_k = rng.randint(1, 9)
            expected = brute_order(query, corpus)[:top_k]
            with self.subTest(query=query, corpus=corpus, top_k=top_k):
                self.assertResults(similarity_search(query, corpus, top_k), expected)
                self.assertResults(TextIndex(corpus).search(query, top_k), expected)


class SparseTests(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(vectorize_sparse("b A b"), {"a": 1.0, "b": 2.0})
        self.assertEqual(vectorize_sparse(""), {})

    def test_zero_vectors(self):
        self.assertEqual(cosine_sparse({}, {"a": 1.0}), 0.0)
        self.assertEqual(cosine_sparse({"a": 1.0}, {}), 0.0)
        self.assertEqual(cosine_sparse({"a": 0.0}, {"a": 1.0}), 0.0)

    def test_unknown_words_lower_the_sparse_score(self):
        # The dense form drops "zebra", and the sparse form counts it in the length.
        vocab = build_vocab(CORPUS)
        query, text = "cat zebra", CORPUS[1]
        dense = cosine_similarity(vectorize(query, vocab), vectorize(text, vocab))
        sparse = cosine_sparse(vectorize_sparse(query), vectorize_sparse(text))
        self.assertAlmostEqual(dense, 1 / math.sqrt(5))
        self.assertAlmostEqual(sparse, 1 / math.sqrt(10))

    def test_random_against_dense(self):
        rng = random.Random(5)
        words = ["ant", "bee", "cow", "dog"]
        for _ in range(400):
            a, b = random_text(rng, words), random_text(rng, words)
            vocab = build_vocab([a, b])
            self.assertAlmostEqual(
                cosine_sparse(vectorize_sparse(a), vectorize_sparse(b)),
                cosine_similarity(vectorize(a, vocab), vectorize(b, vocab)))


class IdfTests(ResultCase):
    def test_idf_values(self):
        idf = compute_idf([["a", "b", "a"], ["a"], ["c"]])
        self.assertEqual(set(idf), {"a", "b", "c"})
        self.assertAlmostEqual(idf["a"], math.log(4 / 3) + 1)
        self.assertAlmostEqual(idf["b"], math.log(2) + 1)
        self.assertEqual(compute_idf([["a"], ["a"]]), {"a": 1.0})
        self.assertEqual(compute_idf([]), {})

    def test_tfidf_vector(self):
        self.assertEqual(tfidf_vector(["a", "b", "a", "z"], {"a": 1.5, "b": 2.0}),
                         {"a": 3.0, "b": 2.0})
        self.assertEqual(tfidf_vector([], {"a": 1.0}), {})

    def test_idf_changes_the_winner(self):
        # "the" is in every text, and "router" is in one.
        corpus = ["the the the lamp", "the blue router manual page", "the the desk"]
        query = "the router"
        self.assertEqual(TextIndex(corpus).search(query, 1)[0][0], 0)
        self.assertEqual(TextIndex(corpus, use_idf=True).search(query, 1)[0][0], 1)

    def test_random_index_against_direct_scores(self):
        rng = random.Random(6)
        words = ["ant", "bee", "cow", "dog", "elk", "fox"]
        for _ in range(300):
            corpus = [random_text(rng, words) for _ in range(rng.randint(1, 7))]
            query = random_text(rng, words + ["zebra"])
            idf = compute_idf([tokenize(text) for text in corpus])
            wanted = tfidf_vector(tokenize(query), idf)
            scores = [cosine_sparse(wanted, tfidf_vector(tokenize(text), idf))
                      for text in corpus]
            result = TextIndex(corpus, use_idf=True).search(query, len(corpus))
            with self.subTest(query=query, corpus=corpus):
                self.assertEqual(sorted(i for i, _ in result), list(range(len(corpus))))
                for index, score in result:
                    self.assertAlmostEqual(score, scores[index], places=10)
                order = [(-score, index) for index, score in result]
                self.assertEqual(order, sorted(order))


class LargeTests(unittest.TestCase):
    def test_many_documents(self):
        rng = random.Random(12)
        words = [f"w{i}" for i in range(2000)]
        corpus = [" ".join(rng.choices(words, k=12)) for _ in range(5000)]
        index = TextIndex(corpus)
        for target in (0, 1234, 4999):
            self.assertEqual(index.search(corpus[target], 1), [(target, 1.0)])


class AdversarialTests(ResultCase):
    def test_zero_scores_come_after_all_matches(self):
        corpus = ["x", "a b c d", "", "a", "y", "a z"]
        expected = [(3, 1.0), (5, 1 / math.sqrt(2)), (1, 0.5), (0, 0.0), (2, 0.0), (4, 0.0)]
        for top_k in (1, 3, 4, 6, 10**12):
            self.assertResults(similarity_search("a", corpus, top_k), expected[:top_k])
            self.assertResults(TextIndex(corpus).search("a", top_k), expected[:top_k])

    def test_a_word_in_every_document_still_matches(self):
        # Its weight is ln(1) + 1 = 1 and not 0.
        corpus = ["the", "the lamp", "the the the"]
        result = TextIndex(corpus, use_idf=True).search("the", 3)
        self.assertEqual([i for i, _ in result], [0, 2, 1])
        self.assertEqual([score for _, score in result[:2]], [1.0, 1.0])
        self.assertGreater(result[2][1], 0.0)

    def test_index_keeps_its_own_state(self):
        corpus = ["ant", "bee"]
        index = TextIndex(corpus)
        corpus[0] = "bee"
        corpus.append("ant")
        for _ in range(2):
            self.assertEqual(index.search("ant", 5), [(0, 1.0), (1, 0.0)])


if __name__ == "__main__":
    unittest.main()
