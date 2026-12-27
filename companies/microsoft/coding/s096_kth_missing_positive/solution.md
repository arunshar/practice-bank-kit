# s096: Kth missing positive number, solution

Only the title was available in the source, so this answer solves the standard form of the problem that `question.md` states.

**Clarifying questions:**

- Is the list sorted, and can it hold duplicates? I assume it is strictly increasing.
- Does the count start at 1 or at the first element? I assume 1. Variant 1 covers the other reading.
- Can the answer lie beyond the last element? Yes, because every larger integer is missing.
- Can the list be empty? Yes, and then the answer is `k`.
- How large can `k` be? A large `k` rules out counting up one integer at a time.

**Brute force:** Put the list in a set and count up from 1. Skip each integer in the set, and stop at the `k`-th integer that is absent. This takes $O(n + k)$ time and $O(n)$ space.

A single pass over the list removes the dependence on `k`. Start with the guess `k`, and add 1 for each element that is at most the current guess. Stop at the first element above the guess. This takes $O(n)$ time and $O(1)$ space, and it is a good first answer to write.

```python
def one_pass(numbers, k):
    guess = k
    for number in numbers:
        if number > guess:
            break
        guess += 1
    return guess
```

**Optimal approach:** One element tells us how many integers are missing before it.

- If nothing were missing, the element at index $i$ (counting from 0) would be $i + 1$.
- The real value is `numbers[i]`, so exactly $m(i) = \text{numbers}[i] - (i + 1)$ positive integers are missing before it.
- The list is strictly increasing, so each step to the right adds at least 1 to the value and exactly 1 to the index. Therefore $m(i)$ never decreases.

Binary search can then find the first index $p$ with $m(p) \ge k$, or $p = n$ when no index qualifies. The elements before $p$ are smaller than the answer, and the elements from $p$ onward are larger. So the answer has exactly $p$ present integers and $k - 1$ missing integers below it, and the answer is $k + p$.

For `[2, 3, 5, 9]` the counts $m$ are 1, 1, 2, 5. With `k = 4`, the first count of at least 4 is at index 3, so the answer is $4 + 3 = 7$.

**Why it is optimal:** Take the $n + 1$ lists that hold $1, \dots, j$ followed by $j + 1 + k, \dots, n + k$, for $j = 0, \dots, n$. The answer for list $j$ is $k + j$, so all $n + 1$ answers differ. In this family, the element at index $i$ is either $i + 1$ or $i + 1 + k$. Each read therefore has two outcomes, and $r$ reads separate at most $2^r$ lists. A correct method needs at least $\lceil \log_2(n + 1) \rceil$ reads in the worst case. The binary search has $n + 1$ possible results and halves them with each read, so it needs at most that many. The code reads one more element to check that the list starts at 1 or above.

**Complexity:** The time is $O(\log n)$ and the extra space is $O(1)$. The value of `k` does not affect the number of steps.

**Variants:**

1. **Count from the first element:** The number of missing integers between `numbers[0]` and `numbers[i]` is `numbers[i] - numbers[0] - i`. The same search works, and the answer is `numbers[0] + k + p - 1`. The code shares one helper that takes a `floor`, which is 0 for the base problem and `numbers[0] - 1` here. The time is $O(\log n)$.
2. **Messy input:** Put the positive values in a set, which removes duplicates. The answer is at least `k` and at most $k + n$, so start at `k` and count the distinct values up to `k`. Walk upward until `candidate - present_so_far` reaches `k`. The walk takes at most $n$ steps. The expected time is $O(n)$ and the space is $O(n)$. Sorting first also works in $O(n \log n)$ time.
3. **Many queries:** Check the list once, and then run one search per query. The time is $O(n + q \log n)$ for $q$ queries. If the queries are already sorted, one two-pointer pass takes $O(n + q)$.

**Follow-ups:**

1. **Can you prove that the read count is the smallest possible?** Yes. The family of $n + 1$ lists above forces $\lceil \log_2(n + 1) \rceil$ reads in the worst case, and the search meets that number.
2. **What if the sorted list has duplicates?** The formula breaks, because an index then counts repeated values. For `[2, 2, 2]`, index 2 would give $2 - 3 = -1$ missing integers. I would use the one-pass scan and skip an element that equals the one before it, which takes $O(n)$ time. No method can skip elements in the worst case. Take the list $1, 3, 5, \dots, 2n - 1$ with $k = 2n$. For any list of values from 1 to $2n$ with $d$ distinct values, the answer is $2n + d$. If one element after the first changes to equal its left neighbor, the list stays sorted and $d$ drops by 1. Only a read of that element reveals the change, so each element after the first must be read.
3. **What if the input is a sorted stream?** The one-pass scan needs only the current guess. It uses $O(1)$ memory, and it can stop at the first element above the guess.
4. **What if numbers are inserted and deleted?** Keep the numbers in a balanced search tree that stores subtree sizes. At a node, the rank gives $i$, so $m(i)$ is known on the way down. Each insert, delete and query takes $O(\log n)$. A Fenwick tree over the value range also works when that range is small.
5. **What can go wrong with the arithmetic?** The sum `low + high` and the answer `k + p` can overflow a 32-bit integer. I would write `low + (high - low) / 2` and use 64-bit values. Python integers do not overflow.

**Pitfalls:**

- The answer is `k + p`. A formula based on `numbers[p - 1]` reads index -1 when `p` is 0, and Python returns the last element without an error.
- The test must be `missing_before < k`. With `<=`, the search passes an element that is larger than the answer. For `[10]` and `k = 9`, that gives 10, which is in the list.
- The upper limit must start at `n`, because the answer can lie beyond the last element.
- A full check of the ordering costs $O(n)$ and hides the gain from the search. State the ordering as a precondition.

**How to say it in the interview:**

1. "I will confirm that the list is strictly increasing, that `k` starts at 1, and that the answer may lie beyond the last element."
2. "The simple method counts up from 1 with a set. A single pass improves it, because each element at or below my guess pushes the guess up by one."
3. "I can do better, because each element shows how many integers are missing before it. That count is the value minus its position."
4. "The count never decreases, so I binary search for the first index with at least `k` missing. The answer is `k` plus that index."
5. "I will trace `[2, 3, 5, 9]` with `k = 4`. The counts are 1, 1, 2 and 5, the index is 3, and the answer is 7."
6. "I will test an empty list, a list with no gaps, and `[10]` with `k` equal to 9 and 10. The time is $O(\log n)$ and the space is $O(1)$."
