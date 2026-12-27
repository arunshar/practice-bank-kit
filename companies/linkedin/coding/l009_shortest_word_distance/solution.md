# l009 solution: Shortest word distance with repeated queries

**Clarifying questions:**

- Is the list fixed after construction? The source says that it is, so the preparation runs once.
- Are both query words present and different? The source promises both. I still raise `ValueError` for a bad query, because a silent infinity or zero would hide a caller's bug.
- Can one word fill a large share of the list, and can the same pair repeat? The answer decides whether the simple query is fast enough.
- Is the match case-sensitive? I assume an exact match.

**Brute force:** For each query, compare every position of the first word with every position of the second. Finding the positions takes a scan of all $n$ words. The comparison takes $O(k_1 k_2)$ time, where $k_1$ and $k_2$ are the numbers of copies. A better baseline scans the list once per query and costs $O(n)$. With $10^5$ words and $10^5$ queries, that baseline takes about $10^{10}$ steps.

**Optimal approach:** Store the positions of each word once, and let each query read only the two lists it needs.

1. In the constructor, walk through the list and append each index to the list of its word. The indices arrive in increasing order, so each position list is already sorted.
2. For a query, put one pointer at the start of each position list.
3. Record the gap between the two current positions, and then advance the pointer at the smaller position.
4. Stop when one pointer runs off its list.

The key insight is the reason for step 3. Suppose that the current positions are $a_i < b_j$. Every later position in the second list is larger than $b_j$, so it is even farther from $a_i$. The pair $(a_i, b_j)$ is therefore the best remaining pair for $a_i$. That gap is already recorded, so $a_i$ can be dropped. The same argument holds with the roles swapped. When one list ends, every position in it has met its best remaining partner, so the search is complete.

**Why it is optimal:** Queries read only the index, so the constructor must read nearly the whole list. Take a list with "a" at the front, "b" at the end and other words between them. Changing any middle word to "b" lowers the answer, so an algorithm that skips a middle word can be wrong. The preparation therefore needs $\Omega(n)$ time.

The query is also tight for this index when the two words are equally common. Let $a_i = 10i$ and $b_i = 10i + 5$ for $i = 0, \dots, k-1$. The answer is 5, but moving any single $b_i$ to $10i + 4$ makes it 4. A query that sees only the two sorted lists must read every $b_i$, so it needs $\Omega(k)$ steps. This argument does not cover an index that stores extra answers, and it does not cover lists of very different lengths. Variant 3 and follow-up 4 use those two openings.

**Complexity:** Let $L$ be the total number of characters.

| Step | Time | Extra space |
| --- | --- | --- |
| Constructor | $O(n + L)$, because each word is hashed once | $O(n)$ positions plus the distinct words |
| One query | $O(k_1 + k_2)$, plus hashing the two words | $O(1)$ |

People usually treat words as short and call the constructor $O(n)$. That matches the source.

**Variants:**

1. **Single query:** `shortest_distance_once` keeps the latest position of each word while it scans. When it sees one of the words, the closest earlier partner is the latest copy of the other word. It takes $O(n)$ time and $O(1)$ extra space, and it works on a stream.
2. **Equal words allowed:** `shortest_distance_allow_same` uses the same scan. When the words are equal, the partner is the previous copy of the same word. The code reads the partner before it updates the latest position, so a copy never pairs with itself.
3. **Uneven counts and repeated pairs:** `SkewedWordDistance` adds two changes.
   - When one word is rare, it takes each rare position and runs a binary search in the longer list. Only the neighbors on the two sides can be closest. This costs $O(k_{\min} \log k_{\max})$, and the code uses it only when the estimate is below $k_1 + k_2$.
   - It stores the answer for each pair. The key puts the two words in sorted order, because the distance is symmetric. A repeated pair then costs only a few dictionary lookups. The store grows with the number of distinct pairs asked, which is at most the number of queries.

**Follow-ups:**

1. **What are the two costs?** "The preparation is $O(n)$ time and space, and it happens once. Each query is $O(k_1 + k_2)$ time and $O(1)$ extra space, where $k_1$ and $k_2$ count the copies of the two words. In the worst case the two words fill the list, and one query is $O(n)$."
2. **Why prepare for repeated queries only?** One query must read the list anyway, so an index saves nothing and costs $O(n)$ memory. The scan needs two integers. With $q$ queries, repeated scans cost $O(nq)$. The index pays the $O(n)$ scan once, and each query then skips all the unrelated words.
3. **What is the worst total cost?** Two words that each fill half of the list cost about $n$ steps per query. With $10^5$ queries on that pair, the total is about $10^{10}$ steps. Storing answers removes the repeats, but it does not fix one common word paired with many rare words. Binary search fixes that case.
   - With both changes, the sum of $k_{\min}$ over $q$ distinct pairs is at most $2n\sqrt{q}$, and binary search adds a log factor.
   - To see this, pick a threshold $T$. Pairs with $k_{\min} \le T$ add at most $qT$.
   - In the other pairs, both words have more than $T$ copies, and fewer than $n/T$ words are that common. For each of them, the counts of its partners add up to at most $n$, so these pairs add at most $n^2/T$.
   - Setting $T = n/\sqrt{q}$ gives the bound. At the given limits it is about $6.3 \times 10^7$, compared with $10^{10}$.
4. **Can every first query be fast?** Yes, with more preparation. Call a word heavy when it has more than $\sqrt{n}$ copies, so there are fewer than $\sqrt{n}$ heavy words. For each heavy word, sweep the list in both directions and store its distance to every distinct word. A query with a heavy word is then a lookup, and a query with two light words merges at most $2\sqrt{n}$ positions. The preparation takes $O(n\sqrt{n})$ time, and the table holds up to $\sqrt{n}$ rows with one entry per distinct word. Heavy words use up positions, which leaves fewer distinct words. With $h$ heavy words there are at most about $h(n - h\sqrt{n})$ entries, and the maximum is near $n\sqrt{n}/4$, or about 8 million here. I would build the table only when the worst single query matters.
5. **What about appended words?** A new word gets a larger index than all earlier ones, so appending it to its position list keeps the list sorted and costs $O(1)$ on average. The base class needs no other change. Stored answers can become stale, because a new copy may be closer. The simplest fix is to save the two list lengths with each answer and recompute when either one has changed. Insertions in the middle shift later positions, so they need a different structure.

**Pitfalls:**

- In Python, a `defaultdict` creates an empty entry when a query names a missing word. The usual loop then returns infinity. The code uses a plain dictionary and checks both words first.
- After a binary search, `common[right - 1]` with `right == 0` reads the last element of the list. The code checks `right > 0` first.
- Moving both pointers after each comparison skips pairs and gives wrong answers.
- Stopping at the first copies of the two words is wrong, because later copies may be closer.
- A stored answer under the key `(word1, word2)` misses the swapped query unless the key is normalized.
- Quoting only the query cost leaves out half of the answer. The reports say that interviewers ask for the complexity directly.

**Round context from the source:**

- One session asked this after Largest Number (LeetCode 179), and another asked it after a dictionary lookup for phone keypad digits. The interviewers wanted the optimal solution to both questions.
- Some screens have no behavioral or project part and begin with the two coding questions.
- The practice target is an optimal solution in less than 10 minutes, with both costs said aloud. For a timed practice of 60 minutes, pair this problem with LeetCode 179 or LeetCode 17.

**How to say it in the interview:**

1. "The list is fixed and there are many queries, so I will pay for one pass up front and keep the queries small."
2. "I store the sorted positions of each word in a hash map. They come out sorted because I scan from left to right."
3. "For a query I walk through the two position lists with two pointers. I advance the smaller position, because the other list only moves farther away from it."
4. "Let me trace 'makes' at 1 and 4 against 'coding' at 3. The gaps are 2 and then 1, so the answer is 1."
5. "The preparation is $O(n)$ time and space. A query is $O(k_1 + k_2)$ time and $O(1)$ extra space."
6. "If one word is very common, I would binary search from the rare word's positions, and I would store the answers for repeated pairs."
