# a028: solution

Here $n$ is the number of packages. A package fits next to another one when the two weights sum to at most 9.

**Clarifying questions:**

- Do you want a yes or no answer, or the order itself?
- If several orders are valid, may I return any of them?
- Is a sum of exactly 9 allowed? The strict wording "less than 10" is the same rule for integers.
- What should I return when no order exists, and what should I return for an empty input?
- Are the first and last packages neighbors? I assume that they are not.

**Brute force:** Try every order and check its neighbor sums. This costs $O(n \cdot n!)$ time and $O(n)$ space. It is useful only for checking a faster method on small inputs.

A better first version sorts the weights and then alternates the heaviest package with the lightest one. It takes $O(n \log n)$ time, and it is `arrange_weights_baseline` in the code. Its proof is under follow-up 2.

**Optimal approach:** The key insight is that a heavy package is hard to place, because few weights fit next to it. We should therefore place the heaviest package that fits as early as possible, and keep the light ones for later. Only ten weights exist, so ten counters replace the sort.

1. Count how many packages have each weight.
2. Start with the largest weight.
3. After placing weight $p$, take the largest remaining weight that is at most $9 - p$.
4. If packages remain and none of them fits, return `None`.

For `[9, 0, 8, 1, 7]`, the order starts with 9. Only 0 fits after 9. Then 8 is the largest weight that fits after 0, then 1 fits after 8, and 7 comes last. The result is `[9, 0, 8, 1, 7]`.

For `[9, 9, 0, 1]`, the order starts 9, 0, 9. The remaining 1 does not fit after 9, so the answer is `None`.

**Why it is optimal:** There are two claims to prove.

The greedy choice is safe. Suppose that a valid order continues after $p$ with weight $y$, while $x$ is the largest remaining weight that fits after $p$. If $y = x$, there is nothing to do. Otherwise the order looks like $p, y, \dots, x, z, \dots$ with $y < x$. Reverse the part from $y$ to $x$, which gives $p, x, \dots, y, z, \dots$. The sums inside the reversed part do not change, and only two new pairs appear:

- The pair $p, x$ fits, because we chose $x$ to fit after $p$.
- The pair $y, z$ fits, because $y + z < x + z \le 9$.

If $x$ was the last package, the second pair does not exist. The same reversal of a prefix shows that some valid order starts with the largest weight. So whenever a valid order exists, one exists that agrees with every greedy choice. If the greedy method gets stuck, there is no valid order.

The time bound cannot be improved beyond a constant factor. Take $n \ge 2$ packages that all weigh 1, for which a valid order exists. If an algorithm skips one package, change that package to 9. A 9 can stand only next to a 0, and there is no 0, so the answer becomes no. The algorithm saw no difference, so it is wrong on one of the two inputs. Every correct algorithm must therefore read all $n$ weights on this input, even for the yes or no version.

**Complexity:**

| Version | Time | Extra space without the output |
|---|---|---|
| Try every order | $O(n \cdot n!)$ | $O(n)$ |
| Sort and alternate | $O(n \log n)$ | $O(n)$ |
| Ten counters | $O(10n) = O(n)$ | $O(10) = O(1)$ |
| Yes or no from counters | $O(n)$ to count, then constant time | $O(1)$ |

The string wrapper first turns the digits into a list, so it uses $O(n)$ extra space.

**Variants:**

1. **Yes or no only:** `arrange_weights(weights) is not None` is a correct answer. `can_arrange` needs only the counters. For each heavy weight $v$ from 5 to 9, it splits the packages into three groups.
   - $H$ is the number of packages with weight at least $v$. Two of them never fit together.
   - $L$ is the number of packages with weight at most $9 - v$. Only these fit next to a package of weight $v$ or more.
   - $M$ is the number of all other packages.

   A valid order exists exactly when every $v$ satisfies $H \le L + 1$ if $M = 0$, and $H \le L$ if $M > 0$. In an order, each gap between two consecutive $H$ packages needs at least one $L$ package, so $L \ge H - 1$. If $L = H - 1$, each gap holds exactly one $L$ package and nothing else. An $M$ package would have to stand outside the gaps, but then one more $L$ package would be needed beside the first or last $H$ package. So $M$ must be 0 in that case. The proof in follow-up 2 shows that these conditions are also sufficient.
2. **Digit string:** Check that every character is one of the ten ASCII digits, solve the list version, and join the result.
3. **Strict wording:** For integers, a sum below 10 is the same as a sum of at most 9, so the code does not change.

**Follow-ups:**

1. **Linear time:** A comparison sort ignores the fact that only ten values exist. Ten counters hold the same information as the sorted list, and filling them takes one pass. Each placement then scans at most ten counters, so the total is at most about $10n$ steps. The same counters also give a counting sort, so the alternating version becomes linear too.
2. **Any limit and any integers:** Ten counters no longer cover all values, so `arrange_with_limit` sorts and alternates in $O(n \log n)$ time. Call a weight heavy when twice the weight is above the limit, and light otherwise. Two heavy weights never fit together, and two light weights fit together in every case.
   - **Construction:** Sort the $k$ heavy weights downward as $b_1 \ge b_2 \ge \dots$ and the $m$ light weights upward as $s_1 \le s_2 \le \dots$. Build $b_1, s_1, b_2, s_2, \dots$ and put any remaining light weights at the end.
   - **What to check:** We need $k \le m + 1$, and $b_i + s_i$ within the limit for each $i \le \min(k, m)$. The pair $s_i, b_{i+1}$ then fits too, because $b_{i+1} \le b_i$.
   - **Why a failure is final:** If $k > m + 1$, there are too few light weights to separate the heavy ones. If $b_i + s_i$ is too large, set $v = b_i$ in the three-group argument above. At least $i$ weights are in $H$, at most $i - 1$ are in $L$, and $s_i$ itself is in $M$. That breaks the condition $H \le L$, so no order exists.
   - **Link to variant 1:** Each failure of the construction breaks one of the counter conditions. So when all conditions hold, the construction succeeds, and the conditions are sufficient.
3. **Too many weights to store:** Ten counters are enough for the yes or no answer, so `can_arrange` reads the stream once and stores nothing else. Two machines can count separately and add their counters. The order itself has $n$ items, so it should be written out as it is produced. The greedy loop needs only the counters and the previous weight for that. Run the yes or no check first, because the greedy loop may find a dead end only after it has written part of the order.

**Pitfalls:**

- Picking the smallest weight that fits is wrong. On `[9, 0, 8, 1, 7]` it gives 9, 0, 1, 7, and then 8 does not fit.
- Starting with the smallest weight is wrong. On the same input it gives 0, 9, and then nothing fits.
- Checking only $H \le L + 1$ is wrong. The input `[9, 9, 0, 1]` passes that check for every $v$, but no valid order exists.
- An empty input returns an empty list, which is false in Python. Test the result with `is None`.
- A weight of $-1$ silently updates the counter for 9 unless the code checks the range first.
- `str.isdigit` accepts digits from other scripts, so the string version compares against the ten ASCII digits.

**How to say it in the interview:**

1. "First I want to confirm the output. I will return the order, or `None` if there is none, and the yes or no answer follows from that."
2. "Trying all orders is factorial. A heavy package has few possible neighbors, so I want to place the heaviest one that fits at each step."
3. "This is safe because of a reversal argument. If a valid order uses a smaller weight here, I can reverse the part up to the larger one, and both new pairs still fit."
4. "Sorting would give $O(n \log n)$. There are only ten weights, so I count them and scan ten counters per step. That is $O(n)$ time and constant extra space."
5. "Let me trace two cases. For 9, 0, 8, 1, 7 the method returns that same order. For 9, 9, 0, 1 it places 9, 0, 9, and the 1 does not fit, so it returns `None`."
6. "I would also test an empty input, a single 9, all fives, an input with mostly heavy weights, and an input with many zeros. If you only need yes or no, the ten counters are enough, even for a stream."

**Note on the source:** Its example is correct. Its notes suggest the same greedy rule without a proof, so the reversal argument above fills that gap. The tests also compare the code with every order of every digit multiset of up to five packages.
