# j031: Account scheduler with locks and automatic pick (solution)

The source gave only a short summary. This solution follows the choices in the Assumptions list of question.md.

**Clarifying questions:**
- Does the caller pass the current time, or do I read a clock? The caller passes `now`, which also makes the class easy to test.
- Can `now` go back? It cannot, and a lower value raises `ValueError`.
- Is an account free exactly at the end of its lock? Yes. The lock covers the start and not the end.
- What counts as a use for the least recently used order? Only a successful acquire counts.
- Where do accounts that were never used go? They come first, in the order in which they were added.
- What do I return when every account is locked? I return `None`, and the caller decides whether to wait.
- Can locks have different lengths? They can here. If all locks had one length, variant 3 would be enough.

**Brute force:** Keep two dictionaries, one with the end of each lock and one with the number of the last use. `lock`, `is_locked` and `acquire` need one lookup each, so they already take $O(1)$ expected time. `acquire_any` scans all $n$ accounts, skips the locked ones and keeps the oldest use. It takes $O(n)$ time per call and $O(n)$ space. I would write this version first in a 45 minute round, because it is short and easy to check. The test file uses it as its reference.

**Optimal approach:** The pick uses two different orders. The end of a lock decides *when* an account becomes free. The last use decides *which* free account goes first. These orders can disagree, because locks have different lengths. In Example 3, `b` becomes free before `a`, but `a` has the older use. One sorted structure cannot serve both orders, so I use two heaps.

1. The heap `waiting` holds `(end of lock, account)`, with the earliest end on top.
2. The heap `ready` holds `(rank, account)`, with the oldest use on top. The rank is `(0, n)` for an unused account and `(1, n)` for a used one, where `n` comes from one growing counter.
3. `acquire_any` first moves every account whose lock has ended from `waiting` to `ready`. Then it takes the top of `ready`.
4. `acquire` and `lock` change an account that may sit in the middle of a heap. I do not search for the old entry. I update the dictionaries, push a new entry, and skip an outdated entry when it reaches the top.
5. An entry in `ready` is good when its rank is current and the account is free. A locked account may be dropped there, because it has a current entry in `waiting` that brings it back.
6. When the heaps hold more than $4n + 16$ entries, I rebuild both from the dictionaries. This keeps the memory at $O(n)$ even if nobody calls `acquire_any`.

The dictionaries are the only truth. The heaps are an index over them, so a wrong or old heap entry cannot unlock an account.

**Why it is optimal:** I can prove a bound for this class together with `next_free_time`. Take $n$ distinct numbers and lock account $i$ until number $i$. Now repeat two calls $n$ times. Call `next_free_time` to get the next end, and then call `acquire_any` at that time with a very long duration. The ends come out in sorted order after $O(n)$ calls. A method that only compares times needs $\Omega(n \log n)$ comparisons to sort. So these calls cost $\Omega(\log n)$ each on average, and the heaps match that. The bound does not cover methods that use the integer values of the times in other ways. It also does not cover locks of one fixed length, and variant 3 is faster for that reason.

**Complexity:** Let $n$ be the number of accounts.

| Operation | Time |
|---|---|
| `is_locked` | $O(1)$ expected |
| `lock`, `acquire`, `release`, `add_account` | $O(\log n)$ amortized |
| `acquire_any`, `next_free_time` | $O(\log n)$ amortized |
| `locked_accounts` | $O(n)$ |

Each call pushes at most one new entry. An entry can move from `waiting` to `ready` once and can be dropped once, so its total cost is $O(\log n)$. A rebuild costs $O(n)$, and it happens only after more than $3n$ new entries. One single `acquire_any` can still take $O(n \log n)$ when many locks end together. The space is $O(n)$.

**Variants:**

*Early release.* A release sets the end of the lock to `now`. The rank does not change, so the account keeps the place that its last use gave it.

*Next free time.* If some account is free, the answer is `now`. Otherwise every account is locked, and the answer is the earliest current end. I drop outdated entries from the top of `waiting` and read the next one.

*One fixed lock length.* A later use now means a later or equal end, because every end is the use time plus the same number. The two orders agree, so one `OrderedDict` is enough. A use moves its account to the back. If the front account is locked, then every account behind it was used later and is locked too. One check answers `acquire_any`, and both methods take $O(1)$ expected time. This argument fails as soon as `lock`, `release` or different durations are allowed.

**Follow-ups:**

1. *Add an `acquire` method.* It is a check followed by a write. If `now` is below the end of the lock, return `False` and change nothing. Otherwise record the use and set the new end. A boolean is a good result here, because a busy account is a normal outcome and not an error.

2. *Pick by least recently used order.* I start with the scan over free accounts and state its $O(n)$ cost. Then I explain why the end of a lock and the last use are different orders, and I move to the two heaps. If the interviewer confirms that all locks have one length, I use the simpler `OrderedDict` version.

3. *Several threads.* The check and the write in `acquire` must happen as one step, or two threads can both see a free account. I would put one mutex around each public method. The calls are short, so one mutex is a good first choice. Each thread must also read `now` inside the mutex, because otherwise a slower thread could arrive with an older time and get a `ValueError`.

4. *Several servers.* The state moves to a shared store. In PostgreSQL I would keep a table with `account_id`, `locked_until` and `last_used`. One transaction selects a free row `ORDER BY last_used NULLS FIRST LIMIT 1 FOR UPDATE SKIP LOCKED`, and then updates it. `SKIP LOCKED` lets other servers take the next row and not wait. The order is then only approximately least recently used, which is normally fine. All times should come from the database clock, because server clocks differ.

5. *A job runs longer than its lock.* The lock ends, another job gets the account, and both jobs use it. The first job may also release a lock that now belongs to the second one. I would return a lease with a number that grows on every acquire. `release` and a new `renew` method must present that number, and an old number is refused. A long job renews before the end. The system that does the work should also refuse an old number, because a paused job may not notice that its lock has ended.

6. *Wait for a free account.* In one process I would use a condition variable. A waiting thread calls `next_free_time` and sleeps until that time, and a release wakes it earlier. It must check again after it wakes, because another thread may have taken the account. A first-in, first-out queue of waiters keeps the wait fair. Each waiter also needs a maximum wait.

7. *Testing.* Time is a parameter, so no test has to sleep. I test the exact end of a lock, and I test the case in which the end order and the use order disagree. I also run random calls against the simple scan and compare every result.

**Pitfalls:**
- Do not append an account to the back of a queue when its lock ends. That gives the order of ends and not the order of last use.
- Do not use only an `OrderedDict` and check its front when locks have different lengths. The front may be locked while a later account is free.
- Do not use `now <= until` for a locked account. The account is free at `until`.
- Do not give `last_used = 0` to unused accounts if a real use can happen at time 0. The pair `(0, n)` and `(1, n)` avoids that mix-up.
- Do not order uses by `now` alone. Two uses at the same time need the counter.
- Do not trust a heap entry without a check. A direct `lock` can make an earlier entry outdated.
- Do not move the clock before all arguments are checked. A refused call must change nothing.

**How to say it in the interview:**
1. "I will pass `now` into each call. A lock ends at its end time, so the account is free at that time. Is that right?"
2. "Step 1 is a dictionary from account to the end of its lock. I will write it and test the exact end."
3. "`acquire` is a check and a write. It returns `False` when the account is busy."
4. "For the automatic pick, I first scan the free accounts for the oldest use. That takes linear time and is easy to verify."
5. "To make it faster, I see two orders. The end of the lock says when an account is free, and the last use says who goes first. I keep one heap for each order and skip outdated entries."
6. "I will test a case in which the two orders disagree, and then talk about threads and leases that run out."
