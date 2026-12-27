# Solution for c020: Find trades with no matching counterpart

**Clarifying questions:**

- How many records are there, and do they fit in memory?
- What is the time unit, and do both sides use the same clock? Is a gap equal to the tolerance allowed?
- Can one order fill in several pieces, or does a pair use up both records?
- Is this a finished file or a live stream?
- When several pairings are valid, which records should be left over?
- Are `400` and `400.00` the same price?
- Should a malformed row stop the run, or go to a reject list?

**Brute force:** Try every valid set of pairs, keep the largest ones, and apply the priority rule. The number of sets grows exponentially, so this only works as a test oracle. A simpler method scans all sells for each buy, in time order, and takes the oldest sell that is still free and compatible. That is correct and takes $O(n^2)$ time when all records share one symbol, quantity and price. For $n = 200000$ with equal sides, it can reach about $10^{10}$ checks.

**Optimal approach:** Records with a different symbol, quantity or price can never pair. So the problem splits into independent groups, and inside a group only time matters.

1. Rewrite each price in one standard spelling. Remove leading zeros, trailing zeros after the point, and a point with nothing after it.
2. Put each record into the group for its (symbol, price, quantity), with separate lists for buys and sells.
3. Sort each list by timestamp. The sort is stable, so equal timestamps stay in input order.
4. Look at the oldest remaining buy and the oldest remaining sell.
   - If the buy is older by more than the tolerance, it stays unmatched. Move to the next buy.
   - If the sell is older by more than the tolerance, it stays unmatched. Move to the next sell.
   - Otherwise pair them and move both.
5. Walk the original input once and output the ids that were never paired.

The key insight is that the two oldest records decide everything. If they are too far apart, the older one is even farther from everything later, so it has no partner. If they are close enough, pairing them never costs a pair.

**Why it is optimal:** There are three claims.

*The number of pairs is the maximum.* Discarding is safe for the reason above. Now let the oldest buy $b$ and the oldest sell $s$ be compatible, with tolerance $T$, and take any largest pairing. If both were free, we could add a pair, so at least one is used. If only one is used, replace its pair with $(b, s)$, and the count stays the same. If the pairs are $(b, s')$ and $(b', s)$, replace them with $(b, s)$ and $(b', s')$. The second pair is valid because $s' - b' \le s' - b \le T$ and $b' - s' \le b' - s \le T$. So some largest pairing contains $(b, s)$, and the argument repeats on the rest.

*Older records have priority.* Cut the list of buys after any buy. The scan makes the same decisions up to that point, so it is also a maximum for the shortened list. A buy that the scan leaves out therefore could not be added to the older buys that it did pair. The same holds for sells. This is exactly the rule in the assumptions, and the randomized tests check it against every possible pairing.

*The time bound is tight for methods that only compare timestamps.* Take one group with tolerance 0, $m$ distinct buy times, and sell times that are the same values in an unknown order. A run that answers "all matched" must have compared each buy directly with its equal sell. Otherwise we could move one sell time by a tiny amount without changing any comparison result, and the answer would be wrong. So each of the $m!$ orders ends in its own leaf of the decision tree. A comparison has three results, so the depth is at least $\log_3 m!$, which is $\Omega(m \log m)$. The bound does not cover methods that hash or bucket integer timestamps. With tolerance 0, hashing the timestamp gives $O(n)$ expected time.

**Complexity:** Grouping takes $O(n)$ expected time, sorting takes at most $O(n \log n)$, and the scan takes $O(n)$. The total is $O(n \log n)$ time and $O(n)$ space. This treats prices and ids as short strings. If the file is already in time order, the lists need no sort and the total drops to $O(n)$ expected time.

**Variants:**

- **Partial fills:** `unfilled_quantities` groups by symbol and price only. The scan is the same, but a compatible pair trades the smaller of the two open quantities. The pointer moves on only when a record is completely filled. Picture a record of 100 as 100 records of one unit with the same time. The proof above then applies, so the total matched quantity is the maximum. Each step finishes at least one record, so the scan is still $O(n)$ and does not depend on the size of the quantities.
- **Live stream:** `StreamingReconciler` keeps a queue of open records for each key and one queue of recent arrivals across all keys. An arrival first expires every record that is more than the tolerance older. It then pairs with the oldest open record of the other side, or it waits. After expiry, one key never has open records on both sides, because they would already have paired. Each record enters and leaves each queue once, so an `add` call costs $O(1)$ amortized expected time. Memory is proportional to the number of records inside one tolerance window. The result equals the batch result, and the tests check that.
- **When a break is final:** A record at time $t$ becomes a proven break only when a timestamp above $t + T$ arrives. A quiet market delays the report, so a real service also needs heartbeats or a timer.

**Follow-ups:**

1. *Why not floats for money?* Most decimal fractions have no exact binary form. In Python, `0.1 + 0.2` gives `0.30000000000000004`. Equality tests then fail for amounts that should be equal, and errors build up over many additions. I would use integer ticks or cents, or a decimal type. Here only equality matters, so a standard string is enough. If I had to add prices, I would convert them to integers at a fixed scale.

2. *Which questions come first?* I would ask about scale, time precision, partial fills and streaming, because each one changes the design. Then I would ask about the tie rule, because it changes the output. I would state my assumption when the interviewer has no preference.

3. *How do you split the code?* The parser turns text into records and knows nothing about matching. The price function owns the meaning of an equal price. The matcher takes records and returns ids, with no input or output. A thin outer function joins them. A new file format then changes only the parser, and a new matching rule changes only the matcher. Each part has its own tests.

4. *What if the file does not fit in memory?* Partition it by a hash of (symbol, price, quantity), so that possible partners land in the same partition. Handle each partition alone. One busy key could still be too large, so sort that partition on disk and scan it with the streaming method. Tag each record with its row number first. Use the number to order equal timestamps, and sort the breaks by it at the end.

5. *What if prices may differ by one tick?* The groups break down, because "within one tick" is not transitive. A record now has two loose conditions, time and price, and the exchange argument needs a single order. The general answer is a maximum matching in a bipartite graph, for example with Hopcroft–Karp in $O(E \sqrt{V})$ time. In practice I would match exact prices first, then run a second pass with the looser rule on what is left. I would label those pairs as lower confidence and say that two passes may not give the maximum count.

6. *How do you choose the tolerance?* Measure the time gaps of pairs that are known to be right, for example those with a shared execution id. Set the tolerance a little above a high percentile of those gaps. A value that is too small creates false breaks, and one that is too large hides real ones. A constant delay of 3 ms is an offset, so I would subtract it before matching and keep the tolerance small. I would also watch the median gap for each source, because drift shows up there first.

7. *How would you design the service?*
   - **Ingest:** Internal fills and counterparty files go into an append-only log. An adapter for each source converts them to one record format and sends bad rows to a reject queue.
   - **Match:** Workers are partitioned by symbol, so that one worker sees all candidates. They pair by a shared execution id when one exists, and use the time window only as a fallback.
   - **Store:** Each pair and each break gets a row with its state, the rule that produced it and the rule version. Writes use the record id as a key, so a replay does not create duplicates.
   - **Late data:** A late record can close an open break. A nightly batch run over the full day is the final answer, and it is compared with the live result.
   - **Operate:** People see breaks sorted by money at risk and by age. Alerts watch the break rate for each counterparty, the input lag and the reject count.

**Pitfalls:**

- Pairing each record with its nearest partner can lose a pair. In Example 3 the closest records are the buy at 6 and the sell at 5. After that pair, the buy at 0 and the sell at 12 are too far apart. The right answer pairs 0 with 5 and 6 with 12.
- Using `float(price)` as a key merges prices such as `0.1` and `0.10000000000000000001`.
- `Decimal(price)` is exact and works as a dictionary key. However, `Decimal.normalize()` rounds to the current context, which has 28 digits by default. `Decimal` also accepts `NaN` and `1e3`, so it needs its own format check.
- Removing trailing zeros from a price without a point turns `400` into `4`.
- Using `<` instead of `<=` for the gap fails when the gap equals the tolerance.
- Sorting the whole input and then printing in that order breaks the output rule. Keep the row numbers.
- Sorting by (timestamp, id) changes who wins a tie. The assumption uses the input row.
- `int()` accepts `1_000`, `+5` and digits from other scripts, so the parser checks the text first.

**How to say it in the interview:**

1. "Before I code, I want to check the scale, the time precision, partial fills, and whether this is a batch or a stream."
2. "Several pairings can be valid. I will make as many pairs as possible and give older records priority, unless you prefer another rule."
3. "Symbol, quantity and price must be equal, so I group by them. I put prices into one standard form and I do not use floats."
4. "Inside a group I sort both sides by time and compare the two oldest. If the gap is too large, the older one is a break. Otherwise I pair them."
5. "This never loses a pair, because any best pairing can be rearranged to include the two oldest. The cost is $O(n \log n)$ time and $O(n)$ space."
6. "I will test a gap equal to the tolerance, equal timestamps, unsorted input and different spellings of a price. After that I can extend it to partial fills or a stream."
