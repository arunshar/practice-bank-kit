# m094: Game leaderboard that shows the closest scores

**Metadata:** kind system-design | topic ML system design | roles SWE | level not stated | round onsite system design in the AI-enabled loop | reported Sep 2026 | mentions 1 | difficulty medium (bank estimate)

**Source:** a reported Meta interview (Sep 2026).

## Problem

Design the score leaderboard for a video game platform with a very large player base. The platform stores four kinds of things: players, games, friendships and high scores. A player has at most one high score in each game, and it is the best score that the player ever reached there.

The main feature runs right after a game ends. The player's score is submitted, and the screen must quickly show the players whose high scores are nearest to this player's own high score. The candidate should see this as a range search over a large ordered dataset.

Your design should cover these points:

- Define the APIs, the data model and the path that a new score follows.
- Explain how the system keeps exactly one high score for each player and game.
- Explain how it finds the players just above and just below a given score.
- Support two scopes, which are all players of the game and only the player's friends.
- Explain sharding, indexes, caches and the treatment of a very popular game.
- Explain consistency, repeated submissions, leaderboard delay and recovery from failures.

State your own capacity numbers and latency targets.

## Examples

The source gives two API sketches and no worked data.

- `POST /games/{gameId}/scores` with the body `{playerId, score, submissionId}`
- `GET /games/{gameId}/leaderboard/closest?playerId={playerId}&score={score}&window=10&scope=global|friends`

The small case below was made for this bank, and it only fixes the expected behavior. The game has these high scores.

| Player | A | B | C | D | E | F | G |
|---|---|---|---|---|---|---|---|
| High score | 980 | 1000 | 1010 | 1010 | 1040 | 950 | none |

Player M is friends with A, E, F and G.

| Step | Event | Expected result |
|---|---|---|
| 1 | M finishes with 1005, which is M's first score. | M's high score becomes 1005. |
| 2 | M asks for the global window of 4. | The players are B, C and D at distance 5, and A at distance 25. |
| 3 | M asks for the friends window of 2. | The players are A at distance 25 and E at distance 35. G has no score and is skipped. |
| 4 | M finishes again with 990. | M's high score stays 1005, and the windows stay centered on 1005. |
| 5 | The client sends the submission from step 1 again. | Nothing changes, and M still appears once in the game's data. |

## Constraints

| Item | Reported value |
|---|---|
| Players | hundreds of millions |
| Games | many |
| Score submissions | highly concurrent |
| High scores | at most one for each (player, game) pair |
| Closest-score view | must appear quickly after a game ends |

The source gives no exact request rate, latency target or freshness target.

## Variants

The source shows no variants. A shorter listing of the same question gives only the title and the ideas of ranking and nearby scores.

## Follow-ups

The source shows no separate follow-ups. Items 1 to 5 below restate topics that its prompt asks you to cover. Items 6 to 10 were added for this bank as practice.

1. How do you handle one game that suddenly becomes very popular?
2. What happens when the client sends the same submission twice, or when submissions arrive out of order?
3. What does the player see while the global leaderboard is behind?
4. How do you rebuild the leaderboard after its index is lost?
5. How does the friends scope work for a player with thousands of friends?
6. What happens when thousands of players share the same score?
7. How would you also show the player's exact global rank?
8. How would you add weekly or seasonal leaderboards?
9. How do you remove a score that came from cheating?
10. How would you run the system in several regions?

## Assumptions

The prompt leaves the points below open. Each choice is ours unless it is marked as reported.

1. **Center of the window:** The window is centered on the stored high score, which can be higher than the score just played. This choice is reported.
2. **Window size:** `window=10` means 10 players in total, chosen by smallest score distance. It does not mean 10 on each side.
3. **Ties:** At equal distance, a higher score comes first. Among players with the same score, those nearest to the search position in the index come first. If two players are equally near on opposite sides, the one with the larger index key comes first.
4. **Requester:** The requester is left out of the neighbor list and is shown separately.
5. **Score type:** Scores are 64-bit integers, and higher is better. A game where lower is better stores the negated value.
6. **Players and traffic:** There are 300 million players and 100 million daily active players. Each active player finishes 5 games per day, and peak traffic is 5 times the average.
7. **New bests:** About 10% of submissions beat the old high score.
8. **Games per player:** Each player has a high score in 10 games on average.
9. **Friends:** A player has 200 friends on average and at most 5,000. Friendship goes both ways.
10. **Latency:** Submission takes at most 150 ms at p99. The closest-score read takes at most 100 ms at p99 for global scope and 150 ms for friends scope. These are server times.
11. **Freshness:** The player's own high score is correct at once. Other players' new scores reach the leaderboard within 5 seconds at p99.
12. **Time range:** The leaderboard covers all time. Seasons are a follow-up.
13. **Trust:** Game servers sign the results. Full cheat detection is out of scope, but removing a bad score is supported.
14. **Out of scope:** Matchmaking, chat, payments and the gameplay itself are left out.
