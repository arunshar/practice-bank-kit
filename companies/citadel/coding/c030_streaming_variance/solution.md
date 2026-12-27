# Solution for c030: Variance-like formula, then streaming and distributed versions

**Clarifying questions:**

1. What is the exact formula? Does it divide by $n$ or by $n - 1$?
2. What should happen for zero values, for one value, and for NaN?
3. Does the input fit in memory, and can I read it twice?
4. How large are the values compared with their spread? The answer decides whether the shortcut formula is safe.
5. For the stream, do we want all values so far or only recent ones?
6. For the distributed version, can a partition be empty, and can a task run twice?

**Brute force:** Follow the definition. Compute the mean in one pass, then sum the squared distances in a second pass. This takes $O(n)$ time and is the right answer for Part 1. The code adds one correction. The rounded mean is slightly off, so the distances sum to a small number $e$ instead of 0. Subtracting $e^2 / n$ from the sum of squares removes that error. It fails for a stream, because it must keep all values. Recomputing after every new value costs $O(n)$ per query and $O(n)$ memory.

**Optimal approach:** Keep three numbers for any group of values: the count $n$, the mean $\mu$, and $M = \sum (x_i - \mu)^2$. The variance is $M / (n - d)$. Two rules update these numbers.

1. **Add one value $x$ (Welford's update):** Let $\delta = x - \mu$ with the old mean. Set $n \leftarrow n + 1$ and $\mu \leftarrow \mu + \delta / n$. Then add $\delta \cdot (x - \mu)$ to $M$, now with the new mean.
2. **Combine groups $a$ and $b$:** Let $\delta = \mu_b - \mu_a$ and $n = n_a + n_b$. Then

$$\mu = \mu_a + \delta \frac{n_b}{n}, \qquad M = M_a + M_b + \delta^2 \frac{n_a n_b}{n}.$$

The key insight is the last term. The total spread is the spread inside each group plus the spread between the two group means. The first rule is the second rule with a group of size one.

The second rule follows from one identity. For any point $c$, $\sum_{i \in a} (x_i - c)^2 = M_a + n_a (\mu_a - c)^2$, because the deviations from $\mu_a$ sum to zero. Use $c = \mu$ for both groups. The distances from $\mu$ are $\mu_a - \mu = -\delta n_b / n$ and $\mu_b - \mu = \delta n_a / n$. The extra terms add up to $\delta^2 (n_a n_b^2 + n_b n_a^2) / n^2 = \delta^2 n_a n_b / n$.

**The shortcut formula is unsafe here:** The identity $\text{Var} = \text{mean}(x^2) - \mu^2$ also needs only three sums, and it merges by plain addition. It subtracts two nearly equal numbers when the mean is large. On Example 2 it returned 0.0 when I ran it with floats, and the correct answer is 22.5. For values near $10^9$, the squares are near $10^{18}$, where neighboring floats are 128 apart. With integers or exact fractions the shortcut is correct.

**Limit of the streaming version:** The running mean is also a float. Near $10^9$, neighboring floats are about $1.2 \times 10^{-7}$ apart, so the mean carries an error of about that size. In my runs with 2 to 60 values near $10^9$, the relative error stayed near $10^{-7}$ for a standard deviation of 1. It grew to about $10^{-5}$ for a standard deviation of 0.01. If the spread is that small, subtract a fixed reference value, such as a known price level, from every input first. All machines must use the same reference.

**Why it is optimal:** These arguments assume exact arithmetic.

- **Time:** Any correct algorithm must read every value when $n \ge 2$. If it skips one, moving that value far away changes the true variance but not the output. So $\Omega(n)$ is a lower bound for the total work, and one $O(1)$ step per value matches it.
- **State:** The class must report the count, the mean and the variance. Its state must therefore determine all three. Our three numbers hold exactly that information and nothing more.
- **Network:** Data on a machine can change the answer, so each machine that holds data must be heard from, directly or through another machine. We send one record of three numbers per machine, which is $O(1)$ each.

**Complexity:** Here $n$ is the total number of values, $p$ the number of partitions, and $W$ the window.

| Operation | Time | Memory |
|---|---|---|
| `variance` | $O(n)$ | $O(n)$ for the copy of the input |
| `RunningVariance.add`, `merge`, `variance` | $O(1)$ | $O(1)$ |
| `distributed_variance` | $O(n + p)$ total work | $O(1)$ per machine, $O(p)$ numbers on the network |
| `variance_by_key` | $O(n + p)$ average | one summary per key per split |
| `weighted_variance` | $O(n)$ | $O(n)$ |
| `SlidingVariance.add` | $O(1)$ amortized, $O(W)$ worst case | $O(W)$ |

With enough machines, the wall time is about the largest partition plus the merge. The merge takes $O(p)$ on one reducer or $O(\log p)$ rounds in a tree.

**Variants:**

- **Variance per key:** Each machine keeps one summary per key in a dictionary. The shuffle groups the summaries by key, and the reducer combines them. A ticker with a million rows on one machine sends one summary.
- **Weighted variance:** Replace the count with the total weight. The batch version uses two passes. It first divides every weight by the largest one, so that tiny weights do not underflow to 0. A streaming version uses $\mu \leftarrow \mu + \delta w / S$, where $S$ is the new total weight, and adds $w \, \delta \, (x - \mu)$ with the new mean. The merge rule is the same with weights in place of counts.
- **Recent values only:** The add rule can be reversed to remove the oldest value. That removal subtracts numbers, so one huge value can leave a rounding error that stays after it expires. The code avoids subtraction from $M$ by using a queue made of two stacks. The older stack stores, for each value, the summary of that value and everything newer in that stack. The newer part keeps raw values and one running summary. A query combines the top of the older stack with the running summary. When the older stack is empty, the newer values move over once, so each value moves at most once.

**Follow-ups:**

1. **Streaming:** Use Welford's update. The state is three numbers, and each value costs $O(1)$. A query at any moment is a single division. To survive a restart, save the record together with the stream position in one atomic write.
2. **Distributed:** Each machine summarizes its own values and sends one record. The reducer combines the records with the second rule. In exact arithmetic the rule is associative and commutative, so any grouping and any arrival order give the same answer.
3. **MapReduce concepts:**
   - **Map:** Turn each input split into key and value pairs. Here the value is a summary.
   - **Combine:** Shrink the output on the mapper before it crosses the network. The framework may run a combiner zero, one or many times, so its input and output must have the same type and the operation must be associative and commutative. A variance is not a valid combiner output, and a summary is.
   - **Shuffle:** Move all pairs with the same key to the same reducer. This step is usually the expensive one, because it uses the network and the disk.
   - **Reduce:** Combine all summaries of one key and divide once at the very end.
   - **Skew:** A key with far more rows than the others overloads its reducer when raw rows are sent. The combiner removes most of this problem, because each mapper sends at most one summary per key.
   - **Slow or failed machines:** The framework runs the task again, so a map task should be deterministic and free of side effects.
4. **Defending choices after using the AI tool:** The report says that the tool wrote complex and unnecessary code, and that using it led to many questions. Ask it for one small function at a time, delete what you cannot explain, and test the result yourself. Be ready for these questions:
   - Why does the update use both the old mean and the new mean? The product of the two distances equals the exact growth of $M$.
   - Why not store the sum of squares? Example 2 shows the loss of precision.
   - Why `math.fsum`? It tracks the lost low-order digits, so the batch sum is correctly rounded on typical hardware. It belongs to the standard library.
   - Why a class? The stream needs state between calls.
5. **Averaging the variances:** The average ignores the distance between the group means, and it ignores the group sizes. In Example 4, the three non-empty partitions have variances 8/9, 1/4 and 8/3. Their plain average is about 1.27, and the correct answer is 4.
6. **A task that runs twice:** Merging is not idempotent, so a duplicate record changes the answer. Give each record its partition id and let the reducer keep one record per id. Commit the output of a task atomically, so that a half-finished attempt is never read. For a stream, store the last processed offset with the state and skip older offsets.
7. **Different last digits:** Float addition is not associative, so the merge order changes the rounding. Combining records in order of partition id makes the result repeatable for a fixed partitioning. To get the same bits for any partitioning, use exact sums of $x$ and $x^2$, such as `fractions.Fraction` or fixed-point integers for prices in ticks. The exact sums are slower and their size grows slowly with the data.
8. **A different formula:** Look for a small summary that can be combined.
   - **Covariance:** Keep $n$, $\mu_x$, $\mu_y$ and $C = \sum (x_i - \mu_x)(y_i - \mu_y)$. Add $\delta_x (y - \mu_y)$ with the old $x$ mean and the new $y$ mean. The merge term is $\delta_x \delta_y n_a n_b / n$.
   - **Third moment:** Keep one more central sum, with its own merge rule.
   - **Median:** I do not know a fixed-size summary that gives an exact median for arbitrary values. Use a mergeable quantile sketch and state its error.
9. **Recent values count more:** Use exponential weights with a rate $\alpha$ between 0 and 1. With $\delta = x - \mu$, set $\mu \leftarrow \mu + \alpha \delta$ and $V \leftarrow (1 - \alpha)(V + \alpha \delta^2)$. This needs two numbers and no window. Start with $\mu$ at the first value and $V = 0$, and note that early results lean on that first value.

**Pitfalls:**

- Using the new mean in both factors of the update, or the old mean in both. Each version gives a wrong $M$.
- Dividing by $n - 1$ too early. Keep $M$ in the record, and divide once at the end.
- Reading a generator twice in the batch version. The second pass sees nothing and returns 0.
- Merging an empty partition without a check. Two empty groups lead to a division by zero.
- Changing one side of a merge before reading all of it. This breaks `state.merge(state)`.
- Letting one NaN into the stream. Every later answer is then NaN, so reject it or count it separately.
- In C++ or NumPy, integer sums of squares can overflow. Python integers do not.

**How to say it in the interview:**

1. "I will confirm the formula first: population or sample, and what to return for zero or one value."
2. "For a list, I follow the definition with two passes, and I correct for the rounded mean. I avoid the mean-of-squares shortcut, because it loses precision when the mean is large."
3. "For a stream, I keep the count, the mean and the sum of squared deviations. I will derive the update and check it by hand on 2, 4, 4."
4. "For many machines, each one sends those three numbers. The merged spread is the spread inside each part plus the spread between the means."
5. "That merge is associative and commutative in exact arithmetic, so it works as a MapReduce combiner. I divide only once, at the end."
6. "I will test an empty partition, a single value, a large offset, and random splits against the batch version. Then I would discuss retries and repeatable rounding."
