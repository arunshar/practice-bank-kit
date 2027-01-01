# u078 answer: Driver review leaderboard

**Short version:** Store each review once, keyed by its trip. In the same transaction, update a small count and star sum for that driver and day. An indexer adds up the last 90 days, computes a smoothed score, and writes it to one sorted set per city. Reads of the top K and of one driver's rank go to the sorted set. Each day, a job builds a new board next to the live one and swaps it in, because the window and the city average both move.

**Opening point:** The write volume is small, so this is not a heavy streaming problem. The hard parts are a fair formula, scores that move down as well as up, and a board that can be rebuilt.

## **Clarify:**

I would ask these questions first, and I would continue with the default if the interviewer has no preference.

| Question | Default |
|---|---|
| Who sees the board? | Drivers and city operations teams |
| Is it one board or one per city? | One per city, with a worldwide board as a follow-up |
| Does it cover all time or a recent window? | The last 90 days |
| How should a driver with three perfect reviews rank? | They are unranked until they have 50 reviews, and the score is smoothed |
| Do we need any driver's rank, or only the top K? | Both, plus the neighbors of one driver |
| How fresh must it be? | One minute at p99 |
| Can a review change? | Yes. The rider can edit it, and support can remove it |
| Does the rank affect pay or access? | No. If it did, I would add a review and appeal process first |

**Out of scope:** I leave out the review form, text analysis and driver matching.

## **Scale:**

All inputs are assumptions from the question file.

**Writes:**

- 30,000,000 trips x 0.25 = 7.5 million reviews per day.
- 7,500,000 / 86,400 = about 87 per second. A peak of five times the average is about 434 per second.
- I design for 1,000 per second.

**Reads:**

- 8,000,000 drivers x 2 views per day = 16 million per day, or about 185 per second.
- A peak of five times the average is about 926 per second. I design for 2,000.
- A page of 100 entries at 100 bytes is 10 KB, so 2,000 per second is 20 MB per second.

**Storage:**

- Reviews take 7.5 million x 300 bytes = 2.25 GB per day, or about 820 GB per year before replication.
- Daily driver rows cannot outnumber the reviews. Ninety days hold at most 675 million rows. At 40 bytes each, that is 27 GB, or about 1.7 GB on each of 16 shards.

**Ranking index:**

- One driver needs about 100 bytes in the sorted set and 60 bytes for a version entry. These are planning figures that I would measure.
- 8,000,000 x 160 bytes = 1.28 GB for one full set of boards. Up to three sets exist while the next board is built, because the previous board is still kept, so I plan for 3.84 GB.
- The largest city takes 200,000 x 160 bytes = 32 MB.

**Conclusion:** Exact counting is cheap. No sketch is needed, and one city always fits on one node.

## **API:**

```
PUT /v1/trips/{trip_id}/review            (rider)
    { "stars": 5, "text": "..." }
    200 { "trip_id": "t9", "revision": 1 }

GET /v1/leaderboards/drivers?city_id=12&limit=100&cursor=...
    200 {
      "city_id": 12, "window_days": 90, "board_id": "2026-08-10",
      "as_of": "2026-08-10T18:04:31Z", "stale": false,
      "entries": [ { "rank": 1, "driver_id": "...", "name": "...",
                     "score": 4.88, "reviews": 400 } ],
      "next_cursor": "..." }

GET /v1/leaderboards/drivers/me?neighbors=5     (driver)
    200 { "status": "ranked", "rank": 4312, "of": 151200, "score": 4.81, ... }
    200 { "status": "unranked", "reviews": 38, "needed": 12 }
```

- **PUT on the trip:** A trip has one review, so a retry with the same content changes nothing. The server checks that the caller was the rider and that the trip was completed.
- **Limit:** The service caps `limit` at 100.
- **Cursor:** It holds the board ID and the last sort key and driver ID. A rank offset would skip or repeat drivers when ranks move between two pages.
- **Identity:** `/me` takes the driver from the session, so a driver cannot ask for another driver's private rank.

## **Data model:**

| Store | Key | Value | Role |
|---|---|---|---|
| `review` | (driver_id, trip_id) | rider_id, stars, text, status, revision, trip_day | Source of truth |
| `driver_day` | (driver_id, trip_day) | review_count, star_sum | Exact daily totals |
| `driver_state` | driver_id | status, version | Version rises with every change that can affect the score |
| `outbox` | event_id | driver_id, version | Written in the same transaction |
| `home_city` | (board_day, driver_id) | city_id | Fixed for one board day |
| `city_prior` | (board_day, city_id) | average stars | Fixed for one board day |
| `board:{city}:{board_day}` | sorted set | sort key, driver_id | Derived index in Redis |
| `ver:{city}:{board_day}` | hash | driver_id to version | Rejects older writes |
| `live_board` | city_id | board_day | Pointer that readers follow |

The first four tables are sharded by driver_id on 16 shards of a relational database. One local transaction therefore covers a review, its daily total, the version and the event. The trip record already names the driver, so the service can find the shard from a trip ID.

**Hot keys:** One driver can finish only a few dozen trips in a day, so no driver becomes a hot key. A list of popular items has the opposite problem.

## **Architecture:**

```
 Rider app                                 Driver app / operations tool
    | PUT review                                   | GET top K, GET me
    v                                              v
 +----------------+                        +------------------+
 | Review service |                        | Leaderboard API  |--> top-100 cache (5 s)
 +----------------+                        +------------------+--> driver profile cache
    | one transaction                              |
    v                                              v
 +---------------------------+             +------------------------+
 | Driver shards (16)        |             | Redis, sharded by city |
 | review, driver_day,       |             | sorted set + versions  |
 | driver_state, outbox      |             +------------------------+
 +---------------------------+                ^               ^
    |            |        ^                   |               |
    | relay      |        | read 90 rows      |               |
    v            |        |                   |               |
 Event log ------|--> Indexer ----------------+               |
 (by driver_id)  |                                            |
                 +--> Daily board builder (new board, then swap)
```

**Write path:**

1. The review service checks the trip, the rider and the 30-day limit.
2. It writes the review and changes `driver_day` by the difference. It also raises the version and adds an outbox row, all in one transaction.
3. A relay publishes the event to the log. It can publish twice after a crash, but it cannot lose a committed change.
4. The indexer reads the driver's current version and up to 90 daily rows in one consistent read. It computes the score and updates the board.

**The event carries no score:** It only says that a driver changed. The indexer always reads the current totals, so repeated events do no harm, and several events for one driver can be handled as one.

**Read load of the indexer:** At 1,000 events per second and 90 rows each, it reads at most 90,000 small rows per second. The rows of one driver sit next to each other, and 16 shards share the work. I therefore keep no running 90-day total that could drift.

**Freshness budget:** I allow 5 seconds for the relay, 5 for the indexer, 5 for the cache, and leave 45 seconds of slack for a short backlog.

## **Deep dives:**

### 1. A fair score

A plain average puts a driver with three perfect reviews first. I use a smoothed average, which acts as if every driver started with some average reviews:

```
score = (C * m + star_sum) / (C + review_count)
m = city average, C = prior weight
```

With m = 4.70 and C = 50, the example gives these values.

| Driver | Reviews | Plain average | Smoothed score | Order |
|---|---|---|---|---|
| B | 400 | 4.90 | 2,195 / 450 = 4.8778 | 1 |
| D | 2,000 | 4.88 | 9,995 / 2,050 = 4.8756 | 2 |
| C | 60 | 4.95 | 532 / 110 = 4.8364 | 3 |
| A | 3 | 5.00 | 250 / 53 = 4.7170 | Unranked, because 3 is below 50 |

**Choosing C:** A good starting value is the variance of stars within one driver divided by the variance of true quality between drivers. If these were 0.5 and 0.01, C would be 50. Those two values are only an illustration, and I would estimate them from real reviews.

**Alternatives:**

| Formula | Strength | Weakness |
|---|---|---|
| Plain average with a minimum count | It is easy to explain | A driver jumps in the ranking on reaching the minimum |
| Smoothed average | It treats small samples gently, and it needs only a count and a sum | Drivers ask why the score differs from their average |
| Lower confidence bound | It rewards evidence directly | It punishes new drivers more, and an average of stars also needs a sum of squares |

I would check a formula offline. I would rank drivers on one 90-day period and measure how well each formula predicts their average stars in the next period.

### 2. The sorted set and its ties

A Redis sorted set updates a member in O(log n) and finds a rank in O(log n). It returns K entries in O(log n + K).

The set must order by score, then by more reviews, then by lower driver ID. I pack the first two into one number:

```
key = -(round(score * 1,000,000) * 1,000,000 + min(review_count, 999,999))
```

- The largest size is about 5 x 10^12. Redis stores scores as doubles, which hold whole numbers exactly up to about 9 x 10^15.
- The key is negative, so an ascending read gives the best driver first.
- Redis orders equal keys by member text. Driver IDs padded to a fixed length therefore give the lower ID first.

**Why not a heap of K drivers:** Scores can fall. When a leader gets a bad review, driver K + 1 may move up, and a heap of size K has already forgotten that driver. The own-rank feature also needs every ranked driver.

**Why ranks are not stored:** One review can shift thousands of ranks. The sorted set computes a rank when somebody asks.

### 3. Counting once, edits and removals

`review` has one row per trip, so a retry meets the existing row. The service locks that row and compares old and new values.

| Change | Effect on `driver_day` for the trip's day |
|---|---|
| New review with 5 stars | Count +1, sum +5 |
| Same request again | No change |
| Edit from 5 to 2 stars | Count +0, sum -3 |
| Removal of a 2-star review | Count -1, sum -2 |

The trip day never changes, so an edit always corrects the right day.

**Old writes:** Two indexer workers can overlap after a restart. A short Redis script makes the check and the write one atomic step:

```
apply(city, board_day, driver, version, key, eligible):
    if version <= stored version: stop
    store version
    if eligible: add or move the driver in the sorted set
    else: remove the driver from the sorted set
```

The version stays stored when a driver is removed, so a late write cannot bring the driver back. Both Redis keys share a hash tag for the city, because a script can touch keys on one shard only.

### 4. The window moves every day

A driver's score can change with no new review, because day 91 leaves the window. The city average also changes, and that changes every score in the city. Updating one driver at a time would mix old and new rules in one board.

I fix the window and the city average for one UTC day and call the result a board day. The daily job works like this:

1. At 23:00 UTC, it computes tomorrow's home cities and city averages.
2. It announces the new board, and waits until every indexer confirms that it now writes to both boards.
3. The builder scans all drivers and writes them to the new board through the same version check.
4. It compares driver counts and a sample of scores with the database.
5. After midnight, it changes the `live_board` pointer of each city. The old board stays for one day, so a bad build can be reversed. Its keys then expire.

Step 2 must come before step 3. Otherwise, a review that arrives just after the builder has read a driver would be missing from the new board.

**Cost:** The scan reads at most 675 million rows in one hour. That is 187,500 rows per second, or about 11,700 on each shard. I would run it on read replicas. A replica must have caught up with the primary to a point after step 2 before its scan starts. If the job is late, readers keep yesterday's board and see its date.

**Alternative:** The last 500 reviews need no daily expiry, because an old review leaves only when a new one arrives. That choice needs the ordered reviews of each driver, and it can show very old behavior for a driver who works rarely.

### 5. Serving reads

- **Top K:** The first page of each city is cached for 5 seconds, because many drivers ask for the same page.
- **Own rank:** The API asks for the driver's rank and then reads five entries on each side. These answers differ for each driver, so I do not cache them.
- **Suspended drivers:** Suspension raises the version and removes the driver through the normal path. The API also filters a small list of blocked IDs. It reads a few extra entries, so the page stays full.
- **Redis is down:** The API serves its last top page and marks it stale. The own-rank card shows that the rank is not available for the moment.

### 6. Trust, abuse and privacy

**Fake reviews:** Only a rider on a completed and paid trip can review. I would also limit how often one rider and driver pair counts, for example once per 30 days. A fraud job looks for groups of accounts that mostly review each other. It can mark reviews as excluded, and that uses the same correction path as a removal.

**Who left the bad review:** Suppose driver B in the example gets one 1-star review. The score moves from 4.8778 to 2,196 / 451 = 4.8692, and the display moves from 4.88 to 4.87. If this happens a minute after a trip, the driver can guess which rider it was. That could lead to retaliation.

I would raise this with the interviewer, because it conflicts with the one-minute target. My proposal is to release reviews to the driver's view in groups, for example after five new reviews or after 24 hours. The operations tool keeps the one-minute view. The drivers' view then needs its own copy of the board, built only from released reviews, while the operations board stays as it is. That copy needs separate daily totals of released reviews for each driver, and it roughly doubles the ranking index.

**Bias in the reviews:** Stars can reflect traffic, price or prejudice. I would not connect this rank to pay or removal without separate checks and an appeal process.

## **Trade-offs:**

| Decision | Chosen | Alternative | Reason |
|---|---|---|---|
| Counting | Daily totals in the review transaction | A stream job that counts events | At 1,000 writes per second, a transaction is simple and exact. |
| Index | Redis sorted set | A database index on (city, score) | A database index is good for the top K, but finding a deep rank means counting many rows. |
| Index update | Asynchronous through an outbox | Write both stores in the request | A Redis failure must not block a review. |
| Index sharding | By city | By driver ID | One city's order stays on one node. A hash split would need every shard for each rank. |
| Window change | Build a new board and swap | Update the live board in place | Readers never see two rules mixed in one list. |
| Event content | "This driver changed" | A change in stars | Repeats and reordering do no harm. The cost is one extra database read. |

**A smaller first version:** One relational database could keep a score column for each driver and update it when a review changes. A job then sorts each city every minute, and one sort of 200,000 rows is quick. A nightly job recomputes every score for the new window. This should come close to the main targets, but one minute between sorts leaves no slack in the freshness goal. I would say this aloud, and then use the sorted set for live ranks and room to grow.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| The client repeats a request | None | The trip row already exists, so nothing changes. |
| The relay or indexer stops | The board gets old | The log keeps events. Workers continue from the last saved offset. |
| Redis fails over and loses recent writes | A few drivers have old scores | Replay the last 15 minutes of events. The indexer reads current totals, so replay is safe. |
| Redis loses all data | No board for some cities | Rebuild from `driver_day`, as shown below. |
| The daily build fails its checks | Yesterday's board remains | Alert the team, fix the cause and run it again. |
| One driver shard is down | Reviews for those drivers fail | Fail over to a synchronous replica, and let the app retry. |

**Backlog after a stop:** If the indexer stops for 10 minutes at the peak, 434 x 600 = about 260,000 events wait. If it can handle 5,000 per second, it gains 4,566 per second and catches up in about 57 seconds.

**Rebuild time:** The largest city has at most 200,000 x 90 = 18 million daily rows. At an assumed 500,000 rows per second, the scan takes 36 seconds.

**Signals to watch:**

- Time from review commit to board update, with an alert when p99 passes 60 seconds
- Age of the oldest outbox row, and the lag of the event log
- Read latency and error rate for the top K and own-rank calls
- Number of ranked drivers per city, compared with yesterday
- Mismatches from a job that recomputes a random sample of drivers from `review`
- Review rate and average stars per city, because a sudden jump can mean abuse or a bug

## **Follow-ups:**

1. **Few reviews:** The smoothed score pulls the driver toward the city average, and the 50-review minimum keeps them off the board. The app shows the number still needed.
2. **Edit or removal:** The service applies the difference to the day of the trip and raises the version. The indexer then recomputes the score.
3. **Rank far from the top:** The sorted set holds every ranked driver, so rank 4,312 costs about the same as rank 1. If a board ever needed many shards, I would store counts per score range and return an approximate rank or a percentile.
4. **Worldwide board:** Every driver has one home city. A driver in the worldwide top K has fewer than K drivers ahead anywhere, so the same is true in the home city. Merging the top K of all cities is therefore exact.
   - An exact worldwide rank needs a count of better drivers in every city. I would compute it every few minutes, or keep one more sorted set. Eight million members take about 800 MB.
   - Rating habits differ between cities, and each city has its own average in the formula. A percentile within the city may be a fairer comparison.
5. **Loss of the ranking store:** The board is derived data. The builder recreates it from `driver_day` while the indexer writes new changes to it through the version check.
6. **Fake reviews:** Completed trips, a limit per pair and a fraud job reduce them. Exclusions use the normal correction path.
7. **Guessing the rider:** Group the release of reviews to the driver's view, and never show single reviews with a time or trip.
8. **One in-memory class:** Keep a map from driver to count and sum, and an ordered set of (key, driver). An update removes the old entry and inserts the new one in O(log n). The top K walk costs O(K). If a rank is needed, a skip list with span counts or a tree with subtree sizes gives it in O(log n).
9. **Last 500 reviews:** Keep the review order for each driver, and subtract the oldest when a new one arrives. An edit must first check whether the review is still among the 500.
10. **Weekly and all-time boards:** The weekly board reads the same daily rows. The all-time board needs one stored total for each driver. Each extra board adds up to 1.28 GB for one set, or 3.84 GB while three sets exist.

## **What a strong answer shows at each level:**

The report has no level tag, so this table is my own coaching guide.

| Level | What the interviewer should hear |
|---|---|
| L4 (SDE II) | You ask about scope, window and freshness. You draw a review store, an update path and a sorted set per city. You notice that a plain average is unfair, and you make retries safe. |
| L5 (Senior) | You do the arithmetic and conclude that exact counting is cheap. You handle edits and expiry, explain why a heap of size K fails, and separate the source of truth from the index. You give a rebuild plan with times. |
| L6 (Staff) | You see that the window and the city average change every score each day, and you swap boards safely. You raise rider privacy, abuse and the use of the rank in decisions. You also offer a smaller first version. |

**Common mistakes:**

- The candidate jumps to Kafka, Flink and a sketch before computing the write rate.
- The candidate stores a running average and cannot apply an edit.
- The candidate stores a rank on each driver row.
- The candidate forgets that scores change when old reviews expire.

**Link to the heatmap (u072):** Both designs add events into small time buckets under a key. The heatmap key is a map cell, and here the key is a driver. The new part is the global order inside a city.

**Plan for a 60 minute round:** Use 8 minutes for questions, 5 for arithmetic, 5 for the API and tables, and 10 for the diagram. Use 22 for the formula, corrections and the daily swap, and keep 10 for new requirements.
