# f043: K top selling books, solution

The source gave only a one-sentence summary, so this answer solves the version that `question.md` states.

**Clarifying questions:**

- Does the result hold titles only, or titles with totals? I return titles, best first.
- How are ties ordered, and does the tie rule also decide the last place? I use the smaller title for both.
- Can totals go down, for example after a return? This question matters most, because it changes the data structure. The base problem has sales only.
- Is `k` fixed when the object is created? I assume that it is. Variant 3 covers the other case.
- What happens when fewer than `k` books have sales? I return all of them.
- How do the read rate and the write rate compare? The problem reads after each write.

**Brute force:** Keep a dictionary from title to total. After each sale, sort all $n$ books by (total descending, title ascending) and take the first $k$. One update costs $O(n \log n)$ comparisons. A bounded heap over all books, as in `heapq.nsmallest`, lowers this to $O(n \log k)$, but it still visits every book.

**Optimal approach:** Keep the dictionary, and also keep the current top `k` as a small sorted list.

The key insight is that sales only raise totals. One sale changes one book, and that book can only move up. Every other book outside the list was already behind the last member, and it stays behind. The updated book is therefore the only one that can enter the list, and the books outside never need a search.

Each update does these steps:

1. Read the old total and store the new one.
2. If the old key is in the list, remove it.
3. If the list has a free place, insert the new key. If the list is full, insert the new key only when it beats the last member, and drop that member.
4. Return the titles in the list.

The key is `(-total, title)`. Normal tuple order then ranks a higher total first and settles ties by title.

If the updated book was already in the list, step 2 frees its place, so step 3 puts it back. If it was not in the list and the list is full, step 3 compares it with the last member.

**Why it is optimal:** Each call returns a new list of up to $k$ titles, so it must write $\Omega(k)$ entries once at least $k$ books have sales. The update meets that bound for fixed-length titles, because the binary search costs $O(\log k)$ comparisons and the list shift costs $O(k)$. The common alternative keeps a heap of size $k$ and sorts it for each answer. That costs $O(k \log k)$ per call and also needs a way to change a key inside the heap.

**Complexity:** Let $n$ be the number of different books and let titles have bounded length.

| Part | Time | Extra space |
|---|---|---|
| `TopSellers.record_sale` | $O(k)$ expected | $O(n)$ for totals, $O(k)$ for the list |
| `total` | $O(1)$ expected | none |
| Variant 1 `record_change` | $O(k + \log n)$ amortized | $O(n)$ |
| Variant 2 `record_sale` | $O(k + \log n)$ amortized | $O(\text{sales in the window})$ |
| Variant 3 `record_sale` | $O(\log n)$ comparisons and an $O(n)$ shift | $O(n)$ |
| Variant 3 `top(k)` and `rank` | $O(k)$ and $O(\log n)$ | $O(k)$ and none |

The word "expected" covers the dictionary lookups.

**Variants:**

- **Variant 1, returned copies:** The insight above fails here. When a member loses copies, an outside book may have to take its place. I keep the sorted top list and add a min-heap of `(-total, title)` keys for the books outside it.
  - Each change removes the book from the top list if it is there and pushes its new key into the heap. The best valid heap key then fills a free place or replaces the last member. One change moves one book, so one such step is enough.
  - Python's heap has no operation to change a key, so old keys stay in it. A key at the front is valid only if it matches the current total and the book is not in the top list. Other keys are thrown away.
  - Each change pushes at most two keys, and each key is popped at most once. This gives the amortized $O(\log n)$ part. The heap is rebuilt when it holds more than $2n + 16$ keys, which keeps the memory at $O(n)$.
- **Variant 2, recent sales only:** An expired sale is a return, so this class uses the structure from Variant 1. A queue holds the sales in time order. Each call first removes sales with `time - s >= window` and then adds the new one. Each sale enters and leaves once, so a single call can be slow after a quiet period, but the average cost stays low.
- **Variant 3, k given at read time:** A list for one fixed `k` cannot answer a larger `k`. I keep all books in one sorted list. The shift in an update is $O(n)$, but it is a fast memory move. A balanced tree or a skip list with subtree sizes makes the update and `rank` $O(\log n)$ and `top(k)` $O(\log n + k)$. Python's standard library has neither one, so I would name it and write the sorted list.

**Follow-ups:**

1. **Many more sales than reads:** Update only the dictionary for each sale, which costs $O(1)$ expected. Compute the top `k` when someone reads, in $O(n \log k)$, and cache it until the next sale. If readers accept a list that is a few seconds old, refresh it on a timer. The break-even point depends on the ratio of writes to reads, so I would measure it.
2. **Many servers:** Send all sales of one title to the same server by hashing the title. Each server then holds complete totals and its own top `k`. The global top `k` is among those lists, because a book in the global top `k` has fewer than `k` books ahead of it on its own server. A coordinator merges the $S$ sorted lists with a heap in $O(S + k \log S)$. If sales are split at random, the local top lists are not enough. A book can be second on every server and still have the highest sum, so the partial totals must be combined by title first.
3. **Many threads:** The update reads and writes both the dictionary and the list, so one lock should cover the whole method. The section is short because it costs $O(k)$. If the lock becomes a bottleneck, split titles over several shards with one lock each and merge on read. That merged answer may mix slightly different moments, so I would ask whether readers need one exact snapshot.
4. **Crashes:** Append each sale to a durable log before it is acknowledged, and save a snapshot of the totals from time to time with its log position. After a crash, load the snapshot and replay the rest of the log. Clients may send a sale again after a timeout, so each sale needs a unique id. The id is stored in the same transaction as the total, and a repeated id is ignored. The top list can be rebuilt from the totals.
5. **SQL:** Group the rows by title, sum the copies and sort with the same tie rule.

   ```sql
   SELECT title, SUM(copies) AS total
   FROM sales
   GROUP BY title
   ORDER BY total DESC, title ASC
   LIMIT 2;
   ```

   I ran this query in SQLite with the four sales from Example 1, and it returned Emma with 6 and Dune with 5. PostgreSQL and Snowflake accept the same syntax. Title order there depends on the collation, so it can differ from Python's order. For frequent reads, keep a table of totals that is updated as sales arrive.
6. **Too many books for memory:** Exact totals for every book need storage that grows with the number of books. The totals can move to disk, and the top list stays in memory. The base method still works, because one sale needs one lookup by title. If an approximate answer is enough, the Space-Saving algorithm keeps $m$ counters and also accepts sale sizes. Its estimate is never below the true total, and it is too high by at most $N/m$, where $N$ is the number of copies sold. I would tell readers that the list is approximate.

**Pitfalls:**

- Pushing a new heap entry for each sale without checking for old entries lists the same book twice.
- Keeping a total only for books in the list loses the history of a book that drops out and later returns.
- Comparing totals only, and forgetting the title, gives the wrong book in the last place after a tie.
- The base method gives wrong answers when a change is negative. It rejects such input with `ValueError`.
- In Variant 1, a book can leave the list and come back with the same total. The check for an old key must also ask whether the book is in the list now.
- Validation must run before any change, so that a rejected call leaves the totals as they were.

**How to say it in the interview:**

1. "I will confirm the rules first. Sales only add copies, `k` is fixed, ties go to the smaller title, and I return titles with the best first."
2. "The simple version keeps a dictionary and sorts all books after each sale. It costs $O(n \log n)$ per sale."
3. "Totals only grow and one sale changes one book. So only that book can enter the top list, and I never need to search the others."
4. "I keep the top `k` in a small sorted list. I remove the old key, compare the new key with the last member, and insert it if it belongs. That is $O(k)$, and returning `k` titles costs that much already."
5. "I will test a tie for the last place, a book that drops out and returns, and fewer than `k` books. I will also compare random runs with the sorting version."
6. "If returns are allowed, a member can fall, so I need the best outside book. I would add a heap for the other books and skip its outdated entries."
