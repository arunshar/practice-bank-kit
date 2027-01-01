# g059 solution: path counting in a character-labeled tree for every prefix

**Clarifying questions:**

- Do a path and its reverse count as two paths? The statement says yes, so I count directed paths.
- Does a single node count as a path for k = 1? I assume yes.
- Is the graph always a tree, or can it have cycles? Cycles change the problem a lot.
- Do you want counts only, or the paths themselves?
- How large can n and len(s) get? The stated limits are 2000 each.
- What should I return when s is empty, or when a prefix is longer than n?

**Brute force:**

List every ordered sequence of distinct nodes with at most len(s) nodes. Keep a sequence when each consecutive pair is an edge and its letters spell a prefix of s. This costs about $O(n^{\min(n, m)})$ time, where $m = \text{len}(s)$, so it only works on tiny inputs. A better simple version runs an unpruned DFS from every node and checks the string at each step. That costs $\Theta(n^2 \cdot m)$ time when it compares strings, which is too slow at the limits.

**Optimal approach:**

Run a DFS from every node whose letter equals s[0]. The DFS extends a path only when the next node's letter equals the next character of s. Each time the DFS reaches depth k, it adds one to ans[k-1].

The key insight is that a tree has exactly one simple path between any two nodes. So a walk that never steps straight back to the node it just came from can never revisit a node. The DFS only needs to remember the parent, and it needs no visited set.

The pruning keeps the work small. The DFS never explores a path once its letters stop matching s. It also stops at depth m. I use an explicit stack so a path graph with 2000 nodes does not hit Python's recursion limit.

**Why it is optimal:**

From a fixed start, the DFS reaches each other node at most once, because each node has one path back to the start. So the DFS visits at most $n$ states per start and at most $n^2$ states in total. Each state scans its neighbor list, and the sum of all degrees is $2(n-1)$, so the total work is $O(n^2)$.

The DFS visits only matching paths, so its work is proportional to the number of matching paths plus the neighbor checks around them. An algorithm that enumerates matches cannot do better than touching each match once. On an all-"a" path graph with s = "a" repeated n times, there are $\Theta(n^2)$ matches. At these limits $n^2 = 4{,}000{,}000$, which runs in well under a second. Any algorithm must also read the input, so $\Omega(n + m)$ is a hard floor. Beating $O(n^2)$ on adversarial inputs needs counting without enumeration, which I cover in follow-up 3.

**Complexity:**

- **Time:** $O(n + m + W)$, where $W$ adds up the degree of the end node over every matching path with fewer than $m$ nodes. Matching limits which paths are extended, but each extended path still scans all neighbors of its end node. A star can therefore cost $\Theta(n^2)$ even when each start has only two matching states. Since $W \le 2n^2$, the worst case is $O(n^2 + m)$.
- **Space:** $O(n + m)$ for the adjacency list, the answer array and the stack.

**Variants:**

1. **Undirected counting:** For k = 1, nothing changes. For k >= 2, the reverse of a matching path reads the reversed prefix. The reverse also matches exactly when s[:k] is a palindrome. So the undirected count is half the directed count when s[:k] is a palindrome, and it equals the directed count otherwise. The code is `count_prefix_paths_undirected`.
2. **General graph, walks:** Repeated nodes are allowed, so a layer DP works. Let ways[v] be the number of walks spelling s[:k] that end at v. The next layer pushes ways[v] to each neighbor whose letter is s[k]. This costs $O(m \cdot (n + E))$ time. It uses $O(n + E)$ space for the adjacency list and $O(n + m)$ space for the counts and the answer. The code is `count_prefix_walks`.
3. **General graph, simple paths:** Counting simple paths in a general graph is #P-hard, so no polynomial method is known. Backtracking with a visited array is the honest answer, and the letter pruning helps a lot in practice. The code is `count_prefix_paths_general_graph`.
4. **Only the full string:** Run the same DFS and return ans[m-1]. A useful early exit is to skip any start whose letter is not s[0]. If the interviewer cares about long s, mention the centroid idea from follow-up 3.

The file also has `count_prefix_paths_edge_dp`. It is the tree version of the walk DP, with the state (previous node, current node) so it never steps back. It gives the same answer and serves as a cross-check.

**Follow-ups:**

1. **Complexity:** Each start reaches each node at most once, so the total is $O(n^2)$, independent of m. With varied letters the pruning makes it close to $O(n)$ in practice.
2. **Recursion limit:** I push (node, parent, depth) tuples onto an explicit stack. Order does not matter because I only count, so a plain LIFO stack works.
3. **Scaling to 100,000:** The $O(n^2)$ worst case becomes too slow. The DFS is still fine when letters are varied, because it is output-sensitive. For adversarial inputs, I would use centroid decomposition. Every path either passes through the centroid c or lies inside one child component. A path through c splits into an upward part v to c and a downward part c to w. The upward part must equal s[:a] for some a, and I can test that with a rolling hash. The downward part must equal s[a : a + d] for that same a, which I can also test with hashes of s. Grouping these pairs efficiently is the hard part, and it is beyond a 45-minute phone screen. I would state the idea, note that the decomposition has $O(\log n)$ levels, and say the pair matching needs more care.
4. **Returning the paths:** Keep the current path on the stack and copy it at each match. The cost becomes $O(\text{total length of all matching paths})$, which is at most $O(n^2 \cdot \min(n, m))$. An all-"a" path graph with $m = n$ reaches $\Theta(n^3)$, so I would stream them instead of storing them.
5. **Why trees help:** A tree has one simple path between any pair of nodes. So "do not go back to the parent" is enough to keep paths simple. In a graph with cycles, a walk can return to a node by a different route, and then I need a visited set and backtracking.

**Pitfalls:**

- **Stepping back:** Forgetting the parent check counts walks such as 0-1-0. Example 2 catches this, because the correct answer for "aaa" is 0.
- **Double counting single nodes:** A single node is one path, not two, even though "reverse" sounds like it doubles everything.
- **Undirected halving:** Halving only applies when the prefix is a palindrome and k >= 2.
- **Recursion depth:** A recursive DFS on a 2000-node path graph can exceed Python's default limit of 1000.
- **Off-by-one in depth:** Depth counts nodes, so a path with k nodes updates ans[k-1].
- **Long prefixes:** Prefixes longer than n must stay 0. The DFS naturally never reaches them.
- **The reported example:** The printed labels "toreorteeo" do not match the printed output "2 2 1 1 0" or the printed path lists. For example, node 8 is "e" in that string, yet the report calls it a "t" path. The printed input really gives [2, 1, 0, 0, 0]. The labels "roteoreoto" give [2, 2, 1, 1, 0] and agree with every listed path except [0] and [0,2], which contradict the report's own "tre" path [2,0,3]. The tests check both facts, and I did not bend the code to fit the misprint.

**How to say it in the interview:**

1. "I will confirm that reversed paths count twice and that a single node counts for k = 1. I will also ask whether the graph is always a tree."
2. "Brute force lists every node sequence, which is exponential. I can do much better because a tree has one simple path between any two nodes."
3. "I run a DFS from each node that matches s[0]. I only step to a neighbor when its letter matches the next character, and I never step back to the parent, so every walk is a simple path."
4. "Each time I reach depth k, I add one to ans[k-1]. I use an explicit stack so a long chain does not overflow recursion."
5. "Each start reaches each node at most once, so the total is O(n^2), which is four million steps at the limits. Space is O(n + m)."
6. "If the graph had cycles, I would need a visited set and backtracking for simple paths, or a layer DP if walks are allowed."
