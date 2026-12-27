# o045: Online chess platform

**Metadata:** kind system-design | topic ML system design | roles SWE, Infra Eng | level not stated | round phone screen and onsite system design | reported Sep 2026 | mentions 20 | frequency very high

**Source:** a reported OpenAI interview (Sep 2026). A trend report from the same source counts six reports of this question from Aug to Oct 2026.

## Problem

Design a website where two people play standard chess against each other in real time. Players should find an opponent of similar strength within seconds. The server must own the chess clock, so that nobody gains time by changing their own app.

The product has these features:

- A player joins a queue after choosing a time control and either rated or casual play.
- The system pairs two waiting players and starts their game.
- Each move shows up on the opponent's screen at once.
- Each player has a base amount of time, and some time controls add an increment after every move. A player whose time runs out loses.
- A player can resign, offer a draw, or come back after a dropped connection.

Tournaments and bots are out of scope unless the interviewer adds them.

Your design should cover the requirements, the load, the API, the data model, the architecture, matchmaking, the clock, reconnection and recovery. State how each part meets the targets below.

## Examples

The source gives the payload shapes below. The values are samples, so the board string does not match the move number.

**Time controls:** `"5+0"` and `"10+5"` mean base minutes plus increment seconds. The source also uses an increment of 2 seconds as an example.

**Move request:**

```json
{"move_number": 17, "uci": "e2e4", "client_sent_at_ms": 1730000000000, "idempotency_key": "4f8d7a3f"}
```

**Move response:**

```json
{"accepted": true, "game_id": "game-123", "move_number": 17,
 "fen_after": "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1",
 "turn": "black", "remaining_white_ms": 178450, "remaining_black_ms": 180000,
 "game_status": "active"}
```

**Events pushed to the client:**

```json
{"type": "game.matched", "game_id": "game-123", "color": "white", "opponent": {"id": "u2", "rating": 1830}}
{"type": "game.move", "game_id": "game-123", "move_number": 17, "uci": "e2e4", "fen_after": "...", "turn": "black"}
{"type": "game.clock_sync", "game_id": "game-123", "white_remaining_ms": 178450, "black_remaining_ms": 180000, "server_now_ms": 1730000001234}
{"type": "game.ended", "game_id": "game-123", "result": "white_won", "reason": "timeout"}
```

**Clock trace:** This small case was made for this bank, and it only fixes the expected behavior. The increment is 2,000 ms. White has 60,000 ms, Black has 45,000 ms, and White's turn starts at server time 1,000,000.

| Server time | Event | Expected result |
|---|---|---|
| 1,004,000 | White's move arrives. | White has 60,000 - 4,000 + 2,000 = 58,000 ms. Black's turn starts. |
| 1,004,300 | The same request arrives again. | The server returns the first answer, and nothing changes. |
| 1,010,000 | Black loses the connection. | Black's clock keeps running. |
| 1,020,000 | Black reconnects. | The snapshot shows 45,000 - 16,000 = 29,000 ms for Black. |
| 1,030,000 | Black's move arrives. | Black has 45,000 - 26,000 + 2,000 = 21,000 ms. White's turn starts. |
| 1,088,000 | White has not moved. | White's 58,000 ms are used up, so White loses on time. |

## Constraints

| Item | Reported value |
|---|---|
| Time to find a match (P95) | under 5 s |
| Move delivery to the opponent (P95) | under 150 ms |
| Clock accuracy | under 100 ms |
| Availability | 99.95% |
| Durability | no move is lost |
| Daily players | 2 million (an assumption in the source) |
| Players online at peak | 8% of daily players, which is 160,000 |
| Games at peak | 80,000 at the same time |
| Move rate | one move every 8 s in each game |
| Players waiting in the queue | 16,000 if 10% of the online players wait |

- The server is the only authority on time. The timer on the screen is a display.
- The design must not write to the database every second to run the clock.

## Variants

The source reports no variants.

## Follow-ups

Candidates report that the interviewer moves quickly through a fixed checklist and leaves little room for open discussion. Prepare one clear sentence for each item, and then add detail when asked.

1. How do you match two players?
2. How do you make matching faster?
3. What happens when a player disconnects and reconnects?
4. What is the database schema?
5. How do you split the matching service from the request handler, so that they are two services? How does the matcher consume a queue in which a player's rating bucket widens as the player waits? A vague answer such as "just lock it" was reported as a mark against the candidate.
6. How do you resume a game after a server crash?

## Assumptions

1. **Load figures:** The source labels its figures as assumptions, so this entry uses them and checks that they agree with each other.
2. **Move number:** The field counts single moves by one side, starting at 1. Number 17 is therefore White's move, which agrees with the sample.
3. **Move delivery:** The 150 ms target runs from the mover's send to the opponent's receipt, for two players in the same region.
4. **Clock accuracy:** The 100 ms target covers the error of the server's own clock decision. It does not promise to remove a player's network delay.
5. **Clock start:** Each side's first move is free of the clock. A side that does not make its first move within 30 s causes an abort with no rating change.
6. **Disconnect:** The clock keeps running. The opponent may claim a win after the player has been gone for 60 s, or the clock ends the game earlier.
7. **Server outage:** If our own server fails, the player to move gets that lost time back.
8. **Timeout rule:** A timeout is a draw when the opponent has no possible way to give checkmate.
9. **Automatic draws:** Stalemate, insufficient material, threefold repetition and the fifty-move rule end the game at once. Over-the-board rules require a claim for the last two, and many products simplify this.
10. **Active games:** A player has at most one waiting ticket or live game at a time.
11. **Time controls:** Only live time controls are in scope. Daily chess would need a separate path.
12. **Out of scope:** Spectators, chat, puzzles, tournaments and bots are out of scope. Cheating with a chess engine is discussed only as a follow-up.
