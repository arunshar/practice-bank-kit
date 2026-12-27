# a052: solution

Here $n$ is the number of elements, $k$ is the count, $C$ is the budget and $V$ is the largest input value. $L$ is the number of bits in the largest score that is worth testing. A **mask** is a number whose 1 bits are the bits that we want in the score. A value **contains** a mask when it has a 1 at every one of those bits.

The source example is correct, and the tests check it. The source also points toward building the answer from the highest bit down, and it suggests three edge cases: `k = 1`, `budget = 0`, and an answer that needs a bit that no input has. All three are in the tests.

**Clarifying questions:**

- Is the budget one shared total, or a limit for each element? The example fits a shared total, because the raises 1 and 2 use all 3 units.
- Can I only raise values, or lower them too?
- Do I choose exactly `k` elements, and can they sit anywhere?
- Are all values zero or more? A negative number has a sign bit, which changes what a large AND means.
- How large are $n$, the values and the budget? This decides whether I can test every possible score.

**Brute force:** Test every target score $T$ from 0 to $V + C$. For each one, compute the cheapest raise that makes each element contain $T$, and add the $k$ smallest raises. The largest $T$ whose sum fits in $C$ is the answer. This takes $O((V + C) \cdot n \log n)$ time with sorting. The tests use this method, and they also use a more basic one that tries every way to spend the budget.

**Optimal approach:** The key insight is that one high bit is worth more than all lower bits together. The value 8 beats $4 + 2 + 1 = 7$. So we can decide the bits one at a time from the top, and we never need to undo a bit that we kept.

1. Start with `mask = 0`.
2. For each bit from high to low, let `candidate` be the mask plus that bit.
3. For each element, compute the cheapest raise that makes it contain `candidate`.
4. Add the `k` smallest raises. If the sum is at most the budget, set `mask = candidate`.
5. Return `mask`.

The cheapest raise takes one step per element. Let $p$ be the highest bit that is in the mask and missing from the value.

- If no bit is missing, the raise is 0.
- Otherwise bit $p$ must turn from 0 to 1. The bits above $p$ can stay as they are. After bit $p$ turns on, the bits below it are free to drop, so they become exactly the low bits of the mask.
- The raise is the low part of the mask minus the low part of the value, where the low part means bits 0 to $p$.

For example, take the value 5 (`101`) and the mask 6 (`110`). Bit 1 is the highest missing bit. The low part of the mask is `10` and the low part of the value is `01`, so the raise is $2 - 1 = 1$.

The full run on `[5, 4, 1, 7, 2]` with `k = 3` and `budget = 3` looks like this.

| Candidate | Raise for 5, 4, 1, 7, 2 | Sum of the 3 smallest | Kept |
|---|---|---|---|
| 4 (`100`) | 0, 0, 3, 0, 2 | 0 | yes |
| 6 (`110`) | 1, 2, 5, 0, 4 | 3 | yes |
| 7 (`111`) | 2, 3, 6, 0, 5 | 5 | no |

The answer is 6.

The loop needs a starting bit. The score is at most the smallest of the $k$ final values, so it is at most their average. Those values sum to at most the $k$ largest inputs plus $C$. The code starts at the top bit of that average. Starting at the top bit of $V + C$ is also correct and is easier to say aloud.

**Why it is optimal:** The proof has three parts.

- **The raise is smallest:** Suppose the raised value first differs from the old value at bit $j$, where it has a 1 and the old value has a 0. If $j < p$, bit $p$ would still be missing, so $j \ge p$. Choosing $j = p$ gives the smallest result, and the bits below $p$ must at least contain the mask.
- **The test is exact:** The score contains a mask exactly when all $k$ chosen values contain it. The elements do not affect each other's cost, so the cheapest total is the sum of the $k$ smallest raises.
- **No kept bit is a mistake:** Let $M$ be the result and suppose that a larger score $A$ is reachable. Look at the highest bit where they differ. $A$ has a 1 there and $M$ has a 0, and they agree above it. The candidate at that step had only bits of $A$, so the plan for $A$ also reaches that candidate within the budget. The algorithm would have kept the bit, which is a contradiction.

The same argument shows that the score of the final plan is exactly $M$. The score contains $M$, and no reachable score is larger than $M$.

For the running time, reading every element is necessary. With `k = 1` and `budget = 0` the answer is the maximum, and any element that you skip could be the maximum. This gives a lower bound of $n$ steps. The method takes $L$ passes, and I do not claim that the factor $L$ is needed.

**Complexity:** The code sorts the raises for each bit, so the time is $O(L \cdot n \log n)$ and the extra space is $O(n)$. Quickselect replaces the sort and gives $O(L \cdot n)$ expected time. $L$ is at most 47 under the bank's limits. The largest allowed input ran in about 1 to 1.5 seconds in one local run.

**Variants:**

1. **Return the plan:** Run the base method to get the best score. Compute the raises for that score once more, and take the `k` cheapest positions. Their sum is the smallest total, because any plan with this score must make `k` values contain it. The cost is one extra pass.
2. **Neighbors only:** Only the choice step changes. Replace the `k` smallest raises with the smallest sum over any window of `k` neighbors, and slide the window in $O(n)$. The proof still holds, because each window can be tested on its own. The time after the starting sort is $O(L \cdot n)$.
3. **Turn the question around:** A number is at least `target` in one of two cases. It contains every bit of `target`, or it agrees with `target` above some 0 bit and has a 1 there. This gives at most one mask for each 0 bit, plus `target` itself. Compute the cost of each mask and take the smallest. Let $L'$ be the bit length of the larger of `target` and $V$. Only the lowest $L'$ bits need a test. Raising a value to $2^{L'} - 1$ contains every mask in that range, and it costs less than raising the value to $2^{L'}$ or beyond. The time is $O(L' \cdot n \log n)$.

**Follow-ups:**

1. **Lowering allowed:** The method stays the same, and only the cost of one element changes. Take the cheaper of the raise and the best drop. For the drop, let $p$ be the highest missing bit again. Find the lowest bit $j$ above $p$ that is 1 in the value and 0 in the mask. Turn bit $j$ off and set every bit below it to 1. If no such $j$ exists, no drop works. For the value 8 and the mask 7, the drop to 7 costs 1 while the raise to 15 costs 7. The proof still holds, because it only needs that a plan for a mask also serves every mask with fewer bits. I checked the drop formula against a direct search for all values and masks below 300, but it is not part of `solution.py`.
2. **Fixed-width integers:** The budget and the sums need 64 bits. Write `1L << bit` in Java, because `1 << bit` is a 32-bit shift. The sum of raises has a less obvious risk. If the loop starts at the top bit of $V + C$, one raise can be near $2^{46}$ under the bank's limits. The sum of $10^5$ such raises is about $7 \cdot 10^{18}$, which is just under $2^{63}$. A budget limit of $2 \cdot 10^{14}$ would already overflow. Add the sorted raises one at a time and stop when the sum passes the budget.
3. **Data on many machines:** Each machine computes its own raises for the candidate mask. When `k` is small, each machine sends its `k` smallest raises and a coordinator merges them. When `k` is large, the coordinator searches for a cutoff by halving the range. Each machine replies with the count and the sum of its raises up to the cutoff. Ties at the cutoff all cost the same, so the coordinator takes only as many as it needs. The process runs once for each bit.
4. **At least `k`:** The answer does not change. Adding an element to an AND can only clear bits, so any plan with more than `k` elements can drop the extra ones without a loss.

**Pitfalls:**

- Fixing the chosen elements at the first bit is wrong. In `[8, 9, 13]` with `k = 2` and no budget, all three pass bit 3, but only 9 and 13 also pass bit 0. Choose again for each candidate.
- Choosing the `k` largest elements is wrong. For `[8, 7, 7]` with `k = 2` and `budget = 0`, the best score is 7 from the two 7s, while 8 and 7 give 0.
- Starting at the top bit of the largest input misses new bits. `[3, 3]` with a budget of 2 reaches 4.
- Adding the missing bits with OR costs too much. For the value 5 and the mask 6, OR gives 7 at a cost of 2, but 6 costs only 1.
- Using a strict test against the budget loses plans that spend all of it. The source example spends exactly 3 of 3.
- In variant 3, testing only the mask `target` is wrong. Two 6s already beat a target of 5 at no cost.

**How to say it in the interview:**

This question came from an online assessment, so there may be nobody to talk to. Use the same steps as short comments, or say them if it comes up in a live round.

1. "I will restate it. I have a shared budget for raising values, then I choose any `k` of them, and I want the largest AND." I check the example by hand: 5, 4 and 7 become 6, 6 and 7 for a cost of 3.
2. "The direct method tests every target score. That is too slow when the values and the budget are large."
3. "A higher bit beats all lower bits together, so I decide bits from the top and keep a bit if I can afford it."
4. "I can afford a mask if the `k` cheapest raises fit in the budget. Each raise has a direct formula from the highest missing bit."
5. "I choose the `k` elements again for every candidate, because the cheapest ones can change."
6. "The time is $O(L \cdot n \log n)$ with sorting. I will test `k = 1`, a budget of zero, and a case that needs a new bit."
