# o027 solution: Sharded matrix multiplication with a debugged backward pass

The source is a one-sentence summary, so the API and the bugs are my own version of the task. Ask for the real starter file and read it first in the interview.

**Clarifying questions:**

- Which axis of the weight is split, and is the split even?
- Does every device hold the full input, and must every device end with the full output?
- When the output is replicated, does each device receive the full `dL/dy` of one shared loss? This decides whether a sum over devices is right or wrong.
- Which collective calls exist, and may I write a single-device reference for the tests?
- Do gradients accumulate, as in PyTorch?

**Brute force:** Gather every shard of the weight on each device, and multiply there. This takes $O(NDM)$ time per device and $O(DM)$ memory per device. It gives the right answer, but it removes the reason to shard. It is still a good test reference.

**Optimal approach:** Start from one device. With $Y = XW$ and $G = \partial L/\partial Y$, the chain rule for one entry gives

$$\frac{\partial L}{\partial X_{ik}} = \sum_j G_{ij} W_{kj}, \qquad \frac{\partial L}{\partial W_{kj}} = \sum_i X_{ik} G_{ij}.$$

So $\partial L/\partial X = G W^T$ and $\partial L/\partial W = X^T G$. The shapes confirm it: $[N,M][M,D]$ and $[D,N][N,M]$.

*Column split.* Write $W = [W_0 \mid W_1 \mid \dots]$. Then $Y_p = X W_p$, so each device computes its own columns of $Y$ and one gather joins them. In the backward pass, device $p$ takes its columns $G_p$.

$$\frac{\partial L}{\partial W_p} = X^T G_p, \qquad \frac{\partial L}{\partial X} = \sum_p G_p W_p^T.$$

The weight gradient needs no message. The input gradient needs a sum over devices, because every device used the whole $X$.

*Row split.* Now device $p$ holds rows $W_p$ and the matching columns $X_p$. Then $Y = \sum_p X_p W_p$, so the forward pass needs the sum. In the backward pass every device already holds the full $G$.

$$\frac{\partial L}{\partial W_p} = X_p^T G, \qquad \frac{\partial L}{\partial X_p} = G W_p^T.$$

The parts of the input gradient are different columns, so a gather joins them.

The key insight is one rule: the backward pass uses the transpose of the forward message.

| Forward step | Backward step |
|---|---|
| copy one value to all devices | sum the gradients over the devices |
| sum over the devices | copy the gradient to all devices, which costs nothing here because each already has it |
| slice out my part | gather the parts |
| gather the parts | slice out my part |

The example shows it. For the column split, device 0 computes the partial input gradient `[[1, 2], [3, 4]]`, and device 1 computes `[[8, 4], [20, 10]]`. Only their sum is `[[9, 6], [23, 14]]`.

**The six planted bugs:** Each one leaves the code running. The tests fail on each bug alone.

| Place in `starter_buggy.py` | Bug | Symptom | Fix |
|---|---|---|---|
| `shard_bounds` | It uses `size // world` for every shard. | The last rows or columns disappear when the split is uneven. | Give one extra item to each of the first `size % world` devices. |
| `ColumnShardedLinear.backward` | It returns the local part of `dL/dx`. | Each device returns a different input gradient. The weight gradient of this layer stays right, but earlier layers train on wrong gradients. | Sum over the devices. |
| `RowShardedLinear.forward` | It adds the bias before the sum. | The bias counts `world` times. | Add the bias after the sum. |
| `RowShardedLinear.backward` | It sums `dy` over the devices first. | Every gradient is `world` times too large. | Use `dy` as it is, because each device already holds the full gradient. |
| `RowShardedLinear.backward` | It assigns the weight gradient with `=`. | Gradient accumulation keeps only the last batch. | Use `+=`. |
| `ShardedMLP.backward` | It masks with the sign of the gradient. | Active units lose negative gradients, and inactive units pass positive ones. | Mask with the sign of the hidden value from the forward pass. |

Four of them have no effect when `world = 1`: the bad split, the missing sum, the early bias and the extra sum. A test on one device therefore proves little about sharded code.

**Why it is optimal:** The devices together do exactly the $NDM$ multiplications of the ordinary matrix product, and each one does about a share $1/P$ of them. No work is repeated. Faster matrix algorithms exist in theory, and I do not claim to beat them.

Each collective call can also be bounded on its own. The bounds treat the parts as arbitrary numbers that are sent without compression. They do not cover schemes that use the product structure, such as sending weight shards when $N$ is larger than $D$.

- For the gather, a device starts with its own columns of $Y$ and must end with all of them. It must receive every number that it lacks, which is $NM(1 - 1/P)$ for an even split. The gather receives exactly that.
- For the sum of $ND$ numbers, arbitrary parts on the other devices can shift the result by any matrix. A device must therefore receive at least $ND$ numbers when $P \ge 2$. A ring all-reduce receives $2ND(1 - 1/P)$, which is less than twice the bound.

**Complexity:** For an even split over $P$ devices:

| Quantity per device | Column split | Row split |
|---|---|---|
| Multiplications, forward | $NDM/P$ | $NDM/P$ |
| Multiplications, backward | $2NDM/P$ | $2NDM/P$ |
| Weight memory | $DM/P$ | $DM/P$ |
| Numbers received, forward | $NM(1 - 1/P)$ | $2NM(1 - 1/P)$ |
| Numbers received, backward | $2ND(1 - 1/P)$ | $ND(1 - 1/P)$ |

The activations need $O(ND + NM)$ memory per device when they are replicated. The sums assume a ring all-reduce. The simulation runs the devices one after another, so it has no speedup.

**Variants:**

1. *Split layouts:* With `gather_output=False`, the forward gather disappears, and the backward slice disappears with it. The input gradient still needs the sum. With `input_is_sharded=True`, the row layer skips the slice in the forward pass and the gather in the backward pass.
2. *Two layers:* The column layer leaves the hidden values split by columns. The function $\max(h, 0)$ works on each entry alone, so it needs no message. The row layer wants exactly this layout. The whole pass uses one sum of $NM$ numbers forward and one sum of $ND$ numbers backward. The wide hidden size $H$ never travels. Separate layers with replicated layouts would move about $NH$ more numbers in each direction.
3. *Gradient check:* `numerical_gradient` uses $(L(p + \epsilon) - L(p - \epsilon)) / 2\epsilon$ for each entry. The error is $O(\epsilon^2)$ for a smooth loss, plus rounding error that grows as $\epsilon$ shrinks. It calls the loss twice per entry, so it is only for tiny shapes. It is unreliable next to the kink of $\max(h, 0)$.

**Follow-ups:**

1. *Debug order:* I start with a tiny case, where $N$, $D$ and $M$ differ and the split is uneven. I check the shards first, because joined shards must equal the full weight. Then I compare the forward output with one device. Then I compare `dL/dy`, the parameter gradients and `dL/dx`, layer by layer from the output back. I repeat this for `world = 1, 2, 3`. An error that grows with `world` is usually a sum in the wrong place. An error that is present at `world = 1` is ordinary math. I also check that replicated values agree on all devices. Then I run two backward calls to test accumulation.
2. *Columns or rows:* From the table, the column split receives $(NM + 2ND)(1 - 1/P)$ numbers, and the row split receives $(2NM + ND)(1 - 1/P)$. The column split moves less when $M > D$, the row split moves less when $M < D$, and they tie when $M = D$. This holds for one layer with replicated input and output. For two layers in a row, I use columns and then rows.
3. *Real processes:* Each process keeps only its own entry of every list. The loop over devices disappears, and the two calls become `all_reduce` and an all-gather. All processes must make the same calls in the same order, or the job hangs. In PyTorch I wrap the messages as autograd functions, as shown below. Uneven shards need care, because some gather calls want equal shapes. A backward sum can run in the background while the weight gradient is computed.
4. *Adding a batch split:* I arrange the devices in a grid. One axis splits the weight, and the other splits the batch. Each batch group runs the code above on its own rows. After the backward pass, I sum each weight shard's gradient over the batch axis only. If the loss is a mean over the global batch, I divide by the global count. A sum over the weight axis would mix different shards.
5. *Bit equality:* I do not expect it. Floating-point addition depends on the order, and the row split adds in a different order for each `world`. I compare with a tolerance. Within one run, all copies must agree exactly, so every device must receive the same reduced result. Otherwise the replicated bias drifts apart.
6. *Scaling:* Compute falls as $1/P$. Traffic per device does not fall. The factor $1 - 1/P$ rises toward 1. At some point the messages take more time than the math, and more devices stop helping. Weight memory keeps falling as $1/P$, while the replicated activations do not shrink.

**PyTorch version of the messages:** This code was not run here. It shows the same pairs of operations as autograd functions.

```python
import torch
import torch.distributed as dist

class CopyToDevices(torch.autograd.Function):
    """Identity forward, sum backward. Use it on x before a column-split layer."""

    @staticmethod
    def forward(ctx, x):
        return x.view_as(x)

    @staticmethod
    def backward(ctx, grad):
        grad = grad.clone()
        dist.all_reduce(grad)
        return grad

class SumFromDevices(torch.autograd.Function):
    """Sum forward, identity backward. Use it on y after a row-split layer."""

    @staticmethod
    def forward(ctx, y):
        y = y.clone()
        dist.all_reduce(y)
        return y

    @staticmethod
    def backward(ctx, grad):
        return grad

def two_layers(x, w1_local, b1_local, w2_local, b2):
    hidden = torch.relu(CopyToDevices.apply(x) @ w1_local + b1_local)
    return SumFromDevices.apply(hidden @ w2_local) + b2
```

The identity in `SumFromDevices.backward` is right only for one shared loss on a replicated output. If each process instead treated its copy as a separate loss and all losses were added, the gradient would need a sum.

**Pitfalls:**

- A test with `world = 1`, square shapes or an even split hides most sharding bugs.
- A sum over the weight gradients of different shards is wrong. The shapes match when the split is even, so nothing crashes.
- An in-place sum can overwrite an array that the backward pass still needs.
- A cached input that is only a reference changes when the caller reuses its buffer.
- Two devices that share one array in the simulation can hide a missing message. `Comm` returns separate copies for this reason.
- A shard count above the number of rows or columns gives empty shards. This code rejects it.

**How to say it in the interview:**

1. "I will first write the forward and backward formulas for one device, and check them by shape."
2. "Now I split the weight by columns. I will list what each device holds before and after the product."
3. "Every device used the whole input, so the input gradient is a sum over devices. The weight gradient is local."
4. "I will simulate the devices with a list of arrays and compare with one device, for one, two and three devices and an uneven split."
5. "For the planted bugs, I compare values from the shards to the output, and then back to the input. I fix the first place that differs, and I say why it is wrong."
6. "Last, I cover the traffic. Columns followed by rows keep the hidden layer local, so two layers need only one sum in each direction."
