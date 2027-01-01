# g064: Shortest graph route that avoids broken nodes

**Metadata:** kind coding, topic shortest paths and grid search, roles SWE, level L4 for the minimum-node version and not stated for the four-part version, round onsite coding (45 minutes), reported Nov 2026 (four-part version) and Sep 2026 (minimum-node version, from an interview between Jul and Sep 2026), mentions 2, frequency label low, difficulty medium.

**Source:** two reported Google interviews (Nov 2026 and Sep 2026).

## Problem

Servers pass messages over a network. Every link works in both directions and every link costs the same. You get the network as adjacency lists, so `connections[x]` lists the servers linked directly to server `x`. The distance between two servers is the number of links (hops) on a shortest route between them.

The interviewer asks four parts in order, and each part extends the one before it.

1. **Shortest distance:** Return the distance from `start` to `end`, or `-1` if a message cannot get there.
2. **Broken servers:** You also get a set of broken servers. Return `True` when some route from `start` to `end` touches no broken server, and `False` otherwise.
3. **All distances:** Return a dictionary that maps every healthy server that `start` can reach to its distance from `start`. The entry for `start` is `0`. Leave out the broken servers and the servers that cannot be reached. Return an empty dictionary when `start` is broken or is not in the network.
4. **Failure radius:** Now a failure is wider. When a server fails, all servers at distance `radius` or less from it go down too. Return the dictionary of part 3 for the servers that are still up.

**Rules for the radius:**

- The distances for the radius come from the full network, as it was before any server went down.
- A server that the radius takes down is not a new failure source, so the damage does not spread further from it.
- With a radius of `0`, nothing goes down except the server that failed.
- When the failed server is not in the network, nothing goes down.
- When `start` is inside the affected area, the result is an empty dictionary.

## Examples

The source gives only the first example. The others are mine.

**Example 1 (source):** The servers lie on the path 1, 3, 4, 8. Servers 1 and 8 are `3` hops apart.

The other examples use this network. Server 9 has no link.

```text
connections = {
    1: [3, 2],  2: [1, 5],  3: [1, 4],  4: [3, 8],  5: [2, 6],
    6: [5, 7],  7: [6, 8],  8: [4, 7],  9: [],
}
```

**Example 2 (mine, part 1):** From 1 to 8 the answer is `3`. From 1 to 9 it is `-1`. From 1 to 1 it is `0`. From 42 to 42 it is `-1`, because server 42 does not exist.

**Example 3 (mine, part 2):** From 1 to 8 with broken `{4}` the answer is `True`, through 2, 5, 6, 7. With broken `{4, 6}` it is `False`. From 1 to 1 with broken `{1}` it is `False`.

**Example 4 (mine, part 3):** From 1 with broken `{4}` the answer is `{1: 0, 2: 1, 3: 1, 5: 2, 6: 3, 7: 4, 8: 5}`.

**Example 5 (mine, part 4):** Server 4 fails and the start is 1.

- With radius `0` the answer is the same as in example 4.
- With radius `1` servers 3, 4 and 8 go down, and the answer is `{1: 0, 2: 1, 5: 2, 6: 3, 7: 4}`.
- With radius `2` server 1 goes down too, and the answer is `{}`.

## Constraints

The source states no limits for the four-part version. I tested up to 100,000 servers. The limits of the minimum-node version appear below.

## Variants

### Minimum-node route (reported)

You get an undirected graph with `n` nodes labeled `0` to `n-1`, stored as an adjacency list, and a collection of broken nodes. Find the shortest route from the start to the destination that never steps on a broken node. Report its length as the number of nodes on the route, with the start and the destination both counted.

Return `-1` when no such route exists, and also when the start or the destination is broken. When the start and the destination are the same working node, the answer is `1`.

**Input format on the practice page:** The first line holds `n m`. The next `m` lines each hold one edge `u v`. Then comes `b`, the count of broken nodes, followed by a line with the `b` broken ids (this line is empty when `b` is 0). The last line holds `start destination`.

**Limits:** `1 <= n <= 2 * 10^5` and `0 <= m <= 2 * 10^5`. The edge list may contain parallel edges and self-loops.

**Example A (source):** `n = 5`, edges `0-1, 1-2, 0-3, 3-4, 4-2`, broken `[1]`, start `0`, destination `2`. The answer is `4`. Node 1 is broken, so the route 0, 1, 2 is closed. The best open route is 0, 3, 4, 2, which has 4 nodes.

**Example B (mine):** The same graph with no broken nodes gives `3`, through 0, 1, 2.

**Example C (mine):** The same graph with broken `[1, 4]` gives `-1`, because both routes are closed.

### Practice variants (mine)

- **Return the route:** Return one shortest valid minimum-node route as a list of nodes, or nothing when none exists.
- **Read the practice format:** Parse the text input above and print the answer.

## Follow-ups

1. The query for one target must now avoid servers that failed. This is part 2.
2. The caller wants the distance to each server that can be reached, and not only to one target. This is part 3.
3. One failure now affects all servers up to a given distance away. This is part 4.
4. In the minimum-node version, the route may now pass through broken nodes. What changes? The reports do not state the exact rule, so this bank covers three readings.
   - Reading A: broken nodes are ordinary nodes, with no limit.
   - Reading B: use as few broken nodes as possible, and break ties by route length.
   - Reading C: use at most `k` broken nodes, and minimize route length under that budget.
5. (Mine) Many queries arrive for the same network. What do you prepare?

## Assumptions

**Four-part version:**

- **Network:** `connections` is a dictionary, and a server exists exactly when it is a key. Every link appears in the lists of both of its servers. An id that appears only inside a list is not in the network, and messages never pass through it.
- **Missing ids:** When `start` or `end` is not in the network, part 1 returns `-1` and part 2 returns `False`. Broken ids that are not in the network have no effect.
- **Same server:** A healthy server is at distance `0` from itself and can reach itself.
- **Several failures:** The source describes one failed server. The code takes a collection of failed servers with one shared radius, so a single failure is a list with one id.
- **Radius:** The radius is a whole number. A negative radius raises `ValueError`.
- **Repeated links and self-links:** These are allowed and never shorten a route.

**Minimum-node version:**

- **Length unit:** Length counts nodes, so a route with `e` edges has length `e + 1`.
- **Broken list:** The broken list may repeat an id. A broken id, an edge end, a start or a destination outside `0` to `n-1` raises `ValueError`.
- **Follow-up endpoints:** In readings B and C, a broken start or destination counts toward the broken total, the same as any other node on the route.
- **Follow-up output for reading B:** The function returns the pair (broken count, node count), or `(-1, -1)` when the destination is unreachable.
- **Single query:** Each call answers one start and destination pair.
