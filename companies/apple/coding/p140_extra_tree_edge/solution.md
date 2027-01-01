# p140: Find the one extra edge that stops a graph from being a tree

**Clarifying questions:**

- Is the input promised to be a tree plus exactly one edge? Yes, so the graph is connected and has as many edges as nodes.
- Can an edge repeat, or join a node to itself? No.
- If several edges qualify, which one do you want? The one that stands last in the list.
- Are the edges undirected? Yes. The directed version is a harder question, so I ask early.

**Brute force:** Try the edges from last to first. Remove one edge, and search the graph to see whether all $n$ nodes are still connected. The $n-1$ remaining edges form a tree exactly when they connect all nodes. Each search takes $O(n)$ time, so the total is $O(n^2)$ time and $O(n)$ space. With $n = 1000$ this is fast enough, and it is a good oracle for tests.

**Optimal approach:** Add the edges in input order, and keep track of which nodes are already connected. Return the first edge whose two ends are already connected.

The key insight is that the graph has exactly one cycle, and only its edges qualify. Removing an edge outside the cycle disconnects the graph. Removing any cycle edge leaves it connected with $n-1$ edges, which is a tree.

While the cycle still misses an edge, the edges so far contain no cycle, so every new edge joins two separate parts. The cycle edge that comes last in the input is therefore the first edge that finds its ends already connected. That is the edge the question asks for.

Union-find answers the question "are these two nodes connected?" quickly:

1. Every node starts as its own parent.
2. For each edge, follow parents from both ends to their roots.
3. If the roots are equal, return this edge.
4. If not, attach the root of the smaller group under the root of the larger one.

Here is the run on `[[1,2],[2,3],[3,4],[1,4],[1,5]]`:

| Edge | Groups before | Result |
|---|---|---|
| `[1,2]` | {1} {2} {3} {4} {5} | join |
| `[2,3]` | {1,2} {3} {4} {5} | join |
| `[3,4]` | {1,2,3} {4} {5} | join |
| `[1,4]` | {1,2,3,4} {5} | same group, so return `[1,4]` |

This short version trusts the input, and it is the one to write in the interview. I tested it against the examples and against `solution.py`.

```python
def find_extra_edge(edges):
    parent = list(range(len(edges) + 1))
    size = [1] * (len(edges) + 1)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in edges:
        ra, rb = find(a), find(b)
        if ra == rb:
            return [a, b]
        if size[ra] < size[rb]:
            ra, rb = rb, ra
        parent[rb] = ra
        size[ra] += size[rb]
```

The version in `solution.py` reads all edges, because it also checks the promise. With $n$ edges on $n$ nodes, exactly one flagged edge means $n-1$ successful joins. That makes the graph connected with one cycle.

**Why it is optimal:** Any correct deterministic algorithm must read at least $n-1$ of the $n$ edges in the worst case, for $n \ge 5$. Take a graph that is one big cycle, where the answer is the last edge in the list. Suppose the algorithm skips some other edge.

- The edges it did read form a path through all $n$ nodes, and the last edge of the list lies on that path.
- This edge splits the path into two sides with $n$ nodes in total. For $n \ge 5$, one side has at least 3 nodes.
- The skipped edge could join the first and last node of that side. The cycle would then miss the last edge of the list, so the answer would be different.

The time is therefore $\Omega(n)$. Union-find takes $O(n\,\alpha(n))$, which is within the very small factor $\alpha(n)$ of that bound. A depth-first search removes even this factor, as follow-up 2 shows.

**Complexity:** Let $n$ be the number of edges, which equals the number of nodes. The function $\alpha$ is the inverse Ackermann function, and it stays below 5 for any practical size.

| Function | Time | Extra space |
|---|---|---|
| short version above | $O(n\,\alpha(n))$ | $O(n)$ |
| `find_extra_edge` | $O(n\,\alpha(n))$ expected | $O(n)$ |
| `find_removable_edges` | $O(n\,\alpha(n))$ expected | $O(n)$ |
| `LinkMonitor.add` | $O(\alpha(m))$ amortized and expected, for $m$ machines so far | $O(m + x)$ in total for $x$ extra links |
| `LinkMonitor.extra_links` | $O(x)$ | $O(x)$ |
| `find_extra_directed_edge` | $O(n\,\alpha(n))$ expected | $O(n)$ |

The word "expected" comes from hash tables. The three edge-list functions use a set to reject repeated pairs, and `LinkMonitor` uses dictionaries. All functions use loops, so Python's recursion limit does not matter.

**Variants:**

- **A, every answer:** Remove nodes with one edge again and again, like peeling leaves from a tree. The cycle is what remains. An edge qualifies when both of its ends remain. No remaining pair has an edge outside the cycle, because that edge would create a second cycle.
- **B, links over time:** Keep the union-find state between calls, in dictionaries so that any name works. Unlike the base function, it continues after the first extra link.
- **C, directed edges:** In a tree that points away from a root, every node except the root has exactly one parent. There are two cases.
  1. Some node has two parents. Only one of these two edges can be the answer. Test the later one first, and then the earlier one.
  2. Every node has one parent. The extra edge points at the old root, so the graph has a directed cycle. The first edge that union-find flags is the last edge of that cycle, and it is the answer.

  The test removes the edge. It then checks that no node has two parents and that no other edge closes a cycle. The $n-1$ edges that are left then connect all nodes. Example: in `[[2,1],[3,1],[4,2],[1,4]]` node 1 has the parents 2 and 3. Without `[3,1]`, the edges 2→1, 1→4 and 4→2 still form a cycle. So the answer is `[2,1]`.

**Follow-ups:**

1. **Why the result is the last valid edge:** The method stops at the first edge that it flags. An edge is flagged only when it completes a cycle with earlier edges. The graph has one cycle, so this happens once, at the cycle edge with the highest position. All valid edges are cycle edges, so no valid edge comes later.
2. **A second method:** Run a depth-first search from any node and record each node's parent. The first edge that reaches a visited node other than the parent closes the cycle. Follow the parents to collect the cycle nodes, then scan the list from the end for an edge with both ends on the cycle. It takes $O(n)$ time and $O(n)$ space. It needs neighbor lists in memory and an explicit stack, because a path of 1000 nodes reaches Python's default recursion limit. Union-find reads each edge once and needs no neighbor lists, so I prefer it here.
3. **A tree plus $k$ edges:** The same loop flags exactly $k$ edges, because a spanning tree uses $n-1$ of them. Removing all flagged edges leaves a tree. If the question wants the latest possible edges, this is still the right choice. Keeping each edge that does not close a cycle is Kruskal's algorithm with the input position as the price.
4. **Edges with prices:** Remove the most expensive edge on the cycle. In code, sort the edges by price and run the same loop. The flagged edge has the highest price on the cycle. Sorting takes $O(n \log n)$. Variant A plus a maximum takes only $O(n\,\alpha(n))$.
5. **Edges on disk:** The short version works, because it reads each edge once and stores only two numbers for each node. The repeated-pair check would have to go, because its set holds every edge.
6. **Deletions:** Union-find cannot undo an arbitrary old join, because path halving and later joins mix the groups. If all changes are known in advance, process them offline with a segment tree over time and a union-find with rollback. An online version needs a dynamic connectivity structure. For rare deletions, rebuilding in $O(n\,\alpha(n))$ is the simple choice.

**Pitfalls:**

- Returning the last edge of the list is wrong. Example 2 ends with an edge that does not qualify.
- Joining the two nodes directly, without finding their roots, breaks older groups.
- Labels start at 1, so the parent list needs $n+1$ entries.
- A recursive `find` without union by size can go $n$ levels deep.
- In the directed version, an edge can be correct for the two-parent rule and still leave a cycle. The removal must pass both checks.

**How to say it in the interview:**

1. "A tree plus one edge has exactly one cycle, and only an edge on that cycle can be removed."
2. "The simple way removes each edge from the end and checks connectivity, which is $O(n^2)$."
3. "I add the edges in order with union-find. The first edge whose ends are already connected closes the cycle."
4. "It is also the last cycle edge in the input, so it satisfies the tie rule."
5. "With union by size and path halving, the time is $O(n\,\alpha(n))$ and the space is $O(n)$."
6. "I will trace the second example, because its last edge is not on the cycle."
