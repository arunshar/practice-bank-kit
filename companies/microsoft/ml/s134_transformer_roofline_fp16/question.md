# s134: Transformer roofline estimate, CUDA kernel and FP32 to FP16 casting

**Kind:** ml-fundamentals | **Topic:** attention and Transformers | **Roles:** Infra Engineer, Performance Engineer, MLE | **Level:** untagged | **Round:** MAI AI-infra loop, 60 min | **Reported month:** untagged | **Mentions:** 1 (single report) | **Difficulty:** untagged

**Source:** a reported Microsoft interview (month untagged).

## Problem

The source shows only a short summary. It names four tasks that run one after another in a single hour.

1. **Read the code:** You are given transformer code. Say what it computes, with the shape of each tensor.
2. **Estimate the time:** Use a roofline model to compute the wall-clock time of the matrix multiplies.
3. **Write a kernel:** Write CUDA in your own editor. AI help is allowed.
4. **Defend the cast:** The code is cast from FP32 to FP16. Explain what happens to the gradient that flows through the residual connection, and defend your choice of where to cast.

The source does not show the transformer code, the hardware numbers or the kernel. The code and numbers below were written for this bank so that you can practice all four tasks.

```python
class Block(nn.Module):
    """Pre-norm block. The caller has run block.half() and passes x.half()."""
    def __init__(self, d=4096, H=32, T_max=2048):
        super().__init__()
        self.H, self.dh = H, d // H
        self.ln1, self.ln2 = nn.LayerNorm(d), nn.LayerNorm(d)
        self.wq, self.wk, self.wv, self.wo = (nn.Linear(d, d, bias=False) for _ in range(4))
        self.w1 = nn.Linear(d, 4 * d, bias=False)
        self.w2 = nn.Linear(4 * d, d, bias=False)
        mask = torch.triu(torch.ones(T_max, T_max, dtype=torch.bool), 1)
        self.register_buffer("mask", mask)

    def forward(self, x):                                   # x: (B, T, d)
        B, T, d = x.shape
        split = lambda t: t.view(B, T, self.H, self.dh).transpose(1, 2)
        h = self.ln1(x)
        q, k, v = split(self.wq(h)), split(self.wk(h)), split(self.wv(h))
        s = q @ k.transpose(-2, -1) / self.dh ** 0.5
        s = s.masked_fill(self.mask[:T, :T], -1e9)
        a = (s.softmax(-1) @ v).transpose(1, 2).reshape(B, T, d)
        x = x + self.wo(a)                                  # residual 1
        x = x + self.w2(F.gelu(self.w1(self.ln2(x))))       # residual 2
        return x
```

For task 2, give the FLOPs, the bytes, the arithmetic intensity, the time and the bound for each matrix multiply. For task 3, write a matrix multiply that stores FP16 and accumulates in FP32. For task 4, find every line above that is unsafe in FP16.

## Examples

The source shows none. This check was written for the bank and uses the hardware in the next section.

**Input:** Multiply two 4096 x 4096 FP16 matrices, and move each matrix through device memory once.

| Quantity | Expected value |
|---|---|
| FLOPs | 1.374e11 |
| Bytes | 100.7 MB |
| Arithmetic intensity | 1365 FLOP/byte |
| Compute time | 0.441 ms |
| Memory time | 0.050 ms |
| Verdict | compute-bound, 0.441 ms |

## Constraints

The source gives only the 60-minute length. The values below are practice values.

| Quantity | Value |
|---|---|
| Batch, sequence length | B = 8, T = 2048 |
| Model width, heads, head width | d = 4096, H = 32, d_h = 128 |
| Feed-forward width | 16384 |
| GPU | one A100 80 GB |
| Peak FP16 or BF16 on Tensor Cores | 312 TFLOP/s |
| Peak TF32 on Tensor Cores | 156 TFLOP/s |
| Peak FP32 on regular cores | 19.5 TFLOP/s |
| Device memory bandwidth | about 2.0 TB/s |

## Variants

The source shows none.

## Follow-ups

The source shows none. These practice probes were written for this bank, and `answer.md` answers them.

1. Why is attention memory-bound when the other multiplies are compute-bound?
2. How does the cast to FP16 change each verdict?
3. How far is your CUDA kernel from the roofline estimate, and why?
4. Does the residual connection protect gradients from FP16 underflow?
5. Why does the loss scale start at 65,536, and why must the loss stay in FP32?
6. What does it cost to keep the residual stream in FP32?
7. Does BF16 make all of these problems disappear?
8. How do you review CUDA that an AI assistant wrote?
9. What changes at decode time with batch size 1?

## Assumptions

1. **Transformer code:** The source hides it. I use a standard pre-norm block with a GELU feed-forward layer.
2. **Hardware:** The source gives none. I use A100 figures recalled from the public specification, and I would ask the interviewer for theirs.
3. **Matmul time:** I take wall-clock time as the larger of compute time and memory time. This assumes perfect overlap, so it is a lower bound.
4. **FLOP convention:** One multiply-add counts as two FLOPs.
5. **Traffic:** Each input is read from device memory once, and each output is written once.
6. **Causal mask:** The code computes the full T x T score matrix, so I count all of it.
7. **Kernel:** The source does not say which kernel. I chose a tiled matrix multiply, because it connects tasks 2 and 4.
8. **Cast:** The source does not say whether the whole model or only parts are cast. The given code casts everything, and I defend a version that casts only the branches.
9. **Gradient path:** I take this to mean the backward pass through `x + F(x)`, including the casts at the fork and at the add.
10. **AI help:** I take the wording to mean that an assistant may write code while you direct and check it.
