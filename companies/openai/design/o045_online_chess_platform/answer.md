# o045: Online chess platform, design answer

**Short version:** The data volume is small, and the hard parts are ordering, time and recovery. One matcher owns each waiting pool, and one game server owns each live game. A move is accepted only after a conditional database commit. The clock is a subtraction between two server timestamps plus one timer for each game.

## **Clarify:**

I would ask these questions, and I give the default that I use if the interviewer leaves it to me.

| Question | Default |
|---|---|
| Which time controls do we support? | We support live games only, such as 3+2, 5+0 and 10+5. |
| How do rated and casual differ? | They use separate pools, and only rated games change ratings. |
| How large may the rating gap grow? | It starts at 50 points and grows to 400. |
| Does the clock run during a disconnect? | Yes. The opponent can claim a win after 60 s. |
| Who pays for time lost in our own outage? | We do. The player to move gets the time back. |
| Do opponents come from the same region? | Yes at first. A long wait allows the next region. |

**Priorities:** Correctness of the game record comes first, then clock fairness, then latency, then match quality.

## **Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Players online at peak | 2,000,000 x 8% | 160,000 |
| Live games at peak | 160,000 / 2 | 80,000 |
| Moves | 80,000 / 8 s | 10,000 per second |
| Outbound events | 10,000 x 2 players | 20,000 per second |
| Outbound bandwidth | 20,000 x 300 bytes | 6 MB/s |
| Game length | 80 single moves x 8 s | 640 s |
| New games | 80,000 / 640 s | 125 per second |
| Queue joins | 125 x 2 | 250 per second |
| Moves per day | 10,000 x 86,400 x 40% average load | about 346 million |
| Move rows per day | 346 million x 200 bytes | about 69 GB before indexes |
| Games per day | 346 million / 80 | about 4.3 million |
| Archive per day | 4.3 million x 1 KB | about 4.3 GB |

The game length, the 40% average load, and the row sizes are my assumptions.

**Check on the queue size:** The source suggests 16,000 waiting players. Little's law says that waiting players equal the join rate times the average wait. At 250 joins per second, 16,000 waiting players would mean a 64 s wait, which breaks the 5 s target. A healthy queue has fewer than 250 x 5 = 1,250 players. I treat 16,000 as a backlog test, not as the normal state.

**Servers:** I plan for 176,000 sockets. The 16,000 waiting players are 10% of the 160,000 online players, so the extra 16,000 is headroom.

- **Gateways:** Fifteen gateways run across three zones, at up to 20,000 sockets each. Losing a zone leaves ten gateways with room for 200,000 sockets.
- **Game servers:** Twelve servers hold about 6,700 games and 830 moves per second each. Losing a zone leaves eight, with 10,000 games and 1,250 moves per second each.
- **Game database:** Eight PostgreSQL shards take about 1,250 move commits per second each. A load test must confirm this figure.

## **API:**

The client uses REST for the queue and WebSocket for the game. Services call each other with gRPC.

```
POST   /api/chess/queue                 {mode, time_control, idempotency_key} -> {entry_id}
DELETE /api/chess/queue/{entry_id}      leave the queue
GET    /api/chess/queue/status          fallback if a push is lost
GET    /api/chess/games/{id}            snapshot for a reconnect
GET    /api/chess/games/{id}/moves      history
POST   /api/chess/games/{id}/move       fallback path for a move
POST   /api/chess/games/{id}/resign | /draw | /abort
POST   /api/chess/socket-ticket         one-time ticket, valid for 30 s
WSS    /ws/chess                        the first message carries the ticket
```

| Direction | Socket message | Key fields |
|---|---|---|
| client to server | `game.move` | game_id, move_number, uci, idempotency_key |
| client to server | `game.resume` | game_id, last_move_number |
| client to server | `game.draw_offer`, `game.draw_accept`, `game.resign` | game_id, move_number, idempotency_key |
| server to client | `game.matched`, `game.move`, `game.clock_sync`, `game.ended` | the fields shown in the question |

- **Rating:** The queue handler reads the rating from the database. It never accepts a rating from the client.
- **Socket login:** A long-lived token in the socket URL can leak through access logs, so I use a one-time ticket.
- **Client time:** The server logs `client_sent_at_ms` for diagnosis and never uses it for the clock.
- **Errors:** A stale move number returns 409 with the current snapshot. An illegal move returns 422, and the clock keeps running.

## **Data model:**

**Matchmaking database (one PostgreSQL primary with a standby in another zone):**

```sql
player(id PK, username UNIQUE, rating_blitz, rating_rapid, created_at)

queue_entry(id PK, player_id, mode, time_control, region, rating, joined_at,
            status,               -- waiting | matched | cancelled | expired
            game_id NULL)

active_slot(player_id PK, entry_id NULL, game_id NULL)   -- one ticket or game per player

match(game_id PK, white_id, black_id, mode, base_ms, increment_ms, created_at)

rating_change(game_id, player_id, category, before, after, PRIMARY KEY (game_id, player_id))

outbox(id PK, topic, payload, published_at NULL)
```

**Game database (sharded by game_id):**

```sql
game(id PK, vshard, white_id, black_id, mode, base_ms, increment_ms,
     status,                     -- active | white_won | black_won | draw | aborted
     result_reason, current_fen, move_count, turn,
     white_remaining_ms, black_remaining_ms, turn_started_ms,
     version, owner_epoch, started_at, ended_at)
INDEX game(vshard) WHERE status = 'active'

move_event(game_id, move_number, player_id, uci, fen_after,
           white_remaining_ms, black_remaining_ms, server_received_ms,
           idempotency_key,
           PRIMARY KEY (game_id, move_number))

clock_adjustment(game_id, version, added_ms, reason, PRIMARY KEY (game_id, version))
```

- **Clock columns:** The clock has a one-to-one relation with the game. I store it in the game row, so one update changes the board and the clock together.
- **Move key:** The primary key `(game_id, move_number)` makes it impossible to store two versions of move 17.
- **Illegal moves:** They go to a metric and a log. The history table holds only accepted moves.
- **Repetition:** A board string (FEN) does not record earlier positions. The game server therefore rebuilds the repetition counts from the move list.
- **Finished games:** A job writes each finished game as one compact row of about 1 KB. `game_id` values are ordered by creation time, so `move_event` is split into daily ranges of `game_id` and keeps its primary key. A partition is dropped after seven days, which keeps about 480 GB before indexes. The job first checks that every game in the partition is finished and archived.

## **Architecture:**

```
   client A                                             client B
      | REST          | WSS                                | WSS
      v               v                                    v
+-------------+   +------------------ WebSocket gateways ------------------+
| Queue       |   | auth, heartbeat, routing by the shard map, no game rules |
| handler     |   +-------+--------------------------------------^---------+
| (stateless) |           | gRPC: move, resume, resign           | push events
+------+------+           v                                      |
       | ticket + outbox  +----------------------------------------+
       v                  | Game servers                            |
+-------------+           | one owner and one mailbox for each game |
| Matchmaking |           | rules, clock, timer                     |
| PostgreSQL  |           +---------+--------------------^----------+
+--+-------^--+                     | conditional commit | create game
   | relay | claim two tickets      v                    |
   v       |                 +--------------+            |
+------+   |                 | Game         |            |
| Log  |   |                 | PostgreSQL   |            |
| by   |   |                 | 8 shards     |            |
| pool |   |                 +------+-------+            |
+--+---+   |                        | outbox: game.ended |
   v       |                        v                    |
+----------+--+           ratings, slot release, archive |
| Matcher     |------------ match.created (outbox) ------+
| one owner   |
| per pool    |     etcd: leases for pools and game shards
+-------------+     Redis: player to gateway presence, with expiry
```

**Path of a move:**

1. The gateway checks that the socket belongs to the player, and then it forwards the move to the game's owner.
2. The owner stamps the arrival time from its own clock and puts the move in the game's mailbox.
3. The owner checks the player, the turn, the move number, the remaining time and the legality of the move.
4. The owner commits the new state and the move row in one transaction.
5. The owner acknowledges the mover and pushes the move to the opponent at the same time.

| Latency step, same region | Budget |
|---|---|
| Client to gateway | 40 ms |
| Gateway to owner | 2 ms |
| Mailbox, rules and clock | 3 ms |
| Commit with a standby in another zone | 10 ms |
| Owner to the opponent's gateway | 2 ms |
| Gateway to opponent | 40 ms |
| **Total** | **97 ms, which leaves 53 ms under the 150 ms target** |

## **Deep dives:**

### 1. Matchmaking with a widening bucket

**Two services:** The queue handler accepts requests and is stateless. The matcher makes pairs and holds state. They scale and fail separately, so a slow matcher never blocks the join request.

**What the handler does:** One transaction inserts the ticket, takes the player's `active_slot`, and writes an outbox row. A relay publishes the row to a log that is partitioned by pool. A pool is a mode, a time control and a region, such as `rated | 5+0 | EU`.

**What the matcher does:** Exactly one worker consumes a pool partition, so tickets are handled one at a time. It keeps two structures in memory:

- a list of waiting tickets sorted by rating
- a heap of the next widening times

**Widening schedule:** The source gives the first two steps, and I chose the rest.

| Time waited | Allowed rating gap |
|---|---|
| 0 to 2 s | 50 |
| 2 to 4 s | 100 |
| 4 to 8 s | 200 |
| over 8 s | 400, and the next region is allowed if both players accept it |

**Pair rule:** Two players match when their gap fits the window of the one who has waited longer. The matcher always picks the nearest allowed player. A stricter rule needs the gap to fit both windows, and it gives fairer games with longer waits.

```python
def on_join(t):                       # t is a new ticket
    if t.id in seen: return           # the log can deliver twice
    seen.add(t.id)
    try_pair(t)

def on_timer(now):                    # wake at the earliest widening time
    while heap and heap[0].at <= now:
        t = heap.pop().ticket
        if t.waiting:
            try_pair(t)

def try_pair(t):
    c = nearest allowed ticket, scanning outward from t.rating up to 400 points
    if c:
        remove t and c from the list  # reserved in memory
        commit_match(t, c)            # puts the survivors back if the commit fails
    else:
        keep t in the list, and push its next widening time on the heap, if a step remains
```

**The queue is an event stream:** The ticket does not move between queues as it widens. The log delivers join and cancel events at least once, and ticket ids remove repeats. The matcher's memory holds the waiting set, and the heap triggers the second look. This is the direct answer to the reported sticking point.

**Why this is fast:** Any two waiting players in a pool are more than 50 points apart, or they would already be paired. A rating span of 3,000 points therefore holds at most about 60 waiting players. A scan within 400 points on each side touches about 16 of them. Pairs that we block, such as a recent repeat opponent, add a few more.

**The commit that prevents a double match:**

```sql
BEGIN;
UPDATE queue_entry SET status = 'matched', game_id = :g
 WHERE id IN (:a, :b) AND status = 'waiting';      -- must change exactly 2 rows
INSERT INTO match (...) VALUES (:g, ...);
UPDATE active_slot SET entry_id = NULL, game_id = :g WHERE player_id IN (:pa, :pb);
INSERT INTO outbox (topic, payload) VALUES ('match.created', ...);
COMMIT;                                            -- roll back if the first count is not 2
```

A cancel uses the same condition on `status`. The first commit wins, whether it is the cancel or the match. An old matcher that wakes up after losing its lease also fails this condition, so it cannot pair a player twice.

**Does it meet 5 s?** I assume that a popular pool gets 20% of one region's joins, and that the region has half the traffic. That is 250 x 50% x 20% = 25 joins per second. I also assume that ratings follow a normal curve with a standard deviation of 300.

- **Average player:** About 13% of joins fall within 50 points. That gives 3.3 candidates per second and a typical wait of 0.3 s.
- **Player two standard deviations away:** The rate is about 0.45 candidates per second at 50 points. The expected number of candidates in 5 s is 0.45 x 2 + 0.9 x 2 + 1.8 x 1 = 4.5. The chance of no match in 5 s is about e^-4.5, which is 1%.
- **Rare pools:** A pool with one join per minute cannot meet 5 s by any algorithm. I report the target for each pool, and I offer the player a busier time control.

**Making it faster:** The first steps are fewer and larger pools, faster widening, and a wider region for long waits. More matcher servers do not help, because the wait comes from too few candidates.

### 2. The clock

**Subtraction, no ticking:** The server stores the remaining time for both sides and the start of the current turn.

```python
def apply_clock(state, received_ms):
    left = state.remaining[state.turn] - (received_ms - state.turn_started_ms)
    if left <= 0:
        return TIMEOUT
    state.remaining[state.turn] = left + state.increment_ms
    state.turn = other(state.turn)
    state.turn_started_ms = received_ms
```

- **First moves:** Each side's first move skips the subtraction and the increment, but it still switches the turn and stores the new turn start. White's clock starts when Black has made the first reply, and a 30 s timer aborts a game that never starts.
- **One time source:** The game's owner stamps every move, so two servers never compare clocks during normal play. Inside one process the owner uses a monotonic clock that is anchored to wall time at load.
- **Stamp on arrival:** The owner stamps the move before it waits in the mailbox. Our own queueing never costs the mover time.
- **One timestamp for both sides:** The same stamp ends one turn and starts the next. The opponent pays for our commit time of about 10 ms, which is well under the 100 ms target.
- **Display:** The client counts down from `clock_sync`, which arrives with every move and every 10 s. The server's value replaces the display each time.

**Timeouts:** After each move, the owner sets one timer for the exact deadline. The timer puts a message with the current version in the same mailbox. A move that arrived earlier is ahead in the mailbox and changes the version, so the old timer message is ignored. The 80,000 timers fit easily in the memory of the game servers. A timeout is a draw if the opponent has no possible checkmate.

**Network delay:** With no correction, a player pays for the round trip on every move. A round trip of 80 ms over 40 moves costs 3.2 s. If the product wants to correct this, the gateway measures the delay with its own pings and gives back a small amount with a cap. It never uses a delay that the client reports, because a client can lie.

### 3. Moves that are never lost and never doubled

**Commit before acknowledge:** The owner tells the players about a move only after this transaction commits.

```sql
BEGIN;
UPDATE game SET current_fen = :fen, move_count = :n, turn = :next,
       white_remaining_ms = :w, black_remaining_ms = :b,
       turn_started_ms = :received, version = version + 1
 WHERE id = :g AND version = :v AND owner_epoch = :e AND status = 'active';  -- must change 1 row
INSERT INTO move_event (...) VALUES (:g, :n, ...);
COMMIT;
```

- **Two moves at once:** The mailbox orders them, and the second one has a stale move number. The version check protects us even if two servers both believe that they own the game.
- **Retries:** The owner checks for a repeat before it checks legality. If the stored move has the same key, it returns the stored answer. If the number is taken by a different key, it returns 409 with a snapshot.
- **Unknown commit result:** If the connection fails during a commit, the owner reads the game again before it says anything to the players.

**Why not Redis first?** A common answer keeps the live game in Redis and writes to PostgreSQL later. With a flush to disk every second, a crash can lose about one second of moves, which is up to 10,000 moves across the system. The commit takes about 10 ms of a 150 ms budget, so I can afford the safe order. The owner's memory already serves fast reads, and I use Redis only for presence.

### 4. Disconnect and reconnect

1. The gateway sends a ping every 5 s and marks the player as away after two missed replies.
2. The owner tells the opponent, and the clock keeps running.
3. The client reconnects to any gateway with a random backoff. It sends `game.resume` with the last move number that it saw.
4. The owner answers with the board, the missing moves, both clocks and any open draw offer.
5. The client sends its unconfirmed move again with the same idempotency key.
6. If the player is still away after 60 s, the opponent can claim the win.

If a whole gateway fails, thousands of players drop at once. The owner sees the lost gateway and restarts their 60 s counters, because the fault is ours.

### 5. Resuming after a game server crash

1. Each game belongs to one of 1,024 virtual shards. A server holds a 3 s lease on each shard it owns.
2. When the lease ends, another server takes the shard with a higher epoch number.
3. The new owner writes its epoch to every active game in the shard. The old owner can no longer commit, even if it was only paused.
4. The new owner loads the game rows and moves, and it rebuilds the repetition counts.
5. It adds the outage time to `turn_started_ms` and records a `clock_adjustment` row. The credit runs from the later of the last lease renewal and the turn start, up to the takeover. Without the turn start in that rule, a move committed just after the last renewal would give the next player extra time.
6. It sets a new timer for each game and sends a snapshot to both players.

I expect about 5 s in total, with 3 s for the lease and about 2 s for loading. A failure drill should measure it. No acknowledged move is lost, because each one was committed first.

### 6. Ending a game

A checkmate, resignation, timeout, draw or abort uses the same conditional update, so a game ends only once. The same transaction writes a `game.ended` outbox row. The rating consumer inserts into `rating_change` and updates the player in one transaction, so a repeated event changes nothing. Another consumer clears `active_slot`, and a third writes the archive.

## **Trade-offs:**

| Decision | Choice | What I give up |
|---|---|---|
| Match quality or speed | The window starts narrow and widens. | Some long waits end in uneven games. |
| Who must accept the gap | The longer waiter's window decides. | A new player can get a wide gap at once. |
| Matcher state | One owner keeps memory for each pool. | A failover needs a rebuild from waiting tickets. |
| Redis sorted set and a script | I skip it. It also works, because the script can claim both players in one step. | I give up a simple shared store, but I avoid a second copy of the ticket state. |
| Live game state | The commit comes first, and the owner's memory serves reads. | Each move takes about 10 ms longer than a memory-only design. |
| Clock during a disconnect | It keeps running. | A player with a bad network suffers, but nobody can pause by unplugging. |
| One region for each game | One owner gives a clear order of events. | Players far apart see more delay, so 150 ms holds only within a region. |

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Gateway dies | Its players drop. | They reconnect elsewhere with backoff, and the games continue. |
| Game server dies | Its games freeze for about 5 s. | The lease moves, and the clock credit applies. |
| Old owner wakes up | Two servers could both decide. | The epoch check rejects the old one. |
| Matcher dies | A pool stops pairing. | The next owner loads waiting tickets and then reads the log. Ticket ids remove repeats. |
| Matcher falls behind | Waits grow. | The backlog alarm fires, and I move busy pools to their own workers. |
| Database primary fails | Moves on one shard stop. | The standby in another zone takes over, and the time is credited. |
| Match committed but the game is missing | Players wait after pairing. | The outbox retries, and game creation is idempotent on `game_id`. |
| Both players vanish | A game might never end. | The timer still fires and ends it. |
| Clock jump on a host | Deadlines could shift. | The monotonic clock ignores it, and time-sync offset raises an alarm. |

**Metrics that I watch:**

- **Matching:** I track P95 wait by pool, average rating gap, cancel rate and log lag. Waiting tickets above about 60 in one pool mean that the matcher is behind.
- **Moves:** I track P95 delivery in three parts, which are inbound, commit and outbound.
- **Clock:** I track the delay between a timer's deadline and its handling. The alarm is set at 50 ms, which is half of the target.
- **Correctness:** I count version conflicts, epoch rejections and 409 replies. A nightly job replays a sample of games and compares the final board and clocks.
- **Availability:** A target of 99.95% allows 43,200 x 0.05% = 21.6 minutes of downtime in 30 days.

**Release safety:** A server that is being updated hands its shards over before it stops. Players then see a very short pause and no lease timeout.

## **Follow-ups:**

1. **How do you match players?** One matcher owns each pool. It pairs a new player with the nearest rating inside the allowed window.
2. **How do you make it faster?** I widen the window sooner, merge rare pools and allow the next region. The limit is the number of candidates, and compute is small.
3. **What happens on disconnect and reconnect?** The clock runs, the client resumes with its last move number, and the owner sends a snapshot. The opponent can claim after 60 s.
4. **What is the schema?** The core tables are player, queue_entry, active_slot, match, game with clock columns, move_event and rating_change.
5. **How are the handler and matcher split?** The handler commits a ticket and publishes an event. The matcher consumes events in order, keeps waiting players in memory, and uses a heap of widening times. A conditional update claims both tickets.
6. **How do you resume after a crash?** A new owner takes the shard with a higher epoch, reloads committed state, credits the outage time and resets the timer.
7. **What changes at ten times the load?** The system would see 100,000 moves per second and 2,500 joins per second. I would add game shards, game servers and gateways in proportion. Pools are already independent, so most need no change. I would split one hot pool by rating band only if a load test shows a need. A ticket near a band edge would then move to a shared wider band when its window grows.
8. **How would you add spectators?** The owner publishes each committed move once to a fan-out layer with a short delay. Spectators never connect to the game's owner.
9. **How would you catch engine cheating?** The server cannot see it during a move. An offline job compares moves with engine choices and studies move times. A person reviews the case before a ban, because a false ban is costly.

## **What a strong answer shows at each level:**

The source does not state a level, so these bars are my judgment.

- **Mid level:** The candidate draws the full flow and uses WebSocket for moves. The server checks legality and computes the clock by subtraction. The schema stores every move.
- **Senior level:** The candidate also separates the handler from the matcher and explains the widening step exactly. Retries, cancel races and the race between a move and a timeout all have clear answers. The failover plan protects committed moves.
- **Staff level:** The candidate also checks the given numbers and sees that 16,000 waiting players conflict with a 5 s wait. The epoch check, the clock credit after an outage and the limits of the 5 s target appear without a prompt. Each choice has a cost and a metric.

**How to spend 60 minutes:** Use 5 minutes for scope, 5 for numbers, 10 for the API and data, and 15 for the end-to-end flow. Keep 20 for matching, the clock and recovery, and 5 for a summary. The interviewer may move fast, so give the one-sentence answer first each time.
