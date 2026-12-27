# o048 answer: Real-time multiplayer typing race

**Short version:** One room server owns each race and replays every player's keys against the passage. The client applies the same freeze rule at once, so the player sees no delay, and the server's replay decides what counts. The finish time is the client's timestamp, limited to at most 150 ms before the server received the key. The server waits up to that limit before it names a winner. Room state is checkpointed every second, and clients keep recent keys, so a new server can continue a race.

**Plan for 60 minutes:** Spend 8 minutes on requirements, 5 on arithmetic, 7 on the API and data, and 10 on one end-to-end race. Use 25 on deep dives and 5 on failures and wrap-up. One staff-target candidate drew components at once and was asked to start over. Another candidate opened slowly and reached only matchmaking and the penalty. Get agreement on the requirements before drawing, and watch the clock.

The source gives no traffic numbers. Every number below is an assumption or is computed from one.

**Clarify:**

I would ask these questions and state a default for each.

1. Does "first to finish" mean first to press the last key, or first to reach the server? I choose the first key press, as far as the server can verify it.
2. Does a wrong character enter the text? I assume that it does not, so the cursor stays in place and there is no backspace.
3. What happens to keys during a freeze? They are ignored, and they do not extend it.
4. When does a race start with fewer than 8 players? It starts after about 10 seconds of waiting if at least 2 players are present.
5. Do spectators need the same delay as racers? I assume that 2 seconds of delay is fine for them.
6. Must a race survive a server crash? I assume yes, with a pause of about 5 seconds in the live view.

**Functional scope:** Users pick a language, get matched, race, see progress and errors, watch races, and see results and ranks.

**Targets:**

- Local feedback on a key or a freeze takes less than 20 ms, because it needs no network.
- Opponent progress arrives in under 200 ms at p95 inside a region.
- Matching takes under 10 seconds at p95 in busy pools.
- A committed result is never lost or counted twice.
- Race availability is 99.95%.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Average concurrent racers | 2M daily players x 10 races x 75 s / 86,400 s | about 17,400 |
| Peak concurrent racers | a little under 6 times the average | 100,000 |
| Peak rooms | 100,000 / 5 players per room | 20,000 |
| Race starts at peak | 20,000 rooms / 75 s | about 267 per second |
| Keys in | 100,000 x 5 characters per second (60 words per minute) | 500,000 per second |
| Updates out, one per key | 500,000 x 4 opponents | 2M per second |
| Updates out, one snapshot per 100 ms | 100,000 x 10 | 1M per second |
| Snapshot traffic | 1M x 100 bytes | 100 MB/s, or 0.8 Gbit/s |
| Checkpoints | 20,000 rooms x 1 per second x 1 KB | 20 MB/s |
| Races per day | 20M player races / 5 | 4M |
| Result storage | 4M x 700 bytes | 2.8 GB per day, about 1 TB per year |
| Key logs | 4M x 5 players x 300 keys x 4 bytes | 24 GB per day |

These numbers lead to four conclusions.

- **Message rate is the main load:** Bandwidth and storage are small. At an assumed 50,000 incoming messages per second per room server, 10 servers carry the load. I would run about 20 across regions.
- **Snapshots bound the output:** One snapshot per tick costs the same in a fast 8-player room as in a slow one. Per-key forwarding grows with both speed and room size.
- **Batching input helps only bursts:** An average typist presses a key every 200 ms, so a 100 ms batch usually holds one key. The batch caps ordinary traffic at 10 messages per second. A wrong key and the last key skip the batch and go out at once, because a 100 ms wait would use up the delay credit in deep dive 3.
- **Keys must not go to the main database:** It handles only 267 race results per second at peak.

**API:**

Matchmaking uses HTTP, and the race uses one WebSocket.

```text
POST   /v1/queue            {language, mode}      -> {ticketId}
DELETE /v1/queue/{ticketId}
GET    /v1/races/{raceId}                         -> result and ranks
GET    /v1/races/live?language=en                 -> races open to spectators
GET    /v1/leaderboards/{language}?season=&cursor=
GET    /v1/leaderboards/{language}/me             -> rank and nearby players
WS     /v1/play?token=...                         racers
WS     /v1/watch/{raceId}                         spectators, read only
```

| Transition | Server to client | Client to server |
|---|---|---|
| queue to waiting | `MATCHED {raceId, joinToken}` | `JOIN {joinToken}` |
| waiting to countdown | `COUNTDOWN {passage, startAt, players}` | `PONG` for clock samples |
| countdown to racing | none, because each client starts at `startAt` | `KEYS {firstSeq, keys: [{ch, t}]}` |
| racing to frozen | `ACK {seq, durableSeq, pos, errors, frozenUntil}` | none, because the client is already frozen |
| frozen to racing | none, because the end time is known | `KEYS` |
| any time | `SNAPSHOT {version, players: [{pos, errors, frozenUntil, status}]}` | `RESUME {raceId, lastVersion}` |
| to finished | `PROVISIONAL`, then `RESULT {ranks, times}` | none |

The field `t` is the number of milliseconds since the start on the client's monotonic clock. The client never sends a percentage or a claim that it has won. Account identity comes from the login session.

**Data model:**

- **In memory on the room server:** The room holds `raceId, epoch, state, startAt, passageId, passageVersion`. Each player holds `pos, lastSeq, errors, frozenUntil, debtMs, rttMin, clockOffset, connected`.
- **`passages`:** `(passage_id, version)`, language, difficulty, text, length, status. A version never changes, so a race can always be replayed.
- **`races`:** `race_id` primary key, language, region, passage and version, `start_at`, `state`, `epoch`, `recovered`.
- **`race_players`:** `(race_id, player_id)` primary key, `place, finish_ms, errors, wpm, accuracy, status`. An index on `(player_id, start_at)` serves the history page.
- **`ratings`:** `(player_id, language, season)` primary key, `rating, version`.
- **`outbox`:** Events that are written in the same transaction as the result.
- **Object storage:** Compressed key logs are kept for 30 days for replays and cheat review.
- **Redis:** It holds queue tickets with an expiry, plus leaderboard sorted sets. Both can be rebuilt.

I use Postgres for the durable tables because the write rate is low and the result needs one transaction.

**Architecture:**

```text
 racers --WS--> [ gateways ] <----> [ room servers ] ---checkpoint 1/s---> [ replicated store ]
                     ^                 |   |    |
                     |                 |   |    +--result txn--> [ Postgres + outbox ]
 users --HTTP--> [ API ] --> [ matchmaker ] |                          |
                     |            |         |                    [ rating worker ]
                     |      [ directory:    |                          |
                     |        race -> node, |                    [ Redis leaderboard ]
                     |        epoch, lease ]|
 spectators --WS--> [ watch edge nodes ] <--+ one stream per race
                                                  [ passage pool ] --> matchmaker
```

**One race from start to end:**

1. The API writes a ticket. The matchmaker groups tickets, picks a passage, chooses a room server and records the owner in the directory.
2. The gateways tell each player, and the players join. The room waits up to 5 seconds and cancels if fewer than 2 arrive.
3. The room sends the passage with a start time 5 seconds ahead. Everyone can read the text during the countdown, so an early copy gives no advantage.
4. Each client converts the start time to its own clock and starts by itself. A late message does not delay anyone.
5. Keys flow to the room server. It replays them, sends an ack, and sends a snapshot to everyone every 100 ms if something changed.
6. The first finish starts a short settling period. The winner is then fixed and shown.
7. The race closes, and one transaction saves the result and the outbox event. The rating worker then updates ratings and the leaderboard.

**State machine:** The room moves through waiting, countdown, racing, settling and finished. It can also end as cancelled. Frozen belongs to a player and never to the room, because the other players keep typing. Disconnected is a separate flag, so a player can be both frozen and offline.

**Deep dives:**

**1. Freeze and unfreeze:**

The same small rule runs on both sides.

```text
on key(seq, ch, t):
    if seq <= lastSeq: ack again and stop          # duplicate
    if seq >  lastSeq + 1: ask for lastSeq + 1 and stop   # gap
    lastSeq = seq                                  # a dropped key is still consumed
    if t < lastT or t < frozenUntil: drop, flag, send full state, stop
    lastT = t
    if ch == passage[pos]: pos += 1
    else: errors += 1; frozenUntil = t + 1000
```

- **The client applies it first:** It has the passage, so it blocks input and shows the lock with no round trip. An honest client never sends a key from inside a freeze.
- **The server decides:** It replays the keys and reaches the same state. The ack repeats `frozenUntil`, which corrects a client that differs.
- **There is no timer to fire:** The freeze ends when a key's time reaches `frozenUntil`. This avoids a scheduled job for every error and removes the need for an unfreeze message.
- **Opponents see it in the snapshot:** It carries `frozenUntil`, so their screens can count down without more messages.

A server-only freeze would be simpler, but it would tell the player about the mistake one round trip late. The keys typed in that time would then vanish. A client-only freeze could be removed by anyone who edits the client.

**2. Penalty time:**

The freeze already takes real time, so the finish time includes it. Adding 1 second per error again would count it twice. Freezes cannot overlap, because no key is judged during one. The shown penalty is therefore `errors x 1 s` once the player finishes.

Here is an example with 300 characters, 4 errors and a finish at 62 seconds. The penalty shown is 4 seconds. Speed is 300 / 5 = 60 words in 62 seconds, which is about 58.1 words per minute. Accuracy is 300 / 304, or about 98.7%.

**3. Fair finish time:**

| Policy | Strength | Weakness |
|---|---|---|
| Server arrival time | It is simple and hard to fake. | It favors players who are near the server. |
| Client timestamp | It ignores network delay. | A changed client can claim any time. |
| Client timestamp with a server limit | It removes most of the delay and limits cheating. | It needs clock samples and a short wait. |

I choose the third policy.

- **Clock samples:** The server pings each client several times during the wait and the countdown. It keeps the sample with the smallest round trip and estimates the clock offset from it. The offset error is at most half of that round trip.
- **Credit:** `credit = min(150 ms, rttMin / 2 + 30 ms)`. The 30 ms covers normal jitter.
- **Finish:** `finish = max(t, arrival - credit)`, where both times count from the start. A key that claims to be later than its own arrival, beyond a 20 ms tolerance, is refused.

In the example from the question, B typed the last key at 60,000 and it arrived at 60,120. B's credit is min(150, 120 + 30) = 150, so the limit is 59,970 and B keeps 60,000. A keeps 60,050. B wins, and an arrival-only rule would have picked A.

**Settling:** No finish can be earlier than its arrival minus 150 ms. If the best finish so far is F, the server can fix the winner once its clock passes F + 150 ms. Any key that arrives later must have a later finish. The client shows "photo finish" during that wait. Two finishes at the same millisecond share the place.

**Late error keys:** A changed client could pretend that a mistake happened earlier, so that its freeze ends sooner. The server charges for that. For each error it adds `min(1000, max(0, arrival - credit - t))` to a debt, and it adds the debt to the finish time. The debt is only ever positive, so the settling rule still holds. An honest player with a long network stall on an error key can also be charged, and I accept that cost.

**What remains unfair:** A client can still gain up to its credit, both at the finish and at each error. I look for this in the logs by comparing the lag of error keys with the lag of other keys. A very uneven route also shifts the clock estimate. Matching players in the same region keeps all of these effects small.

**4. Matchmaking for 2 to 8 players:**

- **Pools:** There is one pool for each region, language and mode. One matchmaker process owns a pool under a lease, so two processes never form rooms from the same tickets.
- **Order:** The pool keeps tickets sorted by rating. Every 250 ms, the matchmaker takes the oldest ticket and gathers the nearest ratings.
- **Skill window:** It starts at 100 rating points on each side and grows by 50 every 2 seconds. A pair is allowed only if each player is inside the other's window.
- **Fill or time out:** A room starts at 8 players. It also starts when its oldest ticket has waited 10 seconds and at least 2 players fit.
- **Quiet pools:** After 15 seconds, the search adds nearby regions with a delay limit. After 30 seconds, the user can choose a practice race or keep waiting. Any bot is clearly labeled.
- **Claim:** One atomic step moves all chosen tickets from waiting to matched with the new race ID. If a player cancelled first, the whole step fails and is tried again.

Larger rooms are more fun, but they need a longer wait. In a pool with one arrival per second, 8 players take about 8 seconds, so the 10-second limit is reasonable. In a pool with one arrival every 10 seconds, most races have 2 players.

**5. Input validation and cheating:**

The server knows the passage, so a false progress claim is impossible. The client must send the actual characters. The client also has the passage, so a script can still send the right ones. Validation cannot prove that a person typed them.

I add several checks. The gateway limits the message rate. The room flags speeds above a set limit, very even gaps between keys, and pasted blocks. Flagged results are held from the leaderboard and reviewed from the key log. A ban is never based on a single race.

**Text details:** The server and the client compare normalized Unicode graphemes. Input methods for Chinese or Japanese commit several characters at once. The server accepts the correct prefix, applies one freeze at the first wrong character, and drops the rest.

**6. Passages:**

A background job fills a pool for each language and difficulty. A language model may draft the text, and then filters and human review approve it. Generating text at match time would add delay and could show harmful content. The matchmaker avoids passages that any player in the room saw recently.

**7. Spectators:**

The room server sends one stream per race to the watch tier. Edge nodes copy it to viewers, so a popular race adds almost no work for the racers. At 200,000 viewers, 5 updates per second and 120 bytes each, the output is 120 MB/s. With 20,000 viewers per node, that needs 10 nodes. A new viewer first gets a full snapshot. A slow viewer skips to the newest one. The 2-second delay also makes it harder to help a racer.

**Trade-offs:**

| Choice | Alternative | Reason |
|---|---|---|
| One stateful owner per room | Stateless servers with Redis for each key | One owner gives a clear order and low delay. The cost is a recovery plan. |
| WebSocket | UDP or WebRTC data | Every key must arrive in order. One lost packet can delay later ones, which is acceptable at this rate. |
| Gateway in front of rooms | Direct connection to the room server | The socket survives a room move. It costs one short hop. |
| Snapshots every 100 ms | One message per key | The output is bounded, and any later snapshot repairs a lost one. |
| Checkpoint each second plus client replay | Synchronous log of every key | It writes far less. The last second depends on the clients. |
| Regional races | Global races | Delay is lower and fairer. Small languages wait longer. |

**Failure modes and monitoring:**

**Loss of a room server:** This is the main failure question.

1. Each room server holds a 3-second lease in the directory. It stops accepting keys if it cannot renew the lease.
2. When the lease ends, the directory assigns its rooms to other servers and raises each room's epoch. The gateways reconnect the room traffic.
3. The new owner loads the last checkpoint, which is at most about 1 second old, and takes new clock samples.
4. Players keep typing during the gap, because their clients have the passage and the freeze rule. Each client keeps every key until `durableSeq` covers it. It then sends the rest again.
5. The new owner replays those keys by sequence number, so repeats have no effect. It sends a full snapshot and continues.

The start time is stored as wall-clock time, because a monotonic clock has no meaning on another machine. Synchronized server clocks can differ by a few milliseconds, which is well inside the credit.

The checkpoint store and the result table refuse writes from an older epoch. The gateways drop messages from an older epoch as well. A slow old owner therefore cannot save a second result.

Arrival times from the gap are lost, so the server cannot check timestamps inside it. For that gap, the server accepts the client times as they are and charges no debt. It names no winner until every player has resumed or passed the 15-second limit. If somebody finished inside the gap, the race still shows a result, but ratings do not change. If the checkpoint is also lost, the race is cancelled with no rating change. The system never guesses a winner.

| Failure | Response |
|---|---|
| Player disconnects | The clock runs on, and local typing continues. On return, the client resumes from the last acknowledged key. After 15 seconds the player forfeits. |
| Gateway dies | Clients reconnect to another gateway after a random short wait and send `RESUME`. |
| Matchmaker dies | Another process takes the lease and reads the tickets from Redis. |
| Redis is lost | Clients queue again, and the leaderboard is rebuilt from Postgres. Running races continue. |
| Postgres is slow at the end | The room keeps the result in its checkpoint and retries. The unique race ID makes a repeat safe. Players see "saving". |
| Deployment | The server takes no new rooms and drains. Most races end within 2 minutes. |
| Region fails | Active races there are cancelled without rating changes, and new players go to the next region. |

**Service metrics:** I track key-to-opponent delay, matching time by pool, room size, reconnect rate, checkpoint age and recovery time. Alerts fire on delivery delay, stuck rooms and failed result writes.

**Fairness metrics:** I track the win rate by round-trip group among players of equal rating. It should be flat. I also track the share of finishes that hit the credit limit, the number of times arrival order and official order differ, and the debt charged.

**Follow-ups:**

1. **Rank players by score:** I would first ask which score is meant. Inside a race, players are ordered by official finish time, and unfinished players follow by progress. Across races, each language has a season rating.
   - **Rating update:** Each player is compared with every opponent, and `change = K / (n - 1) x sum(actual - expected)`. Take three equal players and K = 32. The first gains 16, the second stays level, and the third loses 16.
   - **Store:** Postgres holds the truth, and a Redis sorted set holds the order. At peak there are 267 x 5, or about 1,335 updates per second. Ten million players at about 100 bytes each need about 1 GB, so one node per language is enough, plus a replica.
   - **Correctness:** The worker records each `(race, player)` pair once and writes the new absolute rating with a version. A repeated event therefore changes nothing. The rank is one plus the number of players with a higher rating, so ties share a rank.
2. **Reduce network delay effects:** Match by region, start everyone at one agreed time, credit measured delay up to 150 ms, and settle before naming a winner. Deep dive 3 gives the details.
3. **Recover a race after a server failure:** Use the lease, the epoch, the checkpoint and the client replay described above.
4. **Validate each player's input:** Replay the characters in sequence order, check each time against its arrival, and send suspicious logs to review.
5. **Matchmaking:** Use rating windows that widen, with the fill-or-timeout rule. Chess needs exactly 2 players, and this game must also choose the room size.
6. **Compare with chess:** These points separate the two designs.
   - **What carries over:** Rooms, one owner, matching by rating, live push, reconnection and saved results all stay the same.
   - **What changes:** Chess has one move every few seconds and players take turns. Here all players act at once, about 5 times per second each. The finish can be decided by milliseconds, the freeze needs a local copy of the rule, and rooms have up to 8 players.
   - **Persistence:** A chess server can save every move before it confirms it. Here I save checkpoints, because saving each key would cost 500,000 writes per second before any batching.
7. **Traffic grows 10 times:** Rooms are independent, so I add room servers and gateways. Checkpoints grow to 200 MB/s, and I would split that store by race ID. Matchmaker pools are already split by region and language.

**What a strong answer shows at each level:**

These levels are a study guide for this bank. The source does not give a scoring rubric.

- **Mid-level:** The candidate agrees on the rules and draws one full race. The server checks characters, clients use WebSocket, and results are saved once.
- **Senior:** The candidate enforces the freeze on both sides and explains why the penalty is not added twice. The candidate notices that arrival time is unfair, gives a bounded fix, and handles duplicates, reconnection and small pools.
- **Staff:** The candidate leads the scope discussion and checks agreement before each step. The candidate defines finish time before drawing, proves when the winner is safe to announce, and states what cheating remains. The candidate also gives a full failover path with fencing, and names the fairness metrics that would show a mistake.
