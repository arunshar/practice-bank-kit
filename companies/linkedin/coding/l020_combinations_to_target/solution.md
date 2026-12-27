# l020 solution: Unique combinations that sum to a target

**Clarifying questions:**

- Is every candidate positive, and is the target positive? The pruning, the size bounds and the counting table depend on this. Follow-up 4 says what still works without it.
- May the list hold repeated values, and does each copy count as its own element?
- Are two combinations equal when they hold the same values from different positions?
- Does the output need a fixed order?
- How large are the list and the target, and do you want the combinations or only their number?

**Brute force:** Try all $2^n$ subsets of positions, keep those that sum to the target, sort each one, and store it in a set. This takes $O(n \cdot 2^n)$ time. The set also holds every answer during the search. With $n = 100$ this cannot finish. The source calls it a weak answer to remove duplicates with a set at the end.

**Optimal approach:** Sort the list. Then build each combination from its smallest value to its largest with backtracking. Keep the current path and the sum that remains.

- At one depth, try the values from index `start` to the right.
- If the value is larger than the remaining sum, stop this depth. The list is sorted, so every later value is too large as well.
- If `i > start` and the value equals the one before it, skip it.
- Otherwise choose it and go one level deeper from `i + 1`.
- When the remaining sum is zero, save a copy of the path.

The key insight is the skip rule. A depth of the search answers the question "which value comes next in this combination?" If the same value answers that question twice, both branches build the same combinations. The first copy has more elements to its right, so its branch already covers everything that a later copy could build. A repeated value is still allowed one level deeper, because that is a different question. This is how `[1,1,6]` survives while `[1,7]` appears only once.

The interview version is short:

```python
def combination_sum2(candidates, target):
    values = sorted(candidates)
    results, path = [], []

    def extend(start, remaining):
        if remaining == 0:
            results.append(path[:])
            return
        for i in range(start, len(values)):
            if values[i] > remaining:
                break
            if i > start and values[i] == values[i - 1]:
                continue
            path.append(values[i])
            extend(i + 1, remaining - values[i])
            path.pop()

    extend(0, target)
    return results
```

The file `solution.py` runs the same search with an explicit stack, so a combination with thousands of elements does not hit Python's recursion limit. It also stores, for each index, the first index that holds a larger value. The skip is then one lookup.

**Why it is optimal:**

- **Correctness:** Every distinct combination has one sorted form. At each depth the search tries each distinct next value once, at its first available copy. It therefore reaches each sorted form exactly once.
- **Output bound:** Any algorithm must write the output, so it needs time at least equal to the total length $S$ of all answers.
- **The output can be exponential:** Take the values 1 to $n$. The $2^n$ subsets have at most $n(n+1)/2 + 1$ different sums. Some sum is therefore shared by at least $2^n / (n(n+1)/2 + 1)$ subsets, and all of them are distinct combinations. No algorithm that lists them can be polynomial in $n$.
- **Limit of this claim:** The simple search can also visit many partial paths that lead to no answer. Follow-up 3 removes that waste.

**Complexity:** Let $N$ be the number of distinct partial combinations whose sum is at most the target.

- **Time:** $O(n \log n + N + S)$ for `solution.py`. $N \le 2^n$ and $S \le n \cdot 2^n$, which gives the loose bound $O(n \cdot 2^n)$. The short version above walks over equal copies one by one, and the same loose bound covers it.
- **Space:** $O(n)$ besides the output. The path holds at most $\min(n, T)$ elements for target $T$, because each value is at least 1.
- **With the source limits:** The search is small. A combination is a way to write its sum as positive integers, so $N$ is at most the number of integer partitions of 0 to 30. That total is 28,629, and 5,604 of them sum to 30. A target of at most 30 makes 100 elements safe.

**Variants:**

1. **Unlimited reuse:** Remove repeated values first, and then go deeper from `i` instead of `i + 1`. The skip rule is no longer needed, because all values are distinct. In `solution.py` both functions share one search, and only the `step` argument differs. The path can hold up to $T / \min(\text{values})$ elements.
2. **Split a list to limit the largest sum:** Guess a limit $L$ and fill parts greedily from the left. Start a new part only when the next number would exceed $L$. This uses the fewest parts for that limit, because each part ends as late as it can. If a limit works, every larger limit works too, so binary search finds the smallest one. The search runs between the largest number and the total sum. If the greedy result has fewer parts than required, you can cut a part further without raising the maximum, since `parts` is at most the list length and the numbers are not negative. The time is $O(n \log(\text{sum}))$ and the extra space is $O(1)$.

**Follow-ups:**

1. **The line that changes:** The deeper call changes from `i + 1` to `i`. With `i + 1` an element is spent after one use. With `i` it stays available. The duplicate check belongs to the version with repeated input values, and the reuse version can remove duplicates before the search.
2. **Only the count:** Use dynamic programming over sums. Let `ways[s]` be the number of distinct combinations with sum $s$. Process each distinct value once with its number of copies $m$. Add `ways[s - k * value]` for $k$ from 1 to $m$, and go through $s$ downward so that the older entries do not include this value yet. Grouping the copies is what prevents double counting. The time is $O(nT)$ and the space is $O(T)$, plus the count of each value. Treating each copy as a separate item would count `[1,7]` twice in the first example.
3. **Few answers:** First compute which sums each suffix of the sorted list can form. A Python integer works as a bit set, so this takes $n$ shifts of $T$ bits. During the search, choose a value only if the rest of the sum can be formed from the elements after it. Every partial path then leads to at least one answer. With $D$ distinct values the search makes $O(S \cdot D)$ table lookups. If one lookup takes constant time, the total is $O(n \log n + nT + S \cdot D)$. The tables use $O(nT)$ bits. The Python code shifts a whole integer for each lookup, so one lookup costs up to $O(T/w)$ steps for a word size of $w$ bits. A byte array would make it constant. For the even numbers 2 to 200 and target 2001, the tables show at once that there is no answer. The simple search would try a huge number of even sums first.
4. **Zeros or negative numbers:** The answer depends on the target.
   - **Positive target:** The short version still returns the right answer, which is easy to miss. Sorting puts negatives and zeros first, so the remaining sum cannot fall below zero. A value larger than the remaining sum is therefore positive, and so is every value after it. The remaining sum reaches zero only after a positive choice, so nothing after it can add zero.
   - **Target of zero or less:** Both rules break. With `[-3,-2]` and target -5, the early stop fires at once because -3 is larger than -5, and the answer `[-3,-2]` is lost. With target 0, the search saves the empty path and returns. You would drop both rules, visit all distinct sub-multisets, and check the sum at every nonempty node.
   - **What else changes:** The skip rule still works. The pruning gets weaker, because each negative choice raises the remaining sum. The counting table and the bit sets assume sums from 0 to the target, so they need an offset. With unlimited reuse, a zero, or a negative value next to a positive one, can give infinitely many combinations. I would refuse such input.
5. **Result too large for memory:** Return a generator that yields one combination at a time. The search needs only the path and the sorted list, so memory stays $O(n)$. The caller can stop early or write each answer to disk. Offer the count from follow-up 2 first, so that the caller knows the size.

**Pitfalls:**

- Writing `i > 0` in place of `i > start` in the skip rule. This loses `[1,1,6]`, because the second 1 is refused one level deeper.
- Forgetting to sort. Both the skip rule and the early stop need sorted values.
- Saving `path` itself and not a copy. All answers then point to one list, which ends up empty.
- Using `>=` in the early stop. This loses every answer whose last value equals the remaining sum.
- Spending the whole round here. The same round also held l021, and the source suggests finishing this problem in under 15 minutes.
- Assuming that code execution is available. Reports say that it is off by default in this round, so practice a dry run by hand.

**How to say it in the interview:**

1. "I will confirm that all numbers are positive, that each element is used once, and that equal values give the same combination."
2. "The brute force tries every subset and removes duplicates with a set. It does the same work many times, so I will avoid duplicates during the search."
3. "I sort the list and build each combination in nondecreasing order. At one depth I try each distinct value only once, and I stop when the value exceeds the remaining sum."
4. "The check is `i > start` and not `i > 0`, because a second copy is allowed one level deeper." Then write the code.
5. "I will trace `[2,5,2,1,2]` with target 5." The path 1, 2, 2 is saved. The start 2, 2 has 1 left and no value fits. The value 5 is saved.
6. "The worst case is exponential because the output can be. If you allow unlimited reuse, the deeper call uses `i`. If you want only the count, I would switch to dynamic programming over sums."
