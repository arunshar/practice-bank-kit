# w027: Solution

**Clarifying questions:**

- Is the input one matrix, or a tensor with channels and a batch? Which axis holds the channels?
- Can the kernel and the stride differ between rows and columns? Does the stride default to the kernel?
- Is there padding, and can a padded cell ever win? I assume that it cannot.
- Do I drop or keep a window that runs past the boundary?
- Which cell do I report when the maximum appears twice? I propose the smallest row, and then the smallest column.
- Do you want positions as (row, column) pairs or as flat integers? Do they refer to the unpadded input?
- How large is the kernel compared with the stride? The answer decides whether the direct loop is good enough.

**Brute force:** Visit every output cell and scan its whole window. Let the input be $H \times W$, the output $H' \times W'$ and the kernel $k_h \times k_w$. The time is $O(H' W' k_h k_w)$, and the extra space beyond the output is $O(H' + W')$ for the window ranges.

This direct loop is the right first answer in a phone screen. When the stride equals the kernel, the windows do not overlap, so each cell belongs to at most one window and the time is already $O(HW)$. The loop is slow only when windows overlap heavily. A $100 \times 100$ kernel with stride 1 on a $200 \times 200$ input needs $101^2 \cdot 100^2$ cell visits, which is about $10^8$.

**Optimal approach:** Write the contract first. For an axis of size $n$ with kernel $k$, stride $s$ and padding $p$:

- Without partial windows, the count is $\lfloor (n + 2p - k)/s \rfloor + 1$, and it needs $n + 2p \ge k$.
- With partial windows, the count is $\lceil \max(0, n + 2p - k)/s \rceil + 1$. Subtract 1 if the last window starts at or after $n$.
- Window $i$ starts at $i s - p$. Its real cells are the indices from $\max(0, is - p)$ up to, but not including, $\min(n, is - p + k)$.

Clipping the range to real cells handles padding completely. The code never builds a padded matrix and never needs a value such as minus infinity. The first real cell of the window is the starting best, so an input of only negative values works too.

The direct loop keeps the best value and its position in the same `if` block. A strict `>` in reading order keeps the first of equal maxima.

The faster version for overlapping windows uses two insights:

1. **Two one-dimensional problems:** The rectangle splits into a row problem and a column problem. First find the winner of each row inside the column range. Then find the best row among those row winners. The first pass keeps the smallest column in a tie, and the second pass keeps the smallest row. Together they give the first maximum in reading order.
2. **No rescans:** A one-dimensional sliding maximum never needs to scan a window again. Keep a deque of candidate indices whose values never increase from front to back. A new value removes every strictly smaller value at the back, because those cells leave the window earlier and can never win again. An equal value stays, because the earlier index wins the tie. Indices that fall behind the window leave at the front. The front is the answer.

Here is the deque on the row `[7, 2, 9, 9]` with a window of 2 and stride 1.

| Window | Deque after the update (index: value) | Winner |
|---|---|---|
| 0 to 1 | 0: 7, 1: 2 | column 0 |
| 1 to 2 | 2: 9 | column 2 |
| 2 to 3 | 2: 9, 3: 9 | column 2 |

**Why it is optimal:**

*The two passes are correct.* Order the cells of a window by larger value, then smaller row, then smaller column. The best cell of the window is also the best cell of its own row, so the first pass keeps it. The second pass compares one winner per row by larger value and then smaller row, so it picks that cell.

*The deque is correct.* An index $a$ is removed at the back only when a later index $b$ has a larger value. Window ends never move left, so $b$ is inside the current window. Window starts never move left either, so every later window that contains $a$ also contains $b$. Index $a$ can never win again.

*The time is linear.* On one line, each index enters the deque at most once and leaves at most once. A line of length $n$ with $m$ windows therefore costs $O(n + m)$. The padding limit gives $m \le n + 1$. The row pass costs $O(HW)$, and the column pass costs $O(HW')$, which is also $O(HW)$.

*Linear time is needed when the windows cover the input.* Take a matrix of zeros, where every output is 0. Suppose an algorithm skips a covered cell. If that cell were 1, some output would have to be 1, but the algorithm would still answer 0. It must read all $HW$ cells, so $\Omega(HW)$ is a lower bound. With a stride larger than the kernel, some cells are uncovered and this argument does not apply to them.

**Complexity:**

| Version | Time | Extra space beyond the output |
|---|---|---|
| Direct loop | $O(H' W' k_h k_w)$ | $O(H' + W')$ |
| Large kernel | $O(HW)$ | $O(HW')$ for the row winners |

Both versions also check the input for ragged rows and NaN, which adds $O(HW)$ time. In one local run on the $200 \times 200$ input with a $100 \times 100$ kernel and stride 1, the direct loop took about 14 seconds and the two-pass version took about 0.03 seconds.

**Variants:**

1. **Overlapping windows:** The direct loop needs no change, because the stride only moves the window start. The stride and the kernel are separate settings.
2. **Partial windows:** Only the window count changes, and the clipping rule stays the same. My rule matches the documented idea of `ceil_mode` in PyTorch, where a window must start inside the input or the left padding. One case can differ. For a kernel larger than the padded input, my code returns one window, and PyTorch can report an output size of zero as an error. I did not run PyTorch for this entry.
3. **Channels:** The clearest code converts channel-last to channel-first, pools each plane, and converts both results back. Converting the positions with the same function is safe, because each (row, column) pair moves as one item. Production code would skip the copies and step through memory with a stride per axis.
4. **Large kernel:** `max_pool_large_kernel` is the two-pass method above.
5. **Gradient:** Each output depends on one input cell when there are no ties. The backward step therefore adds each output gradient to the winning cell, and every other cell gets 0. Use `+=`, because overlapping windows can share a winner. The time is $O(H'W' + HW)$. The test compares the result with small changes of each input.

**Follow-ups:**

1. **Return coordinates:** `max_pool_with_positions` returns two matrices of the same shape. `max_pool` calls it and drops the positions, so there is only one loop to maintain.
2. **Keep value and position together:** I update both in the same branch. I would not compute the maxima first and then search for them, because the search can apply a different tie rule. I would also add a test that checks `matrix[r][c] == value` for every output.
3. **Zero padding:** A window with only negative real values would then return 0, and its position would point outside the input. This changes the result, so I would ask before I accept it. Average pooling is different, because there the caller must choose whether padded cells count in the divisor.
4. **Flat integers:** For one plane I store $r \cdot W + c$ and recover the pair with `divmod(index, W)`. The reader must know the input width, the axis order, and whether the channel and the batch are part of the number. PyTorch's `return_indices` gives an index inside each height by width plane. TensorFlow's `max_pool_with_argmax` also includes the channel, so the two are not interchangeable.
5. **Batch or third axis:** For a batch I run the same function per image, and the images are independent, so they can run in parallel. For a third spatial axis I add one more loop to the direct version. The fast version gets a third one-dimensional pass, and its time stays linear in the number of cells.
6. **Speed in C++ or on a GPU:** I use one contiguous buffer and keep the innermost loop on the axis that is contiguous in memory. For common kernels of 2 or 3, the direct loop is easy to vectorize and has little overhead, so I would measure it before I replace it. On a GPU the output cells are independent, so each one can be computed in parallel. The deque depends on earlier steps, so it suits a GPU poorly. Block-wise prefix and suffix maxima (the van Herk method) parallelize better.
7. **Ties in the gradient:** The maximum is not differentiable at a tie. Sending the whole gradient to the reported cell is a valid subgradient. Splitting it equally between the tied cells is also valid. The fixed tie rule makes the first choice repeatable.
8. **NaN:** Every ordering comparison with NaN is false. A plain loop would keep NaN if it comes first and ignore it otherwise, so the result would depend on the order. I raise an error. A training library may choose to pass NaN through, so that the user sees the problem in the loss.

**Pitfalls:**

- Starting the best value at 0 breaks an input with only negative values.
- Starting at minus infinity with a strict `>` leaves no position when every real cell is minus infinity.
- Reporting positions in the padded matrix shifts every coordinate by the padding.
- A negative index in Python reads from the end of the list. Without clipping, a padded window silently reads the wrong cells.
- Using `>=` reports the last maximum. In the deque, removing equal values has the same effect.
- Using the ceiling formula without the start check adds a window that holds no real cell.
- Swapping rows and columns goes unnoticed on square tests, so test a rectangular input with a rectangular kernel.
- Assigning in the gradient step loses a contribution when two windows share a winner.

**How to say it in the interview:**

1. "I will fix the contract first. The kernel, stride and padding are per axis, padding never wins, and ties go to the first cell in reading order. Do you want partial windows dropped or kept?"
2. "I will write the output size before the loops. It is the floor of $(n + 2p - k)/s$, plus 1."
3. "For each output cell I clip the window to the real input. I start from its first real cell and update the value and the position in one branch, so they cannot disagree."
4. "I will trace the 4 by 4 example with kernel 2. The last window holds 9 three times, and I report (2, 2)."
5. "I will test ties, only negative values, a partial window, a stride of 1, and a rectangular kernel."
6. "The cost is the output size times the kernel area. That is linear for separate windows. For large overlapping windows I would split the work into a row pass and a column pass with a deque, which is linear in the input size."
