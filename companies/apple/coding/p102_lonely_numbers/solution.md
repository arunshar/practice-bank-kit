# p102: Values that appear once and have no adjacent value

**Clarifying questions:**

- Does adjacent refer to values or to positions? It refers to values that differ by 1.
- Can the input be empty, and can it hold negative numbers? Both are allowed.
- Must the result be in ascending order? Yes.
- Does a repeated neighbor still disqualify a value? Yes, one copy is enough.
- May I use a hash map and the built-in sort? Some reported Apple array rounds ban them, so ask early.

**Brute force:** For each item, scan the whole list. Reject the item if another item equals it or differs from it by 1. Then sort the survivors. This takes $O(n^2)$ time, which is about $10^{10}$ comparisons at $n = 10^5$.

**Optimal approach:** Count how often each value occurs, using a hash map. A value $n$ qualifies when its count is 1 and the map holds neither $n-1$ nor $n+1$. Each test is three lookups. Then sort only the $m$ values that qualified. The key insight is that the two rules ask only whether particular values exist and how often. They do not ask where those values sit, so the list never needs to be in order for the test.

**Why it is optimal:** Every item must be read, because an unread item could equal or neighbor a value in the answer. So $\Omega(n)$ time is needed. The output must also be ordered. If all values are at least 2 apart, the answer is the whole input in sorted order. A method that orders items only by comparing them therefore needs $\Omega(n \log n)$ time in the worst case. The bound does not cover radix sort, which uses the digits of bounded integers. With radix sort and expected constant time lookups, the total is linear in $n$ for this value range.

**Complexity:** The expected time is $O(n + m \log m)$, where $m \le n$ is the size of the answer. The extra space is $O(n)$. The time is expected because hash lookups are constant on average only.

**Variants:**

- **A, tool ban:** Sort a copy of the list. A value qualifies when both list neighbors differ from it by more than 1. A copy differs by 0 and an adjacent value differs by 1, so one test covers both rules. This takes $O(n \log n)$ time. If the built-in sort is also banned, write merge sort first.
- **B, wider gap:** After sorting, the closest other values are the two list neighbors. Require both gaps to be larger than $k$. An equal copy has gap 0, so the strict test rejects it even when $k = 0$. The time stays $O(n \log n)$ for any $k$.
- **C, live data:** Keep the counts and the current set of qualifying values. Adding $x$ can change the status of $x-1$, $x$ and $x+1$ only, so recheck those three. Each `add` is expected $O(1)$, and `lonely()` costs $O(m \log m)$ for the sort.

**Follow-ups:**

1. **No hash containers:** I sort a copy and compare each item with its left and right neighbor. It costs $O(n \log n)$ time, plus the space of the copy. An in-place sort lowers the extra space if I may change the input.
2. **Gap of $k$:** A hash map would need up to $2k$ lookups per value, which gives $O(nk)$. The sorted scan needs two comparisons per item for every $k$, so I use it.
3. **Streaming:** I keep a count per distinct value and a set of current answers. Each arrival rechecks three values. If answers are read very often, a balanced search tree keeps them ordered at $O(\log m)$ per change. Python's standard library has no such tree.
4. **More than one machine:** I partition by value range, so that each machine owns one interval. Each machine also receives the values just outside its two edges. It tests only the values it owns, and the results are concatenated in interval order. Skewed data needs range boundaries chosen from a sample. Hash partitioning is weaker here, because $n$ and $n+1$ usually land on different machines.
5. **No general sort:** Radix sort works for these bounded integers. A bit array over the whole range also works, but the range holds about $2 \cdot 10^9$ values. That is wasteful for $10^5$ inputs.

**Pitfalls:**

- A set alone loses the counts, so duplicates such as [4, 4] slip through.
- Removing duplicates before the neighbor test gives the wrong answer for the same reason.
- A sorted scan must handle the first and last item, which have one neighbor each.
- Sorting the whole input first is correct, but it does more work than the hash method needs.
- The answer is about values, so comparing neighbors in the unsorted list is wrong.

**How to say it in the interview:**

1. "I will restate the rules: the value occurs once, and neither value next to it occurs at all."
2. "The simple way compares every pair, which is quadratic and too slow at 100,000 items."
3. "Both rules are questions about existence and counts, so I count values in a hash map."
4. "I keep the keys with count 1 and no neighbor key, then I sort only those."
5. "That is expected linear time plus the sort of the answer, with linear space. I will test duplicates, negatives and the empty list."
6. "If you ban hashing, I sort a copy and check both neighbors in one pass."
