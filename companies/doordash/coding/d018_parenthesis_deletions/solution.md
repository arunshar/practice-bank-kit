# d018: Fewest deletions for valid parentheses, solution

**Clarifying questions:**

1. Can the string hold anything besides `(` and `)`? The prompt says no, so I raise an error for other characters.
2. Is the empty string valid? I say yes, so an empty input needs zero deletions.
3. Do you want the count, the positions, or the repaired string? I start with the count, because it needs the least memory.
4. If several sets of positions are smallest, does it matter which one I return? I state one fixed rule so that tests can check it.

**Brute force:** Try every set of positions, from the smallest size up, and stop at the first set that leaves a valid string. There are $2^n$ sets and each check costs $O(n)$. The total is $O(n \cdot 2^n)$ time and $O(n)$ extra space.

**Optimal approach:** Scan from left to right and keep one number, the count of `(` that are still waiting for a partner.

- A `(` adds one to the waiting count.
- A `)` uses one waiting `(` when there is one.
- A `)` with nothing waiting has no possible partner before it, so it costs one deletion.
- At the end, each `(` that is still waiting costs one deletion.

The key insight is that all `(` are alike. A `)` only needs to know that some earlier `(` is free, so a count is enough.

**Why it is optimal:** Let $a$ be the number of stray `)` and $b$ the number of `(` left waiting. The scan deletes $a + b$ characters, and I show that nobody can delete fewer.

1. **Split the string:** Cut it right after the last stray `)`. Call the left part $P$ and the right part $S$. If there is no stray `)`, then $P$ is empty.
2. **Left part:** Nothing is waiting at the cut, so every `(` in $P$ was paired inside $P$. This means $P$ has exactly $a$ more `)` than `(`. The start of a valid string never has more `)` than `(`, so at least $a$ deletions must fall in $P$.
3. **Right part:** $S$ has no stray `)`, so it has exactly $b$ more `(` than `)`. The end of a valid string never has more `(` than `)`, so at least $b$ deletions must fall in $S$.
4. **Total:** $P$ and $S$ do not overlap, so at least $a + b$ deletions are needed. The scan reaches this number, and the pairs that it keeps form a valid string.

The time is also the best possible in the worst case. Take a valid string and suppose that an algorithm skips one character. Flipping that character makes the numbers of `(` and `)` unequal, so the answer changes from 0 to something positive. The algorithm would not notice, so it must read all $n$ characters.

**Complexity:** The count takes $O(n)$ time and $O(1)$ extra space. The positions take $O(n)$ time and $O(n)$ space, because the stack can hold every character.

**Variants:**

1. **Three kinds of brackets:** One counter is no longer enough, because the kind of the waiting bracket matters. A plain stack scan also fails. Both `"([)"` and `"([)])"` start with the same three characters, and both need one deletion. The first string must lose its `[`, and the second must lose its first `)`. A scan that has seen only those three characters cannot know which one to delete.
   - **Method:** Use a table over slices. Let `best[i][j]` be the answer for `text[i:j]`. Either delete `text[i]`, or pair it with a matching closer at position `m`. The second choice costs `best[i+1][m] + best[m+1][j]`.
   - **Why it covers everything:** In a smallest solution, the first character is either deleted or kept with one partner. Pairs do not cross, so the inside and the outside are separate problems.
   - **Cost:** It takes $O(n^3)$ time and $O(n^2)$ space. This is fine for a few hundred characters and too slow for a very long string.

**Follow-ups:**

1. **Positions as well as the count:** Replace the counter with a stack of the positions of waiting `(`. Record a stray `)` as soon as you meet it. The answer is the stray `)` positions followed by the stack. No sort is needed, because the stack is empty whenever a stray `)` is found. Every `(` left at the end therefore sits to the right of every stray `)`.
2. **Does the count need to remember single characters?** No. It keeps two integers, the waiting count and the deletion count. The past matters only through how many `(` are free. Which ones they are changes the positions and never the count.
3. **Which set, and all sets:** The count of each character is fixed, because the proof above forces exactly $a$ deletions of `)` in $P$ and $b$ deletions of `(` in $S$. My rule deletes the latest `)` and the earliest `(` that work, and this is what the stack gives. To list all the sets, use backtracking with the budgets $a$ and $b$ and the running balance as pruning. The number of sets can grow exponentially, so I would ask whether one is enough.
4. **Positions with constant extra memory:** Make two counter scans. The forward scan reports each `)` with no waiting `(`. The backward scan swaps the roles and reports each `(` with no waiting `)`. The backward scan needs random access, so it does not work on a one-way stream. The test file uses this method as a cross-check.
5. **Chunks or many machines:** For one stream, keep the two integers between chunks. For many machines, reduce each chunk to a pair $(a, b)$ of stray `)` and waiting `(`. Two neighbors $(a_1, b_1)$ and $(a_2, b_2)$ pair up $m = \min(b_1, a_2)$ characters. They combine into $(a_1 + a_2 - m,\; b_1 + b_2 - m)$. This rule is associative, so the chunks can be merged in a tree as long as their order is kept.
6. **Insertions allowed:** The smallest number of edits stays the same. Adding a partner fixes one stray character, just as deleting it does. One insertion or deletion changes $a + b$ by at most one, so fewer edits cannot reach zero.

**Pitfalls:**

- Comparing the totals of `(` and `)` misses the order. The string `")("` has equal totals and still needs two deletions.
- Letting the waiting count go below zero lets a later `(` cancel an earlier `)`, and this is wrong.
- The waiting `(` at the end are easy to forget.
- Deleting positions from the string one at a time shifts the later indices. Build the new string in one pass.
- Repeated string slicing makes the repair $O(n^2)$.

**How to say it in the interview:**

1. "I will confirm that only the two characters appear and that the empty string counts as valid."
2. "A close needs an earlier open that is free. I only need to know how many are free, so I keep one counter."
3. "A close with no free open must cost a deletion, and so must each open that is left at the end."
4. "I will trace `)(()())(`. The first close is stray, the middle pairs up, and the last open is left, so the answer is 2."
5. "This takes linear time and constant space. For the proof, I cut the string after the last stray close and count what each side must lose."
6. "For positions, I store the indices of the free opens on a stack and join them with the stray closes. I would test leading closes, trailing opens, a balanced string and an empty string."
