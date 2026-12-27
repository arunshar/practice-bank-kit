# s102: Solution

Only the title was available in the source, so this answer covers the standard form that question.md states.

**Clarifying questions:**

- Does an empty subarray count? This entry says no.
- Do we count elements or different values? The base problem counts elements. Counting different values is a harder problem (variant 5).
- Can values be negative or zero? Yes. Zero is even, and -3 is odd.
- Do equal subarrays at different positions count separately? Yes.
- How long is the list? A length near 200,000 rules out a quadratic method.

**Brute force:** Fix each start, extend the end one step at a time, and keep the number of odd elements minus the number of even elements. Count each time the difference is 0. This takes $O(n^2)$ time and $O(1)$ extra space.

**Optimal approach:** Replace each odd number with $+1$ and each even number with $-1$. A subarray is balanced exactly when its replaced values sum to 0.

Let $P_j$ be the sum of the first $j$ replaced values, with $P_0 = 0$. The subarray from index $i$ to index $j-1$ has sum $P_j - P_i$. It is balanced exactly when $P_i = P_j$. The task is now to count pairs of equal prefix sums.

Scan from left to right and store how often each prefix sum has occurred. At each new element, add the stored count of the current prefix sum to the answer, and then record the current one. The prefix sum stays between $-n$ and $n$, so a list of $2n+1$ counters replaces the hash map.

Here is the scan for `[2,4,1,3,6]`:

| Element | none | 2 | 4 | 1 | 3 | 6 |
|---|---|---|---|---|---|---|
| Prefix sum | 0 | -1 | -2 | -1 | 0 | -1 |
| Added to the answer | | 0 | 0 | 1 | 1 | 2 |

The total is 4.

**Why it is optimal:** Any correct algorithm must read every element when $n \ge 2$. Suppose that every element it reads is even and that it skips one element. If the skipped element is even, the answer is 0. If it is odd, it forms a balanced pair with a neighbor, so the answer is at least 1. The algorithm cannot tell these cases apart, so $\Omega(n)$ time is needed and the scan matches it. This argument covers time only. I do not claim that $O(n)$ space is the least possible.

**Complexity:** The base solution takes $O(n)$ time in the worst case and $O(n)$ extra space.

**Variants:**

1. **Longest:** Store the first position of each prefix sum. The gap between the current position and that first position is the longest balanced run that ends here. This takes expected $O(n)$ time.
2. **List them:** Store every position of each prefix sum. This takes expected $O(n + m)$ time for $m$ pairs.
3. **Fixed difference:** A subarray has difference $d$ exactly when $P_i = P_j - d$, so look up $P_j - d$. This takes expected $O(n)$ time.
4. **More odd than even:** We need the number of earlier prefix sums that are strictly below $P_j$. The prefix sum moves by exactly 1 per step, so only one group of prefixes enters or leaves that number. This gives $O(n)$ time without a sorted structure.
5. **Distinct values:** A repeated value inside the subarray adds nothing, so the contribution of an element depends on the start. The prefix trick no longer applies directly. The code extends each start with a set, in expected $O(n^2)$ time and $O(n)$ space. For the longest such subarray, a segment tree gives $O(n \log n)$. It works because the differences for neighboring starts differ by at most 1, so a range whose minimum is at most 0 and whose maximum is at least 0 must contain a 0.

**Follow-ups:**

1. **Does a growing and shrinking window work?** No. A new element can move the difference up or down, so an unbalanced window can become balanced by growing or by shrinking. In `[2,4,1,3]` the window `[2,4]` is unbalanced. Shrinking it would lose the whole list, which is balanced. The window method needs a quantity that moves in one direction as the window grows.
2. **What about a stream?** `BalancedCounter` keeps the current prefix sum, the counts and the total. Each `add` takes expected $O(1)$ time. The memory grows with the number of different prefix sums, which is at most $n+1$ after $n$ values.
3. **What about several machines?** Each machine sends its final prefix sum and a histogram of its local prefix sums. The coordinator shifts each histogram by the sum of all earlier chunks and adds them together. A prefix sum that occurs $h$ times gives $h(h-1)/2$ balanced subarrays. The order of the prefixes does not matter for the count, so no machine sends its elements.
4. **How large can the answer be?** A balanced subarray has even length, and a list of length $n$ has $\lfloor n^2/4 \rfloor$ subarrays of even length. An alternating list reaches this bound. For $n = 100{,}000$ the count is 2,500,000,000, which overflows a signed 32-bit integer, so use a 64-bit total. In C++ and Java, `-3 % 2` is `-1`, so test `x % 2 != 0` and never `x % 2 == 1`.
5. **What about three kinds?** One number per prefix is no longer enough. Store the pair $(a - b, b - c)$, where $a$, $b$ and $c$ are the counts of the three kinds. Two prefixes with the same pair enclose a subarray with equal counts. The scan stays the same, with a hash map keyed by the pair.

**Pitfalls:**

- Forgetting to record the empty prefix loses every balanced subarray that starts at index 0.
- Recording the current prefix before the lookup counts the empty subarray once per element.
- Indexing a list by a negative prefix sum without the offset $n$ reads from the end of the list in Python and gives no error.
- Counting different values when the question means elements changes the answer. `[2,2,3]` gives 1 for elements and 2 for different values.

**How to say it in the interview:**

1. "I will first confirm that empty subarrays do not count, that we count elements, and that zero is even."
2. "The direct method tries every start and end with a running difference, and it takes quadratic time."
3. "If I score odd as +1 and even as -1, then a balanced subarray is a subarray with sum 0."
4. "A sum of 0 means that the prefix sums at both ends are equal, so I count earlier equal prefix sums as I scan."
5. "I start with one empty prefix at 0, look up first, and record second. The time and the space are both linear."
6. "I will trace `[2,4,1,3,6]`, which gives 4, and then check an empty list, a list with one parity, and negative odd numbers."
