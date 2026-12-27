# s034 solution: Count non-decreasing arrays with required digit sums

**Clarifying questions:**

- Are equal neighbors allowed? Yes, because the array is non-decreasing.
- Are 1 and 5000 both included? Yes. The value 5000 matters for digit sum 5.
- Should the function return the count or the arrays? It returns the count modulo $10^9+7$.
- Can a required sum have no legal value? Within the source limits it cannot, because every sum from 1 to 31 has at least one value. The largest is 31, from 4999.

**Brute force:** List the legal values for each index, try every combination, and keep the non-decreasing ones. If the largest group has $g$ values, this costs $O(n \cdot g^n)$ time. The largest group has 365 values, so three indices already give about 49 million combinations. The report says that candidates who began with brute force tended to run out of time.

**Optimal approach:** The next element depends on the past only through the last value. All prefixes that end in the same value can therefore share one counter.

Let $dp_i[v]$ be the number of valid prefixes of length $i+1$ that end in the value $v$. It is zero unless the digit sum of $v$ is `required_sum[i]`. For a legal $v$, the rule is

$$dp_i[v] = \sum_{u \le v} dp_{i-1}[u].$$

1. At index 0, every legal value has count 1.
2. The sum grows as $v$ grows, so one running total serves the whole row. There is no need for an inner loop over $u$.
3. Adding up the final row gives the count, which is then taken modulo $10^9+7$.

`count_arrays_basic` does this over all values from 1 to $V = 5000$. It costs $O(nV)$, which is about $2.5 \times 10^7$ steps at the limits.

`count_arrays` skips the zeros. It groups the values by digit sum once, in increasing order. A row then holds counts only for its own group. One pointer moves through the previous group while a loop moves through the current group. When the loop reaches $v$, the pointer has passed every previous value $u \le v$, and a prefix sum gives their total count.

**Why it is optimal:** The value limit is a fixed 5000, so each row costs at most a constant number of steps and the running time is $O(n)$ in the length of the input.

No correct algorithm can skip an entry of the input. Take the input with $n \ge 2$ ones. Its count is $\binom{n+3}{3}$, because a valid array is a multiset of size $n$ from 4 values. Suppose the algorithm never reads index $i$, and change that entry to 31.

- If a later entry exists, the count becomes 0, because nothing with digit sum 1 can follow 4999. The original count is not 0 modulo $p = 10^9+7$, because $p$ is prime and $n+3 < p$.
- If $i$ is the last index, the count becomes $\binom{n+2}{3}$. The difference is $\binom{n+2}{2}$, which is also not 0 modulo $p$.

The answer changes in both cases, so the algorithm must read all $n$ entries. This proves a lower bound of $\Omega(n)$ for these limits. It does not prove that the constant, which depends on the group sizes, is the best one.

**Complexity:** Let $g_i$ be the size of the group for index $i$.

| Version | Time | Extra memory |
|---|---|---|
| `count_arrays_basic` | $O(nV)$ | $O(V)$ |
| `count_arrays` | $O(V \log V + \sum_i (g_{i-1} + g_i))$ | $O(V)$ |

The $\log V$ factor counts the digits in the setup step. The largest groups are those for sums 15 and 16, with 365 values each. A row therefore touches at most 730 entries, and 5000 rows touch about 3.65 million. In one local run with alternating sums 16 and 17 at $n = 5000$, the grouped version took about 0.2 seconds and the basic version took about 0.6 seconds.

**Variants:**

1. **Strictly increasing:** The pointer stops before an equal value, so the condition is $u < v$. Nothing else changes.
2. **Another value range:** Build the groups from `low` to `high`. The counting code stays the same.
3. **Return one array:** Pick the smallest legal value that is at least the previous one, and use binary search in the group. This is safe by an exchange argument. The greedy choice at each index is no larger than the choice in any valid array, so it leaves at least as many options for later indices. If the greedy method gets stuck, no valid array exists.

**Follow-ups:**

1. **Checking the solution:** I would write the brute force with a small cap, such as 60, and compare it with the fast version on short random inputs. I would then check two facts by hand. The input `[1, 1]` gives 10, and the counts of all 31 single sums add up to 5000. A long input of equal sums also tests the modulo step against a formula.
2. **Length 1,000,000:** The method is still linear in $n$, and memory beyond the input does not grow. The bound is about 730 million entry visits, which is too slow in plain Python but realistic in C++. A run of equal sums can be shortened. After $k$ more steps in the same group, the entry at position $b$ gets the entry at position $a \le b$ with weight $\binom{b-a+k-1}{k-1}$. One convolution then replaces $k$ rows. This helps when the input has long runs.
3. **Value limit $10^{18}$:** The groups can no longer be listed, so this method does not work. For $n = 1$, a digit DP counts the values, with the remaining digit sum as its state. For a very small $n$, a digit DP can process all elements together from the highest digit down. Its state holds one remaining sum per element and which neighbors are still equal, so the state count grows exponentially with $n$. I do not know a method that is efficient for both large $n$ and large limits.
4. **All sums equal:** Every index uses the same $g$ values. A non-decreasing array is then a multiset of size $n$, so the count is $\binom{g+n-1}{n}$. For sum 1, $g = 4$ and $n = 2$ give $\binom{5}{2} = 10$, which matches the example.
5. **AI hint:** I would first state the DP definition myself, and use the hint to confirm the transition or to find an edge case. I would still test any suggested code against the brute force, because the hidden tests decide the result.

**Pitfalls:**

- An inner loop over all $u \le v$ costs $O(nV^2)$, or $O(n g^2)$ with groups. The running total removes it.
- The running total must include $u = v$ in the base task. Leaving it out counts strictly increasing arrays, and `[1]` still returns 4, so the source example does not catch the bug.
- The value 5000 is easy to lose with `range(1, 5000)`. The input `[31, 5]` catches this mistake.
- In place updates of one row mix counts from two indices. Use a separate new row.
- In C++ or Java, reduce the running total at each step and use a 64-bit type.

**How to say it in the interview:**

1. "I will confirm that equal neighbors are allowed and that 1 and 5000 are both legal."
2. "Brute force tries every combination, which grows exponentially with n. I will keep it only as a test."
3. "Only the last value matters for the next step, so I count prefixes by their last value."
4. "Each new count is a prefix sum of the old row. One running total makes a row linear, and the total is about 25 million steps."
5. "I can group values by digit sum and merge two sorted groups, which cuts a row to at most 730 entries."
6. "I will test `[1]`, `[1, 1]`, `[31, 5]` and `[31, 1]`, and then compare with brute force under a small cap."
