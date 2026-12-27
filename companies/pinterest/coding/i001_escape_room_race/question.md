# i001: Escape room race with room headcounts and a leaderboard

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE and MLE, with one new grad interface | **Level:** untagged, SDE2 in one report | **Round:** phone screen and onsite coding, 60 minutes on the question page | **Reported:** Aug and Sep 2026 | **Mentions:** 5

**Source:** a reported Pinterest interview (Sep 2026). The full question page was available. A second report from the same month named the problem and its follow-up but did not restate the problem.

## Problem

An escape room game has `n_rooms` rooms in a row, numbered from 0, and `n_players` players, numbered from 0. Every player starts in room 0. Players only move forward, and they move one room at a time.

Write a class that tracks the race:

- `Game(n_rooms, n_players)` sets up the race with every player in room 0.
- `proceedToNextRoom(playerId)` moves that player from the current room to the next one. It returns nothing.
- `getPeople(roomId)` returns how many players are in that room at this moment.
- `getTop(k)` returns the ids of the `k` best ranked players, best first.

Two rules set the ranking:

1. A player in a higher numbered room ranks above every player in a lower numbered room.
2. Inside one room, the player who entered that room earlier ranks higher.

## Examples

Example 1 comes from the source.

```
Game(5, 3)
proceedToNextRoom(0)   player 0 goes from room 0 to room 1
proceedToNextRoom(1)   player 1 goes from room 0 to room 1
proceedToNextRoom(2)   player 2 goes from room 0 to room 1
proceedToNextRoom(0)   player 0 goes from room 1 to room 2
getTop(2)      -> [0, 1]
getPeople(1)   -> 2
getPeople(2)   -> 1
```

Player 0 leads from room 2. Players 1 and 2 share room 1, and player 1 got there first.

Example 2 comes from the source and uses the new grad interface from Variant 1. The source shows only the player list in the setup call.

```
init(players=["A", "B"])
advance("A")
advance("B")
get_room("A")    -> 1
get_room("B")    -> 1
leaderboard(2)   -> ["A", "B"]
```

Example 3 is mine. It shows a list that crosses a room boundary. It also shows that player 2 stays behind player 3 after catching up in room 2.

```
Game(4, 4)
proceedToNextRoom(2)
proceedToNextRoom(3)
proceedToNextRoom(0)
proceedToNextRoom(3)
proceedToNextRoom(2)
getTop(3)      -> [3, 2, 0]
getTop(10)     -> [3, 2, 0, 1]
getPeople(0)   -> 1
getPeople(3)   -> 0
```

## Constraints

- The source asks for amortized $O(1)$ time in `proceedToNextRoom` and $O(1)$ time in `getPeople`.
- The source asks for $O(N + k)$ or $O(k)$ time in `getTop(k)`, and the interviewer picks which one. The meaning of $N$ changes between variants.
- The new grad variant states limits of up to $10^5$ players, $10^4$ rooms and $10^6$ calls to `advance`. The base version states no limits.

## Variants

1. **New grad interface:** The methods are `advance(player_id)`, `get_room(player_id)` and `leaderboard(k)`. Players have names, and positions run from 0 to R in a finite game. The calls `advance` and `get_room` must take $O(1)$ time. The call `leaderboard(k)` must take $O(N + k)$ time, where $N$ is the number of players. In `solution.py` this is the class `RaceTracker`.
2. **Onsite leaderboard bound:** The call must still take $O(N + k)$ time, but now $N$ counts only the rooms that have someone in them. A game with very many empty rooms must not slow the call down.
3. **Shorter phone version:** Only `proceedToNextRoom` and `getPeople` are needed. In `solution.py` this is the class `RoomCounter`.

## Follow-ups

1. The base version works. Improve its complexity, then write unit tests for the corner cases. The question page says that the leaderboard often comes as this second step, after a clean first half.
2. The helper that moves a player (called `incrementRoom()` in one report) must itself take $O(1)$ time. If your version misses this, say which code or data structures must change and what the trade-offs are.
3. The number of players becomes very large and `getTop` is called very often. What changes? The author of one report suggested this extension, and the report does not say that the interviewer asked it.

## Assumptions

- **Room numbers:** `Game(n_rooms, n_players)` has rooms 0 to `n_rooms - 1`. `RaceTracker(players, last_room)` has rooms 0 to `last_room` inclusive, because the source gives positions 0 to R.
- **Last room:** The source gives no rule for a move out of the last room. Here the call changes nothing, and the player keeps the arrival place they already had.
- **Setup of the new grad version:** The source example does not pass R. Here `last_room` is a required argument.
- **Order at the start:** The source does not rank players who have not moved. Here players begin in room 0 in id order, or in the order of the given list, so the smaller id ranks higher.
- **Ties:** Calls arrive one at a time, so two players never enter a room at the same moment.
- **Size of k:** `getTop(0)` returns an empty list. A `k` above the number of players returns every player.
- **Bad input:** An unknown player, a room outside the game, a negative `k`, a repeated or unhashable player name, a value that is not an integer, or a game with no rooms raises `ValueError`. A game with no players is allowed.
- **Method names:** The names of the source are kept, so `Game` uses camel case and `RaceTracker` uses snake case.
- **Unconfirmed tie rule:** The second report did not state its tie rule. This entry uses the earlier-arrival rule from the full question page.
