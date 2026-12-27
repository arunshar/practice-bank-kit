# a080 solution: Family tree: are two people related

**Clarifying questions:**

- What does "related" mean here? Is a shared ancestor required, or does any chain of family links count?
- Is a person related to themselves, and is a parent related to a child?
- Are two parents of the same child related? This question separates the two meanings quickly.
- What does the input look like? It could be parent and child pairs, linked person objects, or a map of children.
- Can a person have one recorded parent, or more than two? Can the input hold separate families?
- Is there one query or many, and do the records change between queries?

The report did not define "related", so the first question decides the whole solution. This write-up uses the shared ancestor rule that the source page chose.

**Brute force:** For each query, test every person $x$. Search down from $x$ and check whether it reaches both $a$ and $b$. This costs $O(n(n + m))$ time for one query and $O(qn(n + m))$ for all queries, where $m$ is the number of records. At the stated limits that is about $100 \times 10^4 \times 3 \times 10^4 = 3 \times 10^{10}$ steps, which is too slow.

**Optimal approach:** The key insight is to search upward from the two people in the query. Only their ancestors matter, and an upward search finds exactly those.

1. Store the parents of each person. This reverses the direction of the records.
2. Run a breadth-first search (BFS) from $a$ over parent links, and keep every visited person in a set. The set includes $a$.
3. Run a second BFS from $b$. Return true at the first person who is already in the set of $a$.
4. Return false when the second search ends without a match.

The search from $a$ visits a person exactly when that person is an ancestor of $a$, and the same holds for $b$. A match is therefore a shared ancestor, and every shared ancestor would be met. A visited set is needed because one ancestor can be reached through several lines.

The candidate also reported using BFS and checking for overlap, and a reader called the question a variant of an ancestor problem. Depth-first search with an explicit stack works equally well here. BFS has the extra benefit that it gives the generation counts for variant 2.

**Why it is optimal:** One query needs time linear in the records in the worst case. Take a family where $a$ sits alone and $b$ is the youngest person in a second group. Every record $[p, c]$ belongs to the second group, and $c$ is $b$ or an ancestor of $b$. The correct answer is false. Suppose an algorithm answers without reading some record $[p, c]$. Replace its parent $p$ with $a$. The records stay acyclic because $a$ has no parents, but now $a$ is an ancestor of $b$ and the answer is true. The algorithm cannot tell the two inputs apart, so it must read all $m$ records.

The $n$ term comes from allocating one list per person. A dictionary that holds only the people named in records would remove it. The bound covers one query. It does not show that $O(q(n + m))$ is the best possible for $q$ queries, and follow-up 1 does better on many inputs.

**Complexity:** Reading and checking the records takes $O(n + m)$ time. Each query takes $O(n + m)$ time in the worst case, so the total is $O(q(n + m))$. The space is $O(n + m)$. At the stated limits the total is a few million steps.

**Variants:**

1. **One family by any link:** Treat each record as a link in both directions, and label the connected groups once. Two people are in one family when their labels match. This takes $O(n + m + q)$ time. Union-find also works, and it is the better choice when new records keep arriving. Example 2 shows the difference, because persons 0 and 1 are joined through their child but share no ancestor.
2. **How they are related:** Run the BFS from both people to the end and keep the distances. Among the shared ancestors, choose the smallest sum of distances, and then the smallest label. This takes $O(n + m)$ time. Stopping at the first match in the second search is wrong here, because that match minimizes only the distance from $b$. The two distances $d_a$ and $d_b$ also give the usual name. When both are at least 2, the people are cousins of degree $\min(d_a, d_b) - 1$, removed $|d_a - d_b|$ times.

**Follow-ups:**

1. **Many queries:** Call a person with no recorded parents a founder. Two people share an ancestor exactly when they share a founder. In one direction, a shared founder is a shared ancestor. In the other direction, start at a shared ancestor and keep moving to any parent. The records are acyclic and finite, so this climb ends at a founder, and that founder is above both people. I process people with parents before children and give each person a bit mask of their founders. A person's mask is the OR of the masks of their parents. A query is one AND. With $f$ founders and machine words of $w$ bits, the preparation takes $O(n + m \lceil f/w \rceil)$ time plus the cost of creating the founder masks, which is at most $O(f \lceil f/w \rceil)$. Each query takes $O(\lceil f/w \rceil)$ time. The masks need at most $n \times f$ bits, which is about 12.5 MB when both are 10,000. If the queries repeat a few people, caching their ancestor sets is simpler.
2. **All relatives:** Climb from the person to collect every ancestor. Then search down from all of those ancestors together with one shared visited set. The result is every descendant of every ancestor, which is the definition of a relative. This takes $O(n + m)$ time, plus the sort for ordered output.
3. **Another representation:** The search only needs one operation, which returns the parents of a person. If the objects have parent links, use them directly and keep object identities in the visited set. If the input is a map of children, reverse it once in $O(n + m)$ time. If an interviewer shows an unusual format, write a small `parents_of(person)` function first and keep the search unchanged.
4. **New records:** The plain BFS version only appends to a parent list, so an update takes $O(1)$ time and queries stay the same. With founder masks, a newborn is cheap because nobody is below them yet. A newly found parent for an existing person changes the masks of that person and of all their descendants, so I would recompute that part. If the updates are not trusted, check first that the new parent is not already a descendant of the child.

**Pitfalls:**

- Undirected connected components give the wrong answer for the shared ancestor rule. Two parents of one child would count as related.
- Searching down from $a$ and $b$ finds shared descendants, which is a different question.
- Leaving a person out of their own ancestor set breaks the parent and child case and the case where $a = b$.
- A search without a visited set can take exponential time, because the number of ancestor lines can double in each generation.
- The usual lowest common ancestor code assumes one parent per person, and it fails when a person has two.
- A recursive search can pass Python's default recursion limit of 1000 on a chain of 10,000 people. The code here uses loops only.
- A negative label would silently read from the end of a Python list, so the code checks every label.

**How to say it in the interview:**

1. "First I want to define related. I suggest that two people are related if they share an ancestor, and each person counts as their own ancestor. Two parents of one child are then not related. Is that what you want?"
2. "The input is a graph and not a simple tree, because each person can have two parents. I will turn it into a map from each person to their parents."
3. "I search upward from the first person and store all ancestors. Then I search upward from the second person and stop at the first overlap."
4. "Each person is visited at most once per search, so a query takes $O(n + m)$ time and space."
5. "Let me trace the pair 1 and 3. The ancestors of 1 are 1 and 0. The search from 3 visits 3, 2 and 0, and 0 is in the set, so the answer is true. Two parents of one child give false."
6. "If there were many queries, I would compute the set of founders above each person once and intersect those sets as bit masks."

**About the source example:** The expected output `[true,true]` is correct under the shared ancestor rule. It does not separate the two meanings of "related", because connected components give the same output. Example 2 in the question file does separate them.
