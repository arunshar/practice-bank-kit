# o042 solution: Time-based key-value store with a production test plan

The source gives all four parts, so the main solution follows them. The variants at the end are the bank's own.

**Clarifying questions:**

- Are the times seconds as floats, and can writes arrive out of order?
- Which value wins when two writes of a key share a time?
- Does a read at the exact write time see that write?
- What should a read return when nothing was written yet, and can a stored value be empty?
- Is one key likely to hold most of the history?
- In Part 3, may I change the time that the caller gave, or must I reject the write?
- In Part 4, are there many more reads than writes, and is the traffic spread over many keys?

**Brute force:** Append every write to one log. For a read, scan the log and keep the matching write with the largest time that is not after the query. A write costs $O(1)$ and a read costs $O(N)$, where $N$ is the number of writes in the store. With $10^5$ writes and $10^5$ reads, this is about $10^{10}$ steps.

**Optimal approach:**

*Part 1, the store.* Keep a dictionary from each key to its own history. The history is two parallel lists, one with times and one with values, and the times are always sorted.

- **Write:** When the time is after the last one, append to both lists. This is the usual case. Otherwise `bisect_left` finds the position. If that time exists already, replace its value, and if not, insert at that position.
- **Read:** Ask how many times are less than or equal to the query time. `bisect_right` answers that with a binary search. If the count is $c$, the answer sits at index $c - 1$. If the count is 0, the read came before the first write and the answer is the empty string.

*Part 2, the clock.* A test that depends on the real clock is slow when it sleeps, and it fails at random when the machine pauses. So the constructor takes the clock as a function. Production passes nothing and gets `time.time`. A test passes a fake clock and moves it with one assignment:

```python
from unittest.mock import Mock

clock = Mock(return_value=1000.0)
store = TimeMap(clock)
store.set("user:status", "online")
clock.return_value = 2000.0
store.set("user:status", "away")
assert store.get("user:status") == "away"
assert store.get("user:status", 1500.0) == "online"
```

The tests for the store itself pass fixed times and need no clock at all. They cover late writes, equal times, a read before the first write and a read at an exact time. A library that freezes time for the whole process is another choice, such as `freezegun`. It helps with code that calls the clock directly, but it hides the dependency, so I prefer the parameter.

*Part 3, strictly increasing times.* Each class checks the last time of the key before it stores a write.

| Method | Good | Bad | When I choose it |
|---|---|---|---|
| Reject the write | The stored times are true clock values, and the caller learns about the problem. | Writes fail while the clock is behind, so the caller needs a plan for the error. | A wrong order would do harm, as in an audit log. |
| Count the writes | It needs no clock, and ties cannot happen. | "What was the value at 3 pm?" has no answer, unless the clock time is stored next to the number. Counters of two keys cannot be compared. | Only the order of the versions matters. |
| Move the time | Every write succeeds, and the order is right. | Stored times can be slightly ahead of the clock. After a large step back, all new times crowd just after the old one. | Small clock errors are normal, and losing a write is worse. |

One detail of the third method concerns rounding. Near today's epoch time, neighboring floats are about $2.4 \times 10^{-7}$ seconds apart. Adding $10^{-8}$ changes nothing, and then the times are equal again. The code takes the larger of the sum and the next float.

*Part 4, many threads.* Without a lock, a writer can check the last time and then stop, while another writer appends a later time. The first writer then appends its older time, and the list is no longer sorted. The two lists can also have different lengths for a moment, so a reader can fail.

| Design | Readers | Writers | Code | Comment |
|---|---|---|---|---|
| One lock | They wait for every other call. | They wait for every other call. | simple | This is where I start. It is right, and each call holds the lock only for a short time. |
| One lock per key | They wait only for calls on the same key. | They wait only for calls on the same key. | medium | A second small lock protects the dictionary of locks. Each key needs memory for its lock. One hot key gains nothing. |
| Read-write lock | Many run together. | A writer waits for all calls in progress, and it runs alone. | medium | It helps when reads are far more common than writes and take some time. The bookkeeping costs more than a plain lock. |

My `ReadWriteLock` uses one condition variable and three numbers: readers inside, a writer inside, and writers waiting. New readers wait while a writer waits. Without that rule, a steady stream of readers could keep a writer out for ever. The price is that readers pause whenever a writer arrives.

In standard CPython, threads do not run this Python code in parallel, because of the global interpreter lock. So the finer locks give little speed here, but the locks are still needed for correctness. The table describes what happens in a runtime with true parallel threads, or when a call waits for a disk or a network.

With the strict methods of Part 3, the time must be chosen inside the lock. Otherwise two writers can choose their times in one order and store them in the other.

**Why it is optimal:** For reads, take a method that only compares the query time with stored times. A history of $n$ writes with different values has $n + 1$ possible answers, because "no write yet" also counts. A decision tree with yes or no comparisons needs depth at least $\lceil \log_2(n + 1) \rceil$ to separate them. Binary search matches this bound up to a constant. The bound covers comparison methods only, and follow-up 6 describes other methods. A write in time order takes constant time, apart from the hash lookup and the rare growth of a list. A late write is not optimal here, because the list insert moves the entries behind it. Follow-up 2 gives structures that avoid this.

**Complexity:** Let $n$ be the number of writes for the key and $N$ the number in the whole store. String hashing and comparison are treated as constant because keys are at most 100 characters.

| Operation | Time | Notes |
|---|---|---|
| `TimeMap.set`, newest time | $O(1)$ expected and amortized | one hash lookup and one append |
| `TimeMap.set`, late write | $O(n)$ worst case | $O(\log n)$ search, then the insert moves up to $n$ entries |
| `TimeMap.get` | $O(\log n)$ expected | one hash lookup and one binary search |
| Space | $O(N)$ | one entry per distinct key and time |
| `StrictTimeMap.set`, `NudgedTimeMap.set` | $O(1)$ expected and amortized | every accepted write is the newest |
| `CounterTimeMap.set` and `get` | $O(1)$ expected, amortized for `set` | a version number is a list position |
| The classes of Part 4 | as `TimeMap` | plus the wait for the lock |

**Variants:**

1. **Deletes:** Store the delete as an event whose value is `None`, which is often called a tombstone. A read that lands on it returns the empty string. Removing the older entries would break reads about earlier times.
2. **History:** Two binary searches find the ends of the range. The cost is $O(\log n + r)$ for $r$ returned events.
3. **Point-in-time view:** Run one lookup per key. With $K$ keys the cost is $O(K \log n)$, where $n$ is the longest history.
4. **Retention:** For each key, keep the last event at or before the cutoff, because it still answers a read at the cutoff. Everything in front of it can go. If that last event is a delete from before the cutoff, it can go too, because an absent event means the same thing. The cost is $O(K \log n + E)$, where $E$ is the number of stored events in the histories that shrink.
5. **Store that reads its own clock:** Under one lock, read the clock, take the larger of that time and the last stamp, and write. The larger value keeps stamps in order when the wall clock steps back. `get` reads at the last stamp and never asks the clock, so a writer sees its own write even after a step back. Equal stamps are possible, so this class does not meet the rule of Part 3. To meet it, use the last stamp plus one.

**Production test plan (follow-up 1):** The plan goes from cheap checks to costly ones. `test_solution.py` contains the first four layers. The other layers are a spoken plan, and I did not run them.

1. **Rules with fixed times:** Test a read before the first write, at the exact time, one unit before it, between two writes and after the last one. Add equal stamps, unknown keys, empty values, and bad arguments that must change nothing.
2. **Fake clock:** The test owns the time, so no test sleeps. A year passes in one assignment. Cover the same tick, a step back, a large jump ahead, a clock that returns garbage and a clock that raises an error. One small test must also use the real clock. It proves that the default is wired in and uses the right unit, which a fake clock cannot show.
3. **Random calls against a simple model:** Generate seeded sequences of calls and compare each answer with a scan of a plain log. Print the seed on failure, so that the run can be repeated.
4. **Threads:** Force one known bad overlap with events, then run a stress test. The stress test checks rules that hold for every schedule. No write is lost, and each time still returns its own value.
5. **Load and long runs:** Put all writes on one hot key and measure p50 and p99 latency as the history grows. Run for hours with retention on, and check that memory levels off. Compare with a stored baseline, because fixed time limits fail on slow machines.
6. **Storage and failure:** This layer applies once data goes to disk or to other machines. Kill the process during a write, restart it, and check that every confirmed write is there. Repeat with a full disk, a slow replica and machines whose clocks disagree.
7. **Release:** Send a copy of real reads to the new version and compare the answers. Then move a small share of traffic, watch the numbers and grow the share in steps. Keep the old version ready, and practice the rollback.
8. **After release:** Track error rate, latency, versions per key, memory and lock wait time. Count the writes that were rejected or moved because of the order rule, and record the size of the gap. Run a steady probe that writes a value, reads it back and reads the value before it.

**Follow-ups:**

1. **Test plan:** See the production test plan above.
2. **Many late writes:** The list insert becomes the slow step. A balanced search tree or a skip list per key gives $O(\log n)$ expected or worst-case inserts, depending on the structure. Another option is a small buffer of recent late writes that is sorted and merged into the main list from time to time. Reads then check both places and take the later event.
3. **History on disk:** Use a log-structured merge tree with the sort key (key, timestamp descending). New writes go to a write-ahead log and to a sorted table in memory, which is later flushed to sorted files. A read seeks to (key, query time) and takes the first entry for that key. Compaction applies the retention rule from Variant 4.
4. **Many machines:** Partition by a hash of the key, so one key's history stays together and a read goes to one partition. Replicas can serve reads of a hot key when slightly old data is acceptable. For a key with too many writes, split its history into time ranges. A read then goes to the range that contains its time, and it may need the last event of the range before it.
5. **Clocks:** Client clocks can disagree, so a write that happened later may carry an earlier time and become hidden. The server can assign the time, or a hybrid logical clock can keep cause before effect. Ties between machines need a fixed rule, such as a sequence number or a node id. Reads near the current time can also change when a late write arrives, so a stable read should use a time slightly in the past.
6. **Faster reads:** Most real reads ask for the newest value, so check the last entry first and answer in $O(1)$. For integer times from a range of size $U$, a van Emde Boas tree answers in $O(\log \log U)$. It is much harder to write, and the gain over about 17 comparisons for $10^5$ entries is usually small.
7. **Testing a race:** Make the bad overlap happen on purpose. The dangerous moment is after a writer has chosen its stamp and before it has stored the value. For Part 4, the test uses a float whose comparison pauses. The first writer stops between the check of the last time and the append, while a second writer tries to finish. With no lock, the times end up as 1, 6, 5, and a read at 5.5 returns the wrong value. With a lock, the second writer waits, and every read is right. I removed each lock in a copy to confirm that this test fails. The same pause shows that writers of two keys overlap with one lock per key. Two readers that wait for each other inside the clock show that the read-write lock admits both. A stress run is a useful second check, but a pass does not prove that no race exists.
8. **Clock jumps ahead and returns:** One write gets a time that is an hour too high. `StrictTimeMap` then rejects every write to that key for an hour. `NudgedTimeMap` accepts them and puts them after the wrong time, a little further ahead with each write. `LiveTimeMap` gives all of them the same high stamp, so writes to one key replace each other and an hour of history is lost. `CounterTimeMap` is not affected. The count of rejected or moved writes shows the problem quickly, and the gap size tells how bad it is. A stricter design rejects a jump above a limit, or orders versions by a pair (time, sequence number) so that ties keep both versions.
9. **Expiry:** Store the end time with each version, and treat a read at or after that time as absent. The end time comes from the stamp plus the lifetime. A read without a timestamp already uses the clock in `TimeMap`, but `LiveTimeMap.get` must now ask it too. The tests use the fake clock to read one unit before the end, at the end and one unit after it. An expired value must not reveal the older version behind it, so I test that case by name.
10. **Safe release:** Use layers 7 and 8 of the plan. Compare the answers of both versions on copied reads first, because a wrong value raises no error by itself. A write that lands between the two reads can cause a false difference, so compare at a fixed time slightly in the past. If the stored format changes, the old version must still be able to read it, or a rollback is not safe.

**Pitfalls:**

- `bisect_left` on the read path misses a write at exactly the query time.
- Index $c - 1$ becomes $-1$ when the count is 0, and Python then returns the newest value without an error.
- Some solutions store `(time, value)` pairs and search for a pair with a large character, such as `(timestamp, chr(255))`. That search misses an exact match when the value starts with a character above 255, such as a Chinese one. Searching only the times avoids this. Sorting pairs also decides ties by the text of the value.
- `timestamp or clock()` treats time 0.0 as missing. Compare with `None`.
- Do not test two computed floats for equality. `0.1 + 0.2 == 0.3` is false. Here a tie means that two writes carry the same float, and the code never adds to a time before it compares. In tests, compare a computed time with a tolerance.
- Store UTC epoch seconds and convert only for display. Local times jump at daylight saving changes, and a mix of local time and UTC puts writes in the wrong order.
- Reading without a timestamp uses the clock. After a step back, or right after a moved write in `NudgedTimeMap`, the newest write can lie in the future of the clock and stay hidden.
- A store that calls the system clock directly cannot be tested without sleeping, and such tests are slow and fail at random.
- Use `with lock:`, so that an error releases the lock. Keep slow work, such as logging to a network, outside the lock.
- A dictionary of locks is itself shared. Two threads that create the lock of one new key at the same time must get the same lock.
- A stress test in which each thread writes its own key in time order can pass without any lock. Let the threads write one key in mixed order as well, and check every value.
- An exception inside a worker thread does not fail a test by itself. Waiting for the futures is not enough, so call `result()` on each one.
- A monotonic clock never goes back, but its starting point is arbitrary. It cannot serve as a stored time that must survive a restart.
- Retention must keep the last event at or before the cutoff. Dropping every event before the cutoff loses the live value.

**How to say it in the interview:**

1. "Times are floats and writes can arrive late, so I keep each key's times sorted and search them. Which value wins when two times are equal?"
2. "I append when the write is the newest and insert otherwise. A read counts the times at or before the query and returns the value just before that position."
3. "To test it, I pass the clock in as a function. My fake clock moves from 1000 to 2000 without any waiting."
4. "To keep times strictly increasing, I can reject the write, count versions or move the time by a small step. I would ask what the caller can accept. For an audit log I reject, and for a status value I move the time."
5. "For threads I start with one lock, because it is easy to prove right. If measurements show waiting, I use one lock per key. A read-write lock helps when reads dominate."
6. "My stress test runs 10 writers with 100 writes each and checks every value. I add one test that forces the bad overlap, because a stress test can pass by luck."
