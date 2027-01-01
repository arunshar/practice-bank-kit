# Solution h007: Split stay covered by two listings

**Clarifying questions:**

- Does the order in a pair matter? I assume that the first id hosts the earlier days, so `(A, B)` and `(B, A)` differ.
- Does "no overlap" describe the hosted days or the free days? I assume the hosted days, so both listings may be free on the same day.
- May a listing that covers the whole range be part of a pair? I assume yes, as long as the other one hosts at least one day.
- Are both ends of the range included, and are the day lists sorted and unique? I assume an inclusive range and make no promise about the lists.

Let $n$ be the number of requested days, $L$ the number of listings, $D$ the total number of listed days, and $K$ the number of pairs in the answer.

**Brute force:** Store each listing as a set. For every ordered pair and every moving day, check all $n$ days. This takes $O(L^2 n^2)$ time after the sets are built. The test file uses this version as its reference.

**Optimal approach:** Two numbers per listing hold everything that matters.

- `head` is the number of free days in a row, counted from the first requested day.
- `tail` is the number of free days in a row, counted back from the last requested day.

Suppose the first host keeps $k$ days. It needs $k \le head_A$, and the second host needs $n - k \le tail_B$. Each host takes at least one day, so $1 \le k \le n - 1$. For $n \ge 2$, a valid $k$ exists exactly when $head_A \ge 1$, $tail_B \ge 1$ and $head_A + tail_B \ge n$. Free days in the middle of the range that touch neither block do not matter.

The steps are as follows.

1. Turn each list into a set of requested days, and measure `head` and `tail`.
2. Sort the listings by `tail`, longest first.
3. For each first host with $head_A \ge 1$, compute `needed = max(1, n - head_A)`. Read the sorted list until a tail is shorter than `needed`, and skip the first host itself.
4. Sort the partners of each first host by id, so the output order is fixed.

On example 1, B has a head of 4 and C has a tail of 3. The range has 7 days, and $4 + 3 = 7$, so the pair works with one moving day.

**Why it is optimal:** Any correct method must write $K$ pairs. It must also read the listed days in the worst case, because one unread entry can be the only missing day of a pair. So $\Omega(D + K)$ is a lower bound for this input format. The method adds only the cost of sorting. Step 3 reads at most two entries per first host that give no pair, which are the host itself and the entry that stops the loop.

**Complexity:** Building the sets and measuring both numbers takes $O(D)$ expected time. Sorting the listings takes $O(L \log L)$. Listing and sorting the partners takes $O(L + K \log L)$. The total is $O(D + L \log L + K \log L)$ time and $O(D + L + K)$ space, with id comparisons counted as constant. The length $n$ does not appear, so a very long range costs nothing extra.

**Variants:**

1. **Count only:** Sort the tails, and use binary search to count the tails of at least `needed`. Subtract one when the listing counted itself. This takes $O(D + L \log L)$ time, and it does not depend on $K$.
2. **No shared free day:** The free requested days of the first host must be exactly one block at the start, and those of the second host must be exactly the rest. So each listing qualifies only when its number of free requested days equals its head or its tail. Group the second hosts by block size in a hash map, and look up $n - head_A$. This takes $O(D + L \log L + K)$ time.
3. **Moving days:** The first host can keep any $k$ from $\max(1, n - tail_B)$ to $\min(head_A, n - 1)$. The last hosted day is `start + k - 1`. The answer is one block of days, and it is empty when the lower limit is larger.

**Bitmask version:** The source tags this question with array, hashmap, set and bitmask. For a short range, store the requested days of a listing as an integer `m`, where bit 0 is the first day. Let `full = (1 << n) - 1`. Then `head = (m ^ (m + 1)).bit_length() - 1`, and `tail = n - (full ^ m).bit_length()`. I checked both formulas against direct counting on random masks. The rest of the method stays the same.

**Follow-ups:**

1. **Fewest stays:** From the current day, pick the listing whose free run reaches furthest, and move on the day after it ends. This greedy choice is safe. Take any other plan, and compare the last hosted day after each stay. Suppose the greedy plan was not behind before this stay. If the other plan's next stay ends on or after the greedy plan's current day, its run contains that day, so the greedy choice reaches at least as far. By induction, the greedy plan is never behind. `fewest_stays` finds the furthest reach for every day in $O(D)$ expected time, and then it jumps through the range.
2. **Cheapest split:** For each $k$, keep the two cheapest first hosts among listings with $head \ge k$, using running price sums. Do the same for second hosts that take the last $n - k$ days. For each $k$, combine the best two entries that are different listings. Two entries per side are enough, because at most one of them can clash. Each listing adds only `head` and `tail` entries, so the total time is $O(D)$ expected. I describe this one without code.
3. **Many searches and changing bookings:** Store the free runs of each listing as sorted, disjoint intervals. The head for a range comes from the run that contains `start`, and the tail comes from the run that contains `end`. Each lookup is one binary search, so finding all heads and tails costs $O(L \log R)$, where $R$ is the largest number of runs. The sort by tail then adds $O(L \log L)$ before the pairs are listed. A booking splits a run, and a cancellation can join two runs. The final booking must check both listings again in one transaction, because the search result can be old.
4. **Minimum nights and real dates:** With a minimum of $m$ nights for all hosts, $k$ must lie between $\max(m, n - tail_B)$ and $\min(head_A, n - m)$. With a minimum per listing, use $m_A$ for the first host and $m_B$ for the second, and test each candidate pair. Convert dates with `date.toordinal()`, which gives consecutive integers across months and leap years. Decide first whether the checkout date counts, because a stay of nights normally leaves it out.
5. **Millions of listings:** Filter first by area, guest count and price. Split the listings into shards by area, because the two homes should be close to each other. Each shard keeps the free runs in memory, computes heads and tails, and returns only its best pairs. Rank by total price and by distance between the homes, and stop after one page. The full list can hold about $L^2$ pairs, so the service should not build it.

**Size of the answer:** With 20,000 listings that are all free for the whole range, there are $20{,}000 \cdot 19{,}999$ pairs, which is about 400 million. No method can list them quickly, so ask whether the caller needs every pair, a count or one page of results.

**Pitfalls:**

- A union test is not enough. With P free on days 1 and 3 and Q free on day 2, the union covers days 1 to 3, but the guest would move twice.
- A listing with a full head gives `n - head = 0`. Without `max(1, ...)`, it would pair with listings that cannot host the last day.
- A listing that covers the range would pair with itself unless the code skips it. The counting variant needs the same correction.
- A range of one day has no pair, so it needs its own check.
- A loop over the whole range for each listing costs $O(nL)$. The code stops at the first missing day.

**How to say it in the interview:**

1. "I will first confirm that the pair is ordered, that both ends are included, and that both homes may be free on the same day."
2. "The direct solution tries every pair and every moving day, and I would use it as a test reference."
3. "A first host only needs its free streak from the first day. A second host only needs its free streak up to the last day."
4. "A pair works when both streaks are at least one day and they add up to at least the length of the range."
5. "I sort the listings by the second streak, so for each first host I read only real partners and then stop."
6. "I will test touching blocks, a one-day gap, a home that covers everything, and a range of one day."
