# Solution s063: Next permutation (variant)

**Clarifying questions:**

- Which rule differs from the standard problem? The report names a variant and does not describe it, so I would repeat the interviewer's rule in my own words before I write code.
- Should the step go forward or backward, and what should happen at the end of the order: wrap, stop, or report it?
- Can values repeat? I assume that they can, and that equal values are interchangeable.
- What should happen at the last arrangement? I wrap to ascending order.
- Must I change the list itself, and how much extra memory may I use? I change it in place with $O(1)$ extra memory and return nothing.
- Can the list be empty or hold one value? I leave both unchanged.

**Brute force:** Generate every arrangement, remove duplicates, sort them, find the current one, and take the one after it. This handles up to $n!$ arrangements of length $n$, so building them alone takes $O(n \cdot n!)$ time and memory. Sorting adds more time. It is only useful as a test oracle for small lists.

**Optimal approach:** The next arrangement keeps the longest possible prefix unchanged, so the change should happen as far to the right as it can.

1. Scan from the right for the first index $p$ with `nums[p] < nums[p + 1]`. Call it the pivot. Everything after it is non-increasing.
2. If no pivot exists, the whole list is non-increasing and is the last arrangement. Reverse it and stop.
3. Scan from the right for the first value that is strictly larger than the pivot, and swap the two.
4. Reverse everything after index $p$.

The key insight is that a non-increasing tail is already the largest order of its own values. No later arrangement can be reached by changing the tail alone, so position $p$ must change. Keeping everything before $p$ is possible, because the tail that starts at $p$ is not in its largest order.

The new value at $p$ must be larger than the old one and as small as possible. The tail is non-increasing, so the first larger value from the right is the smallest larger value. After that choice, the smallest result has its tail in ascending order. The tail is still non-increasing after the swap, so a reversal sorts it.

Here is a trace on `[2, 5, 4, 1]`. The pivot is 2 at index 0. The first larger value from the right is 4, and the swap gives `[4, 5, 2, 1]`. Reversing the tail gives `[4, 1, 2, 5]`.

**Why it is optimal:** Take the strictly decreasing input $n, n-1, \dots, 1$ with $n \ge 2$. Its answer is $1, 2, \dots, n$. Suppose that a deterministic algorithm finishes without reading index $i$. Moving a value counts as reading it.

- If $i > 0$, replace the unread value with $n + 1$. The correct answer now starts with $n$ when $i > 1$, or with $n + 1$ when $i = 1$. The algorithm sees the same data as before, so it still leaves 1 at index 0, and that is wrong.
- If $i = 0$, replace the unread value with 0. The correct answer now has 0 at index 1. The algorithm still leaves 2 there, and that is wrong.

The algorithm must therefore read all $n$ values on this input, so the worst case is $\Omega(n)$. The method above matches this bound, and its $O(1)$ extra memory cannot be improved by more than a constant.

**Complexity:** The two scans and the reversal each pass over the list at most once. The time is $O(n)$ and the extra memory is $O(1)$. The code uses loops only, so a long list cannot reach the recursion limit.

**Variants:**

1. **Previous permutation:** Turn every comparison around. The pivot is the last index with `nums[p] > nums[p + 1]`, and its partner is the first strictly smaller value from the right. Then reverse the tail. The cost is the same as in the base problem.
2. **Report the wrap:** Return `False` in the branch with no pivot and `True` otherwise. The base function is a thin wrapper around this one.
3. **List every arrangement:** Sort the values, output the list, and step until the function reports a wrap. Each step moves to the next distinct arrangement, so repeated values cause no duplicates. The working memory is $O(n)$, apart from the results that the caller keeps.
4. **Next larger number:** Two numbers with the same count of digits compare in the same way as their digit lists. Apply the base step to the digits and return -1 on a wrap. The new first digit is at least the old one, so a leading zero cannot appear. The time is $O(d)$ digit steps for $d$ digits, plus the conversions between integer and text.
5. **Jump k steps:** Compute the rank of the list among its distinct arrangements, add $k$ modulo the total, and build the list with the new rank. With value counts $c_v$, the total is $n! / \prod_v c_v!$. If $W$ arrangements use the $m$ remaining values, then $W c_v / m$ of them start with $v$. This takes $O(n u)$ big-integer operations for $u$ different values, and it stores $O(u)$ counts and a few big integers. It gives up the $O(1)$ memory of the base step.
6. **Previous order with one swap:** Find the last index with `nums[p] > nums[p + 1]`. The tail after it is non-decreasing, so no exchange inside the tail gives an earlier order. An exchange that lowers the value at $p$ keeps the longest prefix, so $p$ is the right place to change. The best partner is the largest tail value below the pivot. When that value repeats, take its leftmost copy, because the large pivot value should land as far left as possible. In `[3, 1, 1, 3]`, the leftmost copy gives `[1, 3, 1, 3]` and the other copy gives the earlier order `[1, 1, 3, 3]`. The tail is not reversed. The cost is $O(n)$ time and $O(1)$ extra memory.

**If the interviewer changes a rule:** The table maps each likely change to the part of the code that moves.

| Change | What to edit |
|---|---|
| Go backward | Turn every comparison around. |
| No wrap, or report the wrap | Change only the branch with no pivot. |
| Digits of a number | Run the step on the digit list, and check any 32-bit limit at the end. |
| Characters of a string | Convert to a list of characters, run the step, and join. |
| A custom order of values | Compare the rank of each value in place of the value. |
| Only one swap allowed | Skip the reversal, and choose the copy of the partner with care. |
| Many steps at once | Use the rank method of variant 5. |

**Follow-ups:**

1. **Proof that nothing lies between:** The tail after the pivot is already in its largest order, so every later arrangement changes index $p$ or something before it. A change before $p$ gives a larger result than a change at $p$. The rightmost larger value is the smallest value above the pivot, so the prefix grows by the least amount. The tail must then be in ascending order, and a reversal does that. Let $x$ be the pivot and $y$ its partner. Every value left of $y$ in the tail is at least $y$, so it is larger than $x$. Every value right of $y$ is at most $x$. Putting $x$ in the place of $y$ therefore keeps the tail non-increasing. With repeated values, the rightmost copy of $y$ matters. In `[2, 3, 3, 1]`, swapping with the first 3 gives the tail `[2, 3, 1]`, and its reversal `[1, 3, 2]` is not sorted.
2. **Faster parts:** The tail is ordered, so binary search finds the partner in $O(\log n)$ comparisons. The scan for the pivot and the reversal are still linear in the tail length, so the bound stays $O(n)$. I keep the linear scan because it is easier to get right.
3. **Average cost:** What does one step cost on average? Take distinct values and a uniformly random arrangement. The last $k$ values are in decreasing order with probability $1/k!$. The expected length of the decreasing tail is $\sum_{k=1}^{n} 1/k!$, which is less than $e - 1 \approx 1.72$. The work of a step is proportional to that length plus a constant, so the average cost is $O(1)$. Generating all $n!$ arrangements therefore takes $O(n!)$ time for the steps, and copying each one out raises that to $O(n \cdot n!)$.
4. **Linked list:** What changes with a singly linked list? I cannot scan from the right, but one forward pass can remember the last node whose value is below the next one. That node is the pivot. A second pass over the tail remembers the last node with a value above the pivot. I swap the two values and reverse the tail by changing its links. This is still $O(n)$ time and $O(1)$ extra memory.
5. **Testing:** How would you test it? I compare it with the brute force on short random lists drawn from a small value range, so that repeats are common. I add an empty list, one value, equal values and a full wrap. I also check that the previous step undoes the next step, and that a long list uses no copy.

**Pitfalls:**

- The pivot test must move past equal neighbors. If it stops on `nums[p] == nums[p + 1]`, no strictly larger partner may exist in the tail.
- The partner must be strictly larger than the pivot. Swapping two equal values and then reversing the tail can give an earlier arrangement.
- The case with no pivot needs a check before the partner search. In Python, index -1 would silently read the last value.
- `nums = sorted(nums)` only rebinds the local name, so the caller sees no change.
- `nums[p + 1:] = reversed(nums[p + 1:])` is correct, but the slice copies the tail and uses $O(n)$ extra memory.

**Source check:** The report gave only the name of the problem and no example, so there is no source example to dispute. The examples in `question.md` were written for this bank, and the tests cover each one.

**How to say it in the interview:**

1. "Let me first restate the rule that differs from the standard problem, so that I solve your version. Then I want the smallest arrangement that is larger than this one, so I should change the list as far to the right as possible."
2. "A tail that never increases is already in its largest order. I scan from the right to the first value that is smaller than its right neighbor, and I call it the pivot."
3. "If there is no pivot, this is the last arrangement, so I reverse the whole list and I am done."
4. "Otherwise, I swap the pivot with the first strictly larger value from the right. That is the smallest value that still makes the list larger."
5. "The tail is still non-increasing after the swap, so I reverse it to get its smallest order. Let me trace `[2, 5, 4, 1]`, which becomes `[4, 1, 2, 5]`."
6. "This takes linear time and constant extra memory. I use strict comparisons so that repeated values work, and I would test it against a brute force on short lists."
