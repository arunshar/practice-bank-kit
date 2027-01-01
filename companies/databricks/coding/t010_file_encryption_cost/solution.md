# t010: solution

**Clarifying questions:**

- Does `N` count every file below the directory, or only the unencrypted ones? The second reading makes Part 2 almost trivial, so this question comes first.
- Do I return the cost only, or also the calls?
- Does the input use node objects or path strings? Does the count include unencrypted files?
- May I call the root directory itself? Can directories be empty?
- How deep can the tree be, and can links make it something other than a tree?

**Brute force:** Try every subset of calls and keep the cheapest subset that covers every unencrypted file. A tree with $n$ nodes has $2^n$ subsets, so the time is at least $2^n$. The test file uses this method on small trees as an independent check.

**Optimal approach:** Part 1 walks the tree and adds up two counters.

Part 2 uses one observation. For the unencrypted files below a directory $d$, there are only two useful choices.

1. Call `encrypt_directory(d)`. This one call finishes the whole subtree, and it costs $T_{req} + total(d) \cdot T_{file}$.
2. Do not call `d`. Each child is then a separate problem, and the costs add up.

This gives a dynamic program on the tree:

$$
best(d) = \begin{cases} 0 & \text{if } d \text{ has no unencrypted file} \\ \min\left(T_{req} + total(d)\,T_{file},\ \sum_{c \in children(d)} best(c)\right) & \text{otherwise} \end{cases}
$$

An unencrypted file has $best = T_{req} + T_{file}$, and an encrypted file has $best = 0$. Children are solved before their parent, so one pass can carry `total`, `unencrypted` and `best` upward together.

This short recursive version is enough for a whiteboard. It fails near 1000 levels in Python, so `solution.py` uses a loop.

```python
def min_encryption_time(root, t_req, t_file):
    def solve(node):  # returns (total files, unencrypted files, best cost)
        if isinstance(node, FileNode):
            return (1, 0, 0) if node.is_encrypted else (1, 1, t_req + t_file)
        total = unencrypted = split = 0
        for child in node.children:
            t, u, b = solve(child)
            total, unencrypted, split = total + t, unencrypted + u, split + b
        if unencrypted == 0:
            return total, 0, 0
        return total, unencrypted, min(t_req + total * t_file, split)
    return solve(root)[2]
```

**Why it is optimal:** Take any cheapest set of calls. If one call lies inside a directory that is also called, remove the inner call. Coverage stays the same and the cost does not rise, because no call has a negative cost. So some cheapest set has no nested calls. Look at a directory $d$ that no higher call covers.

- If the set calls $d$, it needs nothing else below $d$, and the cost is the first choice.
- If the set does not call $d$, every call below $d$ lies inside exactly one child. The children do not affect each other, so each child's part must be cheapest for that child. The cost is the second choice.

Induction from the leaves upward shows that $best(root)$ is the minimum.

The running time also cannot be improved beyond a constant factor. If an algorithm skips a file's flag, that flag could be either value, and both the count and the cost can depend on it. If it skips a directory's child list, unseen files could be there. So a correct algorithm must read the whole tree in the worst case, which is $\Omega(n)$.

**Complexity:** Let $n$ be the number of nodes, including empty directories, and let $h$ be the height. Both parts take $O(n)$ time. The recursive version uses $O(h)$ stack space for both parts, because it returns three numbers and stores no table. The code in `solution.py` uses $O(n)$ space, because it stores the nodes in a list and checks for repeated nodes.

**Quick check for a flat directory:** Let a directory hold $t$ files, of which $u$ are unencrypted. The directory call is strictly cheaper when $(u - 1)\,T_{req} > (t - u)\,T_{file}$. The left side is the request cost saved, and the right side is the work wasted on encrypted files.

**One slip in the source:** The page says that both choices give 0 for an empty directory. The directory call would really cost $T_{req}$. The answer is still 0, because the check for zero unencrypted files runs first and the sum over no children is 0.

**Variants:**

1. **Return the calls:** Mark each node where the first choice wins, and mark each unencrypted file. Then walk from the root and take the first marked node on each path. A tie goes to the directory. This rule gives the fewest calls among all cheapest plans, because one directory call replaces at least one call below it. The claim needs exact costs. With floats and $T_{req}=0$, ten files at 0.1 each add up to slightly less than `10 * 0.1`, so a true tie can look like a win for the file calls. The time stays $O(n)$.
2. **Path strings:** The two functions need different methods.
   - **Count:** Turn the directory into a prefix that ends with `/`, and count the encrypted paths that start with it. The final `/` stops `/a` from matching `/ab/x`. The time is $O(L + D)$, where $L$ is the total length of the paths and $D$ is the length of the directory string.
   - **Cost:** Split each path, build the same tree of nodes, and run the same dynamic program. The dictionary key is the parent node plus the child name. A key made of the whole path prefix would copy long strings again and again on deep paths. The expected time is $O(L)$.
3. **N counts only unencrypted files:** Let $u$ be the number of unencrypted files in the tree. If $u = 0$, the answer is 0. Otherwise some call is needed, so $T_{req}$ is paid at least once, and each of the $u$ files is charged at least once. One call on the root costs exactly $T_{req} + u\,T_{file}$, so it meets this lower bound.

**Follow-ups:** (these are practice questions of my own)

1. **Deep trees:** Replace recursion with an explicit stack. `solution.py` lists each parent before its children and then loops over the list backward. Every child is finished before its parent is read. The tests use 20,000 nested directories.
2. **Many count queries on one path list:** Add each encrypted file to a counter for every directory above it. A tree of dictionaries keyed by name does this in $O(L)$ expected time. A query then costs only the length of its directory string. The simple scan is better for a single query.
3. **Files that change state:** Store `total`, `unencrypted`, the sum of the children's costs, and `best` at every directory, plus a link to the parent. When one file changes, walk up to the root. At each ancestor, replace the child's old cost with its new cost and recompute the minimum. One update costs $O(h)$. The walk can stop early once `best`, `total` and `unencrypted` are all unchanged at a node. A flag change always changes `unencrypted` above the file, so in that case the walk reaches the root.
4. **Parallel calls:** The goal changes from a sum to the time of the last call to finish. With unlimited workers and at least one unencrypted file, separate file calls finish in $T_{req} + T_{file}$. No nonempty plan can beat that, because every useful call handles at least one file. With $k$ workers, choosing the calls also becomes a scheduling problem. Assigning jobs of fixed, different lengths to workers is already NP-hard in general. I would start with the cheapest plan, split its largest calls, and give the longest remaining call to the first free worker.
5. **A real file system:** Files can appear or change after the plan is made, so I would scan again after the run and repeat until nothing is unencrypted. The calls should be safe to retry, because a directory call can fail halfway. Symbolic links can create cycles or lead outside the tree, so I would not follow them. I would also measure `T_req` and `T_file`, because the real cost depends on file size.

**Pitfalls:**

- Do not charge $T_{req}$ for a directory that is empty or fully encrypted.
- Do not count `N` as direct children only, or as unencrypted files only.
- Do not compare the directory call with separate file calls only. Compare it with the best mixed plan of the children, as Example 4 shows.
- Do not recount the subtree at every directory. That costs $O(n \cdot h)$, which is quadratic on a deep chain.
- Do not use a plain prefix test on paths, because it counts `/ab/x` under `/a`.
- Return the pair in Part 1 in the right order. The encrypted count comes first.

**How to say it in the interview:**

1. "First I want to confirm that a directory call charges for every file below it, including the encrypted ones."
2. "Part 1 is a tree walk with two counters. I will write it quickly so that we have time for Part 2."
3. "At each directory I either make one call for everything below it, or I skip it and solve each child separately. I take the cheaper choice."
4. "If nothing below a directory is unencrypted, the cost is 0, so I never pay a request charge for nothing."
5. "Each node returns its file count, its unencrypted count and its best cost, so one pass takes linear time. We must read every file anyway."
6. "I will test the mixed example, where the answer is 16, then an empty directory and a tie. For very deep trees I would replace the recursion with a loop."
