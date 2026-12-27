# u082 answer: Restaurant listing data flow for food delivery

**Short version:** Split the data by how fast it changes and by what it depends on. A slow index says which stores can deliver to a map cell. A small live-state record says what each store is like now. The list service joins the two in memory for each request. Changes therefore update one store record or one cell record, and no stored list has to be rebuilt.

**Plan for 45 minutes:** Spend 5 minutes on scope, 5 on arithmetic, 5 on the API and data, 8 on the diagram, 17 on the deep dives and 5 on failures. The report came from an SDE2 loop, and that candidate suspected that the design round caused the rejection. Lead the discussion and state a decision for each topic.

The report gives no figures. Every number here is an assumption or is computed from one.

**Clarify:**

| Question | Default if the interviewer leaves it open |
|---|---|
| Do we cover ordering and dispatch, or only the lists? | We cover only the home and search lists. |
| What does "nearby" mean? | The store's delivery area contains the address. |
| How fresh must each field be? | Status takes 5 s, fee inputs 30 s, time inputs 60 s and ratings 1 hour. |
| Is a stale list acceptable? | Yes, because checkout validates again. |
| Is showing a closed store worse than hiding an open one? | Yes, up to a point. We hide a store only when its status is truly uncertain. |
| Is ranking a learned model? | We start with a weighted rule behind a stable interface. |
| May the order change while the user scrolls? | No. Only the values on the cards change. |

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| List requests, average | 40M x 5 / 86,400 s | about 2,300 per second |
| List requests, peak | 2,315 x 5 | about 11,600 per second |
| Cells in one delivery area | pi x 8² = 201 km², and 201 / 0.737 km² per cell | about 273 cells |
| Store and cell pairs | 1M x 273 | 273M pairs |
| Stores that deliver to one cell | 273M / 500,000 active cells | about 550 on average |
| Live-state reads if done remotely | 11,600 x 550 | about 6.4M per second |
| Response traffic, peak | 11,600 x 20 KB | about 230 MB per second |

The cell size is H3 resolution 8, which averages about 0.737 km². The 500,000 active cells are an assumption, and a dense city cell may have 3,000 stores.

**Events after aggregation, at peak:**

| Event | Arithmetic | Rate |
|---|---|---|
| Orders that change kitchen load | 10M / 86,400 x 5 (peak) x 5 events | about 2,900 per second |
| Item stock changes | 1M x 20 per day / 86,400 x 5 | about 1,160 per second |
| Manual status changes | 1M x 4 per day / 86,400 x 5 | about 230 per second |
| Courier supply per cell | 500,000 / 15 s, and 10% changed enough to publish | about 3,300 per second |
| Fee multiplier per cell | 500,000 / 60 s, and 10% changed | about 830 per second |
| New ratings | 2M per day / 86,400 x 5 | about 115 per second |
| Total | | about 8,500 per second |

At 300 bytes each, this is about 2.6 MB per second.

**Memory for all regions together:**

- Live state takes 1M x 300 bytes = 300 MB.
- The index takes 273M pairs x 4 bytes = about 1.1 GB.
- Store cards take 1M x 1 KB = 1 GB.
- Cell-to-cell travel times take 500,000 x 273 x 2 bytes = about 273 MB for one time slice.
- The sum is about 2.7 GB.

**What the numbers say:**

- **The write side is small:** About 8,500 events per second is easy for a partitioned log.
- **The read fan-out is the problem:** A remote store would need 6.4 million reads per second, because each request touches about 550 stores.
- **The data fits in memory:** The whole data set is under 3 GB. Each list server can hold its region's copy, and the join becomes a local lookup.

**Servers:** If a request uses 10 ms of CPU, the peak needs 116 cores. At 50% target load that is 232 cores. We multiply by 1.5 so that two of three zones can carry the peak, which gives about 350 cores, or 22 machines with 16 cores. Regional placement will raise this number.

**API:**

```text
GET /v1/listings?lat=..&lng=..&surface=home|search&q=..&cuisine=thai
                &price=1,2&open_now=true&sort=recommended&limit=20&cursor=..
  -> { items: [ { store_id, name, image_key, cuisine, price_level, rating,
                  eta_min, eta_max, fee_estimate, status, state_as_of } ],
       next_cursor, list_id, degraded: false }

POST /v1/listings/refresh
  { list_id, store_ids: [.. up to 40 visible ..] }
  -> { changes: [ { store_id, status, eta_min, eta_max, fee_estimate, state_as_of } ],
       poll_after_s: 30 }

Internal event envelope
  { event_id, entity_id, field_group, version, event_time, payload }
```

- The server signs the cursor. It holds the `list_id`, the offset, a hash of the query, and an expiry.
- A cursor used with other filters gets a 400 response. An expired cursor gets a clear error code, and the client starts a new list.
- Exact coordinates are personal data. Access logs store only the cell. A production API may move the location into a POST body for the same reason.

**Data model:**

| Data | Store | Key | Contents |
|---|---|---|---|
| Catalog | Relational database, the source of truth | `store_id` | name, cuisines, price level, delivery polygon, weekly hours, time zone |
| Listing index | Versioned files loaded into memory | `cell -> store ids`, `cuisine -> store ids`, `term -> store ids` | sorted lists or bitmaps, with a flag for border cells |
| Store state | Compacted log, copied to a regional key-value store and to server memory | `(store_id, field_group)` | one group per owner, each with `version` and `event_time` |
| Cell state | Same | `(cell_id, field_group)` | courier wait, fee multiplier, `valid_until` |
| Travel time | Table per market | `(store cell, customer cell)` | minutes for the current time slice |
| List snapshot | Regional cache, 10 minutes | `list_id` | up to 200 ranked store ids and the query hash |

The field groups of a store are `availability`, `stock`, `load` and `rating`. Each group has its own version, because a different system owns each one. One shared version for the whole store would be wrong. A rating update could then block a status update that was produced earlier.

**Architecture:**

```text
WRITE PATH
 merchant   menu/stock   orders   courier supply   pricing   ratings
     |          |          |            |             |         |
     +----------+----------+-----+------+-------------+---------+
                                 |  outbox or change capture
                                 v
                    event log, keyed by store_id or cell_id
                                 |
                                 v
              stream processors (dedupe, version check, aggregate)
                                 |
                                 v
             compacted state log, one per region (the live state)
                    |                               |
                    v                               v
            regional key-value store        every list server's memory
            (restart and lookups)                   |
                                                    |
 catalog DB --> index builder --> index files ------+
                                                    |
READ PATH                                           v
 client --> gateway --> list service [ cell -> candidates -> filter ->
   ^        (auth,         |            live state -> score -> page ]
   |        limits)        |                        |
   |                       +--> ranker (deadline)   +--> snapshot cache
   +---- refresh for visible stores <---+

 checkout --> owner systems (final check of status, items and fee)
```

**A request, step by step:**

1. The gateway checks identity and rate limits, and routes to the region of the location.
2. The list service turns the coordinates into a cell.
3. It reads the list of stores that deliver to that cell. It then intersects this list with the cuisine and price lists, and with the text matches on a search page.
4. For stores flagged as border stores, it checks the exact delivery polygon.
5. It reads live state from memory and removes stores that are closed, paused or uncertain.
6. It computes the delivery time and fee estimate from their parts.
7. A cheap score keeps the best 200, and the ranker orders them.
8. It saves the ordered ids as a snapshot and returns 20 cards and a cursor.

**Latency budget at p95:** The gateway takes 15 ms, retrieval 20 ms, state and estimates 15 ms, ranking 60 ms, the snapshot write 10 ms and the response 20 ms. The sum is 140 ms, which leaves 60 ms of the 200 ms target.

**Deep dives:**

**1. Retrieval by delivery area:** There are two ways to use cells.

| Option | Write cost | Read cost |
|---|---|---|
| Index each store under its own cell | 1 entry per store | Read up to 273 cells, then test every store's area |
| Index each store under every cell it delivers to | about 273 entries per store | Read 1 cell |

I choose the second option. Delivery areas change rarely and lists are read constantly, so the work belongs on the write side. The index is only about 1.1 GB. It also answers the right question, because a close store across a river may not deliver while a farther one does.

- A cell that only partly lies in the area is still indexed, with a border flag. The exact polygon test runs only for those entries.
- Cuisine and price are static, so they belong in the index. Open status changes often, so it is a filter on live state.
- The regular schedule is static too. The server computes "open by schedule" from the hours and the time zone. Events carry only exceptions, such as a pause or an early close. This avoids a flood of events at the top of each hour.
- The builder publishes a new index version every few minutes. A server loads it beside the old one and then switches.

**2. Delivery time and fee depend on the customer:** A stored value for every store and cell would mean 273M rows. If supply changes refreshed them all every 30 seconds, we would write about 9.1 million rows per second. I store the parts and combine them at read time:

```text
eta = max(prep_time(store load), courier_wait(store cell))
      + travel_time(store cell, customer cell)

fee = base_fee(distance band) x multiplier(store cell)
```

The courier can travel to the store while the kitchen cooks, so the formula takes the larger of the two values. One change in a cell is now one write, and every later list sees it. The card shows a range, because this is a rough estimate.

**3. Version checks for late, duplicate and unordered events:**

```python
def apply(state, event):
    current = state.get((event.entity_id, event.field_group))
    if current is not None and event.version <= current.version:
        return False          # a duplicate or an older event
    state[(event.entity_id, event.field_group)] = event
    return True
```

- The owner system assigns the version inside the same transaction as its change. Wall clocks from different machines are not safe for this.
- An outbox table or change capture publishes the event. A direct write to both a database and a log can lose one of the two.
- Events carry the full new value, such as "closed". An event such as "add 1" would break when it is repeated.
- Kitchen load is a count, so it needs more care. The processor keeps the set of open order ids per store, and each order id has its own state version. A repeated or late order event then cannot change the count twice.
- A removed store stays as a deletion marker with its version. A late event can therefore not bring it back.
- Courier supply is a snapshot that expires. After `valid_until`, the server uses a typical wait for that hour.
- The processor writes accepted changes only to the compacted state log. The key-value store and the list servers both read that log and repeat the version check.

**4. How a change reaches a screen:** There are three groups of users.

- **New lists:** They use the updated memory at once.
- **Next pages:** The order comes from the snapshot, but the status, time and fee are read again.
- **Open screens:** The client calls refresh for its visible stores every 30 seconds while the app is in front. The reply holds only changed stores. The client updates the card in place, and it marks a closed store without moving the others.

If a user spends 30 seconds on a page, then 11,600 x 30 = about 348,000 screens are open at peak. Polling every 30 seconds adds about 11,600 small calls per second. Each call is at most 40 memory lookups, so it is cheap. A push channel would hold about 348,000 connections. I would add push only if the product needs changes within a few seconds.

**5. Cursor pagination:** An offset into a freshly ranked list repeats or skips stores when scores move. The snapshot fixes the order.

- Page 2 starts at the saved position, reads live state, skips closed stores and continues until it has 20.
- The new cursor stores the position of the last id examined, so skipped stores are not read again.
- If half of the requests are first pages, we hold 5,800 x 600 s x 1.6 KB = about 5.6 GB of snapshots. That fits a small cache cluster.
- If a snapshot is lost, the service ranks again from the start. The client drops ids that it has already shown.
- When the 200 ids run out, the service ranks the next group and excludes the ids in the snapshot.

**6. Caching:** We cache candidate ids and never a personalized list.

- The key is `(cell, filter set, index version)`, and the time to live is 60 seconds.
- An average cell gets 11,600 / 500,000 x 60 = about 1.4 requests per minute. The expected hit rate is about 1.4 / 2.4 = 58% before we split by filter. The cache therefore helps crowded cells, and the index must be fast without it.
- The key holds no live state, so a status change never needs to clear the cache.
- For signed-out users with default filters, we may cache the first page of ids for 10 seconds.
- Images and logos come from a content delivery network.

**7. Crowded areas:**

- A stadium makes one cell popular. Every server in the region holds that cell in memory, so there is no single hot key.
- When many requests miss the cache together, one computes and the others wait for it.
- A dense cell can have 3,000 stores. The cheap score cuts them to 200 before the ranker runs.
- On the write side, keys by `store_id` spread well. A busy store has perhaps a few events per second. The processor merges updates to the same store within one second. A closing event skips this delay.
- The gateway limits each user, and the service sheds refresh calls before it sheds new lists.

**8. Ranking:** The baseline score is transparent:

```text
score = w1 * relevance + w2 * smoothed_rating - w3 * eta - w4 * fee + w5 * promotion
```

The smoothed rating pulls a store with few reviews toward the market average, so one five-star review does not win. Paid placement must be labeled. The rule set has a version that is logged with each list, because we need it for experiments. The learned version is question u084.

**Trade-offs:**

| Choice | Alternative | Why I choose it |
|---|---|---|
| Live state in every list server | Remote key-value reads per request | It removes 6.4M remote reads per second. The cost is slower startup and small differences between servers. |
| Combine parts at read time | Store finished time and fee per pair | It needs a few thousand writes per second. The cost is some CPU per request. |
| Snapshot of ranked ids | A cursor with the last score | The order stays stable. The cost is about 5.6 GB of cache. |
| Polling for open screens | Push over long connections | It is simpler and easy to slow down under load. The cost is up to 30 seconds of delay. |
| Filter status after retrieval | Put status in the index | The index stays calm. The cost is that some candidates are thrown away. |
| Eventual consistency with a check at checkout | Strong consistency on the list | The list stays fast and available. The cost is a rare rejection at checkout. |

Two servers can apply the same event at slightly different times, so a refresh may flip a value. Routing a user to the same server when possible makes this rare.

**When I would use a search engine:** An engine with geographic and text support is the faster first version, and many teams already run one. I would start there with static fields only and keep live state outside it. Status changes sent through the engine would cause constant reindexing.

**Failure modes and monitoring:**

| Failure | Behavior |
|---|---|
| Ranker is slow or down | A 60 ms deadline expires, and we use the baseline score. The response sets `degraded`. |
| Event log lags | Servers continue with the last state. Each group has an age limit that decides what to show. |
| Availability is unconfirmed for over 5 minutes | Hide the store if its owner feed or tablet heartbeat is lost. No change event alone is not a sign of failure. |
| Courier or fee data expires | Show a wider time range and the standard fee estimate. |
| Snapshot cache is down | Rank again for each page, and let the client drop repeats. |
| A list server restarts | It loads a state snapshot and reads the log to the end. It takes traffic only after it has caught up. |
| Catalog database is down | Lists continue from the last index. New stores wait. |
| A region is down | Traffic moves to a neighbor region that keeps a copy of the state log and index. Checkout still validates. |
| A processor writes wrong values | Stop it, fix it, rebuild into a new state log from source events and owner snapshots, compare, and then switch readers. |

A quiet store and a broken feed look the same if we only watch the time of the last change. Each source therefore sends a heartbeat, and the age limit uses the heartbeat.

**Metrics:**

- **Service:** We track latency, error rate and empty-list rate by surface and region.
- **Freshness:** We track the time from the event to its use in server memory, for each field group and at p50 and p99.
- **Correctness:** We track the share of checkouts rejected because the store was closed or an item was gone. We also compare a sample of shown stores with the owner systems.
- **Pipeline:** We track log lag, dropped stale events, dead-letter count and processor restarts.
- **Load:** We track candidates per request, cache hit rate and requests per cell.
- **Business:** We track list-to-store clicks and orders, and the gap between shown and actual delivery time.

**Alerts:**

- Page the on-call engineer when p99 latency is above 400 ms for 5 minutes.
- Page when status freshness at p99 is above 30 seconds for 5 minutes, which is six times the target.
- Page when the empty-list rate in a market is three times its usual value for that hour.
- Page when closed-store rejections at checkout double against the same hour last week.
- Open a ticket when the sampled comparison finds more than 0.1% wrong status.

A nightly job compares the live state with the owner systems and repairs differences. A rising number of repairs means that events are being lost.

**Follow-ups:**

1. **Which components does a request pass through?** It goes through the gateway, the list service and the ranker. Live state is joined inside the list service, after retrieval and before ranking.
2. **How do you retrieve and filter?** One cell lookup gives the stores that deliver there. Cuisine and price are intersections in the index, and open status is a check on live state.
3. **How do changes spread?** One event updates one store or cell record. New lists use it at once, and open screens fetch only changed cards.
4. **How do cache, cursor, fallback and consistency behave?** The cache holds candidate ids, the cursor points into a fixed order, and fallbacks are chosen per field. Lists may be seconds old, and checkout is final.
5. **What about load, hotspots and bad events?** Servers hold regional data in memory, so load spreads over all of them. Versions reject duplicates and late events. Each dependency has a deadline and a cheaper substitute.
6. **What are the interfaces and alerts?** They are in the sections above. The two numbers to remember are 11,600 lists per second and 8,500 events per second.
7. **Why not store every pair?** There are 273M pairs, and refreshing them every 30 seconds needs about 9.1M writes per second. The parts need only a few thousand.
8. **What if a chain changes 10,000 stores?** The menu service publishes them on a separate bulk topic with a rate limit. At 1,000 per second they finish in 10 seconds, and urgent status events are not delayed.
9. **Is a different fee at checkout a bug?** A small gap is expected, because the list shows an estimate. We measure the gap and alert when it grows. If the product wants a promise, pricing can sign a quote with an expiry when the user opens the store.
10. **How do you repair wrong state?** Rebuild into a new state log and compare it with the owners before the switch. Fixing records in place could mix good and bad values.
11. **How do you know that a shown store was open?** Log the `store_id`, the state version and the time for each shown card. Join a sample with the owner's status history.
12. **What changes at ten times the traffic?** 116,000 lists per second need about 220 machines, and the design still holds. I would split servers by group of markets, and move signed-out first pages closer to users.

**What a strong answer shows at each level:**

- **SDE II:** The candidate draws separate read and write paths, uses a geographic index, and keeps changing fields out of it. The arithmetic is present, the cursor is stable, and duplicate events are handled when asked.
- **Senior:** The candidate finds the read fan-out without help and sees that time and fee depend on the customer. Versions exist per owner, each field has a freshness target and a fallback, and checkout is the final check.
- **Staff:** The candidate also plans the rebuild, the comparison with owner systems and the rollout from an existing search engine. The cost of a wrong "open" is weighed against a hidden store, and ownership of each event contract is clear.

**Common mistakes:** Candidates store the open flag in a slowly refreshed index. They cache whole lists and then cannot clear them. They use a timestamp as the version. They spend the round on ordering and dispatch, which this prompt does not ask for.
