# b106 answer: Top ten songs for each country in near real time

**Short version:** Clients send play events to a stateless gateway, which writes them to a durable log. A stream job removes duplicates, counts plays by country, song and ten-minute bucket, and publishes one small ranked list per country every ten minutes. API servers keep all 250 lists in memory, so a read never touches a counter.

**Clarify:**

I would ask these questions first, and I would state a default for each one so that the discussion can move on.

| Question | Default |
|---|---|
| Which period does the chart cover? | The trailing 24 hours, moved forward every ten minutes |
| What counts as a play? | One accepted play event, counted once |
| Who decides the country? | The server: verified account country, then IP country |
| How fresh must the chart be? | About 13 minutes in the worst normal case |
| Must counts be exact? | Exact for on-time events, and audited daily |
| How are ties broken? | By the smaller song ID |
| What matters more in a failure? | An old chart is better than an error |

The window is the most important question. An all-time chart needs only a growing counter, but a sliding window must also remove old plays. That choice sets the state size and the shape of the job.

**Scale:**

*Rates:*

```text
plays per day    = 500M users x 10          = 5B
average writes   = 5B / 86,400 s            = 57,870 per second
average reads    = the same arithmetic      = 57,870 per second
design peak      = about 3.5 x average      = 200,000 per second each
```

The prompt rounds the average to 50K. I size for the peak, because an average hides evening traffic and new releases.

*Event log:*

```text
event size       = about 200 bytes (assumed)
peak inflow      = 200K x 200 B             = 40 MB/s before replication
log per day      = 5B x 200 B               = 1 TB
log on disk      = 1 TB x 3 days x 3 copies = 9 TB
```

I choose 128 partitions. Each one takes about 1,560 events per second at peak. Bandwidth alone would need far fewer, but the partition count also limits how many tasks can work in parallel during recovery.

*Counting state:* I assume 50M distinct (country, song) pairs in 24 hours, and at most 10M distinct pairs in one ten-minute bucket. Both numbers should be measured on real traffic.

```text
buckets          = 24 h / 10 min            = 144
bucket rows      = 10M x 144                = 1.44B
raw size         = 1.44B x 40 B             = 58 GB
running totals   = 50M x 40 B               = 2 GB
with overhead    = about 2 x                = 120 GB
per task         = 120 GB / 128             = just under 1 GB
```

This result matters for the design. Exact counting fits on a modest cluster, so the design does not need an approximate sketch.

*Duplicate filter:* One hour of event IDs at peak is 200K x 3,600 = 720M IDs. At 48 bytes each, that is about 35 GB, or 270 MB per task.

*Reads:* One chart is about 2 KB with titles and artwork links, so all 250 charts take 500 KB. The whole read dataset fits in the memory of every API server. Peak outgoing traffic is 200K x 2 KB = 400 MB/s, and most of it is served at the edge. If one server handles 5K requests per second, 40 servers carry the peak without any edge cache. I would run 60 across three zones, so that the loss of one zone still leaves 40.

*First hot spots:* Suppose the US has 20% of plays and one song has 20% of US plays. That song then receives 200K x 0.2 x 0.2 = 8K increments per second. A database row that needs 1 ms per serialized commit handles only about 1K per second. The US chart also gets about 40K reads per second, which would all fall on one key of a remote cache.

**API:**

*Record a play:*

```text
POST /songs/{songId}/listen
Authorization: <user token>

{"eventId": "uuid", "playedAt": "...", "sentAt": "...", "regionHint": "US"}

202 Accepted
```

- The client creates `eventId` once and repeats it on every retry, so a retry is safe.
- The user ID comes from the token. The request body cannot set it.
- The example in the prompt sends `region`. I rename it `regionHint`, store it for analysis, and never count by it.
- The server computes the play time as its receive time minus (`sentAt` minus `playedAt`). This cancels a wrong device clock.
- The phone sets a new `sentAt` on each attempt and keeps `eventId` and `playedAt`. If a retry kept the old `sentAt`, the play would look as recent as the retry.
- The server rejects a `playedAt` that is later than `sentAt`. A play time in the future would push the watermark ahead and make honest plays look late.
- The gateway returns 202 only after the log confirms the write. It returns 429 or 503 with a retry delay when it cannot accept more.
- A batch form of the call accepts several plays, which helps phones that were offline.

*Read a chart:*

```text
GET /songs/top?region=US

{"region": "US", "asOf": "2026-08-30T10:10:00Z", "windowHours": 24, "stale": false,
 "songs": [{"songId": "123", "rank": 1, "title": "...", "artist": "..."}]}
```

The response has `Cache-Control: max-age=30` and an ETag. An unknown region code returns 404. The `asOf` field lets the client and the monitors see how old the chart is.

**Data model:**

| Data | Store | Key | Value | Kept for |
|---|---|---|---|---|
| Play events | Replicated log | partition by `user_id` | event ID, song, server region, play time | 3 days |
| Event archive | Object storage | date, hour | the same events, with a pseudonymous user ID | 30 days |
| Seen events | Stream job state | `event_id` | present or absent | 1 hour |
| Bucket counts | Stream job state | (country, song, bucket) | plays | 24 hours plus late margin |
| Running totals | Stream job state | (country, song) | plays in the window | while above zero |
| Durable counts | Columnar analytics store | (country, song, bucket) | plays | 30 days, then daily totals |
| Charts | Replicated key-value store | (country, `asOf`) and a `latest` pointer | ordered top 50 | 1 year |

The chart record stores 50 songs, although the API returns ten. The other 40 replace songs that are taken down between two refreshes. History is cheap: 250 countries x 144 refreshes is 36,000 small records a day.

**Architecture:**

```text
WRITE PATH

 phones --> gateway --> event log --------> stage 1 (by user)
            auth        128 partitions      dedup by event_id
            region      key = user_id       partial counts, 10 s
            202 on ack       |                    |
                             v                    v
                       event archive        stage 2 (by country, song)
                             |              bucket counts + 24 h totals
                             v                |               |
                       daily audit <---- durable counts       | top 50 per shard
                                                              v
                                            stage 3 (by country)
                                            merge, rank, publish
                                                              |
                                                              v
READ PATH                                               chart store
                                                              |
                                                  poll every 30 s
                                                              v
 phones <-- edge cache (30 s) <-- API servers (all 250 charts in memory)
```

The log is the boundary between the two halves. A slow ranking job never slows down a play, and a failed job never breaks a read.

The write path runs in this order:

1. The gateway checks the token, resolves the country, and appends the event to the log.
2. Stage 1 drops duplicates and adds up plays per (country, song, bucket) for ten seconds before it sends partial counts.
3. Stage 2 owns each (country, song) pair in exactly one shard. It keeps the bucket counts and the 24-hour total.
4. When a ten-minute bucket closes, each shard sends its best 50 songs per country.
5. Stage 3 merges those lists, takes the global top 50, and publishes the chart.

**Deep dives:**

*1. Hot songs:* A hot song is spread out before it reaches its counter. The log is keyed by user, so plays of one song land on all 128 partitions. Stage 1 then sends at most one partial count per task every ten seconds. The hot counter therefore receives at most 128 / 10, or about 13 updates per second, instead of 8K.

This step limits hot keys, but it does not shrink the long tail. A song with one play in ten seconds still produces one message. Stage 2 must be sized for a volume close to the raw rate.

*2. Why the merged top list is exact:* Each (country, song) pair lives in one shard, so its shard knows the full count. Suppose a song belongs to the global top 50 but is missing from its shard's top 50. Then 50 songs in that shard rank above it, and it cannot be in the global top 50. This is a contradiction, so the merge misses nothing. The argument needs a strict order, and the song ID tie rule provides one.

The argument fails when one song's count is split across shards at ranking time. A song could then be 51st in every shard and still be first overall. Partial counts must be summed before anyone ranks them.

The merge is small. It handles at most 250 x 128 x 50 = 1.6M candidates per refresh for all countries together.

*3. The sliding window:* A built-in sliding window of 24 hours with a ten-minute step would assign each event to 144 windows. I store each play in one bucket instead. At each step, a shard adds the new bucket to the running total and subtracts the bucket that expired. It then scans its totals, about 390K pairs per shard, with a heap of 50 per country.

The full scan is deliberate. Totals go down when buckets expire, and a heap that only sees increases would keep songs that have already fallen.

*4. Late events:* Phones go offline, so events arrive out of order. The job tracks event time with a watermark, which is its estimate of how far the input is complete. The watermark trails the newest event by one minute, and an idle partition is ignored after a timeout.

A bucket is first published when the watermark passes its end. A play that arrives later, but within 30 minutes, still goes into its correct bucket. It changes the next chart, because that bucket is still inside the 24-hour window. An older play goes only to the archive and the daily audit.

*5. Duplicates and replay:* Delivery from the phone to the log is at least once, so the same event can appear twice. Both copies have the same user, so they reach the same stage 1 task, and the event ID filter removes the second. The filter keeps IDs for one hour. Both copies resolve to the same play time, because each attempt carries a fresh `sentAt`. They can both pass the 30-minute age check only if they arrive within about 30 minutes of each other, so one hour is enough.

The job saves a checkpoint of its state and log positions every minute. After a crash it returns to the last checkpoint and reads the log again. Outputs must tolerate that repeat:

- Durable counts are written as the full bucket total under a fixed key. A repeated write replaces the value and does not add to it.
- A chart is accepted only if its (`asOf`, revision) is newer than the stored one. A replayed job therefore cannot replace a new chart with an old one.

I would call the result exact counting for accepted, on-time events. I would not claim that every play is delivered exactly once from phone to chart.

*6. Freshness and the cache:* A ten-minute cache lifetime looks natural, but it adds to the refresh interval. A server that cached the chart just before a refresh would show data that is more than 20 minutes old. Many entries would also expire together. My budget uses short polling:

```text
wait for the bucket to close     up to 10 min
watermark delay                  1 min
rank and publish                 about 1 min
server poll + edge cache         30 s + 30 s
total                            about 13 min
```

API servers load the charts in the background and swap them in memory. No user request waits for a refill, so an expired entry cannot cause a rush to the store. If the poll fails, the server keeps its last chart and sets `stale` to true once the chart is older than 20 minutes.

*7. Deciding the region:* The account country is stable, and it does not change when a user travels or uses a VPN. The IP country covers accounts without a verified country. If the two disagree, the account country wins and the event gets a flag for abuse checks. The gateway writes the resolved country into the event, so a replay gives the same answer even after the IP database changes.

*8. Abuse:* Charts attract bots. The gateway limits the rate per account and per device. Stage 1 can apply a cap on plays of one song per user, because it already sees all plays of that user. Heavier checks run only on the top 50 candidates of each country: distinct listeners, share of new accounts, and plays per listener. A suspicious song is held for review, and the next song moves up.

**Trade-offs:**

*Batch or stream:* This is the main choice in the question.

| Option | Cost | Best when |
|---|---|---|
| Recompute 24 hours of raw events every ten minutes | Each run scans 5B rows and 1 TB, 144 times a day | Data is small, or the job is an audit |
| Micro-batch: count the new ten minutes, then add and subtract buckets | Each run reads about 35M events on average and 120M at peak | Ten minutes is a firm interval and the team is small |
| Continuous stream aggregation | A stateful job runs all the time and needs checkpoints and on-call care | The interval may shrink, or late events need careful handling |

I choose the stream, because it handles duplicates and late events in one place and can move to a one-minute refresh without a new design. The micro-batch is a respectable answer for a fixed ten-minute interval, and I would say so. I also keep a daily batch job, because an independent recomputation catches errors that the stream cannot see in itself.

*Other choices:*

- **Exact counts or a sketch:** A Count-Min sketch with a heavy-hitter list uses less memory, but it can overcount and it complicates the expiry of old plays. Exact state is about 120 GB, so I keep exact counts. I would reconsider for city charts or for very short intervals.
- **Redis sorted sets:** One sorted set per country is quick to build. The US set would take about 40K increments per second on one shard, and a sliding window would need a union of 144 sets. It suits a prototype or an all-time chart at lower traffic.
- **Log key:** Keying by song would put a viral song on one partition. Keying by user spreads it, and it also keeps duplicates together. The price is a second shuffle.
- **Availability or consistency:** Two API servers can show different charts for up to a minute. Users accept that for a chart, and reads keep working during a store failure.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Log unavailable in one zone | Some writes slow down | Three copies across zones, with acknowledgment from two |
| Log fully unavailable | Plays cannot be accepted | The gateway returns 503, and phones keep events and retry with random delay |
| Stream task crash | Charts pause for a short time | Restart from the last checkpoint and replay the log |
| Bad job release | Wrong charts | Run the new version beside the old one, compare, then switch. Roll back by publishing the old version's chart with a higher revision |
| Chart store down | No new charts | API servers serve the copy in memory. New servers load a copy from object storage |
| One country has no traffic | Its bucket might never close | The watermark is global across partitions, so quiet countries still close |
| Malformed events | A task could crash repeatedly | Send them to a dead-letter topic and alert on the rate |

*Recovery time:* Suppose the job stops for 30 minutes at average load. The backlog is about 104M events. A job sized for 400K events per second gains about 342K per second on live traffic, so it catches up in about five minutes. At peak load the backlog is 360M, the gain is 200K per second, and recovery takes about 30 minutes. For this reason I size the job at twice the peak.

*What I would watch:*

- **Chart age:** This is `now` minus `asOf` for each country. It is the main health measure. I alert at 20 minutes and page at 30 minutes.
- **Read path:** I track p99 latency against a 200 ms target, error rate and edge hit rate. The one-second limit leaves room for slow mobile networks.
- **Write path:** I track the acknowledgment rate, 503 rate and gateway latency.
- **Stream job:** I track lag in seconds, watermark delay, checkpoint duration, state size and the load of the busiest task.
- **Data quality:** I track the share of duplicates, late events and unknown regions. A sudden change often means a broken client release.
- **Correctness:** The daily audit recounts the archive with the live rules and compares it with the published charts. I alert when any top ten differs or when a count is off by more than 0.5%.

**Follow-ups:**

*Why not increment a database row for each play?* All writes for one song would wait on one row lock. The 8K per second example is about eight times what the row can commit. The play request would also become slow whenever the ranking database is slow. Splitting the row into 100 sub-counters helps the writes, but every ranking must then sum the parts.

*What changes for an all-time chart?* Bucket expiry goes away, and the state becomes one growing total per pair. The totals must live in durable storage, because the log no longer covers the full period. Old hits dominate such a chart, so I would confirm that the product wants it.

*What changes for a ten-second refresh?* I would shorten the partial count interval to one second, use one-minute buckets, and update the ranking from changed keys only. API servers would receive pushed charts. Late events would cause visible corrections, so the product must accept some movement in the ranks.

*How do you add a worldwide chart?* Local top lists per country are not enough, because a song can be 60th in every country and first worldwide. I would sum the bucket counts by song over all countries and then rank them. City charts reuse the same job with a finer region key and more state.

*How do you rank trending songs?* I would keep the same counts and change the score. One option compares the last hour with the average of the same hour over the past week, with smoothing so that a song with three plays cannot win.

*How do you rank by distinct listeners?* Counts can be subtracted when a bucket expires, but distinct listeners cannot. I would keep one HyperLogLog sketch per bucket for songs above a play threshold, and merge the 144 sketches at each refresh. The result has a small known error.

*How do you remove a song within a minute?* A blocklist goes to the API servers, which filter the stored top 50 before they return ten. The same list goes to the stream job, so the next chart is already clean. The 30-second poll and the 30-second edge lifetime add up to about one minute in the worst case. If one minute is a hard limit, I would push the blocklist to the servers and purge the edge.

*How do you run in several data centers?* Each region accepts plays locally and runs stage 1 there. Only partial counts go to the home data center of each country, so raw user events stay local. This saves bandwidth and helps with data residency rules. Finished charts are copied everywhere. If a home data center fails, the other sites keep serving the last chart, and a standby rebuilds the state from replicated partial counts.

*What if clients send events twice after a long time offline?* Both copies are older than 30 minutes, so neither enters the live chart. The daily audit removes duplicates over the full archive.

**What a strong answer shows at each level:**

The level names follow a rough map from the reports, and the source did not tag a level for this question.

- **1-1 and 1-2 (new grad):** The candidate derives 58K per second, separates writes from reads with a queue, and serves a precomputed list from a cache. They see that a row update per play does not scale.
- **2-1 and 2-2 (near L4):** The candidate also asks for the window, chooses keys and partitions with reasons, and aggregates in two steps for hot songs. They handle duplicates with an event ID and explain a cache miss.
- **3-1 and 3-2 (near L5):** The candidate also shows why the merge is exact, gives a freshness budget, and explains late events, replay and idempotent output. They compare batch with stream fairly and name the condition that would change the choice.
- **4-1 and above (near L6 or higher):** The candidate also questions the product definition, plans for data residency and chart abuse, and defines the correctness audit. They describe a rollout in steps, with the simplest useful version first and the cost of each addition.

**Common mistakes:**

- The candidate sizes for the average and never mentions a peak.
- The candidate trusts the region or the user ID in the request body.
- The candidate ranks partial counts before they are summed.
- The candidate claims exactly-once delivery without naming the boundary.
- The candidate sets a ten-minute cache lifetime and calls the chart ten minutes fresh.

**How to spend 45 minutes:** I would use 5 minutes to clarify, 5 for scale, 5 for the API and data, 10 for the diagram, 15 for deep dives, and 5 for failures and a summary. The dives on hot songs, late events and the batch comparison come first.
