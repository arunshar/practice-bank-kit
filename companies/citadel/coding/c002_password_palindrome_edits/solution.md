# Solution c002: Fewest character changes that make a password follow a palindrome rule

**Clarifying questions:**

- Are the blocks independent, or must the password also repeat with period $k$? This question matters most, because the reports disagree.
- Do you mean fixed blocks, or every substring of length $k$?
- Is $n$ a multiple of $k$? If it is not, what happens to the short last block?
- Is a change only a replacement, and does each change cost 1?
- Do you want only the count, or a repaired password too?

**Brute force:** For each block, try every palindrome of length $k$ and keep the closest one. There are $26^{\lceil k/2 \rceil}$ such palindromes, so the cost is $O(n \cdot 26^{\lceil k/2 \rceil})$. This is hopeless for large $k$, but it is a good checker for short strings.

**Optimal approach:** A block is a palindrome exactly when each mirrored pair of letters matches. Each position belongs to at most one pair, so a change in one pair never affects another pair. Walk two indices inward in each block and count the pairs that differ. Each differing pair costs one change, because we copy one letter onto the other. The middle letter of an odd block is free.

The same idea in general form solves every variant. The rule splits the positions into groups that must hold equal letters. A group of size $g$ whose most common letter appears $m$ times costs $g - m$. A mismatched pair is the case $g = 2$, $m = 1$.

**Why it is optimal:**

- **Fewest changes:** Every group must end with a single letter $c$. The positions that stay unchanged held $c$ from the start, so at most $m$ of them stay. The group therefore needs at least $g - m$ changes, and keeping the most common letter reaches that number. The groups do not overlap, so the group minimums add up to the total minimum.
- **Running time:** Take $k \ge 2$ and an input of all `a`. Suppose an algorithm skips one letter of some mirrored pair. That letter could be `a` or `b`, and the right answers are 0 and 1, so the algorithm fails on one of the two inputs. It must read all $2 \lfloor k/2 \rfloor \cdot n/k \ge 2n/3$ paired letters, so linear time is the best order possible.

**Complexity:** `min_block_changes` takes $O(n)$ time and $O(1)$ extra space. The code also checks that the input holds only `a` to `z`, which is $O(n)$ time as well.

**Variants:**

1. **Repeating password:** The letters at offsets $r$ and $k - 1 - r$ of every block must all be equal. For each $r$ from 0 to $\lceil k/2 \rceil - 1$, pool those letters and pay the pool size minus the top count. On `abcaabca` with $k = 4$, the outer pool is `aaaa` and costs 0. The inner pool holds two `b` and two `c` and costs 2. The time is $O(n)$ because the pools together hold each letter once, and a pool has no more distinct letters than letters. Our slices use $O(n/k)$ extra space. Counting by index lowers that to one table of at most 26 counts.
2. **Every substring:** There are three cases.
   - If $k = 1$, the answer is 0.
   - If $k = n$, there is one window, so the base solution applies.
   - If $2 \le k < n$, take two neighboring windows that start at $a$ and $a + 1$. The first window mirrors $i$ to $j = 2a + k - 1 - i$. The second window mirrors $j$ to $i + 2$. So the letters at $i$ and $i + 2$ are equal, and a suitable $a$ exists for every $i \le n - 3$. All even positions share one letter, and all odd positions share one letter. Mirrored positions differ by $k - 1$ modulo 2. An odd $k$ adds no new link, so we fix the two halves separately. An even $k$ links the halves, so the whole password becomes one letter.
   - The time is $O(n)$. The slices for odd $k$ use $O(n)$ extra space, and counting by index removes them.

**Follow-ups:**

1. **Return the password:** Keep the most common letter of each pool, write it at both offsets of one block, and repeat the block $n/k$ times. Break a tie with the smaller letter. The pools are independent, and the smaller letter at the first position of a pool gives the smaller password. The result is therefore the first one alphabetically among those with the fewest changes. `repair_periodic_password` does this, and `abcaabca` becomes `abbaabba`.
2. **Short last block:** First ask what the rule says. If the short block must be a palindrome on its own, set the right index to $\min(start + k, n) - 1$ and keep the rest. If the password must only have period $k$ and the last block is a cut-off copy, the pools by index modulo $k$ still work, and the pool sizes become uneven. The current code raises `ValueError` here, because the statement promises a multiple of $k$.
3. **A cost for each position:** Replace counts with weights that are not negative. For each group, add up the cost of the positions holding each letter, and keep the letter with the largest sum. The group costs its total weight minus that sum. The proof is the same.
4. **Edits one at a time:** Under the base rule, an edit touches one pair, so compare that pair before and after and adjust the answer in $O(1)$. Under the repeating rule, store a table of 26 counts for each pool. An edit changes two counts in one pool, and a rescan of 26 entries gives its new top count. The tables use $O(26k)$ space in total.
5. **Telling the rules apart:** The input `aaabbb` with $k = 3$ gives 0 for blocks, 3 for the repeating rule and 2 for every substring. The two source examples cannot separate blocks from the repeating rule, because each example gives the same answer under both. If the assessment statement is unclear, work its samples by hand under each rule before you code.

**Pitfalls:**

- Do not assume that the two rules agree because the samples pass. Example `aabb` with $k = 2$ gives 0 under one rule and 2 under the other.
- Do not count the middle offset of an odd block twice in the repeating rule. A doubled pool gives a doubled cost.
- Stop the offset loop at $\lceil k/2 \rceil$. Stopping at $\lfloor k/2 \rfloor$ loses the middle offset, and that offset does cost changes in the repeating rule.
- Do not apply the parity result to $k = n$. There is only one window, so `abcba` with $k = 5$ costs 0.
- Avoid building a new string after each change, because that makes the work quadratic. The candidates said that the hidden tests are strict about time.
- `str.islower` accepts letters such as `é`, so check against `a` to `z` directly.

**How to say it in the interview:**

1. "I want to confirm the rule first. Are the blocks independent, or must they also be identical?"
2. "A palindrome only says that mirrored letters are equal. So the rule splits positions into groups that must match."
3. "Within a group I keep the most common letter and change the rest. Nothing can do better, because the kept letters must already be equal."
4. "For independent blocks each group is a pair, so I count mismatched pairs. That is linear time and constant space."
5. "If the password must also repeat, I pool offset $r$ with offset $k - 1 - r$ over all blocks, and the total is still linear."
6. "I will test $k = 1$, $k = n$, an odd $k$, and one input where the two rules differ."

In the online assessment there is no interviewer, so write steps 1 and 2 as a short comment. Choose the rule from the statement and its samples.
