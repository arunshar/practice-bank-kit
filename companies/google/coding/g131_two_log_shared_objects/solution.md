# g131: Objects that appear in both of two logs with at least two clients, under a memory limit

I use $N$ for the number of entries in both logs together, $U$ for the number of different objects in log A, $F$ for the number of objects found, $M$ for the number of rows that fit in memory and $k$ for the required number of clients. I treat the ids as short strings, so comparing or hashing one costs $O(1)$.

**Clarifying questions:**

- Are the two clients counted over both files together, or inside each file? The source says together.
- Does the timestamp matter, and are the files sorted in any way?
- Can the same entry appear twice?
- How many entries are there, and how many different objects? The second number decides whether a hash map can work.
- Does the output need an order?

**Brute force:** For each object of log A, scan both logs to collect its clients. This costs $O(UN)$ time.

**First improvement:** Build a map from each object to its set of clients for each file. Then intersect the keys of the two maps and check the size of the joined client sets. This is the in-memory solution in the source. It takes expected $O(N)$ time, but it can store one entry for every pair of object and client.

**Optimal approach:** I need only one small record for each object of log A.

1. Read log A. Store the first client of each object. If a later entry has another client, mark the object as having several clients.
2. Read log B. Skip every object that is not in the map, because it cannot be in both logs.
3. Otherwise mark the object as present in both logs. If this client differs from the stored one, mark the object as having several clients.
4. Return the objects that have both marks, in sorted order.

**Why it is correct:** An object has at least two different clients exactly when some client differs from the first one. So the first client and one mark are enough. An object of log B that is not in log A can never be in the result, so dropping it loses nothing. An object whose second client is seen only in log B still gets its mark in step 3.

**Why it is optimal:**

- *Time:* Let every entry be `(X, c1)`. The answer is empty. If a method skips one entry, that entry could hold another client, and then the answer is `[X]`. So every entry must be read in this case, which takes $\Omega(N)$ time.
- *Memory for one pass:* Say that log A holds the objects of a set with one client each. Two different sets must leave the memory in two different states. Otherwise a log B with one object from only one of the sets, and with a new client, would get the same answer twice. There are $2^P$ sets over $P$ possible objects, so an exact one-pass method needs at least $P$ bits in the worst case. The map is of this order, up to the size of an id. This is the reason why follow-up 2 needs the disk.

**Complexity:**

| Method | Time | Memory |
|---|---|---|
| `shared_objects` | $O(N + F \log F)$ expected | $O(U)$ |
| `shared_objects_with_clients` | $O(N + F \log F)$ expected | $O(Uk)$ |
| `shared_objects_from_files` | $O(N \log N)$ comparisons | $O(M)$ rows, and $O(N)$ rows on disk |
| `shared_objects_by_parts` | $O(N + F \log F)$ expected, plus the files | the objects of one part, and all found objects |

The term $F \log F$ pays for the sorted output. Without an order, it disappears.

**Variants:**

1. **Another number of clients:** Keep a set of clients for each object and stop adding when it holds $k$ of them. More clients cannot change the answer. With $k = 1$, the task is the plain intersection of the two object sets.

**Follow-ups:**

1. **Cost of the intersection:** Reading the entries and building two hash sets takes expected $O(N)$ time. The intersection itself goes through the smaller set and looks up each object in the larger one, so it costs expected $O(\min(U_A, U_B))$. Only one of the two sets has to be stored. The other file can be read as a stream, as in the base solution. I read the log with fewer different objects first, if I know which one it is.
2. **Neither file fits in memory:** First I ask whether the objects of one file fit. The base solution never stores the entries, so it still works in that case. If the objects do not fit either, I sort on disk.
   - **Sort:** Read $M$ rows, sort them by object and then by client, and write them to a temporary file. Repeat this until the log ends. Then merge up to 16 sorted files at a time until one file is left. Repeated pairs are dropped on the way.
   - **Scan with two pointers:** Put one pointer on each sorted file. If the objects differ, move the pointer with the smaller object to its next object. If they are equal, the object is in both files.
   - **Count the clients:** The rows of one object are sorted by client in both files. I merge the two groups and stop at the second different client. This needs constant memory for every threshold $k$. If the files are sorted only by object, remember the first client and raise a flag at a different one.
   - **Passes over the data:** With $10^9$ rows in a file and $M = 10^7$, there are 100 sorted runs. Sixteen-way merging needs two rounds, because $16 < 100 \le 256$. A merge of 100 files at once needs one round.
   - **Measured memory:** I ran two files with 20,000 objects each under Python 3.14. The peak of the Python memory was 0.5 to 0.6 MB with `max_rows = 1000`, and 10 to 11 MB for `shared_objects`. The exact values depend on the length of the ids.
3. **Many machines:** Send each row to a machine that is chosen by a hash of `obj_id`. All rows of one object from both files then meet on the same machine, and each machine solves its part alone. The result is the union of the parts. The hash must be the same in every process, so the code uses `zlib.crc32` and not Python's `hash`. An object with very many rows makes its part long, but it still needs only one record in memory. My function keeps `parts` files open while it splits a log, so `parts` must stay below the limit of the system.
4. **Three files:** Move three pointers in the same way. An object counts when all three pointers stand on it. In the hash version, keep the number of files in which the object was seen so far. An object that is missing from the second file can be dropped.

**Sorting or hashing:** The page says that this interviewer preferred sorting with two pointers over a hash map that is filled as a stream. These are the points for the discussion.

| Point | Sort on disk | Hash map |
|---|---|---|
| Work | $O(N \log N)$ comparisons and several passes | expected $O(N)$ and one pass |
| Memory | fixed by $M$, for any data | grows with the number of different objects |
| Output | already in order | needs a sort if order matters |
| Later use | the sorted file can be merged with the next day | the map is lost after the run |

Splitting by hash first is a middle way. It reads and writes the data once, and then each part needs a small map. It fails only when one part still holds too many different objects, and then that part can be split again with another hash.

**Approximate counts:** For a large threshold $k$, a HyperLogLog sketch estimates the number of different clients with a small fixed memory for each object. With 1024 registers, its standard error is about $1.04 / \sqrt{1024} = 3.25\%$. Two sketches are joined by taking the larger value of each register. For $k = 2$, the exact flag is smaller and better.

**Pitfalls:**

- Counting entries in place of different clients. Example 3 has three entries and one client.
- Checking for two clients inside each file. Example 2 then fails.
- Forgetting the first condition and returning objects that have two clients in only one file.
- Moving both pointers when the objects differ.
- Counting the changes from row to row when the files are sorted by object alone. The clients c1, c2, c1 show two changes, but there are only two different clients. For a threshold of two, any change is enough. For a larger one, sort by client as well.
- Opening all sorted runs at once. The operating system limits the number of open files, and each open file has its own buffer.

**How to say it in the interview:**

1. "An object must be in both files, and it needs two different clients over both files. The timestamp does not matter."
2. "I store one client for each object of the first file, plus a mark for a second client. Then I stream the second file."
3. "That is linear time, and the memory depends on the number of different objects and not on the number of entries."
4. "If the objects do not fit in memory, I sort both files on disk by object and client. Then I walk through them with two pointers."
5. "The sort costs more work, but its memory is fixed, whatever the data looks like. That is why I choose it here."
6. "On many machines, I split by a hash of the object id. Each machine then runs the same code on its part."

**Check on the source:** The page names a Count-Min sketch as another way to estimate the number of different clients. That sketch estimates how often one given item occurs, so it does not count different items. HyperLogLog is the right name here. The rest of the page agrees with this solution.

**Related entries:** g103 removes repeated messages from logs. g114 counts the most frequent keys in a log and also discusses sorting on disk.
