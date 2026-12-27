import ast
import inspect
import random
import textwrap
import tracemalloc
import unittest

import numpy as np

from solution import (
    class_scores,
    cosine_one_nn_indices,
    l1_network_forward,
    network_parameters,
    one_nn_indices,
    one_nn_network_forward,
    one_nn_predict,
    one_nn_predict_chunked,
    single_query_network,
    softmax,
)

X = [[0, 0], [4, 0], [0, 3]]
Y = [10, 20, 30]
Q = [[1, 0], [3, 1], [0, 2], [2, 0]]


def sq(a, b):
    return sum((p - q) ** 2 for p, q in zip(a, b))


def l1(a, b):
    return sum(abs(p - q) for p, q in zip(a, b))


def brute(train, queries, dist):
    """Plain loops. min() keeps the first of several equal keys."""
    return [min(range(len(train)), key=lambda i: dist(train[i], q)) for q in queries]


def random_ints(rng, rows, d, low=-4, high=4):
    return [[rng.randint(low, high) for _ in range(d)] for _ in range(rows)]


def cases(seed, count):
    """Small integer grids: arithmetic is exact and ties are frequent."""
    rng = random.Random(seed)
    for _ in range(count):
        n, m, d = rng.randint(1, 8), rng.randint(1, 8), rng.randint(1, 4)
        yield np.array(random_ints(rng, n, d)), np.array(random_ints(rng, m, d))


class Part1(unittest.TestCase):
    def test_example(self):
        out = one_nn_predict(np.array(X), np.array(Y), np.array(Q))
        self.assertEqual(out.shape, (4,))
        self.assertEqual(out.tolist(), [10, 20, 30, 10])

    def test_tie_goes_to_smallest_index(self):
        train = np.array([[5, 5], [1, 0], [-1, 0], [0, 1], [1, 0]])
        self.assertEqual(one_nn_indices(train, np.array([[0, 0]])).tolist(), [1])

    def test_duplicate_points_with_different_labels(self):
        out = one_nn_predict(np.array([[2.0], [2.0]]), np.array([7, 8]), np.array([[2.0]]))
        self.assertEqual(out.tolist(), [7])

    def test_as_many_queries_as_training_points(self):
        # A missing keepdims gives a wrong answer without an error when m == n.
        train = np.array([[0, 0], [3, 0], [9, 9]])
        query = np.array([[9, 8], [2, 0], [0, 1]])
        self.assertEqual(one_nn_indices(train, query).tolist(), [2, 1, 0])

    def test_single_training_point_and_single_query(self):
        self.assertEqual(one_nn_indices(np.array([[3.0]]), np.array([[9.0]])).tolist(), [0])

    def test_string_labels_and_negative_labels(self):
        self.assertEqual(
            one_nn_predict(np.array(X), np.array(["a", "b", "c"]), np.array(Q)).tolist(),
            ["a", "b", "c", "a"])
        self.assertEqual(
            one_nn_predict(np.array(X), np.array([-1, -2, -3]), np.array(Q)).tolist(),
            [-1, -2, -3, -1])

    def test_no_queries(self):
        out = one_nn_predict(np.array(X), np.array(Y), np.zeros((0, 2)))
        self.assertEqual(out.shape, (0,))

    def test_small_integer_dtypes_do_not_overflow(self):
        train = np.array([[0, 0], [200, 200]], dtype=np.uint8)
        query = np.array([[190, 180], [20, 30]], dtype=np.uint8)
        self.assertEqual(one_nn_indices(train, query).tolist(), [1, 0])
        self.assertEqual(one_nn_network_forward(train, query)[1].tolist(), [1, 0])

    def test_inputs_are_not_changed(self):
        train, query = np.array(X, dtype=float), np.array(Q, dtype=float)
        one_nn_predict(train, np.array(Y), query)
        one_nn_network_forward(train, query)
        self.assertEqual((train.tolist(), query.tolist()), (X, Q))

    def test_random_against_loops(self):
        for train, query in cases(1, 400):
            labels = np.arange(len(train)) * 10
            expect = brute(train.tolist(), query.tolist(), sq)
            self.assertEqual(one_nn_indices(train, query).tolist(), expect)
            self.assertEqual(
                one_nn_predict(train, labels, query).tolist(), [10 * i for i in expect])

    def test_source_has_no_loops(self):
        loops = (ast.For, ast.While, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
        for function in (one_nn_predict, one_nn_indices, one_nn_network_forward):
            tree = ast.parse(textwrap.dedent(inspect.getsource(function)))
            self.assertFalse(any(isinstance(node, loops) for node in ast.walk(tree)))

    def test_invalid_input(self):
        good, labels = np.array(X, dtype=float), np.array(Y)
        bad_calls = [
            (np.zeros((0, 2)), np.array([]), good),          # no training point
            (good, labels, np.zeros((2, 3))),                # feature mismatch
            (good, labels[:2], good),                        # too few labels
            (good, labels[:, None], good),                   # labels as a column
            (good, labels, np.array([1.0, 2.0])),            # query is not a matrix
            (np.zeros((2, 0)), labels[:2], np.zeros((1, 0))),  # no features
            (good, labels, np.array([[np.nan, 0.0]])),
            (np.array([[np.inf, 0.0]]), labels[:1], good),
        ]
        for train, y, query in bad_calls:
            with self.assertRaises(ValueError):
                one_nn_predict(train, y, query)


class Chunked(unittest.TestCase):
    def test_every_block_size_gives_the_same_labels(self):
        rng = random.Random(2)
        train, query = np.array(random_ints(rng, 9, 3)), np.array(random_ints(rng, 7, 3))
        labels = np.arange(9)
        expect = brute(train.tolist(), query.tolist(), sq)
        for size in range(1, 10):
            self.assertEqual(
                one_nn_predict_chunked(train, labels, query, size).tolist(), expect)

    def test_no_queries_and_bad_block_size(self):
        train, labels = np.array(X), np.array(Y)
        self.assertEqual(
            one_nn_predict_chunked(train, labels, np.zeros((0, 2)), 4).shape, (0,))
        for size in (0, -1):
            with self.assertRaises(ValueError):
                one_nn_predict_chunked(train, labels, np.array(Q), size)

    def test_memory_stays_below_the_full_matrix(self):
        train, query = np.ones((500, 2)), np.ones((4000, 2))  # full matrix: 16 MB
        labels = np.zeros(500, dtype=int)
        tracemalloc.start()
        try:
            one_nn_predict_chunked(train, labels, query, 50)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 4_000_000)


class Part2(unittest.TestCase):
    def test_example(self):
        probs, idx = one_nn_network_forward(np.array(X), np.array(Q))
        self.assertEqual(probs.shape, (4, 3))
        self.assertEqual(idx.tolist(), [0, 1, 2, 0])
        np.testing.assert_allclose(probs.sum(axis=1), np.ones(4))
        # Query (1, 0) has squared distances 1, 9 and 10.
        weights = np.exp([-1.0, -9.0, -10.0])
        np.testing.assert_allclose(probs[0], weights / weights.sum())

    def test_parameters(self):
        for train, query in cases(3, 100):
            W, b = network_parameters(train)
            self.assertEqual((W.shape, b.shape), (train.shape[::-1], (len(train),)))
            z = query @ W + b
            dist = np.array([[sq(q, x) for x in train.tolist()] for q in query.tolist()])
            np.testing.assert_allclose(z - z[:, :1], dist[:, :1] - dist, atol=1e-9)

    def test_random_against_loops(self):
        for train, query in cases(4, 400):
            self.assertEqual(one_nn_network_forward(train, query)[1].tolist(),
                             brute(train.tolist(), query.tolist(), sq))

    def test_index_survives_rounding_in_the_activation(self):
        # The two probabilities are equal in float64, but point 1 is nearer.
        _, idx = one_nn_network_forward(np.array([[1e-9], [0.0]]), np.array([[0.0]]))
        self.assertEqual(idx.tolist(), [1])

    def test_large_values_do_not_overflow(self):
        probs, idx = one_nn_network_forward(
            np.array([[1000.0], [-1000.0]]), np.array([[900.0], [-900.0]]))
        self.assertEqual(idx.tolist(), [0, 1])
        np.testing.assert_allclose(probs, np.eye(2))

    def test_softmax_axis(self):
        x = np.array([[0.0, np.log(3.0)], [1000.0, 1000.0]])
        np.testing.assert_allclose(softmax(x, axis=1), [[0.25, 0.75], [0.5, 0.5]])
        np.testing.assert_allclose(softmax(x.T, axis=0), [[0.25, 0.5], [0.75, 0.5]])
        np.testing.assert_allclose(softmax(x), softmax(x, axis=1))

    def test_single_query_matches_batch(self):
        for train, query in cases(5, 100):
            batch = one_nn_network_forward(train, query)[1].tolist()
            for q, expect in zip(query, batch):
                z, index = single_query_network(train, q)
                self.assertEqual((z.shape, index), ((len(train),), expect))
                dist = np.array([sq(q.tolist(), x) for x in train.tolist()])
                np.testing.assert_allclose(z - z[0], dist[0] - dist, atol=1e-9)

    def test_single_query_shape(self):
        for q in (np.zeros((1, 2)), np.zeros(3)):
            with self.assertRaises(ValueError):
                single_query_network(np.array(X), q)

    def test_empty_training_set(self):
        with self.assertRaises(ValueError):
            network_parameters(np.zeros((0, 2)))
        with self.assertRaises(ValueError):
            one_nn_network_forward(np.zeros((0, 2)), np.zeros((1, 2)))


class ClassScores(unittest.TestCase):
    TRAIN = np.array([[0.1], [0.2], [-0.2]])
    LABELS = np.array([0, 1, 1])

    def test_soft_vote_can_disagree_with_the_nearest_point(self):
        query = np.array([[0.0]])
        scores = class_scores(self.TRAIN, self.LABELS, query, 3)
        w0, w1 = np.exp(-0.01), 2 * np.exp(-0.04)
        np.testing.assert_allclose(scores, [[w0 / (w0 + w1), w1 / (w0 + w1), 0.0]])
        self.assertEqual(one_nn_predict(self.TRAIN, self.LABELS, query).tolist(), [0])
        self.assertEqual(int(scores.argmax()), 1)

    def test_shape_and_row_sums(self):
        scores = class_scores(np.array(X), np.array([2, 0, 2]), np.array(Q), 4)
        self.assertEqual(scores.shape, (4, 4))
        np.testing.assert_allclose(scores.sum(axis=1), np.ones(4))
        np.testing.assert_allclose(scores[:, [1, 3]], 0.0)

    def test_bad_labels(self):
        for labels, c in (([0, 1, -1], 2), ([0, 1, 2], 2), ([0.0, 1.0, 1.0], 2), ([0, 0, 0], 0)):
            with self.assertRaises(ValueError):
                class_scores(self.TRAIN, np.array(labels), np.array([[0.0]]), c)


class OtherMetrics(unittest.TestCase):
    def test_l1_example_differs_from_l2(self):
        train, query = np.array([[3, 0], [2, 2]]), np.array([[0, 0]])
        self.assertEqual(l1_network_forward(train, query)[1].tolist(), [0])
        self.assertEqual(one_nn_indices(train, query).tolist(), [1])

    def test_l1_boundary_points_are_ties(self):
        # These three points are not on one line, so no affine boundary fits them.
        train = np.array([[0, 0], [2, 1]])
        scores, idx = l1_network_forward(train, np.array([[1.5, -1], [1.5, 0], [0.5, 1]]))
        np.testing.assert_allclose(scores[:, 0], scores[:, 1])
        self.assertEqual(idx.tolist(), [0, 0, 0])

    def test_l1_random_against_loops(self):
        for train, query in cases(6, 300):
            scores, idx = l1_network_forward(train, query)
            self.assertEqual(idx.tolist(), brute(train.tolist(), query.tolist(), l1))
            dist = np.array([[l1(q, x) for x in train.tolist()] for q in query.tolist()])
            np.testing.assert_allclose(scores - scores[:, :1], dist[:, :1] - dist, atol=1e-9)

    def test_cosine_ignores_length(self):
        train, query = np.array([[1, 0], [10, 10]]), np.array([[1, 1]])
        self.assertEqual(cosine_one_nn_indices(train, query).tolist(), [1])
        self.assertEqual(one_nn_indices(train, query).tolist(), [0])

    def test_cosine_tie_and_opposite_direction(self):
        train = np.array([[-1, 0], [2, 0], [5, 0]])
        self.assertEqual(cosine_one_nn_indices(train, np.array([[3, 0]])).tolist(), [1])

    def test_cosine_tie_between_multiples_of_one_vector(self):
        # Plain division by the length rounds (11, 10) and (66, 60) differently.
        for a in range(1, 12):
            for b in range(-3, 12):
                for k in range(2, 8):
                    train = np.array([[a, b], [k * a, k * b]])
                    query = np.array([[3, 1], [1, 2], [a, b]])
                    self.assertEqual(cosine_one_nn_indices(train, query).tolist(), [0, 0, 0])

    def test_cosine_of_tiny_and_huge_vectors(self):
        train = np.array([[1e-200, 0.0], [0.0, 1e200]])
        query = np.array([[0.0, 1e-200], [1e200, 0.0]])
        self.assertEqual(cosine_one_nn_indices(train, query).tolist(), [1, 0])

    def test_l1_and_l2_with_as_many_points_as_features(self):
        # With n == d a transposed weight matrix runs without an error.
        train, query = np.array([[0, 5], [1, 0]]), np.array([[0, 4], [3, 0]])
        self.assertEqual(one_nn_network_forward(train, query)[1].tolist(), [0, 1])
        self.assertEqual(l1_network_forward(train, query)[1].tolist(), [0, 1])

    def test_cosine_random(self):
        rng = np.random.default_rng(7)
        train, query = rng.normal(size=(20, 3)), rng.normal(size=(30, 3))
        picked = cosine_one_nn_indices(train, query)
        for q, i in zip(query, picked):
            cos = [float(q @ x) / float(np.sqrt(q @ q) * np.sqrt(x @ x)) for x in train]
            self.assertAlmostEqual(cos[i], max(cos), places=12)

    def test_cosine_zero_vector(self):
        for train, query in (([[0, 0], [1, 0]], [[1, 1]]), ([[1, 0]], [[0, 0]])):
            with self.assertRaises(ValueError):
                cosine_one_nn_indices(np.array(train), np.array(query))


if __name__ == "__main__":
    unittest.main()
