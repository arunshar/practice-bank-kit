# f004 solution: Inherited allow and disallow letter sets on a DAG

**Clarifying questions:**

- Is a disallow rule inherited, does it apply only at its own node, or does each node pass on only its final set? This question decides the answer, so I trace a four-node chain with the interviewer.
- Do edges point from parent to child, and is the graph guaranteed to be acyclic?
- Does disallow win when one node both allows and disallows a letter?
- How large is the alphabet, and should each output list be sorted?
- In the final-state version, are several parents joined by union?

**Brute force:** For each node, walk backwards to collect all its ancestors, and then build the two unions. One walk costs $O(V + E)$ with parent lists. With a constant number of letters per node, the total is $O(V(V + E))$ time. The waste is clear, because two siblings walk over the same ancestors again.

**Optimal approach:** A node's ancestors are its parents and the ancestors of its parents. The union over the ancestors is therefore the union of what the parents have already collected. Two facts per node are enough:

$$A(v) = \text{allow}(v) \cup \bigcup_{p} A(p), \qquad D(v) = \text{disallow}(v) \cup \bigcup_{p} D(p), \qquad \text{effective}(v) = A(v) \setminus D(v)$$

Here $p$ ranges over the parents of $v$. Kahn's algorithm gives a topological order, so every parent is finished before its child. The subtraction happens only when the answer is written. The code passes $A$ and $D$ down separately, because the filtered set forgets that a letter was disallowed. A descendant that allows the letter again would then wrongly restore it.

Each distinct letter gets one bit. A union is then `|`, and the subtraction is `allowed & ~denied`. The code builds the alphabet from the input, and Python integers grow as needed, so 26 letters is not a limit.

**Why it is optimal:** The output can hold $V\sigma$ letters, where $\sigma$ is the alphabet size, because every node may hold every letter. The input must also be read in the worst case:

- **Edges:** Let node 0 allow `x`, let no other node have a rule, and let every edge entry be `[1, 2]`. An algorithm that skips one entry cannot tell whether that entry is `[0, 2]`, which would add `x` to node 2.
- **Rules:** A skipped rule entry could name a letter that changes the answer of its node.

So the worst case needs $\Omega(V\sigma + E + L)$ time, where $L$ is the number of rule entries. The solution matches this when the alphabet fits in a constant number of machine words. The extra $\sigma \log \sigma$ in the total below pays for sorted output, which any comparison-based method needs even for one node. I do not claim a matching bound for a very large alphabet.

**Complexity:** Let $w$ be the word width.

- **Propagation:** It takes $O((V + E)\lceil \sigma / w \rceil)$ time, which is $O(V + E)$ for 26 letters.
- **Whole program:** For a constant number of words it takes $O(V\sigma + E + L + \sigma \log \sigma)$ time. This adds reading the rules, sorting the alphabet and writing the lists.
- **Space:** It takes $O((V + \sigma)\lceil \sigma / w \rceil + E)$ beyond the output. The $\sigma$ next to $V$ counts the table that holds one single-bit mask for each letter.

**Variants:**

1. **Allow-only:** `inherited_privileges` calls the base function with empty disallow sets.
2. **Local-only disallow:** `effective_letters_local_disallow` passes only the raw union $A$ down. It subtracts the node's own disallow set for that node's answer. A local denial must not remove the letter for later descendants.
3. **Final-state propagation:** `effective_letters_final_state` keeps one set per node, $F(v) = \left(\text{allow}(v) \cup \bigcup_p F(p)\right) \setminus \text{disallow}(v)$. A letter reaches $v$ exactly when some path runs from a node that allows it to $v$ and no node on that path disallows it. The tests use this path rule as the brute force.

The chain in example 3 separates all three rules. Node 0 allows `x` and `y`, node 1 disallows `x`, node 2 has no rule, and node 3 allows `x`.

| Rule | Node 0 | Node 1 | Node 2 | Node 3 |
|---|---|---|---|---|
| Inherited disallow | x, y | y | y | y |
| Local-only disallow | x, y | y | x, y | x, y |
| Final state | x, y | y | y | x, y |

The results are nested at every node: inherited $\subseteq$ final state $\subseteq$ local-only. A letter in the inherited result meets no denial at any ancestor, so it survives every path. A letter in the final-state result has an ancestor that allows it and is not disallowed at the node itself. The randomized test checks this nesting too.

**Follow-ups:**

1. **Your own tests:** I start with the diamond where one branch disallows a letter that the other allows. I add the chain above, because it catches the wrong propagation rule. Then I test one node that allows and disallows the same letter, an isolated node, labels that run against the edge direction, and a cycle. A random comparison with the ancestor walk covers the rest.
2. **Why one disallowing path wins:** The definition takes unions over the set of ancestors, and the number of paths plays no part. It is also the safer choice for access control. A denial written high in the graph holds even if somebody adds another allowing parent later. The cost is that an exception for one descendant needs a change to the graph or to the rule. The final-state rule makes the opposite trade.
3. **Only one node:** I walk backwards from that node and collect its ancestors once. This costs time proportional to the ancestors and the edges into them, plus the parent lists if they are not stored. In the base problem no order is needed, because a union does not depend on order. For the final-state rule, I would run the same recurrence over just those ancestors, with parents first.
4. **Frequent changes:** A change at a node can affect only that node and its descendants. I mark those nodes and recompute them in topological order. An added rule can be pushed down with `|`, and the walk can stop where nothing changes. A removed rule needs a recomputation from the parents, because a mask does not record how many ancestors gave the letter. A new edge also needs a cycle check. If reads are rare, I would compute an answer on demand.

**Pitfalls:**

- Passing the filtered set down in the base problem silently solves the final-state variant.
- Pushing values to the children in breadth-first order, without counting unfinished parents, can use a parent before it is complete.
- Label order is not a topological order.
- A negative label reads from the end of a Python list, so the code checks the range.
- A recursive version with a cache gives the same answers, but Python's default recursion limit is 1000. A long chain breaks it.
- When the order is shorter than the node count, the graph has a cycle. Without this check, some nodes get wrong answers with no error.
- One candidate reportedly lost about ten minutes to a typo, so trace a small example before running.

**How to say it in the interview:**

1. "Let me confirm the rule with a chain. Node 0 allows x, node 1 disallows it, and node 3 allows it again. Does node 3 have x?"
2. "The direct way is to collect the ancestors of each node, but that repeats work for nodes that share ancestors."
3. "I will go through the nodes with parents first and keep two unions per node, one for allow and one for disallow. I subtract only for the answer."
4. "With a small alphabet, each union is one integer, so the propagation is linear in nodes plus edges."
5. "Now I will write it and trace the diamond. Node 1 disallows x, so node 3 must lose x even though node 2 allows it."
6. "I will finish with tests for a cycle, an isolated node and a node that allows and disallows the same letter. If the rule were final-state, I would carry one filtered set."
