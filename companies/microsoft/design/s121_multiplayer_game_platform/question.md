# s121: Multi-region real-time multiplayer game platform

**Kind:** system-design | **Topic:** ML system design | **Roles:** Management (MAI Copilot) | **Level:** untagged | **Round:** round 2, system design | **Difficulty:** untagged | **Reported frequency:** trend count 1 | **Reported month:** Jul 2026 (interview held Jan to Mar 2026) | **Mentions:** 1

**Source:** a reported Microsoft interview (Jul 2026). The answer was written from scratch. The closest entry is s107, which allows only REST calls and a turn-based game.

## Problem

Design the online service behind a simple real-time game with several players.

A player opens a matchmaking queue or joins one. When the system finds enough suitable players, it places them together in a game room. Inside the room, players send their inputs and see each other's events with very little delay.

The service runs in several regions of the world. The interviewer cares about four qualities.

1. **Low latency:** An action should reach the other players in the room as fast as possible.
2. **High availability:** The loss of one instance, one zone or one region should disturb current and new players as little as possible.
3. **Eventual consistency:** Stored data may lag between regions. You must name the data that cannot lag, and the data that needs one deciding owner inside a room.
4. **Concurrency:** Many queue changes, matches, joins, actions, disconnects and reconnects happen at once.

The candidate's own summary named four focus areas: the real-time protocol, the matchmaking queue, the database plan across regions, and concurrency.

## Examples

The report gives no example. The two traces below were constructed for this bank.

**One ticket, with a cancel that arrives late:**

| Step | Event | Ticket state | Reply |
|---|---|---|---|
| 1 | Player A joins the queue | QUEUED | ticket `t1` |
| 2 | The matcher claims A with nine others | RESERVED | none yet |
| 3 | A sends cancel | RESERVED | too late for a plain cancel, so the leave flow starts |
| 4 | The match goes on without A | CANCELLED | the matcher looks for a replacement |

**One room, with a repeated action and a crash:**

| Arrival | Epoch | Player | Client number | Result |
|---|---|---|---|---|
| 1 | 7 | A | 41 | accepted as server event 900 |
| 2 | 7 | B | 18 | accepted as server event 901 |
| 3 | 7 | A | 41 | ignored, because number 41 was already used |
| 4 | none | none | none | the server crashes, and a new server takes the room with epoch 8 |
| 5 | 7 | B | 19 | rejected, because epoch 7 is old, so B reconnects and gets a full snapshot |

## Constraints

- The service runs in more than one region.
- Stored data may be eventually consistent across regions, except where you say otherwise.
- The report gives no traffic, room size or latency numbers. You may state your own assumptions about the game type, the capacity and the latency targets.

## Variants

- **Online chess:** A trend guide lists a chess game in the style of a public chess site, with the keywords multiplayer, real-time and matchmaking. It shows the same month and count, so the bank merges the two. No source confirms that they are the same question. A turn-based game changes the transport and the recovery plan, and the answer covers both.
- **REST only:** See s107 for the case where the server may not push.

## Follow-ups

The report's question card lists all of these.

1. Which protocols connect clients to servers, and services to each other? What are the trade-offs?
2. How does the matchmaking queue handle joining, matching, cancelling, timeouts and growth?
3. Who owns the state of a room? How do you handle actions at the same moment, ordering, duplicates and reconnects?
4. How do you deploy to several regions, route traffic, place rooms and fail over?
5. Which data can replicate asynchronously? Which data needs strong consistency or a single writer?
6. How do you monitor latency, matchmaking success, room health and regional failures?
7. How do you handle hotspots and a shortage of capacity?

## Assumptions

- **Game type:** This is a fast action game with 10 players per room, in two teams of five. The source gives no type, so I choose the harder case for latency.
- **Match length:** A match lasts 15 minutes.
- **Load:** There are 500,000 players in rooms at the global peak. This is a practice figure.
- **Regions:** There are four regions, each with three zones. The largest region carries 40% of the load.
- **Update rate:** The server advances the game 30 times per second.
- **Latency target:** The p99 time from an action to its arrival at the other players is under 150 ms within a region.
- **Queue target:** The p95 wait is under 60 seconds, and the median is near 30 seconds.
- **Recovery target:** A room returns within 10 seconds after a server fails, and it may go back by up to 2 seconds of play.
- **Region loss:** Casual rooms move to another region. Ranked matches end without a rating change.
- **Identity:** Sign-in already exists and issues a signed token.
- **Merge:** The chess title is treated as the same report, because the month, the count and the focus match.
- **Not in scope:** Voice chat, spectators, tournaments, and the graphics and physics of the game are left out.
