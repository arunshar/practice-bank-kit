# h022: Ski path with the best score, solution

The source gives only a short summary, so the signature and the rules here follow the Assumptions list in question.md.

**Clarifying questions:**

- Do the rewards of `START` and of the final node count?
- Can a path go through one `END` node and continue to another one?
- Can `START` itself be an `END`?
- Can rewards or costs be zero or negative?
- What should I return when no `END` can be reached?
- Is the input guaranteed to have no cycles, or should I check?
- Do you want only the score, or the path as well?

**Brute force:** Start at `START`, follow every run, and keep the best score at each `END`. This lists every path. A row of $d$ diamonds, where each diamond offers two ways to the same next node, has $2^d$ paths. The time is therefore exponential in the worst case.

**Optimal approach:** The key insight is that the score splits at any node. A path to $v$ has a last run $u \to v$. Its score is the score of the path to $u$, minus the cost of that run, plus the reward of $v$. Only the best score at $u$ matters, because the later part of the path does not depend on how you reached $u$.

Let $best(v)$ be the best score of a path from `START` to $v$. Then:

$$best(START) = reward(START)$$

$$best(v) = reward(v) + \max_{u \to v} \left( best(u) - cost(u \to v) \right)$$

The maximum runs over the nodes $u$ that `START` can reach. The start value is right because a path cannot come back to `START` in a graph without cycles.

This needs $best(u)$ to be final before we use it. A topological order places every node after all the nodes with a run into it, so one pass in that order is enough. The steps are:

1. Build the outgoing runs of each node and count the incoming runs.
2. Compute the order with Kahn's algorithm. If some nodes never become ready, the graph has a cycle.
3. Go through the order. Skip nodes that `START` has not reached. For the others, push the score along each outgoing run.
4. Return the largest $best(v)$ over the `END` nodes that were reached, or `None`.

On Example 1 the values are START 0, ridge 3, bowl 4, glade 6, lodge 4 and village 9. The glade value is $\max(3 - 1, 4 - 3) + 4 = 6$. A greedy skier goes to the bowl first, because 4 is more than 3, and can then reach 8 at most.

**Why it is optimal:** The method is correct by induction along the order. When we reach $v$, every node with a run into $v$ is final, so the formula compares the best path through each possible last run.

The running time cannot be improved by more than a constant factor. Take the graph START $\to a_i \to b_j \to$ END with all runs between the $a$ nodes and the $b$ nodes, all rewards 0 and all costs 1. Every path scores $-3$. Suppose an algorithm skips the cost of one run $a_i \to b_j$. Lower that cost to 0, and the right answer becomes $-2$, but the algorithm still says $-3$. So it must read the cost of every run between the two layers, and those are all but a few of the edges. It must also read every reward, since raising one unread reward changes the answer too. This gives a lower bound of $\Omega(V + E)$ in the worst case.

**Complexity:** The time is $O(V + E)$, because each node and each edge is handled a fixed number of times. The space is $O(V + E)$ for the adjacency lists, plus $O(V)$ for the order and the scores. These bounds count hash table operations as constant time on average.

**Variants:**

1. **Return the path:** The code works backward. For each node it stores the best score from that node to an `END`, and the next node to take. All candidate paths at a node begin with the same name. So stopping there wins a tie, and otherwise the smaller next name wins. The path is then read by following the stored next nodes from `START`. Time and space stay $O(V + E)$. A forward pass with parent pointers also gives a best path, but its simple tie rules compare the last names first, which is a different order.
2. **Limited number of runs:** The best score at a node is no longer enough, because a worse score with fewer runs may still be useful. The state becomes the node plus the number of runs used. Layer $j$ holds the best score at each node with exactly $j$ runs, and layer $j + 1$ comes from one pass over the edges out of layer $j$. The answer is the best `END` score in layers 0 to $k$. The time is $O(V + E)$ for the checks plus $O(\min(k, V) \cdot (V + E))$ for the layers. Beyond the graph, only two layers are kept, so the extra space is $O(V)$.

**Follow-ups:**

1. **Dijkstra's algorithm:** It does not apply directly. Move each reward onto the runs into its node, so a run $u \to v$ has the length $cost(u \to v) - reward(v)$. We then want the shortest path, but these lengths can be negative, and Dijkstra's algorithm needs lengths of at least 0. The graph has no cycles, so the pass in topological order handles negative lengths, and it is also faster by a log factor than Dijkstra with a binary heap on a sparse graph.
2. **Cycles from ski lifts:** The answer depends on the reward rule.
   - Suppose a reward counts on every visit. Use the lengths from the previous answer and run Bellman-Ford in $O(VE)$ time. If a cycle gains points, can be reached from `START` and can reach an `END`, then the score has no upper limit. Other cycles do no harm.
   - Suppose a reward counts only once. The problem is then NP-hard. Give every node the reward 2 and every run the cost 1, and make every node an `END`. A walk over $k$ different nodes uses at least $k - 1$ runs, so it scores at most $2k - (k - 1) = k + 1$. The score $n + 1$ is reached exactly when a path from `START` visits all $n$ nodes once, which is the Hamiltonian path problem with a fixed start. For about 20 nodes, I would use a state of the current node and the set of visited nodes.
3. **Many start nodes:** Use the backward pass of variant 1. It gives the best score from every node to an `END` in one $O(V + E)$ pass, and each query is then one lookup.
4. **One change:** Only nodes that can be reached from the changed place can change. Put the target of the changed run, or the changed node, on a worklist and process it in topological order. Recompute each node from its incoming runs, and stop where the value stays the same. This needs the incoming runs to be stored. The worst case is still $O(V + E)$.
5. **Graph larger than memory:** Suppose the scores of the nodes fit in memory but the edges do not. Sort the edges on disk by the topological position of the source, and then read them once as a stream. If the scores do not fit either, process the mountain in bands of the order, and write the scores that later bands need to disk. Computing the order is itself hard on disk, so I would ask whether the altitude already gives one.
6. **Testing:** I would write the small examples first: a normal graph, no path, `START` as an `END`, a path through an `END`, and a negative best score. Then I would compare the function with the brute force on small random graphs. At the end I would run one long chain and one row of diamonds.

**Pitfalls:**

- Starting all scores at 0 or at -1 hides unreachable nodes. Keep them out of the table, or use negative infinity.
- A plain breadth-first pass that visits each node once uses scores before they are final. A longer path can still raise them.
- Starting Kahn's algorithm with `START` alone breaks when a node outside its reach has a run into the reachable part. That run is never removed, so the target never becomes ready. Start from all nodes without incoming runs.
- The reward of `START` is easy to forget or to count twice.
- Stopping at the first `END` misses paths that continue to a better one.
- A recursive solution with memory reaches Python's default recursion limit of 1000 on a long chain. The iterative version has no such limit.
- `max` over an empty sequence raises an error, so pass a default.

**How to say it in the interview:**

1. "I will confirm the rules first: both end rewards count, a path may pass an `END`, and I return `None` when nothing is reachable."
2. "Listing all paths is exponential, because a row of diamonds doubles the number of paths each time."
3. "The best score at a node depends only on the best scores of the nodes before it. So I need each node to be final before I use it, and a topological order gives me that."
4. "I compute the order with Kahn's algorithm, which also tells me if there is a cycle. Then I push scores along the runs in one pass."
5. "I trace the example by hand, and then I test no path, `START` as an `END`, and a negative best score."
6. "The time and space are linear in nodes plus edges. If you want the path, I store the next node for each node."
