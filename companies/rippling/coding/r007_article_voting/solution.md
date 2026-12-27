# r007: Solution

The source example passes as written.

**Clarifying questions:**
1. How do I order articles with equal scores? I propose the smaller id first.
2. Do articles without votes appear in the top K? I include them with score 0.
3. What should a vote for an unknown article do? I raise an error and change nothing.
4. If a user removes a vote and then votes the other way, is that a flip? I treat it as a first vote.
5. Does `get_top_k` run after almost every vote, or only now and then? The answer decides the data structure.

**Brute force:** Keep one log of all votes. To answer a query, replay the log, rebuild each vote and each score, and sort the articles. With $V$ logged votes and $N$ articles, a flip query costs $O(V)$ and a top-K query costs $O(V + N \log N)$. The test file uses this version as its reference.

**Optimal approach:** Store the current state, and send every change through one transition. Three tables are enough.

- `votes[(user_id, article_id)]` holds $+1$ or $-1$. A missing key means that there is no vote, which counts as 0.
- `scores[article_id]` holds the current score.
- `flips[user_id]` is a list of article ids, with the oldest flip first.

The key insight is that all rules follow from the old vote and the new vote. The score changes by `new - old`. A flip happened exactly when both values are nonzero and different.

| Old vote | New vote | Score change | Flip |
|---|---|---|---|
| none | up | $+1$ | no |
| none | down | $-1$ | no |
| up | up | $0$ | no |
| down | down | $0$ | no |
| up | down | $-2$ | yes |
| down | up | $+2$ | yes |
| up | none | $-1$ | no |
| down | none | $+1$ | no |

New flips go to the end of the list, so the newest $k$ flips are the last $k$ entries. The slice `flips[-1:-k-1:-1]` walks backward and stops after $k$ entries. It never copies the whole list.

For the base version, `get_top_k` keeps the best $k$ keys `(-score, article_id)` with a heap of size $k$ while it scans the scores. The smallest key belongs to the best article, and the id breaks ties in the right direction.

**Why it is optimal:** A flip query that returns $k$ ids must write $k$ ids, so $O(k)$ cannot be improved. A vote does a constant number of dictionary steps, and no method can do less than constant work.

The claim for top-K depends on the design. Suppose votes only update an unordered score table. A read must then look at all $N$ scores, because a score that it skips could be the highest one. So the read needs $\Omega(N)$ time, and the heap adds only the factor $\log k$. Variants 2 and 3 avoid the scan because they do more work on each vote.

**Complexity:** $N$ is the number of articles, $P$ is the number of stored votes, and $F$ is the number of flips. Dictionary costs are expected costs. Each row uses the vote cost of its own class.

| Class | Vote or removal | `get_top_k` | Extra space for ranking |
|---|---|---|---|
| `ArticleVotingSystem` | $O(1)$ | $O(N \log k)$ | $O(k)$ during the read |
| `ReadHeavyVotingSystem` | $O(\log N)$ search plus $O(N)$ shift | $O(k)$ | $O(N)$ |
| The same with a balanced tree | $O(\log N)$ | $O(\log N + k)$, or $O(k)$ with a pointer to the first key | $O(N)$ |
| `StreamingVotingSystem` | $O(\log N)$ amortized | $O(k \log N)$ amortized | $O(N)$ |

A flip query costs $O(k)$. The tables need $O(N + P + F)$ space. `add_article` costs $O(1)$ in the base class, and in the other two it adds one insertion into the ranking.

**Variants:**
1. **Last three flips:** Give each user a `deque(maxlen=3)` and add each new flip on the left. A fourth flip pushes out the oldest one. The read returns at most three ids, so it is $O(1)$, and each user needs constant memory for flips.
2. **Many reads:** Keep the keys `(-score, article_id)` in sorted order. A vote removes the old key and inserts the new one, and a read takes the first $k$ keys. The Python standard library has no balanced tree, so the code uses a sorted list with `bisect`. Finding the position takes $O(\log N)$, but the list then shifts up to $N$ entries. In the interview, say this openly and name a balanced tree, a skip list or `sortedcontainers.SortedList` as the production choice.
3. **Votes and reads that alternate:** Keep a heap and push `(-score, article_id)` on every score change. Do not search for the old entry. A read pops entries and compares each one with `scores`. A stale entry is dropped, and the $k$ winners go back into the heap. Each stale entry is popped once, so its cost belongs to the vote that pushed it. The heap is rebuilt from the score table when it holds more than $2N$ entries. At least $N$ pushes come between two rebuilds, so the rebuild adds $O(1)$ amortized time per push. One single vote can still cost $O(N)$.
4. **Recency in the ranking:** The source gives no rules, so ask for them first. If the rule is that the most recently changed article wins a tie, store a counter value for each score change and use the key `(-score, -last_change)`. The rest of the design stays the same. This version is not in the code.

**Follow-ups:**
1. **Remove a vote:** Set the new vote to "none" in the same transition. The score changes by minus the old vote, and the key is deleted. The removal is not a flip, and earlier flips stay because the history only grows. Deleting the key also makes the next vote a first vote.
2. **Many voters at once:** A vote reads the old value, writes the new one, changes the score and may add a flip. Two threads that both read the same old vote would apply the change twice. One lock around each public call is correct, and it is what the code does. To allow more parallel work, take one lock per article for the vote and the score. A second lock per user must then protect the flip list, because one user can vote on two articles at once. Take the locks in a fixed order, article first and user second, to avoid a deadlock. With locks per article, `get_top_k` no longer sees one consistent moment unless it reads a snapshot.
3. **Read-heavy or write-heavy:**
   - With rare reads, use the scan with a heap of size $k$, because votes stay $O(1)$.
   - Scores are integers, so bucket sort is another choice for rare reads. It costs $O(N + R)$, where $R$ is the gap between the highest and the lowest score. Subtract the lowest score first, because scores can be negative.
   - With votes and reads that alternate, use the heap with stale entries.
   - With very frequent reads, use an ordered structure. If a slightly old answer is fine, cache the top list and refresh it every second.
4. **Database:** Use a table `votes` with primary key `(user_id, article_id)`, a table `articles` with a `score` column, and a table `flips` with a growing sequence number. One transaction locks the article row, reads the old vote, writes the new vote, applies `score = score + delta` and inserts the flip. Locking the article row also covers a first vote, when no vote row exists yet. An index on `flips(user_id, seq DESC)` serves the flip query. An index on `articles(score DESC, article_id)` serves the top list.
5. **Viral article:** All votes for it wait for the same lock or row. Write the vote row at once and put the score change into one of several counter shards for that article. The real score is the sum of the shards. A background job adds them up, so the ranking lags by a short time. The vote row still prevents double counting.
6. **Endless history:** Ask for the largest `k` that the product needs. If there is a limit $m$, keep a deque of length $m$ per user in memory and move older flips to disk. Without a limit, store the history in pages and read from the newest page backward.

**Related practice:** The source names three public practice problems. Top K Frequent Words and Top K Frequent Elements train the top-K part, and Maximum Frequency Stack is the closest one to the recency version. Write the heap with stale entries once on Top K Frequent Elements, and then add score updates.

**Pitfalls:**
- A flip changes the score by 2. Adding only 1 leaves the old vote in the total.
- `flips[::-1][:k]` gives the right answer, but it copies the whole history and breaks the $O(k)$ rule.
- `flips[-k:]` with `k = 0` returns the whole list. The backward slice returns an empty list.
- A vote by another user on the same article is not a flip. The key must contain both ids.
- Sorting on `(score, article_id)` in reverse puts the larger id first on a tie.
- In the lazy heap, a score that goes from 1 to $-1$ and back to 1 leaves two entries that both look current. Without a check for copies, the article appears twice in the result.
- The lazy heap must put the winners back after a read. Otherwise the next read misses them.
- A new article needs an entry in the ranking before its first vote, because score 0 beats a negative score.

**How to say it in the interview:**
1. "I will first write the table of old vote and new vote, because the score change and the flip rule both follow from it."
2. "I store one vote per user and article, one score per article, and one list of flips per user."
3. "All three vote calls use one function. It returns early on a repeat, adds new minus old to the score, and records a flip only when both votes exist and differ."
4. "New flips go to the end, so I read the last k entries backward. That is O(k), and it does not depend on the history length."
5. "For top K I start with a heap of size k over all scores, with the smaller id first on ties. If you expect many reads, I would keep an ordered set and pay O(log N) for each vote."
6. "I will test a repeated vote, both flip directions, one article flipped twice, more than k flips, and a tie. Then I can add vote removal and a lock."
