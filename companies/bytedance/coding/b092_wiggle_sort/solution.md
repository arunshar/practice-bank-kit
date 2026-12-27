# b092: Wiggle sort, solution

**Clarifying questions:**

1. Is the rule strict (`<` and `>`) or non-strict (`<=` and `>=`)? This matters most, because the simple pass for the non-strict rule does not solve the strict one. I take non-strict as the base.
2. Must I change the list in place? I assume yes.
3. Is any valid order accepted? I assume yes.
4. Does the list start with a valley or a peak? I assume a valley at index 0.
5. For the strict rule, is an answer guaranteed? I do not assume it, and I raise `ValueError` when no answer exists.

**Brute force:** Try every order of the values and return the first one that satisfies the rule. This costs $O(n! \cdot n)$ time and $O(n)$ space. The tests use it as the reference on small inputs.

A better first answer is to sort the list and then swap the pairs at indices (1, 2), (3, 4), and so on. After the swap, each odd index holds a value at least as large as both neighbors. This costs $O(n \log n)$ time, and `wiggle_sort_by_sorting` implements it.

**Optimal approach:** Walk from left to right and look at each adjacent pair once. At index $i$, check the rule between `nums[i-1]` and `nums[i]`. If the pair breaks the rule, swap it.

The key insight is that a swap never damages the part that is already fixed. Consider an even index $i$, where `nums[i-1]` must be a peak.

- Let $a$, $b$ and $c$ be the values at $i-2$, $i-1$ and $i$. The earlier steps ensure $a \le b$.
- The rule needs $b \ge c$. If it fails, then $b < c$.
- After the swap, the values are $a$, $c$, $b$. The new pair satisfies $c > b$, and the old pair still holds because $a \le b < c$.

The case of an odd index is the same argument with every inequality reversed. By induction, the whole prefix is valid after each step.

Here is a trace on `[7,2,9,4,4,1]`:

| Index | Rule | Check | List after the step |
|---|---|---|---|
| 1 | up | 7 <= 2 fails, so swap | `[2,7,9,4,4,1]` |
| 2 | down | 7 >= 9 fails, so swap | `[2,9,7,4,4,1]` |
| 3 | up | 7 <= 4 fails, so swap | `[2,9,4,7,4,1]` |
| 4 | down | 7 >= 4 holds | `[2,9,4,7,4,1]` |
| 5 | up | 4 <= 1 fails, so swap | `[2,9,4,7,1,4]` |

**Why it is optimal:** For $n \ge 1$, the pass makes exactly $n-1$ comparisons between values. No correct algorithm that learns about the values only by comparing them can use fewer in the worst case. The proof goes as follows.

1. Take an input with distinct values, and suppose the algorithm makes fewer than $n-1$ comparisons. Draw a graph with one node per value and one edge per comparison. The graph has too few edges to be connected.
2. The output is a path through all the values. So some adjacent pair in the output has its two values in different components.
3. Add one large constant to every value in one of these components, or subtract it, so that this adjacent pair now breaks the rule. Every comparison inside a component keeps its result, and no comparison was made between two components.
4. The algorithm sees the same results and produces the same arrangement, which is now wrong. This is a contradiction.

So the pass meets the lower bound exactly, and it uses only $O(1)$ extra space.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `wiggle_sort` | $O(n)$ | $O(1)$ |
| `wiggle_sort_by_sorting` | $O(n \log n)$ | up to $O(n)$ for Python's sort |
| `wiggle_stream` | $O(n)$ | $O(1)$, because it holds one value |
| `wiggle_sort_strict` | $O(n \log n)$ | $O(n)$ |
| `wiggle_sort_strict_linear` | expected $O(n)$, worst case $O(n^2)$ | $O(1)$ |

All functions use loops, so Python's recursion limit does not affect them.

**Variants:**

1. **Strict rule, by sorting:** The greedy pass is not enough here. It leaves `[1,2,2,3]` unchanged, but the strict rule needs an order such as `[2,3,1,2]`. Sort the values into $s$. Let $m = \lceil n/2 \rceil$ be the number of valleys. Put the $m$ smallest values on the even indices from large to small, and put the rest on the odd indices from large to small. This order keeps copies of the median far apart.
2. **Strict rule, linear:** Find the median with quickselect. Then run a three-way partition that visits the odd indices first and the even indices second. Values above the median go to the front of that visiting order, and values below it go to the back. The map from a virtual index $v$ to a real index is $(2v+1) \bmod (n \mid 1)$, where $n \mid 1$ is a bitwise OR.
3. **Peak first:** Swap the roles of the odd and even indices. The proof does not change. `wiggle_sort` takes a `peak_first` flag for this.

**Follow-ups:**

1. **Avoiding the sort:** The rule only constrains neighbors, so a full sort does more work than needed. The three-value argument above is the proof, and I would write $a \le b < c$ on the board.
2. **When the strict rule has no answer:** Let $f = \lfloor n/2 \rfloor$ be the number of peaks. An answer exists exactly when no value appears more than $f$ times, with one exception. If $n$ is odd, the minimum may appear $f+1$ times.
   - **These conditions are needed:** Equal values cannot be adjacent, so a value appears at most $\lceil n/2 \rceil$ times. If $n$ is odd and a value appears $f+1$ times, then it fills every even index. Those are all the valleys, so every other value is larger, and the value is the minimum.
   - **These conditions are enough:** In the sorted layout, index $2k$ holds $s[m-1-k]$ and index $2k+1$ holds $s[n-1-k]$. Neighbors are $f$ or $f+1$ places apart in $s$, and the peak has the larger place. Two equal neighbors would therefore mean at least $f+1$ copies of one value. In the allowed exception, all the copies are valleys, so no peak is equal to them.
   - **Detection:** A value with more than $f$ copies covers the middle of the sorted list, so it is the median. The linear version counts only the median.
3. **Strict rule in linear time and constant space:** Variant 2 does this in expected linear time. After the partition, each peak is at least the median and each valley is at most the median. Two neighbors can be equal only if both equal the median. The copies of the median are consecutive in the visiting order, and neighbors are at least $f$ steps apart there, so the counting argument above rules that out. The median-of-medians method gives worst-case $O(n)$ time, but its constant is larger, and its usual recursive form also uses stack space.
4. **Stream:** After the greedy step at index $i$, the value at $i-1$ is final, because later steps touch only indices $i$ and above. So the program holds one value, compares it with the next one, and sends out the correct one of the two. `wiggle_stream` does this. This does not carry over directly to the strict rule: after reading `1, 2, 2`, no strict order exists yet, but adding a 3 makes one possible.
5. **Testing many correct outputs:** Check two properties. The output satisfies the rule, and it has the same counts of values as the input. For the strict rule, also compare with brute force on every small multiset, so that both the success and the `ValueError` cases are checked.

**Pitfalls:**

- Solving the wrong version is the most expensive mistake. Ask about equal neighbors first.
- A test that compares with one fixed output rejects correct answers. A test that checks only the rule accepts a function that loses values.
- In the strict sorted version, placing both halves from small to large fails. For `[1,2,2,3]` it gives `[1,2,2,3]`, where the two copies of 2 touch.
- In the strict version with odd $n$, the lower half needs the extra value, because there is one more valley than peaks.
- A two-way partition around the median is not enough for the strict rule, because it does not group the copies of the median together.
- Using $n$ instead of $n \mid 1$ as the modulus breaks the index map for even $n$.

**How to say it in the interview:**

1. "First I want to confirm the rule. Are equal neighbors allowed, and is any valid order fine?"
2. "A simple answer is to sort and then swap each pair from index 1. That costs $O(n \log n)$."
3. "The rule only talks about neighbors, so I think one pass is enough. I check each adjacent pair and swap it when it breaks the rule."
4. "The swap is safe. If $a \le b$ and $b < c$, then after the swap $a \le c$ still holds, so the prefix stays valid."
5. "This takes $n-1$ comparisons and constant space. I will trace one small example with a repeated value, then test the empty list and the all-equal list."
6. "If you want strict inequalities, I would use the median and a three-way partition, and I would first check whether an answer exists."
