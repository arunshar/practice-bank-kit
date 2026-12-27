# q001: Solution

Below, $N$ is the number of lines, $C$ is the number of characters in the input, $D$ is the largest depth, and $P$ is the number of distinct paths.

**Clarifying questions:**

- How do I break a tie? I have seen first to reach the count, deeper, shallower and lexicographic versions.
- Does each enter count only the full path, or also every prefix? Here it counts only the full path.
- Is the log well formed, and may calls still be open at the end?
- Is the space after the arrow always present?
- For threads, do you want one answer for each ID or one answer over all threads?
- How deep can the calls go? This decides whether plain strings are good enough.

**Brute force:** Keep a stack of names. On each enter, join the whole stack into a string and append it to a list. At the end, count each distinct path by scanning the list, and compare the paths by the tie rule. Building the strings takes $O(ND)$ name copies. Counting by repeated scans takes $O(PN)$ path comparisons. The tests use this method as the reference.

**Simple approach, good enough for most rounds:** Keep a stack of path strings and a dictionary of counts. On enter, the new path is the top string plus `->` and the name. Then add one to its count and compare it with the best path so far. On return, pop. This takes time proportional to the total length of all the path strings. With a bounded depth that is close to linear.

It breaks on a deep trace. With 100,000 nested calls to a one-letter function, the path at depth $d$ has $3d - 2$ characters. All the paths together have about $1.5 \times 10^{10}$ characters.

**Optimal approach:** Store each path once, as a node in a trie (a tree in which each edge adds one name). The key insight is that a new path differs from the active path by one name only. The active path is one node, so the state of a thread is a single node ID.

1. **Enter:** Look up the child of the active node with this name, and create it if it is missing. Add one to its count and make it active.
2. **Compare:** Replace the best node only when the new count is larger. In Part 2, also replace it when the count is equal and the depth is larger.
3. **Return:** Check that the name matches the active node, and move to its parent. The parent links do the work of the stack.
4. **End:** Walk from the best node up to the root once, and join the names.

**Why the online comparison gives the right tie:** Give each enter event the key (count, depth), or the count alone in Part 1. The code keeps the first event with the largest key, because it replaces the best only on a strictly larger key. In Part 1 the largest key is the top count $M$, and the first event with key $M$ belongs to the path that reached $M$ first. In Part 2 the largest key is $M$ with the largest depth among the paths that have count $M$. The first event with that key belongs to the path that reached $M$ first at that depth.

**Dry run:** This is Example 7 from the question.

| line | count after it | best |
|---|---|---|
| `-> A` | A 1 | A with 1 |
| `-> B` | B 1 | A with 1, because the counts are equal |
| `-> B` | B 2 | B with 2 |
| `-> A` | A 2 | B with 2, because the counts are equal |

**Why it is optimal:** Each line needs constant dictionary work plus the reading of its own characters. A linear number of lines must also be read in the worst case. Take $k$ calls of `A` followed by $k$ calls of `B`, where each call returns before the next one starts. The answer in Part 1 is `A`. If a program skips both lines of some `A` call, that call could be a call of `B`. Then `B` has $k + 1$ calls and the answer changes. So a correct program reads at least $k = N/4$ lines, and no method is faster than linear in $N$.

**Complexity:** The time is expected $O(C)$, and it does not depend on the depth. The space is $O(P + C_P)$, where $C_P$ is the total length of the last names of the distinct paths. That is at most $O(C)$. The path string is built once.

**Variants:**

- **Count and shallower tie:** The best node already holds its count. The shallower rule changes one comparison sign.
- **Longest call stack:** Keep the first node with the largest depth. The counts are not needed.
- **Most frequent function for each ID:** Count names in one dictionary for each ID. The stack only checks the returns.
- **Most called function overall:** Count each enter and choose the winner after the scan. The online rule is wrong here. For the calls A, B, B, A, both functions have 2 calls, and `B` reaches 2 first. The rule asks for the earliest first enter, so the answer is `A`. A Python dictionary keeps insertion order, and `max` returns the first maximum.
- **START and END form, one thread:** The counting is the same, but the winner is chosen at the end. Scan the nodes from the newest to the oldest. A child is newer than its parent, so each subtree is finished before its parent is read. Each node remembers its smallest-named child whose subtree holds a top count. Then walk down from the root and stop at the first node with the top count. This takes $O(P)$ steps and one name comparison for each node. No full paths are compared.
- **START and END form, many threads:** All threads share one trie, so equal paths add up. Each thread keeps its own active node. This version returns one answer, while Part 3 returns one for each ID.

The order of names and the order of joined strings agree when names use only letters, digits and underscores, because `-` comes before all of these characters. They can differ for other names. For example, the string `a!` comes before `a->b`, but the name `a` comes before `a!`.

**Follow-ups:**

1. **Reuse in Part 3:** Put the state of one thread in a class with `enter`, `exit` and `best_path`. Part 3 is then a parser plus a dictionary from ID to tracker. The tie rule is an argument of the class, so Parts 1 and 2 share it too.
2. **Full strings or a trie:** I would ask about the depth. With a small bound, I would write the string version first because it is short and easy to check. I would then describe the trie, and write it if the depth can be large. The reports do not say that the trie is required.
3. **One shared stack:** After t1 enters `main`, t2 enters `worker` and t1 enters `parse`, a shared stack gives `main->worker->parse`. The true path is `main->parse`. Returns from different threads would also fail the match check.
4. **Missing returns:** I would agree on a policy first. A strict parser raises an error, as this code does. A tolerant one can pop until it finds the named function, and count how many calls it closed. If the name is not on the stack, it skips the line and reports it. A crashed thread leaves open calls, and these do no harm because counting happens on enter.
5. **Many machines:** Split the log by thread ID, because each thread needs all its lines in order. For one answer per ID, each machine finishes alone. For one global answer, each machine sends its paths with their counts, and a second step adds the counts by path. The "first to reach the count" rule needs a global order of events, so I would ask for a tie rule that depends only on the path.
6. **Top $k$ paths:** Keep the counts for all nodes, and select the $k$ best at the end with a heap of size $k$. This takes $O(P \log k)$ comparisons. The first-to-reach rule also needs the index of the last enter for each node, because that is when a path reached its final count.

**Pitfalls:**

- Sorting the final counts loses the "first to reach" rule. Sorting by first appearance is also wrong, as Example 7 shows.
- Using `>=` in the comparison lets a later path win a tie.
- Counting on return, or counting every prefix on enter, gives wrong counts.
- Splitting a line on spaces fails for `->main`.
- In Python, `\d` and `str.isdigit` accept digits from other scripts, and `$` accepts a trailing newline. The code uses `[0-9]` with `fullmatch`.
- A recursive walk over the tree fails on deep traces, because the default recursion limit is 1000. The code uses loops only.
- Time is short. One candidate reported solving two parts and running out of time before the third, so keep the first version small.
- Hidden tests may decide this round, so repeat the signature and the tie rule aloud before coding.

**How to say it in the interview:**

1. "Each enter counts the full path from the root once, and returns count nothing. Let me confirm the tie rule and the line format."
2. "The active calls form a stack. I keep the path of each open call, a count for each path, and the best path so far."
3. "I update the best only on a strictly larger count. This gives the tie to the path that got there first, with no sort at the end."
4. "For the second part, I add one comparison on depth. I will put this state in a small tracker class, because threads will need one each."
5. "For threads, I keep a dictionary from ID to tracker. The lines can interleave because no state is shared."
6. "The cost is the total length of the paths. If the depth is large, I store paths in a trie, and the cost becomes linear in the input."
