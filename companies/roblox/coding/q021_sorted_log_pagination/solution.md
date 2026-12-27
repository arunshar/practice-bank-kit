# q021 solution: Cursor pagination over sorted logs

**Clarifying questions:**

- Can two entries share a timestamp, and is there a unique id that breaks the tie?
- Can entries be added or deleted between calls? Do new entries only join at the end?
- Is the cursor exclusive, and what should the last page return as its cursor?
- Does the client only move forward, or does it also page backward or poll for new entries?
- Is the log in memory, or does it sit in a database?

**Brute force:** Scan the whole log, keep the entries past the cursor and return the first `limit` of them. This takes $O(n)$ time per call. A full walk with page size $L$ takes about $n/L$ calls, so it costs $O(n^2/L)$ time.

**Optimal approach:** The key insight is that the cursor should store a position in the sort order. It should not store a position in the array. The sort key `(timestamp, id)` is unique, so the key of the last returned entry marks one exact place. That place still makes sense after entries are added or deleted.

1. Decode the cursor into a `(timestamp, id)` key.
2. Binary search for the first entry whose key is strictly greater than that key.
3. Copy up to `limit` entries from there.
4. If entries remain, encode the key of the last returned entry as `next_cursor`. Otherwise return `None`.

Tuples compare field by field, so `(20, 3) < (20, 7) < (30, 2)` gives the tie rule for free. The search needs no exact match, so a deleted entry causes no problem.

The token is URL-safe base64 over a small JSON list. This makes it opaque, so the format can change later without breaking clients. It gives no security, because anyone can decode it.

**Why it is optimal:** Let a call find its place only by comparing the cursor key with log keys. The first new entry can be at any of $n+1$ positions, counting the end of the log. Each position gives a different page. A comparison has at most three outcomes, so $c$ comparisons separate at most $3^c$ cases. The call therefore needs at least $\log_3(n+1)$ comparisons, which is $\Omega(\log n)$. It must also write out its $m$ returned entries. Binary search plus the copy matches both bounds up to a constant. An append-only log is a different case, because an array index stays correct there and gives $O(1)$ positioning.

**Complexity:** One call takes $O(\log n + m)$ time for a page of $m$ entries, where $m \le L$. The extra space is $O(m)$ for the page. A full walk takes $O((n/L + 1) \log n + n)$ time.

**Variants:**

- **Polling a growing log:** `tail_page` always returns a position. A `None` cursor would make the next poll start again from the oldest entry. The cost is the same as the base.
- **Paging backward:** Search for the first key that is greater than or equal to the cursor, and take the `limit` entries before it. The change from $>$ to $\ge$ keeps the cursor exclusive. The newest-first version reverses that page. Both take $O(\log n + m)$ time.
- **Filter with a work limit:** The cursor marks the last entry examined. If it marked the last match, a call without a match could make no progress, and other calls would examine entries twice. One call costs $O(\log n + B)$ for a budget of $B$ entries.
- **Several sorted logs:** Binary search the same cursor in each of the $k$ shards, and put each shard's next entry in a heap. Pop the smallest key and push the next entry from that shard. One cursor is enough, because it is a position in the merged order. The time is $O(\sum_i \log n_i + k + m \log k)$, and the heap uses $O(k)$ space.
- **No ids:** The cursor stores the last timestamp and how many entries at that timestamp were already returned. The next page starts that many places into the group. This is correct only when new entries join at the end. An insert or a delete inside the group shifts the count. For example, the client has read the first of three entries at one timestamp, and then that entry is deleted. The next page skips the second entry, and the code cannot notice it. I would ask for a unique id or a sequence number first.
- **Database table:** `get_page_sql` runs the query in follow-up 5. It asks for `limit + 1` rows, and the extra row shows whether another page exists.

**Follow-ups:**

1. **Page number or offset:** An offset counts places from the start. If an entry before the offset is deleted, every later entry moves left and the client skips one. If one is inserted there, the client sees an entry twice. A database usually has to walk past all skipped rows, so a deep page costs $O(\text{offset} + L)$. An offset does allow a jump to page 50, and a cursor does not.
2. **New and late entries:** Entries after the cursor show up in later pages. An entry that arrives late with an old key lands before the cursor, so this client never sees it. If clients must see everything, page by an increasing sequence number that the store assigns at ingestion. The reader then sees arrival order and can sort by event time later. With parallel writers, a lower number can become visible after a higher one. The reader must then stop below the lowest number that is still being written, or it can still miss an entry.
3. **Fixed view:** Event time alone cannot give a fixed view, because late entries can still land inside the range. I would put the highest ingestion sequence number that is safe to read at the first call into the cursor, and ignore entries above it. Deletions need more, such as a database snapshot or soft deletes that outlive the walk.
4. **Edited cursors and changed filters:** Reject malformed text with a 400 error. Sign the token with an HMAC if clients must not forge positions. Include a hash of the filter and sort order in the token, and reject a call whose query does not match. Permissions must be checked on every call, since a cursor is not proof of access. I would also cap `limit` on the server.
5. **Database:** Use an index on `(timestamp, id)` and compare the two columns as one row value:

   ```sql
   SELECT timestamp, id, message
   FROM logs
   WHERE (timestamp, id) > (?, ?)
   ORDER BY timestamp, id
   LIMIT ?;
   ```

   SQLite runs this as an index search, which I checked with `EXPLAIN QUERY PLAN`. PostgreSQL accepts the same row comparison and can use a B-tree index on both columns. The placeholders differ there: `$1` in the server syntax, or `%s` in a common Python driver. A real timestamp column must also keep its full precision in the cursor. A cursor rounded to milliseconds can repeat or skip rows stored in microseconds.
6. **Streams from many servers:** Each server reports a watermark, which promises that it will send nothing older. It is safe to show entries up to the smallest watermark, and the final page order is then settled. A silent server would hold everyone back, so I would add a timeout and mark later arrivals as late. The timeout trades completeness for delay.

**Pitfalls:**

- A cursor that holds only the timestamp fails on ties. With $>$ it skips the rest of the group. With $\ge$ it repeats entries, and it can loop forever when a group is larger than the page.
- The condition `timestamp > ? AND id > ?` is wrong in SQL. It drops later entries that have a smaller id.
- A search for the exact cursor entry fails after that entry is deleted.
- A full page is not proof that more entries exist. Check whether the page end is before the log end.
- A Python slice hides a negative limit, because `logs[2:-1]` is valid. Validate the limit first.
- `base64.urlsafe_b64decode` skips stray characters by default. The code encodes the decoded values again and compares the text.

**How to say it in the interview:**

1. "I will first confirm the sort key. If timestamps can tie, I need a unique id to break the tie."
2. "The cursor will hold the key of the last entry I returned. An index would shift when entries are added or deleted."
3. "Each call finds the first key strictly greater than the cursor with binary search, and then copies up to `limit` entries."
4. "I return a null cursor only when nothing follows the page. Let me trace a page that ends in the middle of a timestamp group."
5. "This costs $O(\log n + m)$ per call. I will test an empty log, an exactly full last page, a deleted cursor entry and a bad token."
6. "In a database this becomes a row comparison on an index over timestamp and id. Late entries need an ingestion sequence number."
