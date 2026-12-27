"""Checks for the PyTorch version of s049. They need torch, so the bank's test run skips them.

python3 check_tiny_lm_torch.py                                  checks the finished file
TINY_LM=tiny_lm_torch_todo python3 check_tiny_lm_torch.py       checks your practice file
"""
import importlib
import math
import os
import unittest

import torch

NAME = os.environ.get("TINY_LM", "tiny_lm_torch")
lm = importlib.import_module(NAME)


class TorchChecks(unittest.TestCase):
    def setUp(self):
        torch.manual_seed(0)
        torch.set_num_threads(1)

    def test_dataset_and_loader(self):
        data = lm.TokenDataset([5, 6, 7, 8, 9], 3)
        self.assertEqual(len(data), 2)
        self.assertEqual([t.tolist() for t in data[1]], [[6, 7, 8], [7, 8, 9]])
        for bad in (-1, 2):
            with self.assertRaises(IndexError):
                data[bad]
        shapes = [(tuple(x.shape), x.dtype) for x, _ in lm.make_loader(range(12), 4, 3, shuffle=False)]
        self.assertEqual(shapes, [((3, 4), torch.long), ((3, 4), torch.long), ((2, 4), torch.long)])

    def test_first_loss_is_near_uniform(self):
        model = lm.TinyLM(50, 8)
        x, y = torch.randint(50, (2, 16, 8))
        logits, loss = model(x, y)
        self.assertEqual(tuple(logits.shape), (16, 8, 50))
        self.assertAlmostEqual(loss.item(), math.log(50), delta=0.5)
        self.assertIsNone(model(x)[1])

    def test_future_tokens_do_not_change_earlier_scores(self):
        model = lm.TinyLM(9, 6, n_layers=2).double()
        for p in model.parameters():
            p.data.add_(torch.randn_like(p) * 0.5)
        x = torch.randint(9, (2, 6))
        full = model(x)[0]
        for end in range(1, 7):
            torch.testing.assert_close(model(x[:, :end])[0], full[:, :end], rtol=1e-9, atol=1e-9)

    def test_every_parameter_gets_a_gradient(self):
        model = lm.TinyLM(5, 4)
        model(torch.randint(5, (8, 4)), torch.randint(5, (8, 4)))[1].backward()
        for name, p in model.named_parameters():
            self.assertTrue(p.grad is not None and p.grad.abs().sum() > 0, name)

    def test_training_uses_more_than_the_last_token(self):
        tokens = [0, 1, 0, 2] * 10
        model = lm.TinyLM(3, 8)
        history = lm.train(model, lm.make_loader(tokens, 8, 8, shuffle=True), epochs=40)
        self.assertEqual(len(history), 40)
        floor = math.log(2) / 16
        loss = lm.evaluate(model, lm.make_loader(tokens, 8, 5, shuffle=False))
        self.assertTrue(floor - 1e-6 < loss < floor + 0.02, loss)
        self.assertEqual(lm.generate(model, torch.tensor([[0, 1]]), 10).tolist(), [[0, 1, 0, 2] * 3])


@unittest.skipUnless(NAME == "tiny_lm_torch", "the parameter names belong to the finished file")
class NumpyParity(unittest.TestCase):
    """The hand-written NumPy model must match autograd on the same weights."""

    def test_scores_loss_and_gradients_match(self):
        import numpy as np
        from solution import TinyLM as NumpyLM

        ours = NumpyLM(7, 6, d_model=8, n_heads=2, seed=1)
        rng = np.random.default_rng(1)
        for value in ours.params.values():
            value += rng.normal(0, 0.3, size=value.shape)
        model = lm.TinyLM(7, 6, d_model=8, n_heads=2).double()
        block = model.blocks[0]
        pairs = {  # name in params: (torch parameter, whether nn.Linear stores the transpose)
            "tok_emb": (model.tok_emb.weight, False), "pos_emb": (model.pos_emb.weight, False),
            "ln1_gain": (block.ln1.weight, False), "ln1_bias": (block.ln1.bias, False),
            "qkv": (block.attn.qkv.weight, True), "attn_out": (block.attn.out.weight, True),
            "ln2_gain": (block.ln2.weight, False), "ln2_bias": (block.ln2.bias, False),
            "mlp_in": (block.mlp[0].weight, True), "mlp_in_bias": (block.mlp[0].bias, False),
            "mlp_out": (block.mlp[2].weight, True), "mlp_out_bias": (block.mlp[2].bias, False),
            "ln3_gain": (model.ln_f.weight, False), "ln3_bias": (model.ln_f.bias, False),
            "head": (model.head.weight, True),
        }
        self.assertEqual(set(pairs), set(ours.params))
        self.assertEqual(len(pairs), len(list(model.parameters())))
        for name, (param, flip) in pairs.items():
            value = ours.params[name]
            param.data.copy_(torch.tensor(value.T if flip else value))
        x = rng.integers(0, 7, size=(3, 5))
        y = rng.integers(0, 7, size=(3, 5))
        y[0, 1] = -100
        logits, loss = model(torch.tensor(x), torch.tensor(y))
        loss.backward()
        our_loss, grads = ours.loss_and_grads(x, y)
        np.testing.assert_allclose(ours.forward(x), logits.detach().numpy(), rtol=1e-9, atol=1e-10)
        self.assertAlmostEqual(our_loss, loss.item(), places=10)
        for name, (param, flip) in pairs.items():
            theirs = param.grad.numpy()
            np.testing.assert_allclose(grads[name], theirs.T if flip else theirs, rtol=1e-8, atol=1e-10, err_msg=name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
