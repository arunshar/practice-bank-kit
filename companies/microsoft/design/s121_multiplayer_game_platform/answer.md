# s121 answer: Multi-region real-time multiplayer game platform

**Short version:** One server process in one region owns each room and decides everything inside it. Actions never wait for a database or for another region. Matchmaking runs separately in each region and claims players with a transaction. An epoch number on each room stops an old owner from acting after a failover. Only a small set of records needs strong consistency, and all other data replicates in the background.

**Plan for 60 minutes:** Spend 5 minutes on questions, 5 on scale, 8 on the API and data, 10 on the diagram, 25 on the deep dives, and 7 on failures and trade-offs.

## **Clarify:**

| Question | Assumed answer | Why it matters |
|---|---|---|
| Is the game fast action or turn-based? | Fast action | It decides the protocol and the recovery plan. |
| How many players are in a room? | 10, in two teams of 5 | It sets the bandwidth per room. |
| May a match cross regions? | Only when the wait grows and the ping stays acceptable | It links the queue to the regions. |
| What may a crash cost? | Up to 2 seconds of play in a room | It sets the snapshot rate. |
| What happens to a ranked match when its region dies? | It ends without a rating change | It avoids an unfair restart. |
| Do friends queue together? | Yes, in parties of up to 5 | One ticket must hold a whole party. |

**Say this early:** "I will split the system in two. The control plane finds players and places rooms, and it can take a second. The data plane carries the game, and it has a budget of milliseconds."

## **Scale:**

All inputs are my assumptions from question.md.

| Quantity | Arithmetic | Result |
|---|---|---|
| Rooms at peak | 500,000 / 10 | 50,000 |
| New matches | 50,000 rooms / 900 s | about 56 per second |
| Players entering the queue | 56 x 10 | about 560 per second |
| Players waiting | 560 x 30 s | about 16,800 |
| Input packets | 500,000 x 30 per second | 15 million per second |
| Inbound traffic | 15 million x 100 bytes | 1.5 GB/s, or 12 Gbit/s |
| Outbound traffic | 15 million x 500 bytes | 7.5 GB/s, or 60 Gbit/s |
| Traffic per player | 30 x 500 bytes down, 30 x 100 bytes up | 120 kbit/s down, 24 kbit/s up |
| Game servers | 50,000 rooms / 40 rooms per server | 1,250 |
| Key events | 50,000 rooms x 5 per second x 200 bytes | 50 MB/s |
| Snapshots | 50,000 rooms x 20 KB / 2 s | 500 MB/s |

**Rooms per server:** I assume that one room uses a quarter of a core. A 16-core machine with 12 usable cores then holds 48 rooms, and I plan for 40. A load test must replace this guess.

**Warm capacity:** I assume that a new server needs 3 minutes to start. If arrivals double, the fleet needs 56 extra rooms per second for 180 seconds. That is about 10,080 rooms, or 252 servers. A warm buffer of about 20% of the fleet covers it.

**Conclusion:** Matchmaking is small, because 560 tickets per second fit easily in memory. The game traffic is large, and it must never pass through a database. The hard parts are latency, room ownership and spare servers.

## **API:**

**Control plane (HTTPS, with a signed token):**

```
POST   /v1/tickets                 Idempotency-Key: <uuid>
       {mode, partyId, pings: {"eu-west": 24, "us-east": 95}}
       -> 202 {ticketId, state: "QUEUED", estimatedWaitSec}

DELETE /v1/tickets/{ticketId}      -> 200 {state: "CANCELLED"}
                                   -> 409 {state: "RESERVED", matchId}

GET    /v1/tickets/{ticketId}      -> 200 {state, matchId?, roomId?, joinToken?, endpoint?}

GET    /v1/rooms/{roomId}/endpoint -> 200 {endpoint, epoch, joinToken}    used on reconnect
```

The server also pushes ticket changes over a WebSocket. The GET call is the fallback when a push is lost.

**Data plane (QUIC):**

```
client -> server  JOIN   {joinToken, lastEventSeq}                              reliable
client -> server  INPUT  {roomId, epoch, clientSeq, inputs for the last 3 ticks} datagram
server -> client  STATE  {epoch, tick, ackClientSeq, baseTick, delta}           datagram
server -> client  EVENT  {epoch, eventSeq, type, body}                          reliable
client -> server  RESYNC {lastEventSeq}                                         reliable
```

The server takes the player's identity from the authenticated connection. It never trusts a player ID in a message body. The pair of player and `clientSeq` acts as the idempotency key for an input. The `joinToken` is short-lived, and it names the player, the room and the epoch.

**Between services:** The matcher calls the room allocator over gRPC with a deadline. Match results travel through a durable queue, because the rating service may be slow or down.

## **Data model:**

| Record | Key fields | Where it lives | Consistency |
|---|---|---|---|
| Ticket | `ticketId, partyId, playerIds, mode, skill, pings, state, version, enqueuedAt` | regional SQL, copied across zones | transactional |
| Active player | `playerId -> ticketId or roomId` | the same regional SQL | unique key, transactional |
| Match | `matchId, ticketIds, roster, state` | the same regional SQL | transactional |
| Room | `roomId, matchId, serverId, epoch, state` | the same regional SQL | conditional write |
| Live room state | positions, health, score | memory of one game server | single writer |
| Snapshot | `roomId, epoch, tick, lastEventSeq, blob` | regional cache in two or more zones | the latest two are kept |
| Key events | `roomId, epoch, eventSeq, type, body` | regional durable log | ordered per room |
| Result | `roomId` as unique key, `outcome, status` | regional SQL, then replicated | written once |
| Region status | `region, term, state` | global quorum store | strong across regions |
| Profile, history | `playerId, ...` | multi-region document store | eventual across regions |
| Leaderboard | `season, playerId, score` | built from results | eventual |
| Purchases | `orderId, playerId, item, amount` | transactional ledger | strong, one write region |

The room ID contains its home region, so any service can find the right regional store without a global lookup.

**Azure mapping (one option):** Front Door or Traffic Manager routes the control calls. Azure SQL with zone redundancy holds tickets and rooms. AKS or virtual machine scale sets run the game servers. Event Hubs holds key events, and Cosmos DB holds profiles. Name a product only after you name the property that you need.

## **Architecture:**

```
                 +----------------- GLOBAL (small, rarely written) ----------------+
                 | routing by latency and health | region status and term (quorum) |
                 +-------------------------------+---------------------------------+
                                 |
        =================== ONE REGION (repeated four times) ===================
                                 |
 client --HTTPS/WebSocket--> API gateway --> Ticket service --> Regional SQL
   |                                             |            (tickets, matches,
   |                                             v             rooms, epochs)
   |                                       Matcher shards            ^
   |                                       (one leader each)         |
   |                                             | gRPC              |
   |                                             v                   |
   |                                       Room allocator -----------+
   |                                             | place room        ^
   |                                             v                   | heartbeats
   +--QUIC datagrams--> UDP relay -------> Game servers -------> Fleet manager
                                           zones A, B, C
                                             |        |
                              snapshots, 2 s |        | key events, results
                                             v        v
                                      Regional cache  Durable log --> rating, history,
                                             |              |         leaderboard
                                             +------+-------+
                                                    | async copy
                                                    v
                                              Paired region
```

**The path of one match:**

1. The client measures its ping to each region and sends a ticket to the best healthy one.
2. The matcher picks ten players and claims all their tickets in one transaction.
3. The allocator picks a game server and writes the room with epoch 1.
4. Each player gets an endpoint and a join token.
5. The game runs in the memory of that server, and the server sends state 30 times per second.
6. The server writes one result. The rating service reads it later.

**Why there is a relay:** The relay hides game server addresses, absorbs attack traffic and lets a room move without exposing a new address. It adds about 1 ms each way. A direct connection saves that time, but it leaves each server open to attack.

## **Deep dives:**

### 1. Protocol choice

| Option | Good | Bad | Use here |
|---|---|---|---|
| Raw UDP | lowest delay, full control | you must build encryption and reliability | native clients with a mature network library |
| QUIC | datagrams and reliable streams on one encrypted connection, and it survives an address change | some networks block UDP, and it uses more CPU | default |
| WebSocket over TLS | works almost everywhere, simple | TCP makes later data wait for a lost packet | fallback, and chess |
| HTTPS polling | simplest | slow and wasteful | ticket status fallback only |

**A detail that interviewers check:** QUIC removes waiting between streams, but one stream still delivers in order. If all state updates share one stream, a lost packet still delays the next ones. I therefore send inputs and state as QUIC datagrams, and I use a reliable stream only for joins and key events.

**Handling loss:** Each input packet repeats the inputs of the last three ticks. One lost packet then costs nothing. A lost state update is never sent again, because a newer one follows in 33 ms. Each delta is built against the last state that this client confirmed.

**The latency budget within a region:**

| Step | Time |
|---|---|
| Client to region | 20 ms |
| Relay | 1 ms |
| Wait for the next tick, worst case | 33 ms |
| Compute the tick | 5 ms |
| Relay | 1 ms |
| Region to the other client | 20 ms |
| **Arrival at the other client** | **80 ms** |
| Smoothing buffer on that client, two ticks | 66 ms |
| **Shown on the screen** | **146 ms** |

The 150 ms target covers arrival, so 70 ms remain for jitter and slower networks. The player's own movement appears at once, because the client predicts it and then corrects itself from the server state.

### 2. The matchmaking queue

**States of a ticket:**

```
QUEUED --> RESERVED --> ROOM_ASSIGNED --> JOINED --> PLAYING
  |  ^         |              |
  |  +---------+--------------+   allocation failed, or a teammate did not join
  |            |
  |            +--> CANCELLED     leave flow, or this player did not join
  +--> CANCELLED or EXPIRED
```

Every arrow is a conditional write on the current state and version. Two actors can race, and only one of them wins.

**Joining:** One transaction writes the ticket and one active-player row for each party member. The unique key on `playerId` rejects a second ticket in the same region. A retry with the same idempotency key returns the first ticket.

**Matching:** Each shard covers one mode, and a busy mode is split by skill range. One leader per shard holds the waiting tickets in memory, sorted by skill. Each second it does the following work.

```python
def match_round(shard, now):
    for anchor in shard.oldest_first():
        if not shard.has(anchor):            # an earlier match in this round took it
            continue
        near = shard.tickets_in_skill_window(anchor, now)
        # Each pair must accept the other, not only the anchor.
        near = [t for t in near if accepts(t, anchor, now) and shared_region(t, anchor, now)]
        group = fill_two_teams(anchor, near) # keeps each party on one team
        if group and claim(group):           # one SQL transaction
            shard.remove(group)
            request_room(group)              # retried by matchId
```

`claim` moves every ticket from QUEUED to RESERVED and inserts the match row. If one ticket has changed, the whole transaction rolls back. The leader then reloads the group. `fill_two_teams` must also check that all chosen players share at least one acceptable region, because agreement with the anchor alone does not prove it.

**Why the memory copy is safe:** The memory index only suggests a group, and the database decides. Two leaders may exist for a moment during a leader change. They can waste work, but they cannot claim one ticket twice.

**Widening:** A ticket starts with a skill window of 50 points and a ping limit of 60 ms. The skill window grows by 10 points per second up to 300. After 45 seconds, the ping limit grows to 120 ms. These numbers are starting values, and data must tune them.

**Matching across regions:** Only one region may match a ticket at a time. The home region marks the ticket as forwarded and hands it to the target region under the same ticket ID. The handover can be retried safely. Cancel requests go to the home region, which passes them on.

**Cancelling:** Cancel succeeds at once from QUEUED. From RESERVED, the API returns 409 with the match. The client may then use the leave flow, which moves that ticket from RESERVED to CANCELLED. The matcher fills the place before the game starts.

**Timeouts:** After 120 seconds, the ticket expires, and the client offers another mode or bots. A reserved group that gets no room in 10 seconds returns to QUEUED. A player who does not join in 20 seconds loses the place, and that ticket is cancelled. The others keep their original `enqueuedAt`, so they return to the front.

**Growth:** The peak of 560 tickets per second needs few shards. I split a shard only when its round takes longer than its one-second budget. More shards make each pool smaller, so waits grow and matches get worse.

### 3. Who owns a room, and how actions are ordered

One process owns the room. One loop in that process handles all its actions, so the room needs no locks and no agreement between machines.

```python
def tick(room):
    for msg in room.inbox.drain():
        p = room.player_for(msg.connection)          # identity from the connection
        if p is None or msg.epoch != room.epoch:
            reply_reconnect(msg)
            continue
        for inp in msg.inputs:                       # oldest first, last 3 ticks
            if inp.client_seq <= p.last_seq:
                continue                             # duplicate or late
            p.last_seq = inp.client_seq
            if room.rules.is_valid(p, inp):
                room.apply(p, inp)                   # key events get the next eventSeq
    room.advance_physics()
    room.broadcast_delta()                           # never blocks on a slow client
```

- **Actions at the same moment:** Two players may grab the same item in one tick. The server processes them in one order, so the first gets the item and the second gets a rejection. The order must be fair, so I sort by the tick that each player saw, and I cap that adjustment at 200 ms.
- **Ordering:** The client number orders one player's inputs. The server's `eventSeq` orders the room.
- **Duplicates:** The server remembers the last number for each player and ignores lower ones. A late input is dropped on purpose, because it describes the past.
- **Gaps:** A gap in state updates is harmless. A gap in `eventSeq` makes the client send RESYNC.
- **Cheating:** The client sends intentions such as "move left" and "fire". The server computes the outcome.
- **Slow clients:** Each client has a small outgoing queue. When it fills, the server drops old state and keeps the newest one. One slow player cannot delay the tick.

**Reconnects:** The server keeps the player's place for 60 seconds. The client asks for the room endpoint, opens a new connection and sends its last `eventSeq`. The server replies with a full snapshot and the missed key events. A newer connection for a player replaces the older one, so two devices cannot both control one character. The server keeps `last_seq` in the snapshot and returns it, so the client continues from the right number.

### 4. Ownership and the epoch

**The danger:** A game server loses its network link but keeps running. A second server takes the room. Now two servers believe that they own it.

**The rule:** Only the holder of the current epoch may change stored data. A takeover raises the epoch with one conditional write.

```sql
UPDATE room
SET    server_id = :new_server, epoch = epoch + 1
WHERE  room_id = :room AND epoch = :seen_epoch AND state = 'ACTIVE';
-- One updated row means that this caller owns the takeover.
```

Three checks use the epoch.

1. The result write and the room update require the current epoch, so a stale server cannot save anything there.
2. The snapshot store refuses an older epoch. Readers of the key event log discard events that an old epoch wrote after the takeover.
3. Clients follow the highest epoch that they have seen.

**The remaining gap:** Some players may still talk to the old server for a moment. The old server therefore holds a lease of 5 seconds and stops its rooms when it cannot renew. The split ends within that time, and nothing from it reaches the result.

**Why the lease belongs to the server and not the room:** Leases for 50,000 rooms, renewed every 2 seconds, need 25,000 writes per second. Leases for 1,500 servers need 750. The room row changes only when a room starts, moves or ends.

### 5. Regions: routing, placement and the database

**Routing:** The client measures real ping to each region, because distance on a map is a poor guide. Global routing removes unhealthy regions from the list.

**Placement:** The allocator applies these rules in order.

1. The region must respect every player's ping limit. Among those regions, it picks the one with the lowest worst ping.
2. The server must have a free room slot, CPU and bandwidth.
3. Rooms spread across zones and hosts, so one failure touches a third of the rooms at most.

**What may lag, and what may not:**

| Data | Rule | Reason |
|---|---|---|
| Live room state | one writer in one region | Every action needs a decision in milliseconds. |
| Room owner and epoch | strong within the home region | Two owners would split the room. |
| Ticket claim | transaction within one region | A player must not land in two matches. |
| Region status and term | strong across regions | Regions must agree on who may recover rooms. |
| Match result | written once, then replicated | Ratings must count it once. |
| Purchases | strong ledger with an idempotency key | Money cannot be lost or doubled. |
| Rating | one writer per player, replicated copies | An old rating is safe for matching. |
| Profile, history, leaderboard | eventual | A delay of seconds harms nobody. |

**Why not one global database for everything:** A synchronous write across regions adds tens to hundreds of milliseconds. It would also make matches everywhere depend on one system. Regional cells keep a fault inside one region.

**Global ownership with a term:** Each region has a `term` in the global quorum store. To evacuate a region, an operator or an automatic rule raises its term. The paired region may then take over its rooms. The full epoch is the pair `(term, epoch)`, compared from left to right, so rooms after an evacuation always outrank older ones.

**If a region is cut off but still runs:** Its rooms keep playing, and it marks results as provisional. When the link returns, the region reads its term. If the term is unchanged, the results become final. If the term has risen, the evacuation decision stands and the results do not count. The same rule keeps games running when the global store itself is down.

### 6. Failover

| Failure | Detection | Current players | New players |
|---|---|---|---|
| One game server | three missed heartbeats, about 3 s | A server in the region loads the snapshot, applies later key events and raises the epoch. Play goes back by up to 2 s. | no effect |
| One zone | many servers miss heartbeats at once | The same steps run for a third of the rooms, spread over two zones. | no effect if two zones have room |
| Matcher leader | lease expires | no effect | A new leader rebuilds the index from SQL in seconds. |
| One region | probes from several places agree | Casual rooms restart in the paired region with higher ping. Ranked matches end without a rating change. | Routing sends them to the next best region. |

**What recovery restores:** The snapshot brings back the whole room as it was up to 2 seconds earlier. The key events bring back later scores and item pickups. Exact movement after the snapshot is lost. I could log every input to avoid this loss, but players of an action game cannot use an exact restore after a pause anyway.

**Flush delay:** The game server sends key events to the log in batches every 100 ms. A crash can lose the last batch. The final result is different, because the server waits for that write before it tells players that the result is saved.

### 7. Hotspots and capacity shortages

- **A new season starts:** Arrivals may rise five times, to 2,800 players per second. Raise the server count before the event, and admit players at the rate at which rooms become free.
- **A region is full:** Offer a nearby region when the ping allows it. Start other machine types next. Pause low-priority modes last.
- **A mode is too popular:** Split its shard by skill range.
- **A mode is too quiet:** Merge its shards, widen the windows sooner, or offer bots.
- **A server is overloaded:** Stop new rooms on it when tick time passes 70% of the 33 ms budget. Do not move live rooms for this reason, because a move interrupts play.
- **Reconnect storms:** Clients wait a random time that grows with each attempt. The gateway limits connections and gives reconnects priority over new tickets.

**Scaling signals:** Matchers scale on the age of the oldest ticket and the round time. Game servers scale on free room slots, because CPU rises only after the rooms are already placed.

**Deploys and scale-in:** A draining server accepts no new rooms and waits for its matches to end. With 15-minute matches, a full drain takes at least that long. Old and new protocol versions must therefore run side by side.

## **Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| One authoritative server per room | simple order, fair rules, low delay | a crash interrupts the room | I would run a warm standby for paid tournaments. |
| QUIC datagrams | no waiting behind lost packets | more code, and a fallback is needed | I would use WebSocket for turn-based games. |
| Regional cells | faults stay local | small player pools per region | I would match globally for a small game. |
| Snapshot every 2 s | cheap recovery | up to 2 s of play is lost | I would shorten it for modes where that loss matters. |
| Relay in front of servers | protection and easy moves | about 2 ms and extra bandwidth cost | I would drop it for a private network event. |
| Wider windows over time | shorter waits | less even matches | I would tune it from quit rates and match balance. |

**A smaller first version:** Two regions, one mode, WebSocket only, one SQL database per region and a managed game server fleet are enough for launch. Keep the epoch and the ticket states from the first day, because they are hard to add later. Add QUIC when measured loss shows that players feel it.

## **Failure modes and monitoring:**

| Failure | Effect | Defense |
|---|---|---|
| Two servers own one room | split game | epoch checks, server lease |
| Room creation repeats after a timeout | an empty extra room | `matchId` is unique, and an empty room closes itself |
| Result is delivered twice | rating counted twice | unique key on `(playerId, roomId)` |
| Regional SQL is down | no new matches there | failover to another zone, then route new players away |
| Snapshot cache is down | no recovery for a room that crashes now | alert at once, and keep rooms running |
| Global store is down | no evacuation is possible | regions continue, and results that need a term check stay provisional |
| UDP is blocked for a player | no connection | fall back to WebSocket within 2 s |

**Targets (my assumptions):**

- The p99 time from action to arrival is under 150 ms within a region.
- At least 95% of tickets find a match within 60 seconds.
- At least 99.9% of started matches reach a normal end.
- A room recovers from a server failure within 10 seconds at p95.

**What I would watch:**

- **Latency:** Track p50, p95 and p99 for ping and for action to broadcast. Split them by region, network provider and protocol. A global average hides one bad provider.
- **Matchmaking:** Track queue depth, age of the oldest ticket, match rate, cancel rate, expiry rate, skill gap and failed joins.
- **Rooms:** Track tick time, dropped updates, packet loss, reconnects, recovery time and rejected old epochs.
- **Regions:** Track free room slots, replication lag, and probes that play a short synthetic match from outside.

**Alerts:** Page a person when a target is at risk, such as a rising count of matches that end early. A steady stream of old-epoch rejections points to a server that cannot stop itself, so it also needs an alert. Every log line carries `matchId`, `roomId` and `epoch`, so one search shows the full story of a match.

**Practice:** Kill game servers every week, take out a zone each quarter, and rehearse a region evacuation. An untested failover plan is only a guess.

## **Follow-ups:**

1. **Which protocols, and why?** Clients use QUIC datagrams for inputs and state, and a reliable stream for key events. WebSocket is the fallback. Control calls use HTTPS, services use gRPC, and results use a durable queue. See deep dive 1.
2. **How does the queue work?** A ticket moves through states with conditional writes. A shard leader proposes a group, and one transaction claims it. Windows widen with time, and tickets expire after 120 seconds. See deep dive 2.
3. **Who owns room state?** One process owns it and handles actions in one loop. Client numbers remove duplicates, and server numbers give the order. A reconnect gets a snapshot and the missed events. See deep dives 3 and 4.
4. **How do regions work together?** Each region is a separate cell. Players go to the best measured ping. A paired region takes over only after the global term rises. See deep dives 5 and 6.
5. **Which data may lag?** Profiles, history, leaderboards and copies of ratings may lag. Room ownership, ticket claims, region terms, results and purchases need a strict rule. See the table in deep dive 5.
6. **How do you monitor it?** Watch four groups: latency, matchmaking, rooms and regions. Alert on what players feel. See the monitoring section.
7. **What about hotspots and shortages?** Keep warm servers, limit admission, offer nearby regions and scale on free slots. See deep dive 7.

**How chess changes the design:**

- A move happens every few seconds, so WebSocket is enough and the 30 Hz loop disappears.
- The server saves each move before it confirms it, because a lost move is not acceptable. A crash then loses nothing.
- The state is tiny, so any instance can load a game. A conditional write on the move number replaces the room process.
- The clock becomes the hard part. The server keeps the official time, and it may give back a small, capped amount for network delay.
- Players in different regions can meet easily, because 200 ms does not spoil a move.
- Cheating shifts to outside help from chess engines, so detection runs after the game.

## **What a strong answer shows at each level:**

The report tags the role as management and gives no level, so this scale is my own judgment.

- **SDE II:** The candidate separates matchmaking from the game traffic, chooses a push protocol, and gives each room one owner. They handle duplicate actions and reconnects.
- **Senior:** The candidate adds atomic claims, late cancels, the epoch, and snapshots with a stated loss. They give a latency budget and explain why a single ordered stream can stall.
- **Principal:** The candidate decides consistency for each kind of data and keeps faults inside a region. They admit the capacity limit when a region fails, and they price the options.
- **Engineering manager:** The candidate also orders the work into releases, names the riskiest unknowns to test first, and ties targets to what players feel. They say who gets paged and how the team practices failure.

**Common mistakes:**

- Writing every action to a database, or copying it to another region before the reply.
- Saying "eventual consistency" for the whole system without naming the exceptions.
- Using a distributed lock for each action when one owner already gives an order.
- Failing over a room without a way to stop the old server.
- Promising that a region failure is invisible to players.
