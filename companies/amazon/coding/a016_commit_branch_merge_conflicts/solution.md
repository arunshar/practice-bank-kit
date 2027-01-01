# a016 solution: Merge two commit branches with the fewest priority conflicts

**Clarifying questions:**

- Do pairs inside one branch count? Example 1 says that they do, because `"zcd"` scores 2 and one of its pairs is `z` before `c`.
- Do two equal priorities conflict? I assume that they do not.
- Does a conflict need neighboring commits? It does not, because `z` conflicts with both letters in `"zab"`.
- Which characters can appear? I only compare characters, so my code does not depend on the alphabet.
- Do you want the count or the merge itself? The base problem asks for the count.

**Brute force:** Build every merge and count its conflicts. There are $\binom{n+m}{n}$ merges, and counting one by checking all pairs costs $O((n+m)^2)$. Two strings of length 1000 make this far too slow. It is still useful as a test oracle for short strings.

**Optimal approach:** The key insight is that the cost of the next commit depends only on how many commits each branch has already placed. The order in which they were placed does not matter.

1. Split the total into two parts. The order inside each branch is fixed, so the conflicts inside a branch are the same in every merge. Count them once with a merge sort. Only the conflicts between the branches depend on the merge.
2. Let $D[i][j]$ be the fewest cross-branch conflicts after placing the first $i$ commits of `primary` and the first $j$ commits of `secondary`.
3. The last placed commit is either `primary[i-1]` or `secondary[j-1]`. A commit placed last conflicts with every earlier commit of the other branch that is greater than it.

$$D[i][j] = \min\begin{cases} D[i-1][j] + \#\{t < j : secondary[t] > primary[i-1]\} \\ D[i][j-1] + \#\{t < i : primary[t] > secondary[j-1]\} \end{cases}$$

4. The base values are $D[i][0] = D[0][j] = 0$, because one branch alone has no cross-branch pair.
5. Both counts can be kept up to date during the scan. The first one is a running counter along the row. The second one is an array with one counter per secondary commit, and each new primary commit updates it. Each cell then costs $O(1)$.
6. The answer is $D[n][m]$ plus the conflicts inside each branch.

Here is the trace for `primary = "zc"` and `secondary = "d"`.

| i | j = 0 | j = 1 |
|---|---|---|
| 0 | 0 | 0 |
| 1 (`z`) | 0 | min(0 + 0, 0 + 1) = 0 |
| 2 (`c`) | 0 | min(0 + 1, 0 + 1) = 1 |

The pair `z`, `c` adds 1 inside `primary`, so the answer is $1 + 1 = 2$.

The source describes a close relative of this method. It keeps all conflicts in one table and precomputes, for each prefix and each distinct priority, how many characters are greater. That costs $O((n+m)A)$ extra time and space for $A$ distinct priorities. The running counters remove the dependence on $A$. Both versions give the same answer.

**Why it is optimal:** The recurrence is correct by induction on $i + j$. Every merge of two non-empty prefixes ends with the last commit of one of them. Removing that commit leaves a valid merge of the smaller prefixes, and the removed commit pays the same amount whatever that smaller merge looks like. The smaller merge should therefore be as cheap as possible. I do not have a proof that $O(nm)$ is the best possible time, so I would not claim it. It means about one million cell updates at the largest input size.

**Complexity:** Let $n$ and $m$ be the two lengths. The table costs $O(nm)$ time, and the two merge sorts cost $O(n \log n + m \log m)$. The table row takes $O(\min(n, m))$ space, and the sorts take $O(n + m)$. A merge of two branches of 1000 commits has $2000 \cdot 1999 / 2 = 1{,}999{,}000$ pairs, so no answer can exceed that number, and it fits in a 32-bit integer.

**Variants:** The source shows none, so these three are mine.

1. **Cross-branch conflicts only:** Return $D[n][m]$ and skip the two merge sorts. The base solution already calls this function.
2. **Return the merge:** Fill the table from the end, so that each cell holds the best cost of the commits that remain. The first commit taken pays for the smaller commits of the other branch that still have to come. Store one choice per cell, then walk forward from $(0, 0)$. A tie goes to `primary`. The walk goes forward, so the tie rule applies from the first commit on. Time is $O(nm)$, and the stored choices take $O(nm)$ space.
3. **Branches given as runs:** Treat each run as one item with a weight. If the branches have $r$ and $s$ runs, the table has $rs$ cells whatever the counts are. The simple count inside each branch adds $O((r + s)A)$.

The third variant needs a proof that some best merge never splits a run. Take a run of $c$ that is split, and take two neighboring pieces of it with sizes $w_1$ and $w_2$. Each piece is as long as possible, and a block $X$ from the other branch sits between them. Let $\alpha$ be the conflicts between one $c$ and $X$ when $c$ comes first, and let $\beta$ be the number when $X$ comes first. The split costs $w_1\alpha + w_2\beta$. Moving $X$ after both pieces costs $(w_1 + w_2)\alpha$, and moving it before both costs $(w_1 + w_2)\beta$. The split is a weighted average of those two, so one of the moves is at least as cheap. No other pair changes its order. Each move joins two pieces of a run. It creates no new split, because both pieces are as long as possible and $X$ stays whole. The number of pieces falls with every move, so repeating it ends with no split run.

**Follow-ups:** The source shows none, so these five are mine.

1. **Why not take the smaller next commit each time?** The rule sees only the front of each branch. For `"zaa"` and `"y"` it takes `y` first and gets `"yzaa"` with 4 conflicts. The best merge is `"zaay"` with 3. Placing `z` early costs one conflict with `y`, but it lets both `a` commits get ahead of `y`.
2. **How do you return the merge in less memory?** Use Hirschberg's divide-and-conquer idea. Compute the best cost to reach the middle row from the start, and the best cost from the middle row to the end. The column with the smallest sum lies on a best path, so recurse on the two halves. The table work stays $O(nm)$ and the row space is linear. The step costs come from per-letter prefix counts, which add $O((n+m)A)$ time and space.
3. **What changes with $k$ branches?** The state becomes one position per branch. There are $\prod_b (n_b + 1)$ states, and each one has up to $k$ possible last commits. This works for a few short branches. The number of states grows exponentially with $k$, so I would ask for the limits or discuss a heuristic for larger cases.
4. **What if a conflict costs the priority gap?** The recurrence stays the same, because the cost still depends only on the two prefixes. Each running total from step 5 belongs to one fixed commit, so it can add the gap where the code now adds 1. The conflicts inside each branch need the same change, and a direct $O(n^2)$ pair scan is enough at this size.
5. **How would you test it?** Compare it with all merges of short strings, and use a two-letter alphabet so that ties are common. Then swap the two arguments, which must not change the answer. Finally, count the conflicts of the returned merge at a larger size and compare that number with the answer.

**Pitfalls:**

- Adding only cross-branch pairs gives 1 on the first example, and the expected answer is 2.
- Using `>=` where the rule needs `>` makes equal priorities conflict.
- The counter for the current primary commit must be updated before the `secondary_last` option reads it, because that commit is already placed in that option.
- Recounting the greater characters in every cell makes the solution cubic.
- A recursive version with memoization can go about 2000 levels deep, and Python's default recursion limit is 1000.

**How to say it in the interview:**

1. "I will first confirm that pairs inside one branch count and that ties do not. The example with `zcd` confirms the first point."
2. "Trying every merge is exponential. Taking the smaller front commit is tempting, but `zaa` with `y` breaks it."
3. "The conflicts inside each branch never change, so I count them once. I only minimize the conflicts between the branches."
4. "My state is how many commits I have placed from each branch. The last commit pays one for each greater commit already placed from the other branch."
5. "I keep those counts as running totals, so each cell is constant time. The total is $O(nm)$ time with one row of memory."
6. "I will trace `zc` and `d` by hand, then describe a test against all merges of short strings."
