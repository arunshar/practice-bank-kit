# l008 solution: sum of an array with an unknown number of dimensions

**Clarifying questions:**

- What does an empty dimension list mean? I treat it as one element, read with `get([])`.
- Can a size be 0? I return 0 and make no calls to `get`.
- Is `get` expensive, for example a disk or network read? This decides whether the number of calls or the loop work matters more.
- Does `get` keep the list that I pass? If it does, I must pass a copy on each call.
- Do the sizes come from the object or from a separate list? The traversal is the same in both cases.
- How large can the sum be? This matters in a language with fixed-width integers.

**Brute force:** Every correct solution reads all $N$ elements, so the slow version differs only in overhead. One simple version first builds a list of all index tuples. It starts with one empty tuple and extends each tuple by one axis at a time. It then calls `get` on each tuple. When no size is 0, this takes $O(k^2 N)$ time in the worst case. Each extension copies every tuple, and an axis of size 1 copies all of them without adding any. It needs $O(kN)$ extra memory, because $N$ tuples of length $k$ are stored at once.

**Optimal approach:** The key insight is that a set of indices is a number written in a mixed base, where axis $d$ has the base `dimensions[d]`. Counting from zero to the largest such number visits every element once, for any $k$. An odometer in a car counts in the same way.

1. Check the sizes. Return 0 if any size is 0.
2. Start with all indices at 0 and read that element.
3. Add 1 to the last index. If it reaches its size, set it back to 0 and carry 1 to the axis on its left.
4. Stop when the carry passes the first axis, because every index has then wrapped around.

An axis of size 1 can never hold an index other than 0. The code leaves these axes out of the counting, and this keeps the carry work small.

Example 1 has sizes `[2, 3]`. The indices go through `[0,0]`, `[0,1]`, `[0,2]`, `[1,0]`, `[1,1]`, `[1,2]`, and the values 1 to 6 add up to 21.

**Why it is optimal:** Suppose that an algorithm returns an answer without reading some element. Change only that element by 1. The algorithm sees exactly the same replies, so it returns the same answer, but the true sum has changed. The algorithm is therefore wrong on one of the two arrays. This proves that a correct algorithm needs at least $N$ calls to `get`, and this solution makes exactly $N$.

**Complexity:**

- The solution makes $N$ calls to `get`.
- The traversal takes $O(N + k)$ time, not counting the time inside `get`. The fastest moving axis changes $N$ times. Each further moving axis changes at most half as often as the one before it, because each size is at least 2. The total is below $N + N/2 + N/4 + \dots < 2N$ changes.
- A typical `get` reads all $k$ indices, so the whole run usually costs $O(kN + k)$ time.
- The extra space is $O(k)$ for the index list and the axis list.

**Variants:**

- **Sizes as an argument:** `sum_kd_array` does the work, and `arraySum` calls it with `m.getDims()`. The object's sizes are read once.
- **Recursive style:** `sum_kd_array_alternative` uses a depth-first search. The call for axis $d$ tries every index on that axis and asks the call for axis $d + 1$ to finish the job. When all $k$ indices are chosen, it calls `get`. This is the approach in the source, and it is the easiest version to write under time pressure.
- **Cost of the recursive style:** Level $d$ makes one call per choice of the first $d$ indices. That number is at most $N$ when no size is 0, so the total is $O(kN + k)$. The bound is reached when leading axes are large and the later ones have size 1. The recursion is $k + 1$ calls deep, so Python's default limit of 1000 is a problem near $k = 1000$. I document a limit of 500 axes, and the source limit is only 15.

**Follow-ups:**

1. **Slow calls to get:** The number of calls cannot drop, so I make them overlap. I number the elements from 0 to $N - 1$ in row-major order and cut this range into nearly equal parts. Repeated `divmod` by the sizes, starting from the last axis, turns the first position of a part into indices. The worker then counts from there. Splitting by position is better balanced than splitting by the first axis, which may have size 1. Threads help in Python when `get` waits for input or output. They do not speed up pure Python computation under the global interpreter lock. The `workers` argument already limits the number of concurrent calls. A real system would also need retries and timeouts.
2. **Fewer than $N$ calls:** The argument above rules this out for an exact answer through `get` alone. If an estimate is enough, I can read a uniform random sample and multiply the sample mean by $N$, with a confidence interval. If the sum is needed often, I can store it and update it on each write, but this needs a hook on writes.
3. **Java or C++:** I use a 64-bit total. With the page's limits, the largest absolute sum is $200000 \times 10^9 = 2 \times 10^{14}$. This overflows 32 bits and fits easily in 64 bits. When no size is 0, every partial product of the sizes is at most $N$, so it fits easily. When some size is 0, a partial product can overflow even 64 bits, as in `[200000, 200000, 200000, 200000, 0]`. In these languages I therefore check for a size of 0 before I multiply.
4. **Floating point elements:** The result can depend on the order of addition because each addition rounds. `math.fsum` tracks the lost low-order parts and works on a stream of values. Compensated (Kahan) summation is a common choice in other languages. In the threaded version, a different number of workers can change the last digits.
5. **Thousands of axes, mostly of size 1:** The counting version still works, because it skips axes of size 1 and does not recurse. At most $\log_2 N$ axes have a size of at least 2, so a recursive version would also be safe if it recursed only over those axes.
6. **A better interface:** I would add a method that returns a whole row or block, or an iterator over all values. This removes the cost of one call and $k$ indices per element. The object could then read its storage in memory order, which is friendly to the cache.

**Pitfalls:**

- The counting loop reads the first element before it checks for the end. Without the early return for size 0, it would call `get` on an array that has no elements.
- A negative size makes `range` empty, so a careless recursive version silently returns 0. The code raises an error.
- All calls share one index list. If `get` stored the list, for example in a log, every stored entry would later show the same values. Passing `tuple(indices)` fixes this at a cost of $O(k)$ per call.
- Threads must not share one index list. Each part has its own list here.
- An index that wraps must go back to 0 before the carry moves on.
- `itertools.product(*map(range, sizes))` gives a one-line answer in Python. It is correct, but `product` first stores every range as a tuple, which takes $O(\sum_d \text{size}_d)$ memory. Interviewers also usually want to see the enumeration, so I would mention it and then write the loop.

**Round context from the source:**

- For Infra candidates, this problem takes roughly the last 30 minutes of the screen. A project talk and questions on systems and Java come first.
- For MLE candidates, a short introduction and behavioral questions come first, and a system design part follows. Little time is left for the code.
- The practice target is 10 minutes or less for each of the two styles. Test both on a small 2 by 2 by 3 array that you build by hand.

**How to say it in the interview:**

1. "I cannot write a fixed number of loops, so I need one loop that produces every index tuple."
2. "First I want to settle three cases: an empty dimension list, a size of 0, and whether `get` is expensive."
3. "The simplest version is a depth-first search with one level per axis. I can also write it as a counter with carries, which avoids recursion."
4. "I will write the counter. I add 1 to the last index, carry to the left when an index wraps, and stop when the carry falls off the front."
5. "Let me trace sizes 2 by 3. I visit six index pairs and get 21. With sizes 3, 0, 2, I return 0 without a call."
6. "This makes exactly $N$ calls, which is the minimum, because an unread element could change the sum. The extra space is $O(k)$."
