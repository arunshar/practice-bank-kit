# k020: Page with real-time asset prices, design answer

**Short version:** Price updates go through a durable log into an aggregator, which keeps the latest state for each asset. Every WebSocket gateway holds the latest price of every asset in memory. Once per second, a gateway sends each browser only the visible rows that changed. The brokerage system is separate, and it issues its own quotes.

**Clarify:**

I would ask these questions in the first five minutes and state my default for each one.

| Question | Default |
|---|---|
| What does real time mean here? | Under 2 seconds from source to screen for 95% of updates. Each row changes at most once per second. |
| Must the user see every trade? | No. The latest value is enough, so we may skip values in between. |
| Which assets does a browser follow? | Only the rows on screen and a few rows around them. |
| Which price do we show? | Our own exchange's last trade, or a vendor price for assets that we do not trade. |
| Can users trade on this page? | A button opens the brokerage flow. Orders and balances are outside this system. |
| What do we show in a failure? | The last known price with its time and a "delayed" mark. |

**Functional needs:** The page lists, sorts, filters and searches assets. It shows live price, 24-hour change, 24-hour volume and a small 24-hour line.

**Quality needs:** The page must stay up during market spikes, because users visit most when prices move. We choose availability over strict agreement between users. The one strict rule is that a row never goes back to an older update.

**Scale:**

All inputs are my assumptions, and I would confirm them with the interviewer.

| Quantity | Arithmetic | Result |
|---|---|---|
| Average input | 500 x 40 + 19,500 / 10 | about 22,000 updates/s |
| Peak input | 500 x 200 + 1,950 | about 102,000 updates/s |
| Peak log traffic | 102,000 x 200 bytes | about 20 MB/s |
| Log storage | 22,000 x 200 bytes x 86,400 s x 3 days x 3 copies | about 3.4 TB |
| New sessions | 1,000,000 browsers / 300 s average visit | about 3,300 page loads/s |
| One-minute candles | 20,000 x 1,440 x 48 bytes | about 1.4 GB/day |

The difficult part is the output side. One compact update takes about 40 bytes: asset ID (4), price (8), change (4), volume (8), sequence (8) and time (8). The status fits in spare bits of the asset ID.

| Output plan | Per browser | One million browsers |
|---|---|---|
| Send every update at peak, all 30 rows heavily traded | 30 rows x 200/s x 40 bytes = 240 KB/s | 240 GB/s, or 1.9 Tbit/s |
| Send changed rows once per second | 15 rows x 40 bytes + 100 bytes of overhead = 700 bytes/s | 700 MB/s, or 5.6 Gbit/s |

The second plan assumes that half of the visible rows change each second. It cuts traffic by about 340 times, and the user sees no useful difference. This number decides the design.

**Gateway count:** We run 36 gateways over three zones and cap each at 50,000 connections. Each one normally holds about 28,000. If a zone fails, 24 remain with about 42,000 each, which is still under the cap. Each gateway then sends about 233 Mbit/s. At 20 KB of memory per connection, 42,000 connections need about 0.8 GB.

**API:**

The first page load uses HTTP, so a CDN can cache it for one second.

```text
GET /v1/assets?sort=market_cap&filter=tradable&limit=50&cursor=...
  -> { "rank_version": 8812, "next_cursor": "...",
       "items": [ { "id": 1, "symbol": "BTC", "name": "Bitcoin",
                    "price": "64000.12", "change_24h": "0.0350",
                    "volume_24h": "...", "seq": "57", "as_of": "...",
                    "status": "live", "line_24h": [...] } ] }

GET /v1/assets/{id}/candles?interval=1m&from=...&to=...
```

The live channel uses WebSocket. The messages are shown as JSON here, and production uses a compact binary form.

```text
client -> { "op": "set", "request": 7, "assets": [1, 2, 9] }
server -> { "type": "state", "request": 7, "rows": [ ... ] }
server -> { "type": "update", "rows": [ { "id": 1, "price": "64001.00", "seq": "58" } ] }
server -> { "type": "status", "rows": [ { "id": 9, "status": "delayed", "seq": "91" } ] }
server -> { "type": "reconnect", "after_ms": 4200 }
```

- **`set` replaces the whole subscription:** A repeated or retried message is harmless, so the client never tracks separate add and remove calls.
- **Limits:** One connection may follow at most 100 assets and send at most 5 `set` messages per second. The browser waits 200 ms after scrolling stops before it sends one.
- **Numbers:** Prices travel as decimal strings in JSON or as scaled integers in binary. Floating point would add rounding errors, and some tokens cost far less than a cent.

The brokerage system owns a separate call, `POST /v1/quotes`. It returns a quote ID, a firm price, a fee and an expiry time. This system never implements it.

**Data model:**

| Data | Key | Fields | Store |
|---|---|---|---|
| Asset | `asset_id` | symbol, name, logo, supply, price scale, status by region | Relational database, cached |
| Price event | `asset_id`, source, source sequence | price, size, event time, receive time | Partitioned log, kept 3 days |
| Latest price | `asset_id` | price, change, volume, `seq`, time, status | Aggregator memory, gateway memory and a Redis copy |
| Candle | `asset_id`, interval, start | open, high, low, close, volume | Time-series store |
| Ranking | sort, filter, `rank_version` | ordered asset IDs | Redis, kept for 10 minutes |

`asset_id` is the key everywhere, because two tokens can share a symbol.

`seq` is a 64-bit number that the aggregator assigns. The top 16 bits hold the epoch, which rises each time a new aggregator takes over a partition. The other 48 bits hold a counter. One comparison then orders all updates of an asset, even after a failover. A change of status, such as "live" to "delayed", also gets a new `seq`. The Redis copy accepts a row only when its `seq` is higher, so an old aggregator cannot overwrite it.

**Architecture:**

```text
 own exchange     market data vendors
      |                  |
      v                  v
 +--------------------------+
 | Feed adapters            |  check, normalize, heartbeat
 +--------------------------+
              |
              v
 +--------------------------+
 | Log, split by asset_id   |  3 days, replay
 +--------------------------+
      |                 |
      v                 v
 +-------------+   +---------------+      +--------------+
 | Aggregator  |   | Candle writer |----->| Time-series  |
 | latest, 24h |   +---------------+      | store        |
 +-------------+                          +--------------+
      |      \                                   |
      |       \--> Redis copy --> Ranking job    |
      | latest values, at most 4/s per asset     |
      v                 |                        |
 +-------------+        v                        v
 | WebSocket   |   +-------------------------------+
 | gateways    |   | List API  <--- asset catalog  |
 +-------------+   +-------------------------------+
      |                 |
      | 1 frame/s       | CDN, cached 1 s
      v                 v
 +--------------------------+   Buy/Sell   +------------------+
 | Browser                  |------------->| Brokerage system |
 +--------------------------+              | quotes, orders   |
                                           +------------------+
```

**Write path:**

1. A feed adapter turns a source message into one common format. It rejects bad values and writes the event to the log.
2. The aggregator reads one partition. It updates the latest price and the 24-hour figures, then assigns `seq`.
3. At most every 250 ms per asset, it publishes the latest row to all gateways.

**Read path:**

1. The browser loads the list through the CDN and draws the rows.
2. It opens a WebSocket and sends the visible asset IDs.
3. The gateway stores the subscription, sends the current rows, and then sends changed rows once per second.

**Delay budget:** The adapter and log take about 100 ms. The aggregator adds up to 250 ms, and the path to the gateway takes about 100 ms. The gateway waits up to 1,000 ms, and the network and drawing take about 200 ms. The sum is about 1,650 ms, which is inside the 2-second target.

**Deep dives:**

**1. Fan-out and conflation**

Conflation means that we keep only the newest value and drop the values in between. It is correct here because each message holds the full current price and not a difference.

Every gateway receives the conflated rows of all 20,000 assets. The normal rate is 500 x 4 + 1,950, or about 4,000 rows per second. At 40 bytes that is 160 KB/s. If every asset changed four times per second, it would still be only 3.2 MB/s.

This choice removes a routing layer. We need no service that maps assets to gateways, and any browser can connect to any gateway. A popular asset such as BTC adds no extra load upstream, because each gateway gets it once.

Inside a gateway, each connection has a set of asset IDs and a set of changed IDs. Every second the gateway builds one frame from the changed IDs. It encodes each asset row once and copies those bytes into many frames. Connections are spread across the second, so the work does not arrive in one burst.

**2. Snapshot and stream consistency**

A price can change between the HTTP response and the start of the stream. The gateway handles this in a fixed order:

1. It registers the subscription.
2. It marks all subscribed assets as changed, so their current rows are sent first.
3. It continues with normal updates.

The browser stores the last `seq` of each row and ignores any row with an equal or lower `seq`. An old CDN response therefore cannot overwrite a newer live price.

A gateway could miss a message for a quiet asset and stay wrong for a long time. To repair this, it reloads all latest rows from the Redis copy every 30 seconds. It applies only rows with a higher `seq`.

**3. Slow and hidden clients**

A gateway never queues price messages for a slow browser. When the socket cannot accept data, the gateway keeps the changed IDs and skips that second. The next frame then holds the newest prices. Memory per connection stays limited, because a connection has at most 100 IDs. We close a connection that accepts nothing for 30 seconds.

A browser tab that is hidden sends an empty `set`. When the tab returns, it sends the visible IDs again and gets the current rows first.

**4. Sorting while prices move**

A list sorted by price change would jump under the user's cursor if we sorted it on every update. A ranking job builds a new order every 10 seconds and gives it a `rank_version`.

The cursor holds that version, so paging shows no repeated or missing assets. The rows on screen keep their positions while their numbers change. When a newer order exists, the page offers a refresh button. If a version has expired, the API returns the first page of the newest order and tells the client.

**5. The 24-hour change and volume**

The formula is `(price now - price 24 hours ago) / price 24 hours ago`. The aggregator keeps 1,440 one-minute buckets per asset with the closing price and the volume. At 16 bytes per bucket, all assets need about 460 MB.

- **Volume:** We add the newest bucket and subtract the one that leaves the window.
- **Quiet assets:** An empty minute takes the last known closing price.
- **New assets:** An asset with less than 24 hours of data shows "new" and no percent.
- **Repeated events:** A repeated trade would count its volume twice. The aggregator remembers the last source sequence and skips repeats.
- **Late events:** Buckets use event time. An event that is up to 5 seconds late updates its bucket normally. The candle writer corrects later ones in the store.

**6. Price quality**

A wrong price on a public page harms trust, even when no order uses it. The adapter rejects zero, negative and very old prices. A jump of more than 20% from the last price is held until a second source or several more trades agree. For vendor assets with three or more sources, we use the median. An operator can freeze or correct an asset, and the correction gets a new `seq`.

**7. The brokerage boundary**

| This system owns | The brokerage system owns |
|---|---|
| Indicative prices, meaning prices for information only | Firm quotes with an ID and an expiry time |
| Asset names, rankings and small charts | Orders, balances, fees and settlement |
| Anonymous, shared, cacheable data | Private data for each account |
| Availability first | Correctness first |

The Buy button passes only the asset ID. The brokerage system then prices the trade itself and asks the user to confirm. The two systems share a feed but no database and no servers. A crowd on the price page cannot slow down orders, and a brokerage outage leaves prices visible.

**8. Browser work**

The page draws only the rows near the screen. It gathers updates and paints them once per animation frame. It marks up and down moves with a sign as well as a color, so color-blind users can read them. Screen readers do not announce every tick.

**Trade-offs:**

| Decision | Choice | Benefit | Cost |
|---|---|---|---|
| Live channel | WebSocket | The browser changes its subscription on the same connection | Gateways hold state and need careful deploys |
| Simpler live channel | SSE was the second choice | It is plain HTTP and reconnects by itself | A subscription change needs a separate request |
| Polling | It is used only as a fallback | It is simple, and a CDN serves it well | It resends rows that did not change, and the delay grows with the interval |
| Update frequency | Once per second | It cuts traffic about 340 times | The user does not see every trade |
| Gateway data | All assets on every gateway | We need no routing, and any gateway can serve any user | The full feed is sent 36 times, which is cheap at this size |
| 24-hour figures | Computed in the stream | Reads are fast | The aggregator needs checkpoints and replay |
| Ranking | Rebuilt every 10 seconds | Rows and pages stay stable | The order can be 10 seconds old |

I would say openly that a one-second CDN poll is a fair first version. The page is public and all users see the same prices. I would move to WebSocket when bandwidth, the delay target or changing subscriptions justify the extra state.

**Failure modes and monitoring:**

| Failure | What happens |
|---|---|
| A price source goes silent | Heartbeats stop, so the adapter marks the source as failed. We switch to another source or show "delayed". |
| An asset simply does not trade | Heartbeats continue, so the price stays "live" with its last trade time. |
| An aggregator dies | A standby takes a higher epoch, loads the last checkpoint and replays the log. It publishes nothing until the replay has caught up, because an old price with a higher epoch would look new. Gateways keep the last prices until then. |
| An old aggregator wakes up | Its lower epoch gives a lower `seq`, so gateways, browsers and the Redis copy ignore it. |
| A gateway dies | About 28,000 browsers reconnect with a random delay of up to 10 seconds, or about 2,800 per second. |
| A deploy starts | Gateways send `reconnect` with spread delays and drain in small groups. |
| Redis is down | Live updates continue from gateway memory. The list API serves its last cached page. |
| WebSocket is blocked by a network | The browser polls the list API every 5 seconds. |
| A region fails | DNS sends users to the second region, which has its own gateways and a standby aggregator that reads a copy of the log. That aggregator also takes a higher epoch and catches up before it publishes. |
| Traffic goes past the plan | We send frames every 2 to 5 seconds, then reject new sockets and let those browsers poll. |

**What I would measure:**

- **Delay to the screen:** Test browsers in several places compare the source receive time with the time of display. We alert when the 95th percentile passes 2 seconds for 5 minutes. A sample of real browsers reports it too, after correcting for clock differences.
- **Age of each price:** We alert when an active asset has no update for 10 seconds while its source should be sending.
- **Accuracy:** A separate job compares our price with an independent source and alerts on a large gap.
- **Pipeline:** We track log lag, rejected events, `seq` repairs and aggregator recovery time.
- **Gateways:** We track connections, skipped frames, reconnect rate, output bandwidth and memory.

Age is the most important alert. A frozen price looks normal to the user, so ordinary error rates do not reveal it.

**Security:** Gateways check the site origin, limit connections per address and validate each asset ID. Vendor keys stay in the adapters.

**Follow-ups:**

1. **Why do you use WebSocket, and when is polling enough?** Polling is enough when a delay of 5 seconds or more is accepted. WebSocket fits here because the target is 2 seconds and the subscription changes on every scroll.
2. **How do you join the snapshot and the stream?** The gateway subscribes first and then sends current rows. The browser compares `seq` and keeps the higher one.
3. **What happens to a slow client?** It gets fewer frames, and each one holds the latest prices. It never gets a growing queue of old prices.
4. **How do you sort by change?** We rebuild the order every 10 seconds, give it a version and keep visible rows in place.
5. **How do you compute the 24-hour change?** We use one-minute buckets by event time, as shown in deep dive 5.
6. **What if traffic is ten times larger?** Ten million browsers at 700 bytes per second need 56 Gbit/s. The same per-gateway load needs 360 gateways, and regional relays then copy the feed to them. A 2-second frame lowers the bandwidth further while we add machines. More users do not change the load on the aggregator.
7. **How do you add a watchlist and holdings?** The watchlist is a private list of asset IDs from an authenticated API, and the live feed stays the same. The browser multiplies its holdings by the public prices. Balances therefore never enter the public stream. The server computes any total that appears on a statement.
8. **What changes for stocks?** We add market sessions, halts, splits and exchange holidays. Real-time stock data often needs a license, so the gateway checks what each user may see. Users without that right get a separate delayed feed.
9. **How do you add charts?** Old candles come from the time-series store through the CDN, because they rarely change. The browser updates only the last candle from the live stream. We store one-minute candles and build hourly and daily ones from them.
10. **What about professional traders?** They get a separate feed that has every update, with sequence numbers and replay from the log. It must not share gateways with the public page, because its clients cannot accept conflation.

**What a strong answer shows at each level:**

These levels are this bank's guide. The reports do not give a rubric.

- **Entry level:** The candidate draws a working path from source to browser. They explain WebSocket against polling and load a snapshot before the stream.
- **Mid level:** The candidate computes the fan-out cost and sends only visible, changed rows. They limit slow clients and use sequence numbers to reject old updates.
- **Senior:** The candidate defines real time, subscription and the brokerage boundary without being asked. They separate a silent market from a failed feed, handle reconnect storms and measure delay at the screen.
- **Staff:** The candidate questions whether WebSocket is needed for the first version. They set a plan for price quality, regions, overload and cost, and they keep the public page from harming trading.
