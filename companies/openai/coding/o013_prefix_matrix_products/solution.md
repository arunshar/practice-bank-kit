# o013: Solution

**Clarifying questions:**

- Does "in place" mean that I fill a given `P`, or that I overwrite `W`? I support both and I reject a partial overlap.
- Do you want NumPy or PyTorch? I write NumPy for the math and then show the PyTorch wrapper.
- May the backward use the forward output `P`? If it is saved, I do not need to compute it again.
- Are the matrices guaranteed to be invertible? I do not assume so.
- Does the scan need to run on real parallel hardware, or do you want the round structure? I write each round as one batched product.

**Brute force:** Compute each `P[i]` from the start. That takes $i$ products for output $i$, so the total is $O(N^2 D^3)$. For the backward, use the closed form below directly. Each pair $(j, i)$ needs its own partial products, so building them from scratch costs $O(N^3 D^3)$. The tests use exactly this version as the reference.

$$dW_j = \sum_{i \ge j} (W_0 \cdots W_{j-1})^T \, dP_i \, (W_{j+1} \cdots W_i)^T$$

**Optimal approach:**

1. **Forward:** Each prefix extends the one before it, so $P_0 = W_0$ and $P_i = P_{i-1} W_i$. The new matrix goes on the right.
2. **One product backward:** Let $Y = AB$ and let $G = dL/dY$. A small change gives $dL = \langle G, dA\,B + A\,dB \rangle$, where $\langle X, Y \rangle$ is the sum of the entrywise products. Moving the fixed factors across gives $dL/dA = G B^T$ and $dL/dB = A^T G$. The shapes also confirm the order when the matrices are not square.
3. **Whole chain backward:** The key insight is that `W[i]` reaches the loss only through `P[i]`. So I need one matrix per step, the full gradient of $L$ with respect to $P_i$. I call it the adjoint $a_i$. It has a direct part $dP_i$ and a part that comes back through $P_{i+1}$:

$$a_i = dP_i + a_{i+1} W_{i+1}^T, \qquad dW_i = P_{i-1}^T a_i, \qquad dW_0 = a_0.$$

The loop runs from $N-1$ down to $0$. It adds `dP[i]` first, then writes `dW[i]`, and then multiplies by $W_i^T$.

4. **Scan forward:** After the round with step $s$, slot $i$ holds the product of the last $\min(2s, i+1)$ matrices that end at $i$. Joining two neighboring blocks doubles the length: `new[i] = old[i - s] @ old[i]` for `i >= s`. Slots with `i < s` are already complete, so they are copied. The lower index stays on the left because the product is not commutative. Every read uses the array from before the round.
5. **Scan backward:** Walk through the rounds in reverse. Each updated slot is one product, so it sends $G B^T$ to slot `i - s` and $A^T G$ to slot `i`. A copied slot sends its gradient straight through. A slot can feed two outputs, so these are additions.

**Why it is optimal:**

- **Work:** Assume that we may only multiply matrices. For general input, the outputs `P[1]` to `P[N-1]` are $N-1$ different products, and none of them is an input. Each one needs at least one multiplication of its own. The sequential forward uses exactly $N-1$, so it is optimal in this model.
- **Rounds:** One product of two matrices can at most double the number of input factors in a result. `P[N-1]` contains $N$ factors, so at least $\lceil \log_2 N \rceil$ rounds are needed. The scan uses exactly that many.
- **Limit of the claim:** The scan is optimal in rounds, but it is not optimal in work. The $D^3$ term assumes the schoolbook matrix product.

**Complexity:**

| Method | Work | Longest dependent chain | Extra memory |
|---|---|---|---|
| Forward into a separate `P` | $O(ND^3)$ | $N-1$ products | $O(1)$ beyond `P` |
| Forward with `P` equal to `W` | $O(ND^3)$ | $N-1$ products | $O(D^2)$, one buffered matrix |
| Sequential backward | $O(ND^3)$ | $O(N)$ products | $O(D^2)$ beyond `P` and `dW` |
| Scan forward with cache | $O(ND^3 \log N)$ | $\lceil \log_2 N \rceil$ products | $O(ND^2 \log N)$ |
| Scan backward | $O(ND^3 \log N)$ | $\lceil \log_2 N \rceil$ products, then one addition each | $O(ND^2)$ beyond the cache |

The source gives $O(1)$ extra memory for the output-filling forward. That holds only when `W` and `P` have the same floating type and the product is written straight into `P[i]`. Integer input costs $O(ND^2)$ extra memory, because my code first copies it to `float64`. The expression `P[i] = P[i-1] @ W[i]` builds a temporary $D \times D$ matrix first, so I use `np.matmul(..., out=P[i])`. The source also lists the depth once as $O(\log N)$ and once as $O(D^3 \log N)$. The first counts rounds, and the second counts arithmetic when each single product runs serially.

**Variants:**

- **`P` is `W`:** The recurrence stays correct, because `W[i]` is read before slot `i` is written and it is never read again. This destroys `W`, and the backward needs `W`. Save a copy first if gradients are needed.
- **Shifted overlap:** With `W = buf[:-1]` and `P = buf[1:]`, writing `P[i]` destroys `W[i+1]`. The code rejects this case.
- **One product inside its operand:** Entry-by-entry writing fails because later entries of a column still need the old values. `matmul_into_right` handles one column at a time. Column $c$ of $AB$ depends only on column $c$ of $B$, so a scratch vector of length $D$ is enough. My code keeps to this when `A` has the floating type of `B` or a wider one. If `A` holds integers or a narrower floating type, NumPy converts all of `A` into a temporary $D \times D$ matrix for each column, and that breaks the memory rule. If the left operand is overwritten, use rows in the same way.
- **Batched backward:** Replace the loop with the slices `old[:-step]`, `old[step:]` and `grad[step:]`. The two target slices overlap each other, so both updates must be additions. No slice repeats an index inside itself, so `+=` is safe here.

**Follow-ups:**

1. **The strange error:** The usual message says that one of the variables needed for gradient computation has been modified by an in-place operation, and it names an expected version and a found version. Every PyTorch tensor has a version counter, and views share the counter of their base. The product `P[i-1] @ W[i]` saves `P[i-1]`, because the gradient of `W[i]` needs it. Writing `P[i]` then raises the counter of all of `P`, although the values in slot `i-1` did not change. The backward sees a different version and stops.
   - Two related messages are common. An `out=` argument refuses inputs that require gradients. An in-place write to a leaf tensor that requires gradients is also refused.
   - Writing through `.data` hides the error, because that tensor gets its own version counter, and the gradient can then be silently wrong. A tensor from `detach()` shares the counter, so autograd still reports a write to a saved value. Neither write enters the graph history of the original tensor, so a gradient can also be missing.
   - **A trap in Part 2:** Allocating `P` with `empty_like` and then filling its slices is out of place for the caller. Native autograd still sees in-place writes, so this version fails with the same error for $N \ge 2$. With native autograd, collect the products in a list and call `torch.stack`. The slice version is fine inside a custom `Function`, because its forward is not recorded.

2. **Custom `Function`:** `forward` does the computation, `setup_context` saves tensors, and `backward` returns one gradient per input of `forward`. I did not run the code below, because PyTorch is not installed on this machine.

```python
import torch

class PrefixProducts(torch.autograd.Function):
    @staticmethod
    def forward(W):
        P = torch.empty_like(W)
        for i in range(W.shape[0]):
            P[i] = W[i] if i == 0 else P[i - 1] @ W[i]
        return P

    @staticmethod
    def setup_context(ctx, inputs, output):
        (W,) = inputs
        ctx.save_for_backward(W, output)  # one input and one output

    @staticmethod
    def backward(ctx, dP):
        W, P = ctx.saved_tensors
        if W.shape[0] == 0:
            return torch.zeros_like(W)
        grads = []
        adjoint = torch.zeros_like(dP[0])
        for i in range(W.shape[0] - 1, -1, -1):
            adjoint = adjoint + dP[i]
            grads.append(adjoint if i == 0 else P[i - 1].mT @ adjoint)
            adjoint = adjoint @ W[i].mT
        return torch.stack(grads[::-1])

W = torch.randn(4, 3, 3, dtype=torch.float64, requires_grad=True)
assert torch.autograd.gradcheck(PrefixProducts.apply, (W,))
```

   If `forward` changes one of its inputs, call `ctx.mark_dirty` on that input and also return it. For an aliased `W` there is a second problem. `setup_context` runs after `forward`, so the old `W` is already gone by then. Clone it inside `forward` before the overwrite. `setup_context` sees only the inputs and the outputs, so `forward` must also return the clone, and `backward` then receives one more gradient. The older form `forward(ctx, W)` avoids this, because it can save the clone directly. `mark_dirty` only tells autograd about the change, and it does not restore old values. Use `float64` in `gradcheck`, because single precision makes the finite differences too noisy.

3. **Overwritten `W`:** If each $P_{i-1}$ is invertible, then $W_i = P_{i-1}^{-1} P_i$. A singular matrix makes this fail, and a badly conditioned one amplifies the rounding error. I would save a copy of `W`.

4. **When the scan pays off:** It does about $\log_2 N$ times more products than the loop. It helps when $N$ is large and the hardware can run a whole round at once, for example as one batched product on a GPU. It loses on a single core. A work-efficient scan in the Blelloch style needs $O(N)$ products and $O(\log N)$ rounds, with about twice as many rounds. Processing blocks sequentially and scanning only the block totals is a common middle ground.

5. **Parallel backward with less memory:** The adjoint recurrence is a chain of maps $x \mapsto g + xM$ with $M = W_{i+1}^T$ and $g = dP_i$. Joining two such maps gives a map of the same form, and joining is associative. So a reverse scan over the pairs $(M, g)$ yields every $a_i$ in $O(\log N)$ rounds. Then one batched product with `P` yields `dW`. This stores only $O(ND^2)$ numbers. I describe this option here and did not code it.

6. **Large `N`:** The entries of a long product often grow or shrink exponentially, so they can overflow or reach zero. Adjoints have the same problem, which is the exploding and vanishing gradient in a recurrent network. Options are to rescale each prefix and keep a log scale, to use orthogonal matrices, or to use higher precision. The loop and the scan group the products differently, so compare them with a tolerance and not with exact equality.

**Pitfalls:**

- The code multiplies in the wrong order. A test with commuting matrices, such as $D = 1$, does not catch this.
- The scan reads slots that were already updated in the same round.
- The backward uses `P[i].T` in place of `P[i-1].T`, or it forgets the identity at `i = 0`.
- The backward multiplies by $W_i^T$ before it writes `dW[i]`.
- The scan backward assigns where it must add.
- The first cached array is `W` itself, so a later change to `W` corrupts the gradient.
- An integer `P` would cut off the decimals if the code allowed it.
- The gradient check looks at one entry only. The source checks one entry, and my tests check all of them.

**How to say it in the interview:**

1. "First, I want to settle what in place means. I will fill a given `P`, and I will also make the case where `P` is `W` safe."
2. "The forward is one recurrence, and the new matrix goes on the right. I will run the small example now."
3. "For the backward I start from one product: the gradients are $G B^T$ and $A^T G$. `W[i]` reaches the loss only through `P[i]`, so one running adjoint is enough."
4. "I check every entry with central differences before I go on."
5. "The product is associative, so I can double the block length in each round. I keep the lower index on the left and read only the previous array. The backward replays the rounds in reverse."
6. "The scan has the fewest possible rounds, but it does $\log N$ times more work. In PyTorch I would wrap this in a custom `Function` and run `gradcheck`. The version error comes from writing into a tensor that autograd saved."
