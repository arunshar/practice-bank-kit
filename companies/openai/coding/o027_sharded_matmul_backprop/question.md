# o027: Sharded matrix multiplication with a debugged backward pass

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** MLE, RE | **Level:** untagged | **Round:** untagged | **Reported:** month not shown | **Mentions:** 2 linked discussions | **Difficulty:** untagged | **Frequency:** low

**Source:** a reported OpenAI interview (month not shown). Only a one-sentence summary was available. It says that the candidate derives a simplified sharded matrix multiplication, writes its forward and backward behavior across devices in NumPy or PyTorch, and debugs a fixed set of planted defects. The API, the starter file, the planted bugs and all numbers below are mine.

## Problem

A linear layer computes `y = x @ weight + bias`. The matrix `weight` is too large for one device, so `world` devices store one piece each. Every device runs the same program. A device may use only the arrays that it holds, and it exchanges numbers with the others only through collective calls.

Your work has three steps:

1. **Derive:** For one device, write `dL/dx` and `dL/dweight` in terms of `dL/dy`. Then derive the same results when `weight` is split. Say for each array who holds which part, and where the devices must talk.
2. **Implement:** Write the forward and the backward pass of the sharded layers. The results must match the layer on one device.
3. **Debug:** `starter_buggy.py` holds a version of the whole file with six planted bugs in Parts 2 to 4. Its docstrings are correct. Find each bug, show a tiny input that fails, explain the cause and fix it.

**How to drill:** For step 2, fill in the blank `exercise.py`. For step 3, copy `starter_buggy.py` over `exercise.py`, run `practicebank test o027` and repair the copy.

**Simulated devices:** A device is an index `0 .. world - 1`. A value that lives on all devices is a Python list with one NumPy array per device. "Copies" means that every entry holds the same full array.

**Shapes:** `x` is `[N, D]`, `weight` is `[D, M]`, `bias` is `[M]`, and `y` is `[N, M]`.

**API that the tests use:**

| Name | Meaning |
|---|---|
| `dense_grads(x, weight, dy)` | returns `(dL/dx, dL/dweight)` on one device, where `dy` is `dL/dy` |
| `shard_bounds(size, world)` | returns one range `(start, stop)` per device. The ranges are consecutive, cover `0 .. size - 1` and differ in length by at most one. Longer ranges come first. |
| `Comm(world)` | the message channel. `world` is the device count, and `calls` lists the name of each operation so far. |
| `comm.all_reduce_sum(parts)` | gives every device its own copy of the elementwise sum |
| `comm.all_gather_columns(parts)` | gives every device its own copy of the parts, joined along the columns in device order |
| `ColumnShardedLinear(weight, world, bias=None, gather_output=True, comm=None)` | device `r` stores the columns `shard_bounds(M, world)[r]` of `weight` and the matching entries of `bias` |
| `RowShardedLinear(weight, world, bias=None, input_is_sharded=False, comm=None)` | device `r` stores the rows `shard_bounds(D, world)[r]` of `weight` and a full copy of `bias` |

Both layers share these members:

- `forward(x)` takes one array per device and returns one array per device.
- `backward(dy)` takes `dL/dy` in the layout of the forward output. It returns `dL/dx` in the layout of the forward input, and it adds the parameter gradients to the stored ones.
- `zero_grad()` sets the stored gradients to zero.
- `full_grads()` returns `(weight gradient, bias gradient)` of the unsplit layer. The second item is `None` without a bias.
- `weights`, `biases`, `weight_grads` and `bias_grads` are lists with one array per device. The two bias lists are `None` without a bias.
- `comm` is the channel of the layer. A layer builds its own when none is given. `in_features` and `out_features` are `D` and `M`.

By default, the input and the output of both layers are copies. When an output is a set of copies, `backward` receives the full `dL/dy` on every device. Here `L` is one loss that is computed from one logical `y`. The copies do not stand for `world` separate losses.

## Examples

The source gives no example. All of these are mine. They use this input, two devices, and `L = 0.5 * sum(y * y)`, so `dL/dy = y`:

```text
x = [[1, 2],      weight = [[1, 0, 2],
     [3, 4]]                [0, 1, 1]]
```

| Example | Call | Result |
|---|---|---|
| 1 | `dense_grads(x, weight, y)` with `y = [[1, 2, 4], [3, 4, 10]]` | `dL/dx = [[9, 6], [23, 14]]` and `dL/dweight = [[10, 14, 34], [14, 20, 48]]` |
| 2 | `shard_bounds(3, 2)` and `shard_bounds(10, 4)` | `[(0, 2), (2, 3)]` and `[(0, 3), (3, 6), (6, 8), (8, 10)]` |
| 3 | `ColumnShardedLinear(weight, 2)`, forward on copies of `x`, then backward on copies of `y` | device 0 stores `[[1, 0], [0, 1]]`, and device 1 stores `[[2], [1]]`. Every device returns the `y` and the `dL/dx` of example 1. The weight gradients are `[[10, 14], [14, 20]]` and `[[34], [48]]`. |
| 4 | `RowShardedLinear(weight, 2, bias=[10, 20, 30])`, forward on copies of `x`, then backward on copies of `[[1, 2, 4], [3, 4, 10]]` | every device returns `[[11, 22, 34], [13, 24, 40]]`, and then the `dL/dx` of example 1. The weight gradients are `[[10, 14, 34]]` and `[[14, 20, 48]]`. The bias gradient is `[4, 6, 14]` on both devices. |

## Constraints

- The source states no numeric limits.
- `1 <= world <= M` for the column layer, and `1 <= world <= D` for the row layer. The split may be uneven.
- One forward call of a layer makes at most one collective call, and so does one backward call.
- Results match the layer on one device within `1e-9` in float64 on small inputs.
- NumPy is allowed, because the source names it. Autograd is not used here.

## Variants

The source reports no variants. These are mine.

1. **Split layouts:** With `gather_output=False`, the column layer returns only the local columns of `y`, and `backward` receives only those columns of `dL/dy`. With `input_is_sharded=True`, device `r` passes only its own columns of `x`, and `backward` returns only those columns of `dL/dx`.
2. **Two layers:** `ShardedMLP(w1, b1, w2, b2, world)` computes `y = max(x @ w1 + b1, 0) @ w2 + b2`. It splits `w1` by columns and `w2` by rows. `first` and `second` are the two layers, `comm` is their shared channel, and `forward`, `backward` and `zero_grad` work as above. Input and output are copies. The full forward and backward pass may use at most two collective calls together.
   - My example 5 uses `w1 = [[1, -1, 2], [1, 1, -1]]`, `b1 = [0, 0, 1]`, `w2 = [[1], [10], [100]]`, `b2 = [5]` and `x = [[2, 1]]`. The output is `[[408]]`. With `dy = [[1]]`, the input gradient is `[[201, -99]]`.
3. **Gradient check:** `numerical_gradient(loss, point, eps=1e-5)` estimates the gradient of a scalar function by calls to `loss` only. My example 6 is the sum of squares at `[[1, -2], [0.5, 3]]`, which gives about `[[2, -4], [1, 6]]`.

## Follow-ups

The source reports no follow-ups. These are mine.

1. In which order do you debug a sharded layer that runs but trains badly?
2. When do you split by columns, and when by rows? Compare the traffic.
3. How does the code change with real processes and `torch.distributed`?
4. How do you combine this split with a split of the batch?
5. Are the results identical, bit for bit, when `world` changes?
6. What happens to time and memory as `world` grows?

## Assumptions

- **Split axis:** The source does not state it. The column split is the base problem, and I add the row split because the two need different messages.
- **Devices and messages:** The source does not give the device count or the calls. I simulate the devices in one process and use the two collective calls above.
- **Planted bugs:** The source says that the set is fixed, but it does not show the bugs. My six are my own choice.
- **Hidden tags:** The listing shows four tags and says that three more exist. I cannot see those three.
- **Uneven sizes:** The first devices take the extra rows or columns, one each. More devices than rows or columns raises `ValueError`, so no shard is empty.
- **Bad input:** A wrong shape, an empty array, a wrong number of arrays, a Boolean or text array, or a device count that is not a positive integer raises `ValueError`. NaN and infinity pass through.
- **Equal copies:** The layer checks the shapes of the copies. It does not check that their values agree, because real devices would need a message for that.
- **Order of calls:** `backward` needs its own `forward` before it. A missing or used `forward` raises `RuntimeError`.
- **Ownership:** A layer copies its inputs. A caller may change its arrays after a call without any effect on the gradients.
- **Zero input to the maximum:** The slope of `max(h, 0)` at `h = 0` counts as 0.
- **Step size:** `eps` must be above 0, or `numerical_gradient` raises `ValueError`.
