# a064: Count customers who visit on two or more dates, solution

**Clarifying questions:**

- Which time zone decides the calendar date? Is it one store with one zone, or many stores?
- What does a timestamp look like? I assume whole seconds since the epoch, in UTC.
- Do the two dates have to be next to each other? I assume that any two different dates count.
- Do records arrive in time order? I assume that they do not.
- Is `customer_id` a clean key, or can one person have several ids?
- For the time window, is it fixed, tumbling or sliding? Is the output one number or a series?
- How many records and how many different customers should I plan for?

**Brute force:** For each different customer, scan the whole log and collect that customer's dates. With $n$ records and $m$ customers, this takes $O(nm)$ time. A simple improvement keeps a set of dates per customer in one pass. That takes expected $O(n)$ time, but it stores up to $n$ dates.

**Optimal approach:** Keep one hash map from customer to one small value, and one running answer.

- For an unknown customer, store the date of this record.
- If the stored date equals the date of this record, do nothing.
- If the dates differ, add one to the answer and replace the stored date with a "counted" mark.
- If the mark is already there, do nothing.

The key insight is that the answer needs only "one date or more than one date" for each customer. The first date that we process is enough to decide this. If any later record has a different date, the customer has two dates. If no record has a different date, the customer has one. The argument never uses time order, so late records need no special treatment. The mark makes sure that a customer with three or more dates is counted once.

I store `None` as the mark in place of the date. This matches the "first-seen date plus a flag" idea in the source, and it uses one field.

**Why it is optimal:**

- **Time:** Take a log where every record has its own customer and all dates are the same. The answer is 0. If an algorithm skips one record, change that record to another record's customer on a different date. The answer becomes 1, but the algorithm sees no difference. A correct algorithm must therefore read all $n$ records in this case, so the time is $\Omega(n)$. The hash map uses expected $O(n)$.
- **Memory:** Suppose there are $m$ possible customers and $D \ge 2$ possible dates. Each customer is unseen, seen on one particular date, or counted. That makes $D + 2$ cases per customer. If two histories differ in the case of one customer, there is a short list of future records for that customer after which the change in the count differs. For example, "seen on date $d$" and "seen on date $e$" react differently to a record on $d$. "Unseen" and "counted" react differently to two records on two dates. An exact one-pass counter must therefore keep $(D+2)^m$ states apart, which needs at least $m \log_2 (D+2)$ bits. The map stores one customer key and one date for each customer seen. The date part therefore has no large waste.

**Complexity:** Let $n$ be the number of records and $m$ the number of different customers. Hashing an id is treated as $O(1)$.

| Version | Time | Memory |
|---|---|---|
| Batch | expected $O(n)$ | $O(m)$ |
| Streaming | expected $O(1)$ per record | $O(m)$ |
| Fixed window | expected $O(n)$ | $O(m')$, for the $m'$ customers inside the window |
| Tumbling windows | expected $O(n + B)$ for $B$ blocks in the output | $O(B)$ plus one entry for each pair of block and customer |
| Sliding window | expected amortized $O(1)$ per record, plus at most $\min(\text{jump}, days)$ steps when the date moves | $O(m_w)$, for the $m_w$ customers with a date in the window |
| Large log | expected $O(n + P)$ with $P$ files, and two passes over the data | the customers of one part, plus $P$ open files |

**Variants:**

- **Streaming:** `RepeatCustomerCounter` is the same rule as a class, and the batch function calls it. `record` returns `True` at the one moment when the customer becomes a repeat customer.
- **Fixed window:** Skip each record outside `[start, end)`, then apply the same rule. The filter uses the exact time, so a bound can cut a date in two.
- **Tumbling windows:** The block number is `(day - anchor) // days`. Each block has its own counter, because a customer must earn both dates inside the same block. In a stream with ordered data, a block can be published and deleted when the next block starts.
- **Sliding window:** Store the two latest different dates of each customer. The customer is a repeat customer exactly when the second latest date is still in the window. If that date is in, the latest one is in too. If it is out, at most one date is left. An older third date can never matter, because the window only moves forward and older dates leave first. Two date-indexed maps say which customers to drop when a date leaves.
- **Sliding window in exact seconds:** For a rule such as "the last 48 hours", store the latest entry time on each of the two latest dates. The test is then whether the second of these times is still inside the window.
- **SQL:** The same question is one grouped query. I did not run this PostgreSQL version.

```sql
SELECT COUNT(*) AS repeat_customers
FROM (
    SELECT customer_id
    FROM store_entry
    GROUP BY customer_id
    HAVING MIN((entry_time AT TIME ZONE 'America/New_York')::date)
        <> MAX((entry_time AT TIME ZONE 'America/New_York')::date)
) AS r;
```

It assumes that `entry_time` has the type `timestamptz`. A customer has two different dates exactly when the smallest and the largest date differ, so `COUNT(DISTINCT ...)` is not needed.

**Follow-ups:**

1. **How do you count inside a time window?** I first ask which window is meant. A fixed window is a filter in front of the same code and gives one number. Tumbling windows give a series, with a separate counter for each block. A sliding window gives a number at any moment, and it needs the two latest dates per customer and a rule for when a date leaves. I also ask how late a record can be, because a published number for a closed block may need a correction.
2. **What if the log does not fit in memory?** First I check whether the log or the customer map is too large. If only the log is too large, the base code already works, because it reads one record at a time and keeps $O(m)$ entries.
   - If the map is too large as well, I split the records into $P$ files by a stable hash of `customer_id`. All records of one customer land in the same file. I process one file at a time and add the counts.
   - A very active customer makes its file longer, but the file still needs only one map entry for that customer. A file with too many different customers can be split again with a different hash.
   - An external sort by customer and date also works. It then needs constant memory for the scan, and it costs $O(n \log n)$ comparisons. I choose it when the data must be sorted for another reason.
3. **What if "repeat" means at least $k$ dates?** Keep a small set of dates per customer, stop adding when it reaches $k$, and then replace it with the counted mark. The memory is at most $k - 1$ dates for each customer. For the sliding window, keep the $k$ latest dates and test the $k$-th one.
4. **How do you combine results from many machines?** Adding the counts is wrong when one customer appears on several machines. A customer with one date on each of two machines would be missed, and a customer with two dates on both would be counted twice. Each machine sends its map, grouped by customer hash. When two entries for one customer meet, the result is "counted" if either is counted or if their dates differ. Otherwise the shared date stays. This merge gives the same result in any order, and it also tolerates a map that is delivered twice.
5. **Is an approximate answer cheaper?** Yes. Pick customers by hash, for example the 1% whose hash falls in a fixed range. Count the repeat customers among them exactly, and multiply by 100. Sampling must be by customer. Sampling records would lose one of the two dates for many customers and make the answer too low. The estimate is weak when repeat customers are rare.

**Pitfalls:**

- Counting visits in place of dates marks a customer who came twice in one afternoon.
- Comparing the time difference with 24 hours is wrong in both directions. Two entries one second apart can be on two dates, and two entries 23 hours apart can share a date.
- Using `entry_time // 86400` gives UTC dates. For another zone, convert first. A fixed offset is also wrong in a zone with daylight saving time.
- Adding one for every new date counts a customer with three dates twice.
- Comparing with the previous date and not marking the customer counts the date sequence 1, 2, 1 twice.
- Comparing only the day of the month treats 1 January and 1 February as one date.
- Deleting a customer from the map after counting looks like a memory saving. The next two dates would then count that customer again.
- For the sliding window, the first-seen date is not enough. The customer may come back after that date has left the window.
- A sliding window over local dates can meet a date that is later than the date of the clock, because a zone change can turn the local date back for an hour. A late record from before the change must still move the end of the window, or its customer is never forgotten.
- Python's `hash()` of a string changes between processes, so it must not decide the partition across workers. The code uses `zlib.crc32`.

**How to say it in the interview:**

1. "I want to agree on the time zone first, because it decides what a date is. I will also assume that records can be out of order." Write both assumptions down.
2. "The direct way keeps a set of dates per customer. I only need to know whether there are one or more dates, so I can keep a single date."
3. Write the map loop. Say the rule aloud: "If the date is equal, I do nothing. If it is different, I count the customer once and mark them."
4. Trace four cases by hand: twice on one date, both sides of midnight, a late record, and a customer with three dates. The phone-screen editor may not run code, so this trace is the test.
5. State expected $O(n)$ time and $O(m)$ memory, and explain why every record must be read.
6. "For a window, tell me whether it is fixed, tumbling or sliding. For a huge log, I partition by customer hash, so each customer stays in one part and the counts add up." The time box is 30 minutes, so finish the base code in about 10.

**Check on the source:** The page shows no examples, so there was nothing to disagree with. Its method for the batch case and for very large logs is correct. It leaves the time zone and the window type open, and `question.md` states my choices.
