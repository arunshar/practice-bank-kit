"""Tests for o027. Every expected value comes from literals or from plain loops here."""

import unittest

import numpy as np

from solution import (
    ColumnShardedLinear,
    Comm,
    RowShardedLinear,
    ShardedMLP,
    dense_grads,
    mlp_shapes,
    numerical_gradient,
    shard_bounds,
)

X = [[1.0, 2.0], [3.0, 4.0]]
W = [[1.0, 0.0, 2.0], [0.0, 1.0, 1.0]]
Y = [[1.0, 2.0, 4.0], [3.0, 4.0, 10.0]]
DX = [[9.0, 6.0], [23.0, 14.0]]  # dL/dx for L = half the sum of squares of y
DW = [[10.0, 14.0, 34.0], [14.0, 20.0, 48.0]]


def copies(value, world):
    return [np.array(value, dtype=float) for _ in range(world)]


def loop_matmul(a, b):
    """Multiply with three plain loops, without any NumPy product."""
    out = np.zeros((len(a), len(b[0])))
    for i in range(len(a)):
        for j in range(len(b[0])):
            for k in range(len(b)):
                out[i, j] += a[i][k] * b[k][j]
    return out


def flip(a):
    return [[row[j] for row in a] for j in range(len(a[0]))]


class ShardCase(unittest.TestCase):
    def same(self, actual, expected, tol=1e-9):
        actual, expected = np.asarray(actual), np.asarray(expected, dtype=float)
        self.assertEqual(actual.shape, expected.shape)
        self.assertTrue(np.allclose(actual, expected, rtol=0, atol=tol), f"{actual} != {expected}")

    def on_every_device(self, parts, expected, world):
        self.assertEqual(len(parts), world)
        for part in parts:
            self.same(part, expected)


class TestDense(ShardCase):
    def test_example_1(self):
        dx, dw = dense_grads(X, W, Y)
        self.same(dx, DX)
        self.same(dw, DW)

    def test_bad_shapes(self):
        for x, w, dy in (([[1.0]], W, Y), (X, W, X), ([1.0, 2.0], W, Y), (X, W, [[1.0] * 3])):
            with self.assertRaises(ValueError):
                dense_grads(x, w, dy)


class TestShardsAndMessages(ShardCase):
    def test_example_2(self):
        self.assertEqual(shard_bounds(3, 2), [(0, 2), (2, 3)])
        self.assertEqual(shard_bounds(10, 4), [(0, 3), (3, 6), (6, 8), (8, 10)])

    def test_all_small_sizes(self):
        for size in range(1, 20):
            for world in range(1, size + 1):
                bounds = shard_bounds(size, world)
                self.assertEqual(len(bounds), world)
                self.assertEqual([i for a, b in bounds for i in range(a, b)], list(range(size)))
                lengths = [b - a for a, b in bounds]
                self.assertLessEqual(max(lengths) - min(lengths), 1)
                self.assertEqual(lengths, sorted(lengths, reverse=True))

    def test_bad_counts(self):
        for size, world in ((3, 0), (3, -1), (3, 4), (0, 1), (-2, 1), (3, 1.0), (3, True), (2.0, 1)):
            with self.assertRaises(ValueError):
                shard_bounds(size, world)
        for world in (0, -1, 1.5, True):
            with self.assertRaises(ValueError):
                Comm(world)

    def test_comm_results_are_separate_copies(self):
        comm = Comm(2)
        a, b = np.array([[1.0], [2.0]]), np.array([[10.0], [20.0]])
        total = comm.all_reduce_sum([a, b])
        joined = comm.all_gather_columns([a, b])
        self.on_every_device(total, [[11], [22]], 2)
        self.on_every_device(joined, [[1, 10], [2, 20]], 2)
        self.assertEqual(comm.calls, ["all_reduce_sum", "all_gather_columns"])
        total[0][0, 0] = joined[0][0, 0] = 99
        self.assertEqual((total[1][0, 0], joined[1][0, 0]), (11, 1))
        self.assertEqual((a[0, 0], b[0, 0]), (1, 10))

    def test_comm_errors(self):
        comm = Comm(2)
        one = np.ones((2, 1))
        for bad in ([one], [one, np.ones((2, 2))], [one] * 3):
            with self.assertRaises(ValueError):
                comm.all_reduce_sum(bad)
        for bad in ([one], [one, np.ones((3, 1))], [np.ones(2), np.ones(2)]):
            with self.assertRaises(ValueError):
                comm.all_gather_columns(bad)
        self.assertEqual(comm.calls, [])


class TestColumnLayer(ShardCase):
    def test_example_3(self):
        layer = ColumnShardedLinear(W, 2)
        self.same(layer.weights[0], [[1, 0], [0, 1]])
        self.same(layer.weights[1], [[2], [1]])
        self.on_every_device(layer.forward(copies(X, 2)), Y, 2)
        self.on_every_device(layer.backward(copies(Y, 2)), DX, 2)
        self.same(layer.weight_grads[0], [[10, 14], [14, 20]])
        self.same(layer.weight_grads[1], [[34], [48]])
        self.same(layer.full_grads()[0], DW)
        self.assertIsNone(layer.full_grads()[1])

    def test_split_output_with_bias(self):
        layer = ColumnShardedLinear(W, 2, bias=[10, 20, 30], gather_output=False)
        out = layer.forward(copies(X, 2))
        self.same(out[0], [[11, 22], [13, 24]])
        self.same(out[1], [[34], [40]])
        dx = layer.backward([np.array([[1.0, 2.0], [3.0, 4.0]]), np.array([[4.0], [10.0]])])
        self.on_every_device(dx, DX, 2)
        self.same(layer.full_grads()[0], DW)
        self.same(layer.full_grads()[1], [4, 6, 14])
        self.assertEqual(len(layer.comm.calls), 1)


class TestRowLayer(ShardCase):
    def test_example_4(self):
        layer = RowShardedLinear(W, 2, bias=[10, 20, 30])
        self.same(layer.weights[0], [[1, 0, 2]])
        self.same(layer.weights[1], [[0, 1, 1]])
        self.on_every_device(layer.forward(copies(X, 2)), [[11, 22, 34], [13, 24, 40]], 2)
        self.on_every_device(layer.backward(copies(Y, 2)), DX, 2)
        self.same(layer.weight_grads[0], [[10, 14, 34]])
        self.same(layer.weight_grads[1], [[14, 20, 48]])
        self.on_every_device(layer.bias_grads, [4, 6, 14], 2)
        self.same(layer.full_grads()[0], DW)
        self.same(layer.full_grads()[1], [4, 6, 14])

    def test_split_input(self):
        layer = RowShardedLinear(W, 2, input_is_sharded=True)
        parts = [np.array([[1.0], [3.0]]), np.array([[2.0], [4.0]])]
        self.on_every_device(layer.forward(parts), Y, 2)
        dx = layer.backward(copies(Y, 2))
        self.same(dx[0], [[9], [23]])
        self.same(dx[1], [[6], [14]])
        self.assertIsNone(layer.full_grads()[1])
        self.assertEqual(len(layer.comm.calls), 1)


class TestLayerRules(ShardCase):
    def layers(self):
        return ColumnShardedLinear(W, 2, [1, 2, 3]), RowShardedLinear(W, 2, [1, 2, 3])

    def test_gradients_add_up_until_zero_grad(self):
        for layer in self.layers():
            for _ in range(2):
                layer.forward(copies(X, 2))
                layer.backward(copies(Y, 2))
            self.same(layer.full_grads()[0], 2 * np.array(DW))
            self.same(layer.full_grads()[1], [8, 12, 28])
            layer.zero_grad()
            self.same(layer.full_grads()[0], np.zeros((2, 3)))
            self.same(layer.full_grads()[1], np.zeros(3))

    def test_accumulation_over_batches_of_different_size(self):
        x2, y2 = [[-2.0, 0.0]], [[0.0, -1.0, 3.0]]
        for layer in self.layers():
            for x, dy in ((X, Y), (x2, y2)):
                layer.forward(copies(x, 2))
                layer.backward(copies(dy, 2))
            self.same(layer.full_grads()[0], [[10, 16, 28], [14, 20, 48]])
            self.same(layer.full_grads()[1], [4, 5, 17])

    def test_results_share_no_memory_with_the_layer(self):
        for layer in self.layers():
            out = layer.forward(copies(X, 2))
            out[0][:] = 99
            self.same(out[1], np.array(Y) + [1, 2, 3])
            dx = layer.backward(copies(Y, 2))
            dx[0][:] = 99
            self.same(dx[1], DX)
            layer.full_grads()[1][:] = 99
            self.same(layer.full_grads()[0], DW)
            self.same(layer.full_grads()[1], [4, 6, 14])

    def test_rejected_gradient_leaves_the_layer_usable(self):
        for layer in self.layers():
            layer.forward(copies(X, 2))
            with self.assertRaises(ValueError):
                layer.backward([np.ones((5, 3))] * 2)
            self.on_every_device(layer.backward(copies(Y, 2)), DX, 2)
            self.same(layer.full_grads()[0], DW)

    def test_order_of_calls(self):
        for layer in self.layers():
            with self.assertRaises(RuntimeError):
                layer.backward(copies(Y, 2))
            layer.forward(copies(X, 2))
            layer.backward(copies(Y, 2))
            with self.assertRaises(RuntimeError):
                layer.backward(copies(Y, 2))

    def test_caller_may_change_its_arrays(self):
        for kind in (ColumnShardedLinear, RowShardedLinear):
            weight, x = np.array(W), copies(X, 2)
            layer = kind(weight, 2)
            layer.forward(x)
            weight[:] = 0
            for part in x:
                part[:] = 0
            self.on_every_device(layer.backward(copies(Y, 2)), DX, 2)
            self.same(layer.full_grads()[0], DW)

    def test_message_budget(self):
        for layer in self.layers():
            layer.forward(copies(X, 2))
            self.assertLessEqual(len(layer.comm.calls), 1)
            layer.backward(copies(Y, 2))
            self.assertLessEqual(len(layer.comm.calls), 2)

    def test_bad_input(self):
        for layer in self.layers():
            wrong = (copies(X, 1), copies(X, 3), copies(Y, 2), [np.array(X), np.ones((3, 2))],
                     [[1.0, 2.0]] * 2, [[["a", "b"]]] * 2, [np.ones((0, 2))] * 2)
            for x in wrong:
                with self.assertRaises(ValueError):
                    layer.forward(x)
            layer.forward(copies(X, 2))
            for dy in (copies(Y, 1), copies(X, 2), [np.ones((5, 3))] * 2):
                with self.assertRaises(ValueError):
                    layer.backward(dy)

    def test_bad_construction(self):
        for kind, too_many in ((ColumnShardedLinear, 4), (RowShardedLinear, 3)):
            for world in (0, -1, too_many):
                with self.assertRaises(ValueError):
                    kind(W, world)
            with self.assertRaises(ValueError):
                kind(W, 2, bias=[1, 2])
            with self.assertRaises(ValueError):
                kind([1, 2], 1)
            with self.assertRaises(ValueError):
                kind(W, 2, comm=Comm(1))


class TestUnusualValues(ShardCase):
    def test_boolean_arrays_are_rejected(self):
        flags = [[True, False], [False, True]]
        with self.assertRaises(ValueError):
            dense_grads(flags, W, Y)
        for kind in (ColumnShardedLinear, RowShardedLinear):
            with self.assertRaises(ValueError):
                kind(flags, 1)
            with self.assertRaises(ValueError):
                kind(W, 2).forward([np.array(flags)] * 2)

    def test_nan_stays_in_its_own_row(self):
        # Row 1 of x holds NaN. Row 0 of every result must not notice it.
        x = [[1.0, 2.0], [float("nan"), 4.0]]
        for kind in (ColumnShardedLinear, RowShardedLinear):
            layer = kind(W, 2)
            for out in layer.forward(copies(x, 2)):
                self.same(out[:1], Y[:1])
                self.assertTrue(np.isnan(out[1]).any())
            self.on_every_device(layer.backward(copies(Y, 2)), DX, 2)
            self.assertTrue(np.isnan(layer.full_grads()[0]).any())


class TestRandomLayers(ShardCase):
    def test_against_plain_loops(self):
        rng = np.random.default_rng(27)
        for _ in range(120):
            n, d, m = (int(v) for v in rng.integers(1, 7, size=3))
            x, w = rng.normal(size=(n, d)), rng.normal(size=(d, m))
            dy, bias = rng.normal(size=(n, m)), rng.normal(size=m)
            y = loop_matmul(x, w) + bias
            dx, dw = loop_matmul(dy, flip(w)), loop_matmul(flip(x), dy)
            db = [sum(dy[i][j] for i in range(n)) for j in range(m)]
            for kind, limit in ((ColumnShardedLinear, m), (RowShardedLinear, d)):
                world = int(rng.integers(1, limit + 1))
                layer = kind(w, world, bias)
                self.on_every_device(layer.forward(copies(x, world)), y, world)
                self.on_every_device(layer.backward(copies(dy, world)), dx, world)
                self.same(layer.full_grads()[0], dw)
                self.same(layer.full_grads()[1], db)
            self.same(dense_grads(x, w, dy)[0], dx)
            self.same(dense_grads(x, w, dy)[1], dw)


class TestMLP(ShardCase):
    W1 = [[1.0, -1.0, 2.0], [1.0, 1.0, -1.0]]
    B1 = [0.0, 0.0, 1.0]
    W2 = [[1.0], [10.0], [100.0]]
    B2 = [5.0]

    def test_example_5(self):
        for world in (1, 2, 3):
            net = ShardedMLP(self.W1, self.B1, self.W2, self.B2, world)
            self.on_every_device(net.forward(copies([[2.0, 1.0]], world)), [[408]], world)
            self.on_every_device(net.backward(copies([[1.0]], world)), [[201, -99]], world)
            self.same(net.first.full_grads()[0], [[2, 0, 200], [1, 0, 100]])
            self.same(net.first.full_grads()[1], [1, 0, 100])
            self.same(net.second.full_grads()[0], [[3], [0], [4]])
            self.same(net.second.full_grads()[1], [1])
            self.assertLessEqual(len(net.comm.calls), 2)
            net.zero_grad()
            self.same(net.first.full_grads()[0], np.zeros((2, 3)))
            self.same(net.second.full_grads()[1], [0])

    def test_two_batches_add_up_to_one_joined_batch(self):
        x1, x2 = [[2.0, 1.0]], [[-1.0, 0.5], [0.25, -3.0]]
        dy1, dy2 = [[1.0]], [[-2.0], [4.0]]
        for world in (1, 2, 3):
            parts = ShardedMLP(self.W1, self.B1, self.W2, self.B2, world)
            whole = ShardedMLP(self.W1, self.B1, self.W2, self.B2, world)
            for x, dy in ((x1, dy1), (x2, dy2)):
                parts.forward(copies(x, world))
                parts.backward(copies(dy, world))
            whole.forward(copies(x1 + x2, world))
            whole.backward(copies(dy1 + dy2, world))
            for a, b in ((parts.first, whole.first), (parts.second, whole.second)):
                self.same(a.full_grads()[0], b.full_grads()[0])
                self.same(a.full_grads()[1], b.full_grads()[1])

    def test_slope_at_zero(self):
        net = ShardedMLP([[1.0, 1.0]], [0.0, 1.0], [[7.0], [3.0]], [0.0], 2)
        self.on_every_device(net.forward(copies([[0.0]], 2)), [[3]], 2)
        self.on_every_device(net.backward(copies([[1.0]], 2)), [[3]], 2)

    def test_negative_gradient_passes_an_active_unit(self):
        net = ShardedMLP([[1.0, 1.0]], [0.0, 0.0], [[2.0], [3.0]], [0.0], 2)
        net.forward(copies([[4.0]], 2))
        self.on_every_device(net.backward(copies([[-1.0]], 2)), [[-5]], 2)

    def test_errors(self):
        with self.assertRaises(ValueError):
            ShardedMLP(self.W1, self.B1, [[1.0], [2.0]], self.B2, 2)
        net = ShardedMLP(self.W1, self.B1, self.W2, self.B2, 2)
        with self.assertRaises(RuntimeError):
            net.backward(copies([[1.0]], 2))
        net.forward(copies([[2.0, 1.0]], 2))
        net.backward(copies([[1.0]], 2))
        with self.assertRaises(RuntimeError):
            net.backward(copies([[1.0]], 2))

    def test_random_nets_against_differences(self):
        """Compare with differences of a loss that is computed by plain loops here."""
        rng = np.random.default_rng(270)
        eps = 1e-6
        for _ in range(12):
            n, d, h, m = (int(v) for v in rng.integers(1, 5, size=4))
            args = [rng.normal(size=s) for s in ((n, d), (d, h), (h,), (h, m), (m,))]
            coef = rng.normal(size=(n, m))

            def plain(x, w1, b1, w2, b2):
                hidden = loop_matmul(x, w1) + b1
                return loop_matmul(np.where(hidden > 0, hidden, 0.0), w2) + b2

            if np.abs(loop_matmul(args[0], args[1]) + args[2]).min() < 1e-3:
                continue  # A kink this close would spoil the difference.
            world = int(rng.integers(1, h + 1))
            net = ShardedMLP(*args[1:], world)
            self.on_every_device(net.forward(copies(args[0], world)), plain(*args), world)
            dx = net.backward(copies(coef, world))
            found = [dx[-1], *net.first.full_grads(), *net.second.full_grads()]
            for k, value in enumerate(args):
                expected = np.zeros_like(value)
                for index in np.ndindex(value.shape):
                    sides = []
                    for step in (eps, -eps):
                        moved = [a.copy() for a in args]
                        moved[k][index] += step
                        sides.append(float((plain(*moved) * coef).sum()))
                    expected[index] = (sides[0] - sides[1]) / (2 * eps)
                self.same(found[k], expected, tol=1e-6)


class TestShapeTable(ShardCase):
    def test_example_7(self):
        table = mlp_shapes(2, 3, 5, 4, 2)
        self.assertEqual(table["x"], [(2, 3), (2, 3)])
        self.assertEqual(table["w1"], [(3, 3), (3, 2)])
        self.assertEqual(table["b1"], [(3,), (2,)])
        self.assertEqual(table["hidden"], [(2, 3), (2, 2)])
        self.assertEqual(table["w2"], [(3, 4), (2, 4)])
        self.assertEqual(table["b2"], [(4,), (4,)])
        self.assertEqual(table["y"], [(2, 4), (2, 4)])
        names = ["x", "w1", "b1", "hidden", "w2", "b2", "y"]
        self.assertEqual(set(table), {*names, *(f"d_{name}" for name in names)})
        for name in names:
            self.assertEqual(table[f"d_{name}"], table[name])

    def test_matches_a_real_pass(self):
        for n, d, h, m in ((2, 3, 5, 4), (1, 1, 1, 1), (4, 2, 3, 3), (3, 4, 7, 2)):
            for world in range(1, h + 1):
                table = mlp_shapes(n, d, h, m, world)
                net = ShardedMLP(np.ones((d, h)), np.ones(h), np.ones((h, m)), np.ones(m), world)
                out = net.forward([np.ones((n, d))] * world)
                dx = net.backward([np.ones((n, m))] * world)
                found = {
                    "y": out, "d_x": dx, "w1": net.first.weights, "b1": net.first.biases,
                    "w2": net.second.weights, "b2": net.second.biases,
                    "d_w1": net.first.weight_grads, "d_b1": net.first.bias_grads,
                    "d_w2": net.second.weight_grads, "d_b2": net.second.bias_grads,
                }
                for name, parts in found.items():
                    self.assertEqual([part.shape for part in parts], table[name], name)

    def test_bad_sizes(self):
        for sizes in ((0, 1, 1, 1, 1), (1, -1, 1, 1, 1), (1, 1, 0, 1, 1), (1, 1, 1, 0, 1),
                      (1, 1, 2, 1, 3), (1, 1, 2, 1, 0), (1.0, 1, 1, 1, 1), (1, True, 1, 1, 1)):
            with self.assertRaises(ValueError):
                mlp_shapes(*sizes)


class TestNumericalGradient(ShardCase):
    def test_example_6(self):
        point = np.array([[1.0, -2.0], [0.5, 3.0]])
        grad = numerical_gradient(lambda p: float((p * p).sum()), point)
        self.same(grad, [[2, -4], [1, 6]], tol=1e-6)
        self.same(point, [[1, -2], [0.5, 3]])

    def test_second_order_accuracy(self):
        # For p cubed at 1 the central estimate is off by eps squared only.
        grad = numerical_gradient(lambda p: float(p[0] ** 3), [1.0], eps=1e-2)
        self.assertAlmostEqual(float(grad[0]), 3.0001, places=9)

    def test_bad_eps(self):
        for eps in (0, -1e-5, float("nan")):
            with self.assertRaises(ValueError):
                numerical_gradient(lambda p: 0.0, [1.0], eps)


if __name__ == "__main__":
    unittest.main()
