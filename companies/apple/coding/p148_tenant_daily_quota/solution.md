# p148: solution

The statement, Example 1, the limits and the first follow-up come from the source. The source also tags the question with hash table, simulation, design and concurrency. The expiring variant and the other follow-ups are practice additions. The Snowflake bank has a related quota system design (f080). Its idea of a hold that is later settled matches this task, but it has no code, so this entry was written new.

**Clarifying questions:**

- Does a commit count for the day of the reservation or for the day on which it arrives?
- Does a denied request use up an id?
- Can the caller commit again after an error?
- May the real usage be larger than the reserved amount?
- Can several threads call this at once?
- Do reservations ever expire?

**Brute force:** Store every reservation in a list. For each operation, add up the amounts of the matching tenant and day. One operation then costs $O(R)$ for $R$ reservations. With $N$ operations the total is $O(N^2)$, which is far too slow for $N = 100{,}000$.

**Optimal approach:** Keep two hash maps and one counter.

1. `taken` maps (tenant, day) to one number: the committed usage plus the open reservations.
2. `open` maps a reservation id to its (tenant, day) and its reserved amount.
3. `RESERVE` reads `taken` and checks `amount > Q - taken`. If the amount fits, it adds the amount to `taken`, gives out the next id and stores the reservation.
4. `COMMIT` looks up the id. An id that is missing is an error, and so is an `actual` above the reserved amount. Otherwise it deletes the entry and lowers `taken` by the reserved amount minus `actual`.
5. `QUERY` returns `Q - taken`. It must not create an entry.

One number per tenant and day is enough. A commit turns held units into used units, and both count against the quota in the same way. Only the unused part changes the sum.

A committed reservation can be deleted at once. After that, its id is simply missing. The answer is `ERROR` in both cases, so the program never needs to tell them apart.

This trace shows Example 1 with $Q = 100$.

| Operation | `taken` for (a, 1) | Open reservations | Output |
|---|---|---|---|
| `RESERVE a 1 60` | 60 | 1: 60 | `OK 1` |
| `RESERVE a 1 50` | 60 | 1: 60 | `DENIED` |
| `COMMIT 1 30` | 30 | none | `OK 70` |
| `RESERVE a 1 70` | 100 | 2: 70 | `OK 2` |
| `QUERY a 1` | 100 | 2: 70 | `0` |

**Why it is optimal:** Each operation does a fixed number of hash map steps. A program that prints one line per operation needs at least $N$ steps, so the total cannot grow more slowly than $N$.

**Complexity:** A map lookup hashes or compares the tenant name, so each operation takes $O(L)$ average time for a name of length $L$. A failed `COMMIT` stops after the id lookup and is $O(1)$ on average. Each reservation has at most one successful commit, so that cost can be charged to its `RESERVE` line. The whole run therefore takes average time proportional to the length of the input text. The memory is one entry for each tenant and day that ever had a successful reservation, plus one entry for each open reservation. `run_commands` also holds the input and the output.

**Variants:**

1. **Reservations that expire:** `ExpiringQuotaEnforcer` also keeps a queue of (end time, id). The lifetime is the same for all reservations and time never goes down. So the front of the queue always expires first, and no heap is needed. Every call first moves the clock and frees what has expired. An entry whose id is no longer open was committed in time, and the code skips it. Each reservation enters and leaves the queue once, so the extra work is $O(1)$ per operation when averaged over the whole run. One single call can still free many reservations. If each reservation had its own lifetime, I would use a heap ordered by end time.

**Follow-ups:**

1. **Concurrent calls (from the source):** Three things can go wrong.
   - Two threads read "40 left" at the same time, and both reserve 40. The check and the update must be one atomic step.
   - Two threads commit the same id, and the unused part comes back twice. The "is it open" check must be in the same atomic step as the change.
   - Two threads receive the same id. The counter needs protection too.

   One lock around every method solves all three, and it is my first answer. Python's global interpreter lock is not enough, because a thread can lose control between the check and the update. `SharedQuotaEnforcer` shows the next step for many tenants. It splits the keys into 16 parts with one lock each, so callers of different parts do not wait for each other for long. A separate lock guards the ids. A thread may take the id lock while it holds a part lock, but never the other way around, so a deadlock cannot form. `commit` finds the reservation first and then checks the `open` flag again under the part lock, because another thread may have won in between.
2. **Many servers and one database:** Let the database make the decision in one conditional statement. I ran these statements in SQLite on Example 1 and on 1,500 random operations, one caller at a time. They are not part of `solution.py`.

```sql
-- reserve: success means that the UPDATE changed exactly one row
INSERT INTO daily_use (tenant, day, taken) VALUES (:tenant, :day, 0) ON CONFLICT DO NOTHING;
UPDATE daily_use SET taken = taken + :amount
 WHERE tenant = :tenant AND day = :day AND taken + :amount <= :quota;
INSERT INTO hold (tenant, day, amount) VALUES (:tenant, :day, :amount);

-- commit: success means that the first UPDATE changed exactly one row
UPDATE hold SET open = 0 WHERE id = :id AND open = 1 AND amount >= :actual;
UPDATE daily_use SET taken = taken - :reserved + :actual WHERE tenant = :tenant AND day = :day;
```

   Each group runs in one transaction. The last statement of each group runs only if the conditional update changed a row. In the commit, the values `:tenant`, `:day` and `:reserved` come from the `hold` row with this id, and those fields never change. Ids from a database may have gaps, so I would ask whether the rule "grow by 1" matters in production.
3. **Lost reply:** The caller sends its own request key with `RESERVE`. The service stores the key together with the result. A repeated key returns the stored result and holds nothing new. Keys can be dropped after the longest time in which a caller may retry.
4. **Usage above the reservation:** The task says `ERROR`, and I would follow it. In a real service the work has already happened, so an error hides true usage. Two better rules exist. The caller can extend the reservation before it goes over. Or the service records the true usage, lets the day go over its limit, and denies the next request.
5. **Memory over years:** Committed reservations are already deleted. Old days stay, so I would remove a day some time after it ends, once it has no open reservation. That needs a rule for late commits, and expiry gives one.
6. **Quota per tenant:** Store the quota by tenant and read it at check time. If an operator lowers it below `taken`, the remaining quota is negative. I would show 0 and deny new requests until the next day, and I would not cancel open reservations.

**Pitfalls:**

- With reservations in a Python list, id 0 becomes index -1 and silently picks the last reservation. A map, or a check for ids below 1, avoids this.
- Changing the state before all checks pass breaks the rule that an `ERROR` changes nothing.
- Counting a late commit against the current day is wrong. The reservation carries its own day.
- Giving an id to a denied request shifts all later ids.
- Using a default dictionary for `QUERY` adds an entry for every tenant that someone asks about.
- Printing and flushing each line separately can be slow for 100,000 operations. Collect the lines and print once.

**How to say it in the interview:**

1. "Remaining is the quota minus committed usage minus open reservations. I can keep the last two as one number per tenant and day."
2. "A second map goes from the id to the reservation, so every operation is a few map steps."
3. "On commit I give back the reserved amount minus the real usage, and I delete the reservation. A second commit then fails by itself."
4. "I check everything first and change the state last, so an error has no side effects."
5. "For threads, the check and the update must be one atomic step. I start with one lock and split it by tenant and day if it becomes busy."
6. "I will test an exact fit, a commit that is too large, a double commit, id 0 and two days at once."
