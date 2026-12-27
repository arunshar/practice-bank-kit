"""Practice file for s049: a small PyTorch repository with gaps. It needs torch.

My own version of the task. The interview's real file was not shown. Fill in each TODO, then
run: TINY_LM=tiny_lm_torch_todo python3 check_tiny_lm_torch.py
"""
import torch
import torch.nn.functional as F  # noqa: F401
from torch import nn
from torch.utils.data import DataLoader, Dataset  # noqa: F401


class TokenDataset(Dataset):
    def __init__(self, tokens, block_size):
        self.tokens = torch.as_tensor(tokens, dtype=torch.long)
        self.block_size = block_size

    def __len__(self):
        raise NotImplementedError("TODO 1: the number of windows")

    def __getitem__(self, i):
        raise NotImplementedError("TODO 2: the inputs and next-token targets of window i")


def make_loader(tokens, block_size, batch_size, shuffle, seed=0):
    raise NotImplementedError("TODO 3: a DataLoader over TokenDataset")


class TinyLM(nn.Module):
    def __init__(self, vocab_size, block_size, d_model=32, n_heads=2, n_layers=1):
        super().__init__()
        self.block_size = block_size
        raise NotImplementedError("TODO 4: the layers")

    def forward(self, idx, targets=None):
        """Return (logits of shape (B, T, V), mean loss or None when targets is None)."""
        raise NotImplementedError("TODO 5: the forward pass and the loss")


def train(model, loader, epochs, lr=1e-2, device="cpu"):
    """Return one mean loss per epoch."""
    raise NotImplementedError("TODO 6: the training loop")


def evaluate(model, loader, device="cpu"):
    """Return the mean loss per target."""
    raise NotImplementedError("TODO 7: the evaluation loop")


def generate(model, idx, max_new_tokens):
    """Greedy decoding for a (B, T) prompt. Return a (B, T + max_new_tokens) tensor."""
    raise NotImplementedError("TODO 8: decoding")
