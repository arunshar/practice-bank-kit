# i006: Policy violation record aggregation, solution

**Clarifying questions:**

- What should each query return? I propose an integer for queries 1 and 2, and a dictionary from policy to count for query 3.
- Do both ends of the date range count? I assume that they do.
- Does a pin that broke two policies count once in query 2? I assume that it does, and that it counts once under each policy in query 3.
- What comes back when nothing matches? I return 0 or an empty dictionary.
- Is the date always `YYYY-MM-DD`? If it is, I can compare the strings directly.
- Are the records sorted, and can new ones arrive later? I assume an unsorted, fixed log.
- How large is the log, and how many range queries will come? The answer decides whether an index is worth its cost.

**Brute force:** For each query, scan all $n$ records and append each matching pin to a list if the list does not already hold it. The membership check scans the list, so a query costs $O(nu)$ time, where $u$ is the number of different pins that match. That is $O(n^2)$ in the worst case.

**Optimal approach:** The key insight is that a set does the "count once" work for us. We add every matching pin to a set, repeated rows change nothing, and the answer is the size of the set.

1. During construction, build `policy -> set of pins`. Query 1 is then the size of one stored set.
2. For query 2, scan the records and add each pin whose date is in the range to one set.
3. For query 3, scan the records and add each matching pin to the set of its own policy. Return the sizes.

Zero-padded ISO dates have a fixed width and put the year first, so string order equals date order. The code checks the format once, when a record or a query arrives.

This small version is the one to write first. One report says that the interviewer liked a solution that stored only what each part needed.

**Why it is optimal:** Consider one range query over an unsorted log with no index. The method must read every record in the worst case. Suppose it skips record $r$, and every other record is outside the range. Then $r$ could hold a pin inside the range or outside it, and the two logs have different answers. The method cannot tell them apart, so $\Omega(n)$ is a lower bound, and the scan matches it in expected time. With an index this argument no longer applies, and the variants below do better on small ranges.

**Complexity:** Here $n$ is the number of records. Hash operations take $O(1)$ expected time, and policy names and dates are treated as short strings.

| Operation | Expected time | Extra space |
|---|---|---|
| Construction | $O(n)$ | $O(n)$ |
| Query 1 | $O(1)$ | $O(1)$ |
| Query 2 | $O(n)$ | $O(n)$ worst case |
| Query 3 | $O(n)$ | $O(n)$ worst case |

Every variant below also stores $O(n)$ data, and the variant with ranges known in advance adds $O(q)$ space for its $q$ ranges and answers. A range query uses extra space for the different items that it matches.

**Variants:**

- **Five timestamp queries:** `PostViolationLog` builds `policy -> posts` and `post -> policies` in one pass, so the first two queries need no scan. The input is sorted, so binary search finds the first index with time at least `start` and the first index with time greater than `end`. The exact timestamp query is the same slice with equal ends. A time query costs $O(\log n + k)$ expected time for $k$ matching rows. The policy list for a post costs $O(m \log m)$ for $m$ policies, because I sort it.
- **The last of the five queries:** Integer counters answer the record reading, and one set per policy answers the reading with different posts. In my example the two readings give 3 and 2 for spam. Ask first, then test with a repeated row, because that row exposes a mix-up.
- **Staged onsite:** Write only what the current part needs, run the tests, and then ask for the next part. Do not build the index before someone asks for it.
- **Many date range queries:** `ManyQueryViolationLog` sorts once by date in $O(n \log n)$ time. Each range query then costs $O(\log n + k)$. The gain is large for narrow ranges, and it disappears when the range covers most of the log.
- **All ranges known in advance:** `count_unique_pins_for_ranges` avoids reading the slice for every query. It sorts the ranges by end date and reads the records in date order. For each pin it keeps one mark, at the position of the latest row read so far. A pin is in the range exactly when its mark is at or after the start, so the answer is a count of marks. A Fenwick tree moves and counts marks in $O(\log n)$. With $q$ ranges the total is $O(n \log n + q \log q + q \log n)$, whatever the width of the ranges.

**Follow-ups:**

1. **What does each of the three sets do, and are they compared?** The wording in the report is short, so I read it as a question about purpose. The first is the stored set of pins for each policy, and it covers all dates. The second is one temporary set for the whole range. The third is a temporary set for each policy inside the range. They answer different questions, so the code never compares them. The size of the second set is also not the sum of the sizes in the third group, because a pin with two policies would count twice. The union of the per-policy sets does equal the second set. If a caller always wants both range answers, one scan can fill both.
2. **How would you optimize further?** I would first ask about the read pattern.
   - For many narrow ranges, I sort by date and use binary search.
   - If many rows repeat on one day, I keep `date -> policy -> pins` and merge the days in the range. Repeats inside a day are then paid for once.
   - If the ranges are known in advance, I use the offline sweep above.
   - If the same ranges repeat, such as the last 7 days, I cache those answers.
   - Different pins cannot be added across days, so prefix sums of daily counts give a wrong answer. Pin 101 would count on every day it appears.
   - For very large logs where an estimate is fine, I keep one HyperLogLog sketch per day and policy. Sketches merge without double counting, and the error is a known trade for small memory.
3. **What would you ask for in a pull request review?**
   - I want tests for repeated rows, one pin with several policies, both ends of the range, an empty range and an unknown policy.
   - I want docstrings that state the range rule, the meaning of "unique" and the empty result.
   - I want validation of dates and of reversed ranges, with a clear error.
   - I want a stated time zone for the date, because a violation near midnight can fall on either day.
   - I want a note on expected log size, and a benchmark if the change claims to be faster.
   - I want to know if records can arrive after construction and if several threads will use the object.
   - I would also check that a read does not change state. Indexing a `defaultdict` with an unknown policy adds an empty entry.
4. **How do the layouts compare in memory?**

   | Layout | Entries stored | Good for | Weak for |
   |---|---|---|---|
   | `policy -> pins` | one per different (pin, policy) pair | query 1 | It has no dates, so it cannot answer a range query. |
   | `date -> records` | one per record | queries 2 and 3 on narrow ranges | Repeated rows stay unless you remove them. |
   | `date -> policy -> pins` | one per different (date, policy, pin) triple | query 3, and query 2 by merging | It has many small sets, and each set has overhead. |

   The first layout is never larger in entries than the third, because dropping the date only merges triples.

**Pitfalls:**

- Counting rows gives a wrong answer when a row repeats or when a pin breaks one policy on two dates. Removing exact repeats alone fixes only the first case.
- Adding the per-policy counts to answer query 2 counts a pin with two policies twice.
- Using `bisect_left` for the end of the range drops every record on the end date.
- Comparing dates as strings fails without zero padding, because `"2026-10-01" < "2026-9-01"` as strings.
- `date.fromisoformat` also accepts forms such as `20260301` in recent Python versions, so the code compares the parsed date with the input.
- Keep an eye on the clock in the five-query form. Share one helper that finds the slice, and the three time queries become one or two lines each.

**How to say it in the interview:**

1. "I count different pins, and rows can repeat, so I will use sets. I will treat both ends of the range as included, return 0 or an empty map for no match, and count a pin once overall even if it broke two policies."
2. "Query 1 needs only a stored set of pins for each policy. I will write it and run a test with a repeated row."
3. "Queries 2 and 3 scan the log and collect matching pins, first into one set and then into one set for each policy. Each costs linear time."
4. "Let me run the edge cases: a one-day range, a range with no records, and one pin with two policies."
5. "If many range queries come, I sort by date once and use two binary searches, so a query pays only for the rows it matches."
6. "Before I merge this, I would add date validation, a stated time zone and tests for both ends of the range."
