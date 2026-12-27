# s097 solution: whether two people are connected through friendships

Only the title came from the source. The variants and follow-ups below are our own practice versions.

**Clarifying questions:**

- Does "connected" mean direct friends only, or any chain of friends? I assume any chain.
- Does a friendship always go both ways?
- Is there one query or many, and can friendships arrive or end between queries?
- Are people given as names or as numbers from 0 to $n - 1$?
- What should I return for the same person twice, or for a person with no friendships?
- Do you want only true or false, or also the chain?

**Brute force:** Keep a set of reached people that starts with `person_a`. Scan the whole friendship list, and when one person in a pair is reached, add the other one. Repeat until a full scan adds nobody. Let $m$ be the number of friendships and $p$ the number of people in them. Each useful scan adds at least one person, so there are at most $p + 1$ scans. The cost is $O(pm)$ time and $O(p)$ extra space.

**Optimal approach:** Treat people as nodes and friendships as undirected edges. Build a dictionary from each person to a list of friends, and store each friendship in both directions. Then run breadth-first search (BFS) from `person_a`. Return true when the search meets `person_b`, and return false when the queue becomes empty.

The key insight is that the search finds exactly the people whom `person_a` can reach. Suppose a chain exists and the search has found some person on it. The search later checks all friends of that person, so it also finds the next person on the chain. By induction it finds `person_b`. In the other direction, each person was found through a real friendship with someone already found. A true answer therefore has a real chain behind it.

**Union-find alternative:** Put each person in their own group, and merge the two groups of each friendship. Two people are connected exactly when they end in the same group. This is the better choice when friendships arrive between queries, and `FriendNetwork` implements it.

**Why it is optimal:** Any correct deterministic algorithm must read every friendship in the worst case. Ask about Ana and Ben when the list holds $m$ copies of (Cal, Dee). The correct answer is false. Suppose the algorithm answers without reading one of the pairs. Change that pair to (Ana, Ben). The algorithm sees the same data and still answers false, but the right answer is now true. The time bound is therefore $\Omega(m)$. The dictionary holds only people who appear in a friendship, so $p \le 2m$, and BFS takes $O(m)$ expected time. The two bounds match.

**Complexity:** The times are expected times because of hashing, and names count as constant length.

| Method | Time | Extra space |
|---|---|---|
| Repeated scans | $O(pm)$ | $O(p)$ |
| BFS or iterative DFS | $O(p + m)$, which is $O(m)$ | $O(p + m)$ |
| Union-find | $O(m\,\alpha(p))$ | $O(p)$ |

All rows assume $m \ge 1$. Here $\alpha$ is the inverse Ackermann function, which is at most 4 for any input size that fits in a computer. The union-find bound needs union by size together with path halving.

**Variants:**

1. **Return the chain:** Each person stores who found them. I walk back from `person_b` to `person_a` and reverse the list. BFS finds people in order of distance, so the chain has the fewest friendships. DFS also gives a chain, but it can be longer.
2. **Limited distance:** I store the number of steps beside each person in the queue. The search stops when the next person is already `max_steps` away, because nobody behind them is closer. Union-find cannot answer this version, because it does not keep distances.
3. **Friendships arrive between queries:** I keep one union-find in dictionaries. An add and a query each take $O(\alpha(p))$ amortized expected time. A new BFS for each query would cost $O(p + m)$ every time. A query about an unknown name does not store that name, so queries cannot grow the memory.
4. **First moment of connection:** I add the friendships in order and compare the two groups after each merge. The first match gives the count. The function does not read past that friendship.
5. **One-way follows:** I store each pair in one direction only and run the same BFS. The time does not change.

**Follow-ups:**

1. **Choice of method:** BFS, iterative DFS and union-find are all correct for one query. I choose BFS because it is short, it cannot overflow the call stack, and it gives a shortest chain if you ask for one next. I choose union-find when friendships arrive over time or when I do not want to store them all.
2. **Many queries on fixed friendships:** I label each group once. I start a BFS from each unlabeled person and give everyone it finds the same label. This takes $O(p + m)$ time, and each query then compares two labels in $O(1)$ expected time.
3. **Friendships can end:** A plain union-find cannot split a group. The simple answer is to keep sets of friends and run BFS for each query. If there are only removals and all operations are known in advance, I process them backward, so each removal becomes an add. If adds and removals are mixed but known in advance, I place the lifetime of each friendship on a segment tree over time and use a union-find with rollback. For live updates there are dynamic connectivity structures with $O(\log^2 p)$ amortized updates. I would name them and not write one in an interview.
4. **A real social network:** I would first ask whether the product needs any chain or only a short one. For any chain, a batch job labels the groups, and a query compares two labels. New friendships merge labels between batch runs, and ended friendships wait for the next run. For a short chain, I search from both people at once, expand one whole level of the smaller side each time, and stop when the two sides meet. Finishing whole levels keeps the first meeting on a shortest chain. With about $b$ new friends per person and distance $d$, the work is near $b^{d/2}$ on each side, where a one-sided search does about $b^d$. People with millions of friends need a cap or a cache.
5. **The list does not fit in memory:** Union-find reads the pairs once from disk and keeps only $O(p)$ entries. With several machines, each one runs union-find on its share and sends on only the pairs that caused a merge. That is at most $p - 1$ pairs per machine, and a final union-find joins them.
6. **One-way follows with union-find:** It does not work. A group is symmetric, but following is not. With Ana following Cal and Ben following Cal, union-find puts Ana and Ben together, although neither one can reach the other. I use BFS on the directed pairs.

**Pitfalls:**

- Each friendship needs two entries in the dictionary. If one is missing, the third example fails.
- The same person needs care. A search that checks only friends misses the case of a person with no friendships.
- Use `friends.get(person, ())` for lookups, because `friends[person]` raises `KeyError` for an unknown name.
- Mark a person when they enter the queue. If you mark them when they leave it, the queue can fill with copies.
- Avoid a recursive DFS. A chain of 100,000 people goes far past Python's default recursion limit of 1000.
- In union-find, merge the two roots and compare `find(a)` with `find(b)`. The stored parents may be out of date.
- If the interviewer gives numbered people and you use lists, check the range. A label of -1 silently reads the last entry of a Python list.

**How to say it in the interview:**

1. "Let me confirm the rules. Friendship goes both ways, a chain of any length counts, and a person is connected to themselves. Is the list fixed, or do friendships arrive between queries?"
2. "This is a graph question. People are nodes, friendships are edges, and I need to know whether two nodes lie in the same connected component."
3. "Scanning the list again and again is slow, so I build a dictionary from each person to their friends, in both directions. Then I run BFS from the first person with a visited set."
4. "The time and the space are linear in the number of friendships. I cannot do better in the worst case, because one unread friendship could be the missing link."
5. "I will trace Ana and Eli. From Ana the search finds Ben and Cal, the queue becomes empty, and Eli was never found, so the answer is false. I will also check the same person and an unknown person."
6. "If friendships arrive between queries, I switch to union-find. If you want the shortest chain, I keep BFS and store who found each person."
