# Solution h007: Split stay covered by two listings

**Clarifying questions:**

- Are the pairs ordered or unordered? The source asks for unordered pairs, each once. Another wording asks for the first and the second stay, so I confirm this before I code.
- Do you want only the names, or the split day too?
- Does "no overlap" describe the hosted days or the free days? I assume the hosted days, so both listings may be free on the same day.
- What about a listing that covers the whole range alone? The source leaves such pairs out, and some interviewers count them. I add a flag.
- Are both ends of the range included, and are the day lists sorted and unique? I assume an inclusive range and make no promise about the lists.

The return order is free, so I sort the result to keep tests stable.

Let $n$ be the number of requested days, $L$ the number of listings, $D$ the total number of listed days, and $K$ the number of pairs in the answer.

**Brute force:** Store each listing as a set. For every pair, both directions and every moving day, check all $n$ days. This takes $O(D + L^2 n^2)$ time. The test file uses this version as its reference. The source accepts a first version like this in under 10 minutes. It quotes $O(L^2 D)$ for it, where $D$ stands for the days in the range. That needs a small change: for each pair, measure the free blocks at both ends once, and do not check every moving day again.

**Optimal approach:** Two numbers per listing hold everything that matters.

- `head` is the number of free days in a row, counted from the first requested day.
- `tail` is the number of free days in a row, counted back from the last requested day.

Suppose the first host keeps $k$ days. It needs $k \le head_A$, and the second host needs $n - k \le tail_B$. Each host takes at least one day, so $1 \le k \le n - 1$. For $n \ge 2$, a valid $k$ exists exactly when $head_A \ge 1$, $tail_B \ge 1$ and $head_A + tail_B \ge n$. Free days in the middle of the range that touch neither block do not matter.

**Each pair once:** A listing with a missing day has $head + tail \le n - 1$. Suppose that two such listings worked in both directions. Then $head_A + tail_B \ge n$ and $head_B + tail_A \ge n$, so the four numbers add up to at least $2n$. They add up to at most $2n - 2$, so this cannot happen. After the full listings are removed, a pair works in one direction at most and shows up once. Only `include_full=True` needs a set to remove repeated pairs.

The steps are as follows.

1. Turn each list into a set of requested days, and measure `head` and `tail`.
2. Remove the listings with `head == n`, unless the caller wants them.
3. Sort the listings by `tail`, longest first.
4. For each first host with $head_A \ge 1$, compute `needed = max(1, n - head_A)`. Read the sorted list until a tail is shorter than `needed`, and skip the first host itself.
5. Write each pair with the smaller name first, and sort the pairs.

On the reported example the range has 9 days.

| Listing | Requested free days | `head` | `tail` |
|---|---|---|---|
| A | 3, 6, 7, 10, 11 | 1 | 2 |
| B | 3, 4, 5, 6, 8, 9, 10 | 4 | 0 |
| C | 7, 8, 9, 10, 11 | 0 | 5 |

Only B and C reach 9, because $4 + 5 = 9$. A can open the stay and C can finish it, but $1 + 5 = 6$ leaves a gap.

**Why it is optimal:** Any correct method must write $K$ pairs. It must also read the listed days in the worst case, because one unread entry can be the only missing day of a pair. So $\Omega(D + K)$ is a lower bound for this input format. The method adds only the cost of sorting. Step 4 reads at most two entries per first host that give no pair, which are the host itself and the entry that stops the loop.

**Complexity:** Building the sets and measuring both numbers takes $O(D)$ expected time. Sorting the listings takes $O(L \log L)$. Finding the pairs takes $O(L + K)$, and sorting them takes $O(K \log K)$, which is $O(K \log L)$ because $K < L^2$. The total is $O(D + L \log L + K \log L)$ time and $O(D + L + K)$ space, with name comparisons counted as constant. The length $n$ does not appear, so a very long range costs nothing extra.

**Variants:**

1. **Split day:** The second host can start no earlier than its tail allows, so the earliest split day is `end - tail_B`. The pair loop already knows the direction. The time is the same as for the base problem.
2. **First stay and second stay:** Keep the direction that the loop finds, and keep the full listings. Two full listings then appear in both directions. The time is the same.
3. **Count only:** Sort the tails of the listings with a missing day, and use binary search to count the tails of at least $n - head_A$ for each first host. No pair counts twice, by the argument above, and no listing counts itself. With $f$ full listings, `include_full=True` adds $f(f-1)/2$ pairs of full listings, and $f$ pairs for each other listing that is free on the first or the last day. This takes $O(D + L \log L)$ time, and it does not depend on $K$.
4. **No shared free day:** The free requested days of the first host must be exactly one block at the start, and those of the second host must be exactly the rest. So each listing qualifies only when its number of free requested days equals its head or its tail. Group the second hosts by block size in a hash map, and look up $n - head_A$. This takes $O(D + L + K \log K)$ expected time.
5. **All moving days:** The first host can keep any $k$ from $\max(1, n - tail_B)$ to $\min(head_A, n - 1)$. The last hosted day is `start + k - 1`. The answer is one block of days, and it is empty when the lower limit is larger.

**Follow-ups:**

1. **One bit for each day (reported):** Store the requested days of a listing as an integer `m`, where bit 0 is the first day. Let `full = (1 << n) - 1`. Then `head = (m ^ (m + 1)).bit_length() - 1`, and `tail = n - (full ^ m).bit_length()`. The test `m_A | m_B == full` is necessary but not enough. With P free on days 1 and 3 and Q free on day 2, the union is full, but the guest would move twice. The pair also needs $head_A + tail_B \ge n$ in one of the two directions. That second test already implies the first one, so the union test only rejects most pairs early. With 64-bit words, the pair loop takes $O(L^2 \cdot n/64)$ time. Reading the days, sorting the names and building the integers adds $O(D + L \log L + Ln)$ in my code. It wins for a few hundred listings and a short range. For many listings, the sorted list of tails above is better.
2. **More listings (reported):**
   - **Three listings:** The outer hosts need only a head and a tail, as before. The middle host needs one free run that reaches from the first host's block to the third host's block. For each run of each middle host, the smallest block for the first host ends on the day before the run, and the smallest block for the third host starts on the day after it. Each outer host keeps at least one day. I read the first hosts with a long enough head and the third hosts with a long enough tail from two sorted lists. Before that, I check that the longest tail is long enough. Without this check, 20,000 listings that all miss the last day would cost $L^2$ steps for an empty answer. With $W$ combinations of run, first host and third host, the time is $O(D + L \log L + W)$ plus the sort of the result. $W$ can be larger than the number of triples, because one triple can work with several runs.
   - **As many different listings as possible:** I first ask whether the guest may come back to a listing. If yes, every listing that takes part only needs one day of its own, and any free listing can host the days that are left. This is a maximum matching between listings and days. If some day is free in no listing, there is no answer. `most_distinct_listings` uses the Hopcroft-Karp method, which takes $O(D \sqrt{L})$ time. In one run with 20,000 listings and 1,000,000 listed days it took 2.5 seconds. If each listing may host only one block, the matching no longer fits. For up to about 15 listings I would use a table over the set of used listings and the next open day.
3. **API contract (reported):** The section below gives one.
4. **Running time (reported):** The first solution checks all pairs and all days. The head and the tail reduce each pair to one comparison, which gives $O(D + L^2)$. The sorted list of tails then removes the pairs that fail, which gives $O(D + L \log L + K \log L)$.
5. **Fewest stays:** From the current day, pick the listing whose free run reaches furthest, and move on the day after it ends. This greedy choice is safe. Take any other plan, and compare the last hosted day after each stay. Suppose the greedy plan was not behind before this stay. If the other plan's next stay ends on or after the greedy plan's current day, its run contains that day, so the greedy choice reaches at least as far. By induction, the greedy plan is never behind. `fewest_stays` finds the furthest reach for every day in $O(D)$ expected time, and then it jumps through the range.
6. **Cheapest split:** For each $k$, keep the two cheapest first hosts among listings with $head \ge k$, using running price sums. Do the same for second hosts that take the last $n - k$ days. For each $k$, combine the best two entries that are different listings. Two entries per side are enough, because at most one of them can clash. Each listing adds only `head` and `tail` entries, so the total time is $O(D)$ expected. I describe this one without code.
7. **Many searches and changing bookings:** Store the free runs of each listing as sorted, disjoint intervals. The head for a range comes from the run that contains `start`, and the tail comes from the run that contains `end`. Each lookup is one binary search, so finding all heads and tails costs $O(L \log R)$, where $R$ is the largest number of runs. The sort by tail then adds $O(L \log L)$ before the pairs are listed. A booking splits a run, and a cancellation can join two runs. The final booking must check both listings again in one transaction, because the search result can be old.
8. **Minimum nights and real dates:** With a minimum of $m$ nights for all hosts, $k$ must lie between $\max(m, n - tail_B)$ and $\min(head_A, n - m)$. With a minimum per listing, use $m_A$ for the first host and $m_B$ for the second, and test each candidate pair. Convert dates with `date.toordinal()`, which gives consecutive integers across months and leap years. Decide first whether the checkout date counts, because a stay of nights normally leaves it out.
9. **Millions of listings:** Filter first by area, guest count and price. Split the listings into shards by area, because the two homes should be close to each other. Each shard keeps the free runs in memory, computes heads and tails, and returns only its best pairs. Rank by total price and by distance between the homes, and stop after one page. The full list can hold about $L^2$ pairs, so the service should not build it.

**API contract:** The request can be large, so it is a POST, and it changes nothing on the server.

```text
POST /v1/split-stays:search
{
  "start_date": 3, "end_date": 11,
  "listings": {"A": [1, 2, 3], "B": [3, 4, 5]},    or "search_id" for stored listings
  "include_single_listing": false,
  "page_size": 50, "page_token": null
}

200 OK
{
  "pairs": [{"first": "B", "second": "C", "earliest_split_date": 6}],
  "next_page_token": null
}
```

- **Dates:** Both ends are included, and the document says so. A real service would use dates such as `2026-03-11` in place of integers.
- **Errors:** 400 for a body that cannot be parsed. 422 for a day below 1, or a start after the end, with the name of the field. 413 for too many listings or days. 404 for an unknown or expired `search_id`. A search without a pair is not an error. It returns 200 and an empty list.
- **Paging:** The order is fixed by the two names, so the token holds the last pair of the page and the version of the listings. An offset would skip or repeat pairs when a booking changes the data between two pages. The server continues after the last pair, and it returns 409 when that version is gone.
- **Large sets:** Sending all listings with each request does not scale. The client then sends a `search_id` or an area, and the server reads the free days itself.
- **Limits:** The service sets a maximum page size and a time limit, and it lets each client send only a certain number of requests per minute.

**Size of the answer:** With 20,000 listings of which half are free only on the first day and half only on the second day of a two-day range, there are $10{,}000 \cdot 10{,}000$ pairs, which is 100 million. No method can list them quickly, so ask whether the caller needs every pair, a count or one page of results.

**Pitfalls:**

- A union test is not enough. With P free on days 1 and 3 and Q free on day 2, the union covers days 1 to 3, but the guest would move twice.
- Returning both `(A, B)` and `(B, A)` is wrong for the reported version, because its pairs are unordered.
- A pair with several moving days must appear once. A loop over the split days needs a `break` after the first hit.
- When full listings are kept, a full head gives `n - head = 0`. Without `max(1, ...)`, that listing would pair with listings that cannot host the last day. It would also pair with itself unless the code skips it.
- A range of one day has no pair, so it needs its own check.
- A loop over the whole range for each listing costs $O(nL)$. The code stops at the first missing day.

**How to say it in the interview:**

1. "I will first confirm that the pairs are unordered, that both ends are included, and whether a home that covers everything counts."
2. "The direct solution tries every pair and every moving day. I can write it first, and I keep it as a test reference."
3. "A first host only needs its free streak from the first day. A second host only needs its free streak up to the last day."
4. "A pair works when both streaks are at least one day and they add up to at least the length of the range."
5. "I sort the listings by the second streak, so for each first host I read only real partners and then stop."
6. "I will test no pair, one pair, a pair with several moving days, a one-day gap, a home that covers everything, and a range of one day."
7. "For the API, I would send a POST with the range and the listings, return a page of pairs with a token, and use 422 for a bad range."
