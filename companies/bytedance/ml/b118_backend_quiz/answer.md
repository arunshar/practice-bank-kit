# b118 answer bank: spoken backend fundamentals

**How to answer in the room:** Give the mechanism first, then one number, then the failure case, then the cost of the choice. Stop after about 40 seconds and let the interviewer pick the next question.

**What is checked:** The C and Python snippets below were compiled or run while this entry was written. The arithmetic uses stated example inputs, and none of those inputs is a measurement of a real system.

## 1. Defend a schema and its indexes

**One-breath answer:** I start from the queries. I list the three most important ones with their rates, give each one the index that turns it into a short range read, and drop any index that no query needs. Then I state what each index costs on every write.

**Illustrative schema (replace it with your real tables):**

```sql
CREATE TABLE vessel_report (
  report_id   BIGINT PRIMARY KEY,
  vessel_id   BIGINT NOT NULL,
  reported_at TIMESTAMP NOT NULL,
  lat DOUBLE PRECISION, lon DOUBLE PRECISION
);
CREATE INDEX ix_report_vessel_time ON vessel_report (vessel_id, reported_at);

CREATE TABLE review (
  review_id  BIGINT PRIMARY KEY,
  vessel_id  BIGINT NOT NULL,
  status     VARCHAR(16) NOT NULL,
  created_at TIMESTAMP NOT NULL
);
CREATE INDEX ix_review_status_time ON review (status, created_at);
```

| Query | Index | Reason |
|---|---|---|
| Latest 100 reports of one vessel | `(vessel_id, reported_at)` | The equality column comes first. The time column gives the order, so the engine reads 100 neighboring entries backward and does not sort. |
| Oldest open reviews | `(status, created_at)` | The engine reads the first open entries in time order. In PostgreSQL a partial index on open rows is smaller. |
| One review by id | primary key | The primary key already serves it, so no new index is needed. |
| Reports from one latitude | none | No screen runs this query, so an index would add write cost and return nothing. |

**Math:** A secondary index entry holds its key columns and a row pointer. With $N$ rows, entry size $e$ and page fill $f$, the size is

$$
S \approx \frac{N \cdot e}{f}
$$

For $N = 10^8$, $e = 24$ bytes and $f = 0.7$, one index takes about 3.4 GB before row overhead.

**Intuition:** An index is a second copy of some columns, kept in a useful order. You pay for the copy on every write, so a real query must need it.

**Next follow-up:** Why is the order `(vessel_id, reported_at)` and not the reverse?

**Answer:** The query fixes one vessel and reads a range of times. With time first, the entries of one vessel are spread over the whole time range, so the engine reads the entries of every vessel in that range.

## 2. Why databases need indexes, and why not on every column

**One-breath answer:** Without an index, finding a row means reading the whole table. A B+ tree index finds it in a few page reads and also returns rows in order. Every index must be updated on writes, stored on disk and in memory, and considered by the planner, so indexing every column costs more than it returns.

**Math:** With fan-out $F$ and $N$ rows, lookup cost is about

$$
h = \lceil \log_F N \rceil \ll \frac{N}{r}
$$

page reads, where $r$ is the number of rows per page. Take a 16 KB InnoDB page, an 8-byte key and a 6-byte child pointer. An idealized internal page holds about $16384/14 \approx 1170$ children. With 16 rows of 1 KB per leaf, three levels hold about $1170^2 \cdot 16 \approx 2.2 \times 10^7$ rows.

An insert into a table with $k$ secondary indexes changes $1 + k$ trees.

**Intuition:** A B+ tree is wide and shallow, so a lookup touches a few pages and the upper levels usually stay in memory. The leaves are linked in order, so a range read continues along the leaves.

**Operations that an index speeds up:** Equality lookups, range filters, joins on the indexed column, `ORDER BY` and `GROUP BY` that match the index order, `MIN` and `MAX`, and uniqueness checks. It also helps an `UPDATE` or `DELETE` to find its rows.

**Costs of an index:**

- **Writes:** Inserts and deletes touch every index. In InnoDB an update touches only the indexes whose columns changed. In PostgreSQL an ordinary update adds an entry to every index, unless the heap-only tuple optimization applies.
- **Storage:** Each index takes disk space, and it competes with table pages for memory.
- **Planner:** More indexes give more candidate plans and more statistics to maintain. Similar indexes can also lead the planner to a poor choice.

**Choosing by column:**

- **Many distinct values:** A user id or an order number is a good index column, because one value matches few rows.
- **Few distinct values:** A status or a boolean is usually a poor index on its own. It helps when the query wants the rare value, such as 0.1% failed rows. It also helps as one column of a composite index.
- **Columns filtered together:** One composite index usually beats several single-column indexes, because it narrows the search on all of them at once.

**Math for selectivity:** Let $s$ be the fraction of rows that match, $r$ the rows per page, and $c$ the cost of a random read relative to a sequential one. In the worst case, each matching row costs one random read. The index wins when

$$
s \cdot N \cdot c < \frac{N}{r} \quad\Longrightarrow\quad s < \frac{1}{r c}
$$

With $r = 50$ and $c = 4$ the limit is 0.5%. Real limits are higher when pages are cached or when the row order follows the index.

**Next follow-up:** Why a B+ tree and not a hash index or a binary tree?

**Answer:** A hash index supports equality only, so it cannot serve ranges, ordering or prefixes. A binary tree has a fan-out of two, so $10^8$ rows need about 27 levels, while a B+ tree needs three or four.

## 3. Left prefix, covering indexes, and usable predicates

**One-breath answer:** A composite index is sorted by the first column, then the second, then the third. The search can narrow on a leading run of equality columns plus one range column after them. A covering index holds every column that the query needs, so the engine never visits the table.

**Math:** For an index $(a, b, c)$, the entries are in lexicographic order. The matching entries form one contiguous interval when the predicate has the form

$$
a = x_1 \;\wedge\; \dots \;\wedge\; k_{j} = x_{j} \;\wedge\; k_{j+1} \in [l, u]
$$

A condition on $b$ alone gives one small interval for each value of $a$, so there is no single interval to read.

**Intuition:** A phone book is sorted by last name and then first name. It finds "Lee, Ann" at once, and it is no help for everyone named Ann.

**Worked predicates for `idx_u_s_c (user_id, status, created_at)`:**

| Id | Columns that narrow the search | Table visit | Reason |
|---|---|---|---|
| P1 | `user_id` | yes | It is the leading column, and `SELECT *` needs more columns. |
| P2 | none | yes | The leading column is missing, so the usual plan is a full scan. |
| P3 | `user_id`, `status` | yes | The order of conditions in the SQL text does not matter. |
| P4 | `user_id` | yes | `status` is missing, so `created_at` can only filter entries during the scan. |
| P5 | `user_id`, `status` | yes | `status` is a range, so `created_at` after it can only filter. |
| P6 | `user_id`, `status` | yes, for 20 rows | The entries are already in time order, so there is no sort and the scan stops at 20. |
| P7 | none | yes | The column is inside an expression. Rewrite it as `user_id = 7`. |
| P8 | `user_id` | no | The index covers the selected columns. |

SQLite's query planner gave the same narrowing columns for all eight cases when this entry was written. MySQL was not run.

**Predicates that often lose the index:**

- **A function or arithmetic on the column:** `DATE(created_at) = '2026-01-01'` hides the column. Use a range on the bare column, or build an index on the expression.
- **A leading wildcard:** `LIKE '%abc'` has no fixed prefix. `LIKE 'abc%'` does.
- **An implicit type conversion:** In MySQL, comparing a `VARCHAR` column with a number converts every row value, so the index is not used for the lookup.
- **An `OR` with a column that has no index:** The engine still has to scan for that branch.

**Column order rule:** Put equality columns first, then the sort column, then other range columns. Among the equality columns, choose the order that lets other queries reuse the prefix.

**Next follow-up:** Is the left-prefix rule absolute?

**Answer:** It is not. MySQL has a skip scan range access method since 8.0.13, and PostgreSQL 18 added a B-tree skip scan. They jump between the distinct values of the leading column, so they help only when that column has few distinct values. MySQL also has index condition pushdown, which checks later columns inside the index before it reads the row.

**Next follow-up:** What does a non-covering lookup cost in InnoDB?

**Answer:** The table itself is a B+ tree on the primary key. A secondary index leaf stores the primary key value, so each match needs a second tree search. A covering index removes that second search. `EXPLAIN` shows `Using index` when the index covers the query.

## 4. Cache-aside and consistency

**One-breath answer:** On a read, the service tries the cache, and on a miss it reads the database and fills the cache. On a write, it updates the database and then deletes the cached key. This gives eventual consistency with a small race, and a TTL bounds how long a stale value can live.

**Math:** With hit rate $h$, cache time $T_c$, database time $T_d$ and request rate $Q$:

$$
\mathbb{E}[T] = T_c + (1 - h)\,T_d, \qquad Q_{db} = (1 - h)\,Q
$$

At $Q = 100{,}000$ requests per second, a drop in hit rate from 99% to 90% raises database load from 1,000 to 10,000 reads per second.

**Intuition:** The database holds the truth, and the cache holds a copy that is safe to delete. Deleting is safer than updating, because two concurrent writers can update the cache in the wrong order and leave the older value there.

**Failure timeline for the remaining race:**

| Step | Reader R | Writer W | Database | Cache |
|---|---|---|---|---|
| 1 | misses the cache and reads v1 | | v1 | empty |
| 2 | is delayed | commits v2 | v2 | empty |
| 3 | is delayed | deletes the key | v2 | empty |
| 4 | writes v1 to the cache | | v2 | v1, stale until the TTL |

This race needs a miss, and it needs the write to finish between R's database read and R's cache write. It is rare, but it does happen at high traffic.

**Ways to reduce it:**

- **TTL:** It bounds the stale time, and every key should have one.
- **Lease:** The cache gives a token on a miss, and a delete cancels the token. Step 4 is then rejected.
- **Change data capture:** A consumer reads the database log and deletes keys, so an application crash after the commit cannot skip the delete.
- **Delayed second delete:** A second delete after a short wait removes most values that slow readers put back. It is simple, but the wait is a guess.

**Next follow-up:** What if you delete the cache first and then write the database?

**Answer:** The race becomes much more likely. A reader that arrives between the delete and the commit reads the old row and caches it. The window is the whole database write, so writing the database first is better.

**Next follow-up:** What if the database commit succeeds and the cache delete fails?

**Answer:** The stale value stays until the TTL. I retry the delete through an outbox table or the change log, because those survive a process crash. If a read must never be stale, I read the primary database for that request.

## 5. Cache breakdown, avalanche and penetration

**One-breath answer:** Breakdown is one hot key that expires, so many requests rebuild it at once. Avalanche is many keys that expire together, or a cache that goes down. Penetration is traffic for keys that do not exist, so every request passes through the cache.

**Math for breakdown:** If a key gets $\lambda$ requests per second and a rebuild takes $T_d$, about

$$
m \approx \lambda \, T_d
$$

requests miss together. At 20,000 requests per second and 50 ms, that is 1,000 identical database queries. A single-flight lock reduces it to one query per key for the whole cluster, or one per server if the lock is local.

**Math for avalanche:** If $K$ requested keys expire inside a window $W$, the refill rate is about $K/W$. One million keys that expire within 1 second need 1,000,000 refills per second. With random jitter over 600 seconds, the rate falls to about 1,667 per second.

**Math for penetration:** A Bloom filter with $m$ bits, $n$ keys and $k$ hash functions has a false positive rate of

$$
p \approx \left(1 - e^{-kn/m}\right)^k
$$

A 1% rate needs about 9.6 bits per key and 7 hash functions.

**Intuition:** All three failures send load to the database that the cache was supposed to absorb. The cure depends on whether the cause is one key, many keys, or keys that were never there.

| Failure | Timeline | How to reduce it |
|---|---|---|
| Breakdown | The hot key expires, 1,000 requests miss, all of them query the database, and latency rises for everyone. | Use single-flight rebuilds, refresh before expiry, or serve the old value while one worker rebuilds. |
| Avalanche by expiry | A batch job loads keys with the same TTL, they all expire at once, and the database is overloaded. | Add random jitter to the TTL and warm up in stages. |
| Avalanche by outage | The cache node fails, the hit rate falls to zero, and the database receives all traffic. | Use replicas with failover, a small local cache, rate limits and a circuit breaker with a fallback answer. |
| Penetration | A client asks for random ids, nothing is cached, and each request reaches the database. | Validate the id, cache the empty result for a short time, or check a Bloom filter first. |

**Next follow-up:** What happens if the worker that holds the rebuild lock dies?

**Answer:** The lock needs its own TTL, so another worker can take over. Waiting requests should have a short limit, and then they return the old value or a fallback. A rebuild that runs twice costs one extra query. If the first worker was only slow, it can wake up after a write and store the old row, which is the race of section 4. The key's TTL bounds that stale value, and a lease or a version check rejects the late write.

## 6. Redis basics

**One-breath answer:** Redis is an in-memory store of data structures. One thread runs the commands, so each command is atomic, and the speed comes from memory access and cheap event-driven network handling.

**Math:** One slow command blocks all others. If a command takes $t$ and requests arrive at rate $\lambda$, about $\lambda t$ other requests queue behind it. A scan of 100 ms at 50,000 requests per second delays about 5,000 requests.

**Intuition:** Redis is one fast cashier. The line moves quickly until one customer brings a full cart, so avoid `KEYS *` and very large values. Use `SCAN` to walk the keys in small steps.

| Topic | Short answer |
|---|---|
| Main types | String, hash, list, set, sorted set and stream. |
| Sorted set | It uses a skip list plus a hash table, so an insert is $O(\log n)$ and a score lookup is $O(1)$. Small sets use a compact list. |
| Expiry | Redis deletes an expired key when it is read, and a background task also samples keys. |
| Eviction | `allkeys-lru` and `allkeys-lfu` suit a pure cache. The LRU is approximate because it samples keys. |
| Persistence | RDB takes snapshots and can lose the time since the last one. AOF logs writes, and with a sync every second it can lose about one second. |
| Replication | It is asynchronous by default, so a failover can lose confirmed writes. |
| Cluster | Keys map to 16,384 hash slots, and each primary owns some slots. |

**Next follow-up:** How do you build a distributed lock with Redis, and is it safe?

**Answer:** I use `SET key token NX PX 30000`, and I release it with a script that deletes the key only if the token is still mine. It is not fully safe, because a long pause can outlast the TTL and a failover can lose the lock. If correctness depends on it, the protected store must also reject old holders with an increasing fencing token.

## 7. Kafka against message queues

**One-breath answer:** Kafka is a partitioned log that keeps records for a set time, and each consumer group tracks its own offset. A classic queue tracks each message and removes it after acknowledgment. I choose Kafka for ordered streams, replay and several independent readers, and I choose a queue for independent tasks that need retries, delays or priorities.

**Math:** In one consumer group, each partition goes to at most one consumer. With $P$ partitions, $C$ consumers, a rate $\mu$ per consumer and an arrival rate $\lambda$, the backlog $L$ changes at

$$
\frac{dL}{dt} = \lambda - \mu \cdot \min(C, P)
$$

A backlog drains in $L / (\mu \min(C,P) - \lambda)$ seconds. With 6,000,000 waiting records, 12 consumers at 1,000 per second and 10,000 arrivals per second, that is 3,000 seconds. A 20th consumer does not help when there are only 12 partitions.

**Intuition:** Kafka is a book with bookmarks, and each reader group keeps its own place. A queue is a tray of tickets, and a ticket leaves the tray when someone finishes it.

| Point | Kafka | Queue such as RabbitMQ or SQS |
|---|---|---|
| After consumption | The record stays until retention ends. | The message is deleted after acknowledgment. |
| Replay | Reset the offset. | It is not available in a classic queue. |
| Order | It holds inside a partition. | It weakens with several consumers or redelivery. SQS FIFO keeps it inside a message group. |
| Parallelism | It is limited by the number of partitions. | Add consumers freely. |
| One bad message | It blocks its partition until you skip it or send it to a dead-letter topic. | It is redelivered alone and then moves to a dead-letter queue. |
| Delay and priority | They are not built in. | They are common features, and support varies by product. |

Recent Kafka releases add share groups, which acknowledge records one by one and allow more consumers than partitions. RabbitMQ also has a log-like stream type. The two families now overlap, so name the feature that you need.

**Delivery behavior:**

- **At most once:** The consumer commits the offset before processing. A crash loses the record.
- **At least once:** The consumer commits after processing. A crash repeats the record.
- **Exactly once:** Kafka offers it for flows that read from Kafka and write back to Kafka, through idempotent producers and transactions. An outside database still needs idempotent writes, or the offset stored in the same transaction as the result.

**Next follow-up:** How do you make a consumer idempotent?

**Answer:** I give each event a unique id and insert that id in the same database transaction as the effect. A unique constraint rejects the repeat. For state updates, I keep a version per entity and ignore any event with an older version.

**Next follow-up:** How do you avoid losing a record on the producer side?

**Answer:** I use a replication factor of 3, `acks=all` and `min.insync.replicas=2`. A write is then confirmed only when at least two replicas have it, and the topic still accepts writes with one broker down. I also write the business row and the event in one database transaction with an outbox table.

## 8. RESTful API conventions

**One-breath answer:** URLs name resources with nouns, HTTP methods name the action, and status codes report the result. The server keeps no session state between requests. The most important detail is which methods are safe to retry.

| Method | Use | Safe | Idempotent |
|---|---|---|---|
| GET | read | yes | yes |
| POST | create or start an action | no | no |
| PUT | replace the full resource | no | yes |
| PATCH | change part of it | no | not guaranteed |
| DELETE | remove it | no | yes |

**Status codes to know:** 200, 201 with a `Location` header, 202 for accepted work, 204, 400, 401 for missing identity, 403 for missing permission, 404, 409 for a conflict, 412 for a failed precondition, 429 for a rate limit, 500 and 503.

**Math:** An operation $f$ is idempotent when

$$
f(f(x)) = f(x)
$$

`SET balance = 50` satisfies this, and `balance = balance - 10` does not. For paging, `OFFSET o LIMIT n` reads about $o + n$ entries. A cursor on an indexed key costs about $O(\log N + n)$ at any depth.

**Intuition:** A timeout does not tell the client whether the server did the work. An idempotent request can be sent again without harm.

**Next follow-up:** How do you make a payment POST safe to retry?

**Answer:** The client sends an idempotency key. The server inserts the key under a unique constraint in the same transaction as the payment, and it stores the response. A repeat returns the stored response. The same key with a different body gets an error.

**Next follow-up:** How do two clients avoid overwriting each other's edits?

**Answer:** The server returns an `ETag` with the resource, and the client sends it back in `If-Match`. If the version has changed, the server returns 412 and the client reloads.

## 9. WebSocket against Server-Sent Events

**One-breath answer:** SSE is a long HTTP response in which only the server sends events. WebSocket upgrades the connection to a two-way channel. I use SSE for feeds and token streams, and I use WebSocket when the client also sends often, as in chat, games or shared editing.

**Math:** Compare both with polling. With $n$ clients and a poll interval $T$, the load is $n/T$ requests per second and the average delay is about $T/2$. For $n = 100{,}000$ and $T = 5$ s, that is 20,000 requests per second for a delay of 2.5 s. Long connections use memory instead. At an assumed 20 KB per connection, 1,000,000 connections need about 20 GB.

**Intuition:** SSE is a radio broadcast, and WebSocket is a phone call. The phone call does more, and you must manage more of it.

| Point | SSE | WebSocket |
|---|---|---|
| Direction | server to client | both ways |
| Protocol | plain HTTP with `text/event-stream` | an HTTP upgrade, then its own frames |
| Data | UTF-8 text | text or binary |
| Reconnect | The browser reconnects and sends `Last-Event-ID`. | The application must do it. |
| Limits | HTTP/1.1 browsers allow about six connections per site, and HTTP/2 removes this problem. | Proxies need upgrade support, and idle links need heartbeats. |

| Workload | Choice | Reason |
|---|---|---|
| Model tokens streamed to a chat page | SSE style | The client sends one request and then only reads. |
| Live comments on a video | SSE, or WebSocket if the page already has one | Reads far outnumber writes, and a comment can be a normal POST. |
| Private chat with typing signals | WebSocket | Both sides send small messages often. |
| Progress of one long job | SSE or slow polling | Updates are rare and one-way. |

**Next follow-up:** How do you scale WebSocket servers past one machine?

**Answer:** Each connection lives on one server, so I keep a map from user to server or use a publish and subscribe layer between servers. Deploys must drain connections slowly. Clients reconnect with random backoff, so they do not all return in the same second.

## 10. MySQL against MongoDB, and a migration

**One-breath answer:** MySQL suits related data with joins, constraints and transactions over many rows. MongoDB suits a document that is read and written as one unit and whose fields vary. I would migrate only when the access pattern is document-shaped and a measured bottleneck remains after indexes, caching and schema fixes.

**Math:** Suppose one page needs an order and its $m$ items. MySQL reads one order row and $m$ item rows, which are close together if the item key starts with the order id. MongoDB reads one document. The gain comes from locality, and it disappears if most queries read items across orders. Embedded data has a cost too, because a value copied into $d$ documents needs $d$ writes when it changes.

**Intuition:** MySQL stores facts once and joins them at read time. MongoDB stores the answer in the shape of the page.

| Point | MySQL (InnoDB) | MongoDB |
|---|---|---|
| Model | tables with a fixed schema | documents up to 16 MB, with optional validation |
| Joins | They are central. | `$lookup` exists, but it is not the main path. |
| Transactions | They cover many rows and tables. | One document is atomic. Transactions over several documents exist since 4.0, at extra cost. |
| Sharding | It needs an application layer or a tool such as Vitess. | It is built in, and the shard key decides the balance. |
| Good fit | orders, payments, stock | catalogs with varied attributes, content, user settings |

**How to defend a migration with evidence:**

1. State the top queries, their rates, and the current p50, p99, CPU and I/O load.
2. Fix indexes and add a cache first, and measure again.
3. Replay real traffic against both stores with production-sized data on equal hardware.
4. Backfill the old rows and stream new changes from the database log.
5. Compare results in shadow reads, and then move reads over in small steps.
6. Move writes last, and keep a reverse stream to the old store. Before a rollback, stop writes and let that stream drain, because writes that are still in the stream would be missing from the old store.

**Next follow-up:** Is it true that MongoDB is faster because it has no schema?

**Answer:** That is not the reason. Both use B-tree style indexes, and both slow down when the working set leaves memory. A document read is faster when it replaces several reads. The comparison is fair only with equal durability settings, such as a majority write concern.

## 11. CAP

**One-breath answer:** When a network partition separates replicas, a system must either refuse some requests or risk returning stale or conflicting data. CAP calls these consistency and availability. Partitions cannot be ruled out, so the real choice is what each operation does during one.

**Math:** With $N$ replicas, a write quorum $W$ and a read quorum $R$, every read quorum meets every write quorum when

$$
R + W > N
$$

For $N = 3$ and $R = W = 2$, one replica can fail. If each replica is up with probability $p$, two of three are up with probability $3p^2(1-p) + p^3$, which is 0.9997 at $p = 0.99$. A consensus group such as Raft needs $2f + 1$ nodes to survive $f$ failures.

**Intuition:** Two shop clerks share one last item and the phone line fails. They can stop selling, or they can both sell it and apologize later.

**Terms to get right:** The C in CAP means linearizability, so a read sees the latest completed write. It is not the C in ACID, which means that a transaction keeps the database rules true. The A in CAP means that every working node answers, which is stricter than a normal uptime target.

**Per-operation choices:** Payments and stock deduction should refuse when they cannot confirm. Like counts, feeds and view counts can accept writes and merge them later.

**Next follow-up:** Does $R + W > N$ guarantee linearizable reads?

**Answer:** It does not guarantee them alone. Concurrent writes, clock-based conflict rules, failed partial writes and sloppy quorums can still return old values. Overlap is necessary in this design, and read repair before returning or a consensus protocol closes the gap.

**Next follow-up:** What does the choice look like without a partition?

**Answer:** PACELC describes it. Under a partition you choose availability or consistency, and otherwise you choose latency or consistency. A synchronous write to another region adds a round trip even on a healthy day.

## 12. Concurrency control and isolation

**One-breath answer:** Concurrency control keeps an invariant true when transactions overlap. Pessimistic control locks the row before the work. Optimistic control does the work and checks a version at the end. I use one atomic statement when it is enough, optimistic checks when conflicts are rare, and locks when they are common.

**Worked lost update:** Stock starts at 10.

| Step | T1 | T2 | Stock |
|---|---|---|---|
| 1 | reads 10 | | 10 |
| 2 | | reads 10 | 10 |
| 3 | writes 9 and commits | | 9 |
| 4 | | writes 9 and commits | 9 |

Two items were sold and the stock fell by one. Any of these three fixes works:

```sql
-- 1. Atomic update: the check and the write are one statement.
UPDATE item SET stock = stock - 1 WHERE id = 5 AND stock >= 1;

-- 2. Optimistic: zero changed rows means a conflict, so reload and retry.
UPDATE item SET stock = 9, version = 8 WHERE id = 5 AND version = 7;

-- 3. Pessimistic: the second transaction waits here.
SELECT stock FROM item WHERE id = 5 FOR UPDATE;
```

**Math:** Suppose conflicting writes reach a row at rate $\lambda$ and a transaction lasts $T$. A simple model gives the chance of a conflict and the expected number of attempts as

$$
p = 1 - e^{-\lambda T}, \qquad \mathbb{E}[\text{attempts}] = \frac{1}{1 - p} = e^{\lambda T}
$$

At $\lambda T = 0.1$ about 10% of attempts fail, and optimistic control is cheap. At $\lambda T = 5$ over 99% fail, so a lock or a queue is better.

**Intuition:** Optimistic control assumes that nobody else is editing and checks before saving. Pessimistic control locks the door first.

| Isolation level | What it still allows |
|---|---|
| Read uncommitted | dirty reads, plus everything that the next level allows |
| Read committed | non-repeatable reads, phantoms, lost updates, write skew |
| Repeatable read | It depends on the engine, and write skew is the usual remaining problem. |
| Serializable | none of these, at the cost of waiting or retries |

InnoDB defaults to repeatable read and PostgreSQL defaults to read committed. Both use multi-version concurrency control (MVCC), so a plain read uses a snapshot and does not block writers.

**Next follow-up:** Does repeatable read stop the lost update above?

**Answer:** In PostgreSQL it does, because the second writer gets a serialization error and must retry. In InnoDB it does not when the read is a plain `SELECT`, because the later write uses the value that the application computed. Use one of the three fixes.

**Next follow-up:** What is write skew?

**Answer:** Two transactions read the same condition and write different rows, so there is no direct conflict. For example, two doctors each see that another doctor is on call, and both leave. Serializable isolation prevents it, and so does locking the rows that the condition reads.

## 13. Locks and deadlock prevention

**One-breath answer:** A deadlock is a cycle of transactions that each wait for a lock that another one holds. I prevent it by taking locks in one global order and keeping transactions short. I also expect it to happen sometimes, so the code retries the whole transaction.

**Worked example:** T1 transfers from account A to B and locks A first. T2 transfers from B to A and locks B first. Each then waits for the other. If both lock the smaller account id first, one of them waits at the start and no cycle can form.

**Math:** A deadlock needs four conditions: mutual exclusion, hold and wait, no preemption and circular wait. Give each lock a rank $o(\cdot)$ and always acquire in increasing rank. A cycle would then require

$$
o(l_1) < o(l_2) < \dots < o(l_k) < o(l_1)
$$

This is impossible, so circular wait cannot occur.

**Intuition:** If everyone goes around the table in the same direction, no two people can block each other.

**Practical steps:**

- Lock rows in a fixed order, such as ascending primary key.
- Keep network calls out of transactions.
- Index the columns in the `WHERE` clause. Under repeatable read, InnoDB locks the entries that it scans, so a missing index can lock far more rows than the statement changes.
- Set a lock timeout, and retry with random backoff.

**Next follow-up:** What does InnoDB do when a deadlock happens?

**Answer:** It finds the cycle in the wait graph and rolls back one transaction, usually the one that changed fewer rows. The client gets error 1213 and should retry the whole transaction. A plain lock wait that runs too long gives error 1205 instead.

**Next follow-up:** How do gap locks matter?

**Answer:** Under repeatable read, a locking range read in InnoDB also locks the gaps between index entries. This stops other transactions from inserting rows into the range. Two transactions can hold the same gap and then block each other's inserts, which is a common deadlock.

## 14. Logging that is safe in production

**One-breath answer:** I write structured logs with a request id, a level, a stable event name and the duration. I never log secrets or personal data. The logger writes through a bounded buffer, so a slow disk cannot stop the service.

**Math:** The daily volume for $Q$ requests per second, $l$ lines per request and $b$ bytes per line is

$$
V = 86400 \cdot Q \cdot l \cdot b
$$

At 10,000 requests per second, 5 lines and 500 bytes, this is about 2.16 TB per day. Keeping all errors and 1% of successful requests cuts the volume by nearly 99% when errors are rare.

**Intuition:** Engineers search logs during an incident, and the lines are copied to many systems. A line must be easy to search, and it must be harmless if it leaks.

**Rules:**

- Log an allow-list of fields. A deny-list misses the next new field.
- Mask or drop tokens, passwords, card data, phone numbers and full request bodies.
- Escape line breaks in user input, so that nobody can forge a log entry.
- Pass the request id through every service and message.
- Rotate files and limit retention and access.
- Use metrics for counts and alerts, traces for time across services, and logs for the details of one event.

**Next follow-up:** What should the logger do when its buffer is full?

**Answer:** It should drop debug and info lines first and count the drops in a metric. Audit records are different, because losing one can break a legal or financial duty. They belong in a durable store, in the same transaction as the action.

## 15. TCP against UDP

**One-breath answer:** TCP gives an ordered, reliable byte stream with flow control and congestion control. UDP sends separate datagrams and promises none of that. I use TCP when every byte matters, and UDP when late data is useless or when the application builds its own reliability.

**Math:** TCP has at most one window of data in flight per round trip:

$$
\text{throughput} \le \frac{\text{window}}{\text{RTT}}
$$

A 64 KB window with a 100 ms round trip allows about 5.2 Mbit/s on any link, so window scaling matters. The minimum header is 20 bytes for TCP and 8 bytes for UDP. The TCP handshake costs one round trip before data flows.

**Intuition:** TCP is a tracked parcel service that delivers in order. UDP is a stack of postcards.

**Fit:** Web pages, databases and file transfer use TCP. Video calls, games and most DNS lookups use UDP. HTTP/3 runs on QUIC, which adds reliability, encryption and independent streams on top of UDP.

**Next follow-up:** Why did HTTP/3 leave TCP?

**Answer:** HTTP/2 puts many streams on one TCP connection, so one lost packet holds back all of them. QUIC tracks loss per stream, so the other streams continue. It also joins the transport and TLS handshakes, which saves a round trip.

## 16. C++ against Go

**One-breath answer:** C++ gives control over memory and layout, and the programmer owns safety. Go gives garbage collection, cheap goroutines and fast builds, and it accepts some runtime overhead. I would choose C++ for a latency-critical engine and Go for a network service with many concurrent requests.

| Point | C++ | Go |
|---|---|---|
| Memory | Destructors and smart pointers free objects at a known point. Misuse is undefined behavior. | A concurrent garbage collector frees objects. Escape analysis keeps some of them on the stack. |
| Concurrency | OS threads, mutexes and atomics, plus stackless coroutines since C++20. | Goroutines on a runtime scheduler, with channels and mutexes. |
| Compilation | Headers and templates make builds slow, and optimization is strong. | Packages build quickly, and the result is usually one static binary. |
| Runtime | It is small and has no collector. | The binary includes the scheduler and the collector. |
| Errors | Exceptions or return values. | Error values, with `panic` for bugs. |

**Math:** A goroutine starts with a stack of about 2 KB that can grow, so 100,000 of them start at about 200 MB. The same number of threads with 8 MB stacks would reserve about 800 GB of address space. With the default `GOGC=100`, the next collection starts when the heap reaches about twice the live heap.

**Intuition:** In C++ the programmer decides when memory is freed and which thread does the work. In Go the runtime makes both decisions.

**Next follow-up:** Does Go prevent data races?

**Answer:** It does not. Two goroutines can still write the same variable without a lock, and a plain map can crash under concurrent writes. The race detector finds the races that a test actually runs.

## 17. Elasticsearch: inverted index and mapping

**One-breath answer:** An inverted index maps each term to the sorted list of documents that contain it. A search looks up the lists for its terms, combines them and scores the results. The mapping decides how each field is split into terms, so it decides which queries can work.

**Math:** The default score is BM25. For term $t$ with frequency $f$ in document $D$:

$$
\text{score}(D, q) = \sum_{t \in q} \ln\!\left(1 + \frac{N - n_t + 0.5}{n_t + 0.5}\right) \cdot \frac{f\,(k_1 + 1)}{f + k_1\left(1 - b + b\,\frac{|D|}{\text{avgdl}}\right)}
$$

Here $N$ is the number of documents, $n_t$ is the number that contain $t$, and the usual values are $k_1 = 1.2$ and $b = 0.75$. Recent Lucene versions drop the constant factor $(k_1 + 1)$, which does not change the ranking.

**Intuition:** It is the index at the back of a book. You look up a word and get page numbers, so you never read the whole book.

**Mapping choices to defend:**

- Use `text` for full-text search, because it is split into terms. Use `keyword` for exact filters, sorting and grouping.
- Turn off indexing for fields that nobody searches.
- Control dynamic mapping, because free-form keys can create thousands of fields.
- Choose the number of primary shards from the expected size. It is fixed when the index is created, and a change needs a split, a shrink or a reindex.

**Next follow-up:** Why is a new document not searchable at once?

**Answer:** New documents go to a memory buffer and a transaction log. A refresh, every second by default, turns the buffer into a searchable segment. Segments never change, so a delete only marks a document, and a later merge removes it.

**Next follow-up:** How does the engine combine two terms with AND?

**Answer:** Both lists are sorted by document id. It starts with the shorter list and uses skip data to jump ahead in the longer one. The cost depends mostly on the rarer term.

## 18. Polymorphism in plain C

**One-breath answer:** I build the virtual table by hand. Each object starts with a pointer to a constant struct of function pointers, and a call goes through that pointer. Each derived struct keeps the base struct as its first member, so a base pointer can be converted back safely.

```c
#include <stdio.h>

typedef struct Shape Shape;
typedef struct {
    double (*area)(const Shape *self);
    const char *name;
} ShapeOps;                              /* the vtable */

struct Shape { const ShapeOps *ops; };   /* the base class */

typedef struct { Shape base; double w, h; } Rect;   /* base comes first */

static double rect_area(const Shape *s) {
    const Rect *x = (const Rect *)s;
    return x->w * x->h;
}

static const ShapeOps RECT_OPS = { rect_area, "rect" };

int main(void) {
    Rect a = { { &RECT_OPS }, 2.0, 3.0 };
    const Shape *s = &a.base;
    printf("%s %.2f\n", s->ops->name, s->ops->area(s));   /* rect 6.00 */
    return 0;
}
```

**Math:** With $n$ objects of a type that has $v$ virtual functions and pointer size $w$, one shared table costs $n w + v w$ bytes. Function pointers stored in every object cost $n v w$ bytes. For $n = 10^6$, $v = 5$ and $w = 8$, that is about 8 MB against 40 MB.

**Intuition:** The object carries a card that says which rule book to use. All objects of one type share the same book.

**Next follow-up:** What does C++ add beyond this?

**Answer:** The compiler fills in the table pointer in each constructor and checks the types. It also handles virtual destructors and adjusts pointers for multiple inheritance. In C, forgetting to set `ops` leads to a crash at run time.

**Next follow-up:** What does a virtual call cost?

**Answer:** It costs two dependent loads and an indirect jump. The larger loss is usually that the compiler cannot inline the function. A correctly predicted call in a hot loop is still cheap.

## 19. Vector growth and the 1,000,000 record store

**One-breath answer:** A `vector` keeps its elements in one contiguous block. When the block is full, it allocates a larger one and moves everything. Growth by a constant factor makes the total move cost linear, so `push_back` is amortized O(1), although one call can cost O(n).

**Math:** With growth factor $g$ and $n$ appends, the total number of moved elements is

$$
\sum_{i=0}^{k} g^i < \frac{g}{g - 1}\, n, \qquad g^k < n
$$

For $g = 2$ this is under $2n$. Appending 1,000,000 items from capacity 1 causes 20 reallocations and moves 1,048,575 elements. Growing by a fixed step $c$ costs about $n^2 / (2c)$ moves, which is quadratic.

**Intuition:** Each doubling is expensive, but it pays for as many cheap appends as the vector already holds.

**The record store:** For dense ids from 0 to 999,999, a plain array with a presence flag is enough. For sparse keys, I use a hash map from key to position plus a packed array of records. Deletion moves the last record into the hole, so it stays O(1).

```python
import random

class RecordStore:
    def __init__(self):
        self.pos = {}       # key -> index into rows
        self.rows = []      # (key, value) pairs with no holes

    def get(self, key, default=None):
        i = self.pos.get(key)
        return default if i is None else self.rows[i][1]

    def put(self, key, value):
        i = self.pos.get(key)
        if i is None:
            self.pos[key] = len(self.rows)
            self.rows.append((key, value))
        else:
            self.rows[i] = (key, value)

    def delete(self, key):
        i = self.pos.pop(key, None)
        if i is None:
            return False
        last = self.rows.pop()
        if i < len(self.rows):          # the deleted row was not the last one
            self.rows[i] = last
            self.pos[last[0]] = i
        return True

    def __contains__(self, key):
        return key in self.pos

    def __len__(self):
        return len(self.rows)

    def random_key(self):
        return random.choice(self.rows)[0]   # raises IndexError when empty
```

`get` and `contains` are O(1) on average, and `size` and `random_key` are O(1). `put` and `delete` are amortized O(1) on average, because the hash map and the array sometimes resize.

**Next follow-up:** How do you avoid the resize pause?

**Answer:** The size is known, so I call `reserve(1000000)` once and no append reallocates. If the size is unknown and pauses matter, I use a chunked array that adds fixed blocks and never moves old elements. A hash table can also move a few buckets on each operation, as Redis does.

**Next follow-up:** What happens to pointers and iterators when the vector grows?

**Answer:** All of them become invalid, because the elements move to new memory. I store indexes instead. The vector moves elements only if their move constructor is `noexcept` or they cannot be copied, and otherwise it copies them.

**Next follow-up:** Why not grow by a factor of 2 in every library?

**Answer:** A factor of 2 needs fewer reallocations, and up to half of the block can be unused. A factor of 1.5 wastes less memory and lets later allocations reuse freed blocks. GCC and Clang libraries use 2, and Microsoft's library uses 1.5.

## 20. The path-sum closer

**One-breath answer:** For a root-to-leaf target, I subtract each value on the way down and test for zero at a leaf. For any downward path, I count prefix sums on the current root-to-node path with a hash map.

```python
from collections import defaultdict

def has_path_sum(node, target):
    if node is None:
        return False
    rest = target - node.val
    if node.left is None and node.right is None:
        return rest == 0
    return has_path_sum(node.left, rest) or has_path_sum(node.right, rest)

def count_path_sum(root, target):
    seen = defaultdict(int)
    seen[0] = 1

    def walk(node, prefix):
        if node is None:
            return 0
        prefix += node.val
        found = seen[prefix - target]
        seen[prefix] += 1
        found += walk(node.left, prefix) + walk(node.right, prefix)
        seen[prefix] -= 1               # leave this root-to-node path
        return found

    return walk(root, 0)
```

**Math:** The path from node $u$ down to node $v$ has sum $S(v) - S(\text{parent}(u))$, where $S$ is the prefix sum from the root. So for each $v$ we count ancestors whose prefix equals $S(v) - \text{target}$. Both functions take $O(n)$ time, and the first uses $O(h)$ stack space. The second also stores its prefix sums, which takes $O(n)$ space here because zero counts stay in the map.

**Intuition:** This is the subarray-sum trick applied to one root-to-node path at a time.

**Next follow-up:** Why must the count be reduced on the way back up?

**Answer:** A prefix from the left subtree is not an ancestor of a node in the right subtree. Without the decrement, the code would count paths that turn a corner. Python stops at about 1,000 nested calls by default, so both functions fail on a longer chain of nodes. For such a tree I replace the recursion with an explicit stack.

## Rapid-fire

1. **What is a clustered index?** It is an index whose leaves hold the full rows. InnoDB clusters on the primary key.
2. **Why prefer an increasing primary key in InnoDB?** New rows go to the last page, so there are fewer page splits. Random UUID keys scatter the writes.
3. **Is an index on `(a)` needed when `(a, b)` exists?** Usually it is not, because `(a, b)` serves every query on `a`.
4. **Does `SELECT *` hurt a covering index?** It does, because the index no longer holds every column that the query needs.
5. **How do you find a missing index?** I check the slow query log and run `EXPLAIN`. I look for a full scan, a large row estimate or an extra sort.
6. **Why is deep `OFFSET` paging slow?** The engine reads and throws away all the skipped rows. A cursor on the last seen key avoids it.
7. **Should a write update the cache or delete the key?** It should delete the key, because concurrent updates can land in the wrong order.
8. **What is write-through?** Each write goes through the cache to the database before it is confirmed. Reads stay fresh and writes are slower.
9. **What is write-back?** The cache confirms the write and saves it later. It is fast, and a crash can lose data.
10. **LRU or LFU?** LRU follows recent use. LFU protects popular keys from a one-time scan.
11. **How do you handle a hot key that one Redis node cannot serve?** I add a short-lived local cache, or I keep several copies of the key on different nodes.
12. **Does Kafka keep a global order?** It does not. Order holds inside a partition, so related events must share a key.
13. **What happens when you add partitions to a keyed topic?** The key-to-partition map changes, so old and new events of one key can sit in different partitions.
14. **What triggers a rebalance?** A consumer joins, leaves or misses its heartbeat, or it takes too long between polls.
15. **What is a dead-letter queue?** It holds messages that failed several times, so that they stop blocking the rest.
16. **Why does Kafka write so fast to disk?** It appends sequentially, batches records and relies on the operating system's page cache.
17. **What is the difference between 401 and 403?** A 401 means that the server does not know who you are. A 403 means that it knows and refuses.
18. **What is the difference between 502 and 504?** A 502 means that the gateway got a bad reply from upstream. A 504 means that it got no reply in time.
19. **Is DELETE idempotent if the second call returns 404?** It is, because the state on the server is the same after both calls.
20. **Can a system give up partition tolerance?** It cannot if it runs over a real network, because a partition is an event and not a choice.
21. **What is a phantom read?** A repeated range query returns new rows that another transaction inserted.
22. **What is two-phase locking?** A transaction takes all its locks before it releases any. It gives serializable results, and it can deadlock.
23. **What is the difference between a mutex and a semaphore?** A mutex has one owner. A semaphore lets up to $k$ holders in.
24. **What is an ABA problem?** A value changes from A to B and back, so a compare-and-swap misses the change. A version counter fixes it.
25. **What is `TIME_WAIT` for?** The side that closes first waits, so that late packets cannot reach a new connection and a lost final acknowledgment can be repeated.
26. **Why do retries need jitter?** Without it, all clients retry at the same moment and overload the server again.
27. **What does a C++ class with a virtual function need when you delete it through a base pointer?** It needs a virtual destructor, or the behavior is undefined.
28. **What is the load factor of a hash table?** It is the number of entries divided by the number of buckets. A resize keeps it bounded and keeps lookups at O(1) on average.

## How the interviewer grades it

- **Strong:** The candidate gives a timeline or a number, names the failure case, and says when the choice would be wrong.
- **Weak:** The candidate recites definitions, claims exactly-once delivery without limits, or says "add an index" with no query.
