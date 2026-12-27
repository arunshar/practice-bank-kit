# t032: Ad marketplace for publishers and ad providers, design answer

The source gives no scale. Every number here is an assumption made for practice, so say your own numbers aloud and confirm them.

**Main idea:** Split the system into a fast path and a money path. The fast path matches, runs the auction and answers in 200 ms. The money path records each impression in a durable log and settles it once. The two paths meet at one step: a win must reserve money before the ad is returned.

**A plan for a 60-minute round:** Spend 7 minutes on scope, 5 on numbers, 8 on the API and data, 10 on one request from page to charge, 25 on deep dives and 5 on failures and a summary.

**Clarify:**

| Question | Choice here |
|---|---|
| Is an ad provider an advertiser or another bidding system? | Both exist. Hosted providers store campaigns with us, and external providers answer live bid requests. |
| Which auction rule applies? | It is a sealed first-price auction with a publisher floor. |
| What does a provider pay for? | It pays for each ad that is shown. |
| How much overspend is allowed? | The bill never exceeds the budget. Our own loss stays below 0.1% of spend. |
| How fast must the answer be? | The p99 is 200 ms at our edge, and external providers get 100 ms of it. |
| How fresh must reports be? | Provider dashboards may lag by a few minutes. The final bill closes after a daily check. |
| What happens without a winner? | The page gets a house ad or an empty response. It never waits past the deadline. |

The quality targets are these:

- An ad failure never breaks or blocks the publisher's page.
- A durable impression report is never lost, and it is settled at most once.
- An unknown budget state stops spending. Underspend is safer than an unlimited overspend.
- A paused campaign stops winning within a few seconds.

**Scale:**

One day has 86,400 seconds, and the peak is 3 times the average.

| Quantity | Arithmetic | Result |
|---|---|---|
| Ad requests | 10B / 86,400, then x 3 | 116k/s average, about 350k/s peak |
| Wins that need a reservation | 350k x 60% | 210k/s peak |
| Impressions | 10B x 60% x 80% | 4.8B per day, 56k/s average, about 167k/s peak |
| Spend | 4.8B / 1,000 x $2 | $9.6M per day |
| External bid calls | 350k x 10 chosen providers | 3.5M/s peak |
| Bid request traffic | 3.5M x 1.5 KB | 5.3 GB/s, about 42 Gbps |
| Ad servers | 350k / 2.5k per server = 140, then x 1.5 to survive the loss of one of three regions | 210 |
| Campaign index | 1M campaigns x 2 KB | 2 GB, which fits in the memory of every ad server |
| Auction log | 10B x 500 B | 5 TB per day |
| Impression log | 4.8B x 300 B | 1.4 TB per day |
| Creative traffic | 4.8B x 100 KB | 480 TB per day, served by a content delivery network (CDN) |

The numbers lead to four conclusions:

- **Provider calls are the main load:** The system makes ten times more outgoing calls than it receives. Choosing whom to call matters more than any database choice.
- **The index needs no shards:** Each server keeps a full copy, so matching makes no network call.
- **Reservations are affordable:** Only wins reserve money. Bids do not. The budget service sees 210k reservations and 167k settlements per second at peak, or about 377k/s in total.
- **Budget shards:** I assume that one shard safely takes 20k operations per second. Each region has 377k / 3 = 126k/s. After the loss of one region it has 189k/s, which needs about 10 shards. I start with 16 per region.

**API:**

```text
Publisher page to marketplace
POST /v1/ads
  {placement_id, page_url, format, sizes, consent, request_id}
  -> 200 {auction_id, creative_url, click_url, impression_url}
  -> 204 when there is no ad

Marketplace to external provider, with a 100 ms limit
POST {provider_endpoint}
  {auction_id, placement, page_category, coarse_geo, device, floor_micros,
   currency, deadline_ms, user_token?}
  -> 200 {bid_micros_cpm, creative_id}
  -> 204 for no bid

Browser events
GET /v1/events/impression?t={signed_token}   -> 204
GET /v1/events/click?t={signed_token}        -> 302 to the landing page

Provider and publisher management
POST  /v1/campaigns              {targeting, bid_cpm, daily_budget, start, end}
PATCH /v1/campaigns/{id}         {status?, bid_cpm?, daily_budget?, expected_version}
PUT   /v1/placements/{id}        {floor_cpm, formats, blocked_categories}
GET   /v1/reports?group_by=...&from=...&to=...

Internal budget service
Reserve(budget_id, auction_id, amount_micros) -> RESERVED | NO_BUDGET
Settle(auction_id, budget_id, amount_micros)  -> CHARGED | UNBILLED | ALREADY_DONE
```

- Money is an integer number of micros, where one million micros is one dollar. A $3.10 CPM bid costs 3,100 micros per impression.
- The signed token holds the auction ID, placement, budget ID, region, price and win time. The region tells the settlement job which budget shard holds the reservation, even if the browser reports to another region. A browser cannot change the price without breaking the signature.
- The click redirect uses the approved landing page of the creative. It never takes a free URL from the request, so nobody can use it for phishing.
- `Reserve` and `Settle` use the auction ID and the budget ID together as the idempotency key, so a retry returns the first result. A runner-up has another budget ID, so its reservation is a separate record.

**Data model:**

| Record | Key | Main fields | Store |
|---|---|---|---|
| provider, campaign | campaign_id | provider_id, status, targeting, bid, daily budget, time zone, version | Relational database, the source of truth |
| placement | placement_id | publisher_id, formats, floor, blocked categories | Relational database |
| creative | creative_id | provider_id, review status, CDN path, landing page | Relational database, with files in object storage |
| budget | budget_id, day, region, bucket | allocated, reserved, charged | Budget service, in memory with a replicated log |
| reservation | auction_id, budget_id | amount, state, expires_at | Same shard as its budget |
| auction event | auction_id | placement, bids that were kept, winner, price, reason codes | Event log, then lake table |
| impression event | auction_id, type | token fields, received_at, fraud flags | Event log, then lake table |
| journal entry | batch_id, account_id, hour | debit or credit, amount, reason | Relational ledger, append-only |

- **Budget rule:** In every bucket, `reserved + charged <= allocated`. The sum of all allocations for a day never exceeds the daily budget.
- **Ledger size:** The ledger does not store one row per impression. It stores hourly totals per account. That is at most (1M campaigns + 100k publishers) x 24 = 26.4M rows per day, or about 306 per second. The lake keeps the detail rows behind each total.
- **Log sampling:** The auction log keeps the winner, the runner-up and reason counts. It keeps every losing bid for only 1% of auctions.

**Architecture:**

```text
 Publisher page
      | 1 ad request                          ^ 6 ad + signed URLs
      v                                       |
 +---------+    +--------------------------------------+   3 bid calls   +-----------+
 | Edge    |--->| Ad server                            |---------------->| External  |
 | (region)|    |  2 match in local index              |<----------------| providers |
 +---------+    |  4 auction: floor, rank, tie break   |  100 ms limit   +-----------+
                +--------------------------------------+
                   ^ index        | 5 reserve     | auction events
                   | updates      v               v
 +-----------+   +---------+  +----------+   +-----------+
 | Campaign  |-->| Index   |  | Budget   |   | Event log |<-- 7 impression, click
 | database  |   | builder |  | service  |   +-----------+    from event collectors
 +-----------+   +---------+  +----------+        |
       |                        ^      ^          v
       |  daily budgets         |      |     +-----------------+    +-----------+
       +--> Budget planner -----+      +-----| 8 settlement job|--->| Ledger    |
            (regions, pacing)                +-----------------+    +-----------+
                                                  |
                                                  v
                                       Lake tables: reports, fraud
                                       checks, daily reconciliation
```

One request moves through these steps:

1. The edge accepts the request and checks the placement and the consent flag.
2. The ad server finds matching hosted campaigns in local memory and picks external providers to call.
3. Hosted bids are computed while the external calls are in flight.
4. At the deadline, the auction drops late and invalid bids and ranks the rest.
5. The server reserves the winner's price. If the budget is empty, it tries the next bidder.
6. The page receives the creative URL and the signed event URLs. The CDN serves the file.
7. The browser reports the impression when the ad is shown. A collector checks the signature, writes the event to the log and then answers.
8. The settlement job turns the reservation into a charge, and it writes the result to the ledger pipeline.

The time budget adds up like this:

| Step | Time |
|---|---|
| Edge and checks | 10 ms |
| Placement and visitor lookup | 10 ms |
| Hosted matching (25 ms) and external bids (100 ms), in parallel | 100 ms |
| Auction | 5 ms |
| Reservation, with retries for runner-ups | 10 ms |
| Signing and response | 5 ms |
| Total | 140 ms, which leaves 60 ms for queues and slow requests |

**Deep dives:**

**1. Matching: find a short list quickly**

- **Index:** For each targeting value, such as country, device or page category, the index keeps a compressed set of campaign IDs. The server combines the sets for this request with AND and OR operations.
- **Filters:** It then removes campaigns that are paused, over budget, blocked by the publisher or without a creative of the right size.
- **Limit:** It keeps the best 500 candidates by bid and scores only those.
- **Updates:** The index builder reads the change log of the campaign database. It sends small updates to every ad server within a few seconds, and it publishes a full snapshot each hour for new servers. Each update carries a version, so an old update cannot replace a newer one.
- **Fast pause:** The budget service also receives the pause and refuses new reservations. A server with an old index therefore cannot keep spending.

**2. Bidding: call few providers and never wait for a slow one**

- **Choice of providers:** The server skips providers whose settings exclude the country, format or category. It ranks the rest by past bid rate and win value, and it calls about 10. A small random share of calls goes to other providers, so new ones get a chance.
- **Rate limits:** Each provider has an agreed number of requests per second. The limit is split between ad servers and refreshed every few seconds.
- **Deadline:** All calls share one absolute deadline. The auction starts when all answers are in or when the time is over. The server does not retry a bid call, because a retry would miss the deadline.
- **Isolation:** Each provider has its own connection pool and a cap on open calls. When its timeout rate is high, a circuit breaker sends it only a few test calls.
- **Checks:** A bid must be in the right currency, at or above the floor, and tied to a reviewed creative. An invalid bid is dropped with a reason code that the provider can see.

**3. Auction rule**

- The highest valid bid wins and pays its own bid. Equal bids are ordered by a hash of the auction ID and the provider ID, so ties are fair and can be replayed.
- First-price is easy to check, because a provider pays the number that it sent. A second-price rule needs providers to trust us, since we alone see the second bid.
- First-price has a real cost. Providers must guess how far to lower their bids, so we give them reports on win rates and prices.
- The rule sits behind one function that takes bids and a floor and returns a winner and a price. A change to second-price then affects no other part.

**4. Budget accounting: reserve, then settle**

This is the hardest part, because hundreds of servers spend from the same budget at once. A cached balance is not enough. If 210 servers all see the last dollar, they can all spend it.

1. **Reserve:** One shard owns each budget bucket and handles its operations in order. It adds the price to `reserved` only if `reserved + charged + price <= allocated`. It replicates the change to a second zone before it answers.
2. **Settle:** When the impression event arrives, the shard moves the amount from `reserved` to `charged`.
3. **Release:** If the settlement job has read 10 minutes past the win and found no impression, the shard gives the money back.
4. **Late event:** An impression can settle for up to 1 hour. If its reservation has ended, the shard tries to charge from the free budget. If there is none, the result is `UNBILLED`, and the marketplace pays the publisher.

The rule proves the billing promise. Charges never exceed allocations, and allocations never exceed the budget, so the bill never exceeds the budget.

- **Settled marks:** The shard remembers each settled auction ID for at least 1 hour, so a repeated event is harmless. One hour of peak wins is 210k x 3,600 = 756M marks. At 60 bytes each, they need 45 GB, or about 1 GB for each of the 48 shards. A mark is deleted only after the settlement job has read past that hour in the event log.
- **Several regions:** A global planner gives each region a part of the day's budget. A region asks for more as it spends, and the planner moves unused money. Reservations stay local, so they avoid the delay between regions.
- **Hot budgets:** A provider that wins 20% of auctions creates 42k reservations and about 33k settlements per second. That is 25k/s in each region, which is above one shard's limit. I split its regional allocation into 8 buckets and choose one by a hash of the auction ID. When little money is left, I merge the buckets so that small remainders are not stranded.
- **Empty budgets:** The shard publishes an "empty" flag to the ad servers. They drop the campaign from matching, so auctions do not waste time on it.

**5. Pacing**

- A budget of $100 at $2 CPM buys 50,000 impressions. Without pacing, a campaign with broad targeting can use them all in the first hour.
- The planner sets a target spend curve from the usual traffic shape in the provider's time zone.
- Each minute it compares real spend with the curve and changes the share of auctions that the campaign may enter. It limits the size of each change, so the share does not swing up and down.
- Pacing is a soft control, and it may be a minute late. The reservation is the hard limit.

**6. Events, billing and fraud**

- A collector answers only after the event is durable in the log. Browsers can still lose events, so the page script retries for a short time.
- Queues may deliver an event twice. The settle step makes the money effect happen once.
- The settlement job writes each result to an append-only lake table. An hourly batch adds balanced entries to the ledger: the provider is debited, and the publisher and the marketplace are credited. The batch ID is unique, so a rerun cannot post twice.
- Fast checks remove events with bad signatures, impossible timing or known bot addresses. Slower checks run daily and look for patterns by publisher and network.
- When fraud is found later, the ledger gets reversing entries. Nobody edits an old entry. Publishers are paid monthly, so most corrections happen before money leaves.
- A daily job recomputes charges from the raw events and compares them with the budget service and the ledger. A difference above a small limit blocks the invoice and alerts a person.

**Trade-offs:**

| Decision | Benefit | Cost |
|---|---|---|
| Reserve on every win | The bill cannot exceed the budget. | It adds a few milliseconds and a critical service. |
| Give each ad server a small spending lease | There is no network call for each win. | Small budgets are stranded. A $100 budget with a $0.10 lease on 210 servers locks up $21. |
| Count spend later from events | It is the simplest and fastest design. | Overspend grows with the delay. A budget that spends $10 per second overspends by $600 in one minute. |
| First-price auction | Providers can check what they paid. | Providers must learn to lower their bids. |
| Call 10 of 50 external providers | It cuts outgoing traffic by 80%. | Some auctions miss a higher bid. |
| Full index on every server | Matching needs no network call. | Every server applies every update, and the index must fit in memory. |
| Stop spending when the budget state is unknown | Loss is bounded. | Publishers lose income during the failure. |
| 10-minute reservation | Unshown ads free their money soon. | A slow page can create an unbilled impression. |

I would use leases only if reservations became the bottleneck, and only for very large budgets.

**Failure modes and monitoring:**

| Failure | What happens | Response |
|---|---|---|
| One external provider is slow | Its bids miss the deadline. | The circuit breaker cuts its traffic, and other bids still compete. |
| An ad server dies after a reservation | The page gets no ad. | The reservation ends after 10 minutes, and no charge is made. |
| `Reserve` times out | The server cannot tell if money is held. | It tries the next bidder. The unknown reservation expires if it exists. |
| A budget shard loses its leader | Its budgets cannot reserve for a few seconds. | The replica takes over with a higher epoch, so the old leader cannot write. Other shards continue. |
| The settlement job falls behind | Reservations end before their events settle. | Reservation expiry follows the job's progress in the log, so a delay holds money and does not free it early. |
| A region is lost | Its traffic moves to the other two. | Its allocation stays frozen until its log is settled. This can cause underspend, and it cannot cause overspend. |
| The event log is unavailable | Collectors cannot save events. | They buffer on local disk and answer with an error when it is full, so the page script retries. |
| The index stops updating | Servers match with old campaigns. | Servers raise an alert at 1 minute, and the budget service still blocks paused campaigns. |

The dashboards need these signals:

- **Serving:** Watch p50, p99, timeout rate, fill rate and errors, by region and publisher.
- **Bidding:** Watch bid rate, timeout rate and invalid bids for each provider.
- **Money:** Watch unbilled spend as a share of all spend, reserved money by age, and the gap between budget service, events and ledger.
- **Pipeline:** Watch the age of the oldest unsettled event and of the newest index update.
- **Business:** Watch income per 1,000 requests, and the ratio of impressions to wins. A sudden change in that ratio often means a broken page script or fake traffic.

Page a person when the p99 passes 200 ms, when unbilled spend passes 0.1%, or when reconciliation fails. Release a new auction rule to 1% of traffic first, and compare income, latency and complaints before the next step.

**Follow-ups:**

The source reports no follow-ups. These answers match the practice list in `question.md`.

1. **Auction type:** I choose first-price because outside providers can check the price. Second-price makes honest bidding simpler in one isolated auction, but floors and outside auctions weaken that benefit.
2. **Last dollar:** One shard owns each budget bucket and reserves in order. A cached balance is only a hint for matching.
3. **Failures:** Reservations are replicated across zones, and an unused one expires. A lost region's allocation stays frozen until its events settle.
4. **Hot key:** Split the regional allocation into buckets by a hash of the auction ID. Merge the buckets when the remaining money is small.
5. **Slow provider:** Use one absolute deadline, a separate connection pool, a cap on open calls and a circuit breaker.
6. **Even spending:** Compare spend with a target curve each minute, and adjust the share of auctions that the campaign enters.
7. **One charge:** Accept repeated events and make settlement idempotent by auction ID and budget ID. Ledger batches also have unique IDs.
8. **Pay per click:** Rank by click bid x predicted click rate x 1,000. A win now creates only a possible cost. Reserve the click price times the predicted click rate plus a margin, and stop early near the end of the budget. A click that finds no money left is unbilled, so the marketplace now carries the prediction risk.
9. **Frequency limit:** Keep a counter per visitor and campaign with an expiry time, stored in the region and keyed by visitor. Read it before matching and update it on impression. Small errors are acceptable. Without consent, use only a counter in the browser or skip the limit.
10. **Fake traffic:** Filter obvious cases before settlement and find patterns daily. Correct charges with reversing entries, and hold payment to suspicious publishers.
11. **Click model:** Start with a logistic regression on placement, creative and context features. Calibrate it, because its output becomes money in the ranking. Train on shown ads, add a small random share of traffic to reduce selection bias, and fall back to historical averages when the model times out.
12. **First quarter:** Build hosted campaigns, one region, first-price, reservations, signed events and the ledger. Add external providers next, and then add pacing and more regions. I keep the money path from the first day, because wrong bills are hard to repair later.

**What a strong answer shows at each level:**

The source shows no level. This section is a coaching estimate.

- **Mid level:** The candidate draws the request, auction, serving and event path. They set a timeout for providers and store budgets in a database. They need a hint to see that many servers can spend the same money.
- **Senior:** The candidate finds the shared budget problem without help and compares reservations, leases and delayed counting with numbers. They handle repeated and missing impressions, and they protect the page from slow providers.
- **Staff:** The candidate states the exact billing promise and proves it. They cover region loss, hot budgets, late settlement, reconciliation, fraud corrections and a safe release of a new auction rule. They also say who pays when the promise costs money.
