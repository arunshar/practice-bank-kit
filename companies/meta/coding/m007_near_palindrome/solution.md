# m007 solution

**Clarifying questions:**

- Does "at most" include zero deletions? The reports say yes for the base problem.
- Do case, spaces and punctuation count? I assume that every character counts and must match exactly.
- Will you ask for `k` deletions later? One interviewer said so before any code was written, so it is fair to ask.
- For the k version, how large are `n` and `k`? The answer decides between the short table method and the faster method.

**Brute force:** Check `s` itself, and then remove each index in turn and check the rest. That is $n + 1$ checks of $O(n)$ each, so the time is $O(n^2)$. For $k$ deletions, trying every set of removed positions takes exponential time when $k$ can grow with $n$.

**Optimal approach:** Move one pointer in from each end while the characters match. At the first mismatch, the two characters cannot be a matching outer pair, so at least one of them must go. Skip the left one and check the remaining range, then skip the right one and check that range. The answer is true if either check passes. If the pointers meet with no mismatch, the string is already a palindrome.

The step that needs an argument is matching greedily before the mismatch. Let $D(l, r)$ be the fewest deletions that turn the range `s[l..r]` into a palindrome. The key fact, called the trimming fact below, is $D(l+1, r-1) \le D(l, r)$ when $l < r$.

1. Take a longest palindrome that is a subsequence of `s[l..r]`, with length $P$.
2. If it uses neither end character, it also fits in the inner range.
3. If it uses an end character, drop its first and last characters. What remains is a palindrome of length at least $P - 2$ in the inner range.
4. The inner range is 2 characters shorter and its longest palindrome is at most 2 shorter, so it needs no more deletions than the outer range.

When `s[l] == s[r]`, the inner answer can also be wrapped by the matching pair, so $D(l, r) = D(l+1, r-1)$. Matching equal ends therefore never loses a solution.

**Why it is optimal:** Take a string of $n$ copies of `a`, for which the answer is true. Suppose an algorithm answers after leaving 3 positions unread. Change those positions to three new characters that differ from each other. A palindrome can keep at most one character that occurs once, because that character must sit in the center. At least 2 deletions are then needed, so the correct answer is now false, but the algorithm saw the same input. Any correct algorithm must read at least $n - 2$ characters here, so $\Omega(n)$ time is needed, and the method matches it.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| One deletion | $O(n)$ | $O(1)$ |
| At most $k$ or exactly $k$ deletions | $O(n \cdot (\min(k, n) + 1))$ | $O(\min(k, n) + 1)$ |
| Fewest deletions, with answer $d$ | $O(n \cdot (d + 1))$ | $O(d + 1)$ |

**Variants:**

1. **At most k deletions, the short method:** This is the version to write first in an interview. Let $D(l, r)$ be the fewest deletions for a range. A range with at most one character costs 0. Equal ends give $D(l+1, r-1)$. Different ends give $1 + \min(D(l+1, r), D(l, r-1))$. Return $D(0, n-1) \le k$. This takes $O(n^2)$ time, and one row at a time is enough, so it takes $O(n)$ space.

   ```python
   def within_k(s: str, k: int) -> bool:
       n = len(s)
       cost = [0] * n                      # cost[r] is D(l + 1, r)
       for l in range(n - 2, -1, -1):
           diagonal = 0                    # D(l + 1, r - 1)
           for r in range(l + 1, n):
               below = cost[r]
               if s[l] == s[r]:
                   cost[r] = diagonal
               else:
                   cost[r] = 1 + min(below, cost[r - 1])
               diagonal = below
       return n == 0 or cost[n - 1] <= k
   ```

   The source suggests recursion with a memo on `(l, r, k)` and gives $O(n^2 k)$ time and space. Storing the fewest deletions for `(l, r)` removes `k` from the state, which saves a factor of $k$.

2. **At most k deletions, the faster method:** This is the code in `solution.py`. Suppose we removed $a$ characters on the left and $b$ on the right, and matched $m$ outer pairs. The remaining range is then fixed: it starts at $m + a$ and ends at $n - 1 - m - b$. By the trimming fact, a larger $m$ is never worse for the same $a$ and $b$, so we keep only the largest $m$. Process the totals $a + b = 0, 1, 2, \ldots$ in order. For each pair, start from the better of its two parents, match greedily, and stop when at most one character remains. The base solution is the case with one round of deletions.

   For a fixed difference $a - b$, the left pointer only moves forward as the total grows, so those scans cost $O(n)$ together. There are at most $2k + 1$ differences, which gives $O(nk)$ time for $1 \le k \le n$. I do not claim that this bound is the best possible for the k version.

3. **Fewest deletions:** Run the same loop without a smaller limit and return the first total that works. It equals $n$ minus the length of the longest palindromic subsequence.

4. **Exactly k deletions:** For $k \le n$ this has the same answer as "at most k". A nonempty palindrome of length $L$ contains a palindrome of length $L - 1$. Drop the center when $L$ is odd, or drop one of the two middle characters when $L$ is even. Unused deletions can be spent this way. When $k > n$ the answer is false.

**Follow-ups:**

1. **Extend to k with code:** Start with the $O(n^2)$ table, because it is about ten lines and $n \le 500$ gives at most about 125,000 cells. Say that the greedy scan with two branches takes up to $2^k$ paths without a memo, and that many paths reach the same range. Then mention the $O(nk)$ method.
2. **Long string and small k:** The table would need about $5 \times 10^9$ cells for $n = 10^5$, so it is too slow. The $O(nk)$ method has at most 21 differences for $k = 10$, and each one scans at most about $n / 2$ pairs. That is roughly one million character comparisons.
3. **Return the index:** At the first mismatch, return `left` if skipping it leaves a palindrome, return `right` if skipping that one does, and otherwise report failure. Return a separate value such as `None` when there is no mismatch. The index may not be unique, as `"abca"` shows, so agree on which one to return.
4. **Insert or replace:** The fewest insertions equals the fewest deletions. Each deleted character can instead get an inserted mirror copy, and each inserted character can instead be handled by deleting its partner. Replacements are easier. Each mirrored pair that differs needs exactly one replacement, so count those pairs and compare the count with $k$.

**Pitfalls:**

- Trying only one side at the mismatch is wrong. In `"cuppucu"`, both `s[l+1] == s[r]` and `s[l] == s[r-1]` hold, but only skipping the right character works. Peeking one character ahead cannot decide.
- Restarting the check from the ends of the string after a skip is unnecessary, because the outer pairs already match.
- Continuing to skip after the second mismatch in the base problem allows too many deletions.
- A plain recursive version removes one or two characters per call. Python's default recursion limit is 1000, so a string of 100,000 characters would fail. All code here is iterative.
- Slicing and reversing the string is correct for the base problem, but it uses $O(n)$ extra space.
- `k = 0` must reduce to the plain palindrome check, and a negative `k` should be rejected.

**How to say it in the interview:**

1. "I will confirm that zero deletions are allowed and that every character counts."
2. "Trying every deletion takes quadratic time. I can do better because matching end characters can be paired safely."
3. "At the first mismatch, one of these two characters must go. I check both remaining ranges, so the total is linear time and constant space."
4. Write the code, and trace `"abca"`, `"abc"` and `"cuppucu"` by hand. One candidate reported that checking meant writing test cases and doing a spoken dry run.
5. "For k deletions, the choice repeats at each mismatch and ranges overlap. I store the fewest deletions for each range, which takes quadratic time."
6. "If the string is long and k is small, I only track the furthest progress for each split of deletions between left and right. That takes n times k." One candidate got stuck on this extension, solved the next question, and then asked to come back to it. The interviewer agreed, so ask in the same way if you get stuck.

**Practice plan:** One source suggests writing the one-deletion version in less than 5 minutes and then extending it to `k` with a memo. It names LeetCode 680 for the base problem and LeetCode 1216 for the k version. It also lists LeetCode 5, the longest palindromic substring, as a warm-up that uses a different algorithm.

**A note on dynamic programming:** One candidate had heard that Meta avoids dynamic programming, so the candidate first looked for a depth-first search. The candidate later asked whether a table was allowed, and the interviewer agreed. Ask this question early, because the table is a short and correct answer for the k version.
