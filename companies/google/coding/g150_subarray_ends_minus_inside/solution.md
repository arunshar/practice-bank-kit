# g150: Solution

**Clarifying questions:**

1. Are the inside elements subtracted from the two ends, and is nothing subtracted when the ends are neighbors? Write one example to confirm it, because a close relative of this question lets the inside cancel.
2. Must the subarray have at least two elements? Yes, so one element can never serve as both ends.
3. Can values be negative? If so, every score can be negative, and negative inside elements can raise a score.
4. What should I return for fewer than two elements? The source says `0` and `[]`.
5. Which subarray do you want when several reach the best score? I return the smallest `L`, then the smallest `R`.

**Brute force:** Try every pair $L < R$ and add up the inside elements each time. There are $O(n^2)$ pairs and each sum costs $O(n)$, so the time is $O(n^3)$ with $O(1)$ extra space. A prefix-sum array makes each inside sum $O(1)$. The time drops to $O(n^2)$ and the extra space grows to $O(n)$. For $n = 2 \cdot 10^5$ that is still about $2 \cdot 10^{10}$ pairs.

**Optimal approach:** Split the score into a part that depends only on `L` and a part that depends only on `R`.

Let $S[i]$ be the sum of the first $i$ elements, so $S[0] = 0$. The inside sum is $S[R] - S[L+1]$, which equals $S[R] - S[L] - nums[L]$. Put this into the score:

$$\text{score}(L, R) = \underbrace{(2\,nums[L] + S[L])}_{f(L)} + \underbrace{(nums[R] - S[R])}_{g(R)}.$$

For a fixed `R`, the best `L` is the one with the largest $f(L)$ among all $L < R$. One scan over `R` therefore needs only the best left part so far.

The code keeps the same information in a form that needs no prefix array. Let `open_value` be the largest value of `nums[L]` minus everything after `L` that the scan has passed.

1. At `R`, the best score that ends here is `open_value + nums[R]`. Compare it with the answer.
2. Now `nums[R]` becomes an inside element for every older `L`, so subtract it from `open_value`.
3. `R` itself may be a left end for later positions. If `nums[R]` is larger than `open_value`, restart `open_value` from `nums[R]` and store its index.

The order of these steps matters. If step 3 came before step 1, `R` could pair with itself.

Trace of `[3, 1, 2, 5, 4]`, which starts with `open_value = 3` at index 0:

| `R` | `nums[R]` | `open_value + nums[R]` | Best so far | `open_value` after the step | Its `L` |
|---|---|---|---|---|---|
| 1 | 1 | 4 | 4 at `[0, 1]` | 2 | 0 |
| 2 | 2 | 4 | 4 at `[0, 1]` | 2 | 2 |
| 3 | 5 | 7 | 7 at `[2, 3]` | 5 | 3 |
| 4 | 4 | 9 | 9 at `[3, 4]` | 4 | 4 |

**Why it is optimal:** The scan is correct because $f$ and $g$ are independent. For each `R` it uses the largest $f(L)$ with $L < R$, and the answer is the best over all `R`.

No correct algorithm can skip an element when $n \ge 2$. Suppose it returns a score without reading `nums[k]`. Make `nums[k]` larger and larger. The score of `k` and a neighbor then passes any fixed number, so the returned score becomes wrong. Every algorithm therefore needs $\Omega(n)$ time, and the scan reaches that bound.

**Complexity:** The time is $O(n)$ and the extra space is $O(1)$. These bounds count one addition as $O(1)$, which holds for 64-bit values.

**Variants:**

1. **Length limit:** `best_end_indices_max_length` needs the largest $f(L)$ with $R - k < L < R$. This is a sliding-window maximum. A deque holds candidate left ends, and their $f$ values never rise from front to back. A new index removes strictly smaller values from the back, and an index that is too old leaves from the front. An equal older value stays in front of the new one, which keeps the tie rule. The new one must stay as well, because it leaves the window later. Each index enters and leaves at most once, so the time is $O(n)$ and the space is $O(\min(n, k))$.
2. **Values that arrive one at a time:** The base scan never looks back, so `EndScoreStream` stores its few numbers as fields. Each `add` costs $O(1)$ time and the total memory is $O(1)$.

**Follow-ups:**

1. **Return the indices:** Store the index of `open_value` together with the value, and copy both indices when the answer improves. The cost does not change.
2. **Ties:** The code uses a strict `>` in both comparisons, so the first pair that the scan finds stays. That pair has the smallest `R` among all best pairs, and the smallest `L` for that `R`. It is also the pair with the smallest `L` overall, and here is the proof. Suppose the scan keeps $(L_1, R_1)$ and another best pair $(L_2, R_2)$ has $L_2 < L_1$. Then $R_2 \ge R_1$. Both $(L_2, R_1)$ and $(L_1, R_2)$ are legal pairs, and their two scores add up to the same total as the two best scores, because $f$ and $g$ are separate. So both are best as well. Then $(L_2, R_1)$ has the same `R` and a smaller `L`, and the scan would have kept it. This is a contradiction.
3. **Updates and range queries:** `RangeEndScore` is a segment tree. Each block stores four numbers: its total, its best left end minus the rest of the block after it, its best right end minus the rest of the block before it, and its best score inside. For neighboring blocks $A$ and $B$ the join is:
   - `total = A.total + B.total`
   - `left = max(A.left - B.total, B.left)`
   - `right = max(A.right, B.right - A.total)`
   - `best = max(A.best, B.best, A.left + B.right)`

   The last term covers every pair with one end in each block. Building takes $O(n)$ time and space, and each update or query takes $O(\log n)$ time. The join depends on the order of the blocks, so the query keeps the parts from the left and from the right in two lists.
4. **Size of the score:** With $|nums[i]| \le V$, the score lies between $-nV$ and $nV$. For $n = 2 \cdot 10^5$ and $V = 10^9$ that is $2 \cdot 10^{14}$, so use a 64-bit type. The test with one large array reaches this value.
5. **Penalty other than 1:** For a penalty $p$, subtract `p * nums[R]` in step 2. Everything else stays the same. With $p = 0$ the question is the plain pair sum of g050. With $p = -1$ it is the largest sum of a subarray with at least two elements.

**Related practice:** The distance-penalty variant of g050 uses the same scan with another left part. Practice both, because the step from all pairs to one scan is what this round tests.

**Pitfalls:**

- Starting the best score at 0. For `[-3, -1, -2]` the answer is `-3`. Start from the first pair or from negative infinity.
- Updating the left part before scoring the current `R`. Then `[1, 100, 1]` gives 200 instead of 101.
- Mixing two prefix conventions. The formula above uses the sum **before** an index. If $S$ includes the index itself, the split is $(nums[L] + S[L]) + (2\,nums[R] - S[R])$.
- Taking the two largest values. For `[7, 5, 6]` the pair 7 and 6 scores only 8, and `[7, 5]` scores 12.
- Assuming that the best subarray has length 2, as in the given example. `[4, 0, 2]` scores 6 as a whole, and its neighbor pairs score only 4 and 2.

**How to say it in the interview:**

1. "Let me restate it: I add the two ends and subtract everything between them, and I need at least two elements."
2. "Checking every pair with prefix sums is quadratic. I want to separate the left end from the right end."
3. Write the algebra, and point at $f(L)$ and $g(R)$.
4. "So for each right end I only need the best left part so far. That gives one scan."
5. "I score the current right end first, and only then let it become a left end. That order rules out a subarray with one element."
6. Trace the given example, then test one element, all negative scores and a tie.
7. "It takes linear time and constant space. I return the first best pair, which is also the one with the smallest left index."
