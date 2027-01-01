# h025: Find super hosts from listing reviews, solution

**Clarifying questions:**

1. What are the fields of one row? I need a host, a listing, a rating and a date.
2. Can a listing have no reviews, and is there a separate list of listings? This changes both the count of three and the 90% share.
3. Is the average taken over reviews or over listing averages? Does it cover all time or only the last 30 days?
4. What is the threshold, and does an average equal to it pass?
5. Is a review that is exactly 30 days old recent, and does exactly 90% pass?
6. What is "today"? I take it as a parameter, so that tests and reruns give the same answer.
7. Can the data hold repeated rows, future dates or a listing that moved to another host?

**Brute force:** Collect the hosts. For each host, scan all reviews to find the listings and the average. Then scan all reviews again for each listing to look for a recent one. With $n$ reviews, $H$ hosts and $L$ listings, this costs $O((H + L)\,n)$ time. The random tests use this version as the reference answer.

**Optimal approach:** Read the reviews once and keep three small values per listing: the rating sum, the review count and the latest review date. Group the listings under their host in a dictionary of dictionaries. Then visit each host once and apply the rules.

The key insight is that the 90% rule is about listings, while the average is about reviews. The grain of the table must therefore be the listing. The latest date is enough for the recency rule, because a listing has a review in the window exactly when its latest review is in the window. The sums and counts of the listings add up to the host's average. No review has to be stored.

The steps for each host are:

1. Count the listings, and stop if there are fewer than three.
2. Count the listings whose latest review is at most 30 days old. Check $100 \cdot \text{recent} \ge 90 \cdot \text{total}$ in whole numbers.
3. Check that the rating sum is greater than the threshold times the review count, with an exact fraction.

Here is example 1 after the single pass, with a threshold of 4.5:

| Host | Listings | Recent | Sum / count | Result |
|---|---|---|---|---|
| ana | 3 | 3 | 19 / 4 = 4.75 | passes |
| bo | 2 | 2 | 10 / 2 = 5 | fails rule 1 |
| cy | 3 | 2 | 15 / 3 = 5 | fails rule 3, because 200 < 270 |
| di | 3 | 3 | 18 / 4 = 4.5 | fails rule 2, because it is equal |

**Why it is optimal:** Take one host whose $n \ge 3$ reviews are all recent 5-star reviews on three listings, and set the threshold to $5 - 1/n$. The average is 5, so the host qualifies. If any single rating becomes 1, the average is $5 - 4/n$, and the host fails. A correct algorithm must therefore read every rating, which takes $\Omega(n)$ time. The single pass reaches that bound.

**Complexity:** The pass costs $O(n)$ expected time, because each review does a constant number of dictionary operations. Checking the hosts costs $O(L)$, and $L \le n$ in the base question. Sorting $K$ answers costs $O(K \log K)$, and it is needed only for a stable output order. The space is $O(H + L)$ and does not grow with the number of reviews per listing.

**Variants:**

1. **Listings without reviews:** `listing_hosts` creates an empty entry for every listing before the pass. These entries raise the total but never the recent count. The time becomes $O(n + L)$, because $L$ can now be larger than $n$. Ask about this first, because the base version can approve a host whose unreviewed listings would break the 90% rule.
2. **Average over listings:** The same totals give each listing's average. The code adds these as exact fractions and compares the sum with the threshold times the number of reviewed listings. Exact fractions have a price. For a host with many listings and many different review counts, the common denominator can grow long, so each addition can cost more than constant time. The base question adds only whole numbers and does not have this problem. One busy listing no longer dominates. The weakness is that a listing with one review weighs as much as a listing with a thousand.
3. **Reviews that keep arriving:** `SuperHostTracker` keeps the same totals between calls. `record` costs $O(1)$ expected time, and `super_hosts` costs $O(L)$ plus the sort. A host can lose the label without any new review, because time alone makes a listing stale. That is why `super_hosts` checks the dates on each call. It refuses an `as_of` before the newest review, because the latest date alone cannot describe the past.
4. **SQL:** `super_hosts_sql` groups twice. The inner step makes one row per listing, and the outer step makes one row per host with a `HAVING` clause for the three rules. The tests run it in SQLite. I did not run a PostgreSQL version, and these parts differ there:
   - The start of the window is `CAST(:as_of AS date) - CAST(:window_days AS integer)`, and `review_date` should be a real `date` column.
   - `COUNT(*) FILTER (WHERE last_review >= ...)` can replace the `CASE` expression.
   - The expression `1.0 * SUM(rating_sum) / SUM(review_count)` has the type `numeric` in PostgreSQL. Pass the threshold as `numeric` too, because a float parameter would turn the comparison into a float one.
   - The order of text ids depends on the collation. Add `COLLATE "C"` to match the Python order.
   - To include listings without reviews, start from a `listings` table and use a `LEFT JOIN`. Put the date filter in the `ON` clause, because a filter in `WHERE` would remove those listings again. Also change `COUNT(*) AS review_count` in the inner step to `COUNT(rating) AS review_count`, because `COUNT(*)` would count a listing without reviews as one review and lower the average.

**Follow-ups:**

1. **Stale listings allowed:** The rule asks for $\text{stale} \le L/10$, so the limit is $\lfloor L/10 \rfloor$. A host with 3 to 9 listings may have none, and a host with 10 to 19 may have one. This is a good fact to say aloud, because it shows that small hosts face a stricter rule. Product may want to know that.
2. **Large data:** The three values per listing can be merged. Sums and counts add, and dates take the maximum. Each machine can therefore build partial totals for its own reviews and send only those. The partial rows are then grouped by listing, and after that by host. Averages cannot be merged without their counts, so I send sums and counts. The host step sees one row per listing, so a listing with very many reviews causes little skew.
3. **Daily pipeline:** I keep a table with one row per listing, and I merge each day's new reviews into it. A second step writes one row per host and day with the three measured values and the result. The job takes the run date as a parameter and overwrites only that day's partition, so a rerun is safe. I check that ratings lie in 1 to 5, that each listing has one host, and that the number of super hosts did not jump.
4. **Late, edited, deleted or repeated reviews:** Repeats are dropped by `review_id`, which the input should have. A late review is easy, because sums, counts and maxima do not depend on order. An edit changes the sum by the difference. A deletion can remove the latest date, and the maximum cannot be undone. In that case I recompute the listing from its raw reviews. The raw reviews stay the source of truth.
5. **Average over the last year:** All-time totals no longer work, because old reviews must leave the average. For one report, I add a date test before the sum and keep the listing in the count. For daily reports, I store a sum and a count per listing and day, and then add the days in the window. I would ask whether a listing whose reviews are all older than a year still counts as a listing.
6. **Explaining a lost label:** I store the listing count, the recent count, the average and the rule version with each decision. The answer can then name the rule that failed, for example "2 of 3 listings had a review in the last 30 days, and 3 are needed". I would also list the stale listings.

**Pitfalls:**

- `total * 4.6` is not safe in floats. The value of `4.6 * 25` is 114.99999999999999 in Python, so 25 reviews with a sum of 115 look better than 4.6 although they are equal. Compare exact fractions, or divide first in a quick interview version.
- `Fraction(4.6)` keeps the binary error of the float. `Fraction(str(4.6))` gives 23/5.
- The 30-day window belongs to the recency rule only. If you drop old reviews first, you change the average, and stale listings disappear from the total. The share then becomes 100% for every host.
- Counting recent reviews in place of recent listings lets one busy listing hide the stale ones.
- Averaging the listing averages by accident gives a different answer from averaging the reviews.
- Overwriting the latest date without a maximum fails when reviews arrive out of order.
- Rounding 90% of the total down would let a host with 3 listings pass with 2 recent ones.
- `datetime` is a subclass of `date` in Python, but comparing the two raises `TypeError`. Check the type at the border.
- Calling `date.today()` inside the function makes the tests fail on a later day.

**How to say it in the interview:**

1. "Let me fix the contract first. Each row has a host, a listing, a rating and a date, and I will take today's date as a parameter."
2. "I will assume the average is over all reviews and strictly above the threshold. Exactly 30 days and exactly 90% both pass. Is that what you want?"
3. "Listings without reviews are invisible in this input. If you have a listings table, I would add it, because it changes the 90% share."
4. "I only need the sum, the count and the latest date for each listing. One pass builds them, and a second small pass applies the three rules to each host."
5. "I compare whole numbers, so I avoid float errors at the edges. The time is linear in the reviews, and the space is linear in the listings."
6. "I will test exactly three listings, a review that is 30 and 31 days old, 9 of 10 recent listings, and an average equal to the threshold. After that I can show the same logic in SQL with two GROUP BY steps."
