# j023: Jupyter WebSocket load balancer

**Kind:** coding. **Topic:** heaps, top-k, intervals and sweep line. **Roles:** SWE. **Level:** untagged, with a new-grad form (Variant 1). **Round:** online assessment on HackerRank, 60 minutes. **Reported month:** Feb 2026, last asked 2 Feb 2026. **Mentions:** 3. **Difficulty:** medium. **Frequency:** low.

**Source:** a reported Stripe interview (Feb 2026). A full question page gives the rules of five parts: fewest connections, disconnects, object stickiness, capacity limits, and SHUTDOWN with eviction and re-routing. It shows no examples, no input or output format and no numeric limits. The command format, the output format, the examples, the limits and the choices in the Assumptions list are mine. An earlier short summary named a different part list that started with round-robin.

## Problem

A notebook service runs `n` servers, numbered from 1 to `n`. A user opens a notebook in the browser, and the browser holds a websocket connection to one server until the user leaves. You write the program that decides which server gets each connection. The page calls the notebook of a connection its `objectId`.

The input is a list of text commands, handled in order:

| Command | Meaning |
|---|---|
| `CONNECT,<connection>,<user>,<notebook>` | A user opens a connection to a notebook. |
| `DISCONNECT,<connection>` | The connection closes. |
| `SHUTDOWN,<server>` | The server restarts and loses all its connections. |

The output is a list of lines. Each time a connection is placed on a server, add the line `<connection>,<user>,<server>`. Nothing else produces a line.

**Part 1, basic balancing:** All commands are `CONNECT`. Each connection goes to the server with the fewest active connections. The lowest server number wins a tie. Write `route_new_connections(num_servers, commands)`.

Parts 2 to 5 share one function, `route_connections(num_servers, commands, max_per_server=None)`. Each part keeps the earlier rules.

**Part 2, disconnects:** `DISCONNECT` removes the connection from its server, so the server's count goes down. A `DISCONNECT` for an id that is not active is ignored.

**Part 3, object stickiness:** If an active connection already uses the same notebook, the new connection goes to that same server, even when another server has fewer connections. Otherwise the rule of Part 1 applies. When the last connection of a notebook leaves, the notebook is no longer tied to a server.

**Part 4, capacity:** `max_per_server` is the most active connections that one server may hold.

- A full server takes no connection.
- A connection to a notebook whose server is full is rejected, even when another server has room.
- A connection to a new notebook is rejected only when every server is full.
- A rejected connection changes nothing and produces no line.

**Part 5, shutdown:** `SHUTDOWN,<server>` does two things in order.

1. All connections on that server are evicted, and their notebooks are no longer tied to it. The server is available again immediately, and it is empty.
2. The evicted connections are placed again, one at a time, in the order in which they arrived on that server. All the rules above apply, so the same server can be chosen. Each successful placement adds a line. A connection that does not fit is dropped without a line.

All functions raise `ValueError` for bad input, as the Assumptions list explains.

## Examples

The source shows no examples. All seven are mine.

**Example 1, Part 1, 3 servers:**

```text
CONNECT,c1,ann,nb1      ->  c1,ann,1
CONNECT,c2,bob,nb2      ->  c2,bob,2
CONNECT,c3,cat,nb3      ->  c3,cat,3
CONNECT,c4,ann,nb4      ->  c4,ann,1
```

**Example 2, Part 2, 2 servers:**

```text
CONNECT,c1,ann,nbA      ->  c1,ann,1
CONNECT,c2,bob,nbB      ->  c2,bob,2
CONNECT,c3,cat,nbC      ->  c3,cat,1
DISCONNECT,c1
DISCONNECT,c3
CONNECT,c4,dan,nbD      ->  c4,dan,1     server 1 is empty
CONNECT,c5,eve,nbE      ->  c5,eve,1     a tie at 1 and 1
DISCONNECT,c9                            unknown id, ignored
```

**Example 3, Part 3, 2 servers:**

```text
CONNECT,c1,ann,nbA      ->  c1,ann,1
CONNECT,c2,bob,nbB      ->  c2,bob,2
CONNECT,c3,cat,nbA      ->  c3,cat,1     same notebook as c1
CONNECT,c1,ann,nbA      ->  (no line)    c1 is already active
CONNECT,c4,dan,nbC      ->  c4,dan,2     server 2 has 1 connection, server 1 has 2
```

**Example 4, Part 3, 2 servers:**

```text
CONNECT,c1,ann,nbA      ->  c1,ann,1
CONNECT,c2,bob,nbA      ->  c2,bob,1
CONNECT,c3,cat,nbB      ->  c3,cat,2
DISCONNECT,c1
DISCONNECT,c2
CONNECT,c4,dan,nbC      ->  c4,dan,1
CONNECT,c5,eve,nbD      ->  c5,eve,1     a tie at 1 and 1
CONNECT,c6,ann,nbA      ->  c6,ann,2     nbA has no server any more
```

**Example 5, Part 4, 2 servers, `max_per_server = 2`:**

```text
CONNECT,c1,ann,nbA      ->  c1,ann,1
CONNECT,c2,bob,nbA      ->  c2,bob,1
CONNECT,c3,cat,nbA      ->  (no line)    server 1 is full
CONNECT,c4,dan,nbB      ->  c4,dan,2
CONNECT,c5,eve,nbC      ->  c5,eve,2
CONNECT,c6,fay,nbD      ->  (no line)    every server is full
DISCONNECT,c3           ->  (no line)    c3 was rejected, so it is not active
```

**Example 6, Part 5, 2 servers:**

```text
CONNECT,c1,ann,nbA      ->  c1,ann,1
CONNECT,c2,bob,nbB      ->  c2,bob,2
CONNECT,c3,cat,nbC      ->  c3,cat,1
CONNECT,c4,dan,nbD      ->  c4,dan,2
DISCONNECT,c1
DISCONNECT,c3
SHUTDOWN,2              ->  c2,bob,1     both servers are empty
                            c4,dan,2     server 2 is available again
CONNECT,c5,eve,nbE      ->  c5,eve,1
```

**Example 7, Part 5, eviction order, 2 servers:**

```text
CONNECT,c1,u,nb1 ... CONNECT,c6,u,nb6    c1, c3, c5 go to server 1 and c2, c4, c6 to server 2
DISCONNECT,c2
DISCONNECT,c4
SHUTDOWN,1              ->  c1,u,1   c3,u,1   c5,u,2
SHUTDOWN,2              ->  c6,u,2   c5,u,2
```

In the second shutdown, `c6` comes first because it reached server 2 before `c5` did.

## Constraints

The source states only the 60 minute limit. The rest are my choices.

- `1 <= num_servers <= 100,000`, and there are up to 100,000 commands.
- `max_per_server` is a whole number of at least 1, or `None` for no limit.
- Ids of connections, users and notebooks are nonempty text without commas and without spaces at either end. They are case-sensitive.
- One shutdown can move many connections, so count the moved connections as part of the work.

## Variants

Variant 1 comes from the page. The others are readings of points that the page leaves open, or my own additions. All have code.

1. **Round-robin in Part 1 (new-grad assessment):** The page says that the 2026 new-grad form uses round-robin in Part 1 in place of fewest connections. Server 1 takes the first connection, then server 2, and after server `n` comes server 1 again. Write `route_round_robin(num_servers, commands)`. The page does not say how this rule continues in Parts 2 to 5. In my reading, `route_connections(..., policy="pointer")` keeps a pointer that starts at server 1. A connection to a new notebook goes to the first server that has room, starting at the pointer and wrapping around. The pointer then moves to the server after the chosen one. A connection that follows its notebook does not move the pointer, and neither does a rejection.
2. **The closing server cannot take its own connections:** The page advises asking about this. With `reuse_target=False`, the server stays closed while its connections are placed again, and it opens afterwards. For 3 servers and `max_per_server = 2`, the input `CONNECT,c1,ann,nbA`, `CONNECT,c2,bob,nbB`, `CONNECT,c3,cat,nbA`, `CONNECT,c4,dan,nbC`, `SHUTDOWN,1`, `CONNECT,c5,eve,nbD` gives `c1,ann,1`, `c2,bob,2`, `c3,cat,1`, `c4,dan,3`, `c1,ann,2`, `c5,eve,1`. Connection `c3` is dropped, because `nbA` is now on full server 2.
3. **Eviction by first connect:** With `by_first_connect=True`, evicted connections are placed again in the order of their original `CONNECT` commands. In Example 7 the second shutdown then gives `c5,u,2` before `c6,u,2`.
4. **Permanent shutdown:** `route_connections(..., restart=False)` never brings a stopped server back. A second `SHUTDOWN` of the same server is ignored. When no server is left, every connection is rejected.

## Follow-ups

The page lists no interviewer follow-ups. Follow-ups 1, 8 and 9 grow out of its hints, and the rest are ones I would expect.

1. There are 100,000 servers. How do you avoid looking at all of them for each connection?
2. A popular notebook fills its server, and its users are rejected while other servers are idle. What would you change?
3. How would you take a server out for maintenance without cutting everyone off at once?
4. The balancer itself crashes. How does it get its state back?
5. Several balancer machines run at once. How do they agree on the server of a notebook?
6. After a shutdown, thousands of browsers reconnect at the same moment. What goes wrong, and how do you soften it?
7. How would you test this program when a failed test does not show the expected output?
8. Under the main rules of Part 5, can a shutdown drop a connection?
9. The interviewer changes the balancing rule. How is your code arranged so that the rest stays as it is?

## Assumptions

1. **Server numbers:** The page speaks of an index but does not say where it starts. Servers are numbered from 1.
2. **Formats:** The page gives no command or log format, so both are mine.
3. **Part list:** The full page is the better source, so its order and its fewest-connections rule are the main reading. The older summary started with round-robin, which matches Variant 1.
4. **Closing server:** The page says that the server is available again immediately after eviction. I read this as: it can be chosen for its own evicted connections. Variant 2 is the other reading.
5. **Eviction order:** The page says "in order" without saying which order. One of its hints points to the order of arrival on that server, so I use that order. Variant 3 is the other reading.
6. **All evicted at once:** Every connection leaves the server before the first one is placed again.
7. **Repeated connection id:** The page says nothing about it. A `CONNECT` whose connection id is active is ignored, whatever its user and notebook are.
8. **Part 1 is simple:** `route_new_connections` and `route_round_robin` compare no ids, so a repeated id counts as another connection. A `DISCONNECT` or `SHUTDOWN` there raises `ValueError`.
9. **Full:** A server is full when its count equals `max_per_server`. A limit of 1 is valid.
10. **Rejected and dropped ids:** They are not active. The same id may connect again later as a new connection.
11. **Single server:** A shutdown of the only server places its connections on it again. In Variant 2 they are all dropped.
12. **Empty server:** A shutdown of a server without connections adds no line.
13. **Bad input:** An unknown command word, a wrong number of fields, an empty field, a field with a space at either end, or a server number outside 1 to `n` raises `ValueError`. So does a server count or limit that is not a whole number of at least 1, or an unknown policy. A server number uses only the ten ASCII digits and has no leading zero.
14. **Command words:** They must be in capital letters.
15. **No commands:** The answer is an empty list.
