# Solution l088: Count subsets with a given sum

**Clarifying questions:**

- Are all values non-negative? I assume yes. The simple table depends on it.
- Do equal values at different positions make different subsets? I assume yes, and I offer the distinct version.
- Does the empty subset count when the target is 0? I assume yes.
- Can the list hold zeros? I assume yes, and each one doubles the count.
- Do you want the exact count or the count modulo some number?
- How large are $n$ and the target? A table over sums does not fit in memory for a target near $10^{12}$.

**Brute force:** Try all $2^n$ subsets with a bit mask and add up each one. This costs $O(n \cdot 2^n)$ time and $O(n)$ space. It is fine up to about 20 elements.

**Optimal approach:**

Many subsets share the same sum, and only the sum matters for the elements that come later. So keep one number per sum, which says how many subsets reach it.

1. Let `ways[s]` be the number of subsets of the items seen so far with sum $s$. At the start `ways[0] = 1` for the empty subset, and every other entry is 0.
2. A new value $v$ keeps every old subset. It also extends each subset with sum $s - v$ to sum $s$. So add `ways[s - v]` to `ways[s]`.
3. Go through $s$ from the target down to $v$. The entry at $s - v$ then still describes the state before this item, so the item is used at most once.
4. The answer is `ways[target]`. Return 0 at once when the target is negative or larger than the total.

The full table has one row per item. Each row reads only the row above it, so one row updated in place is enough.

For [1, 1, 2, 3] and target 4, the row over sums 0 to 4 changes like this.

| After | `ways[0..4]` |
|---|---|
| start | 1, 0, 0, 0, 0 |
| 1 | 1, 1, 0, 0, 0 |
| 1 | 1, 2, 1, 0, 0 |
| 2 | 1, 2, 2, 2, 1 |
| 3 | 1, 2, 2, 3, 3 |

**Why it is optimal:**

- **Correctness:** Every subset of the first $i$ items either leaves out item $i$ or holds it. The two groups do not overlap, so their counts add.
- **Cost:** The count also answers whether any subset exists, which is the subset sum problem. That problem is NP-complete, so no method that is polynomial in the input length is known.
- **Scope of the claim:** This is the expected interview answer for a moderate target. I do not claim that it is the fastest known method.

**Complexity:** Let $T$ be the target and $d$ the number of different values.

| Function | Time | Extra space |
|---|---|---|
| `count_subsets_with_sum` | $O(n(T + 1))$ additions | $O(T + 1)$ counts of at most $n + 1$ bits |
| `count_subsets_with_sum_modulo` | $O(n(T + 1))$ | $O(T + 1)$ small integers |
| `count_distinct_subsets_with_sum` | $O(n + d(T + 1))$ | $O(T + d)$ |
| `count_sign_assignments` | the base bounds, with $T = (\text{total} + \text{target}) / 2$ | $O(T + 1)$ |
| `count_subsets_any_integers` | $O(2^{n/2})$ expected | $O(2^{n/2})$ |

The table counts each addition as one step. Exact counts can have up to $n + 1$ bits, so a very long list pays more per addition.

**Variants:**

- **Modulus:** Take the remainder after each addition. Start with `1 % modulus`, so that modulus 1 gives 0.
- **Distinct by value:** Group equal values. A value $v$ with $c$ copies may be used 0 to $c$ times, so the new entry is the sum of `ways[s - k v]` for $k$ from 0 to $c$. That sum slides: take the new entry at $s - v$, add `ways[s]` and remove `ways[s - (c + 1) v]`. Zeros multiply every entry by $c + 1$.
- **Signs:** Let $P$ be the sum of the elements with a plus sign. Then $P - (\text{total} - P) = \text{target}$, so $P = (\text{total} + \text{target}) / 2$. Count the subsets with sum $P$. Return 0 when $\text{total} + \text{target}$ is negative or odd.
- **Any integers:** Split the list into two halves. For each half, count how often every subset sum occurs. For each left sum $s$, multiply its count by the count of $\text{target} - s$ on the right, and add the products. With $n = 36$, each half has at most 262,144 sums.

**Follow-ups:**

1. **Cost:** The time is $O(n(T + 1))$ and the space is $O(T + 1)$. This is pseudo-polynomial. The target takes about $\log_2 T$ bits to write, so $T$ can be exponential in the input length.
2. **Size of the answer:** The count can reach $2^n$, for example with $n$ zeros and target 0. Python integers grow as needed. A 64-bit integer overflows for large $n$, so in Java or C++ I would ask for a modulus or use big integers.
3. **Target near the total:** Leaving out a subset with sum $\text{total} - T$ gives a subset with sum $T$. This pairing is one to one, so both targets have the same count. I can solve for $\min(T, \text{total} - T)$ after checking that $T$ is in range.
4. **Huge target, short list:** A table is too large. The split into halves in Variant 4 does not depend on the size of the values.
5. **Negative values:** The bounds of the loop and the early return are no longer valid. I can keep a dictionary from sum to count, or shift the table by the total of the negative values. The dictionary must be updated from a copy, so that one item is not used twice.
6. **Unlimited use:** Run the inner loop upward from $v$ to $T$. The entry at $s - v$ may then already include the current item. This counts collections of values when the input values are distinct. A zero must be rejected, because it gives infinitely many answers. If the order of the picks matters, put the loop over sums outside the loop over values.
7. **Listing:** Use backtracking: choose an index, recurse from the next one and undo the choice. The output can hold $2^n$ subsets, so listing can cost far more than counting.

**Pitfalls:**

- Running the inner loop upward uses one item several times. The list [5] would then reach 10.
- Stopping the loop at $v + 1$ misses the subset that holds $v$ alone.
- Skipping zeros, or returning early at sum 0, loses the doubling.
- Treating equal values as one in the base problem undercounts [2, 2, 2].
- Forgetting that `ways[0] = 1` makes every count 0.
- In the sign version, integer division hides an odd $\text{total} + \text{target}$. Check the parity first.

**How to say it in the interview:**

1. "I will confirm that the values are non-negative, that positions make subsets different and that the empty subset counts."
2. "Trying every subset costs $2^n$. Only the sum of a partial choice matters later, so I keep a count for each sum up to the target."
3. "Each item either stays out or moves a count from s minus v to s. I go from high to low so that the item is used once."
4. "I will trace [1, 1, 2, 3] with target 4, and I expect 3."
5. "I will test target 0, zeros, an empty list and a target above the total."
6. "The time is O(n times target) and the space is O(target). This is pseudo-polynomial, and for a huge target with a short list I would split the list into halves."
