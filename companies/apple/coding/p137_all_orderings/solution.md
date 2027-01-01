# p137: Solution

The task, the first three examples and the limits come from the source. The variants and the follow-ups are mine, and most of their answers are reused from the linkedin bank (l038).

**Clarifying questions:**

- Are all values really different? The source says yes.
- Does the output need a fixed order? The source accepts any order.
- How long can the list be? The source allows 6 elements, and the answer grows very fast.
- Can the list be empty? The source says no, and I return one empty ordering.
- Do you want all orderings in a list, or one at a time?

**Brute force:** Write every list of length $n$ whose entries come from `nums`, and keep only those without a repeat. There are $n^n$ such lists, and checking one takes $O(n)$ time, so the total is $O(n \cdot n^n)$. For $n = 6$, that is 46,656 lists for 720 answers.

**Optimal approach:** Fill the positions from left to right with a recursive search.

- Keep the current partial ordering in `path`, and a mark for each element that is already in it.
- At each position, try every element without a mark. Mark it, append it, and fill the next position.
- When the call returns, remove the element and its mark. This undo step is called backtracking.
- When `path` holds all $n$ elements, save a copy of it.

The key insight is that the search never enters a dead end. The unused elements can complete any partial ordering, so no work is thrown away.

For `[1,2,3]`, the first choice 1 leaves 2 and 3, which gives `[1,2,3]` and `[1,3,2]`. The choices 2 and 3 give two orderings each, so there are 6 in total. The code tries elements in input order. On a sorted input, the results therefore come out in lexicographic order.

**Another common form:** Keep all elements in one list and swap them. The positions before `first` are fixed, and each later element is swapped into position `first` in turn. This version needs no marks. I checked it against `permute` on the source examples and on lists of up to 7 elements.

```python
def permute_by_swaps(nums):
    items, results = list(nums), []

    def extend(first):
        if first == len(items):
            results.append(items[:])
            return
        for i in range(first, len(items)):
            items[first], items[i] = items[i], items[first]
            extend(first + 1)
            items[first], items[i] = items[i], items[first]

    extend(0)
    return results
```

In daily work, `itertools.permutations` does this job. In the interview, offer it in one sentence and then write the search.

**Why it is optimal:** There are $n!$ orderings, and the function returns $n!$ separate lists of $n$ numbers. Writing them takes $\Omega(n \cdot n!)$ time in this output format. The search has $n!/(n-k)!$ partial orderings of length $k$. Their sum over all $k$ is at most $e \cdot n!$, where $e \approx 2.718$, and each one scans $n$ elements. So the time is $O(n \cdot n!)$, which matches the bound for $n \ge 1$.

**Complexity:** In this table, $n$ is the length of the list, $d$ is the number of distinct values, and $U$ is the number of distinct orderings.

| Function | Time | Extra memory without the output |
|---|---|---|
| `permute` | $O(n \cdot n!)$ | $O(n)$ |
| `unique_permutations` | $O(d \cdot n \cdot U)$, and also $O(n \cdot n!)$ | $O(n)$ |
| `unique_arrangements`, length $m$, $R$ results | $O(n + d \log d + d \cdot (m + 1) \cdot R)$ | $O(n)$ |
| `iter_unique_permutations` | $O(n \log n)$ to start, then $O(n)$ per ordering | $O(n)$ |
| `next_permutation` | $O(n)$ | $O(n)$ for the copy |
| `count_unique_permutations` | $O(n)$ multiplications and divisions of large integers | $O(d)$ |
| `kth_unique_permutation` | $O(n \cdot d)$ steps on large integers, plus the count | $O(n)$ |

The bounds are for $n \ge 1$. The output of `permute` itself holds $n \cdot n!$ numbers.

**Variants:**

- **Repeated values:** The marks are per position, so the base search would return equal orderings more than once. Count the copies of each value and choose a value for each position. Two branches at one position then start with different values, so they cannot give the same ordering. With $c_i$ copies of value $i$, the number of results is $U = n! / \prod_i c_i!$. The code uses an explicit stack here. A list of 5000 equal values has only one ordering, but nested calls for it would pass Python's default limit. `permute` does use one nested call per element, so it raises `RecursionError` at about 1000 elements.
- **Sorted order, one at a time:** Sort the list and give it out. Then move to the next ordering in place until there is none, and give out a copy each time.
- **Shorter orderings:** Run the same search and save the path when it reaches `length`.

**Follow-ups:**

1. **Only the number:** Use the formula for $U$ above. For distinct values it is $n!$. No search is needed.
2. **The next ordering:** Scan from the right for the first value that is smaller than its right neighbor. Call it the pivot. If there is none, the list is the last ordering. Otherwise swap the pivot with the rightmost value that is strictly larger than it, and reverse everything after the pivot position. For `[1,3,2]`, the pivot is 1. The swap with 2 gives `[2,3,1]`, and the reversal gives `[2,1,3]`.
3. **The ordering at place `k`:** Build the answer from left to right. With $r$ distinct elements left, exactly $(r-1)!$ orderings start with each of them. Go through the values in sorted order and subtract whole blocks from `k - 1` until the answer lies inside one block. For `[1,2,3]` and `k = 4`, the value `k - 1` is 3. The block for 1 has 2 orderings, so 1 is left and the first value is 2. With repeats, a value with $c$ copies owns a share of $c/r$ of the remaining orderings.
4. **Why the limit is small:** The number of orderings is 720 for 6 elements and 3,628,800 for 10. For 15 it is about $1.3 \cdot 10^{12}$, which is far too many to hold in memory. For larger inputs I would give out orderings one at a time, or ask what the caller does with them. Often only the count, one random ordering or the best ordering is needed.
5. **Fewer helper lists:** The code keeps `path` and the list of marks. The swap form above needs only one working list. It still takes $O(n)$ memory for that list and the nested calls.

**Pitfalls:**

- Saving `path` without a copy makes every result point to the same list, which ends up empty.
- Forgetting to remove the mark after the nested call loses most of the results.
- Testing `if value in path` instead of a mark works for distinct values, but each test costs $O(n)$.
- The empty list has one ordering, because $0! = 1$. Returning `[]` is a different answer from `[[]]`.
- In the next-ordering step, a strict comparison in the wrong place breaks lists with equal values. The pivot must be strictly smaller than its neighbor, and the swapped value must be strictly larger than the pivot.

**How to say it in the interview:**

1. "All values are different, and any output order is fine. I want to confirm both."
2. "There are $n!$ answers of length $n$, so the output alone costs $n \cdot n!$. That explains the small limit."
3. "I fill one position at a time. I try each unused element, go deeper, and then undo the choice."
4. "I save a copy of the path when it is full, because the path keeps changing."
5. "I will trace `[1,2,3]`. Each first choice gives two orderings, so the total is six."
6. "If values could repeat, I would choose by value with a counter. If memory matters, I would produce the orderings one at a time."
