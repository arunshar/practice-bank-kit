# j025: Financial account ledger with settlement and limits (solution)

**Clarifying questions:**
- Does `INIT` carry a currency? The custom input shows one and the definition does not. The code accepts both forms.
- Is a request at exactly the cutoff hour late? It is late, because "at or after" is stated.
- Is a total of exactly 5,000,000 allowed? It is allowed, because only a request that exceeds a limit is rejected.
- Does the limit use the request day or the effective day? It uses the effective day, for both the day and the week.
- Can a large ACH request be partly accepted? It cannot. The whole request is rejected.
- Do the tests of earlier parts run against the final code? The source says that they carry forward. I would ask whether any early test has ACH amounts above the limits, because Part 4 would then change its answer.

**Brute force:** Keep a list of every accepted request with its effective day, settlement day and amount. For each `BALANCE`, add up the matching entries. For each `ACH` request, add up the accepted entries of the same day and the same week. With $n$ commands this takes $O(n^2)$ time and $O(n)$ space. It is fast enough for 1000 commands, and the test file uses it as the reference.

**Optimal approach:** Split the work into two date questions and one bookkeeping step.

1. **Effective day:** A request counts for the first business day whose cutoff is still ahead of it. `STABLECOIN` keeps its own day. A weekend day or a missed cutoff moves the request to the next business day.
2. **Settlement day:** `ACH` settles on the next business day after the effective day. The other two methods settle on the effective day itself.
3. **Limits:** Compute the new daily total and the new weekly total. Check both before writing either one, so a rejection has nothing to undo. The week number is `(effective_day - 1) // 7`.
4. **Waiting money:** Put `(settlement day, amount)` at the back of a queue for that account and method. A `BALANCE` on day $d$ first moves every entry with settlement day $\le d$ from the front of each queue into the settled balance.

The key insight is that each queue is already sorted. Requests arrive in time order. For one method, a later request can never have an earlier effective day, so it can never settle earlier either. Therefore the entries that are due are always at the front, and no sorting is needed. The same fact means that the ACH counters only need the latest day and the latest week.

The order of the input handles visibility. A query runs before any later `FUND` enters a queue, so it cannot see that money. Same-day money needs no special case, because the next query on that day finds it at the front of its queue.

The source suggests one min-heap ordered by settlement day, with a sequence number to break ties. That is also correct, and it takes $O(n \log n)$ time. A heap is the safer choice if a later rule lets one method have different delays, because the queues would then no longer be sorted. For example, an ACH request with a faster paid option would break the order.

**Why it is optimal:** Changing the amount of one accepted `WIRE` can change the last balance, so a correct method must read every command. That takes $\Omega(n)$ time. The queue method handles each command in constant expected time apart from the queue moves. Each request enters a queue once and leaves it at most once, so all moves together take $O(n)$ time. The upper bound matches the lower bound.

**Complexity:** The time is $O(n)$ expected for $n$ commands, with short ids and fixed-size numbers. The space is $O(n)$ for the accounts, the waiting money and the output. The ACH counters take $O(1)$ space per account.

**Variants:**

**INIT with a currency:** The code reads the balance from the last field and accepts either three or four fields. It checks that the currency looks like a code and then ignores it. If the real task had several currencies, the balance key would become `(account, currency)`, and `FUND` would need a currency as well.

**Rules without limits:** `enforce_limits=False` skips only the quota check. No other switch is needed. A whole day means hour 0, which is before both cutoffs, so the Part 3 rules reduce to Part 2. On the inputs that Part 1 allows, Part 2 gives the same answers as Part 1.

**Follow-ups:**

1. *How would you add bank holidays?* I would keep a set of holiday dates and treat a holiday like a weekend day in one helper, the business-day test. The effective day, the settlement day and the limits all use that helper, so they change together. The queues stay sorted, because a later request still cannot get an earlier business day. A real calendar also differs by payment network and region, so I would store one calendar per method.

2. *How would you also report waiting money?* I would keep one more number per account. An accepted request adds its amount to that number. When the money settles, the amount moves from waiting to settled. A query then returns both numbers without a scan. A rejected request never touches either number.

3. *How do you handle an ACH return?* I would add a new entry that reverses the first one, with a link to the original request. I would not edit the old entry, because a ledger needs a full history. If the money is still waiting, the two entries cancel before settlement. If it has settled, the balance goes down and may fall below 0, so the product needs a rule for that case. Whether the return gives the quota back is a policy choice that I would ask about.

4. *What changes with late or out-of-order commands?* The sorted-queue argument fails, so I would use a heap for the waiting money. The limits need a counter per account and day, and one per account and week, because an old day can appear again. A late request could also change decisions that were already sent out. I would decide by arrival time, store the event time for reports, and fix mistakes with new entries.

5. *How do you avoid adding the money twice?* The client sends a unique idempotency key with each request. I store the key, the request and its result in the same database transaction as the ledger entry. A repeated key returns the stored result and adds nothing. A repeated key with different content is an error. Rejections are stored too, so a retry gets the same answer.

6. *How do you keep the limits correct with two servers?* Checking and adding must be one atomic step. I would keep one row per account and day and one per account and week. One transaction locks both rows in a fixed order, checks both limits, updates both counters and writes the entry. The fixed order prevents a deadlock between two requests. Another option sends all commands of one account to one worker, and then no two of them run at once.

**Pitfalls:**
- Do not use the request day for the limits. In the Part 4 example, the request at `1,21` belongs to Tuesday, so it does not collide with Monday's full limit.
- Do not add 1 calendar day for ACH. A Friday request before hour 20 settles on Monday, day 8. A Friday request at hour 20 settles on Tuesday, day 9.
- Do not update the daily counter before the weekly check. A rejection would then use up daily quota.
- Do not compute all settlements up front. A query would then see money from a later `FUND` on the same day.
- Do not let `hour > cutoff` replace `hour >= cutoff`.
- Do not count quota for an unknown account or a rejected request.
- `day // 7` puts Sunday in the wrong week. It happens to work here, because an effective ACH day is never a Sunday. Write `(day - 1) // 7`, which is right for every day.
- Do not print an unknown account as 0. The result is the word `FAILURE`.
- `str.isdigit` accepts digits from other scripts, so the parser compares with the ten ASCII digits.

**Practice plan from the source:**
- Spend 25 minutes on the ledger itself. Replay the four given examples, and look at the settled and the waiting money after each command.
- Spend 15 minutes on dates. Try a Friday just before and exactly at each cutoff, then weekend requests, then a weekend `STABLECOIN`.
- Spend 15 minutes on limits. Try exact totals, a rejection and then an acceptance, two accounts, and the change of week.

**How to say it in the interview:**
1. "I will read all four parts first, because the time format and the effective day affect the design. I also want to ask whether `INIT` has a currency."
2. "I will write two small functions, one for the effective day and one for the settlement day. I can test those alone on a Friday and on a weekend."
3. "I process the commands in input order. Each account has a settled balance and money that is waiting to settle."
4. "Inside one method, settlement days never go down, so a simple queue is enough. If delays could differ inside a method, I would switch to a heap."
5. "For ACH I compute both new totals first, and I write them only when both limits hold. A rejected request then leaves no trace."
6. "I will run the four examples, and then the edges: the exact cutoff hour, the exact limits, a rejection followed by an acceptance, and the change of week."
