# d033 answer: Live top ten restaurants over the past hour

**Short version:** Keep exact counts. Spread events by event ID, remove repeats, and add them up into small per-second counts. Send those partial counts to one owner per restaurant, which keeps 3,600 one-second buckets and a running total. Merge the top ten of every owner and push the result to screens. The numbers below show that exact counting is cheap at this scale, so a sketch would add error to save memory that we do not need.

## **Clarify:**

I would ask these questions before drawing, and I would continue with the stated default if the interviewer has no preference.

| Question | Default |
|---|---|
| How many order events arrive per second? | 10 million per day, with a design target of 5,000 per second |
| How fresh must the board be? | About one second in normal operation |
| Is the window sliding or fixed? | It slides, and membership is right to within about two seconds |
| Are exact counts needed? | They are not required, but I choose them because they are cheap |
| What counts as an order? | An order counts once, when it is placed and payment is authorized |
| Is a chain one restaurant? | Each location ranks separately |
| How late can an event be? | It counts while its event time is inside the live hour |
| Is history needed? | It is optional, at one-minute resolution |

**Out of scope:** I leave out personal ranking, search and the order service itself.

## **Scale:**

All inputs here are assumptions.

- **Average rate:** 10,000,000 / 86,400 is about 116 events per second.
- **Peak rate:** A dinner peak of six times the average is about 700 per second. The 5,000 per second target leaves about seven times that peak.
- **Events in the window:** 5,000 x 3,600 = 18 million at the target.
- **Exact count state:** The number of (restaurant, second) pairs can never exceed the number of events. At 40 bytes each, 18 million pairs take at most 720 MB. Across 16 workers, that is 45 MB each.
- **Repeat-removal state:** 18 million event IDs at 60 bytes take about 1.1 GB, or about 68 MB on each of 16 workers.
- **Log traffic:** 5,000 events x 1 KB = 5 MB per second. The average day adds 10 GB, so seven days take 70 GB before replication.
- **Read side:** 100,000 screens x 1 KB x 1 update per second = 100 MB per second in the worst case. Ten API nodes would hold 10,000 connections each.

The write path is small. The hard parts are correct expiry, repeats, skew and recovery.

**Freshness budget:**

| Step | Time |
|---|---|
| Order commit to event log | 200 ms |
| First-stage flush | 200 ms |
| Second-stage tick | 250 ms |
| Final merge | 100 ms |
| Store and push to the screen | 150 ms |
| Total | 900 ms |

These are targets that I would check with a load test.

## **API:**

```
GET /v1/leaderboards/top-restaurants?scope=global
GET /v1/leaderboards/top-restaurants?scope=city&city_id=123
GET /v1/leaderboards/top-restaurants?scope=global&as_of=2026-08-16T19:00:00Z   (history)
GET /v1/leaderboards/top-restaurants/stream?scope=global                       (server-sent events)

200 OK
{
  "scope": "global",
  "window_seconds": 3600,
  "as_of": "2026-08-16T19:00:07Z",
  "version": 88121,
  "stale": false,
  "entries": [{"rank": 1, "restaurant_id": "r42", "name": "...", "orders": 512}]
}
```

- The stream sends the whole list of ten each time it changes. A client can miss a message and still be right after the next one.
- The client ignores a version lower than the one it already shows.
- The plain GET is the fallback when a stream cannot stay open.
- `as_of` tells the reader how old the data is. The screen can then show a delay honestly.

The internal event has this shape:

```
OrderPlaced { event_id, order_id, restaurant_id, city_id, event_time }
```

The order service writes the event to an outbox table in the same transaction as the order. A relay then publishes it. The relay can publish twice after a crash, but it cannot lose an order that was committed.

## **Data model:**

| Data | Key | Value | Kept for |
|---|---|---|---|
| Event log | order_id picks the partition | OrderPlaced | 7 days |
| Seen events (stage 1) | event_id | event_time | Until event_time leaves the window |
| Buckets (stage 2) | (event second, city, restaurant) | count | One hour |
| Totals (stage 2) | (city, restaurant) | sum of its live buckets | While above zero |
| Snapshot | scope, such as `global` or `city:123` | ten entries, as_of, version | Overwritten |
| History | (minute, city, restaurant) | count | 1 year |
| Late events | (minute, city, restaurant) | a mark that this minute needs a recount | Until the recount is done |

History has at most one row per event, so it adds at most 10 million rows per day. At 30 bytes each, that is about 300 MB per day, or about 110 GB per year. A column store on object storage fits it.

## **Architecture:**

```
 Order service
   | order + outbox row in one transaction
   v
 Relay --> Event log (replicated, 7 days, replayable)
              |
              v  key by event_id
      +------------------------------+
      | Stage 1: 16 tasks            |
      | remove repeats               |--> too late --> late events --+
      | add up per (restaurant, sec) |                               |
      +------------------------------+                               |
              |  key by (city, restaurant), partial counts           |
              v                                                      v
      +------------------------------+     per-minute counts   +-----------+
      | Stage 2: 16 tasks            |------------------------>| History   |
      | 1-second buckets + totals    |                         | store     |
      | expiry, local top 10         |                         +-----------+
      +------------------------------+                               |
              |  top 10 of each task                                 |
              v                                                      |
      +------------------------------+                               |
      | Merge: global, or per city   |                               |
      +------------------------------+                               |
              |  versioned snapshot                                  |
              v                                                      v
      Snapshot store --> API nodes (copy in memory) --> screens (push or GET)

 Checkpoints: log offsets + stage 1 + stage 2 + merge state --> object storage
```

**Normal path:** An order is committed and reaches the log. Stage 1 checks its ID and adds one to a partial count. Stage 2 adds the partial count to the right second and to the restaurant's total. Four times per second, each stage 2 task sends its top ten to the merge step, which writes one new snapshot.

I would run both stages and the merge as one job on a stream processor such as Apache Flink, because it already offers keyed state, event time and consistent checkpoints.

## **Deep dives:**

### 1. The moving hour

Each stage 2 task keeps two structures:

- `buckets[second][restaurant]` holds the count for one second of event time.
- `total[restaurant]` holds the sum of all live buckets for that restaurant.

```python
# buckets and total are default dictionaries that start at zero
def on_partial(second, restaurant, n):
    if second <= clock - 3600:
        send_to_late_events(second, restaurant, n)
        return
    buckets[second][restaurant] += n
    total[restaurant] += n

def on_clock(new_clock):
    global clock
    for second in range(clock - 3600 + 1, new_clock - 3600 + 1):
        for restaurant, n in buckets.pop(second, {}).items():
            total[restaurant] -= n
            if total[restaurant] == 0:
                del total[restaurant]
    clock = new_clock
```

**Update cost:** An arrival costs O(1). Each (second, restaurant) entry is created once and removed once, so expiry is also O(1) per entry when averaged over time. Nothing ever adds up 3,600 buckets.

**Choosing the bucket width:**

| Choice | Extra time an event can stay | Share of the hour | Comment |
|---|---|---|---|
| One minute | Up to 60 s | 1.7% | It is simple and cheap, and it is a fair first version. |
| One second | Up to 1 s | 0.03% | I choose this. Sparse storage bounds the entries by the event count. |
| Queue of single events | None from bucketing | 0% | It is exact, but it stores every event separately. |

A screen that refreshes every second can still use minute buckets. In that case, the picture is fresh but the window is up to a minute too long. The 1.7% figure also assumes a steady rate. If a restaurant had a burst in the oldest minute, the error for that restaurant is larger.

**The clock:** Event time moves the clock. Each source partition reports its newest event time minus one second, and the job uses the lowest value. New events are counted as soon as they arrive, and the clock only decides when old buckets leave. The one-second bucket and the one-second delay together make the window about two seconds too long at most in normal operation.

Two cases need care:

- **Quiet partition:** A partition with no traffic would hold the clock back. I mark it idle after a few seconds, or the relay sends a heartbeat.
- **Bad timestamp:** An event from the future would push the clock ahead and expire good data. I set aside any event more than five seconds ahead of the server's clock and raise an alert.

### 2. Finding the top ten

A heap that keeps only ten restaurants is wrong here, because counts also go down. When a leader's old orders expire, the eleventh restaurant may move up, and a ten-item heap has already forgotten it.

Each stage 2 task therefore keeps the total of every active restaurant. With 600,000 restaurants on 16 tasks, a task holds about 37,500 totals. A full scan with a ten-item heap four times per second reads 150,000 totals per second, which is cheap. If the number of keys grows a lot, I would replace the scan with an ordered index, which costs O(log n) per change.

**Why the merge is exact:** Each restaurant's full total lives on one stage 2 task. If a restaurant is in the global top ten, fewer than ten restaurants beat it anywhere. So fewer than ten beat it on its own task, and it must be in that task's top ten. Merging 16 lists of ten therefore gives the correct answer.

This argument fails for partial counts. A restaurant split over many workers could be eleventh on each of them and still be first in total. The parts must be added before anyone picks a top ten.

### 3. Busy restaurants

If raw events were keyed by restaurant, one task would receive every event of the busiest restaurant. I key stage 1 by event ID, which gives three benefits:

- The events of a busy restaurant spread evenly over all 16 tasks. No list of hot restaurants is needed.
- Both copies of a repeated event reach the same task, so the repeat check stays local.
- Each task sends a sum, so stage 2 receives few messages for a busy restaurant.

Stage 1 flushes five times per second. For any one second of event time, a restaurant sends stage 2 about 16 x 5 = 80 partial counts at most per second. That limit holds at 100 orders per second and at 100,000. Late events for other seconds add a few more.

**Alternative:** I could key by restaurant plus a random salt, and only for known hot restaurants. This moves less data for quiet restaurants. However, it needs hot-key detection. A random salt also breaks the repeat check, because two copies can land on different workers. If I used a salt, I would compute it from the event ID.

### 4. Exact counts or a sketch

A Count-Min Sketch is a small table of counters that many keys share. Its estimate is never too low when counts only grow, because a collision can only add to a counter. With high probability, the extra is at most epsilon x N, where N is the number of events in the window.

| Option | Size | Error bound at N = 18 million |
|---|---|---|
| Exact sparse buckets | At most 720 MB | None |
| Sketch, epsilon = 0.0001, 5 rows | 27,183 x 5 x 4 bytes = 0.54 MB per bucket | Up to 1,800 orders too high |
| Sketch, epsilon = 0.000001, 5 rows | 2,718,282 x 5 x 4 bytes = 54 MB per bucket | Up to 18 orders too high |

An error of 1,800 orders could hide the real ranking completely, because a single location may only take a few hundred orders in an hour. The tighter sketch needs one table per bucket. With 61 minute buckets, it takes about 3.3 GB, which is more than the exact counts.

The sketch has two more limits:

- It cannot list the top restaurants. It needs a bounded set of candidates next to it, such as the one that the Space-Saving algorithm keeps.
- Expiry needs one sketch per bucket, so that an old bucket can be subtracted. Plain sketches allow this. The more accurate "conservative update" version does not.

I would use a sketch when there are far more distinct keys, such as search phrases, and when the leaders hold a large share of all events. **The cost of a wrong count:** The upward bias is not equal for every key, so two close restaurants can swap places. That is acceptable for a fun board. It is not acceptable if the rank gives a restaurant money or promotion.

### 5. Late and repeated events

**Repeated events:** Stage 1 stores each event ID until its event time leaves the hour. A copy that arrives later is outside the window as well, so the lateness rule rejects it. This is why the ID store needs only one hour of data. The history needs more care, because the first copy may already be in it and its ID is no longer stored. The late path therefore never adds to the history directly. It marks the affected minute, and a batch job recounts that minute from the seven-day log by distinct event ID.

A Bloom filter would use less memory, but its mistakes go the other way. It sometimes calls a new event a repeat, so the count becomes too low. At about 1.1 GB, the exact ID set is affordable.

**Late events:** The policy depends on how late the event is.

| Event | Action |
|---|---|
| Its event time is inside the live hour | Add it to its own second. The board corrects itself on the next tick. |
| Its event time is older than the live hour | Keep it out of the live board. Send it to the late events, and recount its minute in the history. |

An event that is 20 minutes late still counts for the remaining 40 minutes. It is never added to the current second, because it would then stay 20 minutes too long.

### 6. Recovery and replay

The job takes a consistent checkpoint every 10 seconds. It holds the log offsets, the seen event IDs, the buckets, the totals and the clock, all from the same logical moment. Only changes are uploaded. At the target rate, that is about 50,000 events x 100 bytes = 5 MB per checkpoint.

**When a worker dies:**

1. The job stops and loads the last complete checkpoint on healthy workers.
2. It returns to the saved offsets and reads the log again.
3. Seen IDs and counts roll back together, so replayed events are counted once in the state.
4. The clock follows event time. The replay therefore expires the same buckets that the first run expired.
5. The snapshot write replaces the whole list, so writing it again does no harm.

**Time to recover:** Suppose the restart takes 30 seconds and the checkpoint was 10 seconds old. The job is then 40 seconds behind, which is 200,000 events. If it can process 50,000 per second while 5,000 more arrive, it catches up in 200,000 / 45,000, or about 4.4 seconds. The board stays visible during this time with its old `as_of`, and it is marked stale.

**If every checkpoint is lost:** The job starts with empty state and reads the log from about 65 minutes ago. An event cannot reach the log before it happens, so this range holds every event of the live hour. The extra five minutes cover clock differences. That is about 19.5 million events, and 5,000 more arrive each second. At 50,000 per second, the job catches up in 19.5 million / 45,000, or about 7.2 minutes. The job does not publish until it has caught up, because a half-filled window would show a wrong ranking.

**After a bug in the code:** I would start a second job from an old offset with its own output key, compare the two boards, and then switch the reader.

**Two writers:** An old worker that wakes up late could overwrite a newer snapshot. Each restart gets a higher epoch number. The store accepts a write only if its (epoch, version) pair is higher than the stored one. The public version combines both numbers, so it never goes backward.

### 7. Serving

Each API node subscribes to snapshot changes and keeps the lists in memory. A viewer's request never reaches the stream processor. If the snapshot store fails, API nodes serve their last copy and mark it stale. Restaurant names come from a separate cache, so a name change does not touch the counting path.

## **Trade-offs:**

| Decision | Chosen | Alternative | Reason |
|---|---|---|---|
| Counter | Exact | Count-Min Sketch with candidates | Exact state is at most 720 MB, and it can list its own keys. |
| Bucket width | One second | One minute | The window error falls from 60 seconds to 1 second at little cost. |
| First key | Event ID | Restaurant | It spreads busy restaurants and keeps the repeat check local. It costs one more shuffle. |
| Clock | Event time | Wall clock | Replay gives the right window. Idle partitions need extra handling. |
| Early results | Show now, correct later | Wait for late events | The board stays fresh, but a rank may change when a late event arrives. |
| Delivery | Push the full list | Send differences | The list is about 1 KB, and a lost message repairs itself. |
| Engine | Stream processor | Redis sorted sets with a cron job | Redis is quicker to build, but we would have to write repeat removal, expiry and replay ourselves. |

**A smaller first version:** At 700 events per second, one process with a standby could do the counting in memory. It could rebuild from the log after a crash. I would say this in the interview and then explain that partitions buy faster recovery and room to grow.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| A worker crashes | The board stops moving for under a minute | Restore the checkpoint, replay, and show the stale mark |
| The relay falls behind | Counts look low and the clock slows down | Alert on the age of the oldest outbox row |
| One stage 2 task is slow | Some restaurants have old totals | Publish the lowest task clock as `as_of`, and alert on the gap |
| Wrong clock in a producer | Early expiry or rejected events | Set aside future events and alert on their number |
| Flood of repeats | More load, but the same counts | Alert on the repeat rate and find the producer |
| The log is unavailable | No new input | Events wait in the outbox, and orders continue |
| Checkpoints fail | The next recovery takes longer | Alert after three failures in a row |
| The snapshot store fails | No new snapshots | API nodes serve the copy in memory |

**Main service targets:** The age of the board is under 2 seconds for 99% of minutes. The GET endpoint answers in under 100 ms at p99. Both are proposed targets.

**Signals to watch:** I would chart board age, log lag, clock gap between tasks, late rate, repeat rate, checkpoint time and the busiest-to-average load ratio per task.

**Correctness check:** Every few minutes, a batch job recounts one past hour from the log and compares it with the per-minute history. A second check compares a stored live snapshot with the same recount. Small differences from late events are expected. A sudden jump means a bug.

**Abuse:** A restaurant could place fake orders to climb the board. Counting only orders with authorized payment raises the cost of this. A fraud service can also send a list of restaurants to hide.

## **Follow-ups:**

**1. A top ten for each city:** The counting key becomes city plus restaurant, and it already has that form in stage 2. Each task keeps a local top ten per city. The merge step is keyed by city and writes one snapshot for each. I do not key stage 2 by city alone, because a large city would overload one task.

- A task sends a city's list only when it changes. Otherwise, 16 tasks x 5,000 cities x 4 ticks would send 320,000 lists per second.
- The snapshots need only 5,000 x 1 KB = 5 MB.
- With one city per location, the global top ten can be built from the city lists. Any global leader is also a leader in its own city.
- If chains are ranked as one restaurant, a chain appears in many cities. The city lists then cannot give the global answer, and the global totals need their own counting step.
- The user's city comes from the delivery address in the request. A small city may show fewer than ten entries.

**2. Late or repeated events:** An event ID is stored for the hour in which it can matter, so a repeat changes nothing. A late event goes into the second in which it happened. Once it is older than the hour, it changes only the history.

**3. Recovery of the stream processor:** The job restores offsets, IDs and counts from one checkpoint and replays the log. The state counts each event once, and the output is safe to write again.

**4. Past periods:** Stage 2 writes per-minute counts to the history store. A query for a past hour adds 60 minute rows per restaurant and sorts the sums. I would also store the global snapshot once per minute, which is 1,440 x 1 KB, or about 1.4 MB per day. A stored snapshot shows what people saw at the time. A recount also includes the events that came later.

**5. Likely extra question, cancellations:** I would publish an OrderCancelled event with its own ID, the original event time and the restaurant. Stage 1 sends minus one to the original second. That bucket then expires with the correct net count. A cancellation can arrive before its order, so a total may dip for a moment, and the display must not show a negative count.

**6. Likely extra question, ten times the traffic:** At 50,000 events per second, counts need at most 7.2 GB and event IDs need about 11 GB. More tasks handle this, and the design stays the same. I would reconsider a sketch only if the number of distinct keys grew far beyond the number of restaurants.

## **What a strong answer shows at each level:**

The report has no level tag, so this table is my own coaching guide.

| Level | What the interviewer should hear |
|---|---|
| Mid-level (E4) | You ask about rate, freshness and window type. You draw log, counter, store and API. You use minute buckets with a running total and explain expiry. You remove repeats by event ID. |
| Senior (E5) | You do the memory arithmetic and choose exact counts because of it. You split busy keys and add the parts before ranking. You explain why a ten-item heap fails when counts fall. You separate event time from arrival time and walk through a recovery. |
| Staff (E6) | You notice that a fresh screen does not mean an accurate window. You prove when merging local lists is exact. You keep the repeat check correct when keys are split. You plan full rebuilds, fencing, correctness checks and a smaller first version, and you tie the error budget to how the board is used. |

**Common mistakes:**

- The candidate chooses a sketch because it sounds advanced and never computes the exact size.
- The candidate says that a sketch returns the top ten by itself.
- The candidate salts a busy key and then merges local top tens of partial counts.
- The candidate expires data by wall clock, which gives a wrong window during replay.
- The candidate says "exactly once" and does not say where it holds. Here it holds for the state, and the output is safe to repeat.

**Suggested use of 75 minutes:** Spend 8 minutes on questions, 7 on scale, 5 on the API and data, and 15 on the diagram. Then spend 30 on the window, busy keys and recovery, and keep 10 for follow-ups. The listing gives no length for this question, but other engineer design rounds in the bank last 75 minutes.
