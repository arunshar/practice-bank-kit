import unittest

import numpy as np

from solution import (
    hillis_steele_scan_backward,
    hillis_steele_scan_backward_batched,
    hillis_steele_scan_forward,
    matmul_into_right,
    prefix_products,
    prefix_products_backward,
    prefix_products_out,
)

W_EXAMPLE = [[[1.0, 2.0], [0.0, 1.0]], [[2.0, 0.0], [1.0, 3.0]], [[1.0, 1.0], [0.0, 1.0]]]
P_EXAMPLE = [[[1.0, 2.0], [0.0, 1.0]], [[4.0, 6.0], [1.0, 3.0]], [[4.0, 10.0], [1.0, 4.0]]]
DW_EXAMPLE = [[[7.0, 10.0], [7.0, 10.0]], [[3.0, 2.0], [9.0, 6.0]], [[5.0, 5.0], [9.0, 9.0]]]


def product(matrices, d):
    """Plain triple-loop product of a list of matrices, identity when empty."""
    result = [[float(r == c) for c in range(d)] for r in range(d)]
    for m in matrices:
        result = [
            [sum(result[r][k] * float(m[k][c]) for k in range(d)) for c in range(d)]
            for r in range(d)
        ]
    return np.array(result).reshape(d, d)


def brute_forward(W):
    n, d, _ = W.shape
    return np.array([product(W[: i + 1], d) for i in range(n)]).reshape(n, d, d)


def brute_backward(W, dP):
    """Sum the contribution of every output i >= j to every input j."""
    n, d, _ = W.shape
    dW = np.zeros((n, d, d))
    for j in range(n):
        for i in range(j, n):
            before = product(W[:j], d)
            after = product(W[j + 1 : i + 1], d)
            dW[j] += before.T @ dP[i] @ after.T
    return dW


def loss(W, dP):
    return float(np.sum(brute_forward(W) * dP))


def central_difference(W, dP, idx, eps=1e-6):
    up, down = W.copy(), W.copy()
    up[idx] += eps
    down[idx] -= eps
    return (loss(up, dP) - loss(down, dP)) / (2 * eps)


def scan_backward(W, dP):
    return hillis_steele_scan_backward(hillis_steele_scan_forward(W)[1], dP)


def scan_backward_batched(W, dP):
    return hillis_steele_scan_backward_batched(hillis_steele_scan_forward(W)[1], dP)


BACKWARDS = [prefix_products_backward, scan_backward, scan_backward_batched]


class ForwardTests(unittest.TestCase):
    def test_source_example(self):
        W = np.array(W_EXAMPLE)
        P = prefix_products(W)
        np.testing.assert_allclose(P[1], W[0] @ W[1])
        np.testing.assert_allclose(P[2], W[0] @ W[1] @ W[2])
        np.testing.assert_allclose(P, P_EXAMPLE)
        np.testing.assert_allclose(hillis_steele_scan_forward(W)[0], P_EXAMPLE)

    def test_out_fills_and_returns_caller_array(self):
        W, P = np.array(W_EXAMPLE), np.full((3, 2, 2), np.nan)
        self.assertIs(prefix_products_out(W, P), P)
        np.testing.assert_allclose(P, P_EXAMPLE)
        np.testing.assert_array_equal(W, W_EXAMPLE)

    def test_out_may_be_the_input(self):
        W = np.array(W_EXAMPLE)
        self.assertIs(prefix_products_out(W, W), W)
        np.testing.assert_allclose(W, P_EXAMPLE)
        W = np.array(W_EXAMPLE)
        prefix_products_out(W, W[:])  # a second view of the same cells
        np.testing.assert_allclose(W, P_EXAMPLE)

    def test_out_rejects_partial_overlap(self):
        buffer = np.ones((4, 2, 2))
        for W, P in [
            (buffer[:3], buffer[1:]),
            (buffer[1:], buffer[:3]),
            (buffer, buffer[::-1]),
            (buffer, buffer.swapaxes(1, 2)),
        ]:
            with self.assertRaises(ValueError):
                prefix_products_out(W, P)
        np.testing.assert_array_equal(buffer, np.ones((4, 2, 2)))

    def test_out_accepts_disjoint_views_of_one_buffer(self):
        buffer = np.zeros((6, 2, 2))
        buffer[:3] = W_EXAMPLE
        prefix_products_out(buffer[:3], buffer[3:])
        np.testing.assert_allclose(buffer[3:], P_EXAMPLE)

    def test_out_accepts_two_views_of_the_same_cells(self):
        # For D = 1 the two views have different strides on the axes of length 1.
        buf = np.array([2.0, 3.0, 4.0])
        prefix_products_out(buf.reshape(3, 1, 1), buf[:, None, None])
        np.testing.assert_array_equal(buf, [2.0, 6.0, 24.0])
        shifted = np.ones(4)
        with self.assertRaises(ValueError):
            prefix_products_out(shifted[:-1, None, None], shifted[1:, None, None])

    def test_out_rejects_bad_output(self):
        W = np.array(W_EXAMPLE)
        for P in [
            np.zeros((2, 2, 2)),
            np.zeros((3, 2, 2), dtype=int),
            np.zeros((3, 2, 2), dtype=np.float32),
            np.zeros((3, 2, 2)).tolist(),
        ]:
            with self.assertRaises(ValueError):
                prefix_products_out(W, P)

    def test_dtypes(self):
        W32 = np.array(W_EXAMPLE, dtype=np.float32)
        self.assertEqual(prefix_products(W32).dtype, np.float32)
        self.assertEqual(hillis_steele_scan_forward(W32)[0].dtype, np.float32)
        for backward in BACKWARDS:
            self.assertEqual(backward(W32, W32).dtype, np.float32)
        ints = np.array(W_EXAMPLE).astype(int)
        for P in (prefix_products(ints), hillis_steele_scan_forward(ints)[0]):
            self.assertEqual(P.dtype, np.float64)
            np.testing.assert_allclose(P, P_EXAMPLE)

    def test_bad_input_shapes(self):
        for shape in [(2, 2), (3, 2, 3), (1, 2, 2, 2), (4,)]:
            bad = np.zeros(shape)
            with self.assertRaises(ValueError):
                prefix_products(bad)
            with self.assertRaises(ValueError):
                prefix_products_out(bad, bad.copy())
            with self.assertRaises(ValueError):
                hillis_steele_scan_forward(bad)
            with self.assertRaises(ValueError):
                prefix_products_backward(bad, bad)
        with self.assertRaises(ValueError):
            prefix_products(np.zeros((2, 2, 2), dtype=complex))

    def test_empty_and_single(self):
        empty = np.zeros((0, 3, 3))
        self.assertIs(prefix_products_out(empty, empty), empty)
        P, levels = hillis_steele_scan_forward(empty)
        self.assertEqual((P.shape, levels), ((0, 3, 3), []))
        for backward in BACKWARDS:
            self.assertEqual(backward(empty, empty).shape, (0, 3, 3))
        one = np.array(W_EXAMPLE[:1])
        dP = np.array([[[5.0, 6.0], [7.0, 8.0]]])
        np.testing.assert_array_equal(prefix_products(one), one)
        P, levels = hillis_steele_scan_forward(one)
        np.testing.assert_array_equal(P, one)
        self.assertEqual(levels, [])
        self.assertFalse(np.shares_memory(P, one))
        for backward in BACKWARDS:
            result = backward(one, dP)
            np.testing.assert_array_equal(result, dP)
            self.assertFalse(np.shares_memory(result, dP))


class MatmulIntoRightTests(unittest.TestCase):
    def test_matches_product(self):
        rng = np.random.default_rng(3)
        for d in range(5):
            A, B = rng.normal(size=(d, d)), rng.normal(size=(d, d))
            expected = product([A, B], d)
            self.assertIs(matmul_into_right(A, B), B)
            np.testing.assert_allclose(B, expected, atol=1e-12)

    def test_entry_by_entry_overwrite_is_wrong(self):
        # This is the bug from the prompt: B is read after it was changed.
        A, B = np.array([[1.0, 2.0], [3.0, 4.0]]), np.array([[5.0, 6.0], [7.0, 8.0]])
        expected, broken = A @ B, B.copy()
        for r in range(2):
            for c in range(2):
                broken[r, c] = sum(A[r, k] * broken[k, c] for k in range(2))
        self.assertFalse(np.allclose(broken, expected))
        np.testing.assert_allclose(matmul_into_right(A, B), expected)

    def test_rejects(self):
        M = np.ones((2, 2))
        for A, B in [
            (M, M),
            (M, np.ones((3, 3))),
            (np.ones((2, 3)), np.ones((2, 3))),
            (M, np.ones((2, 2), dtype=int)),
            (M, [[1.0, 1.0], [1.0, 1.0]]),
        ]:
            with self.assertRaises(ValueError):
                matmul_into_right(A, B)


    def test_rejects_complex_left_operand(self):
        # A plain assignment would drop the imaginary part with only a warning.
        B = np.eye(2)
        with self.assertRaises(ValueError):
            matmul_into_right(np.array([[1j, 0], [0, 1]]), B)
        np.testing.assert_array_equal(B, np.eye(2))


class BackwardTests(unittest.TestCase):
    def test_hand_worked_example(self):
        for backward in BACKWARDS:
            np.testing.assert_allclose(
                backward(np.array(W_EXAMPLE), np.ones((3, 2, 2))), DW_EXAMPLE
            )

    def test_source_end_to_end_check(self):
        rng = np.random.default_rng(0)
        W, dP = rng.normal(size=(5, 3, 3)), rng.normal(size=(5, 3, 3))
        np.testing.assert_allclose(prefix_products(W), hillis_steele_scan_forward(W)[0])
        for backward in BACKWARDS:
            dW = backward(W, dP)
            np.testing.assert_allclose(dW, prefix_products_backward(W, dP))
            self.assertTrue(
                np.allclose(
                    central_difference(W, dP, (2, 1, 0)), dW[2, 1, 0],
                    rtol=1e-5, atol=1e-5,
                )
            )

    def test_every_entry_against_central_differences(self):
        rng = np.random.default_rng(1)
        W, dP = rng.normal(size=(5, 2, 2)), rng.normal(size=(5, 2, 2))
        numeric = np.zeros_like(W)
        for idx in np.ndindex(W.shape):
            numeric[idx] = central_difference(W, dP, idx)
        for backward in BACKWARDS:
            np.testing.assert_allclose(backward(W, dP), numeric, rtol=1e-5, atol=1e-5)

    def test_gradient_only_on_one_output(self):
        # Output 1 does not depend on W[2] or W[3].
        rng = np.random.default_rng(2)
        W, dP = rng.normal(size=(4, 3, 3)), np.zeros((4, 3, 3))
        dP[1] = 1.0
        for backward in BACKWARDS:
            dW = backward(W, dP)
            np.testing.assert_array_equal(dW[2:], 0.0)
            np.testing.assert_allclose(dW[1], W[0].T @ dP[1])
            np.testing.assert_allclose(dW[0], dP[1] @ W[1].T)

    def test_singular_matrices(self):
        W = np.zeros((4, 2, 2))
        W[:, 0, 1] = 1.0
        dP = np.arange(16.0).reshape(4, 2, 2)
        for backward in BACKWARDS:
            np.testing.assert_allclose(backward(W, dP), brute_backward(W, dP))

    def test_kept_forward_output(self):
        W = np.array(W_EXAMPLE)
        dP = np.ones((3, 2, 2))
        result = prefix_products_backward(W, dP, prefix_products(W))
        np.testing.assert_allclose(result, DW_EXAMPLE)
        with self.assertRaises(ValueError):
            prefix_products_backward(W, dP, np.zeros((2, 2, 2)))

    def test_mixed_dtypes_do_not_lose_precision(self):
        W = np.array(W_EXAMPLE, dtype=np.float32)
        for backward in BACKWARDS:
            result = backward(W, np.ones((3, 2, 2), dtype=np.float64))
            self.assertEqual(result.dtype, np.float64)
            np.testing.assert_allclose(result, DW_EXAMPLE)

    def test_shape_mismatch(self):
        W = np.array(W_EXAMPLE)
        levels = hillis_steele_scan_forward(W)[1]
        for bad in [np.ones((2, 2, 2)), np.ones((4, 2, 2)), np.ones((1, 2, 2)),
                    np.ones((3, 3, 3)), np.ones((3, 2))]:
            with self.assertRaises(ValueError):
                prefix_products_backward(W, bad)
            with self.assertRaises(ValueError):
                hillis_steele_scan_backward(levels, bad)
            with self.assertRaises(ValueError):
                hillis_steele_scan_backward_batched(levels, bad)

    def test_levels_from_another_length(self):
        _, no_rounds = hillis_steele_scan_forward(np.ones((1, 2, 2)))
        _, two_rounds = hillis_steele_scan_forward(np.ones((3, 2, 2)))
        for backward in (hillis_steele_scan_backward, hillis_steele_scan_backward_batched):
            with self.assertRaises(ValueError):
                backward(no_rounds, np.ones((3, 2, 2)))
            with self.assertRaises(ValueError):
                backward(two_rounds[:1], np.ones((3, 2, 2)))


class ScanTests(unittest.TestCase):
    def test_number_of_rounds_and_steps(self):
        for n in range(0, 34):
            rounds = 0
            while 2 ** rounds < n:
                rounds += 1
            _, levels = hillis_steele_scan_forward(np.ones((n, 1, 1)))
            self.assertEqual([s for s, _ in levels], [2 ** k for k in range(rounds)])

    def test_first_snapshot_is_the_input(self):
        W = np.array(W_EXAMPLE)
        _, levels = hillis_steele_scan_forward(W)
        np.testing.assert_array_equal(levels[0][1], W)
        np.testing.assert_allclose(levels[1][1], [W[0], W[0] @ W[1], W[1] @ W[2]])

    def test_later_changes_do_not_reach_the_cache(self):
        W = np.array(W_EXAMPLE)
        P, levels = hillis_steele_scan_forward(W)
        W[:] = -1.0
        P[:] = -1.0
        dP = np.ones((3, 2, 2))
        for backward in (hillis_steele_scan_backward, hillis_steele_scan_backward_batched):
            np.testing.assert_allclose(backward(levels, dP), DW_EXAMPLE)
            np.testing.assert_allclose(backward(levels, dP), DW_EXAMPLE)  # reusable


class RandomizedTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = np.random.default_rng(12345)
        for trial in range(120):
            n, d = int(rng.integers(0, 11)), int(rng.integers(1, 4))
            W, dP = rng.normal(size=(n, d, d)), rng.normal(size=(n, d, d))
            W_before, dP_before = W.copy(), dP.copy()
            P, dW = brute_forward(W), brute_backward(W, dP)
            with self.subTest(trial=trial, n=n, d=d):
                np.testing.assert_allclose(prefix_products(W), P, atol=1e-9)
                np.testing.assert_allclose(
                    hillis_steele_scan_forward(W)[0], P, atol=1e-9)
                for backward in BACKWARDS:
                    np.testing.assert_allclose(backward(W, dP), dW, atol=1e-8)
                np.testing.assert_array_equal(W, W_before)
                np.testing.assert_array_equal(dP, dP_before)
                np.testing.assert_allclose(prefix_products_out(W, W), P, atol=1e-9)


if __name__ == "__main__":
    unittest.main()
