# s083: Solution

**Clarifying questions:**

- The report mentions a variation, so what differs from the classic yes or no question?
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

**Dry run:** Take the source example, $n = 4$ and `[[1,2],[1,3],[2,4]]`. Person 1 gets color 1. Persons 2 and 3 get color -1 because of the pairs 1-2 and 1-3. Person 4 gets color 1 because of the pair 2-4. The groups are `[1,4]` and `[2,3]`, and the answer is `true`.

**Why it is optimal:** Any correct method must read all $m$ pairs in the worst case. Take $n \ge 3$ people and $m \ge 4$ pairs that alternate between `[1,2]` and `[2,3]`. The answer is `True`. Suppose that a method skips one pair on this input. The other pairs still include both `[1,2]` and `[2,3]`. Change the skipped pair to `[1,3]`, which closes a triangle, so the correct answer becomes `False`. The method sees no difference and gives a wrong answer. This proves an $\Omega(m)$ lower bound.

The remaining $O(n)$ part comes from the arrays. People without pairs never matter, so a dictionary of only the named people gives $O(m)$ expected time. The arrays are simpler, and they are needed anyway when the output is the two groups, because that output has $n$ labels.

**Complexity:** Each person enters the queue once, and each pair is looked at at most twice. The time is $O(n + m)$ and the space is $O(n + m)$.

**Variants:** The report does not describe its variation, so these are practice guesses.

- **Return the groups:** The colors already hold the answer. Collect the people with color 1 and the people with color -1. The cost stays $O(n + m)$.
- **Prove that no split exists:** Store the BFS parent of each person. When two neighbors `u` and `v` have the same color, they have the same BFS depth, because the depths of neighbors differ by at most 1. Walk up from both at the same speed until the walks meet. The two walks have equal length $k$, so with the pair `u`-`v` they form a cycle of $2k + 1$ people. Colors must alternate around a cycle, so an odd cycle cannot be colored with two colors.
- **Pairs arrive one at a time:** Use the union-find class `PairStream`. The third follow-up explains it.
- **Fixed group size:** Each component has two color counts, $x$ and $y$, and it adds either $x$ or $y$ people to the first group. This is a subset-sum question over the components. Keep the set of reachable sizes as the bits of one integer, and update it with `(bits << x) | (bits << y)` for each component. The graph part costs $O(n + m)$. The sizes cost at most $O(n^2)$ bit operations, which Python runs in machine-word blocks. Sizes $k$ and $n - k$ give the same answer, because the two groups can swap names.
- **Text format:** `solve_text` reads the lines, checks the count $m$ and calls the base function. The parser accepts only ASCII digits, because `str.isdigit` alone is also true for digits of other scripts.

**Follow-ups:**

1. **Can you make it faster?** I would check correctness first, because the search is already linear and the lower bound above shows that every pair must be read in the worst case. A tempting shortcut is a greedy pass that puts two new people of a pair into group A and group B at once. On `[[1,3],[2,4],[3,4]]` it puts 1 and 2 into A, and 3 and 4 into B. The pair `[3,4]` then looks like a conflict, but the correct answer is `True`. The shortcut fixed the sides of two components before it knew how they connect. The BFS can stop at the first conflict, which helps some inputs but not the worst case.
2. **A second way:** Depth-first search (DFS) uses the same coloring with a stack in place of the queue, and it has the same cost. I write it with an explicit stack, because a recursive version can pass Python's default recursion limit of 1000 on a long path.
3. **A correct single pass:** Union-find with rivals does this. One set holds people who must be in the same group, and `rival[x]` stores one person who must be opposite `x`. For a new pair, first refuse it if `a` and `b` share a set. Otherwise, join `b` with the rival of `a`, and join `a` with the rival of `b`. If a person has no rival yet, store the other person as the rival. This differs from the greedy method because it records only the relation between people and never fixes a side. The time is $O(n + m \cdot \alpha(n))$ with union by size and path halving, where $\alpha$ is the very slow inverse Ackermann function. The space is $O(n)$, which is less than BFS needs when there are many pairs.
4. **Explain a `False`:** Return an odd cycle from `find_conflict_proof`. The user can check each neighboring pair of the cycle against the list by hand. This check is much easier than trusting the program. For a `True`, the two groups are the matching proof.
5. **Three groups:** The problem becomes graph coloring with three colors, which is NP-complete. A neighbor of a colored person now has two possible colors, so the colors are no longer forced. I would use backtracking or a SAT solver for small inputs, and a heuristic for large inputs that may miss a valid split.
6. **Pairs that must stay together:** Give each edge a label, "same" or "opposite". The BFS copies the color across a "same" edge and flips it across an "opposite" edge. A conflict is an edge whose two colors break its label. The time stays linear in the number of edges.

**Pitfalls:**

- Starting the search only from person 1 misses conflicts in the other components.
- Adding a pair in only one direction leaves some people without a color from their real neighbor, and the result can be wrong.
- Labels start at 1, so the arrays need $n + 1$ entries. A loop over `range(1, n)` never starts from the last person. It then misses the self pair `[n, n]`, and it leaves person $n$ out of the returned groups when that person has no pair.
- A label of 0 or -1 silently reads some other entry of a Python list. The code raises `ValueError`.
- `if not color[x]` is a safe test only because the two colors are 1 and -1. With colors 0 and 1, the "not placed" value must be something else, such as `None`.
- `list.pop(0)` shifts the whole list, so use `deque.popleft()`.
- When you can run code, print at least one `True` case, one `False` case and one case with separate components that join late.

**How to say it in the interview:**

1. "The classic version asks only whether a split exists. Is that what you want, or is there an extra rule? May a group be empty?"
2. "I will treat people as vertices and disliked pairs as edges. The question is whether this graph can be colored with two colors."
3. "In each component I choose the first color freely, and every other color is forced. If a forced color clashes, there is no answer."
4. "I will use BFS and start it from every person without a color, because the graph can have separate components. Each person and each pair is handled a constant number of times, so time and space are O(n + m)." Then write the code.
5. "I will test your example, and then a path whose two halves join late, 1-3, 2-4 and 3-4. Both give true. I will also test a triangle, which gives false."
6. "This is linear, and any method must read every pair in the worst case. The colors also give me the two groups. If the pairs arrive as a stream, I would switch to union-find."
