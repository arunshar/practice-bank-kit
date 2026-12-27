# s107 answer: Online tic-tac-toe with REST APIs only

**Short version:** A stateless REST service sits behind a load balancer. Each game is one small versioned document, and every move is a conditional write on that version. The waiting player polls a cached copy of the game about once per second. Games and matchmaking stay inside one region, and only accounts and ratings are global.

**Plan for 60 minutes:** Spend 5 minutes on questions, 5 on scale, 10 on the API and data model, 10 on the diagram, 20 on polling, moves and matchmaking, and 10 on regions and failures.

## **Clarify:**

| Question | Default I would use |
|---|---|
| Does "REST only" also forbid long polling? | I design for short polling and offer long polling as an upgrade. |
| How fast must a move appear? | About one second, because the game is slow and turn-based. |
| How are players matched? | By waiting time inside a skill band, in the same region. |
| What happens when a player leaves? | The turn clock runs out after 30 seconds and the other player wins. |
| May we lose a game in progress? | Only when a whole region fails. A server restart must not lose it. |
| Do we keep finished games? | Yes, for history and ratings. |

**Say this early:** "Without the REST rule I would push moves over a WebSocket or SSE. With the rule, the client has to ask, so I will make asking cheap."

## **Scale:**

These inputs are my assumptions, and I would confirm them.

- **Games:** 10,000,000 players x 5 games / 2 players per game = 25,000,000 games a day. That is about 290 per second on average. A peak of 5 times gives about 1,450, and I round it to 1,500 new games per second.
- **Active games:** 1,500 x 60 seconds = 90,000 games at once, with 180,000 players.
- **Moves:** 1,500 x 8 = 12,000 writes per second.
- **Polls from the waiting player:** One player waits in each game and polls every second. That is 90,000 requests per second.
- **Polls from the player to move:** This client polls every 5 seconds to notice a resignation. That is 90,000 / 5 = 18,000 per second.
- **Match tickets:** 1,500 games need 3,000 tickets per second. With a wait of 3 seconds and one poll per second, ticket polls add 9,000 per second.
- **Total:** 90,000 + 18,000 + 12,000 + 3,000 + 9,000 = 132,000 requests per second.
- **Servers:** At an assumed 2,000 requests per second per instance, I need 66 instances. With 50% headroom I run about 100.
- **Active state:** 90,000 games x 500 bytes = 45 MB.
- **History:** 25,000,000 x 300 bytes = 7.5 GB a day, or about 2.7 TB a year before replication.
- **Poll traffic:** 108,000 polls x about 300 bytes = 32 MB per second, or about 260 Mbit/s.

**Conclusion:** Storage is tiny and polling dominates. The system spends 108,000 polls to deliver 12,000 moves, which is 9 polls per move. The poll path deserves the most design work.

## **API:**

The player identity always comes from the token and never from the body.

| Call | Purpose | Main responses |
|---|---|---|
| `POST /v1/match-tickets` | Ask for an opponent. | 202 with `ticketId` and `pollAfterMs` |
| `GET /v1/match-tickets/{ticketId}` | Check the ticket. | 200 with `WAITING`, `MATCHED` (and `gameUrl`), `FORWARDED` (and the ticket URL in the other region), or `EXPIRED` |
| `DELETE /v1/match-tickets/{ticketId}` | Stop waiting. | 204, or 409 with `gameUrl` if already matched |
| `GET /v1/games/{gameId}` | Read the board. | 200 with an ETag, or 304 |
| `PUT /v1/games/{gameId}/moves/{n}` | Play move number `n`. | 201, 200 for a retry, 409, 403 or 422 |
| `PUT /v1/games/{gameId}/resignation` | Give up. | 200 |
| `GET /v1/players/{playerId}/games?cursor=` | Page through history. | 200 |

**Making a move:**

```text
PUT /v1/games/usw-7f3a/moves/3
{ "cell": 2 }

201 Created
ETag: "4"
{ "gameId": "usw-7f3a", "version": 4, "board": "O.X.X....",
  "status": "ACTIVE", "turn": "O", "turnDeadline": "2026-10-08T18:00:30Z",
  "pollAfterMs": 1000 }
```

**Polling for the reply:**

```text
GET /v1/games/usw-7f3a
If-None-Match: "4"

304 Not Modified          (O has not moved yet)
200 OK, ETag: "5"         (O has moved, and the body holds the new board)
```

**Why PUT with a move number:** The URL names one exact slot in the game. A client that loses the response sends the same request again and gets the same result. No separate idempotency key is needed for moves.

**Errors:** A 409 body carries a code such as `CELL_TAKEN`, `NOT_YOUR_TURN`, `TURN_EXPIRED` or `GAME_OVER`, plus the current game. The client can then repair its screen without another call.

## **Data model:**

**Game (partition key `gameId`):**

```text
gameId         "usw-7f3a"       the prefix names the region that owns the game
players        [xPlayerId, oPlayerId]
ratingsAtStart [1210, 1195]
moves          [4, 0, 2]        the order gives the board and the turn
status         ACTIVE | X_WON | O_WON | DRAW | ABANDONED
version        4                starts at 1 and grows by 1 with each change
turnDeadline   timestamp
endReason      LINE | FULL_BOARD | TIMEOUT | RESIGNED
```

The move list holds at most 9 numbers, so the whole game fits in one document. One document means one atomic write, and no transaction across rows is needed.

**Match ticket (regional Redis, short expiry):** `ticketId, playerId, band, status, enqueuedAt, lastSeenAt, gameId`.

**Player (global):** `playerId, displayName, homeRegion, rating, wins, losses, draws`.

**Player result (partition key `playerId`, unique on `gameId`):** `playerId, gameId, outcome, ratingChange, endedAt`. This table serves the history page.

**Store choice:** The game store needs three things: lookup by key, a conditional write and easy partitioning. Azure Cosmos DB fits a Microsoft setting, and DynamoDB or a sharded SQL database would work too. At an assumed 10 request units per replaced document, 12,000 moves per second cost 120,000 units. One physical partition serves up to 10,000 units per second, so the floor is 12 partitions and I would plan for about 24.

## **Architecture:**

```text
   Player X                              Player O
      |  PUT move                           |  GET game (poll)
      +------------------+------------------+
                         v
        Global DNS / edge routing (nearest region)
                         v
 ======================= one region =======================
                 Load balancer + gateway
              (TLS, token check, rate limits)
                         v
            Stateless game service (N instances)
          rules | tickets | polls | timeouts
            |              |              |
            v              v              v
      Redis: tickets  Redis: game    Game store
      and queues      snapshots      (source of truth,
                      (poll reads)    conditional writes)
                                          |
                                     change feed
                                          v
                                    Result worker
 =========================================|================
                                          v
              Global player data: one write region,
              read replicas in the other regions
```

This is the classic three-layer shape: clients, a stateless logic tier behind a load balancer, and a data tier. No server remembers a player, so any instance can answer any request. The load balancer needs no sticky sessions.

**Flow of one move:**

1. X sends `PUT .../moves/3`. The service reads the game from the store and checks the rules.
2. The service writes the new document only if the stored version is still 3. The version becomes 4.
3. The service puts the new snapshot in Redis and answers 201.
4. The next poll from O carries `If-None-Match: "3"`. It finds version 4 in Redis and gets the new board.

## **Deep dives:**

### 1. How the second player sees a move

The waiting client polls `GET /v1/games/{gameId}` with the last version it knows.

- **Delay:** With a 1-second interval, a move waits 0.5 seconds on average and 1 second at most, plus one round trip.
- **Server control:** Each response carries `pollAfterMs`. The server can answer 1,000 normally, 2,000 when the opponent has been thinking for more than 10 seconds, and 3,000 when the system is overloaded. The client adds random jitter of about 10%.
- **Cheap answers:** An unchanged game returns 304 without a body. The check is one Redis read.
- **No shared caching:** Responses use `Cache-Control: private, no-cache`, so no proxy serves an old board.
- **Old replies:** A client ignores any response with a lower version than the one on its screen.

| Option | Move delay | Cost at our scale | Allowed? |
|---|---|---|---|
| Short polling, 1 s | about 0.5 s average | 108,000 polls per second | yes |
| Long polling, 20 s hold | one round trip | far fewer requests, but about 90,000 open requests | ask the interviewer |
| SSE or WebSocket | one round trip | about 180,000 open connections and 12,000 messages per second | no |

**Why polling is not my free choice:** Push sends one message per move, and polling sends about 9 requests per move. Push is also faster. Polling does have real strengths. It needs no connection state, it survives network changes, and any server can answer.

**Long polling, if allowed:** The server holds the GET until the version changes or 20 seconds pass. The instance that holds the request must learn of a move handled elsewhere, so the move publishes a message on a Redis channel for that game. The server reads the version again after it subscribes, or it could miss a move that landed in between.

### 2. Making a move safely

The server owns the rules and trusts nothing except the cell number. This function was checked against all 255,168 possible complete games.

```python
WINS = (0o007, 0o070, 0o700, 0o111, 0o222, 0o444, 0o421, 0o124)

def apply_move(game, player, number, cell, now):
    """Return (http_status, code, new_game). A new game means a conditional write."""
    if player not in game["players"]:
        return 403, "NOT_A_PLAYER", None
    if type(cell) is not int or not 0 <= cell <= 8 or not 1 <= number <= 9:
        return 422, "BAD_MOVE", None
    moves = game["moves"]                      # for example [4, 0, 8]
    if number <= len(moves):                   # this move number is already filled
        mine = game["players"][(number - 1) % 2] == player
        if mine and moves[number - 1] == cell:
            return 200, "REPLAY", None         # a retry after a lost response
        return 409, "MOVE_TAKEN", None
    if game["status"] != "ACTIVE":
        return 409, "GAME_OVER", None
    if now > game["turn_deadline"]:
        return 409, "TURN_EXPIRED", None       # the caller then writes the timeout
    if number != len(moves) + 1 or game["players"][len(moves) % 2] != player:
        return 409, "NOT_YOUR_TURN", None
    if cell in moves:
        return 409, "CELL_TAKEN", None
    moves = moves + [cell]
    mask = sum(1 << c for c in moves[(number - 1) % 2::2])   # cells of this player
    status = "ACTIVE"
    if any(mask & w == w for w in WINS):
        status = "X_WON" if number % 2 == 1 else "O_WON"
    elif number == 9:
        status = "DRAW"
    return 201, "OK", {**game, "moves": moves, "status": status,
                       "version": game["version"] + 1, "turn_deadline": now + 30}
```

- **Two requests at once:** Both may read version 3, but only one conditional write succeeds. The loser reads the game again and runs the same function. It then returns either a replay or a 409.
- **Retry:** The replay check runs before the game-over check. A client that lost the response to its winning move still gets a success.
- **Why no lock:** A lock needs an expiry and an owner. The version check gives the same safety with one write.

### 3. Keeping the poll cache correct

The game store is the truth, and Redis holds a copy for polls.

- **Write order:** The service commits to the store first and then updates Redis. A crash between the two steps leaves an old snapshot.
- **Bound on staleness:** Each snapshot expires after 5 seconds, and a poll that misses reads the store. An opponent therefore sees a move within about 5 seconds plus one poll, even after that crash.
- **Extra reads:** In the worst case, 90,000 games / 5 seconds = 18,000 store reads per second. The store absorbs this easily.
- **Race on refill:** A slow reader could put version 3 back after version 4 arrived. A small Lua script writes a snapshot only when its version is higher than the cached one.
- **Rule for moves:** The move path never decides from the cache. It reads the store, and the conditional write is the final check.

### 4. Matchmaking

Each region keeps one queue per skill band in Redis. A band is a range of ratings, such as 1,200 to 1,299.

1. The service records the active ticket for the player with set-if-absent. A second request returns the first ticket.
2. One Lua script looks at the oldest live ticket in the band. If it finds one, the script removes it, marks both tickets `MATCHED` and stores a new `gameId` on both. If it finds none, the script adds the new ticket to the queue.
3. The service creates the game document with create-if-absent on that `gameId`.
4. Each client polls its ticket, sees `MATCHED` and follows `gameUrl`.

- **No double match:** Redis runs one script at a time on a shard, so two servers cannot take the same ticket. All keys of one band share a hash tag, which keeps them on one shard. The ticket ID includes the band, so a poll can find the shard.
- **Crash after step 2:** The tickets say `MATCHED`, but no game exists yet. The ticket poll repeats the create-if-absent call before it answers, so either player can finish the job.
- **Players who left:** A ticket poll refreshes `lastSeenAt`. The script skips any ticket that has been silent for 5 seconds.
- **Cancel:** The delete call runs a script too. It either removes a waiting ticket or reports that the match already happened.
- **Long waits:** A background worker widens the search to the neighboring bands after 5 seconds. A move between bands touches two shards, so the worker first removes the ticket from one band and then adds it to the other. The poll repairs a ticket that is lost in between.
- **Load:** The peak is 3,000 scripts per second over all bands, which one Redis primary can handle. I would still use several shards, so that one failure does not stop all matching.

### 5. Players who leave

The document stores `turnDeadline`. No timer per game is needed.

- **Lazy check:** The opponent keeps polling. The first poll that sees a passed deadline makes the service write `TIMEOUT` with the usual version condition.
- **Race with a late move:** The late move and the timeout use the same version, so exactly one of them wins.
- **Both players leave:** A sweeper looks for active games whose deadline passed more than 5 minutes ago and marks them `ABANDONED`.

### 6. Several regions

| Data | Scope | Reason |
|---|---|---|
| Game documents and snapshots | one region | Only two players use them, and they live for a minute. |
| Match tickets and queues | one region | Nearby opponents get low delay, and no global lock is needed. |
| Accounts and ratings | global, one write region with read replicas | They change rarely and can be a little old. |
| Finished games | written in the game region, copied later | Nobody waits for them. |

- **Routing:** DNS or an edge service such as Azure Front Door sends a new player to the nearest healthy region. After the match, `gameUrl` names the region that owns the game, and both clients call that region.
- **Friends in two regions:** The game lives in the region of the player who sent the invitation. A cross-region round trip of 80 to 150 ms is small next to the 1-second poll.
- **Too few players:** After 10 seconds without a match, the service marks the local ticket as `FORWARDED` in one atomic step. It then creates the ticket in a busier region under the same ID. The order prevents a double match. The next ticket poll returns the new ticket URL, and it repeats the create call if the service crashed in between.
- **Ratings:** The result worker sends each finished game to the write region. A slow link delays a rating by seconds and never delays a move.
- **Data rules:** If a law requires profile data to stay in one area, I would keep each profile in its home region. A small global directory then maps `playerId` to that region.
- **Capacity:** With three equal regions, each must carry half of the peak when one fails. That is 66,000 requests per second, or about 50 instances per region and 150 in total.
- **Why no global sync:** Copying each move to every region would add cross-region writes and conflict rules. Nobody outside the game reads that data, so the work buys nothing.

### 7. Ratings without double counting

The change feed can deliver a finished game twice. For each player, the worker inserts the result row and updates the totals in one transaction. The unique key on `playerId` and `gameId` makes the second attempt fail harmlessly. The rating formula uses `ratingsAtStart`, so the order of events does not change the size of each update.

## **Trade-offs:**

| Decision | Chosen | Alternative | Why |
|---|---|---|---|
| Move delivery | short polling | WebSocket or SSE | The interviewer requires REST. |
| Poll interval | 1 second, set by the server | 250 ms | The faster rate would cost about 4 times the requests for a slow game. |
| Source of truth | durable store plus Redis copy | Redis only | Redis alone is simpler and faster, but a failover can lose a move that was confirmed. |
| Concurrency | version check | lock per game | Conflicts are rare, and nothing has to expire. |
| Turn limit | lazy check plus sweeper | one timer per game | The opponent already polls, so 90,000 timers are unnecessary. |
| Matching | pair at request time | central matcher service | It has fewer parts. Complex rules would justify a separate matcher. |
| Regions | local games | global active-active games | The data has two readers, and both can call one region. |

**A smaller first version:** For a launch with a few thousand players, one region, two service instances and one SQL database are enough. The API does not change when the cache and partitions arrive later. I would say this aloud, because it shows that the scale drives the design.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| A service instance dies | Some requests fail. | Clients retry. Moves and polls are safe to repeat. |
| Snapshot Redis is down | Polls reach the store. | The server raises `pollAfterMs` to 3,000. The main poll load falls from 90,000 to 30,000 per second. |
| Ticket Redis fails over | Recent tickets may vanish. | The poll returns 404, and the client opens a new ticket. An unused game ends by timeout. |
| Game store partition is down | Games on it freeze. | Moves return 503 with `Retry-After`. Deadlines are extended after recovery. |
| Result worker falls behind | Ratings are late. | The change feed keeps its position, and the worker catches up. |
| A whole region fails | Its active games are lost. | Routing moves players elsewhere, and the lost games do not count. |
| Many clients reconnect together | Polls arrive in a wave. | Jitter, backoff and per-player rate limits spread the load. |

**Service targets (my assumptions):**

- A move request finishes within 150 ms at p99 inside the region.
- A move is visible to the opponent within 1.5 seconds at p95.
- The median wait for a match is under 3 seconds at peak.
- Move and poll requests succeed 99.9% of the time.

**What I would watch:**

- **Player view:** I track the time from the commit of a move to the first poll that returns it. This is the best single health signal.
- **Polls:** I track polls per move, the share of 304 answers, and the cache hit rate.
- **Moves:** I track 409 answers by code. A jump in `NOT_YOUR_TURN` often means stale snapshots or a client bug.
- **Matching:** I track queue length and wait time per band and region, plus tickets that expire without a match.
- **Games:** I track the share that ends by timeout. A sudden rise suggests a delivery problem.

**Abuse:** The gateway limits requests per player. The server checks every move, so a client cannot play twice or change the board. A computer can still play perfectly, because tic-tac-toe is a solved game that ends in a draw under perfect play. Ratings therefore mean little here, and I would not build heavy anti-cheat tools.

## **Follow-ups:**

1. **How does the second player see the move?** The client polls the game about once per second with `If-None-Match`. It gets 304 until the version changes, and then it gets the new board.
2. **How does it scale?** The service is stateless, so I add instances. Games are partitioned by `gameId`, and no game is hot because it has two readers. Redis absorbs the polls, which are most of the load.
3. **How do you expand to several regions?** I run the full game stack in each region and keep games and queues local. Only accounts and ratings are global, with one write region and read replicas.
4. **Why is polling a poor choice without the rule?** It costs about 9 requests per move and adds half a second on average. Push sends one message per move with almost no delay.
5. **What about duplicate or simultaneous moves?** The move number in the URL makes a retry harmless. The version condition lets only one of two competing writes succeed.
6. **What if a player leaves?** The turn deadline passes, and the next poll from the opponent records the timeout.
7. **How do you avoid double matches?** One atomic script removes the waiting ticket and marks both tickets. Creating the game afterwards is safe to repeat.
8. **What is local and what is global?** Games, snapshots, tickets and queues are local. Identity, ratings and long-term history are global.
9. **What if a region has too few players?** The service widens the skill band first. It then forwards the ticket to a busier region after 10 seconds.
10. **What changes for chess?** The game needs a full rules engine, two running clocks and a much longer move list. Clocks need fair timing, so the server should record arrival times, and the case for push grows stronger. A larger board only changes the win check, which can look at the lines through the last move.

## **What a strong answer shows at each level:**

The report has no level tag, so this scale is my own judgment.

- **SDE II:** The candidate accepts the REST rule and defines clean endpoints for matching, moves and board state. The server validates moves, the service is stateless, and the polling cost is estimated.
- **Senior:** The candidate adds conditional writes, safe retries, atomic matching and a bound on cache staleness. They show that polling dominates the load, and they explain what push would change.
- **Principal:** The candidate separates local from global data and defends that split. They size regions for the loss of one, set targets that match what players feel, and propose a small first version with a clear path to growth.

**Common mistakes:**

- Arguing with the REST rule, or adding a WebSocket anyway.
- Synchronizing games across regions without a reader who needs it.
- Keeping the board in the memory of one server.
- Trusting the client to report the winner.
- Spending the hour on the win check.
