# b118: Spoken backend fundamentals: indexes, caches, CAP, messaging

**Kind:** ml-fundamentals (a spoken backend quiz, so this label is an approximate fit). **Topic:** ML system design. **Roles:** SWE, including e-commerce backend and TikTok backend interns. **Level:** includes intern rounds. **Round:** phone screen and onsite deep dive. **Reported month:** Aug to Nov 2026. **Mentions:** 7. **Difficulty:** medium.

**Source:** a reported ByteDance interview (Aug to Nov 2026).

## Problem

The interviewer asks a chain of short spoken questions about how production backends work. A definition alone does not pass. Each answer needs the mechanism, a concrete case, and the cost of the choice.

1. **Project schema:** Describe the tables of one of your own projects. Justify each index by naming the query that it serves.
2. **Index rules:** Explain the left-prefix rule for composite indexes and explain what a covering index is. Then decide whether a given SQL predicate can use a given index.
3. **Caching:** Explain how cache-aside keeps a cache and a database close to consistent, and where it fails. Explain cache breakdown and cache avalanche, and say how you reduce each one.
4. **Messaging:** Compare Kafka with a message queue. Cover delivery behavior and the trade-offs on the consumer side.
5. **Web interfaces:** State the conventions of a RESTful API. Compare WebSocket with Server-Sent Events (SSE), and choose one for specific workloads.
6. **Data stores:** Compare MySQL with MongoDB. Defend a migration between them with the shape of the workload and with measured performance.
7. **Distribution and concurrency:** Explain CAP, concurrency control, locking and deadlock prevention. Explain how to log safely in production.

## Examples

The source gives no example. The data below was written for this bank, so that the index questions have something concrete to work on.

```text
Table:   orders(id PRIMARY KEY, user_id, status, created_at, amount, note)
Index:   idx_u_s_c (user_id, status, created_at)

P1: WHERE user_id = 7
P2: WHERE status = 'paid'
P3: WHERE status = 'paid' AND user_id = 7
P4: WHERE user_id = 7 AND created_at > '2026-01-01'
P5: WHERE user_id = 7 AND status > 'n' AND created_at > '2026-01-01'
P6: WHERE user_id = 7 AND status = 'paid' ORDER BY created_at DESC LIMIT 20
P7: WHERE user_id + 1 = 8
P8: SELECT status, created_at ... WHERE user_id = 7
```

For each predicate, say which index columns narrow the search, and say whether the query must also visit the table.

## Constraints

- The quiz is spoken, and there is no code to submit for the main questions.
- Questions are mixed into the resume discussion, and any infrastructure on the resume can be asked about.
- The quiz can take most of the round, even for interns, and it can come before the coding problem.

## Variants

- **E-commerce backend intern screen:** Short questions are mixed into the resume discussion. The candidate compares TCP with UDP and says when each one fits. The candidate also compares C++ with Go in memory management, concurrency model, compilation and runtime. If Elasticsearch is on the resume, the interviewer asks why the index and mapping were designed that way, and how an inverted index works.
- **Measurement and signal-privacy intern, second round:** This round mixes fundamentals, a scenario and coding.
  - The interviewer asks standard Redis questions.
  - The interviewer asks how plain C can imitate the polymorphism of C++.
  - The scenario has about 1,000,000 records and needs `get`, `put` and several related operations in O(1). The intended discussion was how a C++ `vector` grows, including resizing and amortized cost.
  - The round ends with a coding problem about path sums in a binary tree. The report does not give the exact problem.
- **Backend intern at TikTok, first onsite round:** The interviewer asks why a database needs indexes, and why indexing every column is a bad idea.

## Follow-ups

The candidate's report confirms the first two questions. The source adds the last three, and the report does not confirm them.

1. Why does a database need indexes?
2. Why is it a bad idea to index every column?
3. Which kinds of operations does an index speed up?
4. What does an index cost in write speed, in storage and in the work of the query planner?
5. How does the choice change for a column with many distinct values, for a column with few distinct values, and for columns that are often filtered together?

## Assumptions

- **Database engine:** The reports do not name one for the index questions. The answers use MySQL with InnoDB, and they point out where PostgreSQL differs.
- **Cache:** The answers assume Redis in front of a relational database, with a time to live (TTL) on every key.
- **"Message queue":** The answers take this to mean a broker that tracks each message and removes it after acknowledgment, such as RabbitMQ or Amazon SQS.
- **Breakdown and avalanche:** Breakdown means that one hot key expires. Avalanche means that many keys expire together or that the cache itself fails. The answers add cache penetration, because it usually comes up next.
- **Migration direction:** The report does not say which way the migration goes. The answers cover MySQL to MongoDB and explain when to refuse it.
- **Related O(1) operations:** The report does not list them. The answers choose `get`, `put`, `delete`, `contains`, `size` and a uniform random pick.
- **Record keys:** The answers cover dense integer keys, which need only an array, and sparse keys, which need a hash map plus an array.
- **Path-sum problem:** The report does not specify it. The answers cover a root-to-leaf target check and a count of downward paths with a target sum. Entry b014 covers the maximum path sum.
