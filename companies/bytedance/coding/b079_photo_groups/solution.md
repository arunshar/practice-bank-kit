# b079 solution: count photo groups by similarity

The source gives one practice case, with the groups {0, 1} and {2, 3} and the answer 2. The code returns 2 for it. The other examples are our own.

**Clarifying questions:**

- Is the table always square and symmetric, and should I check that? The source promises both. I check them and raise an error.
- Is the diagonal always 1? The answer does not depend on it, so I ignore it.
- Does similarity really carry over through a chain? The question says that it does.
- Do you want one solution or two? Some interviewers ask for both union-find and DFS.
- How large is $n$? This decides whether an $n \times n$ table is a sensible input at all.
- Can there be zero photos? I return 0.

**Brute force:** Compute for every pair whether any chain joins it. Warshall's method does this with three nested loops: for each middle photo $k$, set $\text{reach}[i][j]$ when $i$ reaches $k$ and $k$ reaches $j$. Photos in one group then have equal rows, so the answer is the number of distinct rows. This takes $O(n^3)$ time and $O(n^2)$ space. The tests use this method as their check.

**Optimal approach:** Treat each photo as a node and each 1 off the diagonal as an undirected edge. A photo group is then a connected component. The source points out that this is the same task as counting friend circles or provinces. Scan the photos from $0$ to $n - 1$. When a photo has not been reached yet, add 1 to the count and run a BFS that marks everything it can reach.

The key insight is that one search marks exactly one whole group. It cannot leave the group, because it only follows links. It cannot miss a member, because a chain leads to each one. So each group adds 1 at its smallest photo and is skipped at its other photos.

The neighbours of a photo are the 1s in its row, so no adjacency list is needed.

**The DFS version:** The code uses a queue. If the interviewer asks for DFS, change `popleft()` to `pop()`, so that the newest photo is taken first. The order of the visits changes, but each search still marks exactly one group, so the count and the bounds stay the same. `list_photo_groups` in `solution.py` already uses a stack in this way.

**Why it is optimal:** Take the table with 0 in every cell off the diagonal, where the answer is $n$. Suppose that a correct algorithm skips both cells of some pair $(i, j)$ on this table. Change those two cells to 1. The algorithm sees the same input and still answers $n$, but the right answer is now $n - 1$. So a correct algorithm must read at least one cell for each of the $n(n-1)/2$ pairs on this input. The worst case is therefore $\Omega(n^2)$, and the BFS matches it.

**Complexity:**

- **Time:** The cost is $O(n^2)$. Each photo enters the queue once, and its row of $n$ cells is scanned once. The input check also reads each cell a constant number of times.
- **Space:** The visited array and the queue take $O(n)$ beyond the input.

**Variants:**

1. **Union-find (reported):** Start with $n$ groups. For each 1 above the diagonal, join the two sets, and subtract 1 only when the sets were different. The source suggests being able to write `find` and `union` in five minutes. With union by size and path halving, the time is $O(n^2 \alpha(n))$, where $\alpha$ is the very slowly growing inverse Ackermann function. Union by rank with full path compression has the same bound. The space is $O(n)$. The same class handles photos and links that arrive over time, because a new photo adds 1 and a successful link subtracts 1.
2. **Return the groups:** The search gives every photo a group number. The outer loop visits photos in increasing order and appends each one to its group, so every list comes out sorted without a sort. The time stays $O(n^2)$.
3. **Pairs in place of a table:** Union-find reads the $m$ pairs once and keeps only $O(n)$ memory, so the pairs can be a stream. The time is $O(n + m\,\alpha(n))$. The $\Omega(n^2)$ bound above does not apply, because the input is now much smaller for a sparse graph.
4. **Scores and thresholds:** A separate search for each of $q$ thresholds costs $O(q n^2)$. I build one maximum spanning tree with Prim's algorithm in $O(n^2)$, and then sort its $n - 1$ scores. At threshold $t$ the answer is $n$ minus the number of tree scores that are at least $t$, and a binary search finds it. The total is $O(n^2 + (n + q) \log n)$.
   - **Why the tree is enough:** Take a pair with a score $s \ge t$. If some tree edge on the path between the two photos had a score below $s$, then swapping it for this pair would give a tree with a larger total. That contradicts the maximum. So the whole path has scores of at least $s$, and the tree edges at threshold $t$ join the same photos as all the pairs do. Those edges form a forest, and each one lowers the count by 1.

**Follow-ups:**

1. **Search or union-find:** I prepare both, because some interviewers ask for both. The source leans toward union-find, because it finds that version cleaner to present and it extends best to links that arrive over time. My own first choice for a fixed table is a graph search, because it is short and has no $\alpha(n)$ factor. I choose union-find when links arrive over time, when the input is a list of pairs, or when workers must merge partial results. A recursive DFS is also correct, but a chain of $n$ photos makes the depth equal to $n$, and Python's default limit is 1000. All the code here is iterative.
2. **Half of the table:** Union-find needs only the cells above the diagonal, because each link appears there once. That halves the reads and leaves the order of growth unchanged. A BFS needs the full row of a photo, so with half a table it must read cell $(\min(i,j), \max(i,j))$. My code still reads both halves once, because it checks the symmetry. I would drop that check if the caller guarantees it.
3. **A faster search:** The asymptotic bound is already tight for reading cells one at a time, so I would reduce the constant. I can pack each row into bits and keep a bit mask of unreached photos. The step `row & unreached` finds all new photos at once, so the search needs about $n^2 / 64$ word operations. Packing the rows still reads every cell once, so this helps most when the table already arrives as bits.
4. **Ten million photos:** The table would have $10^{14}$ cells, which is 12.5 TB even at one bit per cell. I would avoid comparing all pairs. An embedding model gives each photo a vector, and an approximate nearest neighbour index proposes candidate pairs. I score those pairs and feed the accepted ones to union-find, which needs only $O(n)$ memory.
   - Workers can process shards in parallel. Each worker keeps only the links that joined two sets, which is at most $n - 1$ links, and a final union-find merges them.
   - The index can miss a true pair, and a missed pair can split a group. I would measure recall on a labeled sample before I trust the count.
5. **A removed link:** Union-find cannot split a set. Only the group that held the link can change, so I search again inside that group. With $k$ members, this costs $O(k^2)$ on the table. If all updates are known in advance, I can process them offline with a segment tree over time and a union-find that supports undo.
6. **A table that is not symmetric:** The word "group" then needs a definition. If one direction is enough, I treat each 1 as an undirected link. If both direct entries must be 1, I use the AND of the two cells. If photos must reach each other along directed chains, the groups are strongly connected components, and Tarjan's or Kosaraju's algorithm finds them in $O(n^2)$ on a table. I ask, and I do not pick silently.
7. **Long chains:** This effect is called chaining, and it comes from the rule in the question. I would first raise the threshold and look at the group sizes, and variant 4 makes that cheap. A stricter rule can require each photo to look like a chosen representative, or like every member of the group. The strictest version asks for the fewest groups in which every pair is similar. That is the clique cover problem, which is NP-hard, so a product would use a heuristic such as complete linkage clustering.
8. **Table or list of pairs:** Let $m$ be the number of similar pairs, so $m \le n(n-1)/2$.

   | Input | Method | Time | Extra space |
   |---|---|---|---|
   | Table | BFS or DFS | $O(n^2)$ | $O(n)$ |
   | Table | Union-find | $O(n^2 + m\,\alpha(n))$ | $O(n)$ |
   | Pairs | Union-find | $O(n + m\,\alpha(n))$ | $O(n)$ |
   | Pairs | Build adjacency lists, then BFS or DFS | $O(n + m)$ | $O(n + m)$ |

   The table costs $n^2$ steps even when almost no photos are alike, because the zeros must be read too. The list costs time only for the $n$ photos and for the pairs that exist. The source gives the same advice for a sparse input: move to adjacency lists and keep the same algorithm. Take $n = 100{,}000$ photos and $m = 500{,}000$ pairs. The table has $10^{10}$ cells, while the list has 500,000 entries. When almost every pair is similar, $m$ is close to $n^2/2$ and the two inputs cost about the same.

**Pitfalls:**

- Counting the 1s, or the pairs, does not give the answer. A triangle has three links but lowers the count by only 2.
- Calling union for both $(i, j)$ and $(j, i)$ does not change the answer, but it doubles the number of union calls. Only the cells above the diagonal are needed.
- The count must go down only when the two sets were different. Repeated links would otherwise be subtracted twice.
- A search that looks only at $j > i$ is wrong for BFS. With the links 0-4, 4-1, 1-3 and 3-2, the search must go back to smaller numbers.
- A photo must be marked when it enters the queue. If it is marked later, the queue can hold many copies of it.
- This is not the island problem. The table cells are links between photos, so a 1 in the cell to the right or below says nothing about this 1.
- A zero on the diagonal does not remove the photo. A solution that finds photos by looking for `is_similar[i][i] == 1` breaks here.
- In Python, index `-1` reads the last photo silently, so the pair version checks each index.

**How to say it in the interview:**

1. "I will confirm the rules: the table is symmetric, similarity carries over through chains, and a lonely photo is its own group."
2. "Photos are nodes and the 1s are undirected edges, so I am counting connected components."
3. "I can count with a graph search or with union-find. I will start with the search. I scan the photos. Each one that I have not reached starts a new group, and a BFS marks the rest of that group."
4. I write the code, and I mention that I mark a photo when I queue it and that I avoid recursion because a chain can be long.
5. "I will trace five photos with the links 0-3, 3-4 and 1-2. I expect 2, and photo 4 is reached only through photo 3."
6. "The time is $O(n^2)$ and the extra space is $O(n)$. The time cannot improve in the worst case, because an all-zero table forces me to look at every pair. With a list of pairs as input, union-find takes time close to the number of pairs. I can write that version next if you want to see both."
