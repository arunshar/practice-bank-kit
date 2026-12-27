# f092: Solution

**Clarifying questions:**

- Is the order plain string order, and does upper case come first?
- Can a pair repeat, or can one employee have two managers? Should I reject bad data or trust it?
- Can the input hold a cycle? The reported statement says it cannot.
- How deep can one chain be? A depth of $2 \cdot 10^5$ rules out plain recursion in Python.
- Should I return the lines or write them to standard output?

**Brute force:** Find the top-level managers. Then, for each person, scan all $n$ pairs to find the direct reports, sort them and recurse. This does $O(n^2)$ scanning, plus sorting and output. It is too slow for $n = 2 \cdot 10^5$, and the recursion can overflow.

**Optimal approach:** Read the pairs once and build a map from each manager to a list of direct reports. Keep a second map from each employee to the manager. A top-level manager is a key of the first map that is missing from the second. Sort the top-level names and every report list. Then walk each tree depth first with an explicit stack of (name, depth). Push the reports in reverse order, so that the smallest name is popped first.

The key insight is that the input is already a set of parent links. You only need to turn them around once, and then each person is visited exactly once.

**Why it is optimal:** Let $L$ be the number of characters in the output. Every program has to write all of them, so it needs $\Omega(L)$ time. It also has to read all $n$ pairs. Suppose one manager has all $n$ reports. The output then lists the $n$ names in sorted order, so a comparison-based program needs $\Omega(n \log n)$ comparisons. The method meets both bounds. The $n \log n$ bound is for the comparison model, and sorting methods that look at characters fall outside it.

**Complexity:**

- Building the maps takes $O(n)$ expected time for names of bounded length.
- Sorting takes $O(n \log n)$ comparisons in total, because the list sizes add up to at most $n$.
- The walk takes $O(n + L)$ time.
- With names of length at most $k$, one comparison costs $O(k)$, so the total is $O(k n \log n + L)$.
- Working memory is $O(n)$ names besides the line being written. Returning all lines as a list costs $O(L)$.
- A single chain gives $L = \Theta(n^2)$ from indentation. For $n = 2 \cdot 10^5$ that is about $4 \cdot 10^{10}$ spaces, or about 40 GB. Say this aloud, because no traversal can avoid it in this format.

**Variants:**

- The source showed none.
- The source page tags are Tree, N-ary Tree, Adjacency List, Depth-First Search, Hierarchy and Sorting. Its hint and solution were not visible, so this solution is my own.
- A related public problem is Kill Process. It asks for one node and all its descendants, which is close to the second follow-up below.

**Follow-ups:** The source showed none, so both are my own practice questions.

1. **The output does not fit in memory:** Yield one line at a time and write it at once. `iter_forest_lines` does this, and `main` uses it. The walk then needs $O(n)$ memory. The output volume stays the same, so I would ask whether the consumer could take (name, depth) pairs as a compact format.
2. **Only one person's group:** Build the same map and start the walk at that person with depth 0. Validation still reads all pairs. For many queries, build the map once and answer each query in time proportional to its own output.

Other questions an interviewer might add:

- **Detect cycles:** Walk from the top-level names and count the people reached. Each person has one manager, so nobody is reached twice. If the count is short, the missing people are on a cycle or below one. The code does this before it prints anything.
- **Pairs arrive as a stream:** Keep the two maps up to date and keep each report list ordered on insert. A new pair can turn a top-level manager into an employee, so compute the top level from the maps when printing. A cycle check at insert time walks up the manager links.

**Pitfalls:**

- Recursion fails near a depth of 1000 in Python.
- A top-level manager never appears on the employee side, so collecting names from that side alone loses every root.
- Pushing reports onto a stack in forward order prints peers backwards.
- A breadth-first walk prints the right names in the wrong order.
- Cycles have no top-level manager, so a walk from the roots silently drops them unless you count.
- Building one giant output string wastes memory.

**How to say it in the interview:**

1. "Each employee has one manager and there are no cycles, so this is a set of trees."
2. "The roots are the managers who never show up as employees."
3. "I will map each manager to the reports, then sort the roots and each list."
4. "I will walk depth first with my own stack, because a chain can be 200,000 deep."
5. "The cost is the sorting plus the output size. A long chain makes the output quadratic because of the indentation."
6. "I will test the sample, a single pair, two roots, mixed-case names and a long chain."
