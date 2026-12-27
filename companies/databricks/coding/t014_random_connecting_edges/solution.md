# t014 solution: Uniformly random edges to connect node groups

Only a one-sentence summary of this question was available. The method below solves the exact task in that sentence, and the variants and follow-ups are ours.

**Clarifying questions:**

- Do I get the groups directly, or do I get an edge list and find the components myself?
- Does "uniform" mean uniform over whole edge sets? It is a different task from choosing each edge uniformly.
- May any node of one group be joined to any node of another group?
- Are the edges undirected, and is the output order free?
- Should a graph that is already connected return an empty list?
- May I take a random generator as an argument, so that the tests are repeatable?

**Notation:** There are $c$ groups with sizes $s_1, \dots, s_c$, and $n = s_1 + \dots + s_c$ is the number of nodes.

**Brute force:** List every pair of nodes from two different groups, try every subset of $c - 1$ pairs, keep the subsets that connect everything, and choose one at random. With $m$ cross pairs this tries $\binom{m}{c-1}$ subsets, so it only works for tiny inputs. It is correct by definition, so the tests use it as the reference.

**Optimal approach:**

1. The smallest number of new edges is $c - 1$, because each edge can lower the number of components by at most one. A valid answer therefore forms a tree when each group is shrunk to a single point.
2. The key insight is that a valid answer can be written as a list of free, independent choices. If the list of choices and the answers match one to one, then uniform choices give a uniform answer.
3. The match extends the Prüfer code, which is a standard way to write a labeled tree as a list. Take a valid answer and repeat this step $c - 2$ times. Find the lowest-numbered group that has only one edge left (a leaf). Write down the two ends of that edge, and then remove the group.
4. The end on the other side, called the host, can be any of the $n$ nodes. The end inside the leaf group, called its own end, can be any node of that group.
5. Two groups remain after $c - 2$ steps, and one edge joins them. Each of the two groups supplies its own end of that edge.
6. The free choices are therefore $c - 2$ hosts, each from all $n$ nodes, and one own end from each of the $c$ groups. The number of valid answers is

$$n^{c-2} \prod_{i=1}^{c} s_i \qquad (c \ge 2).$$

7. The code goes the other way. It draws the hosts and the own ends, and then rebuilds the edges. A group is a leaf exactly when it has not been removed and no remaining host lies in it.

**Worked example:** Take `[["a"], ["b"], ["c", "d"]]`, so $c = 3$ and $n = 4$. We draw one host and three own ends. Suppose that the host is `d` and the own ends are `a`, `b` and `c`. The lowest group without a host is `["a"]`, so the first edge is `a-d`. The groups `["b"]` and `["c", "d"]` remain, so the last edge is `b-c`. There are $4 \cdot 1 \cdot 1 \cdot 2 = 8$ possible draws and eight valid answers.

**Why the match is one to one:** Encoding a valid answer is deterministic, so each answer gives one list of choices. For the other direction, the number of times that a group appears among the remaining hosts is its remaining degree minus one. The host list therefore fixes which group is the lowest leaf at each step, so decoding undoes encoding. Any list of choices also decodes to a valid answer, because each step joins one unremoved group to another unremoved group. A leaf has no remaining host, so the host is never in the leaf group itself. The lists and the answers are in bijection, and each list has probability $1 / (n^{c-2} \prod s_i)$.

**Finding leaves in linear time:** A pointer scans the groups from low to high numbers. When a removal turns a group into a leaf and the pointer has already passed that group, it is the lowest leaf and we use it next. Otherwise the pointer moves forward to the next leaf. The pointer never moves back, so the total work is $O(c)$. A heap also works and costs $O(c \log c)$.

**Why it is optimal:** The output has $c - 1$ edges, so any method needs $\Omega(c)$ time to write it. The rebuild step meets that bound. The $O(n)$ part comes from checking for repeated labels and from building the list of all nodes. Follow-up 4 removes it when only the sizes are known.

**Complexity:**

- `random_connecting_edges` takes $O(n)$ expected time and $O(n)$ space, because $c \le n$ when no group is empty. It makes $2c - 2$ random draws. The time is expected because a Python dictionary is used, and because the generator may retry a draw to avoid bias.
- `random_connecting_edges_for_graph` takes $O(n + m)$ expected time and space for $m$ input edges.
- `count_connecting_edge_sets` and `connecting_edge_set_at` use big integers with about $c \log_2 n$ bits. The count multiplies equal sizes as one power. The sizes add up to $n$, so there are fewer than $\sqrt{2n}$ distinct sizes and few large products. The index version reads the digits one at a time. That takes about $2c$ divisions of such a number, so its time grows quadratically in $c$.

**Variants:**

1. **Count the answers:** Use the formula above. With one group or none, the count is 1. The formula must not be used there, because its exponent would be negative.
2. **Pick an answer by index:** Read the index as a number with mixed bases. The first $c - 2$ digits have base $n$ and give the hosts. The next $c$ digits have bases $s_1, \dots, s_c$ and give the own ends. This version is also the best test tool, because a small case can be checked in full without any randomness.
3. **Start from a graph:** Find the components with a breadth-first search, and then call the base function. The search uses a list as its queue, so a long path cannot hit the recursion limit.

**Follow-ups:**

1. **Adding random cross edges until connected:** It produces valid answers, but the probabilities differ. Take sizes 1, 1 and 2, which have 8 answers. There are 5 cross pairs at the start. An answer that contains `a-b` has probability $\frac{1}{5}\left(\frac{1}{4} + \frac{1}{3}\right) = \frac{7}{60}$. An answer that joins both single nodes to the pair has probability $\frac{1}{5}\left(\frac{1}{3} + \frac{1}{3}\right) = \frac{8}{60}$. A uniform method gives $\frac{7.5}{60}$ to each. The number of choices at the second step depends on the first step, and this causes the bias. Equal sizes do not save the method. With four single nodes, each star has probability $\frac{12}{180}$ and each path has probability $\frac{11}{180}$.
2. **Uniform tree over the groups, then random ends:** A tree over the groups stands for $\prod s_i^{d_i}$ edge sets, where $d_i$ is the number of tree edges at group $i$. Trees that give large groups many edges stand for more answers, so they must be drawn more often. With sizes 1, 1 and 2, this method gives $\frac{1}{6}$ to some answers and $\frac{1}{12}$ to others. Drawing each host from all $n$ nodes corrects this, because a group is then hit in proportion to its size.
3. **Testing uniformity:** First check the bijection exactly. For small inputs, the index version must list the same sets as the brute force, each one once. Then run a chi-square test on the random version with fixed seeds, and set a strict limit so that a correct sampler rarely fails. Finally, confirm that the test rejects the two wrong methods above, because a test that accepts them has too little power.
4. **Only sizes are known:** Build the prefix sums of the sizes. Draw an integer in $[0, n)$ for each host, and use binary search to find its group and its offset in that group. The method then takes $O(c \log c)$ time and $O(c)$ memory, whatever $n$ is. Each edge is returned as two (group, offset) pairs, and the storage layer turns them into labels.
5. **Forbidden pairs:** The bijection no longer holds, because a host may not be allowed for its leaf. Rejection is still exact. We draw answers until one has no forbidden edge, but this is slow when many pairs are banned, and it never ends when no valid answer exists. A general method is Wilson's algorithm, which builds a uniform spanning tree with loop-erased random walks. We run it on the graph of groups, where each allowed node pair is one parallel edge. Check that this graph is connected before you start.
6. **Random bits:** Any exact sampler needs at least $\log_2$ of the count in fair random bits on average, which is $(c-2)\log_2 n + \sum \log_2 s_i$. Our draws have exactly this entropy, apart from what the generator loses to retries. A seeded generator has a finite state, so it cannot reach every answer when the count is larger than the number of states. Python's default generator has 19,937 bits of state, and a few thousand groups can exceed that. The output still behaves well for simulation. Use `random.SystemRandom` when an attacker must not predict the result.

**Pitfalls:**

- Attaching each group to a random earlier node gives a valid answer, but it cannot produce every tree. With four single nodes it reaches only $1 \cdot 2 \cdot 3 = 6$ of the 16 trees.
- Hosts must be drawn from all nodes, and never from the groups with equal weight.
- The host node itself must be the end of the edge. Redrawing it inside its group is also uniform, but it uses extra draws for nothing.
- Two groups need zero hosts and one edge. One group must return early, before the code asks for $c - 2 = -1$ draws.
- `random() * n` rounded down has a small bias. `randrange` and `choice` avoid it.
- An empty group has no node to join, so the task has no answer and the code raises `ValueError`.

**How to say it in the interview:**

1. "The answer needs $c - 1$ edges, and it forms a tree over the groups. I want uniform over whole edge sets, so I will count them first."
2. "Joining random pairs is tempting, but sizes 1, 1 and 2 give 7/60 for some answers and 8/60 for others."
3. "I will find a one-to-one match between answers and independent choices. The Prüfer code does this for trees, and I extend it by recording real nodes."
4. "The choices are $c - 2$ hosts from all nodes and one node from each group. That gives $n^{c-2} \prod s_i$ answers, and for single nodes it becomes Cayley's formula, $n^{n-2}$."
5. "To decode, I repeatedly take the lowest group with no remaining host and join it to the next host. A moving pointer makes this linear."
6. "I will test it by listing all answers for a small input, and then with a seeded chi-square test."
