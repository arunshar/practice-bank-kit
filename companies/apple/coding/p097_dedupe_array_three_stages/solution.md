# p097: solution

**Clarifying questions:**

- May I return a new array, or must I change the input? I assume a new array is fine.
- How should I report the length? A new array carries it. An in-place form returns a prefix length $k$.
- Are the values bounded, and can they be negative? I assume they are unbounded and signed.
- How large is $n$? A small $n$ makes the two-loop answer acceptable.
- In stage 3, does the output buffer count as an extra structure? I assume it does not.

**Brute force:** For each element, scan the values kept so far and keep the element only when it is new. This uses $O(nk)$ time for $k$ distinct values, which is $O(n^2)$ at worst. It needs no helper structure and it keeps the order.

**Optimal approach:**

- **Stage 1:** Put the values in a hash set. This takes $O(n)$ average time.
- **Stage 2:** Walk the input once and keep a value when the set has not seen it. In Python, `list(dict.fromkeys(nums))` does exactly this.
- **Stage 3:** Sort the working copy with a heap sort that you write yourself. Equal values then sit next to each other. A read index and a write index keep the first value of each run.

The key insight in stage 3 is that sorting replaces the memory of the hash set. You only need to compare each value with the last one you kept. A heap sort fits because it works inside the array, needs no recursion and takes $O(n \log n)$ time in the worst case.

**Why it is optimal:**

- **Stages 1 and 2:** Any correct method must read every element, because an unread element could hold a new value. So $O(n)$ is the best possible time, and the hash method reaches it on average.
- **Stage 3, time:** The output has length $n$ exactly when all values are distinct. So deduplication also answers the element distinctness problem. That problem needs $\Omega(n \log n)$ comparisons in the comparison and algebraic decision tree models (a standard result, due to Ben-Or in the algebraic case). Heap sort matches it.
- **Scope of that bound:** It does not cover methods that use values as array indices or hash them.

**The source's claim about order:** The source says that you cannot beat $O(n^2)$ if you must keep the original order without extra memory. It gives no proof, and I do not accept it as a general statement.

- `dedupe_in_order_without_helpers_large` keeps the order in $O(n \log n)$ time with no new container. It stores `value * n + position` in each slot. It sorts by that number, drops the repeats, and sorts the survivors by position.
- The price is about $\log_2 n$ extra bits in each slot. Python integers allow this. A Java `int[]` does not, so Java would need a `long[]`, which is new memory. An interviewer may call the extra bits memory, so say so openly.
- There is a related result, which I recall and did not check here. When the input is read-only, comparison methods for element distinctness have a trade-off close to $T \cdot S = \Omega(n^2)$ between time and space (Yao). Our stage 3 method changes a working copy, so that result does not apply to it.
- I make no claim either way about a method that keeps the order and may only move the original fixed-width values.

**Complexity:**

| Function | Time | Extra space beyond the input copy and output |
|---|---|---|
| `dedupe` | $O(n)$ average | $O(k)$ |
| `dedupe_in_order` | $O(n)$ average | $O(k)$ |
| `dedupe_without_helpers`, `dedupe_in_place` | $O(n \log n)$ | $O(1)$ |
| `dedupe_in_order_without_helpers` | $O(nk)$ | $O(1)$ |
| `dedupe_in_order_without_helpers_large` | $O(n \log n)$ | $O(1)$ variables, plus wider integers |
| `dedupe_bounded` with limit $K$ | $O(n + K)$ | $O(K)$ |

Python note: `list(nums)` can reserve room for all $n$ entries, and `del work[k:]` shortens it afterward. In CPython the rewritten integers are separate objects, which is one more reason to state the memory cost.

**Variants:**

- **Return a length:** `dedupe_in_place` sorts the input itself and returns $k$. It destroys the original order, so say that before you do it.
- **Small value range:** `dedupe_bounded` uses a flag array. It rejects negative values, because a negative index in Python reads from the end of the list. A strict reading of stage 3 bans the flag array, so ask first.
- **Java for stage 2:** A `LinkedHashSet` keeps insertion order. A plain `HashSet` does not promise any order.

**Follow-ups:**

- **Write the sort yourself:** I write heap sort. I build a max-heap from index $n/2 - 1$ down to 0. Then I swap the root to the end and sift down on the shorter prefix.
- **Bubble sort and quicksort are banned:** Heap sort is neither of them. Merge sort is a poor choice here because its usual form needs a second array.
- **Keep the order in stage 3:** I give the two-loop answer first. If $n$ is large and wider integers are allowed, I offer the packed key method and name its memory cost.
- **Small value range:** I use a flag array of size $K + 1$ after the interviewer agrees that it is allowed. With negative values, I shift by the minimum.
- **Data that does not fit in memory (mine):** I would split the values by hash into files and deduplicate each file. An external merge sort also works.

**Pitfalls:**

- Arguing that a hash set is faster after the interviewer has banned it.
- Calling `sorted` or `list.sort` in stage 3.
- Writing `value in work[:kept]`, which builds a helper list in Python.
- Forgetting the right child bound `child + 1 < end` in the sift step.
- Promising the original order from the sort-based answer.
- Using a flag array without checking for negative values.

**How to say it in the interview:**

1. "With no limits, I use a hash set, which is $O(n)$ on average. To keep the order, I append a value the first time I see it."
2. "You ruled out extra structures, so I will not use one. Here is a two-loop version first. It is $O(n^2)$ and it keeps the order."
3. "To go faster, I sort in place so that equal values become neighbors. I will write heap sort, because it needs no second array and no recursion."
4. "Now I compact with a read index and a write index."
5. "This is $O(n \log n)$ time and $O(1)$ extra space. The output comes out sorted, so tell me if you need the original order."
