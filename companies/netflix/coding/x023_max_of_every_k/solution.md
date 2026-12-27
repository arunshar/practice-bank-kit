# x023: Maximum of every k neighbors, solution

The report names the sliding window as the expected technique. It gives no example, so the trace below uses example 1 of this bank.

**Clarifying questions:**

- The report calls the problem "very similar" to a known one, so can we confirm the output on one small example? I assume one maximum per block, from left to right.
- Do you want the maximum values or their positions? I return values, so ties do not affect the base output.
- What should I return for an empty list? I return an empty list.
- Can `k` be zero, negative or larger than the list? I raise `ValueError`, and the exact rule is in the Assumptions of `question.md`.
- Can values repeat or be negative? I assume that both can happen.
- Is the whole list in memory, or do values arrive as a stream? The main solution reads left to right once, so it adapts to a stream.

**Brute force:** For each of the $n-k+1$ starting positions, scan the $k$ covered elements and keep the largest. The time is $O((n-k+1)\,k)$, which reaches about $n^2/4$ element reads when $k$ is near $n/2$. The extra space is $O(1)$ with an index loop. The version in `solution.py` copies each block, so it uses $O(k)$. It is short, and it later serves as a test oracle.

**Optimal approach:** Suppose two elements sit at positions $i < j$ and `nums[i] <= nums[j]`. Every later window that still contains $i$ also contains $j$, because $i$ leaves first. Element $i$ can therefore be thrown away as soon as $j$ arrives. This is the key insight.

The elements that survive are the candidates. I keep their indices in a deque, with the oldest at the front. After the step for index $i$, this invariant holds:

- The deque holds exactly the indices in the window $[i-k+1, i]$ whose value is larger than every later value up to $i$.
- The indices increase from front to back, and their values strictly decrease.

The front is therefore the index of the window maximum. Each step does four things:

1. Pop indices from the back while their value is at most the new value.
2. Append the new index at the back.
3. Remove the front index if it is at most $i-k$, because it has left the window. At most one index can expire per step, so an `if` is enough.
4. If $i \ge k-1$, the first full window has been reached, so append the value at the front index to the result.

This is a trace of example 1 with `k = 3`. The table shows values so that it is easy to read, but the code stores indices.

| `i` | New value | Deque values after the step | Output |
|---|---|---|---|
| 0 | 2 | 2 | none |
| 1 | 6 | 6 | none |
| 2 | -1 | 6, -1 | 6 |
| 3 | 0 | 6, 0 | 6 |
| 4 | 4 | 4 | 4 |
| 5 | 3 | 4, 3 | 4 |
| 6 | 9 | 9 | 9 |
| 7 | 5 | 9, 5 | 9 |

**Why it is optimal:** Let $1 \le k \le n$. Every element lies in at least one window. Suppose an algorithm finishes without reading some element. Raising that element above everything else changes the correct output, but the algorithm would still give its old answer. A correct algorithm must therefore read all $n$ elements, so the time is $\Omega(n)$. The deque solution matches this bound. Each index is appended once and removed at most once, so all the `while` loops together remove at most $n$ indices.

**Complexity:** The time is $O(n)$, and each step costs amortized $O(1)$. A single step can cost $O(k)$ when a large value clears the deque. The extra space is $O(k)$ besides the output, because the deque holds indices from one window. A strictly decreasing list fills it to $k$ indices.

**Variants:** The source reports none, so these four are practice additions.

- **Minimum:** Flip the comparison and pop while the back value is at least the new value. The code negates the input and output and calls the maximum version, which is safe for Python integers. The negated copy uses $O(n)$ extra space. In C++ or Java, flip the comparison, because negating the smallest signed integer overflows.
- **Positions:** Append the front index to the result, and pop only on a strictly smaller value. An older equal value then stays in front, so the front is the smallest index of the maximum. With `<=` the code would report the largest index. The time stays $O(n)$ and the extra space stays $O(k)$.
- **Stream:** `LastKMax` stores `(position, value)` pairs, because the old list is not available. Each `push` costs amortized $O(1)$ time. The code expires the front before it appends, so it holds at most $k$ pairs at every moment. Less storage does not work in general. If the last $k$ values are strictly decreasing and smaller values follow, the next $k-1$ answers are exactly the last $k-1$ of those values, so the object must remember them.
- **Lists only:** `max_of_every_k_lists_only` cuts the list into chunks of length $k$. It stores the running maximum from each chunk's start (`prefix`) and to each chunk's end (`suffix`). A window of length $k$ crosses at most one chunk boundary, so its maximum is `max(suffix[i], prefix[i + k - 1])`. When the window is exactly one chunk, both terms equal the chunk maximum. The time is $O(n)$ and the extra space is $O(n)$.

**Follow-ups:** The report names none for this part, so these are likely questions with prepared answers.

1. **Would a heap work?** A max-heap of `(value, index)` works if I delete lazily. I push each new element and pop the top while its index is outside the window. The worst case is $O(n \log n)$ time and $O(n)$ space, because expired elements can stay buried in the heap. An increasing list causes this. The heap is easier to remember, but the deque has the better worst case and uses only $O(k)$ space.
2. **What if the block covers the last $T$ seconds?** I store `(timestamp, value)` pairs and keep the same back-popping rule. The front check becomes a `while` loop, because several elements can expire at once. I would agree on the boundary first, for example that an element expires when its timestamp is at most `now - T`. A query that comes with no new element must also run the expiry step, and it returns `None` when the window is empty. Timestamps must arrive in order. Late events need a small reorder buffer or an ordered structure.
3. **How do you split a huge list across machines?** I give each worker a range of window starts $[a, b)$. That worker reads elements $a$ to $b+k-2$, so neighboring workers share $k-1$ elements. Each worker runs the deque solution, and the outputs are joined in order. With $p$ workers, the total reads are $n + (p-1)(k-1)$. This works well when $k$ is much smaller than $n/p$. For a very large $k$, I would use chunk prefix and suffix maxima, or have each worker send summary maxima.
4. **What about arbitrary ranges?** The deque needs both window ends to move only to the right, so it does not fit queries in any order. For a fixed list, a sparse table takes $O(n \log n)$ time and space to build and answers each range maximum in $O(1)$, because two overlapping power-of-two ranges cover the query. If values change, a segment tree gives $O(\log n)$ per update and per query.
5. **What about a matrix with an $r \times c$ block?** I run the one-dimensional solution with size $c$ along each row, and then with size $r$ down each column of that result. The maximum of a rectangle is the maximum of its row maxima, so this is correct. The time is $O(RC)$ for an $R \times C$ matrix, and it does not depend on the block size.

**Pitfalls:**

- Storing only values needs a different rule. It works if you keep equal copies and drop the front when the leaving element equals it. With `<=` popping it fails, because a leaving older copy would remove a newer one. Indices avoid this problem.
- The expiry test is `front <= i - k`. Writing `<` keeps a maximum for one step too long, and `[9, 1, 2, 3]` with `k = 3` shows the bug.
- The first output comes at `i = k - 1`. Starting at `i = k` loses the first window.
- Popping on `<=` or on `<` gives the same values. The choice matters only when the output holds positions.
- Calling `list.pop(0)` on a Python list costs linear time in the list's length. Use `collections.deque`.
- A nested loop does not by itself mean quadratic time. Be ready to give the amortized argument.
- Useful hand tests are repeated values, negative values, `k = 1` and `k = len(nums)`.

**How to say it in the interview:** This was the second of three parts in one coding round, so keep the talk short and leave time for part 3.

1. "I will confirm the output on a small example first. I will also confirm that an empty list gives an empty list and that an invalid `k` raises an error."
2. "The direct solution scans each window and costs $O(nk)$. It repeats work, because neighboring windows share $k-1$ elements."
3. "If a newer element is at least as large as an older one, the older one is never needed again, so I can drop it."
4. "I keep the remaining indices in a deque with decreasing values. The front is the maximum of the current window."
5. "For each element, I pop smaller or equal values from the back, append the index, drop the front if it expired, and record the front once the window is full." Write the code while saying this.
6. "Each index enters once and leaves at most once, so the time is $O(n)$ and the space is $O(k)$. I will run the example, and then repeated values, `k = 1` and `k = n`."
