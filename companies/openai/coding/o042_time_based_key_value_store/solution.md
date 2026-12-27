# o042 solution: Time-based key-value store with a production test plan

Only a title, a cut-off summary and tags were available. The source confirms the timed store and a test strategy with mock clocks. The concurrency part comes from a tag, and the rest of the plan is our choice.

**Clarifying questions:**

- Do write times for one key arrive in order, and can two writes share a timestamp?
- Does a read at the exact write time see that write?
- What should a read return when nothing was written yet, and can a stored value be empty?
- Is one key likely to hold most of the history?
- Do I need deletes, late writes or a limit on memory?
- Does the caller pass the time, or does the store read a clock?
- Do many threads share the store, and what must a reader see after a write returns?
- For the test plan, do you want test code, a spoken plan or both?

**Brute force:** Append every write to one log. For a read, scan the log and keep the matching write with the largest time that is not after the query. A write costs $O(1)$ and a read costs $O(N)$, where $N$ is the number of writes in the store. With $10^5$ writes and $10^5$ reads, this is about $10^{10}$ steps.

**Optimal approach:** Keep a dictionary from each key to its own history. The history is two parallel lists, one with times and one with values. Writes for a key arrive in time order, so an append keeps the times sorted without any sorting work.

A read then asks how many times are less than or equal to the query time. `bisect_right` answers that with a binary search. If the count is $c$, the answer sits at index $c - 1$. If the count is 0, the read came before the first write and the answer is the empty string.

A write at the same time as the last one overwrites the last value. The times in a history are therefore strictly increasing, and each time has one value.

**Why it is optimal:** A write must store its data, so $O(1)$ expected time per write cannot be improved by more than a constant factor. For reads, take a method that only compares the query time with stored times. A history of $n$ writes with different values has $n + 1$ possible answers, because "no write yet" also counts. A decision tree with yes or no comparisons needs depth at least $\lceil \log_2(n + 1) \rceil$ to separate them. Binary search matches this bound up to a constant. The bound covers comparison methods only, and follow-up 6 describes other methods.

**Complexity:** Let $n$ be the number of writes for the key. String hashing and comparison are treated as constant because keys are at most 100 characters.

| Operation | Time | Notes |
|---|---|---|
| `TimeMap.set` | $O(1)$ expected and amortized | one hash lookup and one append |
| `TimeMap.get` | $O(\log n)$ expected | one hash lookup and one binary search |
| Space | $O(N)$ | one entry per distinct key and time |
| `LiveTimeMap.set` | $O(1)$ expected and amortized | plus the wait for the lock |
| `LiveTimeMap.get` and `get_at` | $O(\log n)$ expected | plus the wait for the lock |

**Variants:**

1. **Late writes:** Find the position with `bisect_left`. Replace the value when the time already exists there, and insert otherwise. The search is $O(\log n)$, but the list insert moves up to $n$ entries, so a write costs $O(n)$ in the worst case. An insert at the end is still cheap.
2. **Deletes:** Store the delete as an event whose value is `None`, which is often called a tombstone. A read that lands on it returns the empty string. Removing the older entries would break reads about earlier times.
3. **History:** Two binary searches find the ends of the range. The cost is $O(\log n + r)$ for $r$ returned events.
4. **Point-in-time view:** Run one lookup per key. With $K$ keys the cost is $O(K \log n)$, where $n$ is the longest history.
5. **Retention:** For each key, keep the last event at or before the cutoff, because it still answers a read at the cutoff. Everything in front of it can go. If that last event is a delete from before the cutoff, it can go too, because an absent event means the same thing. The cost is $O(K \log n + E)$, where $E$ is the number of stored events in the histories that shrink.
6. **Store that reads its own clock:** Pass the clock in as a function. Production passes the system clock, and a test passes a fake one. Under one lock, read the clock, take the larger of that time and the last stamp, and write. The larger value keeps stamps in order when the wall clock steps back. `get` reads at the last stamp and never asks the clock, so a writer sees its own write even after a step back.

**Production test plan:** The plan goes from cheap checks to costly ones. `test_solution.py` contains the first four layers. The other layers are a spoken plan, and I did not run them.

1. **Rules with fixed times:** Test a read before the first write, at the exact time, one unit before it, between two writes and after the last one. Add equal stamps, unknown keys, empty values, and bad arguments that must change nothing.
2. **Fake clock:** The test owns the time, so no test sleeps. A year passes in one assignment. Cover the same tick, a step back, a large jump ahead, a clock that returns garbage and a clock that raises an error.

   ```python
   class FakeClock:
       def __init__(self, now=0):
           self.now = now
       def __call__(self):
           return self.now

   clock = FakeClock(100)
   store = LiveTimeMap(clock)
   store.set("k", "a")      # stamp 100
   clock.now = 90           # the wall clock steps back
   store.set("k", "b")      # stamp 100 again, so "b" replaces "a"
   ```

   One small test must also use the real clock. It proves that the default is wired in and uses milliseconds, which a fake clock cannot show.
3. **Random calls against a simple model:** Generate seeded sequences of calls and compare each answer with a scan of a plain log. Print the seed on failure, so that the run can be repeated.
4. **Threads:** Force one known bad overlap with events, then run a stress test. The stress test checks rules that hold for every schedule. No write is lost, stamps never go down, and each stamp still returns its own value.
5. **Load and long runs:** Put all writes on one hot key and measure p50 and p99 latency as the history grows. Run for hours with retention on, and check that memory levels off. Compare with a stored baseline, because fixed time limits fail on slow machines.
6. **Storage and failure:** This layer applies once data goes to disk or to other machines. Kill the process during a write, restart it, and check that every confirmed write is there. Repeat with a full disk, a slow replica and machines whose clocks disagree.
7. **Release:** Send a copy of real reads to the new version and compare the answers. Then move a small share of traffic, watch the numbers and grow the share in steps. Keep the old version ready, and practice the rollback.
8. **After release:** Track error rate, latency, versions per key, memory and lock wait time. Count the writes whose stamp was raised above the clock, and record the size of the gap. Run a steady probe that writes a value, reads it back and reads the value before it.

**Follow-ups:**

1. **More threads at once:** One lock is easy to reason about, so I start there and measure. The next step is one lock per group of keys. Stamps then need their own small lock, and a writer must already hold the lock of its key group when it takes a stamp. Without that order, two writers could store their stamps in the wrong order. The other choice is to weaken the rule to "stamps never go down within one group". The two lists of a key must change together, because a reader without a lock could see a new time before its value. A `snapshot` or `drop_before` touches all keys, so it must take every group lock in a fixed order. In standard CPython, threads do not run this Python code in parallel anyway, so finer locks help little there.
2. **Many late writes:** The list insert becomes the slow step. A balanced search tree or a skip list per key gives $O(\log n)$ expected or worst-case inserts, depending on the structure. Another option is a small buffer of recent late writes that is sorted and merged into the main list from time to time. Reads then check both places and take the later event.
3. **History on disk:** Use a log-structured merge tree with the sort key (key, timestamp descending). New writes go to a write-ahead log and to a sorted table in memory, which is later flushed to sorted files. A read seeks to (key, query time) and takes the first entry for that key. Compaction applies the retention rule from variant 5.
4. **Many machines:** Partition by a hash of the key, so one key's history stays together and a read goes to one partition. Replicas can serve reads of a hot key when slightly old data is acceptable. For a key with too many writes, split its history into time ranges. A read then goes to the range that contains its time, and it may need the last event of the range before it.
5. **Clocks:** Client clocks can disagree, so a write that happened later may carry an earlier time and become hidden. The server can assign the time, or a hybrid logical clock can keep cause before effect. Ties between machines need a fixed rule, such as a sequence number or a node id. Reads near the current time can also change when a late write arrives, so a stable read should use a time slightly in the past.
6. **Faster reads:** Most real reads ask for the newest value, so check the last entry first and answer in $O(1)$. For integer times from a range of size $U$, a van Emde Boas tree answers in $O(\log \log U)$. It is much harder to write, and the gain over about 17 comparisons for $10^5$ entries is usually small.
7. **Testing a race:** Make the bad overlap happen on purpose. The dangerous moment is after a writer has chosen its stamp and before it has stored the value. The test uses a string key whose hash function pauses, so the first writer stops at that moment while a second writer tries to finish. With no lock, the second writer stores time 6, and the first then tries to store time 5 and gets an error. With the lock, the second writer waits, and both writes succeed. The check accepts any legal order of the two writes, so it does not depend on luck. I removed the lock in a copy to confirm that this test fails. A pause inside the fake clock was not enough, because the code compares with the last stamp after the clock returns. A stress run is a useful second check, but a pass does not prove that no race exists.
8. **Clock jumps ahead and returns:** Every write during the next hour gets the same high stamp. Writes to one key then replace each other, so the newest value is right but an hour of history is lost. The count of raised stamps shows it quickly, and the gap size tells how bad it is. A stricter design rejects a jump above a limit, or orders versions by a pair (time, sequence number) so that ties keep both versions.
9. **Expiry:** Store the end time with each version, and treat a read at or after that time as absent. The end time comes from the stamp plus the lifetime. A read of the current value now needs the clock, which it did not need before. The tests use the fake clock to read one unit before the end, at the end and one unit after it. An expired value must not reveal the older version behind it, so I test that case by name.
10. **Safe release:** Use layers 7 and 8 of the plan. Compare the answers of both versions on copied reads first, because a wrong value raises no error by itself. A write that lands between the two reads can cause a false difference, so compare at a fixed time slightly in the past. If the stored format changes, the old version must still be able to read it, or a rollback is not safe.

**Pitfalls:**

- `bisect_left` on the read path misses a write at exactly the query time.
- Index $c - 1$ becomes $-1$ when the count is 0, and Python then returns the newest value without an error.
- Some solutions store `(time, value)` pairs and search for `(timestamp, "")`. That search misses an exact match, because `""` sorts before every other string.
- A `defaultdict` creates an entry when a read names an unknown key, so reads would use more memory over time.
- The order rule belongs to each key. A single global check would reject valid writes to another key.
- A store that calls the system clock directly cannot be tested without sleeping, and such tests are slow and fail at random.
- Reading the last stamp before taking the lock is a bug, because another writer may move it before this writer stores its value.
- A monotonic clock never goes back, but its starting point is arbitrary. It cannot serve as a stored time that must survive a restart.
- An exception inside a worker thread does not fail a `unittest` test by itself. Collect the errors and check them in the main thread.
- Retention must keep the last event at or before the cutoff. Dropping every event before the cutoff loses the live value.

**How to say it in the interview:**

1. "I will confirm the rules first: a read at the write time sees the write, and a missing value returns an empty string."
2. "The simple version scans all writes for each read. That is linear, and it is too slow for a key with a long history."
3. "Writes for a key arrive in time order, so each key's list is already sorted. I can append on write and binary search on read."
4. "I will write it with two lists per key. I count the times that are at most the query time and return the value just before that position."
5. "Now I will trace a read before the first write, a read at an exact time, a read between two writes, and two writes at one time."
6. "A write is constant time and a read is logarithmic. For production I pass the clock in as a function and put one lock around each call. My tests then control time, and I can walk from unit tests to a slow release with monitoring."
