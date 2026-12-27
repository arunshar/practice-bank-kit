# l038 solution: Unique permutations of an array with duplicates

The source names only LeetCode 47 and says that the interview variant is unknown. This solution covers the public version first. The variants and follow-ups after it are my own guesses.

**Clarifying questions:**

- May the list hold repeated or negative values, and may it be empty?
- Does the output need a fixed order, or is any order fine?
- How long can the list be, and how many copies of one value can it hold?
- Do you want all the orderings in a list, one at a time, or only their number?
- May I return the empty ordering for an empty list?

**Brute force:** Produce all $n!$ orderings of the positions and put each one in a set as a tuple. This takes $O(n \cdot n!)$ time even when all the values are equal and the answer holds one ordering. The set also needs $O(n \cdot U)$ space, where $U$ is the number of distinct orderings.

**Optimal approach:** Fill the result from left to right, and choose a value for each position.

- Count how many copies of each distinct value the input holds.
- At each position, try every distinct value that still has a copy left. Reduce its count, fill the next position, and then restore the count.
- When all $n$ positions are filled, save a copy of the path.

The key insight is to branch on values and to ignore which copy is used. The branches at one position start with different values, so two branches cannot produce the same ordering. Every distinct ordering is still reached, because it can be read from left to right as a list of choices. The search therefore needs no set.

The interview version is short:

```python
from collections import Counter

def permute_unique(numbers):
    remaining = Counter(numbers)
    results, path = [], []

    def extend():
        if len(path) == len(numbers):
            results.append(path[:])
            return
        for value in remaining:
            if remaining[value] == 0:
                continue
            remaining[value] -= 1
            path.append(value)
            extend()
            path.pop()
            remaining[value] += 1

    extend()
    return results
```

The file `solution.py` runs the same search with an explicit stack. The recursion depth equals $n$, and Python's default limit is 1000. A list of 5000 equal values has only one ordering, so it is a fair input that would break the recursive version.

**Another common form:** Sort the list, keep a `used` flag for each position, and skip position `i` when `numbers[i] == numbers[i - 1]` and `used[i - 1]` is false. This rule forces equal copies to be used from left to right, so each ordering is built once. It scans all $n$ positions at every step, while the count version scans only the distinct values.

**Why it is optimal:** The number of distinct orderings is

$$U = \frac{n!}{\prod_i c_i!}$$

where $c_i$ is the number of copies of value $i$. A function that returns $U$ separate lists of $n$ numbers must write $n \cdot U$ numbers, so $\Omega(n \cdot U)$ time is a lower bound for this output format.

The search has no dead ends, because the leftover elements can complete any partial path. Each partial path of a given length is the start of at least one result, so there are at most $U$ of them per length and at most $1 + n \cdot U$ in total. With $d$ distinct values, the scan costs $O(d)$ at each partial path, so the total time is $O(d \cdot n \cdot U)$. This simple bound is a factor of $d$ above the lower bound.

The iterator in Variant 1 closes that gap. It spends $O(n)$ on each ordering, so listing everything takes $O(n \cdot U)$ time after an $O(n \log n)$ sort.

**Complexity:**

| Function | Time | Extra space without the output |
|---|---|---|
| `unique_permutations` | $O(d \cdot n \cdot U)$, and also $O(n \cdot n!)$ | $O(n)$ |
| `unique_arrangements`, length $m$, $R$ results | $O(n + d \log d + d \cdot (m + 1) \cdot R)$ | $O(n)$ |
| `iter_unique_permutations` | $O(n \log n)$ to start, then $O(n)$ per ordering | $O(n)$ |
| `next_permutation` | $O(n)$ | $O(n)$ for the copy, $O(1)$ if done in place |
| `count_unique_permutations` | $O(n)$ multiplications and divisions of large integers | $O(d)$ |
| `kth_unique_permutation` | $O(n \cdot d)$ steps on large integers, plus the count | $O(n)$ |

The $O(n \cdot n!)$ bound comes from the worst case with all values different. The number of partial paths is then $\sum_{k=0}^{n} n!/(n-k)! \le e \cdot n!$, and each one scans at most $n$ values. Repeated values can only merge partial paths, so they cannot raise this number. The full output needs $O(n \cdot U)$ space.

**Variants:**

- **The real variant:** The source does not describe it. Ask about the output order, the output format and the size limits before you write code.
- **Sorted order, one at a time:** Sort the list and yield it. Then move to the next ordering in place until there is none, and yield a copy each time. Equal values need no special case, because the step always goes to a strictly larger ordering. The count search also gives sorted order when it scans the values in sorted order.
- **Shorter orderings:** Run the same search and save the path when it reaches `length`. The skipping argument does not change, because it is about one position at a time.

**Follow-ups:**

1. **Only the number:** Use the formula for $U$. There are $n!$ orderings of labeled copies, and each distinct ordering is counted once for every way to shuffle equal copies among themselves. No search is needed.
2. **The next ordering:** Scan from the right for the first position whose value is smaller than its right neighbor. Call it the pivot. If there is none, the list is the last ordering. Otherwise swap the pivot with the rightmost value that is strictly larger than it, and reverse everything after the pivot. The suffix was in non-increasing order, so the reverse makes it as small as it can be. The comparisons must treat equal values as not larger, or the step can go back to an earlier ordering. For example, swapping equal values in `[1,2,1]` gives `[1,1,2]`.
3. **The ordering at place `k`:** Build the answer from left to right. If `left` elements remain and they have `total` orderings, then exactly `total * count / left` of them start with a given value. This is an integer because it counts orderings. Go through the values in sorted order and subtract whole blocks from `k - 1` until the answer lies inside one block.
4. **Why a set is weak:** The work depends on $n!$ and not on the size of the answer. For ten equal values it builds 3,628,800 orderings and keeps one. The count search follows a single path of ten steps.
5. **Thousands of nearly equal elements:** The recursive version hits Python's recursion limit, because its depth is $n$. Use an explicit stack or the next-ordering step. The output is the other concern. With one different value there are $n$ orderings of length $n$, so 5000 elements already give 25 million numbers, and an iterator is the better interface.

**Pitfalls:**

- Saving `path` without a copy makes every result point to the same list, which ends up empty.
- Forgetting to restore the count, or restoring it on only some return paths, loses results.
- In the `used` form, the list must be sorted first. Otherwise equal values are not neighbors and duplicates appear.
- In the next-ordering step, using `>` where `>=` is needed treats equal neighbors as a rise. The swap search then runs off the list, as with `[1,1]`, or the step goes back to an earlier ordering, as with `[2,1,1]`.
- The empty list has one ordering. Returning `[]` instead of `[[]]` breaks the formula, because $0! = 1$.
- A generator function checks its input only when the first item is requested. The solution checks at the call and returns an inner generator.

**How to say it in the interview:**

1. "I want every distinct ordering, so I will first ask about duplicates, output order and size limits."
2. "The simple way builds all $n!$ orderings and removes repeats with a set. It wastes work when many values are equal."
3. "I will count each value and choose a value for each position. Two branches at the same position start with different values, so I never build a duplicate."
4. "I will write the search now. I reduce the count, go deeper, and restore the count and the path."
5. "Let me trace `[1,1,2]`. The first position tries 1 and then 2. The 1 branch gives two orderings and the 2 branch gives one, which matches $3!/2! = 3$."
6. "The output alone has $n \cdot U$ numbers. If you want to save memory, I can produce the orderings one at a time in sorted order."
