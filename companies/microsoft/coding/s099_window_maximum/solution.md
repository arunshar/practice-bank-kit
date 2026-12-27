# s099: Maximum of every window of size k, solution

Only the title was available in the Microsoft source, so this file answers the standard problem. It reuses the answer to b009 in the ByteDance bank.

**Clarifying questions:**

- What should I return for an empty array? I return an empty list.
- Can `k` be zero, negative or larger than the array? I raise `ValueError` in those cases, and the exact rule is in the Assumptions of `question.md`.
- Can values repeat or be negative? I assume that both can happen.
- Do you want the maximum values or their positions? I return values, so ties do not affect the output.
- Is the whole array in memory, or do values arrive as a stream? The main solution reads left to right once, so it adapts to a stream.

**Brute force:** For each of the $n-k+1$ starting positions, scan the $k$ covered elements and keep the largest. The time is $O((n-k+1)\,k)$, which reaches about $n^2/4$ element reads when $k$ is near $n/2$. The extra space is $O(1)$ with an index loop. The version in `solution.py` copies each window, so it uses $O(k)$. This version is worth writing first in an interview, because it is short and it later serves as a test oracle.

**Optimal approach:** Suppose two elements sit at positions $i < j$ and `nums[i] <= nums[j]`. Every later window that still contains $i$ also contains $j$, because $i$ leaves first. Element $i$ can therefore be thrown away as soon as $j$ arrives. This is the key insight.

The elements that survive are the candidates. I keep their indices in a deque, with the oldest at the front. After the step for index $i$, this invariant holds:

- The deque holds exactly the indices in the window $[i-k+1, i]$ whose value is larger than every later value up to $i$.
- The indices increase from front to back, and their values strictly decrease.

The front is therefore the index of the window maximum. Each step does four things:

1. Pop indices from the back while their value is at most the new value.
2. Append the new index at the back.
3. Remove the front index if it is at most $i-k$, because it has left the window. At most one index can expire per step, so an `if` is enough.
4. If $i \ge k-1$, the first full window has been reached, so append the value at the front index to the result.

This is a trace of example 1 with `k = 3`. The deque column shows values so that it is easy to read, but the code stores indices.

| `i` | New value | Deque values after the step | Output |
|---|---|---|---|
| 0 | 1 | 1 | none |
| 1 | 3 | 3 | none |
| 2 | -1 | 3, -1 | 3 |
| 3 | -3 | 3, -1, -3 | 3 |
| 4 | 5 | 5 | 5 |
| 5 | 3 | 5, 3 | 5 |
| 6 | 6 | 6 | 6 |
| 7 | 7 | 7 | 7 |

**Why it is optimal:** Let $1 \le k \le n$. Every element lies in at least one window. Take the array of $n$ zeros and suppose an algorithm finishes without reading some element. Changing that element to 1 changes the correct output, but the algorithm would still give its old answer. A correct algorithm must therefore read all $n$ elements of this array, so the time is $\Omega(n)$. The deque solution matches this bound. Each index is appended once and removed at most once, so all the `while` loops together remove at most $n$ indices.

**Complexity:** The time is $O(n)$, and each step costs amortized $O(1)$. A single step can cost $O(k)$ when a large value clears the deque. The extra space is $O(k)$ besides the output, because the deque holds indices from one window. A strictly decreasing array fills it to $k$ indices.

**Variants:** The source reports none, so these three are practice additions.

- **Minimum:** Flip the comparison and pop while the back value is at least the new value. The code negates the input and output and calls the maximum version, which is safe for Python integers. The negated copy uses $O(n)$ extra space. In C++ or Java, flip the comparison, because negating the smallest signed integer overflows.
- **Streaming:** `SlidingWindowMax` stores `(position, value)` pairs, because the old array is not available. Each `push` costs amortized $O(1)$ time and the object stores at most $k$ pairs. It drops the expired pair before it adds the new one, so the limit also holds during a call. This storage has the right order for a stream. If the last $k$ values are strictly decreasing and tiny values follow, the next $k-1$ answers are exactly the last $k-1$ of those values. The state must therefore be able to tell all such sequences apart.
- **Plain arrays only:** `max_sliding_window_arrays` cuts the array into blocks of length $k$. It stores the running maximum from each block's start (`prefix`) and to each block's end (`suffix`). A window of length $k$ crosses at most one block boundary, so its maximum is `max(suffix[i], prefix[i + k - 1])`. When the window is exactly one block, both terms equal the block maximum. The time is $O(n)$ and the extra space is $O(n)$.

**Follow-ups:** The source reports none, so these are likely questions with prepared answers.

1. **Which other structure works?** A max-heap of `(value, index)` works if I delete lazily. I push each new element and pop the top while its index is outside the window. The worst case is $O(n \log n)$ time and $O(n)$ space, because expired elements can stay buried in the heap. An increasing array causes this. The heap is easier to remember, but the deque is faster in the worst case and uses only $O(k)$ space.
2. **What if the window covers the last $T$ seconds?** I store `(timestamp, value)` pairs and keep the same back-popping rule. The front check becomes a `while` loop, because several elements can expire at once. I would agree on the boundary first, for example that an element expires when its timestamp is at most `now - T`. A query that comes with no new element must also run the expiry step, and it returns `None` when the window is empty. Timestamps must arrive in order. Late events need a small reorder buffer or an ordered structure.
3. **How do you split a huge array across machines?** I give each worker a range of window starts $[a, b)$. That worker reads elements $a$ to $b+k-2$, so neighboring workers share $k-1$ elements. Each worker runs the deque solution, and the outputs are joined in order. With $p$ workers, the total reads are $n + (p-1)(k-1)$. This works well when $k$ is much smaller than $n/p$. For a very large $k$, I would use block prefix and suffix maxima, or have each worker send summary maxima.
4. **What about arbitrary ranges?** The deque needs both window ends to move only to the right, so it does not fit. For a fixed array, a sparse table takes $O(n \log n)$ time and space to build and answers each range maximum in $O(1)$, because two overlapping power-of-two ranges cover the query. If values change, a segment tree gives $O(\log n)$ per update and per query.
5. **What about a matrix with an $r \times c$ window?** I run the one-dimensional solution with size $c$ along each row, and then with size $r$ down each column of that result. The maximum of a rectangle is the maximum of its row maxima, so this is correct. The time is $O(RC)$ for an $R \times C$ matrix, and it does not depend on the window size.

**Pitfalls:**

- Storing only values in the deque makes it hard to know when the front has expired. Store indices.
- The expiry test is `front <= i - k`. Writing `<` keeps a maximum for one step too long, and `[9, 1, 2, 3]` with `k = 3` shows the bug.
- The first output comes at `i = k - 1`. Starting at `i = k` loses the first window.
- Popping on `<=` or on `<` both give correct values. The `<=` version keeps the deque shorter when values repeat. Popping from the wrong end breaks the invariant.
- Calling `list.pop(0)` on a Python list costs linear time in the list's length. Use `collections.deque`.
- A nested loop does not by itself mean quadratic time. Be ready to give the amortized argument.
- Useful hand tests are repeated values, negative values, `k = 1` and `k = len(nums)`.

**How to say it in the interview:** The source gives no round details for this title. Reported Microsoft onsite rounds spend 15 to 20 minutes on behavioral questions before the code, so keep the talk short.

1. "I will confirm the edge cases first: an empty array gives an empty list, and an invalid `k` raises an error."
2. "The direct solution scans each window and costs $O(nk)$. It repeats work, because neighboring windows share $k-1$ elements."
3. "If a newer element is at least as large as an older one, the older one can never be the maximum again, so I can drop it."
4. "I keep the remaining indices in a deque with decreasing values. The front is the maximum of the current window."
5. "For each element, I pop smaller or equal values from the back, append the index, drop the front if it expired, and record the front once the window is full." Write the code while saying this.
6. "Each index enters once and leaves at most once, so the time is $O(n)$ and the space is $O(k)$. I will trace the example by hand, and then check repeated values, `k = 1` and `k = n`."
