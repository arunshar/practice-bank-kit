# o048: Real-time multiplayer typing race

**Metadata:** kind system-design | topic ML system design | roles SWE | level untagged, with one staff-target report | round phone screen and onsite system design | last reported Nov 2026 | mentions 6 (5 in the Aug to Oct 2026 trend report) | difficulty medium | frequency medium

**Source:** a reported OpenAI interview (Nov 2026). One onsite report from Oct 2026 adds detail.

## Problem

Design an online platform where small groups of people race each other by typing. The game supplies a passage, every player in the race types that same passage, and the first player to complete it wins.

The product has these rules:

- A user chooses a language, and the system then matches the user into a race of 2 to 8 players.
- Everyone in one race receives an identical passage.
- Each player sees how far the other players have progressed, and sees their typing mistakes, while the race is running.
- A wrong character locks that player's input for 1 second. The player can type again after the lock ends.
- Spectators can watch a race.

Your design should cover these points:

- Explain where the 1 second freeze is enforced, and how the client learns that it is frozen.
- Explain how matchmaking fills rooms of 2 to 8 players.
- Explain how the time penalty for errors is computed.
- Define how the finish time is measured, because players have different network delays.
- Walk through every read path and write path, and then adapt them for scale and for infrastructure failures.

State your own capacity numbers and latency targets.

## Examples

The source gives no worked examples. The small cases below were made for this bank, and they only fix the expected behavior. Times are in milliseconds after the start signal.

**Case 1, the freeze:** The passage is `cat`.

| Time | Key | Expected result |
|---|---|---|
| 200 | `c` | The key is accepted, and progress is 1 of 3. |
| 400 | `x` | The key is wrong. Progress stays at 1, the error count becomes 1, and input is frozen until 1,400. |
| 900 | `a` | The key is ignored. Progress, the error count and the freeze end do not change. |
| 1,400 | `a` | The freeze is over. The key is accepted, and progress is 2 of 3. |
| 1,600 | `t` | The key is accepted, and the player finishes at 1,600. |

The finish time of 1,600 already contains the 1,000 ms penalty, so nothing is added to it.

**Case 2, unequal delay:**

| Player | Time of last key | One-way delay | Arrival at the server |
|---|---|---|---|
| A | 60,050 | 10 | 60,060 |
| B | 60,000 | 120 | 60,120 |

Arrival order makes A the winner, although B finished 50 ms earlier. The design must say which result it gives and why.

## Constraints

- A race has 2 to 8 players, and the freeze lasts 1 second.
- The source gives no traffic numbers. The candidate chooses them and says that they are assumptions.
- One suggested practice target is progress delivery under 200 ms within a region.
- Clients are not trusted. A client may send false progress, and messages may arrive twice or out of order.
- One listed preparation point is a match state machine with waiting, countdown, racing, frozen and finished, plus the messages for each transition.

## Variants

1. **Two-player typing game:** An onsite report from Oct 2026 names only a real-time typing game and calls it a variation of the chess design (o045). The page then assumes a practice version, and it says that these rules are not confirmed. In that version, two matched players join a room, receive the same text and start after a shared countdown. Both see live progress, and the server checks the input and decides the result.
2. **Points to cover in that version:** Design matchmaking, the room lifecycle, real-time messages, authoritative state, reconnection and result storage. Handle repeated and shuffled messages, false progress, fair timing, scaling out and the loss of a room server.

## Follow-ups

1. Rank the players by score.
2. Reduce the effect of network delay across players so that the race stays fair.
3. Recover a race that is in progress after the stateful server that holds it fails. The source had an answer panel here, but its text was not available.
4. How is each player's input validated? A reader asked whether this was the deep dive, and no answer was shown.
5. How does matchmaking work? In one onsite it came up only at the end, and the candidate said that it was much the same as in the chess design.
6. What carries over from an online chess design, and what changes?

## Assumptions

1. **Language:** It means a natural language such as English or Spanish. Programming languages would only add new passage pools.
2. **Passage:** A passage has about 300 characters. It comes from a reviewed pool that is prepared before the race.
3. **Wrong character:** It is not inserted, so the cursor stays in place and backspace is not needed.
4. **Keys during a freeze:** They are ignored. They do not count as errors, and they do not extend the freeze.
5. **Finish:** A player finishes when the last character is accepted. Because the freeze takes real time, the finish time already includes the penalty.
6. **Finish time:** The server decides it. It uses the client's timestamp only within a small limit that the server measures, with a hard cap of 150 ms.
7. **Room start:** A race starts at 8 players, or after a short wait with at least 2. Nobody joins after the countdown starts.
8. **Race end:** The race ends when everyone finishes, or 60 seconds after the first finish. The hard limit is 5 minutes. Unfinished players are ranked by progress.
9. **Disconnection:** The race clock keeps running. A player who is away for 15 seconds forfeits.
10. **Spectators:** They can watch public races with a delay of about 2 seconds, and they never affect a race.
11. **Score:** Inside a race, the rank follows the official finish time. Across races, the score is a rating for each language.
12. **Scale:** The plan assumes 100,000 concurrent racers at peak.
13. **Out of scope:** Private rooms, tournaments, chat and payments are left out of the first version.
