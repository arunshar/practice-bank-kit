# u140 answer: Daily puzzle with one submission, a score and a leaderboard

**Short version:** Keep one row for each user and puzzle in a relational database, and let that row allow only one submission. Score the answer inside the submission service, because the check takes very little work. Write the score to one Redis sorted set for each locale and day, and read the rank from it. A nightly job adds up the closed days for the all-time board.

**Opening point:** The source warns against too much design, and says that talks were cut short when a design had more than four services. I draw three services, one database, one Redis and one nightly job. I add a part only when a number asks for it.

**Plan for 60 minutes:** I would use 6 minutes for questions, 5 for arithmetic, 7 for the API and tables, and 12 for the diagram. I would use 20 for the single submission, the scoring place and the freshness choice, and keep 10 for new requirements.

## **Clarify:**

| Question | Default |
|---|---|
| What decides the score? | The correct share of the answer, plus a speed bonus |
| Whose midnight opens the puzzle? | Midnight in the reference time zone of the locale |
| How are ties ranked? | Equal scores share a rank |
| How fresh must the board be? | 5 seconds for the day, and one day for all time |
| Does a user see the right answer? | Only after the puzzle closes |
| Do we need more than one region now? | No. I start with one region and explain the next step. |

**Out of scope:** I leave out the puzzle editor, friends, payments and notifications.

## **Scale:**

The source gives 10 million users and 1 million daily users. The other inputs are assumptions from the question file.

**Submissions:**

- 1,000,000 / 86,400 = about 12 per second on average.
- The largest locale has 300,000 players. In the first 10 minutes, 30% of them submit, which is 90,000 / 600 = 150 per second.
- Five times that is 750 per second, so I design for 1,000.

**Puzzle openings:** If half of those players open the puzzle in the first minute, that is 150,000 / 60 = 2,500 per second. At 20 KB each, this is 50 MB per second.

**Leaderboard reads:**

- 1,000,000 x 10 views / 86,400 = about 116 per second on average.
- In the burst, 300,000 players x 3 views in 10 minutes gives 1,500 per second. I design for 5,000.

**Storage:**

- 1,000,000 rows x 300 bytes = 300 MB per day, or about 110 GB per year.
- A sorted set entry takes about 100 bytes, which I would measure. The largest daily board needs 30 MB. All boards of 8 days need 800 MB.

**Conclusion:** One database primary and one Redis primary should carry this, each with a standby. The burst is short, and the hard parts are the single submission and the meaning of "today".

## **API:**

```
GET  /v1/puzzles/today
     200 { "puzzle_id": "p-77", "date": "2026-04-30", "opened_at": "...",
           "closes_at": "...", "content": {...}, "status": "open" }

POST /v1/puzzles/{puzzle_id}/submission      { "answer": ... }
     200 { "score": 970, "rank": 3, "players": 5, "already_submitted": false }
     409 the user never opened this puzzle
     410 the puzzle is closed, and this user has no stored score

GET  /v1/leaderboards/{locale}/daily?date=2026-04-30&limit=100
     200 { "as_of": "...", "entries": [ { "rank": 1, "name": "Ana", "score": 980 } ] }

GET  /v1/leaderboards/{locale}/all-time?limit=100
     200 { "through_date": "2026-04-29", "entries": [...] }

GET  /v1/leaderboards/{locale}/{board}/me
     200 { "rank": 3, "score": 970, "players": 5 }
```

- **User identity:** It comes from the session and never from the body.
- **Repeated submission:** The server returns the first score with `already_submitted: true`. The second answer is ignored, even if it is different.
- **No answer key:** The puzzle response never contains the key.

## **Data model:**

| Table or key | Primary key | Fields |
|---|---|---|
| `schedule` | (locale, puzzle_date) | puzzle_id, opens_at, closes_at |
| `puzzle` | puzzle_id | content, answer_key, key_version |
| `attempt` | (user_id, puzzle_id) | locale, puzzle_date, opened_at, submitted_at, answer, score, key_version |
| `board_total` | (locale, version, user_id) | total, rank, through_date |
| `lb:{locale}:{date}` | Redis sorted set | user_id, with the score as the sort value |

- **One puzzle for each day:** The primary key of `schedule` blocks a second puzzle for the same locale and day.
- **One submission:** The primary key of `attempt` allows one row for each user and puzzle. The source suggests a hash of the two IDs as the key. A key with two columns does the same job with no chance of a collision.
- **Stored answers:** I keep the raw answer, so I can score it again later.
- **Access:** Only the submission service has permission to read the `answer_key` column.

## **Architecture:**

```
                 Client
                   |
                   v
              +---------+
              | Gateway |  login, rate limit
              +---------+
        open |        | submit              | boards
             v        v                     v
     +----------------+ +---------------+ +--------------------+
     | Puzzle service | | Submission    | | Leaderboard        |
     | schedule,      | | service       | | service            |
     | today's puzzle | | scores answer | | top page cache 5 s |
     +----------------+ +---------------+ +--------------------+
             |            |     1 save  \  2 add     |        |
             v            v              \ read rank v        |
     +-----------------------------+      \  +----------------+
     | Relational database         |       ->| Redis          |
     | schedule, puzzle, attempt,  |         | one set for    |
     | board_total                 |         | locale and day |
     +-----------------------------+         +----------------+
             |            ^                          ^
             | closed day | totals and ranks         | repeat recent scores
             v            |                          |
     +-----------------------------+                 |
     | Columnar store + nightly job|      small repair job, every minute
     +-----------------------------+
```

**Submit path:**

1. The service reads the `attempt` row. If the row already has a score, it returns that score, even after the closing time.
2. Otherwise it checks that the current time is before `closes_at`. It then scores the answer against the key, which sits in memory.
3. It saves the answer and the score in one conditional update.
4. After the commit, it adds the score to Redis and reads the rank.
5. It returns the score and the rank.

**If step 4 fails:** The submission is still safe. The response has the score and says that the rank will follow.

**No job at midnight:** A puzzle becomes visible when the clock passes `opens_at`. No publishing job has to run at that moment, so none can be late. Each server loads the next puzzle into memory an hour before, with some random delay.

## **Deep dives:**

### 1. One submission for each user

Opening the puzzle creates the row, and a repeat of the call changes nothing:

```sql
INSERT INTO attempt (user_id, puzzle_id, locale, puzzle_date, opened_at)
VALUES (:user, :puzzle, :locale, :date, now())
ON CONFLICT (user_id, puzzle_id) DO NOTHING;
```

Submitting fills the row only if it is still empty:

```sql
UPDATE attempt
SET submitted_at = now(), answer = :answer, score = :score, key_version = :kv
WHERE user_id = :user AND puzzle_id = :puzzle AND submitted_at IS NULL;
```

| Rows changed | Meaning | Response |
|---|---|---|
| 1 | This is the first submission | The new score |
| 0, and the row has a score | It is a retry or a second answer | The stored score |
| 0, and no row exists | The user never opened the puzzle | 409 |

Two requests at the same moment lock the same row. One of them wins, and the other one sees that `submitted_at` is set. A check in the application before the write would not be enough, because both requests could pass it.

### 2. Where to score

| Place | Strength | Weakness |
|---|---|---|
| Client | It needs no server work | The app must hold the answer key, and a changed app can send any score. |
| Function on demand | It adds capacity without servers to manage | A cold start can add delay just when the midnight burst begins. |
| Submission service | It keeps the key private and adds no network call | The team must size the servers for the burst. |

I choose the submission service. Comparing a short answer takes microseconds. I would choose isolated functions if the product later ran user code, because that work is heavy and unsafe.

The client can still give a quick hint about the format, such as an empty cell. The server makes the official decision.

### 3. The daily board

These are the Redis commands for one locale and day:

```
ZADD      lb:en-US:2026-04-30 970 ben          add a score
ZREVRANGE lb:en-US:2026-04-30 0 99 WITHSCORES  top 100
ZCOUNT    lb:en-US:2026-04-30 (970 +inf        players above 970
ZCARD     lb:en-US:2026-04-30                  number of players
```

- **Cost:** `ZADD` and `ZCOUNT` take $O(\log n)$ for $n$ players. The top 100 takes $O(\log n + 100)$.
- **Shared ranks:** The rank is `ZCOUNT` + 1. In the example, Ben has two players above him, so his rank is 3.
- **Why not `ZREVRANK` for the rank:** It gives each member its own place. Ana and Chi have equal scores, so one of them would be second only because of the order of the user IDs. It is fine if the product accepts that.
- **Repeats are safe:** `ZADD` stores the full score, so a second call with the same score changes nothing.
- **Age:** Keys expire after 8 days, and older boards are read from the database.

**Repair job:** A server can crash between the commit and the `ZADD`. Every minute, a small job reads the submissions of the last 5 minutes through an index on `submitted_at`, and it adds them again. At 750 per second that is 225,000 rows for each run, or 3,750 per second. It can also rebuild a whole board.

### 4. Freshness against cost

This is the main trade-off in the report. I give each view its own target:

| View | Age of the data | How it is served | Cost |
|---|---|---|---|
| My rank after submitting | Current | One `ZCOUNT` | One call for each submission |
| My rank on the board page | Current | One `ZCOUNT` | One call for each view |
| Top 100 of the day | Up to 5 seconds | Memory of each leaderboard server | With 10 servers, 2 Redis reads per second for each busy board |
| All time | Through the last closed day | A table that the nightly job fills | One batch run for each locale and day |

If the interviewer wants the top 100 to be live, I lower the cache time to 1 second. Redis then sees 10 reads per second for each board, which is still small. If the interviewer wants a live all-time board, the cost is higher, as the next section shows.

### 5. The all-time board

**The nightly job for one locale:**

1. Ten minutes after the puzzle closes, it copies the submissions of that day to the columnar store. It replaces the whole day, so a second run does no harm.
2. It adds up all days for each user and computes the ranks.
3. It writes them to `board_total` under a new version.
4. It compares the number of players and the sum of points with the database.
5. It switches readers to the new version and keeps the old one for a day.

**Size:** One year has 365 million rows worldwide. A columnar store reads only the user and score columns, so this is a small job. If the largest locale has 3 million past players, step 3 writes 3 million rows. At 10,000 rows per second that takes 5 minutes.

**Why users do not query the columnar store:** It is built for large scans. Thousands of small reads per second for single users fit the relational table better.

**Why not one live sorted set:** The source warns that a global set becomes a hot key. I agree with the choice, and I would explain it with care:

- 10 million members x 100 bytes is about 1 GB, so memory is not the problem.
- Each submission would also add to a running total. `ZINCRBY` is not safe to repeat, so a retry could count a score twice.
- A corrected puzzle would need a second change to every total.
- Few users need to see their all-time rank move within seconds.

**A detail in the source:** It suggests a nightly snapshot and also a view that refreshes every few minutes. With nightly data, the view changes only once a day. To get minutes, I would load new submissions every few minutes too. I ask which of the two the product needs.

### 6. The meaning of "today"

The `schedule` table stores `opens_at` and `closes_at` as exact UTC times. They are computed from the time zone rules of the locale when the puzzle is planned. A day with a clock change can have 23 or 25 hours, and the stored times handle that.

**Midnight on each user's own clock:** This variant feels natural to travelers, but it has two costs. Across the world, one date starts over a span of 26 hours, so a board for that date stays open for 50 hours. Early players can also share the answer with later ones. I would use it only if each time zone had its own board.

**Planning ahead:** Editors fill the schedule at least 14 days ahead. An alert fires when a locale has no puzzle for one of the next 3 days. Each locale also has a few spare puzzles.

## **Trade-offs:**

| Decision | Chosen | Alternative | Reason |
|---|---|---|---|
| Number of services | Three | Separate puzzle, submission, score and leaderboard services | Scoring is a small function, so a network call would only add delay. |
| Source of truth | Relational database | Redis | A board can be rebuilt, but a lost submission cannot. |
| Write to Redis | In the request, with a repair job | Through a message queue | The response must contain the rank. A queue would add a part and a delay. |
| All-time board | Nightly job | Live sorted set | It is cheap, safe to repeat and easy to correct. |
| Source of the nightly job | The database | A copy of the daily sorted set, as the source suggests | The database holds the official scores and the raw answers. |
| Regions | One, with three zones | Two active regions | The load is small, and one place makes the single submission simple. |

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| The client repeats a submission | None | The row is already filled, and the stored score is returned. |
| Redis is down | Ranks are missing | Submissions continue. The app shows the score and the last cached top page. |
| Redis loses a board | The board is empty | Rebuild it from `attempt`. For 300,000 players at 50,000 per second, this takes 6 seconds. |
| The database primary fails | Openings and submissions stop for a short time | A synchronous standby takes over. The app keeps the answer and sends it again. |
| A locale has no puzzle | Users see an empty page | The alert fires days earlier, and a spare puzzle is used. |
| The nightly job fails | The all-time board is one day older | Readers keep the old version, which shows its date. |

**A late retry:** A user who submitted in the last second may repeat the request after the closing time. The stored score is returned, because the service looks for it first. A failure that stopped the first save is different, because nothing is stored then. I would let an operator move `closes_at` for that locale.

**Signals to watch:**

- Submissions and openings per second by locale, compared with the same minute a week before
- Response time and error rate of the submit call, with a target of 300 ms at p99
- The share of responses without a rank
- The number of players in `attempt` against `ZCARD` for the same board
- The date of the newest all-time board for each locale
- The days of planned puzzles that are left for each locale

## **Follow-ups:**

1. **Freshness and cost:** I use the table in section 4. The user's own rank is current, the top page is up to 5 seconds old, and the all-time board ends at the last closed day. A view costs less to serve when it may be older.
2. **No live all-time set:** The reasons are repeated updates, corrections and little benefit to users. Section 5 gives the details.
3. **Two different answers at once:** The database lets one update through. The other request gets the stored score of the first one.
4. **A wrong answer key:** I publish a new `key_version` and score all stored answers again. I build a new sorted set under another name and then switch the board to it. The next nightly run corrects the totals, because it reads the day again. For an older day, the job replaces that day in the columnar store.
5. **Lost leaderboard data:** Users see the last cached page with its time. The repair job reads the database and fills the set again.
6. **Two active regions:** Each user has one home region, and only that region accepts the submission. Otherwise both regions could accept one before they hear from each other. Each locale also has one home region for its board. Scores from the other region reach it through events, so those ranks can be a few seconds late.
7. **Cheating:** The key stays on the server, the server measures the time, and each account has one try. Linked accounts and answers that are faster than a person can read go to a check before they appear on the public board. A second account can still be used to see the puzzle first, so I would not attach prizes of value to the board.
8. **Ten times the traffic:** The openings reach 25,000 per second first. I would move the puzzle content to a CDN under a random address that the API gives out after the opening time. Then I would split `attempt` by user ID. Each daily board still fits on one Redis node, and different locales can live on different nodes.

**Answers to the variants:**

- **Last seven days:** The nightly job adds the last seven closed days in the same way. Redis can also add seven daily sets with `ZUNIONSTORE`. For the largest locale that is up to 2.1 million entries, and other commands on that server would wait, so I prefer the job.
- **Best of several submissions:** I store each try with its number, and the board keeps the highest score. `ZADD` with the `GT` option writes only a higher score. The speed bonus needs a new rule, because a second try starts with more knowledge.

## **What a strong answer shows at each level:**

The one report describes a mid-level loop. The table is my own coaching guide.

| Level | What the interviewer should hear |
|---|---|
| L4 (SDE II) | You score on the server, block a second submission in the database and use a sorted set for each locale and day. You keep the diagram small. |
| L5 (Senior) | You also give each view its own freshness target with its cost, define "today" and ties, and explain how the board is rebuilt. |
| L6 (Staff) | You question the need for more regions and services, plan for a wrong answer key, and say what you would build only after the product grows. |

**Common mistakes:**

- The candidate draws a queue, a stream processor and six services for 12 submissions per second.
- The candidate checks for a duplicate in code and then inserts, which leaves a gap between the two steps.
- The candidate sends the answer key to the app.
- The candidate uses Redis as the only copy of the scores.
- The candidate forgets that midnight differs between locales.

**Link to u078:** The driver leaderboard has scores that go up and down, and a window that moves. Here a score is final unless the key was wrong, so the board is simpler.
