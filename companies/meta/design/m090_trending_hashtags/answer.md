# m090: Trending hashtags backend, design answer

**Summary:** Count each author once per tag at the author's newest post, and send those changes to per-tag state in a stream job. Score each tag by its lift over its own 28-day baseline, and gate it on the spread across communities. Publish a small versioned list every 10 seconds to a cache on the read servers.

**Plan for 45 minutes:** Spend 5 minutes on scope, 5 on scale, 5 on the API and data, 10 on the main diagram, 15 on scoring, skew and spam, and 5 on failures.

## **Clarify:**

I would ask these questions first, and I would state a default if the interviewer has no preference.

1. Does "1 minute" run from the post to the visible list? I assume yes, at p99.
2. Is a trend global, regional or personal? I assume global plus country lists.
3. Does a yearly or weekly event count as new? I assume that it must clearly beat its own peak of the last 28 days.
4. Which posts count? I assume public posts only, for privacy.
5. Can the ranking be approximate? I assume yes, but blocked tags must disappear within seconds.

Counting tags is the easy part. The hard part is one score that combines recency, broad popularity and novelty, because a plain count always returns evergreen tags such as `#love`.

## **Scale:**

All inputs are the assumptions listed in `question.md`.

**Writes:**

- 1,000,000,000 posts / 86,400 s = 11,574 posts/s on average.
- 1,000,000,000 x 0.2 x 2 = 400,000,000 tag mentions per day, or 4,630/s on average and 23,148/s at 5 times the average.
- Each mention updates a country key and a world key. That gives 800,000,000 updates per day, or 9,259/s on average and 46,296/s at peak.
- A repeat post by the same author also removes the older contribution, so the upper bound is about 93,000 changes/s at peak.

**Author state:**

- There are at most 400,000,000 (author, tag) entries in 24 hours. Each entry holds two ids and the two newest posts, or about 60 bytes. That is 24 GB.
- With 3 times overhead the total is 72 GB, or about 1.1 GB on each of 64 tasks. Exact unique counting is affordable at this volume.

**Tag state:**

- I assume 20 million distinct tags per day, and most of them appear in one country. That gives about 40 million (region, tag) keys.
- Dense buckets take 152 x 4 bytes = 608 bytes per key, and 64 community counters take 256 bytes. At 864 bytes per key, 40 million keys take 34.6 GB. Most keys have only a few posts, so a sparse layout is much smaller.

**Baseline history:**

- I assume 1% of keys, or 400,000, reach 20 authors in an hour.
- 400,000 keys x 24 hours x 28 days x 40 bytes = 10.8 GB. This upper bound treats every such key as active in every hour.

**Reads:**

- 10,000,000,000 / 86,400 = 115,741 reads/s on average, and about 347,000/s at peak.
- 251 lists x 50 tags x 200 bytes = 2.5 MB. The whole answer fits in the memory of every read server.

The writes are moderate, the state is roughly 100 GB with overhead, and the output is tiny. The design should therefore spend its effort on score quality, skew and freshness.

## **API:**

```text
GET /v1/trends?region=US&limit=10
200 {
  "region": "US",
  "version": 184467,
  "computed_at": "2026-06-01T12:00:10Z",
  "stale": false,
  "trends": [
    {"rank": 1, "tag": "earthquake", "display": "#Earthquake",
     "volume_band": "1K+", "started_at": "2026-06-01T11:57:00Z"}
  ]
}

POST   /internal/v1/trend-blocks       {tag, region, reason, expires_at}
DELETE /internal/v1/trend-blocks/{id}
GET    /internal/v1/trends/explain?region=US&tag=earthquake
```

The public call returns a volume band, so it does not reveal exact counts to spammers. The explain call returns every term of the score for operators. An unknown region falls back to the world list.

## **Data model:**

| Store | Key | Value | Lifetime |
|---|---|---|---|
| Post event log | partition by post_id | post_id, author_id, text, language, region, created_at, event type | 3 days |
| Author state (stream job) | author_id, tag | two newest posts, each with post_id, time, region and community | 24 hours |
| Tag state (stream job) | region, tag | author count per time bucket, 64 community counters | 24 hours |
| Baseline table | region, tag | expected level for each hour of the week, 28-day peak | rebuilt daily |
| Hourly history | region, tag, hour | unique authors, peak level, spread | 28 days and more |
| Trend snapshot | region, version | ranked list of 50 | 7 days |
| Latest pointer | region | version | overwritten |
| Block list | tag, region | reason, expiry, operator | audited |

The tag state uses 60 one-minute buckets for the last hour and 92 fifteen-minute buckets for the other 23 hours. That makes 152 buckets. The newest bucket gives the 1-minute count, the 60 small ones give the 1-hour count, and all of them give the 24-hour count.

## **Architecture:**

```text
 Post service
     |  create / edit / delete events
     v
 [Durable event log] ----------------------------+
     |                                           |
     v                                           v
 [1. Extract + policy]                    [Data lake]
  parse, normalize, public only,                 |
  author trust check                             v
     |  key = author_id                   [Hourly correction]
     v                                    [Daily baselines]
 [2. Author stage]                               |
  newest post per (author, tag)                  |
  emits -1 old bucket, +1 new bucket             |
     |  combined every 5 s                       |
     |  key = (region, tag)                      |
     v                                           |
 [3. Tag stage] <--------------------------------+
  buckets, communities, score, gates
  local top 200 per region, every 10 s
     |  key = region
     v
 [4. Merge + publish] <--- block list
  hysteresis, variant grouping, top 50
     |
     v
 [Snapshot store: immutable list + latest pointer]
     |  poll or push
     v
 [Read servers: all lists in memory] ---> product surfaces
     ^
     +--- block list, checked on every read
```

**Freshness budget:**

| Step | Worst case |
|---|---|
| Commit to event log | 2 s |
| Extraction and trust check | 5 s |
| Author stage combine window | 5 s |
| Tag stage scoring tick | 10 s |
| Merge and grouping | 5 s |
| Snapshot write | 3 s |
| Read server refresh | 10 s |
| **Total** | **40 s** |

This leaves 20 seconds of slack inside the 60 second target. An hourly batch job could never meet the target, so batch only corrects the stream and builds baselines.

## **Deep dives:**

### 1. The trend score

**Popularity:** Let `t_u` be the time of author u's newest post with the tag in the last 24 hours. With half-life H, popularity is:

```text
P_H = sum over authors u of 2 ^ ( -(now - t_u) / H )
```

One author adds at most 1, however often the author posts. I keep two versions of this value. `P_slow` uses a 2 hour half-life and measures size. `P_fast` uses a 10 minute half-life and detects a sudden rise. A post that is 24 hours old has a weight of 0.0002 in `P_slow`, so the cut at 24 hours causes no visible jump.

**Novelty:** The baseline table gives the expected level for this hour of the week, and the highest level of the last 28 days without the current day. The reference level and the lift are:

```text
R    = max( expected_level , 0.7 x peak_28d )
lift = ( P + k ) / ( R + k )        k = 50 for slow, 20 for fast
L    = max( lift_slow , lift_fast )
```

`P_slow` and `P_fast` each have their own expected level and peak, because their sizes differ. The hourly history stores both.

The constant k stops a tag from trending because it went from 1 author to 10. The peak term covers the requirement about earlier posts of similar intensity.

**Final score:**

```text
score = log2(L) x log10(1 + P_slow)

eligible only if   L >= 2
             and   authors in the last hour >= regional floor (default 100)
             and   effective communities >= 5
```

**Check with numbers:** The first four rows use the slow lift only. The weekly show has a low expected level, because a median across days barely sees one busy evening. Its peak term therefore sets R.

| Case | P_slow | R | Lift | Score | Result |
|---|---|---|---|---|---|
| `#goodmorning` | 50,000 | 48,000 | 1.04 | 0.28 | It fails the lift gate. |
| `#earthquake` | 3,000 | 20 | 43.57 | 18.93 | It trends. |
| Weekly show at its usual peak of 10,000 | 10,000 | 7,000 | 1.43 | 2.05 | It fails the lift gate. |
| Same show at double its peak | 20,000 | 7,000 | 2.84 | 6.49 | It trends. |
| 40 accounts with 2,000 posts | at most 40 | 20 | not needed | not needed | It fails the author floor. |

**Why two half-lives:** Suppose a tag has steady chatter of 100 authors per hour and no higher recent peak. Then `P_slow` settles near 289 and `P_fast` near 24. An event now adds 100 new authors per minute. After 1 minute the slow lift is 1.29 and the fast lift is 3.19. The slow lift passes 2 only after about 3.4 minutes, so the fast lift is what meets the freshness goal.

I would start with these hand-set constants and tune them on replayed days with labeled events. A learned ranker can replace the formula later, but the formula is easier to explain and debug.

### 2. Exact unique authors without a hot key

A big event sends a large share of traffic to one tag. If the stream were partitioned by tag first, one task would take all of it.

The author stage is partitioned by author, so the hot tag spreads over all 64 tasks. For each new post it does the following:

1. It looks up the author's stored time for that tag.
2. It emits nothing if the stored time is the same or newer. An older post can only fill the second slot, which is kept for deletes.
3. Otherwise it emits -1 for the old region, bucket and community, and +1 for the new ones.

A timer emits the -1 changes when an entry reaches 24 hours. Without it, the community counters would keep votes that have already left the window.

Each task combines its changes for 5 seconds before sending. One tag and region therefore receives at most 64 combined messages every 5 seconds, or about 13 per second, even during the largest event.

"Keep the newest time" gives the same result in any order, and a replayed post changes nothing. The changes sent to the tag stage are plain additions, so they do need the stream engine's checkpoints. Both stages run in one job with aligned checkpoints, so a restart restores them together.

### 3. Top-K, and when to approximate

Each tag task keeps a heap of its best 200 eligible tags per region. Once a tag reaches a lift of 2.0, it keeps passing the lift gate here until its lift has stayed below 1.5 for 5 minutes. The merge step can therefore still receive a listed tag whose lift has dipped below 2.0, and its hysteresis rule can keep that tag. The merge step combines at most 64 x 200 = 12,800 candidates per region and keeps 50. Every tag lives in one task, so this top-K is exact for the current state.

Scores fall with time even when no post arrives. Each tick therefore rescores all keys above the author floor, and it does not wait for a change.

A count-min sketch or Space-Saving summary is the usual answer for top-K. A summary of raw counts finds the largest tags, and those are mostly evergreen. I would use a sketch only at the entrance: a key gets full state after the sketch has seen about 10 mentions. If volume grew 100 times, I would also replace author entries with HyperLogLog per bucket and accept an error of about 2%. HyperLogLog cannot subtract, so I would then compute uniques over nested windows and weight each ring.

### 4. Broad interest and spam

There are four layers, and each one stops a different attack.

1. **One author, one vote:** The author state removes repeated posting.
2. **Trust gate:** A post from a new, flagged or automated account is stored but does not count. The trust value comes from the integrity system and is cached, so it adds little delay.
3. **Community spread:** A daily job assigns each author to a community of the social graph. With share `p_c` of authors in community c, the effective number of communities is `1 / sum(p_c^2)`. If 1,000 accounts all sit in one community, the value is 1. With the default reference of 20, the slow lift would be 1,050 / 70 = 15.0, but the gate at 5 blocks the tag.
4. **Similar text:** Many near-identical posts within minutes lower the trust of the group. This check runs beside the main path and can remove votes later.

The author stage is keyed by author. When an account is banned, the job finds all of its tags in one place and sends the matching -1 changes.

A real local event can look narrow. Small regions use lower floors, and an operator can see the reason in the explain call.

### 5. Baselines

The daily job reads 28 days of hourly history. It computes the median level per hour of the day, a factor for the day of the week, and the 28-day peak. A median resists one unusual day.

A tag without a row has never passed 20 authors in an hour, so the job uses 20 as its reference. The current day is left out, or an event would raise its own baseline and hide itself.

An event that lasts for several days raises the baseline and fades from the list. That is the intended behavior for "new", and a new surge above the earlier peak brings it back.

## **Trade-offs:**

| Decision | Choice | Alternative | Reason |
|---|---|---|---|
| Computation | Stream, with batch correction | Batch every minute | Rereading 24 hours of posts each minute wastes work and has no slack. |
| Unique authors | Exact state per author | HyperLogLog | 72 GB is affordable, and exact state allows removal. Sketches win at much larger volume. |
| Decay | Buckets | One running decayed sum | Buckets give a strict 24 hour cut and any half-life. A running sum needs less memory. |
| Novelty | Ratio to own baseline and peak | Fixed threshold on count | A fixed threshold returns evergreen tags. |
| Read path | Whole list in server memory | Query tag state live | The list is 2.5 MB, so reads never touch the stream job. |
| Alert speed | 100 author floor | Lower floor | A lower floor detects earlier but admits more noise and spam. |
| Consistency | Lists may differ for about 10 s | Strong consistency | Users do not notice a short difference in a trend list. |

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| A stream task crashes | Lists stop changing | Restore the last 30 s checkpoint and replay the log. Read servers keep the last list. |
| All stream state is lost | No scores | Replay 400 million mentions. At 100,000/s this takes about 67 minutes, so a standby job runs in a second region. |
| Lists grow old | Users see finished events | Mark a list stale after 2 minutes. Hide the module after 10 minutes. |
| The trust service is down | Spam can pass | Use the cached value. Unknown accounts do not count until it recovers. |
| The baseline job fails | Novelty drifts | Keep the last good table and raise an alert after 24 hours. |
| A bad tag trends | Harm to users | The block list removes it at read time within seconds. |
| Traffic exceeds capacity | Lag grows | Scale out first. If lag passes 30 s, sample authors by hash and scale the counts. |

Sampling by author keeps each chosen author complete, so unique counts stay fair. Sampling by post would break the one-vote rule.

**System metrics:** I would track end-to-end freshness, lag per stage, checkpoint age, load per task, list age per region and read p99. A test tag posted by internal accounts measures freshness from end to end every minute.

**Quality metrics:** I would track time to detect labeled events, precision of the top 10 from human raters, share of trends later removed as spam, list churn per hour and the difference between stream and batch lists.

**Alerts:** An alert fires when p99 freshness passes 60 seconds for 5 minutes. Another fires when any large region has an empty list.

## **Follow-ups:**

1. **Late events:** The job uses the time when the post was created and does not wait for a watermark. A late post goes into its true bucket, where it has a lower weight. A post older than 24 hours is dropped from the live path, and the lake still records it. A timestamp in the future is set to the arrival time.
2. **Deletes and edits:** An edit is a delete of removed tags plus an add of new ones. The author state holds the two newest posts, so one delete can fall back to the older post. The hourly correction repairs rarer cases.
3. **Extraction quality:** The parser applies Unicode normalization and case folding, removes trailing punctuation, and rejects tags made only of digits. It skips `#` inside links and counts at most 10 tags per post. It keeps the most common spelling for display. A fixed test set in many languages guards every parser change.
4. **Variants of one topic:** `#WorldCup` and `#WorldCup2026` can fill two places. The merge step groups tags that share many authors and posts, and it shows the strongest one.
5. **Bots:** The four layers above apply. I would also keep the exact thresholds private and review tags that pass with a spread close to the gate.
6. **Regional trends:** Each vote updates one country key and the world key. The region comes from the post's location signal at posting time. A tag that trends in most countries appears in the world list, and a country list can prefer tags with a high local share. City lists add one more update per mention and need lower floors.
7. **Cache invalidation:** A published list never changes. The publisher writes a new version and then moves the latest pointer, so no reader sees half a list. Read servers refresh every 10 seconds with random jitter. Block entries travel on a separate push channel and are checked on every read, so a removal does not wait for the next version.
8. **Flapping:** A tag enters at a lift of 2.0 and leaves only after its lift stays below 1.5 for 5 minutes. This stops tags near the limit from appearing and disappearing.
9. **Personal trends:** I would keep the shared candidate list and rerank it for each user on the read path. Computing trends per user would multiply the state for little gain.

## **What a strong answer shows at each level:**

The report does not state a level. These bands are coaching guidance and not a Meta rubric.

- **E4:** The candidate draws a working stream pipeline with windows, a top-K step and a cache. The candidate explains why batch cannot reach 1 minute, and gives a reasonable score after a hint.
- **E5:** The candidate names novelty as the hard part without a hint. The candidate writes a score, tests it on an evergreen tag and a spam group, fixes the hot key, and gives a freshness budget that adds up.
- **E6 and above:** The candidate narrows the scope early and ties each choice to a cost. The candidate also covers how to measure trend quality, how to launch with replay and shadow lists, how to handle abuse and removals, and which parts other teams own.

**Common mistakes:**

- The candidate ranks by raw count and never defines a baseline.
- The candidate partitions by hashtag and forgets the hot key.
- The candidate counts posts and not people.
- The candidate names a sketch without saying what it approximates or why it is needed.
