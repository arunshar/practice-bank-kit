# b042: Solution

**Clarifying questions:**

- Can I use each position once, or can I reuse an element? I assume that each position is used at most once.
- Does the empty combination count when the target is 0? I leave it out unless you want it.
- When one combination is the start of another, does the shorter one come first? I assume that it does.
- Do you need the full list, or only a count? The count has a much cheaper solution.

**Brute force:** Sort the array and try all $2^n$ subsets of positions. Keep each subset that sums to the target in a set, which removes repeats, and then sort the set. With $K$ distinct answers, this costs $O(n \cdot 2^n + nK \log K)$ time and $O(nK)$ space. With $n = 20$ there are about one million subsets.

**Optimal approach:** Sort the array and run a depth-first search that picks elements from left to right. Three rules make it correct and fast.

1. **Skip equal values at the same depth:** Suppose the search has just tried a value as the next element. A second copy of that value at the same depth can only produce combinations that the first copy already produced. The first copy can still be followed by the second copy one level deeper, so `-1 -1 3` is not lost.
2. **Continue after a hit:** Record the path when it reaches the target, and then keep going. Later values can add up to zero. With `-3 -1 0 1` and target `-3`, the path `-3` is a hit, and `-3 -1 1` is another hit below it.
3. **Look ahead before going down:** For each index `i`, first compute the set of all sums that the elements from `i` onward can make. The search takes a value only if the remaining amount is in the set for the next index. Every branch that it enters therefore ends in at least one answer.

The key insight is the third rule. With negative numbers, a partial sum alone does not tell you whether a branch can still succeed. The set of reachable sums answers that question exactly. It stays small, because the sums of $n$ values with total absolute value $A$ all lie in a range of $A + 1$ integers. Here $A \le 20 \cdot 50 = 1000$.

The version in `unique_combinations_plain` uses only the first two rules. Write it first in an interview, because it already fits the limits. Then add the lookahead sets.

The search gives the required order without a final sort. It records a path before it extends it, so a shorter combination comes before its extensions. It also tries the next values in increasing order.

**Why it is optimal:** Any algorithm must read $n$ numbers and write every number of the output. Let $L$ be the total count of numbers written, so $\Omega(n + L)$ time is needed. The search enters one node for each distinct non-empty prefix of an answer, and there are at most $L$ of them. Each node scans at most $n$ positions, so the search costs $O(n(L + 1))$. This is within a factor of $n$ of the output size, plus the cost of the sets. The sets cost $O(nA)$, which depends on the size of the values. Some dependence of this kind is expected, because deciding whether any combination exists is the subset sum problem, which is NP-complete when the values can be large.

**Complexity:** Let $S = \min(2^n, A + 1)$, which bounds the size of each set of sums.

| Version | Time | Extra space without the output |
|---|---|---|
| With lookahead sets | $O(n \log n + nS + n(L + 1))$ expected, because of hashing | $O(nS)$ |
| Plain search | $O(n \cdot 2^n)$ | $O(n)$ |

The output itself can be large. With the 20 values from -10 to 9 and target 0, a run of the code lists 29,503 combinations that hold 292,680 numbers. On that input, one local run took about 0.03 s with the sets and 0.14 s without them. With the values from 31 to 50 and target 81 there are only 10 answers. The plain search still took about 0.14 s there, and the version with the sets took less than 0.001 s.

**Variants:**

1. **Count only:** A distinct combination is fixed by how many copies of each distinct value it uses. Process the distinct values one at a time and keep a map from sum to number of ways. For a value `v` with `c` copies, each old sum `s` adds its count to `s + j * v` for `j` from 0 to `c`. The work is $O(nA)$ map updates, since the values of $c + 1$ add up to at most $2n$. Subtract one when the target is 0 and the empty combination does not count.
2. **Fixed size:** Run the same search with a counter of elements still needed, `r`. Sorting gives simple bounds here. The smallest sum that uses `r` elements from index `i` onward is the sum of the next `r` values. That sum never falls as `i` grows, so the loop can stop once it is above the remaining amount. This stop is safe with negative values because the number of elements is fixed. The largest sum that starts with `values[i]` adds the last `r - 1` values, and the loop skips `i` when that sum is too small. Prefix sums give both bounds in $O(1)$. The worst case is still exponential.

**Follow-ups:**

1. **Target 0:** The base search records a path only after it adds an element, so the empty combination never appears. To include it, start the result list with one empty combination when the target is 0. In the printed format it becomes an empty line, which looks the same as "no answer". I would ask for a different marker in that case.
2. **Which stops stay safe:** The answer depends on the sign of the target, given that the array is sorted in increasing order.
   - For a positive target, both stops are safe. A path that hits a positive target ends in a positive value, so every later value is positive and no extension can add zero. A sum above a positive target also means that the last value is positive, so later values only increase it.
   - For target 0, stopping on a larger sum is safe for the same reason. Stopping on a hit is wrong, because `0 0` also sums to 0.
   - For a negative target, both stops are wrong. With `-2 -1` and target `-3`, the first sum `-2` is already above the target, yet `-2 -1` is the answer.
   - The source gives one warning, which is to keep searching after a hit, because later values can add up to zero. That matters for a target of 0 or less. My code uses the reachable sums, which work for every sign.
3. **Unlimited reuse:** The answer can be infinite. If the array holds a positive value $p$ and a negative value $-q$, then $q$ copies of $p$ plus $p$ copies of $-q$ add up to zero. Any valid combination can absorb this block again and again. A zero in the array has the same effect. The question needs a cap on the length or on the copies per element. With a cap on the length, search over combinations of at most that many elements.
4. **Forty elements with large values:** Sets of reachable sums can then grow to $2^{40}$. Split the array into two halves of 20 and list the $2^{20}$ subset sums of each half. Put one list in a hash set, and look up the target minus each sum from the other half. This takes $O(2^{n/2})$ expected time and space. If the target is 0 and the empty combination does not count, handle the pair of two empty halves separately.
5. **Output too large for memory:** Turn the search into a generator, or write each combination when it is found. The search already produces them in the final order, so nothing has to be kept for sorting. Memory is then the lookahead sets plus one path.

**Pitfalls:**

- **Incomplete sample:** The source example prints five combinations. The correct answer has eight, and the tests check the full list with a brute force. Its missing lines are `-1 -1 0 1 2`, `-1 -1 0 3` and `-1 -1 1 2`.
- **Wrong duplicate check:** The condition is `i > start`. With `i > 0` the search never uses a second copy of a value directly after the first, so it loses `-1 -1 3`.
- **Return after a hit:** This loses answers when the target is 0 or negative.
- **Shared path:** Append a copy of the path. Otherwise every stored result points to the same list, which ends up empty.
- **Lookahead index:** After taking index `i`, check the set for `i + 1`. The set for `i` still allows sums that need element `i` a second time. The output stays correct, but the search can then enter dead branches and lose its output-size guarantee.
- **Recursion depth:** The depth is at most $n + 1$. That is safe for $n = 20$. Python's default limit is 1000 frames, so an input with about 1000 elements needs an explicit stack.

**How to say it in the interview:**

1. "I will confirm three rules first. Each position is used once, equal values are separate elements, and I leave out the empty combination when the target is 0."
2. "I sort the array and search from left to right. At one depth I skip a value that equals the one before it, so each combination appears once."
3. "With negative numbers I keep searching after a hit, because later values can cancel out. I also do not stop just because the sum has passed the target."
4. "This version takes $O(n \cdot 2^n)$ time, which is fine for 20 elements. I will write it now and trace it on `-3 -1 0 1` with target `-3`."
5. "To avoid dead branches, I precompute the sums that each suffix can reach. The search then enters a branch only if it leads to an answer, so its cost follows the output size."
6. "I would test repeated zeros, a negative target, a target of 0, and an input with no answer."
