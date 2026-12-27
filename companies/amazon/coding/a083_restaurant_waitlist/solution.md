# a083 solution: Restaurant waitlist and table assignment

The source gives only a cut-off summary, so the interface and most rules are my stated choices. Example 1 follows the source's case. Nothing in the source conflicts with the code.

**Clarifying questions:**

1. Which tables exist, and how many of each size? The source says that the candidate must ask this.
2. What does "fits" mean? A party of 2 has enough chairs at a table for 8, yet the example skips it. I assume that each party belongs to the smallest table size that holds it.
3. May a larger table seat a smaller party when nobody else can use it? I assume no in the base version and yes in `FlexibleWaitlist`.
4. May a party leave the line? I assume yes.
5. How many host stations act at once, and do they share one process? I assume several threads in one process.
6. Does a called party sit down at once, or does it get a few minutes to appear? I assume at once.

**Brute force:** Keep one list of waiting parties in arrival order. When a table becomes free, scan from the front for the first party of the right table size. A new party scans all tables. With $W$ waiting parties and $T$ tables, a release costs $O(W)$ and a join costs $O(T)$.

**Optimal approach:** The parties of one table size never compete with the parties of another. So one queue can be split into one first-in, first-out line for each table size, and the first party of the right line is the answer.

- **Table size:** I sort the distinct seat counts and use binary search to find the smallest one that holds the party.
- **Lines:** Each line is an `OrderedDict` from party id to arrival number. It gives the oldest party in $O(1)$ time, and it also removes any party by id in $O(1)$ time.
- **Free tables:** Each table size has a min-heap of inventory positions, so the earliest free table is on top.
- **Who sits where:** Two dictionaries map table to party and party to table.

One invariant makes `join` correct. A free table and a waiting party of the same table size never exist together. A party waits only if no such table is free, and a table becomes free only if its line is empty. So a new party that finds a free table does not jump ahead of anyone.

**Why it is optimal:** Hashing makes a release that seats a party expected $O(1)$, and no method can take less than constant time. A release without a waiting party costs $O(\log T)$ for the heap. That cost comes only from my tie rule. If any free table of the right size is acceptable, a plain stack makes the step $O(1)$. The space is $O(W + T)$, because the object must remember each waiting party and the state of each table.

**Complexity:** Let $K$ be the number of distinct table sizes, so $K \le T$. The times are expected times, because the code uses hash tables.

| Operation | Base | Flexible |
|---|---|---|
| `join` | $O(\log K + \log T) = O(\log T)$ | $O(K + \log T)$ |
| `release_table` | $O(1)$ if a party is seated, otherwise $O(\log T)$ | $O(K + \log T)$ |
| `leave`, `table_of`, `party_at` | $O(1)$ | $O(1)$ |
| `waiting` | $O(K + W \log W)$ | $O(K + W \log W)$ |
| Space | $O(W + T)$ | $O(W + T)$ |

**Variants:**

- **A larger table may seat a smaller party (`FlexibleWaitlist`):** Only two decisions change. A join looks for the smallest table size that has a free table and holds the party. A release looks at its own line first, and then takes the oldest first party among all smaller sizes. Each line is in arrival order, so comparing the first parties is enough. This costs $O(K)$, which is small because a restaurant has few table sizes. A segment tree over the sizes would reduce it to $O(\log K)$ if $K$ were large.
- **The trade-off:** The flexible rule fills more chairs now. A party of 2 may then hold the table for 8 when a party of 8 arrives a minute later. The base rule keeps the large table ready but may leave it empty. The restaurant's arrival data should decide between them.

**Follow-ups:**

1. **Two host stations act at once:** Three races matter.
   - Two joins may see the same free table. The check and the update must be one step, so one lock covers the whole call.
   - A party may leave at the moment when a table is given to it. Under the lock, one call wins. `leave` returns `False` if the party was already seated, so the host knows the truth.
   - Two hosts may report the same departure. A lock alone does not solve this, because the second call would remove the party that has just been seated. So `release_table` also names the leaving party, and a late report is refused. If the same party could return to the same table, I would use a visit id in place of the party id.

   One lock is enough here, because each call other than `waiting` does little work. A lock per table size would let the base version run in parallel, but the flexible version looks at several sizes in one step.
2. **Several servers with one database:** A lock inside one process no longer helps. I would store tables and waiting parties as rows and do each release in one transaction. The transaction first runs a conditional update that clears the table only if it still holds the named visit. It then selects the oldest waiting row of that table size with a row lock, and assigns the table. `join` must take the same lock for its table size, for example a row for that size. Otherwise a join and a release can both miss each other, and a party waits beside a free table. A request id makes a retry safe.
3. **No-show:** I would add a HELD state between free and occupied. A freed table is held for the first party until a deadline, and the party gets a message. `confirm(party)` works only while the hold is still valid. If the deadline passes, the table goes to the next party. The confirm step and the expiry step must check the same state under the same lock, so that only one of them succeeds. The restaurant decides whether a late party loses its place or keeps it for one more call.
4. **Two tables together:** I would store the allowed pairs as part of the inventory, because only neighboring tables can be joined. A combined table is available only when both parts are free, and seating a party takes both parts in one step. With this change, a release must also check the pairs that contain the table. A policy question follows, because holding one free table for its partner delays smaller parties.
5. **Expected wait:** A simple estimate uses the parties ahead in the same line, the number of tables of that size and the mean meal time. If $a$ parties are ahead, $c$ tables serve the line and a meal takes $m$ minutes on average, the estimate is about $(a + 1) \, m / c$. It assumes that all tables are busy and that departures are spread evenly. I would show a range and compare it with real waits. Counting the parties ahead in $O(\log W)$ time needs a balanced tree or a Fenwick tree over arrival numbers.
6. **VIP or another rule:** The two seating decisions sit in two small methods, and `FlexibleWaitlist` replaces only those. A VIP rule would keep a second line for each table size and read it first. Regular parties could then wait forever, so I would limit how many VIP parties may pass in a row.

**Pitfalls:**

- Treating "fits" as "has enough chairs" contradicts the example. That reading gives the table for 8 to the earlier party of 2.
- Taking only the first party of one global queue blocks everyone behind a party that does not fit.
- A `deque` needs a scan to remove a party from the middle. Marking the party as gone also works, but then the id cannot simply join again.
- A plain `dict` keeps insertion order, but removing its first key again and again can be slow in CPython. The search for the first key walks over the removed entries. `OrderedDict.popitem(last=False)` avoids that.
- Releasing a table by its id alone lets a repeated report remove the wrong party.
- Checking `party_at` first and calling `join` afterwards is not safe with several threads. The caller must use the result of `join`.
- The thread tests switch threads very often to expose races. They can show a bug, but a pass does not prove that the code is free of races.

**How to say it in the interview:**

1. "I will first ask about the tables, because the prompt leaves them out. I also want to agree on what fits means."
2. "The example skips a party of 2 for a table for 8. So each party belongs to the smallest table size that holds it. Is that right?"
3. "One list works, but each release scans it. Parties of different table sizes do not compete, so I keep one line for each size."
4. "A free table and a waiting party of the same size never exist together. That is why a new party may sit down without checking the line."
5. "Several hosts may call this, so one lock covers each call. The release also names the leaving party, so a repeated report cannot remove the wrong guests."
6. "I will trace the example and then a repeated release. After that I can let larger tables take smaller parties, which changes only two methods."
