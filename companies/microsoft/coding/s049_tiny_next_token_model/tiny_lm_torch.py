"""The completed PyTorch repository for s049, in one file. It needs torch.

Run it with: python3 tiny_lm_torch.py
Check it with: python3 check_tiny_lm_torch.py
"""
import math

import torch
import torch.nn.functional as F
from torch import nn
from torch.utils.data import DataLoader, Dataset


class TokenDataset(Dataset):
    def __init__(self, tokens, block_size):
        self.tokens = torch.as_tensor(tokens, dtype=torch.long)
        self.block_size = block_size
        if len(self.tokens) < block_size + 1:
            raise ValueError("the text needs at least block_size + 1 tokens")

    def __len__(self):
        return len(self.tokens) - self.block_size

    def __getitem__(self, i):
        if not 0 <= i < len(self):
            raise IndexError(i)                            # a plain for loop stops here
        chunk = self.tokens[i : i + self.block_size + 1]
        return chunk[:-1], chunk[1:]                       # the target is the next token


def make_loader(tokens, block_size, batch_size, shuffle, seed=0):
    return DataLoader(TokenDataset(tokens, block_size), batch_size=batch_size, shuffle=shuffle,
                      generator=torch.Generator().manual_seed(seed))


class CausalSelfAttention(nn.Module):
    def __init__(self, d_model, n_heads, block_size):
        super().__init__()
        if d_model % n_heads:
            raise ValueError("n_heads must divide d_model")
        self.n_heads = n_heads
        self.qkv = nn.Linear(d_model, 3 * d_model, bias=False)
        self.out = nn.Linear(d_model, d_model, bias=False)
        # A buffer moves with model.to(device), and the optimizer does not train it.
        future = torch.triu(torch.ones(block_size, block_size, dtype=torch.bool), diagonal=1)
        self.register_buffer("future", future, persistent=False)

    def forward(self, x):
        B, T, D = x.shape
        q, k, v = self.qkv(x).view(B, T, 3, self.n_heads, D // self.n_heads).permute(2, 0, 3, 1, 4)
        scores = q @ k.transpose(-2, -1) / math.sqrt(q.size(-1))           # (B, H, T, T)
        weights = scores.masked_fill(self.future[:T, :T], float("-inf")).softmax(dim=-1)
        return self.out((weights @ v).transpose(1, 2).reshape(B, T, D))


class Block(nn.Module):
    def __init__(self, d_model, n_heads, block_size):
        super().__init__()
        self.ln1 = nn.LayerNorm(d_model)
        self.attn = CausalSelfAttention(d_model, n_heads, block_size)
        self.ln2 = nn.LayerNorm(d_model)
        self.mlp = nn.Sequential(nn.Linear(d_model, 4 * d_model), nn.ReLU(), nn.Linear(4 * d_model, d_model))

    def forward(self, x):
        x = x + self.attn(self.ln1(x))
        return x + self.mlp(self.ln2(x))


class TinyLM(nn.Module):
    def __init__(self, vocab_size, block_size, d_model=32, n_heads=2, n_layers=1):
        super().__init__()
        self.block_size = block_size
        self.tok_emb = nn.Embedding(vocab_size, d_model)
        self.pos_emb = nn.Embedding(block_size, d_model)
        self.blocks = nn.ModuleList(Block(d_model, n_heads, block_size) for _ in range(n_layers))
        self.ln_f = nn.LayerNorm(d_model)
        self.head = nn.Linear(d_model, vocab_size, bias=False)
        self.apply(self._init)

    @staticmethod
    def _init(module):
        if isinstance(module, (nn.Linear, nn.Embedding)):
            nn.init.normal_(module.weight, std=0.02)
        if isinstance(module, nn.Linear) and module.bias is not None:
            nn.init.zeros_(module.bias)

    def forward(self, idx, targets=None):
        B, T = idx.shape
        if T > self.block_size:
            raise ValueError("the window is longer than block_size")
        x = self.tok_emb(idx) + self.pos_emb(torch.arange(T, device=idx.device))
        for block in self.blocks:
            x = block(x)
        logits = self.head(self.ln_f(x))                                   # (B, T, V)
        if targets is None:
            return logits, None
        # cross_entropy wants (N, V) scores and (N,) class ids. It applies log-softmax itself.
        loss = F.cross_entropy(logits.reshape(B * T, -1), targets.reshape(B * T), ignore_index=-100)
        return logits, loss


def train(model, loader, epochs, lr=1e-2, device="cpu"):
    model.to(device).train()
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr)
    history = []
    for _ in range(epochs):
        total, count = 0.0, 0
        for x, y in loader:
            x, y = x.to(device), y.to(device)
            _, loss = model(x, y)
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            kept = int((y != -100).sum())
            total += loss.item() * kept
            count += kept
        history.append(total / count)
    return history


@torch.no_grad()
def evaluate(model, loader, device="cpu"):
    was_training = model.training
    model.to(device).eval()
    total, count = 0.0, 0
    for x, y in loader:
        x, y = x.to(device), y.to(device)
        kept = int((y != -100).sum())
        total += model(x, y)[1].item() * kept
        count += kept
    model.train(was_training)
    return total / count


@torch.no_grad()
def generate(model, idx, max_new_tokens):
    """Greedy decoding for a (B, T) prompt."""
    was_training = model.training
    model.eval()
    for _ in range(max_new_tokens):
        logits, _ = model(idx[:, -model.block_size:])
        idx = torch.cat([idx, logits[:, -1].argmax(dim=-1, keepdim=True)], dim=1)
    model.train(was_training)
    return idx


def main():
    torch.manual_seed(0)
    text = "the cat sat on the mat. the dog sat on the log. " * 20
    chars = sorted(set(text))
    ids = [chars.index(c) for c in text]
    split = int(0.9 * len(ids))                            # split the text first, then cut windows
    block_size = 16
    model = TinyLM(len(chars), block_size)
    train_loader = make_loader(ids[:split], block_size, 32, shuffle=True)
    val_loader = make_loader(ids[split:], block_size, 32, shuffle=False)
    print(f"uniform guess {math.log(len(chars)):.3f}, before {evaluate(model, val_loader):.3f}")
    print("train", [round(v, 3) for v in train(model, train_loader, epochs=5)])
    print(f"after {evaluate(model, val_loader):.3f}")
    prompt = torch.tensor([[chars.index(c) for c in "the c"]])
    print("".join(chars[i] for i in generate(model, prompt, 40)[0].tolist()))


if __name__ == "__main__":
    main()
