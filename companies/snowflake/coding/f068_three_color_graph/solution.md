# f068: Solution

**Clarifying questions:**
- Does "exact" mean an exact yes or no answer, or must all three colors appear?
- Do you want a yes or no, one coloring, or the number of colorings?
- How many nodes and edges are there? Is the graph sparse?
- Can the graph have separate parts, repeated edges or self-loops?
- Are any nodes colored in advance?

**Brute force:** Try all $3^n$ assignments and check every edge of each one. That takes $O(3^n (n + m))$ time for $n$ nodes and $m$ edges. The tests use this idea for $n \le 7$.

**Optimal approach:** Use backtracking, and cut the search with four rules.

**Key insight:** Color nodes next to the part that is already colored. Such a node has lost at least one color, so it has at most two choices. The search then branches by two and no longer by three.

1. *Set aside easy nodes.* Remove any node with fewer than three neighbors left, and repeat. Put these nodes back at the end in reverse order. Each one then sees at most two colored neighbors, so a color is free. The removal therefore never changes the answer.
2. *Split into connected parts.* Solve each part alone. Without this step, a failure in the last part makes the search retry every coloring of the earlier parts.
3. *Follow forced moves.* Keep the set of allowed colors for each node. When a node is colored, remove that color from its neighbors. A neighbor with one color left is colored at once, and a neighbor with none left ends the branch.
4. *Branch on the tightest node, and skip renamed copies.* Pick the open node with the fewest allowed colors. Colors that nobody has used yet are interchangeable, so try only one of them. The first node of a part therefore gets a single try.

In a 45-minute round, write this shorter version first. It has the key insight and no extra rules. It visits a part in breadth-first order, so each node after the first has a colored neighbor.

```python
def three_color_short(n, edges):
    adj = [set() for _ in range(n)]
    for a, b in edges:
        if a == b:
            return None
        adj[a].add(b)
        adj[b].add(a)
    color = [-1] * n

    def place(order, i):
        if i == len(order):
            return True
        node = order[i]
        blocked = {color[other] for other in adj[node]}
        for c in range(1 if i == 0 else 3):  # the first color is free to fix
            if c not in blocked:
                color[node] = c
                if place(order, i + 1):
                    return True
                color[node] = -1
        return False

    seen = set()
    for start in range(n):
        if start in seen:
            continue
        seen.add(start)
        order = [start]
        for node in order:
            for other in adj[node]:
                if other not in seen:
                    seen.add(other)
                    order.append(other)
        if not place(order, 0):
            return None
    return color
```

This version is recursive, so a part with about 1000 nodes hits Python's default recursion limit. It also expects valid labels. The code in `solution.py` checks the input and keeps its own stack.

**Why it is optimal:** The search is exact, because each rule skips only branches that cannot succeed or that are renamed copies of a branch already tried.

No polynomial algorithm is known. Three-coloring is NP-complete, so a polynomial algorithm exists only if P = NP. Checking a given coloring takes $O(n + m)$ time, which puts the problem in NP. The hardness follows from 3-SAT:

- Make a triangle with nodes T, F and B. Their three colors stand for true, false and base.
- For each variable, make a triangle from $x$, $\bar{x}$ and B. One of $x$ and $\bar{x}$ then has the color of T, and the other has the color of F.
- An OR gadget is a triangle $p, q, r$ with $p$ joined to input $a$ and $q$ joined to input $b$. If both inputs are false, $p$ and $q$ take the other two colors, so $r$ is false. If at least one input is true, $r$ can be true.
- Chain two gadgets for a clause of three literals, and join the last output to F and B. The output must be true, so the clause gadget has a coloring exactly when some literal is true.

A script checked the gadget on all 8 truth assignments. The formula has a satisfying assignment exactly when the graph has a three-coloring, and the graph has linear size.

This argument does not say that $2^n$ is the best base. Published exact algorithms have a smaller one. Beigel and Eppstein reached about $1.329^n$ in 2005, and the best one known to me is about $1.322^n$ (Meijer, 2023). They need a long case analysis, so they do not fit an interview.

**Complexity:** Let $n$ be the number of nodes and $m$ the number of edges.

| Function | Time | Extra space |
|---|---|---|
| Set-aside step and splitting | $O(n + m)$ | $O(n + m)$ |
| `three_color`, worst case | $O(2^n (n + m))$ | $O(n + m)$ |
| `count_three_colorings`, worst case | $O(2^n (n + m))$ | $O(n + m)$ |
| `k_color`, $k \ge 2$, worst case | $O(k^n (n + m))$ | $O(n + m)$ plus one mask of $k$ bits per node |
| `is_valid_coloring` | $O(n + m)$ | $O(n + m)$ |

The bound $2^n$ comes from the branching. The first node of a part has one try, and each later branch has at most two. Each branch colors at least one more node. A part with $s$ nodes therefore has at most $2^{s-1}$ leaves, and one step costs $O(n + m)$. The real search is usually far smaller, but that is an observation and not a bound. I ran 60 random graphs with 200 nodes and 470 edges on one laptop, and the slowest took about 0.1 seconds.

**Variants:**
- **All three colors must appear:** Find any coloring first. If a color is missing and $n \ge 3$, some color has at least two nodes. Move one of those nodes to the missing color. No neighbor has that color, so the coloring stays valid, and the old color still appears. Repeat for a second missing color. So for $n \ge 3$ the two readings of "exact" have the same yes or no answer.
- **Count the colorings:** The counts of separate parts multiply. A node with one neighbor left has 2 choices whatever that neighbor has, and a node with none left has 3. The search handles the rest, and a coloring that uses $j$ colors stands for $3!/(3-j)!$ renamed ones. A node with two neighbors left cannot be set aside here, because its number of choices depends on whether those neighbors match.
- **Count with all three colors:** Let $P(k)$ be the number of colorings from a palette of $k$ colors. Inclusion and exclusion gives $P(3) - 3P(2) + 3P(1) - P(0)$. $P(2)$ is $2^c$ when the graph has a two-coloring and $c$ connected parts, and 0 otherwise. $P(1)$ is 1 when there are no edges and 0 otherwise. $P(0)$ is 1 only for the empty graph.
- **Any number of colors:** The same code works, and it sets aside nodes with fewer than $k$ neighbors left. One color works only without edges.
- **Check a coloring:** Test the length, the color range and every edge.

**Follow-ups:**
1. **What is the worst case, and can it be polynomial?** The search is $O(2^n (n + m))$. The problem is NP-complete, so a polynomial algorithm would prove P = NP. I would say that early and then talk about pruning.
2. **Why are two colors easy?** The first node of a part is a free choice, and every neighbor is then forced. One breadth-first pass colors the part or finds a conflict, so it takes $O(n + m)$ time. With three colors, a neighbor still has two choices, and that creates the search.
3. **Which large graphs are quick?** Every graph that the set-aside step empties takes linear time. That covers trees, rings and any graph in which each subgraph has a node with at most two neighbors. Graphs with many forced moves are also quick. A graph with small treewidth $w$ has a dynamic program with $O(3^{w})$ states per bag, given a tree decomposition.
4. **What if some nodes have a fixed color?** Assign those colors first and follow the forced moves. Never set aside a fixed node, because it cannot take whatever color is free at the end. The renaming shortcut also needs care. A color counts as fresh only when no node in the part has it and no node in the part has lost it. Another simple way is to add a triangle for the three colors and join each fixed node to the two colors that it may not have. Then rename the colors at the end to match the triangle.
5. **What if the search does not finish?** Give the problem to a SAT solver, with one variable per node and color. Each node needs at least one color, and each edge forbids three pairs. A solver learns from conflicts, so it does not repeat the same failure. If a near answer is acceptable, a greedy or local search can minimize the number of broken edges, but it cannot prove that no coloring exists. I would also set a time limit and return "unknown" as a third result, never a false `None`.
6. **How would you use several cores?** Solve separate parts in parallel and stop all work when one part fails. For one hard part, expand the first few branches into a list of tasks and let the workers take them. For one coloring, stop at the first success. For a count, add the results.
7. **How would you test it?** Check returned colorings against the rules, and compare the yes or no answer and the count with brute force on small random graphs. Add known graphs. The five-spoke wheel and the 11-node Grötzsch graph have no three-coloring, and neither contains four mutual neighbors. Then add long paths for depth and many separate parts for repeated work.

**Pitfalls:**
- A greedy coloring that fails does not prove that no coloring exists.
- The absence of four mutual neighbors does not prove that a coloring exists. The five-spoke wheel is a counterexample.
- Starting only from node 0 misses the other parts of the graph.
- One search across all parts can repeat work many times when a late part fails.
- A forced move must be undone together with the choice that caused it. The code keeps a trail of old values for this.
- A negative label silently reads from the end of a Python list, so labels need a check.
- Giving two nodes different colors at the start is safe when they share an edge. Without that edge, every valid coloring may need them to match, as nodes 0 and 3 do in example 1.

**How to say it in the interview:**
1. "I first want to confirm what exact means. I will return one coloring with at most three colors, or None, and I can add the rule that all three appear."
2. "Brute force is $3^n$. The problem is NP-complete, so I will write an exact search with good pruning."
3. "If I color nodes next to colored ones, each has at most two choices. The first color in each part is free to fix, so the bound becomes $2^n$."
4. "I will code the short version now, one connected part at a time, and run it on a triangle, on four mutual neighbors and on a wheel."
5. "Next I would set aside nodes with fewer than three neighbors, because they can be colored last. Then I would add forced moves and branch on the tightest node."
6. "For large hard graphs I would move to a SAT solver with a time limit. For two colors, one breadth-first pass is enough."
