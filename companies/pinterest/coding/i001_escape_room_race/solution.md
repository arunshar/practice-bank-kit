# i001: Solution

**Clarifying questions:**

- What happens when a player in the last room moves again? I assume that nothing changes.
- How do players rank before anyone moves? I assume id order.
- Does the arrival order refer to the current room only? Yes, because rule 2 talks about the shared room.
- Which bound do you want for `getTop`, and what does $N$ count? It may be players, all rooms or occupied rooms.
- Can `k` exceed the number of players? I return everyone in that case.

**Brute force:** Store each player's room and an arrival stamp. A move takes $O(1)$ time. `getPeople` scans all $m$ players in $O(m)$ time. `getTop` sorts all players by (room descending, stamp ascending) in $O(m \log m)$ time. A counter per room fixes `getPeople` at once, so the leaderboard is the real work.

**Optimal approach:** Keep each room as a doubly linked list of players in arrival order, and keep a node for each player.

1. A move unlinks the player's node from the old room and appends it to the tail of the next room. Arrivals only join at the tail, so each list stays sorted by arrival and no stamp is needed.
2. Each room also stores its headcount, which answers `getPeople`.
3. The occupied rooms form a second doubly linked list, ordered by room number. `getTop` starts at the leading room, walks its players from head to tail, and then follows the link to the next occupied room.

The key insight is that the occupied-room list can be updated in $O(1)$ time without a sorted set. A player leaves room $r$ for room $r + 1$, and no room number lies between them. If room $r + 1$ was empty, it belongs directly above room $r$ in the list. The code links the new room before it removes the player, because room $r$ is still in the list at that moment. If room $r$ is now empty, the code unlinks it.

**Why it is optimal:** `getTop(k)` must write $\min(k, m)$ ids, so it needs $\Omega(\min(k, m))$ time. The walk visits only occupied rooms, and every visited room gives at least one id. It therefore visits at most $\min(k, m)$ rooms and takes $O(\min(k, m))$ time, plus a constant. This meets the strict $O(k)$ request, and it also meets every $O(N + k)$ version. The other two calls take constant time, which cannot be improved by more than a constant factor.

**Complexity:** Let $n$ be the number of rooms and $m$ the number of players.

| Design | Move | getPeople | getTop(k) | Space |
|---|---|---|---|---|
| Brute force | $O(1)$ | $O(m)$ | $O(m \log m)$ | $O(m)$ |
| `Game`: list per room, occupied-room list | $O(1)$ worst case | $O(1)$ | $O(\min(k, m))$ | $O(n + m)$ |
| `GameSecondDesign`: one ranking list | $O(1)$ worst case | $O(1)$ | $O(\min(k, m))$ | $O(n + m)$ |
| `GameThirdDesign`: stamps, heap at query time | $O(1)$ worst case | $O(1)$ | $O(m \log k)$ for $2 \le k \le m$ | $O(n + m)$ |

Setup takes $O(n + m)$ time in the last three designs.

**Variants:**

- **New grad interface:** `RaceTracker` maps each name to an id, stores each player's room, and uses `Game` for the ranking. Positions 0 to R give $R + 1$ rooms, so the off-by-one is worth saying aloud. The leaderboard takes $O(\min(k, m))$ time, which is inside the requested $O(N + k)$.
- **Onsite leaderboard bound:** `Game` already meets it through the occupied-room list. Without that list, the walk checks every room number and costs $O(n + k)$. That simpler version is fine to write first.
- **Shorter phone version:** `RoomCounter` needs one array of headcounts and one array of player rooms. Do not build linked lists when nobody asks for a leaderboard.
- **One ranking list:** `GameSecondDesign` keeps the whole ranking in a single linked list. Each room is one unbroken block, and the end of room $r + 1$ touches the start of room $r$. A move puts the player directly before the first player of room $r$. If the player is already first in room $r$, no link changes and only the border moves. This needs less code, and `getTop` reads the first $k$ nodes.

**Follow-ups:**

1. **Improve it, then test it:** I first replace the headcount scan with counters, then replace the sort with the room lists, and last add the occupied-room list. The tests cover these cases:
   - arrival order inside a room, including a later arrival with a smaller id
   - every cut `k` across a room border, `k = 0`, and `k` above the field
   - repeated `getTop` calls and a room that empties and fills again
   - a move in the last room, a game with one room, and bad ids
   - random games checked against the brute force
2. **Make the increment O(1):** One reported first version pushed a (player, room, stamp) entry into a priority queue on every move, and skipped outdated entries in `getTop`. A push takes $O(\log q)$ time in the worst case for a queue of size $q$, and the queue grows with outdated entries. There are two fixes:
   - Drop the queue. A move only updates the player's room, stamp and the counters. `getTop` then ranks all players with a heap in $O(m \log k)$ time. This is `GameThirdDesign`. The code is short, and it suits games with many moves and few leaderboard calls.
   - Use linked lists, as in `Game`. The move and the query are both fast. The cost is more pointer code and more memory per player.
3. **Many players and frequent `getTop`:** The linked list answer does not depend on $m$, so it already holds on one machine. If the same `k` is asked again and again, I cache the last answer and drop it when a move changes the first $k$ places. With many threads, one lock around each operation is the safe start. If the players do not fit on one machine, I split them by player id, ask each shard for its own top $k$ with (room, arrival stamp), and merge the answers. That needs stamps that can be compared across shards, for example from one sequence service, and the service then becomes a shared bottleneck.

**Pitfalls:**

- List state stored as a class variable is shared by every room. The question page names this as a common bug. Create the state inside `__init__`.
- Linking room $r + 1$ after unlinking an emptied room $r$ can lose the place in the occupied list, because room $r$ is no longer part of it. Link first, then unlink.
- A move in the last room must not unlink and append again, because the player would lose the arrival place.
- A negative player id or room id reads from the end of a Python list without an error. Check the range.
- Iterating over a Java `PriorityQueue` does not give sorted order. Only repeated `poll` calls do, and the valid entries must then be pushed back.
- `LinkedHashSet` or `OrderedDict` would work for each room, but the question page says that interviewers want to see the pointer work.

**Time plan:** The question page suggests about 25 minutes for the base class and 15 minutes for the leaderboard. Before coding, draw the rooms, the player lists and the player-to-node map, and walk through example 1.

**How to say it in the interview:**

1. "I will confirm two rules first: what a move in the last room does, and how players rank at the start."
2. "A counter per room gives the headcount. The leaderboard needs arrival order inside a room, and a player can leave from the middle, so I want a doubly linked list per room and a node per player."
3. "A move unlinks the node and appends it to the next room's tail. Both steps are constant time, and the list stays in arrival order by itself."
4. "For the top k, I walk rooms from high to low. To skip empty rooms, I link the occupied rooms. A player only moves to the adjacent room, so I know where a new room belongs in that list."
5. "Every room I visit gives at least one player, so the walk is $O(k)$."
6. "Now I will trace the example, then test the last room, a cut across a room border, and an emptied room."
