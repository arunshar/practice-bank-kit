# s107: Online tic-tac-toe with REST APIs only

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged | **Round:** onsite system design, 60 minutes | **Difficulty:** untagged | **Reported frequency:** single report | **Reported month:** Oct 2026 | **Mentions:** 1

**Source:** a reported Microsoft interview (Oct 2026). The answer was written from scratch.

## Problem

Design the backend for a tic-tac-toe game that two people play against each other over the internet.

The design must cover four things.

1. Two players share one game and take turns. Each player sees the moves of the other.
2. A player who has no opponent asks for one, and the system finds a match online.
3. The system keeps working as the number of players grows.
4. The system can later expand from one region to several regions.

The interviewer set one hard rule. Clients and servers may talk only through REST APIs. The server therefore cannot push a move to a client over a WebSocket or over server-sent events (SSE).

## Examples

The report gives no example. The trace below was constructed for this bank. Cells are numbered 0 to 8, from left to right and top to bottom. X moves first.

| Move number | Player | Cell | Result |
|---|---|---|---|
| 1 | X | 4 | accepted, O to move |
| 2 | O | 0 | accepted, X to move |
| 3 | X | 2 | accepted, O to move |
| 3 (sent again) | X | 2 | the same success, and the board does not change |
| 4 | O | 4 | rejected, the cell is taken |
| 4 | O | 6 | accepted, X to move |

**Finished games (constructed):**

- Moves `0, 3, 1, 4, 2` end with a win for X on the top row.
- Moves `4, 0, 2, 6, 3, 5, 1, 7, 8` fill the board and end in a draw.

## Constraints

- Only REST APIs are allowed between client and server. This rule comes from the interviewer and is not negotiable.
- A game has exactly two players on a 3 by 3 board.
- Matchmaking happens online.
- The report gives no traffic, latency or availability numbers. Ask for them, or state your own.

## Variants

The report shows no variants. These two are practice variants written for this bank.

- **Without the REST rule:** The interviewer removes the rule and asks which transport you would choose and why.
- **Private game:** A player invites a friend with a code and skips matchmaking.

## Follow-ups

The first three were reported. The others are practice questions written for this bank.

1. How does the second player see the first player's move?
2. How does the system scale?
3. How do you expand to several regions?
4. Why is polling a poor choice when the REST rule is absent?
5. What happens when a client sends the same move twice, or when two moves arrive together?
6. What happens when a player leaves in the middle of a game?
7. How do you stop two matchmakers from giving one player two opponents?
8. What stays local to a region, and what is global?
9. What happens when a region has too few waiting players?
10. How would the design change for chess or for a larger board?

## Assumptions

- **Traffic:** There are 10 million daily players, and each plays 5 games a day. This is a practice figure.
- **Peak:** Peak load is 5 times the daily average.
- **Game length:** A game lasts about 60 seconds and has about 8 moves.
- **Freshness:** A move should appear on the other screen in about one second.
- **Polling style:** The default is short polling. Long polling is still plain HTTP, but I would ask the interviewer before I use it.
- **Matching rule:** The first version matches the longest-waiting players in a similar skill band.
- **Turn limit:** A player has 30 seconds per move and loses the game when the time runs out.
- **Active games:** A player has at most one active match ticket.
- **Region loss:** A game in progress may be lost when its whole region fails. It then counts for nobody.
- **Identity:** Sign-in already exists, and every request carries a signed token.
- **Not in scope:** Chat, spectators, tournaments, payments and computer opponents are left out.
