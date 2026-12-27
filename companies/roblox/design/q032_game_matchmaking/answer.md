# q032: Matchmaking for multiplayer games, answer

**Short version:** Split tickets into pools by hard rules only: game, mode, region group and build. Give each pool one matcher that works in memory, and treat skill as a soft window that widens with waiting time. Split a pool only when it is hot, and use a random hash for the split. Protect every group with one atomic claim that also checks the matcher's fencing number. Then allocate a server from a warm pool, using the match id and an attempt number as the idempotency key.

All traffic numbers below are my planning assumptions. The report gave none.

## **Clarify:**

I would ask these questions, and I give the answer I would assume:

- **Is 16 the team or the match?** I assume 16 players per match in 2 teams of 8, and I keep both numbers in configuration.
- **Which matters more, wait or fairness?** Fairness comes first for the first 10 seconds or so. After that, the allowed skill gap grows with time.
- **Can friends queue together?** Yes, up to one team, and a party stays together.
- **What does a new server mean?** It is a fresh process for each match. A warm pool hides the start time.
- **Do players join running matches?** That is out of scope for ranked play. I cover it as an extension.

**Functional requirements:** join a queue, cancel, see status, form balanced teams, allocate a server, and deliver a join token.

**Non-functional requirements:**

- A player has at most one active match. This is the strict rule.
- The median wait is under 20 seconds, and the 95th percentile is under 60 seconds, in busy pools.
- The loss of one matcher delays its pool by seconds and loses no ticket.
- One popular game cannot slow the others.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Average requests | 50,000,000 / 86,400 | about 580 per second |
| Peak requests | 580 x 5 | about 2,900, so plan for 3,000 per second |
| Matches at peak | 3,000 / 16 | 187.5 per second |
| Waiting tickets at peak | 3,000 x 20 s (Little's law) | 60,000 |
| Ticket memory at peak | 60,000 x 500 bytes | 30 MB |
| Matches running at peak | 187.5 x 600 s | 112,500 |
| Players in matches at peak | 112,500 x 16 | 1.8 million |
| Game hosts at 32 matches each | 112,500 / 32 | about 3,520 |
| Ticket writes at 6 per ticket | 3,000 x 6 | 18,000 per second |
| Event target | 10,000 / 16 | 625 matches per second |

**What the numbers say:** The whole queue fits in the memory of one machine. We partition for failure isolation, write load and hot games. Storage size is not the reason.

**The number that decides partitioning:** Suppose a pool receives `r` players per second and we cut it into `k` equal parts. Each part needs about `16 * k / r` seconds to collect 16 players.

| Pool rate | k = 1 | k = 10 |
|---|---|---|
| 240 per second | 0.07 s | 0.67 s |
| 3.2 per second | 5 s | 50 s |

A quiet game cannot afford ten fixed skill buckets. This is my main argument against partitioning by skill from the start.

## **API:**

```text
POST /v1/tickets
  Idempotency-Key: <uuid>
  { game_id, mode_id, party_id?, build, region_rtts_ms: {us-east: 31, us-west: 78} }
  -> 202 { ticket_id, state: "WAITING", estimated_wait_s }

GET /v1/tickets/{ticket_id}
  -> { state, version, match?: { match_id, server_address, join_token } }

DELETE /v1/tickets/{ticket_id}
  -> 200 CANCELLED, or 409 when the ticket is already matched

Push to client: ticket_updated { ticket_id, state, version }

Internal:
  Allocate(match_id, attempt, region, build)   idempotent on (match_id, attempt)
  ServerReady(match_id, attempt, server_id, address)
  MatchEnded(match_id, result)             idempotent on match_id
```

- The server looks up the skill rating and party members. It never trusts a rating sent by the client.
- The client reports round-trip times, and the edge checks them against its own measurement, because players may fake them.
- Push gives speed. The `GET` call is the source of truth when a push is lost, and `version` lets the client drop old updates.
- The join token is signed, short-lived, and tied to one player and one match.

## **Data model:**

```text
player_active   key: player_id
                { ticket_id | match_id, expires_at, version }

ticket          partition: shard_id   sort: ticket_id
                { party[], size, skill, uncertainty, rtts, enqueued_at,
                  state, match_id?, version }

shard           partition: shard_id   (same partition as its tickets)
                { epoch, owner }

match           partition: shard_id   sort: match_id
                { tickets[], teams[][], region, state, attempt, server_id?, deadline }

pool_config     key: pool_id
                { players_per_match, teams, window rule, shard_count, map_version }
```

**Ticket states:** `WAITING -> MATCHED -> READY -> DONE`. A failed allocation moves `MATCHED` back to `WAITING` and keeps the first `enqueued_at`. `CANCELLED` and `EXPIRED` are end states that a ticket reaches only from `WAITING`. `MOVING` and `MOVED` appear only while a ticket changes shards, as deep dive 1 explains.

**Finding a ticket:** The ticket id contains its first shard id, so a status or cancel call goes straight to one partition. A `MOVED` row stores the new shard id, and the call follows it.

**Match states:** `PROPOSED -> ALLOCATED -> RUNNING -> ENDED`, or `ABORTED`.

**Store choice:** I need conditional writes, transactions inside one partition, and replication that survives a node loss. A replicated key-value or SQL store that is partitioned by `shard_id` fits. Tickets, the match row and the epoch share a partition, so a claim never needs a cross-partition transaction.

**One ticket per player:** Creation first writes `player_active` for each party member, only if no live entry exists. Then it inserts the ticket. These rows sit in different partitions, so a crash can leave a reservation without a ticket. A retry with the same key finishes the work, and otherwise the short expiry frees the player. The reservation is extended while the ticket or match is alive.

## **Architecture:**

```text
 Clients
   |  join / cancel / status            ^ push updates
   v                                    |
 API gateway ----------------------> Connection gateway
   |                                    ^
   v                                    |
 Ticket service ---> Rating service     |
   |   |  \--------> Party service      |
   |   v                                |
   | player_active store                |
   v                                    |
 Ticket store (partition = shard) ------+---> change stream ---> analytics
   ^          ^                                    |
   | load     | atomic claim (epoch + tickets)     |
   |          |                                    v
 Matcher workers (one owner per shard)      Match coordinator
   ^                                               |
   | lease + epoch                                 | Allocate(match_id, attempt)
 Lease service                                     v
                                     Fleet manager ---> warm pool ---> game server
                                                                          |
 Rating service <------------------ MatchEnded(result) ------------------+
```

**Normal path:**

1. The ticket service validates the request, reads party and rating, and reserves each player.
2. It picks a shard from the pool configuration and writes the ticket as `WAITING`.
3. The shard's matcher sees the new ticket and adds it to an in-memory list sorted by skill.
4. On each tick, about once per second, the matcher forms groups and balances the teams.
5. It claims each group with one transaction, which also writes the match as `PROPOSED`.
6. The coordinator reads the change stream and asks the fleet manager for a server.
7. The server reports ready. The coordinator marks the match and tickets, and the clients receive the address and token.
8. The players connect. When the match ends, the server sends the result to the rating service.

## **Deep dives:**

### 1. Queue partitioning

**Hard keys make the pool:** The pool id is `(game, mode, region group, build)`. Players who differ in one of these cannot play together, so this split costs no match quality. Platform or safety rules join the key only when they strictly forbid mixing.

**Skill stays soft:** Two players at 1499 and 1501 should meet. A fixed boundary at 1500 would keep them apart, so skill is a window inside the pool.

**One owner per shard:** One matcher sees all tickets in its shard and needs no locks between threads. Consistent hashing spreads many small pools across the workers, and a large pool can have its own worker.

**Is one owner fast enough?** Take a game with 20% of peak traffic and 40% of it in one region group. It receives 3,000 x 0.2 x 0.4 = 240 tickets per second, and 240 x 20 = 4,800 tickets wait. That is a small sorted list. In an event, half of 10,000 per second goes to one game and 40% of that to one group. The pool then receives 2,000 per second and holds 40,000 tickets. I would split it and confirm the limit with a load test.

**How to split a hot pool:**

| Option | Good | Bad |
|---|---|---|
| Fixed skill bands | Each worker sees close skills | Edges separate similar players, and middle bands are much fuller |
| Bands with overlap | Edges are softer | One ticket is visible to two workers, so claims conflict |
| Random hash of ticket id | Load is even, no edges, one owner per ticket | Each shard sees only a part of the pool |

I choose the random hash. A hot pool has many players at each common skill, so 4 shards of 10,000 tickets still give close matches. Rare skills are the exception. Tickets in the far tails, such as the top and bottom 1%, all go to shard 0, where they can find each other. The shard 0 worker also receives its normal share, so I give it slightly less of the hash range.

**How to change the shard count:** Increase `map_version` in the pool configuration. New tickets use the new map, and old shards keep matching until they are empty. When a pool shrinks, a removed shard may hold too few tickets to finish. A mover then inserts each ticket in its new shard as `MOVING`, marks the old copy `MOVED`, and activates the new copy. Only an active `WAITING` copy can be claimed, and a sweeper finishes a move that stopped halfway. I split above about 20,000 waiting tickets and merge below about 5,000, and the gap stops the pool from switching back and forth.

### 2. Forming a fair group

**The window:** A ticket accepts a spread of `min(400, 100 + 10 * seconds_waited)` rating points. It reaches the limit after 30 seconds. The numbers are starting values to tune per game.

**The mutual rule:** The spread of a group must fit the smallest window of its members. A player who just joined is then not pulled into a poor match to rescue somebody else. The rule has a cost. In a busy pool, newcomers match within seconds and never reach a wide window, so a player with a rare rating could wait forever. After 60 seconds, I therefore let a ticket's own window apply to one group, even if the newcomers in it have smaller windows. A hard cap of 400 points still holds.

```text
each tick:
  drop cancelled tickets from the in-memory list
  for anchor in tickets ordered by enqueued_at:       # oldest first
      if anchor already used in this tick: continue
      near = unused tickets inside anchor's window, closest skill first
      group = choose whole parties from near that
                - respect the mutual window
                - share a data center within the latency limit
                - contain no blocked pair
                - pack exactly into 2 teams of 8
      if group found:
          teams = best_split(group)
          claim(group, teams)
```

- **Oldest first:** This order limits starvation, because the longest wait gets the first choice.
- **Packing:** Parties of 5, 5 and 6 total 16 but cannot make two teams of 8. The matcher therefore checks that some set of parties sums to exactly 8. I cap the candidate list, for example at 64 tickets, to bound the time.
- **Balancing:** With 16 solo players there are C(16, 8) / 2 = 6,435 ways to form two teams. The matcher can try them all and keep the smallest difference in average skill. Parties reduce the number of choices.
- **Party skill:** A plain average hides one very strong member. I use the average plus a small bonus for playing together, and I limit the skill range inside a ranked party.
- **New players:** A high uncertainty value marks a new player. The matcher spreads such players across both teams, and the rating moves faster in early games.

### 3. No double placement

**A lock alone is not enough:** The lease service gives one worker the shard for 10 seconds at a time. The worker may pause for 15 seconds, and a second worker takes over. The first one then wakes up and still believes that it owns the shard.

**Fencing fixes this:** Every new owner raises the shard's `epoch` in the store. Each claim carries the epoch that the worker received.

```text
transaction on partition shard_id:
  require shard.epoch == my_epoch
  for each ticket in group:
      require ticket.state == WAITING and ticket.version == seen_version
      set ticket.state = MATCHED, ticket.match_id = match_id
  insert match { match_id, teams, state = PROPOSED, deadline }
```

The transaction commits completely or changes nothing. An old owner fails the first check. A cancel that arrives at the same time also changes the ticket's state, so exactly one of the two wins. The lease is for efficiency, and the transaction is what keeps the data correct.

If the claim fails because one player cancelled, the matcher removes that ticket and tries the group again. If the reply times out, the matcher reads the match row by its id to learn the result.

### 4. From a group to a new server

**Warm pool:** Assume that a cold start takes 30 seconds. At peak, 187.5 x 30 = 5,625 matches would begin during one start time. I keep that many processes ready and add 20%, which gives 6,750. At 32 per host this is about 211 hosts, or 6% of the 3,520 hosts in use. The target follows the forecast arrival rate in each region.

**One server per match:** The fleet manager stores `(match_id, attempt) -> server_id` with a conditional insert. A retry of the same attempt gets the same server back. The coordinator raises `attempt` in the match row before it tries another data center, and it accepts a server only from the current attempt. A server that has been assigned never returns to the pool, and it exits after its match.

**Failure steps:** The coordinator is a small durable state machine.

1. It asks the best data center for a server and allows 5 seconds.
2. It then tries the next data center that fits every player's latency limit. It raises the attempt number and releases the earlier request, so a late server is ignored and closed.
3. If no server is found, it marks the match `ABORTED` and returns the tickets to `WAITING` in one transaction. They keep their first queue time, so they are matched early.

The game server accepts a player only when the token names its own match and that match has not been aborted. This is the last guard against a late message.

### 5. Regions

A region group such as North America is one pool, so its players share one larger queue. Each ticket carries round-trip times to the data centers. For each group, the matcher picks the data center with the smallest worst-case time, under a limit such as 100 ms.

After about 30 seconds in a thin pool, a ticket can move to a second region group if its latency allows it and the player has agreed. The ticket moves and is never copied. It keeps one owner, and the claim stays inside one partition. The cost is that a moved ticket leaves its first pool.

## **Trade-offs:**

- **Soft skill window or skill buckets:** The window gives better matches at the edges and works in quiet pools. Buckets are simpler, and they would be fine for a very busy game with few ranks.
- **One owner or many matchers on a shared queue:** One owner gives simple code and no conflicts, but a failover pauses the shard. Many matchers stay available, but they waste work when their groups overlap.
- **Tick or instant matching:** A one-second tick sees more players and finds better groups. It adds about half a second on average, which is small next to a 20-second target.
- **Durable store or a memory store:** A memory store with scripts is faster. With asynchronous replication it can lose a claim during failover, and then a player could be matched twice. I pay a few milliseconds for the durable claim.
- **Claim before allocation or after:** Claiming first means a failed allocation must return the tickets. Allocating first would waste servers each time a claim fails. I claim first, because warm servers make allocation failures rare.
- **Warm pool or cold start:** The pool costs about 6% more hosts in this estimate, and it removes about 30 seconds from every wait.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Matcher dies | Its shard pauses | The lease ends within 10 s. A new owner raises the epoch and loads the tickets. For 10,000 tickets that is 5 MB. |
| Matcher pauses, then wakes | Two workers act as owner | The epoch check rejects the old one |
| Coordinator dies after a claim | The match stays `PROPOSED` | Another coordinator resumes from the stream, and a sweeper finds matches past their deadline |
| Fleet has no capacity | Groups cannot start | Slow down matching, show a longer estimate, and keep tickets waiting instead of cycling them |
| Client loses its connection | A ghost ticket could ruin a match | The gateway reports the loss. The ticket is cancelled after 15 s without a return. |
| Player never connects | The match is short | Before the start, fill the place from the queue. After 30 s, apply the game's rule: start short, add a bot, or cancel. |
| Game server crashes | The match is lost | Missing heartbeats end the match, free the players, and leave ratings unchanged |
| Rating service is down | New tickets have no skill value | Use the last cached rating with a higher uncertainty |
| Launch spike | Ticket writes overload | Limit entry per game, split the hot pool in advance, and warm up servers before the event |

**Dashboards, by pool and shard:**

- **Wait:** the 50th, 95th and 99th percentile, the age of the oldest ticket, and the abandon rate
- **Fairness:** the skill spread in a match, the predicted win chance, and how often lopsided results occur
- **Latency:** the worst player's round-trip time in each match
- **Correctness:** the count of players who are in two active matches, which must be zero and pages someone at one
- **Health:** claim conflicts, stale epoch rejections, tick duration, and matches past their deadline
- **Fleet:** warm servers left, allocation time, and allocation failures

**Alerts:** I page on the oldest ticket's age, a double placement, and a low warm pool. A high wait in one tiny pool goes to a report, because low population is the usual cause.

## **Follow-ups:**

1. **How do you handle a hot or an almost empty partition?** I split a hot pool by random hash and keep rare skills together in shard 0. I merge a quiet pool to one shard, widen the skill window, and then widen the region. If that fails, I tell the player and offer another mode.
2. **Is a distributed lock enough?** No. A paused owner can act after its lease ends. The store must check an epoch inside the claim.
3. **What if the matcher dies in the middle?** Before the claim commits, the tickets are still `WAITING`. After it commits, the match row exists and a coordinator continues. No state exists only in the matcher's memory.
4. **How do parties work?** One ticket holds the whole party. It is claimed or cancelled as a unit, and the group must pack into exact teams.
5. **What about the very best players?** After 60 seconds their own window overrides the smaller windows of newcomers, as deep dive 2 explains. In a top rank, the cap itself can also rise. They see a longer estimate. Ranked rules can also reduce the rating change when a match is uneven.
6. **What about two teams of 16?** The configuration changes to 32 players. The match rate halves to 93.75 per second at peak, and the fill time doubles. The number of team splits is C(32, 16) / 2, about 300 million, so I replace the full search with a greedy split and a few improving swaps.
7. **How do players join a running match?** The server publishes its open places with a skill range. The matcher treats an open place as an anchor and claims a ticket for it with the same transaction. The place itself also needs a conditional claim with an expiry.
8. **How do you change the rules safely?** I replay recorded tickets against the new rule and compare wait and spread. Then I run it on a few whole pools or time slots. Splitting players inside one pool would be misleading, because both groups share the same queue.
9. **How do you stop abuse?** I rate limit joins, add a short delay for players who often leave, and look for new accounts that win far more than their rating predicts. Two players who queue at the same moment to meet each other are harder to stop, and the random shard helps a little in hot pools.

## **What a strong answer shows at each level:**

- **Mid-level:** The candidate draws the queue, matcher and server steps. The design groups by skill, widens the range over time, and prevents double matching with an atomic update. The arithmetic is correct.
- **Senior:** The candidate explains why skill should not be a hard partition and shows the fill-time arithmetic. The answer covers a paused lock owner, fencing, idempotent allocation, and the path back to the queue. Hot and quiet pools have different plans.
- **Staff:** The candidate leads the discussion toward the balance of wait, fairness and latency, and ties each one to a metric. The answer includes a safe way to change shard counts and rules, the cost of the warm pool, and an order for building it. A first release could use one matcher per pool, with the atomic claim present from day one.

**How to spend the 60 minutes:** Use 8 minutes for questions and scale, 7 for the API and data, and 10 for the diagram. Spend 25 on partitioning and claims, and keep 10 for failures and trade-offs.
