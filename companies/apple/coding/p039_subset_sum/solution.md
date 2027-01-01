# Solution p039: Subset sum: decide, then list every subset

The source names the techniques. Part 1 asks for dynamic programming with reduced space, and Part 2 asks for backtracking.

**Clarifying questions:**

- Are all values non-negative? The source says yes, and both the table and the pruning test depend on it.
- Does the empty subset count, so that target 0 is reachable? I assume yes.
- Do equal values at different positions make different subsets? The source does not say. I treat them as different and offer the distinct version.
- How large are n and the target? The table is good for a moderate target, and it does not fit in memory for a target near $10^{12}$.
- Should Part 2 return the subsets, print them or yield them? This decides whether the output has to stay in memory.

**Brute force:** Try all $2^n$ subsets with a bit mask and add up each one. This costs $O(n \cdot 2^n)$ time and $O(n)$ space beyond the output. It solves both parts, but Part 1 needs far less when the target is moderate.

**Optimal approach:**

*Part 1.* Many subsets share the same sum, and only the sum matters for the rest of the array. So keep one flag per sum and forget which items made it.

1. Let `reachable[s]` say whether the items seen so far have a subset with sum $s$. At the start, only `reachable[0]` is true.
2. For each value $v$, set `reachable[s]` when `reachable[s - v]` is true.
3. Go through $s$ from `target` down to $v$. The entry at $s - v$ then still describes the state before this item, so the item is used at most once.
4. The answer is `reachable[target]`. The code stops early once it is true, and it returns `False` at once when the target exceeds the total.

The full table has one row per item. Each row reads only the row above it, so a single row updated in place is enough.

*Part 2.* A yes or no flag cannot tell the subsets apart, so the search has to build them.

1. Keep the list `chosen`, the next allowed index `start` and the sum that is still needed, `remaining`.
2. When `remaining` is 0, save a copy of `chosen`. Keep going after that, because a later zero gives another answer.
3. For each index from `start`, take the value if it fits, recurse from the next index, and then remove it.

A value larger than `remaining` is skipped. This is safe because no later value can bring the sum back down.

**Why it is optimal:**

- **Part 1:** The solution meets the limits that the question sets. It is not the fastest known method in theory. Published algorithms run in about $\tilde{O}(n + \text{target})$ time with randomization, but nobody expects them in a phone screen. The problem is NP-complete, so no algorithm that is polynomial in the input length is known.
- **Part 2:** The output alone can force the cost. Take $n$ zeros and target 0. All $2^n$ subsets are answers, and together they hold $n \cdot 2^{n-1}$ values. Any method that writes them all out needs at least that many steps in this case.

**Complexity:** Let $T$ be the target and $K$ the number of subsets that Part 2 finds.

| Function | Time | Extra space |
|---|---|---|
| `has_subset_sum` | $O(nT)$ | $O(T)$ |
| `all_subsets_with_sum` | $O(2^n)$ search plus $O(nK)$ copying | $O(n)$, plus $O(nK)$ output |
| `distinct_subsets_with_sum` | the same bounds, with $K$ distinct answers | $O(n)$, plus the output |
| `find_one_subset` | $O(nT)$ | $O(T)$ |
| `count_subsets_with_sum` | $O(nT)$ additions | $O(T)$ counts of at most $n + 1$ bits |
| `iter_subsets_with_sum` | $O(nT + nK)$ | $O(nT)$ |
| `has_subset_sum_any_integers` | $O(2^{n/2})$ expected | $O(2^{n/2})$ |

The table has $T + 1$ entries and every function first reads all $n$ values, so read $nT$ as $n(T + 1)$ when the target is 0.

The $O(2^n)$ search bound has a short proof. Each recursive call stands for a different subset. Each loop step looks at one call and one new index, and that pair also names a different subset. So there are at most $2^n$ calls and at most $2^n$ loop steps.

The recursion space is $O(n)$. Each level adds one element, so there are at most $n + 1$ active calls. Each call holds a constant number of variables, and all calls share one `chosen` list.

**Variants:**

- **Distinct by value:** Sort first. At one level of the search, skip a value that equals the one just before it. The first copy at that level already covers every combination that starts with this value. The test is `i > start`, so a second copy is still allowed one level deeper. A set of tuples also works, but it first generates every duplicate.
- **One witness:** For each sum, store the index of the item that first made it reachable. Walk back from the target by subtracting that item. The smaller sum was reachable before the item arrived, so its stored index is smaller. The indices strictly decrease, and no item is used twice.
- **Count only:** Replace the flag with a number and the "or" with an addition. A zero correctly doubles every count.
- **Long array with few answers:** First compute which sums each suffix of the array can reach. Then enter a branch only when the rest of the array can finish it. Every state on the search tree now leads to at least one answer, so there are at most $(n + 1)K$ states. The code uses its own stack, so a long array does not hit Python's recursion limit.
- **Any integers:** Split the array into two halves and collect all subset sums of each half. For each left sum $s$, look for $\text{target} - s$ on the right. With $n = 40$, each half has at most about one million sums.

**Follow-ups:**

1. **List every subset:** Use the search in Part 2. It is a different technique because the flags in Part 1 merge subsets that share a sum.
2. **Time and space:** Part 1 takes $O(nT)$ time and $O(T)$ space. Part 2 takes $O(2^n)$ time for the search. Its recursion uses $O(n)$ space, and the output is extra.
3. **Is it polynomial?** No. It is pseudo-polynomial. The target takes only about $\log_2 T$ bits to write, so $nT$ can be exponential in the input length. Adding one bit to the target can double the work.
4. **Full cost of Part 2:** The search is $O(2^n)$. Copying the answers adds $O(nK)$, and $K$ can reach $2^n$ when every element is zero and the target is 0. The strict worst case is therefore $\Theta(n \cdot 2^n)$. I would give the expected $O(2^n)$ first and then add this detail.
5. **Equal values as one choice:** Use the distinct variant, which sorts and skips repeats at each level.
6. **One valid subset:** Use the witness variant. It keeps $O(T)$ memory, because one index per sum is enough.
7. **Huge target or negative values:** Split the array in half when n is at most about 40. If the values are negative but small, a table still works after shifting the sums. It then covers the range from the sum of the negative values to the sum of the positive ones.
8. **Unlimited use of each element:** Run the inner loop upward from $v$ to `target`. The entry at $s - v$ may then already include the current item, which is what repeated use needs.

**Pitfalls:**

- Running the inner loop upward in Part 1 uses one item several times. The array [5] would then reach 10.
- Returning as soon as `remaining` is 0 loses answers when a zero comes later, as in [4, 0] with target 4.
- Saving `chosen` itself stores the same list many times, and that list is empty at the end. Save a copy.
- Writing `i > 0` in the distinct variant forbids repeated values inside a subset, so [2, 2] is lost. The right test is `i > start`.
- The skip test `arr[i] <= remaining` is wrong when values can be negative.
- `all_subsets_with_sum` is recursive, and Python's default recursion limit is 1000. The search goes depth first, so 1,500 ones with target 1500 raise `RecursionError` almost at once, before any answer is saved. Below that limit the running time is the problem, because a call that holds $d$ positive elements implies at least $2^d$ calls in a full search. Use `iter_subsets_with_sum` for long subsets.

**How to say it in the interview:**

1. "I will confirm three points. Values are non-negative, the empty subset reaches 0, and equal values at different positions count as different subsets."
2. "For the decision, only the sum matters. I keep one flag per sum from 0 to the target and update the flags for each item."
3. "One row is enough because each row depends only on the previous one. I go from high to low so that each item is used once. That is O(n times target) time and O(target) space."
4. "I will trace [5, 1, 8, 3, 2] with target 10, and then I will test target 0, an empty array and [5] with target 10."
5. "To list the subsets, flags are not enough, so I build them with backtracking. I choose a value, recurse from the next index and undo the choice. I keep going at zero remaining, because zeros can still be added."
6. "The search is O(2^n), and the recursion is O(n) deep. The output is extra, and it can reach n times 2^n values. If there are few answers, I can use suffix reachability to skip dead branches."
