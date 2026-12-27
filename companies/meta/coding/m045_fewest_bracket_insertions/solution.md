# m045 solution: fewest insertions to make parentheses valid

The source gives only a one-sentence summary, tagged string, stack, greedy and easy. The variants and follow-ups below are mine.

**Clarifying questions:**

- Does the string hold only `(` and `)`? I assume that it does, and I raise an error otherwise.
- Do I return the count or the repaired string? The summary asks for the count.
- May I insert at any position, including the ends? I assume that I may.
- Is the empty string valid? I assume that it is, so its answer is 0.

**Brute force:** List valid strings from the shortest up, and stop at the first one that contains the input as a subsequence. Giving every character its own partner works, so at most $n$ pairs are needed. The number of valid strings with $k$ pairs is the Catalan number $C_k$, which grows roughly like $4^k$. The time is $O(n \cdot 4^n)$ as a safe bound. The tests use this method as the reference on short strings.

**Optimal approach:** Read the string once and keep two numbers. `waiting` counts each `(` that has no partner yet. `inserted` counts each `(` that we had to add.

1. On `(`, add 1 to `waiting`.
2. On `)` with `waiting > 0`, subtract 1 from `waiting`, because the pair is complete.
3. On `)` with `waiting == 0`, add 1 to `inserted`. No earlier `(` is free, so this `)` needs a new one.
4. At the end, return `inserted + waiting`, because each `(` that still waits needs one new `)`.

The key insight is that a `)` can only use an earlier `(`. When none is free, later input cannot help, so the decision is final. A stack would hold only identical `(` characters, so its size is all we need.

**Why it is optimal:** Let $d$ be the final value of `inserted` and $e$ the final value of `waiting`. Cut the input right after the last `)` that had no partner.

- The part before the cut has exactly $d$ more `)` than `(`, because every other bracket there is paired inside that part. Every prefix of a valid string has at least as many `(` as `)`. So at least $d$ insertions of `(` must go before the cut.
- The part after the cut has exactly $e$ more `(` than `)`. Every suffix of a valid string has at least as many `)` as `(`. So at least $e$ insertions of `)` must go after the cut.

These are different insertions, so every solution uses at least $d + e$. The scan uses exactly $d + e$, so it is optimal. If no `)` lacked a partner, the first part is empty and $d = 0$.

**Complexity:** The time is $O(n)$ and the extra space is $O(1)$. The linear time cannot be improved in the worst case. Take a valid input, whose answer is 0. Flipping any one character makes the counts of `(` and `)` unequal, so the answer is no longer 0. A method that skips a character cannot tell these two inputs apart.

**Variants:**

- **Return the string:** `repair` runs the same scan. It writes a `(` right before each `)` that has no partner, and it appends `waiting` copies of `)` at the end. The number of insertions is again $d + e$. The time and the output space are $O(n)$.
- **Two closers for each opener:** `min_insertions_double_close` keeps `owed`, the number of `)` still needed. A `(` adds 2 and a `)` subtracts 1. When `owed` is 0 and a `)` arrives, the code adds a `(` first. When `owed` is odd and a `(` arrives, half of a `))` was read. The code adds the missing `)` first, because a `(` may not stand inside a `))`. The answer is `inserted + owed`, in $O(n)$ time and $O(1)$ space.
  - *This count is minimal.* Look at the `)` between two neighboring original `(`, or before the first one, or after the last one. In a valid result, each such stretch holds whole `))` pairs, so its number of `)` is even. A stretch with an odd number therefore needs at least one inserted `)`. Add those forced characters, and treat each `))` as one closer.
  - The cut argument from the base problem now applies. With $d$ closers that lack an opener and $e$ openers that lack a closer, at least $d + 2e$ more insertions are needed. The scan uses exactly the forced characters plus $d + 2e$.
- **Several bracket types:** `min_insertions_multi` uses interval dynamic programming. Let $C(i, j)$ be the answer for the characters $i$ to $j - 1$, with $C = 0$ for an empty slice. Character $i$ either gets an inserted partner, or it pairs with a matching closer at position $k$:

$$C(i, j) = \min\Big(1 + C(i+1, j),\ \min_{k} \big(C(i+1, k) + C(k+1, j)\big)\Big)$$

  The two cases cover everything. If the partner is an inserted character, removing that pair leaves a valid string for the rest with one insertion fewer. If the partner is the original character $k$, pairs cannot cross it, so the inside and the outside are separate problems. The time is $O(n^3)$ and the space is $O(n^2)$. I do not claim that the cubic time is the best possible.

**Follow-ups:**

1. **Proof of the minimum:** Cut the string after the last `)` without a partner. The left part forces $d$ inserted openers, and the right part forces $e$ inserted closers. The parts do not overlap, so $d + e$ is a lower bound, and the scan reaches it.
2. **Insertions and deletions:** The two minimums are equal, for one type and for several types. Given a set of deletions, keep each of those brackets and insert a partner right beside it. That uses the same number of insertions. In the other direction, take a repaired string and drop every pair that contains an inserted character. Each inserted character removes at most one original bracket. The equality fails for the variant with two closers, where `")"` needs 1 deletion but 2 insertions.
3. **Chunks on many machines:** Reduce each chunk to a pair $(c, o)$, where $c$ counts the `)` without a partner and $o$ counts the `(` without a partner. Two neighboring chunks match $m = \min(o_1, c_2)$ pairs, so the result is $(c_1 + c_2 - m,\ o_1 + o_2 - m)$. The merge is associative, because each pair describes the fully reduced form of its chunk. Chunks must merge with their neighbors in order. The final answer is $c + o$.
4. **Several types:** The method does not carry over. One counter for each type reports 0 for `([)]`, but the brackets cross and the answer is 2. A stack that pairs a closer only with the top opener is valid but not minimal. For `([)`, it uses 3 insertions, and `([])` needs only 1. The interval method gives the true minimum. A typed stack is still the right tool for only checking whether a string is valid.

**Pitfalls:**

- Returning the difference between the two counts is wrong. For `)(` the counts are equal, but the answer is 2.
- Letting one balance go below zero hides unmatched closers, because a later `(` cancels them.
- Forgetting to add `waiting` at the end returns 0 for `(((`.
- In the variant with two closers, forgetting the odd case returns 0 for `()())`, but the answer is 1.
- Building strings to simulate the insertions is slow and not needed for a count.

**How to say it in the interview:** This was the first problem of a phone screen, so aim to finish early and leave time for the second one.

1. "I will confirm that the string holds only parentheses and that you want the count."
2. "A closer can only match an earlier opener. If none is free, I must insert one, and nothing later changes that."
3. "An opener may still find a partner later, so I count the open ones and settle them at the end."
4. Write the loop with the two counters, and state $O(n)$ time and $O(1)$ space.
5. Trace `()))((` aloud. The scan inserts 2 openers and ends with 2 waiting, so the answer is 4. Then check `)(` and the empty string.
6. Offer the proof in two sentences, and mention that several bracket types need a different method.
