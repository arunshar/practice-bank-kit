# g013 solution: Longest non-decreasing subarray with one replacement

**Clarifying questions:**

- Is the order non-decreasing (`<=`) or strictly increasing (`<`)? The comparisons and the bridge test both change.
- Can the new value be any integer, or must it come from a fixed range? An unbounded value means an edit at a block edge always extends that block.
- Must the new value be an integer, or can it be real? This matters only for the strict version.
- Is the edit optional, and does it count once for the whole array? I assume both are true.
- Should I return the length or the block itself? I return the length and can return bounds as well.
- What is the input size? A size near $10^5$ rules out anything quadratic.

**Brute force:**

Try every block `nums[s:e]`. A block is fixable with one edit when it has at most one "descent" position that can be repaired. The simplest check tries each position as the edited one and tests the block, which costs $O(n^4)$ in total. A faster check finds the first descent and tries an edit only at its two elements, which costs $O(n^3)$ in total. A cleaner brute force uses the fact that a block needs `length - LNDS` edits, where LNDS is its longest non-decreasing subsequence. Growing each start to the right with patience sorting gives $O(n^2 \log n)$. The interviewer will ask for better quickly, so mention the brute force in one sentence and move on.

**Optimal approach:**

Precompute two run arrays. `left[i]` is the length of the longest non-decreasing run that ends at `i`. `right[i]` is the length of the longest non-decreasing run that starts at `i`. Both take one linear pass.

Now treat each index `i` as the one edited position. Three things can happen.

1. Set `nums[i]` to `nums[i-1]`. The run ending at `i-1` grows by one, which gives `left[i-1] + 1`.
2. Set `nums[i]` to `nums[i+1]`. The run starting at `i+1` grows by one, which gives `right[i+1] + 1`.
3. Set `nums[i]` to a value between its neighbors. This joins both runs and gives `left[i-1] + 1 + right[i+1]`, but only when `nums[i-1] <= nums[i+1]`.

The answer is the largest of these over all `i`. The key insight is that any best block either needs no edit or has exactly one bad spot. Fixing that spot can only join the maximal run to its left with the maximal run to its right, so the run arrays already hold everything we need.

A constant-space version keeps three numbers for a block ending at `i`. The value `keep0` is the plain run length with no edit. The value `keep1` covers blocks where the edit came earlier and `nums[i]` is unchanged. The value `edit1` covers blocks where the edit is at `i` itself, and we set the new value to `nums[i-1]` because the smallest fitting value helps later elements most. Element `i` can follow an edited `i-1` only when `nums[i-2] <= nums[i]`, or when `i-1` starts the block. Both versions are in `solution.py` and agree on every random test.

**Why it is optimal:**

Take an array with $n \ge 3$ that is already non-decreasing. A correct algorithm must read at least $n - 1$ elements of that array. It may skip one element, because the single edit can repair any value there and the answer stays $n$. If it skipped two elements, an adversary could set both values so that the array needs two edits, and the answer would fall below $n$. So $\Omega(n)$ time is a lower bound, and the run-array method meets it. The constant-space scan also meets the $O(1)$ extra-space bound, so neither resource can improve.

**Complexity:**

The run-array method uses $O(n)$ time and $O(n)$ space. The three-state scan uses $O(n)$ time and $O(1)$ extra space.

**Variants:**

- **Non-strict, no edit:** Keep a running length and reset it to 1 whenever `nums[i-1] > nums[i]`. This takes $O(n)$ time and $O(1)$ space.
- **Strict, no edit:** Use the same scan with the reset test `nums[i-1] >= nums[i]`.
- **Strict, one integer edit:** For integers, `a < b` at adjacent indices `j` and `j+1` holds exactly when `a - j <= b - (j+1)`. So build `b[i] = nums[i] - i` and solve the base non-decreasing problem on `b`. The bridge test `b[i-1] <= b[i+1]` becomes `nums[i+1] - nums[i-1] >= 2`, which is the rule that leaves room for one integer strictly between the neighbors.
- **Strict, one real edit:** Build the run arrays with `<`, and use the bridge test `nums[i-1] < nums[i+1]`. A real number always fits strictly between two different values.

**Follow-ups:**

- **Complexity comparison:** The per-block brute force is $O(n^3)$ or worse. The LNDS brute force is $O(n^2 \log n)$. The run arrays are $O(n)$ time and $O(n)$ space, and the three-state scan is $O(n)$ time and $O(1)$ space. I would code the run arrays first because the three cases are easy to explain. Then I would offer the scan if the interviewer asks about memory.
- **Return the block:** Record `(start, end)` whenever a case beats the best length. Case 1 gives `(i - left[i-1], i + 1)`, case 2 gives `(i, i + 1 + right[i+1])`, and case 3 gives `(i - left[i-1], i + 1 + right[i+1])`. The function `longest_with_one_change_bounds` does this.
- **At most k edits:** A block needs `length - LNDS(block)` edits. The kept subsequence stays, and each other element is filled with a value between its kept neighbors. The edit count never falls when a block grows, so for each start I extend right and update patience-sorting tails online. I stop when the count passes `k`, which gives $O(n^2 \log n)$ time. The strict integer case reuses the same code after the `nums[i] - i` shift. A strong candidate should say that a linear two-pointer window does not work directly, because LNDS cannot be updated cheaply when the left end moves.

**Pitfalls:**

- Arrays of length 0, 1 or 2 should return their own length. Any two elements can be made to fit with one edit.
- The edit at the first or last index has only one neighbor, so the bridge case must be skipped there.
- Forgetting cases 1 and 2 is a common bug. When the bridge is blocked, an edit can still extend one side by one.
- Using `<` when the problem says non-decreasing, or `<=` when it says strict, gives wrong answers on ties. Test it with `[0, 0, 1, 0, 1]`, where the base answer is 5 and both strict one-edit answers are 3. The array `[1, 2, 2, 3]` does not catch a `<` in the base problem, because one edit repairs the tie and the answer is 4 either way.
- In the strict integer version, the test `nums[i-1] < nums[i+1]` is too weak. The neighbors 1 and 2 leave no room for an integer.
- In the three-state scan, the edited value at `i-1` is `nums[i-2]`. Checking `nums[i-1] <= nums[i]` there uses the old value and is wrong.
- The block may need to start at the edited element itself, which gives a length of at least 2 for any `i >= 1`.

**How to say it in the interview:**

1. "First I want to confirm strict or non-strict order, whether the new value is unbounded, and that I return a length."
2. "A brute force checks every block, but that is cubic, so I will go straight to a linear method."
3. "I will precompute the longest run ending at each index and the longest run starting at each index."
4. "Then each index is a candidate edit. It can extend the left run, extend the right run, or bridge both when `nums[i-1] <= nums[i+1]`."
5. "That is $O(n)$ time and $O(n)$ space, and I can drop to $O(1)$ space with a three-state scan."
6. "For the strict integer version I shift each value by its index, which turns it into this same problem."

**Source note:** The reported example `[1, 0, 3, 4, 5, 2, 3] -> 5` is correct. The code confirms it, and the bounds function returns the block `[0, 5)`.
