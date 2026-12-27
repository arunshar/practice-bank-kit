# b016: Solution

**Clarifying questions:**

- Can a group be empty, and can the groups have different sizes?
- Can the list hold a self pair, a repeated pair or a label outside 1 to $n$?
- Do you want only yes or no, or also the two groups?
- How large are $n$ and the number of pairs $m$?
- Does the whole list arrive at once, or do the pairs arrive one at a time?

**Brute force:** Try every way to assign $n$ people to two groups and check all $m$ pairs each time. This costs $O(2^n \cdot m)$ time and $O(n)$ space. The tests use this method as the reference on small inputs.

**Optimal approach:** Treat people as the vertices of an undirected graph and draw an edge for each disliked pair. The question then asks whether the graph is bipartite, which means that two colors are enough to give the ends of every edge different colors.

1. Build a neighbor list. Add each pair in both directions.
2. Go through the people from 1 to $n$. When a person has no color, a new connected component starts, so give that person color 1.
3. Run breadth-first search (BFS) from that person. Give each uncolored neighbor the opposite color and put it into the queue.
4. When a neighbor already has the same color as the current person, return `False`.
5. Return `True` when every component is finished without a conflict.

The key insight is that only the first color in a component is a choice. The two colors are symmetric, so this choice loses nothing. Every later color is forced by an edge to a person who is already colored. A conflict between forced colors therefore means that no split exists. When no conflict appears, every edge was checked and has two different colors, so the coloring is a valid split.

**Dry run:** Take $n = 4$ and `[[1,3],[2,4],[3,4]]`. Person 1 gets color 1. Person 3 gets color -1 because of the pair 1-3. Person 4 gets color 1 because of the pair 3-4. Person 2 gets color -1 because of the pair 2-4. The groups are `[1,4]` and `[2,3]`, and the answer is `True`.

**Why it is optimal:** Any correct method must read all $m$ pairs in the worst case. Take $n \ge 3$ people and $m \ge 4$ pairs that alternate between `[1,2]` and `[2,3]`. The answer is `True`. Suppose that a method skips one pair on this input. The other pairs still include both `[1,2]` and `[2,3]`. Change the skipped pair to `[1,3]`, which closes a triangle, so the correct answer becomes `False`. The method sees no difference and gives a wrong answer. This proves an $\Omega(m)$ lower bound.

The remaining $O(n)$ part comes from the arrays. People without pairs never matter, so a dictionary of only the named people gives $O(m)$ expected time. The arrays are simpler, and they are needed anyway when the output is the two groups, because that output has $n$ labels.

**Complexity:** Each person enters the queue once, and each pair is looked at at most twice. The time is $O(n + m)$ and the space is $O(n + m)$.

**Variants:**

- **Return the groups:** The colors already hold the answer. Collect the people with color 1 and the people with color -1. The cost stays $O(n + m)$.
- **Prove that no split exists:** Store the BFS parent of each person. When two neighbors `u` and `v` have the same color, they have the same BFS depth, because the depths of neighbors differ by at most 1. Walk up from both at the same speed until the walks meet. The two walks have equal length $k$, so with the pair `u`-`v` they form a cycle of $2k + 1$ people. Colors must alternate around a cycle, so an odd cycle cannot be colored with two colors.
- **Pairs arrive one at a time:** Use the union-find class `PairStream`. The third follow-up explains it.

**Follow-ups:**

1. **Can you optimize it?** I would check correctness before speed, because one pass over the pairs is already linear. The tempting greedy method puts two new people of a pair into group A and group B at once. On `[[1,3],[2,4],[3,4]]` it puts 1 and 2 into A, and 3 and 4 into B. The pair `[3,4]` then looks like a conflict, but the correct answer is `True`. The method fixed the sides of two components before it knew how they connect. In the report the greedy solution was wrong, and the repeated request to optimize pointed at that. After the fix, I would say that $O(n + m)$ is the target and give the lower bound above. The BFS can also stop at the first conflict, which helps some inputs but not the worst case.
2. **DFS and union-find:** Depth-first search (DFS) uses the same coloring with a stack in place of the queue, and it has the same cost. I write it with an explicit stack, because a recursive version can pass Python's default recursion limit of 1000 on a long path. Union-find needs no neighbor lists. For each person `a`, it joins all the people whom `a` dislikes into one set, because with two groups they must all be together. A conflict appears when `a` and `b` are already in one set.
3. **A correct single pass:** Union-find with rivals does this. One set holds people who must be in the same group, and `rival[x]` stores one person who must be opposite `x`. For a new pair, first refuse it if `a` and `b` share a set. Otherwise, join `b` with the rival of `a`, and join `a` with the rival of `b`. If a person has no rival yet, store the other person as the rival. This differs from the greedy method because it records only the relation between people and never fixes a side. The time is $O(n + m \cdot \alpha(n))$ with union by size and path halving, where $\alpha$ is the very slow inverse Ackermann function. The space is $O(n)$, which is less than BFS needs when there are many pairs.
4. **Explain a `False`:** Return an odd cycle from `find_odd_cycle`. The user can check each neighboring pair of the cycle against the list by hand. This check is much easier than trusting the program. For a `True`, the two groups are the matching proof.
5. **Three groups:** The problem becomes graph coloring with three colors, which is NP-complete. A neighbor of a colored person now has two possible colors, so the colors are no longer forced. I would use backtracking or a SAT solver for small inputs, and a heuristic for large inputs that may miss a valid split.

**Pitfalls:**

- Starting the search only from person 1 misses conflicts in the other components.
- Adding a pair in only one direction leaves some people without a color from their real neighbor, and the result can be wrong.
- Labels start at 1, so the arrays need $n + 1$ entries. A loop over `range(1, n)` never starts from the last person. It then misses the self pair `[n, n]`, and it leaves person $n$ out of the returned groups when that person has no pair.
- A label of 0 or -1 silently reads some other entry of a Python list. The code raises `ValueError`.
- `if not color[x]` is a safe test only because the two colors are 1 and -1. With colors 0 and 1, the "not placed" value must be something else, such as `None`.
- `list.pop(0)` costs $O(n)$ per call, so use `deque.popleft()`.
- The HackerRank editor had no tests. Print at least one `True` case, one `False` case and one case with separate components that join late.

**How to say it in the interview:**

1. "I will treat people as vertices and disliked pairs as edges. The question is whether this graph can be colored with two colors. May a group be empty?"
2. "In each component I choose the first color freely, and every other color is forced. If a forced color clashes, there is no answer."
3. "I will use BFS and start it from every person without a color, because the graph can have separate components."
4. "Each person and each pair is handled a constant number of times, so time and space are O(n + m)." Then write the code.
5. "I will test a path whose two halves join late, 1-3, 2-4 and then 3-4. A greedy pass over the pairs fails on it, and BFS gives true. I will also test a triangle, which gives false."
6. "If you want a faster version, I will first check that this one is correct. It already matches the lower bound, because any method must read every pair in the worst case. If the pairs arrive as a stream, I would switch to union-find."
