# j023: Jupyter WebSocket load balancer, solution

The source gives the rules of five parts, but no examples and no formats. Choices that it leaves open follow the Assumptions list of `question.md`, so ask about each of them in a real interview.

**Clarifying questions:**

1. Does Part 1 use the fewest connections or round-robin?
2. May the closing server receive its own evicted connections?
3. In which order are evicted connections placed again: by first `CONNECT`, or by arrival on that server?
4. Are servers numbered from 0 or from 1, and what is the exact log line?
5. What happens when the same connection id connects twice?
6. Does a rejected connection print anything?

**Brute force:** Keep one flat list of active connections with their server. For each `CONNECT`, scan the list for the notebook, count the connections of all $T$ servers, and take the smallest count. With $A$ active connections, one simple version costs $O(A + T)$ per placement. The random tests use an even simpler version that recounts for each server. A placement there costs $O(A \cdot T)$, and it is easy to trust.

**Optimal approach:** Keep the answer to each question ready, so that no command has to search. Four structures are enough:

- `active` maps a connection id to its record. It answers whether an id is a repeat.
- `home` maps a notebook to its server and to its number of active connections. The notebook loses its server when that number reaches 0.
- `on_server[s]` holds the connections of server `s` in arrival order, because a Python `dict` keeps insertion order. Its size is the load.
- A min-heap of `(load, server)` pairs gives the least loaded server, and the pair order is exactly the tie rule.

The key insight is that the heap does not need to be edited in place. Each time a load changes, push a new pair. An old pair may stay in the heap, but it is stale when its load differs from the real load. When a stale pair reaches the top, pop it. The current pair of every running server is always in the heap, so the first pair that is not stale names the right server.

The capacity check follows from the same fact. If the least loaded server is full, then every server is full.

Part 1 needs none of this. No connection leaves, so the fewest-connections rule fills the servers in turn. After $i$ connections, server $(i \bmod T) + 1$ is the lowest server with the smallest count. Part 1 and its round-robin form therefore print the same lines. They differ once a disconnect arrives.

A shutdown reuses the code of the other commands:

1. Copy the server's connections, which are already in arrival order.
2. Remove all of them first. A notebook would otherwise still point at the closing server.
3. Push `(0, server)`, so that the empty server can be chosen.
4. Place each connection with the same function that `CONNECT` uses.

**Why it is optimal:** The program must read all $R$ commands and write one line for each of the $P$ placements, so it needs $\Omega(R + P)$ time. The heap version is within a logarithmic factor of that bound. The factor cannot be removed when the program learns about server numbers only by comparing them. Give each of $T$ servers one connection, disconnect any $k$ of these connections in any order, and connect $k$ new notebooks. The output then lists the $k$ free server numbers in sorted order, and comparison sorting needs $\Omega(k \log k)$ steps.

This argument has a limit. Server numbers are small whole numbers, so structures that use their bits could beat the logarithm. I do not claim that the heap is the best in that wider model. In an interview the heap is the right choice, because it is short and easy to check.

**Complexity:** Let $T$ be the number of servers, $R$ the number of commands and $P$ the number of placements. $P$ includes the connections that a shutdown moves. Ids count as constant length.

| Work (default policy and order) | Time |
|---|---|
| Set up | $O(T)$ |
| `CONNECT` | $O(\log(T + R + P))$ amortized |
| `DISCONNECT` | $O(\log(T + R + P))$ |
| `SHUTDOWN` with $k$ connections | $O((1 + k) \log(T + R + P))$ amortized |
| Whole run | $O(T + (R + P) \log(T + R + P))$ |

Each load change pushes one pair, and each pair is popped at most once. This is the reason for the word amortized. The heap can hold $O(T + R + P)$ pairs, which is also the space bound. A program that runs for months should rebuild the heap from the real loads when it grows beyond, for example, $2T$ pairs. $P$ can be much larger than $R$, because two servers that shut down in turn move the same large group again and again. The page suggests a linear scan, which costs $O(T)$ per connect and $O(kT)$ per shutdown.

**Variants:**

1. **Round-robin:** `route_round_robin` takes the command index modulo $T$. For the later parts, `policy="pointer"` starts at the pointer, walks forward to the first running server with room, and sets the pointer to the next server. The walk costs $O(T)$ in the worst case. A segment tree that marks the servers with room finds the next one in $O(\log T)$. The pointer spreads new arrivals evenly, but it ignores how long earlier connections stay.
2. **Closed during re-routing:** Mark the server as down before the placements, which makes its heap pairs stale. Mark it as up afterwards and push `(0, server)`. Connections can now be dropped.
3. **Order of first connect:** Give each accepted connection a sequence number that a move never changes. Sort the evicted connections by it, which adds $O(k \log k)$ per shutdown.
4. **Permanent shutdown:** Never mark the server as up again. The heap discards its pairs when they reach the top. When the heap is empty, no server is left.

**Follow-ups:**

1. **100,000 servers:** The heap already answers this. If a small imbalance is acceptable, pick two random servers and use the one with fewer connections. That needs no shared ordering, and it works well with many balancers.
2. **Popular notebook:** The rule rejects these users because the notebook's memory lives on one server. I would first reserve some slots on each server for notebooks that are already there. If that is not enough, I would separate the connection from the notebook process. Any server could then hold the websocket and forward messages to the process.
3. **Maintenance:** Add a draining state. A draining server takes no new notebooks, but it keeps its current ones and still accepts connections to them. After a deadline, move the remaining notebooks one group at a time.
4. **Balancer crash:** The connections themselves are the truth. Each server can report its active connections, and the balancer rebuilds the maps from the reports. A log of accepted commands with regular snapshots is faster to load, but it still has to be compared with the servers. The arrival order must be in the log or in the reports, because eviction depends on it.
5. **Several balancers:** The map from notebook to server needs one owner. A shared store with a "set if absent" operation lets the first balancer win, and the others read its choice. The entry needs a lease, so that it expires when the server dies. Consistent hashing of the notebook id avoids the store, but it ignores the load and moves some notebooks when servers change.
6. **Reconnect storm:** All clients retry together, and the servers can fail one after another. Clients should wait a random time that grows after each failure. The balancer should also limit new connections per second and per server.
7. **Hidden tests:** I would write a small checker that runs after each command. It checks that no server is above its limit, that each notebook has one server, and that the counts match the groups. I would then compare the program with the flat-list version on random small inputs.
8. **Can a shutdown drop a connection:** No, under the main rules with the fewest-connections rule and one limit $L$ for all servers. The closing server held $k \le L$ connections, and all connections of their notebooks were on it. Take any server $s$ that receives some of them, at the moment it is first chosen. Say $p < k$ connections are already placed, and $r \le p$ of them are on the closing server. That server has load $r < L$, so it has room, and therefore the load of $s$ is at most $r$. Later, $s$ gains at most $k - p$ connections. Its final load is at most $r + k - p \le k \le L$. A server that is never chosen for a new notebook receives nothing. Variant 2 and the pointer policy can drop connections.
9. **Changing the rule:** The choice of a server for a new notebook is one function. Stickiness, capacity, logging and shutdown call `_place` and never look at the rule. A new rule replaces that one function and any state that it alone needs.

**Pitfalls:**

- Placing evicted connections one by one while others are still attached is wrong. The notebook then still points at the closing server.
- The two eviction orders agree until a connection has been moved once. Test two shutdowns in a row.
- The notebook's server must be forgotten when its last connection leaves. A plain map without a count keeps it forever.
- A rejected connection must not create a notebook entry or an active id.
- A server that was emptied needs a fresh `(0, server)` pair. Without it the heap never offers the server again.
- Server number `0` or `-1` would silently read the wrong list slot in Python, so check the range first.
- `str.isdigit` accepts digits from other scripts, so compare with the ten ASCII digits.

**How to say it in the interview:**

1. "I will confirm three rules first: how ties break, whether the closing server can take its connections back, and in which order they move."
2. "I will write one `place` function and one `remove` function. Every command is a combination of those two."
3. "A plain scan for the least loaded server is enough to pass small tests. I will start with it and switch to a heap with stale entries if there are many servers."
4. "For a sticky notebook I keep its server and a count, and I delete the entry when the count reaches zero."
5. "For the shutdown, I copy the list, evict everyone first, and then place them one at a time through the same function."
6. "I will test a full notebook server, a shutdown with one server, and two shutdowns in a row."

In a 60 minute assessment I would run each part's tests before I read the next part, because the parts are cumulative and a failed test does not show the expected output.
