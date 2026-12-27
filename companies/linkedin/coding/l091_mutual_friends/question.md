# l091: Social graph: find mutual friends

**Metadata:** kind: coding | topic: graph traversal, topological order and union-find | roles: not stated | level: not stated | round: not stated | reported month: not stated | mentions: 1

**Source:** a reported LinkedIn interview (month not stated). Only the bare title was available. Everything below the title is a practice reconstruction of the standard form of the problem, and none of it is confirmed.

## Problem

A social network has users and friendships. A friendship always goes both ways. You are given two users, and you return the users who are friends with both of them, in increasing id order.

User ids are non-negative integers. Write two functions.

- `build_graph(friendships, users=())` takes a list of pairs `(a, b)` and returns a dictionary that maps each user id to the set of that user's friends. The optional `users` argument adds users who may have no friends.
- `mutual_friends(graph, a, b)` returns the sorted list of users who are friends with both `a` and `b`.

## Examples

No example was available from the source. All of these are mine.

The friendships are `(1, 2), (1, 3), (1, 4), (2, 3), (2, 4), (4, 5), (3, 5)`, and user `6` has no friends.

| a | b | result | why |
|---|---|---|---|
| 1 | 2 | `[3, 4]` | Users 1 and 2 are friends, and neither one appears in the result. |
| 3 | 4 | `[1, 2, 5]` | Users 3 and 4 are not friends with each other. |
| 1 | 5 | `[3, 4]` | Both 3 and 4 know users 1 and 5. |
| 1 | 6 | `[]` | User 6 has no friends. |
| 1 | 1 | `[2, 3, 4]` | A user compared with themselves gives their own friend list. |

## Constraints

The source gives no limits. These are my working limits.

- There are at most 100,000 users and 1,000,000 friendships.
- A user id is a non-negative integer. `True` and `False` are not ids.
- A pair may appear more than once, in either order, and repeats have no effect.
- A pair `(a, a)` is bad input and raises `ValueError`. A bad id also raises it.
- A query that names a user who is not in the graph raises `ValueError`.
- A page `limit` or a suggestion count `k` that is not an integer raises `ValueError`. `True` and `False` are rejected.
- The query functions receive a graph made by `build_graph`, and they do not change it.

## Variants

The source shows none. All of these are mine.

1. **Count only:** `count_mutual_friends(graph, a, b)` returns how many mutual friends there are.
2. **Sorted friend lists:** Each friend list is stored as a strictly increasing list of ids. `shared_ids(xs, ys)` returns the ids that appear in both, in increasing order. One list may be far longer than the other. `shared_ids([2, 5, 9], [1, 2, 3, 9, 12])` gives `[2, 9]`.
3. **A group of users:** `friends_of_everyone(graph, group)` returns the users who are friends with every member of a non-empty group. In the example graph, the group `[1, 2, 5]` gives `[3, 4]`.
4. **One page at a time:** `mutual_friends_page(graph, a, b, limit, after=None)` returns `(ids, next_after)`. `ids` holds at most `limit` mutual friends that are larger than `after`, in increasing order. `next_after` is the value to pass for the next page, or `None` when nothing is left. `limit` must be at least 1. In the example graph, `a = 3`, `b = 4` and `limit = 2` give `([1, 2], 2)`, and passing `after = 2` gives `([5], None)`.
5. **People to suggest:** `suggest_friends(graph, user, k)` returns up to `k` users who are not `user` and not already a friend, ranked by the number of mutual friends. In the example graph, `suggest_friends(graph, 1, 2)` gives `[5]`.
6. **Every friendship at once:** `mutual_friends_of_all_pairs(graph)` returns a dictionary. Its keys are all friendships `(a, b)` with `a < b`, and each value is the sorted list of mutual friends.

## Follow-ups

The source shows none. All of these are mine.

1. One user has ten million friends and the other has fifty. What do you change?
2. The graph is split across many machines. How does one query run?
3. The page must load in a few milliseconds, and friendships change all the time. Would you compute the answer ahead of time?
4. You only need a rough count for a ranking model, and memory is tight. What can you store?
5. Some users hide their friend lists. How does that change the answer?
6. How would you test this code?

## Assumptions

- **Friendship:** It is mutual.
- **Order:** Results are in increasing id order. `suggest_friends` orders by mutual count from high to low, and the smaller id comes first on a tie.
- **The two queried users:** Neither can be a mutual friend of the pair, because nobody is their own friend.
- **Same user twice:** `mutual_friends(graph, a, a)` returns all friends of `a`.
- **Unknown user:** It raises `ValueError`. An empty list would hide a wrong id.
- **Sorted lists:** `shared_ids` trusts that both inputs are strictly increasing and does not check it. A full check would read both lists from end to end.
- **Group:** A repeated member has no effect. An empty group raises `ValueError`.
- **Page cursor:** `after` is `None` or a non-negative integer. It does not need to be a current mutual friend, so a removed friendship does not break paging.
- **Suggestions:** A user with no mutual friend is never suggested. `k = 0` gives an empty list, and a negative `k` raises `ValueError`.
