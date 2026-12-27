# Solution for x016: Listening history with add, remove and clear

**Clarifying questions:**

- Can one song have several listen times? If so, does remove delete all of them or only one?
- How do I order two songs with the same time?
- Do records arrive in time order, or can a late one arrive from an offline device?
- What should remove do when the song is not there?
- Do you want the oldest or the newest record first?

**Brute force:** Keep one list in the sequence of the add calls. Each read sorts a copy by time, and each remove scans the list. A duplicate check also scans the list. With $n$ records, an add or a remove costs $O(n)$, and a read costs $O(n \log n)$. The tests use this method as their check.

**Optimal approach:** Use a hash map for the facts and an ordered list for the output.

The key insight is that time order matters only when somebody reads. So an add can put its record into a small unsorted list, and the next read sorts only the records that are new.

1. The map `song -> {time -> number of the add call}` says which records are live. It answers the duplicate check and finds all records of a song at once.
2. `add` writes to the map and appends `(time, number, song)` to a pending list. The number breaks ties between equal times, so names are never compared.
3. `remove` deletes the song from the map only. Its old entries in the lists are now dead, because the map no longer holds their numbers.
4. `history` first settles the lists. It drops dead entries, sorts the pending list, and merges it into the ordered list. Then it copies the result.
5. `clear` replaces the map and both lists with empty ones.

A remove also settles the lists when dead entries outnumber live ones by more than 16. Without this step, a user who adds and removes for hours without a read would fill the memory.

In Example 1, the pending list holds times 30, 10 and 20. The first read sorts it to 10, 20, 30. `remove("Blue")` deletes one map entry, and the next read drops the two dead entries.

**A shorter version:** A list that stays sorted through `bisect` is a good choice when the interviewer wants less code. An add finds its place in $O(\log n)$ and then shifts up to $n$ entries. A remove filters the list in $O(n)$. In Java, a commenter on the report suggested a `TreeSet` for the order and a `HashMap` for the lookup. That design gives $O(\log n)$ for each added or deleted record in the worst case, and a read takes $O(n)$.

**Why it is optimal:**

- **Read:** The output has $n$ records, so any read takes $\Omega(n)$. A read with nothing pending meets this bound.
- **Add:** Suppose that the method learns about times only by comparing them. Add $n$ records with different times and read once. The output is the sorted sequence, so the two steps together need $\Omega(n \log n)$ comparisons. If the read makes only $O(n)$ comparisons, the adds need $\Omega(\log n)$ each on average. The design spends $O(n \log n)$ in total on the same sequence, so it matches the bound.
- **Limit of the claim:** Times are integers, so a radix sort is not covered by the comparison bound. The bound also says nothing about the slowest single call. A balanced tree has a better worst case there.

**Complexity:** Let $n$ be the number of live records, $p$ the number of pending ones, and $k$ the number of records that a call removes. Hash operations count as $O(1)$ expected.

| Operation | Time | Note |
|---|---|---|
| `add` | $O(1)$ expected | The later sort adds $O(\log n)$ amortized, where $n$ is the largest size so far. |
| `history` | $O(n + p \log p)$ | Dead entries are at most $n + 16$, so they do not change the bound. |
| `remove` | $O(k)$ amortized | One call can trigger a cleanup. Each dead entry is dropped once, which pays for the scan. Any sorting is charged to the adds. |
| `remove_listen` | $O(1)$ amortized | The same cleanup rule applies. |
| `clear` | $O(1)$ steps | Python then frees the $n$ old records, which takes $O(n)$ inside the interpreter. |
| `by_day`, `by_song` | the cost of `history` | Each one adds a single pass. |

Space is $O(n)$. The merge step relies on Python's sort, which detects two ascending runs and merges them in linear time.

**Variants:**

1. **Remove one listen:** The inner map is keyed by time, so one deletion is enough. I also delete the song's entry when its last time is gone, or empty maps would pile up.
2. **Playlist with shuffle:** A Python `dict` keeps insertion order. Adding a song and deleting one are both $O(1)$ expected, and a deletion does not move the other songs.
   - The shuffle is Fisher-Yates. For each position from the last down to the second, swap it with a random position from 0 up to and including itself. This gives $s!$ equally likely sequences of choices for $s$ songs, and each one leads to a different arrangement. So the shuffle is uniform when the random numbers are. It costs $O(s)$.
   - The code on the source page keeps a plain list, so its add and remove take $O(s)$. It calls the library shuffle, which is fine in real code. I would offer the library first and write the loop only when asked.
   - A list plus a position map with a swap-with-last deletion is also $O(1)$. It changes the play order on each removal, so it does not fit here.
3. **Group the history:** By day, the records are already in time order, so each day is one run of neighbors. I start a new group when `time // 86400` changes. By song, a dict collects the times, and its insertion order gives the songs by first listen.

**Follow-ups:**

1. **Cost and ordered arrival:** The table above gives the costs. When times arrive in order, the pending list is already sorted, and Python's sort sees this in one linear pass. The sorted-list version also becomes good, because each insertion is an append at the end. I would then choose the shorter code.
2. **Newest first, 20 at a time:** Settle the lists and read a slice from the end of the ordered list. A page then costs its own size once the lists are settled. The cursor is the pair (time, add number) of the last record shown, and `bisect` finds it. An offset is worse, because a new record shifts every page. In Python, `records[-k:]` returns the whole list when `k` is 0, so I handle that case.
3. **Threads:** I put one lock around every public method. The read needs the lock too, because `history` changes the lists while it settles them. Each user has a separate object, so one lock per history causes little waiting.
4. **Many users and storage:** I partition by user id and keep the records of a user sorted by time in the store. The key is (user, time, song), which also makes a retried add harmless. A second index on (user, song) finds the records to remove. For a large clear, I store a new generation number for the user, read only the current generation, and delete the old rows in the background. If equal times must keep the add sequence, I also store a sequence number.
5. **Time zones:** I convert each time to the user's local date with a time zone library and group by that date. A fixed offset is wrong around a daylight saving change, because a local day can have 23 or 25 hours. I ask whether the zone is the current one or the zone at the time of the listen.
6. **Live tests:** I test an empty history, adds out of order, equal times, a repeated add, and a song with two listens. I also test a remove of a missing song, an add after a read, and an add after a clear.

**Pitfalls:**

- A map from song to one time loses the earlier listens of a repeated song.
- A map from time to one song loses a record when two songs share a time.
- Sorting `(time, song)` tuples orders equal times by name, which breaks the stated tie rule.
- Marking dead entries by the pair of song and time is wrong. A record that was removed and added again would make its old entry look live. The add number prevents this.
- `clear` must reset the map, both lists and the count together. In a version without the live map, a forgotten pending list brings old records back on the next read.
- Returning the internal list lets the caller damage the history.
- Deleting from a list while looping over it skips entries.
- In the shuffle, picking from all positions at every step gives $s^s$ equally likely sequences of choices. For $s = 3$, 27 cannot be split evenly over 6 arrangements, so the result is biased.

**How to say it in the interview:**

1. "Let me confirm three rules: whether a song can repeat, what remove deletes, and how equal times are ordered."
2. "The simplest version keeps a list and sorts on every read. It is correct, and I can use it to check my final code."
3. "Order matters only on a read. So I keep a hash map of live records and a list of new ones, and I sort only the new ones when somebody reads."
4. "Remove touches only the map. The next read drops the dead entries, and I also clean up when they outnumber the live ones."
5. "I will run a small case: add out of order, read, remove a song with two listens, read, clear, and add again."
6. "A read is linear in the output. An add costs log n amortized. If you need a good worst case for each call, I would use a balanced tree with the same map."

The candidate's code passed all tests on the first run, and the result was still a rejection without a clear reason. Other reports say that communication counts heavily, so say the rules and the trade-offs aloud even when the code is easy.
