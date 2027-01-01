# j031: Account scheduler with locks and automatic pick (solution)

**Clarifying questions:**
- Is an account available exactly at the end of its lock? I assume yes, so the test is `locked_until <= t`.
- `acquire` has no time argument. Does it use the time of the latest query? The statement says so, and I would ask whether I may pass `t` in directly.
- Can `t` go back between queries? The example asks about 8 and then about 1, so the base class must allow it.
- What should `acquire` do with a locked account? I refuse it and return `None`.
- Does a query count as a use? It does not. Only a successful `acquire` does.
- Which account goes first when none was ever used? I take the order of the list.
- What do I return when every account is locked? I return `None`, and the caller decides whether to wait.

**Brute force:** Keep two dictionaries, one with the end of each lock and one with the number of the last use. `is_available` and a named `acquire` need one lookup each. The automatic pick scans all $n$ accounts, skips the locked ones and keeps the oldest use. It takes $O(n)$ time per call and $O(n)$ space. The test file uses this version as its reference.

**Optimal approach:** I state the invariant first. *The accounts are kept in use order. Accounts that were never used come first, in list order, and the most recently used account is last.* A use is the only event that changes this order, and it moves one account to the end.

The first version, `AccountScheduler`, stores the end of each lock in an `OrderedDict` whose keys follow the invariant.

1. `is_available` saves `t` as the current time and compares it with the end of the lock.
2. A named `acquire` checks the lock, writes `t + duration` and moves the key to the end.
3. The automatic pick walks from the oldest use and stops at the first available account.

I would write this version in a 45 minute round. It is short, and the walk usually stops early when few accounts are locked. Its weak case is a pool in which many old accounts hold long locks.

`LargePoolScheduler` removes that walk. The question is now "which is the first position in use order whose lock end is at most $t$?" A binary tree of minimums answers it.

1. Give each account a slot number, and let the slots follow the use order. A use clears the old slot and takes the next empty slot at the end.
2. Put the end of each lock in a leaf, and let every parent store the smaller child. An empty slot holds infinity.
3. If the root is greater than $t$, no account is available. Otherwise go down from the root. Go left when the left child is at most $t$, and go right otherwise.
4. When the slots run out, number the accounts again from 0 in use order. There are at least $2n + 2$ slots, so at least $n + 2$ uses pass between two rebuilds.

The tree never assumes that time moves forward, so it also handles the times of Example 1.

**Why it is optimal:** I can prove a bound for the class together with `next_free_time`. Take $n$ distinct numbers and lock account $i$ until number $i$ in the constructor. Now repeat three calls $n$ times. Ask for the next free time, move the current time there with a query, and let the class pick an account for a very long duration. The free times come out in sorted order. A method that only compares times needs $\Omega(n \log n)$ comparisons to sort. The constructor here takes $O(n)$ time, so the $n$ rounds must do the rest of that work. One round then costs $\Omega(\log n)$ on average, and the tree matches that. A class that sorts in its constructor pays the same total earlier. The bound does not cover methods that use the integer values of the times in other ways. It also does not cover locks of one fixed length, and variant 4 is faster for that reason.

**Complexity:** Let $n$ be the number of accounts. Let $k$ be the number of locked accounts whose last use is older than that of the account picked. When nothing is available, $k = n$.

| Operation | `AccountScheduler` | `LargePoolScheduler` |
|---|---|---|
| constructor | $O(n)$ expected | $O(n)$ expected |
| `is_available` | $O(1)$ expected | $O(1)$ expected |
| `acquire` with an id | $O(1)$ expected | $O(\log n)$ amortized |
| `acquire` without an id | $O(k + 1)$ | $O(\log n)$ amortized |
| `release` | $O(1)$ expected | $O(\log n)$ |
| `next_free_time` | $O(n)$ | $O(1)$ |
| `locked_accounts` | $O(n)$ | $O(n)$ |

One single `acquire` in the large version takes $O(n)$ time when it triggers a rebuild. Both versions use $O(n)$ space. These bounds treat a time as a fixed-size number and an id as a short key.

**Variants:**

*Large pool.* This is the tree above.

*Time never goes back.* Two orders matter here. The end of a lock decides when an account becomes free, and the last use decides which free account goes first. Keep one heap of locked accounts by end, and one heap of free accounts by last use. Each `acquire` first moves every ended lock from the first heap to the second. The automatic pick then takes the top of the second heap. A named `acquire` leaves an old entry in the free heap. I skip an entry whose use number is outdated when it reaches the top, and I rebuild the free heap when it holds more than $2n$ entries. Each `acquire` takes $O(\log n)$ amortized time, and the space is $O(n)$. If time went back, an account in the free heap could be locked again, so this version refuses a smaller `t`.

*Early release and next free time.* A release writes the current time as the end of the lock and leaves the use order alone. The next free time is the smallest end of all locks, or the current time if that is larger. The root of the tree already holds this smallest end.

*One fixed lock length.* A later use now means a later or equal end, because every end is the use time plus the same number. The use order and the end order agree. If the first account is locked, then every account behind it is locked too. One check answers the automatic pick in $O(1)$ expected time. This argument needs time that never goes back, equal durations and no locks from the constructor.

*Least recently used cache.* A dictionary maps each key to a node, and the nodes form a doubly linked list in use order. A hit unlinks its node and appends it at the newest end. An insert into a full cache removes the node at the oldest end. Dummy nodes at both ends remove the special cases for an empty list. Both methods take $O(1)$ expected time, and the space is $O(\text{capacity})$.

**Follow-ups:**

1. *Add an `acquire` method.* It is a check followed by a write. If the account is locked, return `None` and change nothing. Otherwise write the new end and record the use. Returning the id for both forms of the call keeps one simple contract.

2. *Pick by least recently used order.* I state the invariant, start with the `OrderedDict` walk and give its cost. Then I offer the tree for a large pool.

3. *All available, all locked, equal recency.* When all are available, the pick is the first account in use order, so the walk stops at once. When all are locked, the walk checks every account and returns `None`, and the tree sees it at the root. Equal recency happens only for accounts that were never used, because every use has its own place in the call order. I break that tie by list order, which makes the result repeatable in tests.

4. *Which data structure wins when?* I compare an `OrderedDict`, a pair of heaps and the tree. The `OrderedDict` wins when few accounts are locked. It also wins when all locks have one length and time moves forward, because one check of the front is then enough (variant 4). It is also shorter and has no outdated entries. The heaps win when many accounts are locked for different lengths and time moves forward. They need the standard library only, but they need the rule for outdated entries. If time can go back, I use the tree of minimums.

5. *How does this differ from a standard cache?* A cache with `get` and `put` always drops the oldest entry, so the front of the list is the answer and both calls take $O(1)$ time on average. Here the oldest account may be locked, so the answer can sit in the middle of the list. That is the reason for the walk or the tree. Also, `get` counts as a use in a cache, and `is_available` is only a question here.

6. *Several threads.* The check and the write in `acquire` must happen as one step, or two threads can both take one account. I would put one mutex around each public method. That is not enough here, because `acquire` reads a time that another thread may have changed with its own query. I would pass `t` into `acquire`, or read a clock inside the mutex. In a cache, `get` also moves a node, so a lock that lets readers run together does not protect it.

7. *Several servers.* The state moves to a shared store. In PostgreSQL I would keep a table with `account_id`, `locked_until` and `last_used`. One transaction selects an unlocked row with `ORDER BY last_used NULLS FIRST LIMIT 1 FOR UPDATE SKIP LOCKED`, and then updates it. `SKIP LOCKED` lets other servers take the next row and not wait. The order is then only approximately least recently used, which is normally fine. All times should come from the database clock, because server clocks differ.

8. *A job runs longer than its lock.* The lock ends, another job gets the account, and both jobs use it. I would return a lease with a number that grows on every acquire. A release or a renewal must present that number, and an old number is refused. A long job renews before the end. The system that does the work should also refuse an old number, because a paused job may not notice that its lock has ended.

9. *Accounts that join later.* A new account was never used, so it belongs after the other unused accounts and before the used ones. An insert in the middle of an `OrderedDict` needs a rebuild in $O(n)$ time. If accounts join often, I keep the unused accounts in their own queue and check that queue first.

10. *Testing.* Time is a parameter of the query, so no test has to sleep. I test the exact end of a lock, a refused `acquire`, equal recency, and a case in which the use order and the end order disagree. I also run random calls against the simple scan and compare every result.

**Pitfalls:**
- Do not assume that `t` only grows. The source example goes from 8 to 1.
- Do not use `locked_until < t` for an available account. The account is available at the exact end.
- Do not test the result of `acquire` with `if result:`. An account id of 0 is valid and counts as false, so compare with `None`.
- Do not count a query or a refused `acquire` as a use.
- Do not append an account to the end of a queue when its lock ends. That gives the order of ends and not the order of last use.
- Do not change the `locked_until` dictionary of the caller. Copy it in the constructor.
- In the cache, do not forget that `get` is a use. Store the key inside each node, because you need it to delete the dictionary entry of the node that you drop.
- Do not iterate over an `OrderedDict` and move a key at the same time. The walk returns the id first, and the move happens afterwards.

**How to say it in the interview:**
1. "An account is available when the end of its lock is at or before `t`. I will store a copy of the dictionary."
2. "`acquire` uses the time of the last query. I will save `t` on each query, and I would prefer to pass it in."
3. "My invariant is that accounts sit in use order, with the never-used ones first in list order. Only a successful `acquire` moves an account to the end."
4. "For the automatic pick, I walk from the oldest use to the first available account. An `OrderedDict` gives me that order and a constant-time move."
5. "This is close to a standard cache, but the oldest account may be locked, so I cannot always take the front."
6. "If the pool is large and mostly locked, I would use a tree of minimums over the same order, which takes logarithmic time per pick."
7. "I will test the exact end of a lock, all accounts locked, equal recency and a time that goes back."
