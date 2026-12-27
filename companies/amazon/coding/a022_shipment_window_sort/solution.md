# Solution a022: Largest order after sorting one window

The source's own solution was hidden. This solution is the bank's work. The tests compare it with brute force on every permutation of up to 7 labels and every window size.

**Clarifying questions:**

- Is the operation mandatory? The source says yes, exactly once.
- May I choose a window that is already sorted? The source says yes.
- Are the labels distinct? Yes, they are a permutation of 1 to $n$.
- Should I return the list or the window start? The source asks for the list.

**Brute force:** Sort every window in its own copy of the list and keep the largest copy. Each of the $n-k+1$ windows costs $O(n + k \log k)$, where $k$ is the window size. For $n = 2 \cdot 10^5$ and $k = n/2$ this is more than $10^{10}$ steps. It is still the right checker for small random inputs.

**Optimal approach:** Use 0-based positions here, and let $s = n - k$ be the last valid start.

1. Sorting a window can never make the list larger, because ascending order is the smallest arrangement of the labels in that window. If some window is already sorted, the answer is the original list. Such a window exists exactly when the list has an ascending run of length at least $k$.
2. Suppose that no window is sorted. Every window then changes something, and the first change always lowers a label. The window whose first change comes later is better, because it still has the original label where the other list has already dropped.
3. The last window starts at $s$, so it leaves positions $0$ to $s-1$ alone. A better window must leave those positions alone too.
4. An earlier window that starts at $i < s$ leaves them alone under two conditions. The labels from $i$ to $s-1$ must be ascending, and the label at $s-1$ must be smaller than every window label from $s$ onward.
5. Among the windows that pass step 4, the smallest start is best. The proof is in the next section. Let $r$ be the start of the ascending run that ends at $s-1$. No start before $r$ can pass, and moving the start left only removes labels from the right end of the window. So if any earlier window passes, the window at $r$ passes.

Only two windows remain. Sort the window at $r$ if $\min(a[s..r+k-1]) > a[s-1]$, and sort the window at $s$ otherwise.

In Example 1, start 1 changes the first label from 5 to 1. Start 2 changes nothing before the third position, so start 2 beats start 1. For the shortcut, $s = 2$ and the run that ends at position 1 is just the label 1, so $r = 1$. The rest of that window holds 4 and 3, which are both larger than 1. The answer sorts the window at $r = 1$, which is start 2 in the 1-based statement.

**Why it is optimal:** Take two passing starts $i < j \le s$, and let $f(i)$ be the first position that window $i$ changes.

- Position $f(i)$ is at or after $s$, so window $j$ covers it. Window $i$ has a smaller label later on, and window $j$ also covers that label because it ends further right. So window $j$ has a changed position at or before $f(i)$, which means $f(j) \le f(i)$.
- If $f(j) < f(i)$, window $i$ wins by step 2.
- If both equal $p$, the two results match before $p$. From $p$ on, window $j$ puts $a[p..j+k-1]$ in ascending order, which is the smallest arrangement of those labels. Window $i$ gives some arrangement of the same labels, so its result is at least as large.

Window $i$ is therefore never worse than window $j$, and the smallest passing start is best. For the running time, the output has $n$ entries, so any algorithm that writes it needs at least $n$ steps.

**Complexity:** The scans take $O(n)$ time and the one sort takes $O(k \log k)$. The total is $O(n + k \log k)$ time and $O(n)$ space for the output. Follow-up 4 removes the logarithm.

**Variants:**

1. **Report the window:** Return $r + 1$ or $s + 1$. If a sorted window exists, return the first one. The start is the smallest optimal one, because a window that changes a position before $s$ is strictly worse than the last window.
2. **Smallest list:** Reverse the goal, so the earliest change wins. Find the first position $p$ that has a smaller label within the next $k-1$ positions. A stack of waiting positions finds the next smaller label for every position in $O(n)$. On a tie, the later window is at least as small by the proof above, so sort the window at $\min(p, s)$. If no such $p$ exists, every window is sorted and the list stays as it is.
3. **Repeated labels:** The same proof holds when "ascending" means "never goes down". The run test uses $\le$, and the minimum test uses $\ge$. A strict comparison would miss the window at start 1 in `[2, 2, 4, 3, 1, 1]`.

**Follow-ups:**

1. **Every window size:** All sizes take $O(n)$ together. Precompute the start of the ascending run that ends at each position, and the next smaller position for each position. For sizes up to the longest run, use the first run that is long enough. For a larger size $k$, let $r$ be the start of the run that ends at $s-1$. The window at $r$ passes when the next smaller position of $s-1$ is at least $r+k$. That test takes constant time.
2. **Optional operation:** Return the original list. No window can make it larger, so skipping is always at least as good.
3. **Several operations:** The answer is the same as for one operation. The first operation gives at most the best single result, and later operations never raise the list. Choosing the same best window $m$ times reaches that result. The tests check $m = 2$ on every permutation of 5 labels.
4. **Cost of the final sort:** The labels are distinct numbers from 1 to $n$. Mark the labels of the chosen window in a list of $n+1$ flags, then read the flags in order. The total becomes $O(n)$. The built-in sort is simpler, and one sort of $2 \cdot 10^5$ numbers is cheap. The code uses the built-in sort.

**Pitfalls:**

- The last window is not always the answer. `[2, 3, 4, 6, 5, 1]` with size 5 needs start 1.
- A long run alone is not enough. The end of the run must also be smaller than the rest of the window.
- The minimum covers positions $s$ to $r+k-1$ only. Labels past the end of that window do not matter.
- Do not return the input just because it is the largest list. It is valid only when some window is already sorted.
- When $k = n$ there is no position $s-1$. An unguarded index of $-1$ silently reads the last label in Python.
- The statement counts from 1, so convert the last valid start with care.

**How to say it in the interview:**

1. "Sorting a window never makes the list larger, so I want the window that does the least damage."
2. "If any window is already sorted, I keep the original list. I check that with one scan for a run of length $k$."
3. "Otherwise I compare windows by the first position they change. The last window protects everything before it, so any rival must protect the same prefix."
4. "A rival can only start inside the ascending run that ends just before the last window. The start of that run is the best rival, because it brings in the fewest late labels."
5. "So I check two windows, sort one, and finish in $O(n + k \log k)$."
6. "I would test size 1, size $n$, the given example, and random permutations against a brute-force checker."
