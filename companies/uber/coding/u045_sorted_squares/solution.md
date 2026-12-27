# u045: Solution

**Clarifying questions:**

- Is the input non-decreasing, with repeats and negatives allowed? The source says yes.
- Do repeated squares stay in the output? I assume yes, so the output has exactly $n$ values.
- How large can the values be? The source gives $10^4$ in absolute value, so a square is at most $10^8$.
- May I return a new array? The source says yes for the base problem.
- Does "constant extra space" count the output buffer? I assume that it does not.
- Is `k` between 1 and $n$? The source says yes, and `k = 1` means the smallest square.

**Brute force:** Square every element and sort. This takes $O(n \log n)$ time in general. Pushing every square into a heap and popping them in order has the same cost. The source rules this out, so state it in one sentence and keep it as the test oracle.

**Optimal approach:** The input is sorted, so the squares fall while the values are negative and rise after that. The largest remaining square is therefore at one of the two ends of the remaining range.

Put one pointer at each end. Compare the two absolute values, write the larger square into the last free slot of the output, and move that pointer inward. Repeat until the output is full.

The steps for `[-4, -1, 0, 3, 10]` are as follows.

| ends compared | square written | output so far |
|---|---|---|
| -4 and 10 | 100 | `[_, _, _, _, 100]` |
| -4 and 3 | 16 | `[_, _, _, 16, 100]` |
| -1 and 3 | 9 | `[_, _, 9, 16, 100]` |
| -1 and 0 | 1 | `[_, 1, 9, 16, 100]` |
| 0 and 0 | 0 | `[0, 1, 9, 16, 100]` |

**Correctness:** Let $l \le x \le r$, where $l$ and $r$ are the two end values. Then $|x| \le \max(|l|, |r|)$, so the larger end square is a maximum of all remaining squares. It belongs in the last free slot. Removing that element leaves a shorter sorted range, and induction finishes the proof. When the two ends tie, both choices write the same number.

**Why it is optimal:** Suppose that an algorithm never reads some element. Take an input of distinct positive values with gaps of at least 2. Raising the unread element by 1 keeps the order and changes the correct output, but the algorithm cannot notice the change. It must therefore read all $n$ elements. This gives a lower bound of $\Omega(n)$, and the method takes $O(n)$ time.

**Complexity:** The base solution takes $O(n)$ time. It uses $O(1)$ extra space besides the $n$ output values.

**Variants:**

1. **The k smallest squares:** The smallest squares are next to the sign boundary. Binary search finds the first index with `nums[i] >= 0`. Place one pointer there and one pointer just to its left. At each step, append the smaller of the two squares and move that pointer outward. Stop after $k$ values.
   - The time is $O(\log n + k)$. The extra space is $O(1)$ besides the $k$ output values.
   - This is a merge of two sorted lists, because the squares rise on each side when they are read outward.
   - The order of growth cannot be improved in the worst case. Writing the answer takes $k$ steps. For the $\log n$ part, consider arrays that hold copies of $-1$, then at most one $0$, then copies of $1$. The answer contains a $0$ exactly when the array does. An adversary answers each read with $-1$ or $1$ and keeps the larger part of the range where a $0$ could still be. Each read removes at most about half of that range, so $\Omega(\log n)$ reads are needed.
2. **The k-th smallest square:** The version that interviewers expect runs variant 1 and returns the last value. It takes $O(\log n + k)$ time, and it needs only $O(1)$ space if the smaller squares are not stored. The code uses the faster method from follow-up 2.
3. **Constant extra space:** The base method already writes each square directly into its final slot. `write_sorted_squares` does this in a buffer that the caller supplies, and `sorted_squares` only allocates that buffer. Say clearly that the buffer itself holds $n$ values and is not counted.

The SDE II report also gives a console format. This wrapper handles it, and it was run on the source example:

```python
import sys
from solution import k_smallest_squares

tokens = sys.stdin.read().split()
n, k = int(tokens[0]), int(tokens[1])
nums = [int(token) for token in tokens[2 : 2 + n]]
print(*k_smallest_squares(nums, k))
```

Reading the input takes $O(n)$ time here, so the binary search helps only when the array is already in memory.

**Follow-ups:**

1. **Stopping early:** No. The base pass writes the squares from the largest to the smallest, so stopping after $k$ writes gives the $k$ largest. To get the $k$ smallest, start at the sign boundary and move outward.
2. **Faster selection:** Yes, in $O(\log n)$ time. The boundary splits the input into two sorted lists of absolute values. The $k$ smallest take some count $t$ from the negative side and $k - t$ from the other side.
   - Binary search for the smallest valid $t$ such that the next negative-side value is not smaller than the last value taken from the other side.
   - The $k$-th smallest absolute value is the larger of the two last values taken, and its square is the answer.
   - The bounds are $\max(0, k - q) \le t \le \min(k, p)$, where $p$ is the number of negative values and $q$ is the number of other values.
3. **No output buffer:** Square the values in place and reverse the part that came from negative numbers. The array then holds two sorted runs next to each other. An in-place heap sort finishes in $O(n \log n)$ time with $O(1)$ extra space. Linear-time merging in constant space is known, but it is long and easy to get wrong. I would offer it only as a remark and ask whether a buffer is allowed.
4. **Overflow:** With the limits in the source, a square is at most $10^8$ and fits in a signed 32-bit integer. A signed 32-bit square is safe only up to $|x| = 46340$. For full 32-bit inputs, convert to 64 bits before negating, taking an absolute value or multiplying. The absolute value of the smallest 32-bit integer does not fit in 32 bits either.
5. **Another function:** For $f(x) = ax^2 + bx + c$ with $a > 0$, the results also fall and then rise. The same end-to-end pass works if it compares $f$ at the two ends. When $a < 0$, the results rise and then fall, so the smallest is at an end and the output is filled from the front. For the $k$ smallest with $a > 0$, search for the first $x$ with $2ax \ge -b$ in place of the sign boundary.

**Pitfalls:**

- Filling the output from the front gives the reverse order, because the ends hold the largest squares.
- The loop must also place the last element, when both pointers meet. Looping over output slots avoids this off-by-one error.
- In the k-smallest version, one side can run out first. Check both bounds before you compare. In Python, an index of -1 silently reads the last element.
- An array with only negative values has its boundary at $n$, and an array with no negative values has it at 0. Test both.
- Passing the same list as input and buffer destroys values that are still needed. The code rejects the same object, but it cannot detect two views of the same memory.
- A full order check inside the k-smallest version reads all $n$ elements and removes the benefit of the binary search. State that you trust the order.

**How to say it in the interview:**

1. "Squaring and sorting costs $O(n \log n)$ and ignores that the input is already sorted."
2. "The squares fall and then rise, so the largest remaining square is always at one of the two ends."
3. "I will use two pointers, compare absolute values, and fill the output from the back. That is $O(n)$ time, and nothing is stored besides the output."
4. "I will dry run the example, then test all negatives, all positives, repeats and a single element."
5. "For the k smallest, stopping that pass early would give the k largest. I will binary search for the first non-negative value and merge outward, which is $O(\log n + k)$."
6. "If you only want the k-th smallest, I can search for how many values come from the negative side. That takes $O(\log n)$ time."

The base problem is a warm-up in a 60-minute round, so finish it quickly and leave time for the follow-up.
