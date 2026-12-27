"""Tests for o005. Expected values are literals or come from plain loops in this file."""

import math
import unittest

import numpy as np

from solution import (
    GPT,
    Adam,
    Config,
    GPTClassifier,
    KVCache,
    Tensor,
    causal_mask,
    cross_entropy,
    encode_number,
    generate,
    train_step,
)

STAIRS = np.array([[1, 1, 1, 2, 2, 2, 3, 3, 3]])


def shake(model, seed=5, size=0.4):
    """Give every parameter a clearly nonzero value, so that each part matters."""
    rng = np.random.default_rng(seed)
    for p in model.parameters():
        p.data = p.data + rng.normal(0.0, size, p.data.shape)
    return model


# ------------------------------------------------- plain Python reference model
def vec_mat(x, w, b):
    return [
        math.fsum(x[i] * w[i][j] for i in range(len(x))) + b[j] for j in range(len(b))
    ]


def norm(x, gain, shift):
    mean = math.fsum(x) / len(x)
    var = math.fsum((a - mean) ** 2 for a in x) / len(x)
    return [(a - mean) / math.sqrt(var + 1e-5) * g + s for a, g, s in zip(x, gain, shift)]


def slow_logits(model, row):
    """Score one sequence, one number at a time."""
    c = model.config
    p = {name: t.data.tolist() for name, t in model.named_parameters().items()}
    d = c.n_embd // c.n_head
    xs = [[a + b for a, b in zip(p["tok_emb"][t], p["pos_emb"][i])] for i, t in enumerate(row)]
    for n in range(c.n_layer):
        def lin(name, x):
            return vec_mat(x, p[f"blocks.{n}.{name}.weight"], p[f"blocks.{n}.{name}.bias"])

        def ln(name, x):
            return norm(x, p[f"blocks.{n}.{name}.weight"], p[f"blocks.{n}.{name}.bias"])

        normed = [ln("ln1", x) for x in xs]
        q = [lin("attn.query", x) for x in normed]
        k = [lin("attn.key", x) for x in normed]
        v = [lin("attn.value", x) for x in normed]
        after = []
        for i, x in enumerate(xs):
            joined = []
            for h in range(c.n_head):
                part = range(h * d, h * d + d)
                e = [
                    math.exp(sum(q[i][a] * k[j][a] for a in part) / math.sqrt(d))
                    for j in range(i + 1)
                ]
                joined += [
                    sum(e[j] * v[j][a] for j in range(i + 1)) / sum(e) for a in part
                ]
            after.append([a + b for a, b in zip(x, lin("attn.proj", joined))])
        xs = []
        for x in after:
            up = [max(a, 0.0) for a in lin("up", ln("ln2", x))]
            xs.append([a + b for a, b in zip(x, lin("down", up))])
    return [
        vec_mat(norm(x, p["ln_f.weight"], p["ln_f.bias"]), p["head.weight"], p["head.bias"])
        for x in xs
    ]


class ArrayCase(unittest.TestCase):
    def close(self, got, want, tol=1e-9):
        want = np.asarray(want, dtype=float)
        self.assertEqual(np.shape(got), want.shape)
        np.testing.assert_allclose(got, want, rtol=0, atol=tol)


# ================================================================ base problem
class TestBaseExamples(ArrayCase):
    def test_example_1_loss_of_equal_scores(self):
        loss = cross_entropy(Tensor(np.zeros((1, 2, 4))), [[3, 0]])
        self.assertAlmostEqual(loss.item(), math.log(4), places=12)

    def test_example_2_mask(self):
        want = [[1, 0, 0], [1, 1, 0], [1, 1, 1]]
        np.testing.assert_array_equal(causal_mask(3), np.array(want, dtype=bool))

    def test_example_3_stairs_converge(self):
        model = GPT(Config(vocab_size=4, block_size=8))
        optimizer = Adam(model.parameters(), lr=1e-2)
        x, y = STAIRS[:, :-1], STAIRS[:, 1:]
        first = train_step(model, optimizer, x, y)
        self.assertLess(abs(first - math.log(4)), 0.1)
        for _ in range(150):
            last = train_step(model, optimizer, x, y)
        # A model that cannot tell the first three positions apart stays above 0.238.
        self.assertLess(last, 0.02)
        np.testing.assert_array_equal(model.forward(x).data.argmax(-1), y)


class TestBaseModel(ArrayCase):
    def test_matches_plain_loops(self):
        rng = np.random.default_rng(11)
        for heads, dim, layers in [(1, 3, 1), (2, 2, 2), (3, 2, 1), (4, 1, 2), (2, 4, 1)]:
            for t in (1, 2, 5):
                with self.subTest(heads=heads, dim=dim, layers=layers, t=t):
                    c = Config(7, 5, layers, heads, heads * dim)
                    model = shake(GPT(c), seed=int(rng.integers(1000)))
                    x = rng.integers(0, 7, (2, t))
                    want = [slow_logits(model, row) for row in x.tolist()]
                    self.close(model.forward(x).data, want)

    def test_later_tokens_do_not_change_earlier_scores(self):
        model = shake(GPT(Config(6, 6, 2, 2, 8)))
        a = np.array([[1, 2, 3, 4, 5, 0]])
        for cut in range(1, 6):
            b = a.copy()
            b[0, cut:] = (b[0, cut:] + 1) % 6
            got, want = model.forward(b).data, model.forward(a).data
            np.testing.assert_allclose(got[:, :cut], want[:, :cut], rtol=0, atol=1e-12)
            self.assertGreater(np.abs(got[:, cut:] - want[:, cut:]).max(), 1e-3)

    def test_position_table(self):
        model = GPT(Config(vocab_size=3, block_size=9, n_embd=8))
        params = model.named_parameters()
        self.assertIn("pos_emb", params)
        table = params["pos_emb"].data
        self.assertEqual(table.shape, (9, 8))
        # All nine positions are usable, although the vocabulary has three tokens.
        self.assertEqual(model.forward([[0] * 9]).shape, (1, 9, 3))
        # Training tells the positions apart. The start value of the table is free.
        x, y = [[0] * 9], [[0, 1, 2, 2, 1, 0, 1, 1, 2]]
        optimizer = Adam(model.parameters(), lr=1e-2)
        for _ in range(5):
            train_step(model, optimizer, x, y)
        table = model.named_parameters()["pos_emb"].data
        for i in range(9):
            for j in range(i):
                self.assertGreater(np.abs(table[i] - table[j]).max(), 1e-6)

    def test_gradients_match_finite_differences(self):
        model = shake(GPT(Config(5, 4, 2, 2, 4)))
        x, y = np.array([[1, 2, 2, 4], [0, 3, 1, 1]]), np.array([[2, 2, 4, 0], [3, 1, 1, 2]])
        cross_entropy(model.forward(x), y).backward()
        rng = np.random.default_rng(3)
        for name, p in model.named_parameters().items():
            self.assertIsNotNone(p.grad, name)
            spots = [tuple(int(rng.integers(n)) for n in p.data.shape) for _ in range(3)]
            if name == "tok_emb":  # Tokens 1 and 2 repeat, so their rows get several parts.
                spots = list(np.ndindex(p.data.shape))
            for at in spots:
                old, eps = p.data[at], 1e-5
                p.data[at] = old + eps
                high = cross_entropy(model.forward(x), y).item()
                p.data[at] = old - eps
                low = cross_entropy(model.forward(x), y).item()
                p.data[at] = old
                self.assertAlmostEqual(p.grad[at], (high - low) / (2 * eps), places=6, msg=name)

    def test_bad_input(self):
        model = GPT(Config(4, 3))
        for bad in ([[0, 4]], [[-1, 0]], [[0, 0, 0, 0]], [0, 1], [[]], [[0.5]], [[True]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                model.forward(bad)
        self.assertEqual(model.forward([[3, 0, 3]]).shape, (1, 3, 4))
        for bad in [
            dict(n_embd=6, n_head=4), dict(n_head=0), dict(n_layer=-1),
            dict(n_embd=True, n_head=1), dict(dropout=1.0), dict(dropout=-0.1),
        ]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                Config(4, 3, **bad)


class TestBaseTraining(ArrayCase):
    def test_loss_by_hand(self):
        # Scores 0 and ln 3 give the probabilities 1/4 and 3/4.
        scores = Tensor([[0.0, math.log(3)], [0.0, math.log(3)]], requires_grad=True)
        loss = cross_entropy(scores, [0, 1])
        self.assertAlmostEqual(loss.item(), (math.log(4) + math.log(4 / 3)) / 2, places=12)
        loss.backward()
        self.close(scores.grad, [[-3 / 8, 3 / 8], [1 / 8, -1 / 8]])

    def test_loss_with_large_scores(self):
        self.assertAlmostEqual(cross_entropy(Tensor([[1000.0, 0.0]]), [1]).item(), 1000.0)

    def test_loss_bad_targets(self):
        for bad in ([[0, 3]], [[0, -1]], [0, 1], [[0]], [[0.0, 1.0]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                cross_entropy(Tensor(np.zeros((1, 2, 3))), bad)

    def test_one_step_moves_every_parameter(self):
        model = GPT(Config(4, 8))
        before = {n: p.data.copy() for n, p in model.named_parameters().items()}
        train_step(model, Adam(model.parameters()), STAIRS[:, :-1], STAIRS[:, 1:])
        for name, p in model.named_parameters().items():
            self.assertFalse(np.array_equal(before[name], p.data), name)

    def test_gradients_do_not_pile_up(self):
        model = GPT(Config(4, 8))
        optimizer = Adam(model.parameters(), lr=0.0)
        grads = []
        for _ in range(2):
            train_step(model, optimizer, STAIRS[:, :-1], STAIRS[:, 1:])
            grads.append(model.named_parameters()["head.weight"].grad.copy())
        self.assertGreater(np.abs(grads[0]).max(), 0)
        self.close(grads[1], grads[0])

    def test_random_batch_cannot_beat_the_causal_limit(self):
        # Three sequences start with one token and two with another, and their next tokens
        # all differ. No causal model can have a mean loss below (3 ln 3 + 2 ln 2) / 64.
        data = np.random.default_rng(0).integers(0, 8, (8, 9))
        self.assertEqual(sorted(np.bincount(data[:, 0]))[-2:], [2, 3])
        limit = (3 * math.log(3) + 2 * math.log(2)) / 64
        model = GPT(Config(vocab_size=8, block_size=8))
        optimizer = Adam(model.parameters(), lr=1e-2)
        for _ in range(301):
            last = train_step(model, optimizer, data[:, :-1], data[:, 1:])
        self.assertGreater(last, limit - 1e-9)
        self.assertLess(last, limit + 0.01)

    def test_returned_loss_is_from_before_the_update(self):
        model = GPT(Config(4, 8))
        x, y = STAIRS[:, :-1], STAIRS[:, 1:]
        want = cross_entropy(model.forward(x), y).item()
        self.assertAlmostEqual(train_step(model, Adam(model.parameters()), x, y), want, places=12)

    def test_same_seed_gives_same_run(self):
        runs = []
        for _ in range(2):
            model = GPT(Config(4, 8, dropout=0.2, seed=9))
            optimizer = Adam(model.parameters())
            runs.append(
                [train_step(model, optimizer, STAIRS[:, :-1], STAIRS[:, 1:]) for _ in range(5)]
            )
        self.assertEqual(runs[0], runs[1])

    def test_backward_needs_one_number(self):
        with self.assertRaises(ValueError):
            Tensor([1.0, 2.0], requires_grad=True).backward()
        with self.assertRaises(ValueError):
            Tensor(1.0).backward()


# ==================================================================== KV cache
class TestCache(ArrayCase):
    def setUp(self):
        self.model = shake(GPT(Config(6, 8, 2, 2, 8)))
        self.model.eval()

    def test_example_4_mask_with_a_past(self):
        want = [[1, 1, 1, 1, 0], [1, 1, 1, 1, 1]]
        np.testing.assert_array_equal(causal_mask(2, 3), np.array(want, dtype=bool))
        np.testing.assert_array_equal(causal_mask(1, 3), np.ones((1, 4), dtype=bool))
        self.assertEqual(causal_mask(0, 2).shape, (0, 2))
        for bad in ((-1, 0), (1, -1), (True, 0), (1.0, 0)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                causal_mask(*bad)

    def test_chunks_match_the_full_pass(self):
        rng = np.random.default_rng(21)
        cache = KVCache(2)
        plans = [[1] * 8, [8], [3, 5], [1, 4, 3], [5, 1, 2]]
        for _ in range(15):
            left, plan = 8, []
            while left:
                plan.append(int(rng.integers(1, left + 1)))
                left -= plan[-1]
            plans.append(plan)
        for plan in plans:
            with self.subTest(plan=plan):
                x = rng.integers(0, 6, (int(rng.integers(1, 4)), 8))
                full = self.model.forward(x).data
                cache.reset()
                start, parts = 0, []
                for size in plan:
                    chunk = x[:, start : start + size]
                    parts.append(self.model.forward(chunk, cache).data)
                    start += size
                    self.assertEqual(cache.length, start)
                self.close(np.concatenate(parts, axis=1), full)

    def test_later_chunk_tokens_do_not_change_earlier_scores(self):
        results = []
        for tail in (0, 4):
            cache = KVCache(2)
            self.model.forward([[1, 2, 3]], cache)
            results.append(self.model.forward([[5, 1, tail]], cache).data)
        self.close(results[0][:, :2], results[1][:, :2], 1e-12)
        self.assertGreater(np.abs(results[0][:, 2] - results[1][:, 2]).max(), 1e-3)

    def test_shapes_and_reset(self):
        cache = KVCache(2)
        self.assertEqual((cache.length, cache.batch), (0, 0))
        self.model.forward([[1, 2, 3], [3, 2, 1]], cache)
        self.assertEqual((cache.length, cache.batch), (3, 2))
        for layer in (0, 1):
            self.assertEqual(cache.layer_length(layer), 3)
            k, v = cache.append(layer, np.zeros((2, 2, 1, 4)), np.ones((2, 2, 1, 4)))
            self.assertEqual((k.shape, v.shape), ((2, 2, 4, 4), (2, 2, 4, 4)))
            self.assertEqual((k[0, 0, -1, 0], v[0, 0, -1, 0]), (0.0, 1.0))
        cache.reset()
        self.assertEqual([cache.layer_length(n) for n in (0, 1)], [0, 0])
        self.close(self.model.forward([[4, 5]], cache).data, self.model.forward([[4, 5]]).data)

    def test_failed_call_leaves_the_cache_alone(self):
        cache = KVCache(2)
        self.model.forward([[1, 2, 3, 4, 5, 0]], cache)
        for bad in ([[1, 1, 1]], [[9]], [[-1]], [[1], [2]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.model.forward(bad, cache)
            self.assertEqual([cache.layer_length(n) for n in (0, 1)], [6, 6])
        self.model.forward([[1, 1]], cache)  # This call fills the last two positions.
        self.assertEqual(cache.length, 8)
        with self.assertRaises(ValueError):
            self.model.forward([[1]], cache)

    def test_bad_cache_use(self):
        with self.assertRaises(ValueError):
            self.model.forward([[1]], KVCache(3))
        for bad in (0, -1, True):
            with self.assertRaises(ValueError):
                KVCache(bad)
        cache = KVCache(2)
        good = np.zeros((1, 2, 1, 4))
        cache.append(0, good, good)
        for layer, k, v in [
            (-1, good, good), (2, good, good), (0, good, good[:, :1]),
            (0, np.zeros((1, 3, 1, 4)), np.zeros((1, 3, 1, 4))), (0, good[0], good[0]),
        ]:
            with self.assertRaises(ValueError):
                cache.append(layer, k, v)
        self.assertEqual(cache.length, 1)

    def test_stored_arrays_are_copies(self):
        cache = KVCache(1)
        k = np.ones((1, 1, 1, 1))
        cache.append(0, k, k)
        k[:] = 7
        got, _ = cache.append(0, k, k)
        self.assertEqual(got.ravel().tolist(), [1.0, 7.0])

    def test_dropout_is_off_in_eval_mode(self):
        model = shake(GPT(Config(6, 8, 2, 2, 8, dropout=0.5)))
        x = [[1, 2, 3, 4]]
        self.assertGreater(np.abs(model.forward(x).data - model.forward(x).data).max(), 1e-6)
        with self.assertRaises(ValueError):
            model.forward(x, KVCache(2))
        model.eval()
        want = [slow_logits(model, x[0])]
        self.close(model.forward(x).data, want)
        self.close(model.forward(x, KVCache(2)).data, want)

    def test_generate(self):
        rng = np.random.default_rng(8)
        for seed in range(6):
            model = shake(GPT(Config(6, 8, 2, 2, 8)), seed=seed)
            prompt = rng.integers(0, 6, (2, 3))
            rows = prompt.tolist()
            for row in rows:
                for _ in range(6):
                    scores = slow_logits(model, row)[-1]
                    row.append(scores.index(max(scores)))
            for use_cache in (True, False):
                got = generate(model, prompt, 6, use_cache)
                self.assertEqual(got.tolist(), rows)

    def test_generate_limits(self):
        self.assertEqual(generate(self.model, [[1, 2]], 0).tolist(), [[1, 2]])
        self.assertEqual(generate(self.model, [[1, 2]], 7).shape, (1, 9))
        for use_cache in (True, False):
            for prompt, n in [([[1, 2]], 8), ([[1] * 9], 0), ([[1]], -1), ([1], 1), ([[6]], 1)]:
                with self.subTest(prompt=prompt, n=n), self.assertRaises(ValueError):
                    generate(self.model, prompt, n, use_cache)

    def test_generate_tie_goes_to_the_smallest_id(self):
        for p in self.model.parameters():
            p.data = np.zeros_like(p.data)
        self.assertEqual(generate(self.model, [[5]], 2).tolist(), [[5, 0, 0]])


# ================================================================== classifier
class TestClassifier(ArrayCase):
    def test_example_5_digits(self):
        self.assertEqual(encode_number(47, 3), [0, 4, 7])
        self.assertEqual(encode_number(0, 2), [0, 0])
        self.assertEqual(encode_number(999, 3), [9, 9, 9])
        for bad in ((1000, 3), (-1, 3), (True, 3), (1.0, 3), (0, 0)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                encode_number(*bad)

    def test_learns_odd_and_even(self):
        order = np.random.default_rng(1).permutation(1000)
        digits = np.array([encode_number(int(n), 3) for n in order])
        labels = order % 2
        for pool in ("mean", "last"):
            with self.subTest(pool=pool):
                model = GPTClassifier(Config(10, 3, 1, 2, 16), pool=pool)
                optimizer = Adam(model.parameters())
                for step in range(80):
                    at = slice(step % 8 * 64, step % 8 * 64 + 64)
                    train_step(model, optimizer, digits[at], labels[at])
                got = model.predict(digits[512:])  # These numbers were not trained on.
                self.assertEqual((got == labels[512:]).mean(), 1.0)

    def test_pooling_by_hand(self):
        # Both models have the same weights. A token never sees a later one, so the scores of
        # the "last" model on the first i tokens are the scores of token i alone.
        def make(pool):
            return shake(GPTClassifier(Config(5, 4, 1, 2, 4), n_classes=3, pool=pool))

        x, lengths = np.array([[1, 2, 3, 4], [4, 3, 0, 0]]), [4, 2]
        single = make("last")
        for pool in ("mean", "last"):
            model = make(pool)
            want = []
            for row, n in zip(x, lengths):
                each = [single.forward([row[:i]]).data[0] for i in range(1, n + 1)]
                want.append(sum(each) / n if pool == "mean" else each[-1])
            self.close(model.forward(x, lengths).data, want)
            self.assertEqual(model.predict(x, lengths).tolist(), np.argmax(want, 1).tolist())

    def test_padding_does_not_matter(self):
        for pool in ("mean", "last"):
            model = shake(GPTClassifier(Config(5, 4, 2, 2, 4), pool=pool))
            alone = model.forward([[4, 3]]).data
            for filler in ([0, 0], [1, 2]):
                self.close(model.forward([[4, 3] + filler], [2]).data, alone)
            self.close(model.forward([[4, 3]], [2]).data, alone)

    def test_old_head_is_gone_and_all_parameters_train(self):
        model = GPTClassifier(Config(10, 3, 1, 2, 4))
        names = model.named_parameters()
        self.assertNotIn("body.head.weight", names)
        self.assertEqual(names["head.weight"].shape, (4, 2))
        cross_entropy(model.forward([[1, 2, 3], [3, 4, 5]]), [1, 0]).backward()
        for name, p in names.items():
            self.assertIsNotNone(p.grad, name)

    def test_bad_input(self):
        model = GPTClassifier(Config(5, 4))
        for bad in ([0], [3], [-1], [1, 1], [1.0], [[1]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                model.forward([[1, 2]], bad)
        for bad in (dict(pool="max"), dict(n_classes=1), dict(n_classes=True)):
            with self.assertRaises(ValueError):
                GPTClassifier(Config(5, 4), **bad)


if __name__ == "__main__":
    unittest.main()
