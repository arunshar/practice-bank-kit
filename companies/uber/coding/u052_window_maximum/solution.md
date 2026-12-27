# u052: Maximum of every window of size k, solution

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

Step 3 must come before step 4. The front is the largest candidate, and it can be an index that has already left the window. Reading it first would report a value that the window no longer covers.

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

**Why it is optimal:** Let $1 \le k \le n$. Every element lies in at least one window. Suppose an algorithm finishes without reading some element. Raising that element above everything else changes the correct output, but the algorithm would still give its old answer. A correct algorithm must therefore read all $n$ elements, so the time is $\Omega(n)$. The deque solution matches this bound. Each index is appended once and removed at most once, so all the `while` loops together remove at most $n$ indices.

**Complexity:** The time is $O(n)$, and each step costs amortized $O(1)$. A single step can cost $O(k)$ when a large value clears the deque. The extra space is $O(k)$ besides the output, because the deque holds indices from one window after each step. A strictly decreasing array fills it to $k$ indices. For one moment inside a step it can hold $k+1$, before the expired index is removed.

**Variants:** The source reports none, so these four are practice additions.

- **Minimum:** Flip the comparison and pop while the back value is at least the new value. The code negates the input and output and calls the maximum version, which is safe for Python integers. The negated copy uses $O(n)$ extra space. In C++ or Java, flip the comparison, because negating the smallest signed integer overflows.
- **Streaming:** `SlidingWindowMax` stores `(position, value)` pairs, because the old array is not available. Each `push` costs amortized $O(1)$ time, and the object stores at most $k$ pairs between calls. A long stream therefore does not increase the memory.
- **Time window:** `TimeWindowMax` stores `(timestamp, value)` pairs and keeps the same rule at the back. The expiry check becomes a `while` loop, because several events can expire at once. `current(now)` runs the same expiry step without adding an event, and it returns `None` when the window is empty. Each event enters once and leaves at most once, so $m$ calls cost $O(m)$ in total. The memory is bounded by the number of events inside one window, and that number has no fixed limit.
- **Plain lists only:** `max_sliding_window_plain` cuts the array into blocks of length $k$. It stores the running maximum from each block's start (`prefix`) and to each block's end (`suffix`). A window of length $k$ crosses at most one block boundary, so its maximum is `max(suffix[i], prefix[i + k - 1])`. When the window is exactly one block, both terms equal the block maximum. The time is $O(n)$ and the extra space is $O(n)$.

**Follow-ups:** The source reports none, so these are likely questions with prepared answers.

1. **Why not use a heap?** A max-heap of `(value, index)` works if I delete lazily. I push each new element and pop the top while its index is outside the window. The worst case is $O(n \log n)$ time and $O(n)$ space, because expired elements can stay buried in the heap. An increasing array causes this. The heap is easier to remember, but the deque is faster in the worst case and uses only $O(k)$ space.
2. **What if events arrive out of order?** `TimeWindowMax` rejects them, because its rule needs newer events to leave later. If lateness is bounded by $L$, I hold events in a min-heap ordered by timestamp. I release an event once the newest timestamp seen is more than $L$ ahead of it. The answers are then delayed by about $L$. If the answers cannot wait, I keep the live events in a balanced tree ordered by timestamp with a subtree maximum. Each operation then costs $O(\log m)$ for $m$ live events.
3. **How do you split a huge array across machines?** I give each worker a range of window starts $[a, b)$. That worker reads elements $a$ to $b+k-2$, so neighbouring workers share $k-1$ elements. Each worker runs the deque solution, and the outputs are joined in order. With $p$ workers, the total reads are $n + (p-1)(k-1)$. This works well when $k$ is much smaller than $n/p$. For a very large $k$, I would use block prefix and suffix maxima, or have each worker send summary maxima.
4. **What about arbitrary ranges?** The deque needs both window ends to move only to the right, so it does not fit. For a fixed array, a sparse table takes $O(n \log n)$ time and space to build and answers each range maximum in $O(1)$, because two overlapping power-of-two ranges cover the query. If values change, a segment tree gives $O(\log n)$ per update and per query.
5. **What about a matrix with an $r \times c$ window?** I run the one-dimensional solution with size $c$ along each row, and then with size $r$ down each column of that result. The maximum of a rectangle is the maximum of its row maxima, so this is correct. The time is $O(RC)$ for an $R \times C$ matrix, and it does not depend on the window size.
6. **Which tests would you write?** I start with the four cases that the source names: `k = 1`, `k = n`, repeated maxima and negative values. I add `[9, 1, 2, 3]` with `k = 3`, because the maximum leaves the window there. I add an increasing and a decreasing array, an empty array and an invalid `k`. I finish with small random arrays compared with the brute force.

**Pitfalls:**

- Storing only values in the deque makes it hard to know when the front has expired. Store indices.
- The expiry test is `front <= i - k`. Writing `<` keeps a maximum for one step too long, and `[9, 1, 2, 3]` with `k = 3` shows the bug.
- The first output comes at `i = k - 1`. Starting at `i = k` loses the first window.
- Popping on `<=` or on `<` both give correct values. The `<=` version keeps the deque shorter when values repeat.
- Calling `list.pop(0)` on a Python list costs linear time in the list's length. Use `collections.deque`.
- A nested loop does not by itself mean quadratic time. Be ready to give the amortized argument.
- This question shared its round with a second hard array problem. A long discussion of alternatives here takes time from that one.

**How to say it in the interview:** The round had 60 minutes for two hard problems, so aim to finish this one in about 25 minutes. Most Uber onsite rounds reportedly do not run code, so trace the code by hand.

1. "I will confirm the edge cases first. An empty array gives an empty list. I would raise an error when `k` is below 1 or larger than the array. Is that what you want?"
2. "The direct solution scans each window and costs $O(nk)$. It repeats work, because neighbouring windows share $k-1$ elements."
3. "If a newer element is at least as large as an older one, the older one can never be needed again, because it leaves the window first. I can drop it."
4. "I keep the remaining indices in a deque with decreasing values. For each element, I pop smaller or equal values from the back, append the index, and drop the front if it has expired. Then I read the front, once the first window is full." Write the code while saying this.
5. "Each index enters once and leaves at most once, so the time is $O(n)$ and the extra space is $O(k)$."
6. "I will trace `[9, 1, 2, 3]` with `k = 3`, and then check repeated values, negative values, `k = 1` and `k = n`." Offer the streaming version only if time remains.
