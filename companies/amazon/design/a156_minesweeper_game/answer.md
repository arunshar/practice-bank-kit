# a156: Design a game you enjoy (Minesweeper), design answer

**Short version:** Write the rules as one `Board` class that knows nothing about users or storage. Put a stateless game service around it, and store each game as one versioned item. The server never sends mine positions before the game ends. Leaderboards, statistics and replays are built from finished games.

**Plan for the hour:** I would spend 5 minutes on scope, 15 on classes and rules, 15 on storage and multiple users, and 5 on failures. The rest may go to Leadership Principles. If the interviewer wants only one half, I would keep the classes and the flood opening.

## **Clarify:**

I would ask these questions and offer a default for each one.

| Question | Default |
|---|---|
| Does "multi-user" mean separate games or a shared board? | Separate solo games first, then a shared board for up to 4 players |
| Is the first click always safe? | Yes, and it always opens a zero cell |
| Do we need ranked times? | Yes, so the server must decide each move |
| How long can a player leave a game? | 7 days |
| Which board sizes exist? | Three presets, plus custom boards up to 50 by 50 |

**Rules that must always hold:**

1. An unfinished game never reveals a mine position or the number under a covered cell.
2. An accepted command survives a server crash.
3. A repeated request changes the game at most once.
4. A finished game never changes again.

**Out of scope:** I leave out payments, chat and matchmaking between strangers.

## **Scale:**

All inputs are my assumptions, and I would check them with the interviewer.

| Quantity | Arithmetic | Result |
|---|---|---|
| Games per day | 1M players x 5 games | 5M |
| New games | 5M / 86,400 s | 58/s average, 289/s at a 5x peak |
| Commands | 5M x 60 / 86,400 s | 3,472/s average, 17,361/s at peak |
| Games in play | 57.9/s x 240 s per game | 13,889 average, 69,444 at peak |

**Size of one game:** An expert board has 480 cells. One bit per cell takes 60 bytes. Three bitsets (mines, open cells and flags) take 180 bytes. Attribute names, ids and times bring the state to about 500 bytes. A log of 60 moves at 12 bytes each adds 720 bytes, so a finished game is about 1.2 KB.

**Storage:**

- Resumable games: 5M x 7 days x 1.2 KB is about 42 GB.
- Result rows: 5M x 300 bytes is 1.5 GB per day, or about 550 GB per year.
- Replays: 5M x 720 bytes is 3.6 GB per day, or about 108 GB for 30 days.

**Database load:** DynamoDB charges one write unit per 1 KB. I plan for 2 units per command because the log grows past 1 KB. That gives about 35,000 write units per second at peak. The reads need about 17,400 strongly consistent read units, because the item normally stays under 4 KB. I would check this against the account's table quota before launch.

**Servers:** Assume that a load test shows 1,000 commands per second for each task. The peak needs 18 tasks. I would run 30 across three zones, so 20 remain when a zone fails.

**Conclusion:** The data is small. The request rate is moderate and splits cleanly by game. Correct state changes matter more here than raw scale.

## **API:**

```text
POST /v1/games                    {difficulty | rows, cols, mines, mode, ranked}
                                  Idempotency-Key header -> 201 {gameId, version, view}
GET  /v1/games/{gameId}           -> {version, status, elapsedMs, nextSeq, view}
POST /v1/games/{gameId}/commands  {commandId, seq, type, row, col, on?, expectedFlags?}
                                  -> {version, status, opened:[{row,col,clue}], flags:[...]}
POST /v1/games/{gameId}/players   {inviteToken}          join a shared board
GET  /v1/leaderboards/{board}?limit=100
GET  /v1/players/me/games?status=ACTIVE&cursor=...
WS   /v1/games/{gameId}/live      server pushes {version, delta}
```

- **Command types:** `REVEAL`, `SET_FLAG` and `CHORD`.
- **Set, not toggle:** `SET_FLAG` carries `on: true` or `on: false`. A toggle that is sent twice would undo itself.
- **View:** The `view` lists only open cells with their numbers, plus the flags. Mines appear only after the game ends.
- **Errors:** The API returns 400 for a cell outside the board, 403 for a player who is not in the game, and 409 for a command on a finished game or with an unexpected `seq`.
- **Live channel:** Solo play uses plain HTTP. Only shared boards need a WebSocket.

## **Data model:**

**Classes:**

| Class | Responsibility |
|---|---|
| `Board` | Holds cells and applies the rules. It has no user, clock or database. |
| `MinePlacer` (interface) | Chooses mine cells. Implementations are `RandomPlacer` and `FixedPlacer`. |
| `Game` | Joins a board to its players, clock, version and move log. |
| `Command` | Describes one move, with its id, player and cell. |
| `GameRepository` (interface) | Loads a game and saves it only if the version still matches. |
| `GameService` | Checks access, loads the game, applies the command, saves it and builds the safe view. |

**Why cells are not objects:** Three bitsets hold all the cell facts. The number on a cell is computed from the mines, so it cannot disagree with them. A `Cell` class is also a fair choice on a whiteboard, because it is easier to read.

**Game states:** `READY` moves to `ACTIVE` on the first reveal. `ACTIVE` moves to `WON`, `LOST` or `EXPIRED`. The first reveal can also win at once when the board has few mines. The last three states are final.

**Tables (DynamoDB):**

```text
Games          PK gameId
               rows, cols, mineCount, mode, ranked, rulesVersion, status, version,
               mines, shown, flags              (bitsets)
               players {playerId: {slot, lastCommandId, lastSeq}}
               moves                            (packed 12-byte records)
               startedAt, finishedAt, expiresAt

PlayerGames    PK playerId   SK gameId           status, updatedAt  (lists a player's games)
Results        PK playerId   SK finishedAt#gameId
               board, outcome, elapsedMs, ranked
PlayerStats    PK playerId   SK board            played, won, bestMs
DailyBoards    PK date       mines, startCell
```

**One item per game:** Every command touches one game. One item makes the state change, the version, the command id and the move log commit together. The partition key is `gameId`, which spreads the load evenly.

**Finding a player's games:** One transaction creates the `Games` item and its `PlayerGames` row. The result worker later sets the final status on that row. The list can lag for a moment, so opening a game always reads `Games`.

**Store the mines, not only a seed:** A seed is smaller, but a later change to the random generator would change old boards. The 60-byte bitset avoids that risk.

**Bound on item size:** I accept at most 4,000 flag or chord commands per game. A custom board has at most 2,500 reveals. The log then stays under 6,500 x 12 bytes, which is 78 KB and well below DynamoDB's 400 KB item limit.

## **Architecture:**

```text
 Browser / phone
   |  HTTPS commands            ^  WebSocket (shared boards only)
   v                            |
 API gateway: login, rate limits
   |                            |
   v                            |
 Game service (stateless) ---> Live gateway <--> Redis pub/sub
   |   Board rules run here
   v
 DynamoDB Games  (conditional write on version)
   |
   v  change stream, filtered to finished games
 Result worker ---> Results + PlayerStats (DynamoDB)
   |          ---> Redis sorted sets (leaderboards)
   +----------> S3 (replays, 30 days)
```

**Path of one reveal:**

1. The gateway checks the login and the rate limit.
2. The service reads the game with a strongly consistent read and checks that the player belongs to it.
3. If the command id equals this player's last one, the service returns the current view. If `seq` is not the player's last value plus one, it returns 409 with the current view and the expected `seq`.
4. The `Board` applies the reveal in memory.
5. The service writes the new item on the condition that `version` has not changed.
6. The service returns only the newly opened cells. For a shared board, it also publishes them.

The reply leaves after the write succeeds, so a player never sees a move that the system can lose.

## **Deep dives:**

### 1. The rules in code

This class is the part that I would write on the board. The placer is passed in, so a test can use a fixed set of mines.

```python
from collections import deque
from enum import Enum

class Status(Enum):
    READY = "READY"
    ACTIVE = "ACTIVE"
    WON = "WON"
    LOST = "LOST"

class Board:
    """Rules only. It knows nothing about users, storage or clocks."""

    def __init__(self, rows, cols, mine_count, place_mines):
        if rows < 1 or cols < 1:
            raise ValueError("the board needs at least one cell")
        if not 1 <= mine_count <= rows * cols - 9:
            raise ValueError("mine_count must leave a safe opening")
        self.rows, self.cols, self.mine_count = rows, cols, mine_count
        self._place = place_mines          # injected strategy
        self._mines = set()
        self._shown = set()
        self._flags = set()
        self.status = Status.READY

    def reveal(self, r, c):
        """Return {cell: clue} for newly opened cells. A mine has clue -1."""
        cell = self._check(r, c)
        if self._over() or cell in self._flags or cell in self._shown:
            return {}
        if self.status is Status.READY:
            safe = {cell, *self._around(cell)}
            self._mines = self._place(self.rows, self.cols, self.mine_count, safe)
            self.status = Status.ACTIVE
        return self._open([cell])

    def set_flag(self, r, c, on):
        cell = self._check(r, c)
        if self._over() or cell in self._shown:
            return False
        (self._flags.add if on else self._flags.discard)(cell)
        return True

    def chord(self, r, c):
        cell = self._check(r, c)
        if self._over() or cell not in self._shown:
            return {}
        around = list(self._around(cell))
        flagged = sum(n in self._flags for n in around)
        if self._clue(cell) == 0 or flagged != self._clue(cell):
            return {}
        return self._open([n for n in around if n not in self._flags])

    def _open(self, starts):
        starts = [s for s in starts if s not in self._shown]
        hit = [s for s in starts if s in self._mines]
        if hit:
            self.status = Status.LOST
            return {s: -1 for s in hit}
        opened, queue = {}, deque(starts)
        self._shown.update(starts)         # mark on enqueue, not on dequeue
        while queue:
            cell = queue.popleft()
            opened[cell] = self._clue(cell)
            if opened[cell]:
                continue
            for n in self._around(cell):
                if n not in self._shown and n not in self._flags:
                    self._shown.add(n)
                    queue.append(n)
        if len(self._shown) == self.rows * self.cols - self.mine_count:
            self.status = Status.WON
        return opened

    def _clue(self, cell):
        return sum(n in self._mines for n in self._around(cell))

    def _around(self, cell):
        r, c = cell
        for i in range(max(0, r - 1), min(self.rows, r + 2)):
            for j in range(max(0, c - 1), min(self.cols, c + 2)):
                if (i, j) != cell:
                    yield i, j

    def _check(self, r, c):
        if not (0 <= r < self.rows and 0 <= c < self.cols):
            raise IndexError("cell is outside the board")
        return r, c

    def _over(self):
        return self.status in (Status.WON, Status.LOST)
```

**Mark on enqueue:** The queue marks a cell as shown when it adds it. If it marked cells only on removal, the same cell could enter the queue many times.

**No recursion:** A 50 by 50 board can open 2,500 connected cells. A recursive version could pass Python's default recursion limit of 1,000, and the queue avoids that.

**Cost:** One reveal is O(R x C) in the worst case. Each safe cell opens only once, so all reveals in a game together cost O(R x C). A flag change is O(1). The loaded bitsets add O(R x C) per request, which is only 180 bytes on an expert board.

**Win check:** The player wins when the number of open cells equals `R x C - mines`. Flags play no part, so a player cannot win by placing flags at random.

**Dry run:** I use the 4 by 5 example in `question.md`. A reveal of (0,0) opens 12 cells and stops at the numbers. There are 20 - 3 = 17 safe cells, so the game stays `ACTIVE` with 5 left.

### 2. A safe first click

The service places mines at the first reveal, after it knows the clicked cell. It removes that cell and its neighbors from the list of candidates and samples from the rest. An expert board then has 480 - 9 = 471 candidates for 99 mines when the click is not on an edge.

Another option places mines early and moves one if the first click hits it. That option makes only the clicked cell safe, and it can still show a number. I prefer late placement because the first move always opens an area.

A safe first click does not remove every guess. Some boards still need luck later. A "no guess" mode would run a solver when it makes the board, and it would keep only boards that logic can finish. Those boards need a start cell that is fixed in advance.

### 3. Two players on one board

Two commands can reach two servers at the same moment. Both servers read version 7, and only one can write version 8. The other server's condition fails. It reads again, applies the command to the new state and retries, up to 3 times with a short random delay.

- **Reveal:** A retry is safe, because an open cell stays open. If a teammate already opened the cell, the result is empty.
- **Flag:** The command sets a value, so the last writer wins.
- **Chord:** This one is dangerous, because a teammate may have moved a flag. The client sends the flags that it saw in `expectedFlags`. If they differ from the current flags around that cell, the server rejects the chord and returns the new view.

Four players at 2 commands per second make 8 writes per second on one item. That is low, so version checks are enough and I do not need a lock or a dedicated server for each game.

**Live updates:** Each update carries its version. A client that has version 8 and receives version 10 knows that it missed one, so it fetches the full view. Redis pub/sub can lose the last message of a burst, and no later message would show the gap. The gateway therefore sends the current version from the database every 5 seconds.

### 4. Retries and duplicates

The client gives each move a `commandId` and the next number in its own sequence, `seq`. It waits for the answer before it sends the next move. The game item stores the last id and number of each player, and the same write saves them with the move. If the reply is lost, the client sends the same command again and gets the current view back.

The last id alone is not enough. Suppose that move A times out, its retry succeeds, and the player then sends move B. The first copy of A may still arrive after B. Its id no longer matches the stored one, so an old flag command would run again. The number stops this, because A carries a value that is already used.

The number also covers a player with two open devices. The slower device gets a 409, loads the current view and continues from the right number.

### 5. Cheating

- **Hidden data:** The server never sends mines or covered numbers, so the browser tools show nothing useful.
- **Error messages:** A rejected command uses the same message whether the cell is safe or not.
- **Random source:** Ranked boards use a cryptographic random generator, so a player cannot predict the next board from past ones.
- **Clock:** The server measures the time. A slow network costs the player some time, and I accept that because a client clock can be changed.
- **Bots:** A solver program can still read the screen and click. A job checks replays for impossible speed and very regular timing. It holds suspect results for review, and it does not ban anyone automatically.

### 6. Results and leaderboards

The change stream can deliver a finished game more than once. The worker writes the `Results` row only if it does not exist, and it updates `PlayerStats` in the same transaction. A second delivery fails the condition and changes no counter.

Each leaderboard is a Redis sorted set for one board type and one period, scored by `elapsedMs`. The worker uses `ZADD` with the `LT` option, so a score changes only when it improves. The same event can run twice without harm. Redis holds only a copy, and a job can rebuild it from `Results`.

Boards differ in difficulty, so a fast time can come from an easy board. I would also store the smallest number of clicks that solves the board, and show clicks per second beside the time.

## **Trade-offs:**

| Choice | Alternative | Why I choose it | When I would change |
|---|---|---|---|
| Server decides each move | Rules run on the client | Ranked play needs hidden mines | Offline practice runs on the device and is unranked |
| Stateless service, state in the database | Game held in one server's memory | A crash loses nothing, and any server can take the next move | A real-time game with many updates per second needs an owner process |
| One DynamoDB item per game | Relational tables for cells and moves | Each command is one atomic write by key | PostgreSQL is a good first version at lower traffic |
| Current state plus a move log | Event log only | A resume needs one read and no replay | A game with complex undo may favor events |
| Version check with retry | Lock per game | Conflicts are rare with 4 players | Many players on one area need a single writer |
| HTTP for solo play | WebSocket for everyone | It is simpler to run and to retry | Shared boards already use the live channel |

**What I would build first:** For a few thousand players I would ship one service with PostgreSQL and no Redis. The `GameRepository` interface lets me change the store later without touching the rules.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Service task dies before the write | The move did not happen | The client retries with the same id |
| Service task dies after the write | The move happened, and the reply is lost | The retry matches the stored id and gets the view |
| DynamoDB throttles | Moves become slow | Retry with backoff, limit new games first, and let active games continue |
| Redis fails | Leaderboards and live updates stop | Play continues, and shared boards poll the game every 2 seconds |
| Result worker falls behind | Results appear late | Show "result pending", and scale the worker before the stream's 24-hour retention ends |
| Bad rules release | Wrong openings or wins | Roll out to a small share first, and keep `rulesVersion` on each game |

**Expiry:** DynamoDB deletes expired items with a delay. The service therefore checks `expiresAt` itself and treats an old game as `EXPIRED`.

**Metrics:**

- I would track command latency at p50 and p99, and page when p99 stays above 100 ms.
- I would track version conflicts per command. A rise points to a client that sends duplicates or to a very busy shared board.
- I would track stream delay and the age of the oldest unprocessed result.
- I would track the win rate for each difficulty. A sudden change after a release suggests a fault in the rules or in mine placement.

**Correctness checks:** A job replays a sample of finished games through the `Board` class and compares the final state. The expected number of differences is zero.

**Tests that I would write first:**

1. The first click is always a zero, including at corners and at the largest mine count.
2. The game is won exactly when all safe cells are open, for many random boards.
3. A repeated command does not change the version, even when it arrives after a later command.
4. Two parallel reveals on one game both take effect.
5. No response for an active game contains a mine position.

## **Follow-ups:**

These are likely extensions for practice. The report did not list them.

**How do two or more players share one board?** They use the same game item. The version check orders their moves, and the live channel sends the changes. Deep dive 3 gives the details.

**How does a player resume on another device?** The server holds the whole state, so the new device calls `GET /games/{id}`. The clock is computed from `startedAt`.

**How do you stop a player from reading the mines?** The mines stay on the server until the game ends. Moving the rules to the client would break this, so offline play is never ranked.

**How do you give every player the same daily board?** Late placement would give each player a different board. A daily job therefore stores the mines and a start cell that is a zero, and the game opens that cell for everyone. The service builds this board with `FixedPlacer`. The server accepts one ranked attempt per player.

**How do you add a hexagonal board or a new cell type?** The rules use only `_around(cell)` to learn about shape. I would move it into a `Topology` interface and pass in a hexagonal version. A new difficulty is only a new row of configuration.

**How do you add undo or replay?** Replay applies the move log in order to the stored mines. Undo is allowed only in practice mode, because the player has already seen the opened cells. It rebuilds the board without the last move.

**What changes for a board with millions of cells?** One item no longer fits. I would split the board into chunks, such as 64 by 64 cells, and give each chunk one owner that handles its commands in order. An opening that reaches an edge sends messages to the next chunk. Players subscribe only to the chunks on their screen. A single mine should then end a player's turn or cost points, because it cannot end the game for everyone.

## **What a strong answer shows at each level:**

The report does not state a level. These bars are my reading of common expectations.

- **SDE I:** The candidate states the rules, writes clean classes and gets the flood opening and the win check right. The candidate raises edge cases, such as a flagged cell and a click outside the board.
- **SDE II:** The candidate also separates rules from storage and designs the API and the table. The candidate explains the version check, safe retries and why mines stay on the server, with simple load arithmetic.
- **Senior (L6):** The candidate sets the scope early and offers a smaller first version. The candidate finds the less obvious problems, such as the chord race, the daily board and the lost last message. The candidate also says how to detect a bad release.

**Common mistakes:**

1. The candidate starts with microservices and never writes the game rules.
2. The API sends the full board with hidden mines to the browser.
3. The flood opening uses recursion or marks cells too late.
4. The flag command is a toggle, so a retry reverses it.
5. The candidate treats correct flags as the win condition.
