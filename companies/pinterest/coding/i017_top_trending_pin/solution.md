# i017 solution: Track the top trending Pin a user viewed within a time window

The source expects a max-heap keyed by score that drops expired Pins only when they reach the top. The base class does exactly that. I use $n$ for the number of calls so far, $h$ for the number of heap entries and $w$ for the number of live Pins.

**Clarifying questions:**

- Is the window one week or 24 hours? The prompt uses both, so I make it a constructor argument with one week as the default.
- What does a timestamped entry look like? The sample data has no times. I propose `(score, viewed_at, pin_id)` with whole seconds.
- Is a view that is exactly one window old still live? I say no.
- Can the same Pin be viewed twice, and with a different score? I count the Pin once, and the latest view sets its time and score.
- Which Pin wins when two scores are equal? I choose the later view, then the smaller ID.
- Is the trending score fixed at the view, or does it keep moving? The base form keeps the score of the view, and `update_score` handles the other case.
- Do views arrive in time order, and does the clock ever go back? I accept late views, but I require that `now` never decreases.

**Brute force:** Keep a dictionary from Pin to score and view time. For each query, scan all Pins, skip the expired ones and keep the best. An add costs $O(1)$ and a query costs $O(n)$. This is good enough for the 10-Pin form, and `top_of_recent` is this scan. For 10 Pins, a scan is also simpler and less risky than a heap.

**Optimal approach:** Keep two structures.

- A dictionary maps each Pin to its current `(score, viewed_at)`. It is the truth.
- A heap holds `(-score, -viewed_at, pin_id)`. Python has a min-heap, so negating the score puts the highest score first.

The key insight is that an expired Pin does no harm while it sits below the top. A query reads only the top entry, so only the top entry has to be valid. `remove_expired_pin` looks at the top entry and throws it away when it is expired or when it no longer matches the dictionary. It repeats this until the top is a live, current entry. `get_top_scoring_pin` calls it and then reads the top.

One check of the top is not enough, because the next entry can be dead too. The code therefore uses a loop.

The dictionary handles a Pin that is viewed twice. The second view pushes a new entry, and the old one stops matching the dictionary. The heap never has to search for the old entry. Throwing entries away is safe because the clock only moves forward, so an expired view cannot become live again.

**Why it is optimal:** The three operations can sort $n$ numbers, so they cannot all be cheaper than $O(\log n)$ when the code only compares scores. The argument has three steps.

1. Add $n$ Pins with the $n$ numbers as scores, all at the same time.
2. Read the top Pin, then view it again at the same time with a score lower than all the others. Repeat this $n$ times.
3. The Pins come out in descending order, after $O(n)$ operations.

Sorting by comparisons needs $\Omega(n \log n)$ steps in the worst case. So a sequence of $O(n)$ operations needs $\Omega(n \log n)$ steps, which is $\Omega(\log n)$ per operation on average. The heap reaches this bound with an amortized cost of $O(\log n)$. The argument uses a score that falls. Variant 2 shows that a cheaper method exists when scores never fall and views arrive in order.

**Complexity:** Dictionary steps are expected constant time.

| Operation | Time | Why |
|---|---|---|
| `add_new_pin` | $O(\log h)$ | It does one push. |
| `remove_expired_pin` | $O(\log h)$ amortized, $O(h \log h)$ for one bad call | Each entry is pushed once and popped at most once, so the pushes pay for the pops. |
| `get_top_scoring_pin` | the same as `remove_expired_pin`, and $O(1)$ when the top is live | It cleans the top and then reads it. |
| `update_score` | $O(\log h)$ | It does one push. |
| `top_of_recent` | $O(m)$ for a list of $m$ entries | It checks every entry and scans from the newest. |

The space is $O(h)$, and $h$ can reach $n$ in the base class. Follow-up 4 fixes this.

**Variants:**

1. **Other window lengths:** Only the constructor argument changes. The expiry test compares `now - viewed_at` with the window, so 5 minutes, 5 hours and 5 days run the same code.
2. **The window is chosen per query:** The heap fails here, because it discards Pins for one window that a longer window still needs. `FlexibleWindowTracker` uses the idea behind the sliding window maximum. Suppose that a new view ranks above an older one. The new view also expires later, so the older view can never be an answer again, for any window. The code removes such views from the right end of a list. The views that stay have rising times and falling ranks. For a window, the answer is the first view that is still inside it, and binary search finds it. An add costs $O(1)$ amortized and a query costs $O(\log s)$ after an amortized $O(1)$ cleanup, where $s$ is the length of the list. With one fixed window, the answer is the leftmost live view, and no search is needed.
   This method needs time order and scores that do not fall. If the top Pin came back with a lower score, a Pin that was already discarded could become the answer. The class raises `ValueError` in the case where this could matter.
3. **Many users:** `ViewedPinService` keeps one tracker per user in a dictionary. Each user has a separate clock. It uses the compact tracker, so the dead entries of an active user stay bounded. A user who never comes back keeps a tracker, so a real service would also drop idle users.

**Follow-ups:**

1. **Running time:** See the table above. I would say the word "amortized" out loud and explain it: one call may remove many Pins, but each Pin is removed only once.
2. **Changing the window:** Store a timestamp with each view and pass the length in seconds. Growing the window of a live object is not safe, because Pins that expired under the short window are already gone. If callers need several windows, I use variant 2 or one tracker per window.
3. **Choice of structure:** A balanced search tree ordered by score gives $O(\log w)$ for an insert and for a delete, and it can keep a pointer to the maximum for $O(1)$ reads. It can also delete an expired Pin right away, if a second structure ordered by time finds it. That suits a read-heavy load that needs a steady read time, or a request for the top $k$ Pins. The heap has less code, runs on a flat array and is in the Python standard library, so it suits an insert-heavy load. A random insert into a binary heap costs $O(1)$ on average, although the worst case is $O(\log h)$. Python has no built-in tree. A plain sorted list with `bisect` finds the place in $O(\log w)$ but moves $O(w)$ elements per insert.
4. **Memory:** Yes, the base class can hold dead Pins. A low-scoring Pin stays below a high-scoring live Pin and never reaches the top. `CompactTopPinTracker` rebuilds the heap from the live Pins when the heap passes a limit, and then sets the limit to twice the new size, with a floor of 64. A rebuild is linear in the heap size, and about half of those entries are new since the last rebuild. The extra cost is therefore $O(1)$ amortized per add or score update. The limit is set by the number of live Pins at the last rebuild, so entries from a busy hour can stay until they reach the top or until the next rebuild.
5. **Live scores:** `update_score` writes the new score into the dictionary and pushes a new entry with the old view time. The stale entry disappears later, in the same way as an old view. The Pin still expires on its original schedule.
6. **Production:** Pushing every score change into the heap of every viewer costs too much, because one Pin can have millions of viewers. I would store the two facts separately. Each user has a list of recent views ordered by time, capped in length and with a time to live. Pin scores live in one shared key-value cache. A read loads the recent Pin IDs of the user, fetches their scores in one batch and takes the maximum. That scan is cheap for a few hundred Pins, and the scores are as fresh as the cache. For very active users I would cache the result for a few seconds. I would partition the view lists by user ID and replicate the scores of hot Pins.

**Pitfalls:**

- Checking the top entry only once leaves a second expired Pin on top.
- Forgetting the negative sign returns the lowest score, because `heapq` is a min-heap.
- Turning Pin IDs into numbers can lose information. The normal number type in JavaScript cannot hold every 18-digit integer exactly, and leading zeros vanish in any language.
- A second view of a Pin leaves its old entry in the heap. Without the dictionary check, the old score wins.
- An off-by-one at the window edge is easy to miss. I state the rule and test one second on each side.
- Calling the system clock inside the class makes tests slow or random. Passing `now` as an argument avoids that.

**How to say it in the interview:**

1. "I will first confirm the window length, the entry format, repeated views and ties. The sample has no timestamps, so I will add one to each view."
2. "For 10 Pins a scan is enough. I will write that first to match the sample, which gives the Pin with score 92."
3. "For a full week of views I use a max-heap by score. An expired Pin below the top cannot change the answer, so I remove Pins only when they reach the top."
4. "A dictionary holds the current view of each Pin. A heap entry that does not match it is stale, and I drop it."
5. "An add is $O(\log n)$. A read is $O(\log n)$ amortized, because each entry leaves the heap once. I will test the empty case, all expired, a tie, and the exact edge of the window."
6. "The weak spot is memory, because low-scoring dead Pins can stay. I would rebuild the heap when it doubles. If views come in order and scores never fall, a monotonic list gives $O(1)$ amortized adds and works for any window."
