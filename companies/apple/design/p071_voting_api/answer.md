# p071: Online voting system API, design answer

**Short version:** A unique key on `(poll_id, user_id)` guarantees one vote per user. The vote row and its counter change in one transaction. Result reads come from a cached snapshot of the counters, and the final count is computed after the poll stops accepting votes.

**Suggested timing for 30 minutes:** Spend 3 minutes on questions, 8 on the API, 5 on the data model, 8 on the vote transaction, and 6 on reads and scale.

**Clarify:**

Ask these questions first, and state the default if the interviewer leaves the choice to you.

| Question | Default |
|---|---|
| Does a voter pick one option or several? | One option |
| Can a voter change the vote? | No |
| Who sees results while the poll is open? | Only the creator, unless the poll is set to live results |
| Can a poll close by itself? | Yes, at `closes_at` |
| How old can live counts be? | About 3 seconds |
| Must the final count be exact? | Yes |
| How large is the largest poll? | 3 million votes in 5 minutes |

The priorities follow from these answers. An accepted vote must never be lost or counted twice. Result reads may be slightly old, as long as the response says so.

**Scale:**

All inputs here are assumptions. State them aloud and adjust them with the interviewer.

- **Average votes:** 20,000,000 votes per day / 86,400 seconds is about 231 votes per second.
- **Largest poll:** 3,000,000 votes / 300 seconds = 10,000 votes per second on one poll.
- **Result reads with live results:** 500,000 viewers who refresh every 5 seconds make 100,000 reads per second.
- **Read bandwidth:** 100,000 reads x 400 bytes = 40 MB per second.
- **Storage:** 20,000,000 votes x 200 bytes with indexes = 4 GB per day. That is about 1.46 TB per year, or 4.4 TB with three copies.
- **One counter row:** If each transaction holds the row lock for 2 ms, one row accepts at most 1 / 0.002 = 500 increments per second.

The average load fits on one database. The hard case is a single popular poll. If 60% of its votes pick one option, that option needs 6,000 increments per second, which is 12 times the limit of one row. The design must therefore split hot counters.

**API:**

Every call carries `Authorization: Bearer <token>`. The server takes the user id from the token.

| Action | Endpoint | Who | Success |
|---|---|---|---|
| Create a draft | `POST /v1/polls` | Any signed-in user | 201 and the poll |
| Edit a draft | `PATCH /v1/polls/{id}` | Creator | 200 and the poll |
| Publish | `POST /v1/polls/{id}/publish` | Creator | 200 and the poll |
| Read details | `GET /v1/polls/{id}` | Signed-in user | 200 and the poll |
| Vote | `POST /v1/polls/{id}/votes` | Signed-in user | 201 and a receipt |
| Read own vote | `GET /v1/polls/{id}/votes/me` | Signed-in user | 200, or 404 if none |
| Close | `POST /v1/polls/{id}/close` | Creator | 200, or 202 while closing |
| Read results | `GET /v1/polls/{id}/results` | Depends on visibility | 200 and the counts |

*Response bodies.* The poll body has `id`, `status`, `question` and `options`, and each option has `id` and `text`. The create, edit, publish, close and read details calls return this body. The read details call also adds `viewer_has_voted`. The vote receipt has `vote_id`, `poll_id`, `option_id` and `created_at`. The publish, close and read calls need no request body.

*Create.* The body has `question`, `options`, and the optional fields `closes_at` and `results_visibility`. The last field is `after_close` by default and can be `always`. The server requires 2 to 20 distinct options. It accepts an `Idempotency-Key`, so a retry does not create a second draft.

*Vote.* The body has one field, `option_id`. The key identifies one attempt by the client, and the client reuses it on every retry of that attempt.

```text
POST /v1/polls/poll_123/votes
Idempotency-Key: <uuid>
{"option_id": "opt_2"}
```

| Situation | Response |
|---|---|
| First accepted vote | 201 and the receipt |
| Same key, same option | 200 and the same receipt |
| Same key, different option | 422 `IDEMPOTENCY_KEY_REUSED` |
| Different key or no key, vote exists | 409 `ALREADY_VOTED` |

A client that sends no key is still safe. It gets 409 on a retry, and it can read `/votes/me` to confirm the vote.

*Results.*

```text
200 OK
{"poll_id": "poll_123", "status": "closed", "final": true,
 "as_of": "2025-06-30T23:59:59Z", "total_votes": 1200,
 "options": [
   {"id": "opt_1", "text": "May",  "vote_count": 350, "percentage": 29.17},
   {"id": "opt_2", "text": "June", "vote_count": 500, "percentage": 41.67},
   {"id": "opt_3", "text": "July", "vote_count": 350, "percentage": 29.17}]}
```

The counts are the truth, and the percentages are for display. These percentages add up to 100.01 because each one is rounded alone. The server returns 0 for every percentage when nobody has voted.

*Errors.* Every error has the shape `{"code": "...", "message": "...", "request_id": "..."}`. Clients branch on `code`, because several cases share one HTTP status.

| Status | Code | Case |
|---|---|---|
| 401 | `UNAUTHENTICATED` | The token is missing or invalid |
| 403 | `NOT_OWNER` | Someone else tries to publish, edit or close |
| 403 | `RESULTS_HIDDEN` | The caller cannot see results yet |
| 404 | `POLL_NOT_FOUND` | The poll does not exist, or it is a draft of another user |
| 409 | `POLL_NOT_OPEN` | The poll is a draft for its creator, or it is closed |
| 409 | `ALREADY_VOTED` | This user already has a vote |
| 409 | `INVALID_TRANSITION` | The state change is not legal |
| 409 | `INVALID_CONFIGURATION` | The draft cannot be published as it stands |
| 422 | `VALIDATION_FAILED` | The body breaks a rule, such as having one option |
| 422 | `UNKNOWN_OPTION` | The option is not part of this poll |
| 429 | `RATE_LIMITED` | The caller must wait for `Retry-After` |

*States.*

```text
          publish              close or closes_at
 draft ------------> open ------------------------> closed
```

No other move is legal. A repeated publish on an open poll returns 200 with the current poll, and so does a repeated close on a closed poll. This makes both calls safe to retry. Closing a draft returns 409, and so does publishing a closed poll. Publishing also returns 409 if `closes_at` is already past. A very large poll can report `closing` for a short time while its shards stop.

**Data model:**

I would use a relational database, because the main rule is a uniqueness constraint inside a transaction.

```sql
CREATE TABLE poll (
  id           uuid PRIMARY KEY,
  owner_id     uuid NOT NULL,
  question     text NOT NULL,
  status       text NOT NULL
               CHECK (status IN ('draft','open','closing','closed')),
  results_visibility text NOT NULL DEFAULT 'after_close',
  bucket_count int  NOT NULL DEFAULT 1,   -- fixed at publication
  opens_at     timestamptz,               -- set when the poll is published
  closes_at    timestamptz,
  create_key   text,                      -- Idempotency-Key of the create call
  created_at   timestamptz NOT NULL,
  updated_at   timestamptz NOT NULL,
  UNIQUE (owner_id, create_key)
);

CREATE TABLE poll_option (
  poll_id  uuid NOT NULL REFERENCES poll(id),
  id       uuid NOT NULL,
  text     text NOT NULL,
  position int  NOT NULL,
  PRIMARY KEY (poll_id, id),
  UNIQUE (poll_id, position)
);

CREATE TABLE vote (
  poll_id         uuid NOT NULL,
  user_id         uuid NOT NULL,
  option_id       uuid NOT NULL,
  vote_id         uuid NOT NULL,
  idempotency_key text,
  created_at      timestamptz NOT NULL,
  PRIMARY KEY (poll_id, user_id),
  FOREIGN KEY (poll_id, option_id) REFERENCES poll_option (poll_id, id)
);

CREATE TABLE tally (
  poll_id   uuid NOT NULL,
  bucket    int  NOT NULL,
  option_id uuid NOT NULL,
  stripe    int  NOT NULL,
  n         bigint  NOT NULL DEFAULT 0,
  accepting boolean NOT NULL,
  closes_at timestamptz,
  PRIMARY KEY (poll_id, bucket, option_id, stripe)
);
```

Four choices need a reason.

1. The primary key of `vote` is the one-vote rule itself. Application code cannot bypass it.
2. The composite foreign key rejects an option that belongs to another poll.
3. The idempotency key sits on the vote row, so it lives as long as the vote. One user has one vote per poll, so the key only needs to be unique inside that pair.
4. A `tally` row is one stripe, which is a part of the count for one option. The option total is the sum of its stripes. Each row also says whether it still accepts votes.

Publishing creates the tally rows in the same transaction that sets the status to `open`. A small table `poll_result` stores the final counts of each closed poll.

**Architecture:**

```text
 clients
    |
    v
 CDN  (caches live public results for 1 s and final results for longer)
    |
    v
 API gateway  (token check, rate limits)
    |
    v
 Poll API servers  (stateless)
    |                  |
    | votes, polls     | results, poll bodies
    v                  v
 SQL primary <------ Redis snapshot cache
    |     rebuild on a miss, one rebuild per poll at a time
    |
    +--> synchronous standby  (failover)
    +--> closer job           (finds polls past closes_at)
    +--> reconciler job       (compares tally rows with vote rows)
```

*Vote path.* The API reads the poll body from cache and checks the option. It then runs one transaction on the primary.

*Results path.* The API checks visibility and reads the snapshot from Redis. On a miss, one request rebuilds the snapshot from the primary, and the other requests wait or use the slightly older copy.

*Details path.* The question and options are the same for every viewer, so they are cached. The field `viewer_has_voted` is private, so the server adds it from a lookup on the vote primary key. The combined response is marked `Cache-Control: private`. The notes in the report also let this response include results when the caller may see them. I keep results in their own endpoint, because they change much faster than the question.

Start with one database and Redis. Add sharding only when a measured limit requires it.

**Deep dives:**

*1. One vote under retries and duplicates.*

```sql
BEGIN;
INSERT INTO vote (poll_id, user_id, option_id, vote_id,
                  idempotency_key, created_at)
VALUES (:poll, :user, :option, :vote_id, :key, now())
ON CONFLICT (poll_id, user_id) DO NOTHING
RETURNING vote_id, created_at;
-- No row came back: ROLLBACK, read the stored vote, and answer
-- 200, 409 or 422 from the table in the API section.

UPDATE tally SET n = n + 1
WHERE poll_id = :poll AND bucket = :bucket
  AND option_id = :option AND stripe = :stripe
  AND accepting
  AND (closes_at IS NULL OR clock_timestamp() < closes_at);
-- Zero rows changed: ROLLBACK and return 409 POLL_NOT_OPEN.
COMMIT;
```

Suppose two copies arrive together. Both try to insert the same primary key. The database makes the second one wait for the first. If the first commits, the second finds the stored vote and returns its receipt. If the first rolls back, the second continues as a normal vote.

Suppose the server commits and the connection drops before the reply. The client retries with the same key and gets the stored receipt. This works even if the poll closed in between, because the insert conflict is found before the closed check.

A check in application code, such as "select, then insert", fails here. Both requests can see no vote and then both insert. A Redis lock also fails as the only guard, because the lock can expire or be lost in a failover.

*2. A vote that races with closing.*

The close operation first locks the poll row. It then runs `UPDATE tally SET accepting = false` on every tally row of the poll. That update waits for any vote that holds a row lock. A vote that gets the lock later sees `accepting = false` and changes nothing. After the update commits, no vote can be added, so the sum of the rows is the final count.

The same step handles `closes_at`. Each vote compares the database clock with the deadline, so a late background job cannot let in late votes. On a sharded poll each shard reads its own clock, so the clocks must be synchronized, and the deadline is exact only to within their small error. A vote that passed the check just before the deadline counts, even if it commits a moment later. The closer job then locks the rows, waits for such votes, stores the final counts and sets the status to `closed`.

Between the deadline and that step, the API reports the poll as closed but returns `"final": false`.

*3. Hot counters.*

There are two separate limits, and each one has its own fix.

- **Row lock limit:** One counter row accepts about 500 increments per second. Each option gets 16 stripes, and a vote picks one at random. The ceiling becomes 16 x 500 = 8,000 per second per option, which is above the 6,000 we need.
- **Machine limit:** Assume one primary handles 3,000 vote transactions per second. The largest poll needs 10,000 / 3,000, so it needs at least 4 shards.

For the second limit, a poll expected to be large gets 64 buckets at publication, with `bucket = hash(user_id) % 64`. The shard is chosen from `(poll_id, bucket)`. A user always maps to the same bucket, so both copies of a duplicate vote reach the same shard. The primary key therefore still enforces the rule without a cross-shard transaction. The vote table includes `bucket` as part of its partition key in this layout, and each shard holds a copy of the poll options.

With 16 shards, each one receives about 10,000 / 16 = 625 votes per second. With 64 buckets and one stripe each, the popular option gets about 6,000 / 64 = 94 increments per second per row.

The bucket count must not change after voting starts, because a user could then map to a second bucket and vote again. The stripe count can grow at any time, because stripes are only summed. Growing it must take the same lock on the poll row as closing does, so that no new stripe appears after the close.

Closing a poll with many buckets sets the status to `closing`, stops each shard, and then stores the final sum. If one shard is unreachable, the call returns 202 and the job keeps trying.

*4. Fast and correct reads.*

A snapshot has the counts, the total, an `as_of` time and a version. The total is computed from the same rows as the counts, so the two always agree. A snapshot lives for 1 second in Redis and for 1 second in the CDN. With rebuild time, the result is at most about 3 seconds old.

This removes nearly all read load from the database. With 50 CDN sites that each send one refresh per second, 100,000 reads per second become about 50 at the origin. The primary sees about one rebuild per second for the poll. A rebuild for 3 options with 16 stripes reads 48 small rows.

A slow rebuild could overwrite a newer snapshot, or even the final one. The cache write therefore compares versions and rejects an older snapshot, and a final snapshot always wins.

The default visibility helps too. When results appear only after closing, public reads always get a fixed value, and the CDN can hold it for a long time. Results visible only to the creator must never enter the shared CDN cache.

A cached reply skips the API servers, so the CDN must check the token at the edge before it serves a poll result. A shared cache also does not store replies to requests with an `Authorization` header by default. The API must therefore mark these replies with `Cache-Control: public` and a short `s-maxage`.

**Trade-offs:**

| Decision | Alternative | Why I chose it |
|---|---|---|
| Counter in the vote transaction | Send votes to a queue and count later | The count never disagrees with the votes, and there are fewer parts. A queue absorbs larger peaks but makes closing and "already voted" harder |
| Counter rows | `COUNT(*)` on each read | A count over 3 million rows is too slow for each refresh. It is still the right audit query |
| `POST /votes` with a key | `PUT /votes/me` | POST matches the usual style and separates a retry from a second attempt. PUT is naturally safe to retry and is the better choice once votes can change |
| 200 on a replay | Repeat the original 201 | The client can see that nothing new was created. Repeating 201 is also valid if the documentation says so |
| Relational database | Key-value store with conditional writes | Constraints and transactions state the rules directly. A store with conditional multi-item transactions also works and scales writes more easily |
| Counts up to 3 seconds old | Exact counts on every read | People watching a live poll do not notice 3 seconds, and the database load falls sharply |

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Reply lost after commit | The client does not know the outcome | The retry returns the stored receipt |
| Primary fails | Votes stop for a short time | Fail over to the synchronous standby, so no accepted vote is lost |
| Redis fails | Every results read misses | Keep a short in-process copy, allow one rebuild per poll per server, and shed extra reads |
| Closer job stops | Final results are late | Votes still stop at `closes_at`, and an alert fires on overdue polls |
| Counter does not match votes | Wrong results | The reconciler raises an alert, and an engineer rebuilds the count from votes |
| One poll overloads a shard | Other polls slow down | Limit votes per poll, return 429 with `Retry-After`, and place large polls on more shards |
| One account sends many requests | Wasted capacity | Limit requests per user and per address |

Watch these signals:

- Track the rate and the 99th percentile latency of votes, split by result code.
- Track lock wait time on `tally` rows, because it rises first when a poll becomes hot.
- Track the share of 409 and replayed responses. A jump often means a client retry bug.
- Track snapshot age and cache hit rate.
- Track the number of polls that are past `closes_at` and not final.
- Compare `SUM(tally.n)` with `COUNT(*)` of votes for each bucket. Read both in one database snapshot, and alert on any difference.

Reasonable targets are 99.9% of votes answered, a 99th percentile under 200 ms for votes, and under 100 ms for results. I would confirm them with the product owner. Tests should send 100 identical votes at once and expect one row and one increment. Another test should close a poll during a burst and compare the final count with the 201 responses.

**Follow-ups:**

1. *Vote changes:* Add `PUT /v1/polls/{id}/votes/me`. The transaction locks the vote row, lowers the old option and raises the new one. Both updates repeat the `accepting` and `closes_at` checks, so a vote cannot change after the close. Vote changes and the close operation lock tally rows in the same fixed order, which prevents deadlocks between them. A stripe can go below zero, but the sum stays correct. An older retry must not undo a newer change, so the client sends the version of the vote it saw.
2. *Multiple choice:* Add `choice_mode` and `max_choices` to the poll, and accept `option_ids` as a set. One ballot row per user keeps the same primary key, and a child table holds the choices. The whole ballot is accepted or rejected. The results need both `total_voters` and `total_selections`, because percentages of voters can add up to more than 100. Old clients can keep sending `option_id` on single-choice polls.
3. *10,000 votes per second:* Use stripes and user buckets from deep dive 3. If a poll becomes hot without warning, add stripes and slow the extra traffic with 429, because its bucket count is fixed.
4. *Vote during close:* The row lock on the tally decides. A vote either commits before the close and counts, or it gets 409.
5. *Hidden choices:* Store who voted in one table and the choice in another, with no shared id or exact time. The counts still work, but the receipt can no longer show the choice, and changing a vote becomes impossible. Real ballot secrecy needs a dedicated protocol.
6. *Many accounts:* The constraint limits accounts, and it cannot identify people. Add verified accounts, a minimum account age, an invited voter list and abuse detection.

**What a strong answer shows at each level:**

- **Mid level:** The candidate gives clean endpoints, a correct data model, clear states and sensible error codes. The candidate puts the unique constraint in the database.
- **Senior:** The candidate also separates the idempotency key from the one-vote rule and explains why both exist. The candidate puts the counter in the same transaction, handles the race with closing, and defines how old a result can be.
- **Staff:** The candidate also finds the hot counter from arithmetic and separates the row limit from the machine limit. The candidate keeps uniqueness on one shard, plans reconciliation and rollout, and says which parts to postpone.

Common mistakes are taking `user_id` from the body, checking for a vote before inserting without a constraint, and caching `viewer_has_voted` in a shared cache. Another mistake is relying only on a scheduled job to close polls.
