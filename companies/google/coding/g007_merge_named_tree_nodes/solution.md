# g007 solution: Merge two named trees under merge rules

**Clarifying questions:**

- Do the two roots always merge, even when their names differ? (Assumed yes.)
- Can siblings share a name? If they can, does each `t1` child take the leftmost unmatched `t2` child with that name? (Assumed yes.)
- Should the output be a new tree, or may I mutate `t1`? Must copied subtrees be deep copies? (Assumed a new tree with deep copies.)
- How deep can a tree get? A single path of 100,000 nodes rules out plain recursion in Python.
- Is name matching exact and case-sensitive? (Assumed yes.)
- Do I write the JSON parser and printer, or only the merge? (I write the merge and an iterative printer.)

**Brute force:** Recurse over each merged pair. For each `t1` child, scan the `t2` children from the left and take the first unmatched one with the same name. A level with $k_1$ and $k_2$ children costs $O(k_1 \cdot k_2)$. A single level with $n$ same-named children on each side therefore costs $O(n^2)$, and the recursion overflows on a deep path.

**Optimal approach:** Process merged pairs with an explicit stack. For each pair, build a hash map from a name to a queue of the indices of the `t2` children with that name, in left-to-right order. The front of each queue is always the leftmost unmatched child with that name, so a lookup and a pop cost $O(1)$. Walk the `t1` children in order. A hit creates an output node with the `t1` name and the `t2` value and pushes the pair on the stack. A miss deep-copies the `t1` child. Afterward, a boolean array marks which `t2` children were used, and the unused ones are deep-copied onto the end in order.

The key insight is that "leftmost unmatched with the same name" is a first-in, first-out rule per name. A queue per name answers it exactly, and a plain dictionary from name to a single node cannot.

**Why it is optimal:** The output contains every node of the merged tree, and it can have up to $n_1 + n_2$ nodes, for example when no names match. Any algorithm must at least read both inputs and write the output, so $\Omega(n_1 + n_2)$ time is a lower bound. The approach spends $O(1)$ amortized work per input node, so it meets that bound.

**Complexity:** Time is $O(n_1 + n_2)$ in expectation, because of hashing. Space is $O(n_1 + n_2)$ for the output tree, plus $O(\max k)$ for the per-level maps and an explicit stack that holds at most $O(n_1)$ pending pairs. No call stack grows with depth.

**Variants:**

- **Unique sibling names:** The queue becomes a plain dict from name to the `t2` child, plus a set of matched names. The complexity stays $O(n_1 + n_2)$. See `merge_trees_unique`.
- **Per-name merge rules:** The merge takes a value function `rule(name, v1, v2)`, so `t2`, `t1`, `sum`, `max` and `min` only change one line. The `replace` rule copies the `t2` subtree and does not descend. The rule set is my reconstruction because the second report's exact rules were not recorded. See `merge_with_rules`.
- **Merge k trees:** Fold the two-tree merge from left to right. The cost is $O(k \cdot N)$ in the worst case, where $N$ is the total size, because each intermediate result is rebuilt. A single simultaneous pass is possible, but it needs an exact definition of matching across many trees, so ask the interviewer first. See `merge_many`.
- **In-place merge:** Overwrite values on matched `t1` nodes and append deep copies of unmatched `t2` children. Appending happens after the scan of the `t1` children, so the new nodes are never matched again. See `merge_in_place`.

**Follow-ups:**

1. **Deep trees:** Use an explicit stack of `(t1 node, t2 node, output node)` triples for the merge, and also for copying, building from dicts and printing. The standard `json.loads` raises `RecursionError` on a 100,000-deep line (checked on CPython 3.14), so `merge_json` parses with `loads_iterative`, a small explicit-stack parser. `to_json` is iterative for output, so the practice-page IO works end to end on a deep path.
2. **Complexity:** The merge is $O(n_1 + n_2)$ time and space, and it cannot be better because the output alone can have that many nodes.
3. **Why a dict is wrong:** With duplicate names, a dict keeps only one `t2` child per name. The second `t1` child with that name then either misses or matches the same `t2` node twice. Example 3 in `question.md` shows the right pairing.
4. **Streaming:** If both inputs arrive in pre-order with child counts, you still need random access to all `t2` children of a node before you place any `t1` child. You can buffer one sibling list of `t2` at a time and stream `t1`. Fully streaming both trees is not possible in general, because the last `t2` child can be the match for the first `t1` child.
5. **Testing:** Use the worked examples, then edge cases (single nodes, one side childless, all siblings with the same name, large integers, a 100,000-deep path, a 50,000-wide level). Add a seeded randomized test that compares against the quadratic brute force, and a check that the inputs are unchanged and share no nodes with the output.

**Pitfalls:**

- A dictionary from name to one node breaks on duplicate sibling names.
- Removing items from the front of a Python list is $O(k)$ each time, which quietly makes a level quadratic. Use `collections.deque`.
- Placing unmatched `t2` children in their original position is wrong. They go after all `t1` children.
- Sharing `t2` subtrees in the output means a later edit to the output also changes the input. Deep-copy or document the sharing.
- Recursion overflows on a deep path. Python's default limit is about 1,000 frames.
- The output name comes from `t1` and the value comes from `t2`. Swapping them is the most common slip when the statement is long.
- In the reported interview, the candidate misread the long statement and had to change the algorithm halfway. Restate the rules and walk one duplicate-name example before coding.

**How to say it in the interview:**

1. Restate the rules in one breath: name from `t1`, value from `t2`, `t1` order kept, leftmost unmatched same-name `t2` child, leftovers at the end. Confirm the root rule and whether names repeat.
2. Walk a small example with a duplicate name on the board, so the interviewer sees that the matching is first-in, first-out per name.
3. Give the brute force with its $O(k^2)$ per-level scan, then say that a queue per name drops each lookup to $O(1)$.
4. Point out that 100,000 nodes can form one long path, so I will use an explicit stack.
5. Code the stack loop, then trace Example 3 through it.
6. State $O(n_1 + n_2)$ time and space, explain the output-size lower bound, and offer the rules and in-place variants.
