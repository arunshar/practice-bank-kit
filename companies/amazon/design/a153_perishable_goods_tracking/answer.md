# a153: Track and locate perishable goods across stores, design answer

The core of the design is one transaction that updates the current state of an item and appends a ledger row. Expiry is a comparison with the clock, so a late background job can never make spoiled food sellable.

The report names two main probes. The first is the choice of datastore, and the second is finding expired items without a full scan. All numbers below are assumptions, so say them aloud as assumptions in the room.

**Clarify:**

Ask these questions first, and state a default if the interviewer has no preference.

| Question | Default used here | Why it matters |
|---|---|---|
| Does an ID name one unit or a whole lot? | One unit (`item_id`), with a separate `product_id` | It decides the main table. |
| Does a person or a machine move an expired item? | A person, who scans it | The recorded location must match the real one. |
| Is expiry a date or an exact time? | A date in the store's time zone | It decides when the load arrives. |
| Is the ledger a history or a money book? | An append-only history of item events | It decides the row format and retention. |
| How many stores, and do scanners work offline? | 1,000 stores, and yes | It decides the sharding and event rules. |
| Does the expired list include items still on a shelf? | Yes, with their state and place | Staff need to find them. |
| Is the storage area inside the store? | Yes, with labeled slots | A central site needs an origin store as well. |
| How read-heavy is it? | 1,700 lookups per second, with a stress case of 100,000 | It decides whether to add a cache. |

**Functional scope:** The service receives items, moves them, sells them, expires them and disposes of them. It locates an item by ID, lists the expired items of each store with their places, lists stock by product, and returns an item's history.

**Quality targets:** A lookup by `item_id` finishes within 100 ms at p99. No sale of an expired item is approved online. No acknowledged event is lost. An expired item gets its pull task within 5 minutes.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Units in stock | 1,000 stores x 5,000 products x 40 units | 200 million |
| Units received per day | 200 million / 5 days in the store | 40 million |
| Events per day | 40 million x 4 events per unit | 160 million |
| Average event rate | 160 million / 86,400 s | about 1,850 per second |
| Peak event rate | 5 x the average | about 9,300 per second |
| In-stock rows | 200 million x 300 bytes | 60 GB |
| Closed item rows, 90 days | 40 million x 90 x 300 bytes | about 1.1 TB |
| Ledger per day | 160 million x 300 bytes | 48 GB |
| Ledger online, 90 days | 48 GB x 90 | about 4.3 TB |
| Ledger per year | 48 GB x 365 | about 17.5 TB |
| Lookups at peak | 1,000 stores x 20 devices / 60 s x 5 | about 1,700 per second |

A sold unit has about three events (receive, shelve, sell). An expired unit has about five. Four per unit leaves room for transfers and recounts.

**Expiry burst:** If 5% of units expire, that is 2 million per day. Dates end at local midnight, so half of them could fall due together if half of the stores share a time zone. One million items in 5 minutes is about 3,300 updates per second.

**Read load and the stress case:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Requests per day at the peak rate | 1,700 x 86,400 | about 147 million |
| Database reads at the stress case, 95% cache hits | 100,000 x 5% | 5,000 per second, or 625 per shard |
| Hot set in the cache | 1 million items x 500 bytes | 0.5 GB |
| Service instances | (1,700 reads + 9,300 writes) / (500 per instance x 60% load) | about 37 |

The rate of 500 requests per instance is a guess, so a load test must replace it. The 37 instances are spread over three availability zones.

**Full scan cost:** Reading the 60 GB of in-stock rows every 5 minutes means 200 MB per second, all day. With the closed rows the table is about 1.2 TB, and the rate becomes about 4 GB per second. An index on expiry reads only the rows that are due.

**Expired rows:** 2 million units expire per day. If staff dispose of them within 2 days, about 4 million expired rows are open. That is 4,000 per store and 500,000 per shard.

**What the numbers say:** The estimated reads are modest, so the first version needs no cache. The stress case adds one. Each event writes three rows (item, ledger and outbox), which is about 28,000 row writes per second at peak. The ledger is the largest data set. Writes and ledger size are the reasons to shard.

For ten stores, the peak is about 93 events per second. One database with a standby is enough there, and I would start with that.

**API:**

| Call | Purpose |
|---|---|
| `POST /v1/items` | Receives a unit. The body has `event_id`, `item_id`, `product_id`, `lot_code`, `expiry_date`, `store_id` and `area_id`. |
| `POST /v1/items/{item_id}/events` | Records `MOVE`, `SELL`, `TRANSFER_OUT`, `TRANSFER_IN`, `DISPOSE` or `MARK_MISSING`. |
| `GET /v1/items/{item_id}` | Returns the state, the location, the expiry and the time of the last scan. |
| `GET /v1/items/{item_id}/location` | Returns only the place, the state and `sellable`. This is the hot read. |
| `GET /v1/products/{product_id}/location?store_id=&cursor=` | Returns every place that holds the product. It matches the path in the report and reads the projection, so it may lag by a few seconds. |
| `GET /v1/stores/{store_id}/expired-items?area_id=&cursor=&limit=` | Lists expired items with area, slot, state and expiry time. |
| `GET /v1/expired-items?expired_before=&cursor=&limit=` | Lists expired items for all stores, ordered by store. |
| `GET /v1/items/{item_id}/ledger?cursor=` | Returns the history in version order. |
| `GET /v1/products/{product_id}/stock?store_id=&cursor=` | Returns quantities by store, area and state. |
| `GET /v1/stores/{store_id}/pull-tasks?status=OPEN` | Lists expired items to pull, grouped by shelf. |

Clients are store apps and handheld scanners. They call the API over HTTPS through a load balancer, with a login token that names the user and the stores. Lists use a cursor that holds the last sort key, so a page does not skip rows as an offset would.

Every write carries an `event_id` made by the client, the `occurred_at` time and the `device_id`. A retry with the same `event_id` returns the first result. The server takes the actor and the store from the login, and it refuses a write for a store that the actor does not serve.

Example lookup response:

```json
{
  "item_id": "itm-7Q2",
  "product_id": "milk-1l",
  "state": "EXPIRED",
  "sellable": false,
  "location": {"store_id": "S-12", "area_id": "D-04", "slot_code": "", "kind": "SHELF"},
  "expires_at": "2026-05-04T00:00:00-05:00",
  "last_seen_at": "2026-04-28T09:12:44-05:00",
  "version": 3
}
```

**Data model:**

State and location are separate columns. An item can be expired and still sit on a shelf, and that is exactly the case that staff must find.

The report asks for a high-level design. In the room, draw the table names, keys and indexes. The SQL below is for study and for detail questions.

```sql
-- Small reference tables, copied to every shard
CREATE TABLE store (
  store_id   text PRIMARY KEY,
  time_zone  text NOT NULL
);
CREATE TABLE area (
  store_id   text NOT NULL REFERENCES store,
  area_id    text NOT NULL,
  kind       text NOT NULL CHECK (kind IN ('SHELF','BACK_ROOM','STORAGE')),
  PRIMARY KEY (store_id, area_id)
);
CREATE TABLE product (
  product_id text PRIMARY KEY,
  name       text NOT NULL
);

-- Current state, sharded by hash(item_id)
CREATE TABLE item (
  item_id          text PRIMARY KEY,
  product_id       text NOT NULL REFERENCES product,
  lot_code         text NOT NULL,
  expiry_date      date NOT NULL,         -- as printed on the label
  expires_at       timestamptz NOT NULL,  -- first instant when it may not be sold
  state            text NOT NULL CHECK (state IN
    ('IN_STOCK','EXPIRED','IN_STORAGE','IN_TRANSIT','SOLD','DISPOSED','MISSING')),
  store_id         text,
  area_id          text,
  slot_code        text NOT NULL DEFAULT '',  -- place inside a storage area
  location_seen_at timestamptz,
  received_at      timestamptz NOT NULL,  -- when the service first stored the item
  version          bigint NOT NULL,
  FOREIGN KEY (store_id, area_id) REFERENCES area,
  -- An item that is in a store always has a place, so list cursors never skip a NULL.
  CHECK (state NOT IN ('IN_STOCK','EXPIRED','IN_STORAGE')
         OR (store_id IS NOT NULL AND area_id IS NOT NULL))
);
CREATE INDEX item_due ON item (expires_at) WHERE state = 'IN_STOCK';
CREATE INDEX item_expired ON item (store_id, area_id, slot_code, item_id)
  WHERE state IN ('EXPIRED','IN_STORAGE');

-- Append-only history, on the same shard as its item
CREATE TABLE ledger (
  item_id      text NOT NULL,
  version      bigint NOT NULL,
  event_id     text NOT NULL,
  type         text NOT NULL,
  from_state   text,  to_state  text NOT NULL,
  from_store   text,  from_area text,
  to_store     text,  to_area   text,
  from_slot    text,  to_slot   text,
  actor        text NOT NULL,
  occurred_at  timestamptz NOT NULL,      -- when it happened in the store
  recorded_at  timestamptz NOT NULL,      -- when the service stored it
  applied      boolean NOT NULL,          -- false: kept as history only
  PRIMARY KEY (item_id, version, recorded_at)
) PARTITION BY RANGE (recorded_at);

-- Work list for staff, on the same shard as its item
CREATE TABLE pull_task (
  item_id     text PRIMARY KEY REFERENCES item ON DELETE CASCADE,
  store_id    text NOT NULL,
  area_id     text,
  created_at  timestamptz NOT NULL,
  done_at     timestamptz
);

-- Messages that still have to reach the event stream
CREATE TABLE outbox (
  outbox_id  bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  item_id    text NOT NULL,
  version    bigint NOT NULL,
  payload    jsonb NOT NULL
);
```

- **Partial index:** `item_due` holds only items in stock. It covers 200 million rows and skips the 3.6 billion closed ones.
- **Ledger partitions:** A time partition makes it cheap to drop old rows. PostgreSQL then requires `recorded_at` in the primary key, so the database cannot enforce a unique `event_id` alone. The write path checks for duplicates under the item's row lock.
- **Permissions:** The service role can insert and read ledger rows, but it cannot update or delete them. A correction is a new row.

**State machine:**

```text
             MOVE (stays IN_STOCK)
receive --> IN_STOCK ---- SELL ----------------> SOLD
              |   ^
 TRANSFER_OUT |   | TRANSFER_IN
              v   |
           IN_TRANSIT

IN_STOCK -- clock passes expires_at --> EXPIRED
EXPIRED  -- scan in STORAGE area    --> IN_STORAGE -- DISPOSE --> DISPOSED
IN_STORAGE -- MOVE (new area or slot) --> IN_STORAGE
any open state -- late offline sale    --> SOLD
any open state -- not found in a count --> MISSING -- found again --> IN_STOCK or EXPIRED
```

**Architecture:**

```text
 Checkout / handheld scanner / store app
        | (local queue when offline)
        v
   Load balancer and API gateway (login, limits, health checks)
        |
        v
   Item service (stateless, autoscaled) ---- location reads ----> Redis cache
        |
        +------ hash(item_id) ----------> PostgreSQL shards 0..7
                                          [item | ledger | pull_task | outbox]
                                            |                    |
   Expiry sweeper (one per shard) ----------+             Outbox relay
                                                                 |
                                                                 v
                                                  Kinesis, keyed by item_id
                                                    |                  |
                                                    v                  v
                                             Stock projector     Archive writer
                                                    |                  |
                                                    v                  v
                                        Stock by product and store   S3, Parquet
                                        (stock counts)               (7 years)

  The cache is added for the stress case. A stream consumer updates it.
```

**Write path:** The service opens one transaction on the item's shard and follows these steps.

1. It locks the item row with `SELECT ... FOR UPDATE`.
2. It reads the item's ledger rows and looks for the same `event_id`. The query also asks for `recorded_at >= received_at`, so it opens only the partitions since the item arrived. An average item stays for 5 days and has only a few rows, so this is cheap. A match returns the first result.
3. It checks that the state machine allows the event.
4. It updates the item and raises `version` by one.
5. It inserts the ledger row and the outbox row, and then it commits.

A new item has no row to lock, so the primary key on `item_id` stops a second receive. The service then compares the `event_id` with the first ledger row to tell a retry from a duplicate label.

**Read path:** A lookup by ID hashes the ID and reads one row from the shard's primary. Users therefore always see their own last scan. The peak is about 210 lookups per second on each of 8 shards, so the first version has no cache. Deep dive 8 adds one for heavier reads.

**Product query:** The projector consumes the stream and keeps counts by product, store, area and state. It stores the last version that it applied for each item. It ignores an older or repeated version, so a redelivered message cannot change a count twice.

**Deep dives:**

**1. Expiry must be safe when the job is late:**

The rule for a sale is `state = 'IN_STOCK' AND expires_at > clock_timestamp()`, evaluated with the database clock after the row lock is held. In PostgreSQL, `now()` returns the start time of the transaction, so a sale that waited for the lock across midnight could pass with an old time. The lookup uses the same rule to compute `sellable`. The sweeper creates the ledger row and the task, but safety does not depend on it.

The sweeper on each shard runs this in a loop:

```sql
BEGIN;
SELECT item_id, store_id, area_id, version
FROM item
WHERE state = 'IN_STOCK' AND expires_at <= now()
ORDER BY expires_at
LIMIT 500
FOR UPDATE SKIP LOCKED;
-- For each row: set state = 'EXPIRED', version = version + 1.
-- Insert one ledger row and one outbox row, and upsert the pull_task row.
-- The upsert matters when a corrected expiry date makes an item expire twice.
COMMIT;
```

- **Crash:** The transaction rolls back, and the next pass picks up the same rows. No timer or message per item can be lost.
- **Two workers:** `SKIP LOCKED` lets them take different rows.
- **Burst:** One million items over 8 shards is 125,000 per shard. That is 250 batches of 500. At one second per batch, the sweep takes about 4.2 minutes and meets the 5-minute target. The batch time is an assumption, so I would measure it.

**Two ways to find due items:** The report expects you to compare them.

| Way | What each run reads | Verdict |
|---|---|---|
| Full scan | Every row, about 200 million even without closed items | The cost grows with the table, and it pushes useful pages out of memory. |
| Index on `expires_at` | Only the due rows, in time order | Chosen. The query above is this way. |
| Time buckets or a queue | Only the bucket for the next few minutes | Useful when many workers must share the load, or in DynamoDB. |

A queue version works like this. Every 5 minutes, a loader reads the items with `state = 'IN_STOCK' AND expires_at <= now() + interval '5 minutes'`. The query has no lower bound, so an item that an earlier run missed is read again. The loader sends each item to Amazon SQS with a delay until its expiry time. An SQS delay can be at most 15 minutes, so a 5-minute window fits.

A consumer updates the row only if it is still `IN_STOCK` and `expires_at` has passed. A duplicate message or a corrected date therefore does no harm. The index is still needed, because the loader must not scan either.

**Items in transit:** The partial index leaves them out. `TRANSFER_IN` recomputes `expires_at` for the new store's time zone, sets the item to `IN_STOCK`, and the next sweep catches an item that is already due.

**Time zones:** A label that says 3 May gives `expires_at` equal to 4 May 00:00 in the store's zone. The service calls a time zone library with the zone name, because a fixed offset breaks on clock changes.

**2. The physical move is a fact, not a guess:**

The sweeper changes the state only. The location stays on the shelf until someone scans the item into an area whose kind is `STORAGE`. That scan changes the state to `IN_STORAGE` and closes the task in the same transaction.

If the service changed the location at midnight, it would claim that spoiled milk is in storage while it is still on the shelf. The task list exists to close this gap. The average store gets 2,000 expired units per day, so the app groups the tasks by shelf.

If the interviewer says that a robot or conveyor moves the item, the machine sends the same scan event. The model does not change.

**3. Commands and facts follow different rules:**

- **Command:** An online request such as "sell this now" can be refused. An expired item gets a `409` with the reason.
- **Fact:** An offline scanner reports something that already happened. The service must record it, even when it is unwelcome.

For late facts, the service compares `occurred_at` with `location_seen_at`. An older location scan goes into the ledger with `applied = false`, and it does not move the item back. It still raises the item's `version`, so each ledger row has its own version. A late sale always closes the item, because the item has left the store. If that sale happened after expiry, the service also raises a food safety alert.

Device clocks drift, so the scanner sends its current clock reading when it syncs, and the service corrects the times by the difference. Checkout also reads the expiry from the label or a local copy, so an offline till can still block most expired items.

**4. Shard key:**

I hash `item_id` into 256 logical buckets and place them on 8 databases. Each database handles about 1,160 events per second at peak. Growing means moving whole buckets.

| Shard key | Good at | Bad at |
|---|---|---|
| `item_id` (chosen) | Locating by ID touches one shard. An item and its ledger stay together after a transfer. | Store and product lists need a fan-out or a projection. |
| `store_id` | Store screens touch one shard. | Locating by ID needs a global directory, and a transfer spans two shards. |
| `product_id` | A recall touches one shard. | A popular product is a hot shard, and lookup by `item_id` needs a directory. |

The problem asks for lookup by ID, so that path gets the simple route. The sweeper needs no store key, because each shard sweeps its own items.

**5. Ledger growth:**

The archive writer copies each event to S3 as Parquet files, partitioned by date. A daily job compares row counts and item versions between each closed day and its archive. The service drops a ledger partition after 90 days only when that check passed. A closed item row is deleted once its ledger is archived and 90 days have passed, and its pull task goes with it. S3 Object Lock can stop anyone from changing the archive during the 7 years.

An item that stays open for longer than 90 days, such as frozen food, needs care. The drop job first copies the open items' rows into a small carry-over table with the same columns, and it skips the drop if that copy fails. Ledger reads check both tables. The duplicate check and replay for those items therefore keep working.

**6. Which store has which expired items, and where:**

This query filters by store, while the shard key is `item_id`. The service therefore asks all 8 shards in parallel and merges the answers. Each shard reads the partial index `item_expired` and returns up to `limit` rows after the cursor `(area_id, slot_code, item_id)`. The service merges them and keeps the first `limit` rows. The cursor for all stores also starts with `store_id`.

```sql
SELECT item_id, product_id, state, area_id, slot_code, expires_at, location_seen_at
FROM item
WHERE store_id = $1 AND state IN ('EXPIRED','IN_STORAGE')
  AND (area_id, slot_code, item_id) > ($2, $3, $4)
ORDER BY area_id, slot_code, item_id
LIMIT $5;
```

- **Cost:** One store has about 4,000 open expired rows, or about 500 per shard. If each store has 10 devices that refresh once a minute, that is about 170 queries per second. Each shard then serves about 170 small index reads per second.
- **Sweeper lag:** The service also reads due rows that are still `IN_STOCK`, through `item_due`, and reports them as expired. That set is normally small. It is large for a few minutes after midnight, because `item_due` has no store column and each list request reads all due rows on the shard. If tests show a problem, I add a second partial index on `(store_id, expires_at)` for in-stock rows.
- **Freshness:** The answer comes from the current rows, so it shows each committed scan. A shard that is down makes the list partial, and the response must say so.
- **Later:** With many more shards, the fan-out gets expensive. I would then keep a table keyed by store, filled from the stream, and accept a lag of a few seconds.

**7. Relational database or DynamoDB:**

Present this as a trade-off. Consistency alone is a weak argument, because DynamoDB has transactions and offers strongly consistent reads on a base table.

| Axis | PostgreSQL or MySQL on RDS | DynamoDB |
|---|---|---|
| Consistency | Multi-row transactions, row locks, foreign keys and checks | Conditional writes and `TransactWriteItems`. Global secondary index reads are only eventually consistent. |
| Query flexibility | Ad hoc joins of store, product, expiry and location | Each query needs a key or an index that was planned for it |
| Scale and throughput | The team adds read replicas and shards | Partitions are managed, and lookups by key stay predictable |

The other reasons for a relational database are the ad hoc questions and the constraints. An auditor may ask for every expired dairy item in one region that sat on a shelf for over two hours. SQL answers that without a new index or a copy of the data. PostgreSQL also has partial indexes. MySQL does not, so it would index `(state, expires_at)`.

I choose PostgreSQL for this problem. I would choose DynamoDB if the access patterns are fixed and the team wants no shard operations. The DynamoDB design has these parts:

- **Item table:** The partition key is `item_id`. A ledger table uses `item_id` and `version`. A third record, keyed by `event_id`, removes duplicate events.
- **Expired index:** A sparse global secondary index has the key `store_id` and the sort key `area#slot#item_id`. Only expired items carry these two index attributes.
- **Due index:** A second sparse index has the key `time_bucket#suffix` and the sort key `expires_at`. A bucket covers 15 minutes. One million items in 5 minutes is about 3,300 index removals per second, so 20 suffixes avoid a hot partition.
- **Write cost:** A transaction costs 2 write units per item of up to 1 KB. So 9,300 events x 3 items x 2 is about 56,000 write units per second at peak, before indexes.

**8. Millions of reads: cache, load balancing and autoscaling:**

- **Cache:** Redis holds the location answer under `item_id`, with `version` and `expires_at`. A miss reads the primary and fills the cache.
- **Stale fills:** A slow reader could put an old row back after an update. Every cache write therefore runs a small script that stores the value only if its version is newer. The stream consumer writes the new value instead of deleting the key. A short TTL with random jitter bounds any other error.
- **Expiry safety:** The service computes `sellable` from `expires_at` on every read, so a cached row cannot make expired food sellable. A sale always reads the database.
- **Own writes:** A write returns the new version, and the client sends it as `min_version`. A cached value that is older is ignored.
- **Hot keys:** Concurrent misses for one key share a single database read.
- **Load balancing:** An Application Load Balancer spreads requests over stateless instances in three zones. Its health check asks whether the instance can serve. It must not fail every instance because one shard is down.
- **Autoscaling:** Instances scale on requests per target and CPU. A connection pooler, such as RDS Proxy or PgBouncer, stops new instances from using up database connections.
- **Read replicas:** They can serve history and reports. They lag, so the current location still comes from the primary or the version-checked cache.

**Trade-offs:**

- **Current state plus ledger:** Replaying a ledger for each lookup is pure, but it makes the due-item query hard. A state table costs one extra write and gives fast lookups and a simple expiry index.
- **PostgreSQL or DynamoDB:** PostgreSQL gives flexible queries and constraints, and the team must run the shards. DynamoDB removes that work and needs every query planned. Deep dive 7 has the details.
- **Scatter-gather or a store-keyed copy:** Asking every shard gives a current expired list. A copy reads one partition and lags behind.
- **Cache or none:** A cache protects the database under heavy reads. It adds stale answers and an invalidation path.
- **Sweeper or one timer per item:** Forty million new timers per day add a second system that can disagree with the database. A sweep reads the truth directly. It is less exact in time, and the sale check covers that gap.
- **DynamoDB TTL:** TTL deletes rows in the background, and it can run long after the expiry time. It suits cleanup, and it does not suit this business event.
- **Unit or lot tracking:** Unit IDs give an exact location and need unique labels. Lots cost far less to store and scan, but they cannot tell two cartons apart.
- **Strong or eventual product counts:** A product count can lag by a few seconds. Making it exact would add a cross-shard write to every event.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Cache is down or cold | Reads move to the database | Limit the miss rate, share concurrent misses, and shed history reads first |
| One shard does not answer an expired query | The list is incomplete | Mark the response as partial and name the missing shard |
| Sweeper is down | Tasks are late, and expired sales are still refused | Alert on the oldest due item in state `IN_STOCK` |
| Shard primary fails | Writes for one eighth of items pause | Synchronous standby takes over, and clients retry with the same `event_id` |
| Stream or relay is down | Product counts and the archive lag | The outbox holds the messages, and lookups by ID still work |
| Store loses its network | Events queue on the devices | Sync later under the rules for facts |
| Staff ignore tasks | Expired food stays on shelves | Escalate to the manager after 60 minutes of opening hours |
| Wrong expiry typed at receiving | Good food is blocked or bad food is sold | Check against the product's normal shelf life, and correct with a new ledger event |
| Projection has a bug | Counts are wrong | Rebuild it from the item tables, and compare the two each night |

**Metrics to watch:**

- **Safety:** The number of sales whose `occurred_at` is after `expires_at`. The target is zero.
- **Sweep lag:** The age of the oldest due item that is still `IN_STOCK`. The alert fires at 5 minutes.
- **Pull time:** The time from `EXPIRED` to `IN_STORAGE`, at p50 and p95 for each store.
- **Ledger integrity:** The number of items whose `version` differs from the last ledger version. The target is zero.
- **Location quality:** The share of items that a cycle count finds where the system says they are.
- **Service health:** Error rate and p99 latency for each endpoint, outbox age, replica lag, cache hit rate and database connections in use.

**Follow-ups:**

1. **Read API:** `GET /v1/items/{item_id}/location` answers for one unit, and `GET /v1/products/{product_id}/location` lists all places for a product. Expired items come from `GET /v1/stores/{store_id}/expired-items`. Clients call over HTTPS through a load balancer with a login token.
2. **Relational or DynamoDB:** I compare consistency, query flexibility and throughput. I pick PostgreSQL for the joins and constraints, and I say when DynamoDB wins (deep dive 7).
3. **Only consistency?** No. DynamoDB also has transactions. The stronger reasons are ad hoc queries across store, expiry and location, constraints, and partial indexes.
4. **Finding new expiries:** An index on `expires_at` for in-stock rows returns only due items. A loader and a delay queue can spread the work (deep dive 1).
5. **Millions of reads:** I first state the rate, because one million per day is only about 12 per second. For a high rate, I add a version-checked Redis cache (deep dive 8).
6. **Spreading traffic:** A load balancer with health checks fronts stateless instances that autoscale. A connection pooler protects the database.
7. **Sale at the moment of expiry:** Both writers need the same row lock, so one goes first. If the sale commits first, the sweeper no longer sees the row as in stock. If the sweeper commits first, the sale is refused. If the sale reaches the lock first but the time has passed, the check on `expires_at` refuses it.
8. **Late expiry job:** The sale check compares the expiry with the clock, so online sales stay safe. Only the tasks and the `EXPIRED` ledger row are late.
9. **A million items at midnight:** The sweeper spreads them over 8 shards in batches of 500. Most stores are closed at that hour. If the lag still grows, I add workers per shard or let the sweeper prepare the task lists in the evening.
10. **Sharding:** I shard by a hash of `item_id`. It makes lists by store and by product harder. The expired list asks all shards, and the projection serves product stock and places.
11. **Late scanner events:** The `event_id` removes duplicates. The time of the event decides whether a location scan is applied. The ledger keeps every event either way.
12. **State and ledger:** The table answers "where is it now", and the ledger answers "how did it get there". Replaying the applied rows rebuilds the state. The state alone cannot rebuild the history.
13. **Lots:** The main table becomes `lot_stock(lot_id, store_id, area_id, state, quantity)` with those first four columns as the key. A move subtracts from one row and adds to another in one transaction, and `quantity >= 0` is a check. The shard key becomes `lot_id`. The sweeper moves the whole remaining quantity to `EXPIRED`. The dedupe check needs a unique `(lot_id, event_id)` table, because a lot has many events.
14. **Recall:** The projection lists the stores that hold the product. For a recall by lot, I add `lot_code` to its key. The final list then comes from a query on all 8 shards, because a recall must not miss an item due to lag. That query needs its own index on `(product_id, lot_code)` in the item table, because without one it scans every item row on each shard. A `RECALLED` state blocks sales in the same way as `EXPIRED`.
15. **Missing item:** The lookup returns `last_seen_at`, so staff can judge how old the answer is. The app shows the last few locations from the ledger. A failed count marks the item `MISSING`, and a later scan reopens it.
16. **Old ledger rows:** They sit in S3 as Parquet, which is about 17.5 TB per year before compression. An auditor queries them with Athena, and the answer takes seconds or minutes.

**What a strong answer shows at each level:**

The report has no level tag. This guide was written for the bank.

- **SDE I:** The candidate asks what an ID means, draws the item and ledger tables, and gives a working API. They index the expiry time and name the race between a sale and an expiry when prompted.
- **SDE II:** The candidate writes the state and ledger in one transaction without a hint. They compare datastores on more than consistency and avoid the full scan unprompted. They make retries safe, compute the scale, choose a shard key from the queries, and block expired sales without the sweeper.
- **SDE III and above:** The candidate separates the state from the physical location early. They handle offline facts, the midnight burst, archive checks and recalls. They also say that ten stores need one database, and they name the signal that would make them shard.

**Plan for a 30-minute slot:** Use 3 minutes to clarify, 3 for scale, 4 for the API, 6 for the data model and 4 for the architecture. Then spend 4 on the datastore choice, 4 on expiry and 2 on read scaling. The report calls the datastore and the expiry scan the two probes, so protect that time.
