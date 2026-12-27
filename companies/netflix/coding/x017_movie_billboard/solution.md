# x017: Billboard title picker without an immediate repeat, solution

**Clarifying questions:**

- Does the rule block only the previous title, or should every title get a turn before one comes back? I confirm A, B, A, B, A for three titles.
- If the previous title gets a higher score, is it still blocked for the next call? I assume yes.
- What should `getTopTitle` do when no title is stored? I raise an error.
- How should I break ties? I use the smaller id, so that the result can be tested.
- Can a score be negative or NaN? I accept negative scores and refuse NaN, because NaN has no place in an order.
- Are updates or reads more common? The answer can change the data structure.
- Is one instance used by one user, and by one thread?

Below, $n$ is the number of stored titles.

**Brute force:** Keep a dict from title to score and the title of the previous call. Each `getTopTitle` scans all titles, skips the previous one, and returns the best of the rest. An upsert takes $O(1)$ expected time and a read takes $O(n)$ time. With $10^5$ titles and $10^5$ calls, this can reach about $10^{10}$ steps. The tests use this method as the reference.

**Optimal approach:** Only one title is blocked at any time, and it is the previous one. So I keep it outside the heap.

1. A dict maps each title to its current score. It is the source of truth.
2. A field holds the previous title.
3. A max-heap holds every stored title except the previous one. Python has a min-heap, so the code stores `(-score, title_id, stamp)`.

The key insight is that the top of this heap is then already the answer. `getTopTitle` does the following:

1. Pop the best title from the heap.
2. If the heap had nothing, the previous title is the only one, so return it again. If there is no such title either, raise an error.
3. Otherwise, push the previous title back with its current score.
4. Remember the popped title as the new previous title, and return it.

The order of steps 1 and 3 matters. The previous title returns to the heap only after the new choice is made, so it misses exactly one call.

An upsert writes the dict. If the title is not the previous one, it also pushes a new heap item. The old item stays inside the heap, because finding it there would take $O(n)$ time. Each push gets a new stamp, and a small dict holds the current stamp of each title. When an item with an old stamp reaches the top, the code throws it away. This is called lazy deletion.

When the heap has more than $2n + 16$ items, the code rebuilds it from the current items. Memory therefore stays at $O(n)$.

Here is the third source example.

| Call | Result | Previous title | Titles in the heap |
|---|---|---|---|
| `A=10`, `B=9` | none | none | A 10, B 9 |
| `GET` | A | A | B 9 |
| `B=100` | none | A | B 100, and an old B 9 |
| `GET` | B | B | A 10, and an old B 9 |
| `GET` | A | A | B 100, and an old B 9 |

**Why it is optimal:** The bound holds for methods that learn about scores only by comparing them. Insert $n$ titles with different scores. Then repeat two calls $n$ times: read a title, and upsert that title with a score below all others. The previous title now has the lowest score, so its block changes nothing. The reads return all titles in descending order, so the service has sorted $n$ numbers.

Sorting by comparisons needs $\Omega(n \log n)$ comparisons in the worst case. This run used $O(n)$ calls, so some calls need $\Omega(\log n)$ comparisons on average. Upserts and reads therefore cannot both be faster than logarithmic. One of them can be, and Variant 4 shows this.

**Complexity:**

| Method | Time | Reason |
|---|---|---|
| `upsertTitleScore` | $O(\log n)$ amortized | one push, plus a share of a rebuild |
| `getTopTitle` | $O(\log n)$ amortized | one push, and each pushed item is popped at most once |
| `removeTitle` | $O(1)$ amortized, expected | a dict delete, plus a share of a rebuild |
| Space | $O(n)$ | the heap has at most $2n + 16$ items after each write |

Amortized means the average over a long run of calls. One single call can take longer. A rebuild costs $O(n)$, but more than half of the items it scans are old, and each old item is dropped only once.

**Variants:**

1. **Text commands:** `run_commands` splits each line and calls the class. The number pattern is strict because `float()` also accepts `nan`, `1_0` and digits from other scripts.
2. **Longer gap:** Replace the single previous title with a queue of blocked titles, the oldest first. A read pops the best title from the heap and appends it to the queue. When the queue holds more than `k` titles, its oldest one goes back to the heap. When the heap is empty, the read takes the oldest title from the queue. The cost stays at $O(\log n)$ amortized per call, and the space is $O(n)$.
3. **Everyone gets a turn:** The heap holds the titles not yet shown in this round, and a list holds the shown ones. When the heap is empty, a new round starts. All shown titles go back except the last one, the read pops the best, and then the last one joins the heap too. A round start costs $O(n \log n)$. Each title that goes back was shown by its own read in the old round, so this adds only $O(\log n)$ amortized per read.
4. **Mostly reads:** Use a heap with exactly one entry per title, plus a dict from title to its position. An upsert changes the entry in place and moves it up or down in $O(\log n)$ time in the worst case. A read does not move anything. The best title is at the root. If it is blocked, the second best is one of the two children of the root, because every other entry has one of these children above it. So the read takes $O(1)$ time in the worst case.

**Follow-ups:**

1. **Cost and speed:** Both methods take $O(\log n)$ amortized time in the base version. The sorting argument shows that both cannot be faster with comparisons. Variant 4 moves all the work to the upsert and makes the read constant. I would choose it when reads dominate or when one slow call hurts. The base version has less code, so I would write it first. A balanced ordered set of `(-score, title_id)` pairs is a third choice. Java's `TreeSet` gives $O(\log n)$ in the worst case with short code, but Python's standard library has no such set.
2. **Removal:** Delete the title from the score dict and from the stamp dict. Its heap item becomes old and is thrown away later. The previous title may be the removed one, so `getTopTitle` pushes it back only if it still has a score. I keep it as the previous title, so a quick removal and insert cannot cause a repeat on screen.
3. **Threads:** A read here also writes, because it changes the heap and the previous title. Two threads could both pop, or one could push a score that is already out of date. The simple fix is one lock per user around each whole method. A read-write lock does not help, because reads change state. A lock also does not define which caller is next, so two devices of one user see the shared sequence split between them. I would ask whether the block should apply per device.
4. **Many users:** State is separate for each user, so I would split users over machines by a hash of the user id. The score table comes from the ranking system and can be reloaded. The previous title is small and has to survive a restart, so it belongs in a replicated key-value store. A user has one billboard, so it is enough to keep the best few hundred titles per user. A read then loads one small record, picks a title, and writes the previous title back with a version check.
5. **Retries:** The read changes state, so a blind retry skips a title that nobody saw. One fix is a request id. The service stores the last request id with its answer, and it returns the same answer for the same id. A second fix is to split the method. `getTopTitle` then only proposes a title, and a separate call records that it was shown. The second design needs a rule for the case where the record call gets lost.
6. **Testing:** I would run the source examples first. Then I would test one title, a raised score on the blocked title, a lowered score, the same upsert twice, and ties. Last, I would compare the class with the brute force on random calls. A small set of titles and scores makes ties and repeats common.

**Pitfalls:**

- The sample code on the source page pops the title it returns and does not put it back. Traced by hand on the first example, it returns A and B and then finds nothing for the third call. Its own expected output is A, B, A, B.
- The same sample code checks only the score to decide whether an item is current. Upserting A three times with score 10 leaves three valid copies. With B at 9, the second call can then return A again. The stamp prevents this.
- Pushing the blocked title into the heap during an upsert breaks the rule that the heap does not hold it. The next read could repeat it.
- A test such as `if not self._last` is weak, because it mixes up "no previous call" with an odd id. Membership in the score dict is the real question.
- Without the rebuild, a million updates of one low title leave a million old items in the heap.
- Every order comparison with NaN is false, so it silently breaks the heap order.

**How to say it in the interview:**

1. "I will confirm the rotation first. With scores 10, 9 and 8, I expect A, B, A, B, A. Is that right, or should C get a turn?"
2. "The simple version scans all titles on each read. That is linear per read, and I will use it to check my tests."
3. "Only one title is blocked at a time. I keep it outside the heap, so the top of the heap is already the answer."
4. "On a read, I pop the new title first and then push the old one back. On an update, I push a new item and let the old one expire by its stamp."
5. "Both calls are logarithmic on average, and memory stays linear because I rebuild when old items pile up."
6. "Now I will run your example with the update to B, then a single title, then an update to the blocked title. If reads dominate, I can make them constant with an indexed heap."
