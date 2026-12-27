# m063 solution: Find a value in a rotated sorted array

**Clarifying questions:**

- Is the list rotated, or is it plainly sorted? The report does not settle this, so ask first. The rotated solution also handles a list with no rotation.
- Are the values distinct? I assume yes. Repeated values change the worst case.
- Do you want the index in the list as given, and `-1` for an absent value? I assume yes.
- Can the list be empty? I return `-1`.

**Brute force:** Scan from the left and return the first index that holds the target. This takes $O(n)$ time and $O(1)$ memory, and it ignores the order of the values.

**Optimal approach:** I use binary search with one extra test in each round.

1. Keep a range `[lo, hi]` that must hold the target if the target is present.
2. Look at `mid`. Return it if it holds the target.
3. Decide which half is sorted. If `nums[lo] <= nums[mid]`, the left half is sorted. Otherwise the right half is sorted.
4. Check whether the target lies between the two ends of the sorted half. If it does, keep that half. If it does not, keep the other half.

The key insight is that a rotated list has at most one drop, which is a place where the next value is smaller. The drop cannot be in both halves, so at least one half is sorted. Two comparisons with the ends of a sorted half tell you whether the target can be there.

Here is a dry run on `[15, 18, 2, 3, 6, 12]` with target 3. The first `mid` is 2, with value 2. Since 15 is larger than 2, the right half is sorted. The target 3 lies between 2 and 12, so `lo` becomes 3. The next `mid` is 4, with value 6. The left part `[3, 6]` is sorted and holds 3, so `hi` becomes 3. The last `mid` is 3, and it holds the target.

**Why it is optimal:** Consider algorithms that learn about the values only through comparisons, where each comparison has at most three results (less, equal, greater). There are $n + 1$ possible answers: each index, and `-1`. After $c$ comparisons such an algorithm can reach at most $3^c$ different answers, so $3^c \ge n + 1$ and $c \ge \log_3(n + 1)$ in the worst case. That is $\Omega(\log n)$, and the code matches it up to a constant factor.

**Complexity:**

| Function | Time | Extra memory |
|---|---|---|
| `search_rotated` | $O(\log n)$ | $O(1)$ |
| `search_sorted` | $O(\log n)$ | $O(1)$ |
| `find_rotation` | $O(\log n)$ | $O(1)$ |
| `search_from_start` | $O(\log n)$ | $O(1)$ |
| `contains_rotated` | $O(n)$ in the worst case, $O(\log n)$ when values are distinct | $O(1)$ |

**Variants:**

- **No rotation:** `search_sorted` finds the first position whose value is at least the target, and then checks that position. It uses a half-open range `[lo, hi)`. It does not stop at the first match, because an earlier copy may exist.
- **Where the order restarts:** `find_rotation` compares `nums[mid]` with `nums[hi]`. If `nums[mid]` is larger, the drop is to the right of `mid`. Otherwise the part from `mid` to `hi` is sorted, so the smallest value is at `mid` or before it. Comparing with `nums[lo]` is a trap, because `nums[lo] < nums[mid]` holds both for a sorted range and for a range with a drop on the right.
- **Repeated values:** When `nums[lo]`, `nums[mid]` and `nums[hi]` are all equal, the test for the sorted half says nothing. All three differ from the target at that point, so `contains_rotated` drops both ends and continues. In every other case the base argument still works.

**Follow-ups:**

1. **Many lookups on one list:** Run `find_rotation` once and keep the result as `start`. The value at sorted position $p$ sits at index $(start + p) \bmod n$. Each lookup is then a plain binary search over sorted positions, which `search_from_start` does. Each lookup still takes $O(\log n)$, but the loop is simpler. If memory is free, a dictionary from value to index costs $O(n)$ once and gives $O(1)$ expected time per lookup.
2. **Proof that the loop is correct:** The invariant says that a target in the list has its index in `[lo, hi]`. It holds at the start. Each round removes `mid`, which was just checked, and one half that cannot hold the target. The range gets smaller in every round, so the loop ends. When it is empty, the invariant says that the target is absent.
3. **C++ or Java:** `lo + hi` can overflow a 32-bit integer when the list is very large, so write `lo + (hi - lo) / 2`. In C++, `size() - 1` on an empty vector wraps around because the type is unsigned, so convert the size to a signed type first. Python integers do not overflow.
4. **Worst case with repeated values:** It is $\Omega(n)$ reads. Take a list of ones with at most a single zero, and search for zero. Every position of the zero gives a valid rotated list. If an algorithm answers "absent" without reading some position, that position could hold the zero, so the answer can be wrong.

**Pitfalls:**

- Writing `nums[lo] < nums[mid]` breaks two-element ranges such as `[3, 1]` with target 1. There `lo == mid`, and the one-value left half must count as sorted.
- The range test must include the outer end of the sorted half. With `nums[lo] < target`, the search loses a target that sits exactly at `lo`.
- `while lo < hi` with this form of the update skips the last candidate, so a one-element list fails.
- Mixing the closed range of `search_rotated` with the half-open range of `search_sorted` causes endless loops or missed values. Choose one and state it aloud.
- Slicing the list for a recursive call copies values, so the total cost becomes $O(n)$.
- Checking that the values are distinct costs $O(n)$ and removes the benefit of the search.
- A caller who uses `-1` as an index in Python silently reads the last value.

**How to say it in the interview:**

1. "I will confirm the rules first. The values are distinct, the list may or may not be rotated, and I return `-1` for an absent value."
2. "A scan takes $O(n)$. The list is almost sorted, so I want $O(\log n)$."
3. "There is at most one drop, so when I cut the range at `mid`, at least one half is sorted. I can tell which one by comparing `nums[lo]` with `nums[mid]`."
4. "I check whether the target fits between the ends of the sorted half. That tells me which half to keep."
5. "I will write it with a closed range and say the invariant as I go. Then I will dry-run a middle case, `[3, 1]`, one value and an empty list."
6. "This takes $O(\log n)$ time and $O(1)$ memory. If values can repeat, the worst case becomes linear, and I can show why."

In the reported round, two coding tasks shared the time left after a long conversation. Aim to finish this one in about 10 minutes, including the dry run. That time is my suggestion and does not come from the source.
