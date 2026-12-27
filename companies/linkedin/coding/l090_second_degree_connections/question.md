# l090: Social graph: collect two-hop connections

**Metadata:** kind: coding | topic: graph traversal, topological order and union-find | roles: not stated | level: not stated | round: not stated | reported month: not stated | mentions: 1

**Source:** a reported LinkedIn interview (month not stated). Only the bare title was available. The statement, the examples, the limits, the variants and the follow-ups below are mine. They are practice assumptions and none of them is confirmed.

## Problem

A social network has users and friendships. A friendship goes both ways. You get the friendships as a list of pairs of user ids, and you get one user.

Write `two_hop_connections(friendships, user)`. It returns every person who is exactly two steps from `user`. Such a person shares at least one friend with `user`, is not already a friend of `user`, and is not `user`.

Each person appears once, and the list is in ascending order of id.

## Examples

The source shows no examples. All of these are mine. They use this list of friendships.

```text
G = ana-ben, ana-cara, ben-cara, ben-dan, cara-dan, cara-eve, dan-fay
```

| Call | Result | Why |
|---|---|---|
| `two_hop_connections(G, "ana")` | `["dan", "eve"]` | `ben` and `cara` are already friends, and `fay` is three steps away. |
| `two_hop_connections(G, "fay")` | `["ben", "cara"]` | Both are reached through `dan`. |
| `two_hop_connections(G, "eve")` | `["ana", "ben", "dan"]` | All three are reached through `cara`. |
| `two_hop_connections(G, "zed")` | `[]` | `zed` has no friendship in the list. |
| `two_hop_connections([("a", "b"), ("b", "c"), ("a", "c")], "a")` | `[]` | Everyone is already a friend of `a`. |

## Constraints

The source gives no limits. These are my working limits.

- The list holds from 0 to 200,000 pairs.
- A user id is a non-empty string.
- The same friendship may appear more than once, in either order.
- A pair may name the same user twice.

## Variants

The source shows none. These are mine.

1. **Friends included:** Write `connections_within_two_hops(friendships, user)`. It returns everyone who is one or two steps away, in ascending order.
2. **Ranked suggestions:** Write `ranked_two_hop_connections(friendships, user, limit=None)`. It returns pairs `(person, shared)`, where `shared` is the number of friends that the person and `user` have in common. A larger count comes first, and equal counts are ordered by id. It returns at most `limit` pairs.
3. **Any distance:** Write `connections_at_distance(friendships, user, hops)`. It returns everyone whose shortest chain of friendships to `user` has exactly `hops` steps.
4. **A network that changes:** Write a class `FriendNetwork` with `add_friendship(a, b)`, `remove_friendship(a, b)` and `two_hop_connections(user)`. The first two return whether the network changed.
5. **Friend lists behind a service:** You do not get the pairs. You get `fetch_friend_lists(ids)`, which returns a dictionary from each id to its list of friends. One call accepts at most `batch_size` ids. Write `two_hop_from_service(fetch_friend_lists, user, batch_size)`. Do not request the same id twice.

## Follow-ups

The source shows none. These are mine.

1. What does one query cost, and which users make it expensive?
2. The graph has hundreds of millions of users and does not fit on one machine. How do you answer the query?
3. Some accounts have millions of friends. What do you change?
4. The query must answer in a few tens of milliseconds. What do you compute ahead of time, and what goes stale?
5. Users can block each other or hide their friend lists. How does the result change?

## Assumptions

- **Two steps:** The distance is exactly two. Direct friends are left out, even when they also share a friend with `user`. Variant 1 covers the other reading. Ask the interviewer which one is meant.
- **Order:** Results are in ascending order of the id strings, by Python's string comparison. The title asks for no ranking, so ranking is only Variant 2.
- **Ties in Variant 2:** Equal counts are ordered by ascending id.
- **Unknown user:** A valid id that appears in no pair has no friends, so the two-step result is empty.
- **Repeats and self-pairs:** A repeated pair has no extra effect. A pair that names one user twice is ignored.
- **Bad input:** An id that is not a non-empty string raises `ValueError`. So does a pair that is not a tuple or list of length two.
- **Distance zero:** In Variant 3, `hops = 0` returns `[user]`, even for an unknown user. A negative `hops`, or one that is not an integer, raises `ValueError`. `True` and `False` are not integers here or for any other count.
- **Limit:** In Variant 2, `limit = None` returns all pairs and `limit = 0` returns none. A negative `limit`, or one that is not an integer, raises `ValueError`.
- **Service:** The friend lists agree in both directions. An id that is missing from a reply has no friends. A `batch_size` that is below 1 or not an integer raises `ValueError`.
