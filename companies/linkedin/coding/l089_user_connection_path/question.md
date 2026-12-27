# l089: Social graph: shortest path between two users

**Metadata:** kind: coding | topic: shortest paths and grid search | roles: not stated | level: not stated | round: not stated | reported month: not stated | mentions: 1

**Source:** a reported LinkedIn interview (month not stated). Only the bare title was available, in a list of more LinkedIn problems. The problem below is the standard form that fits the title. Every detail beyond the title is a practice assumption and is not confirmed. The code structure started from the Amazon bank (a072) and was rewritten for names and mutual friendships.

## Problem

A social network records friendships between users. Each friendship is a pair of user names, and it goes both ways. When ana is a friend of ben, ben is also a friend of ana.

You are given the friendships and two users. Find a shortest chain of users that starts at the first user and ends at the second, where each neighboring pair in the chain are friends. Report it when the two users are not connected.

Write `connection_path(friendships, user_a, user_b)`. It returns the list of user names in the chain, with both endpoints included. It returns an empty list when no chain exists.

## Examples

The source shows no example. All of these are mine. The first four rows use `F = [(ana, ben), (ben, cal), (cal, dee), (ana, eve), (eve, dee), (fay, gus)]`.

| friendships | user_a | user_b | output | reason |
|---|---|---|---|---|
| `F` | ana | dee | `[ana, eve, dee]` | Two links are fewer than the three links through ben and cal. |
| `F` | dee | ana | `[dee, eve, ana]` | A friendship works in both directions. |
| `F` | ana | gus | `[]` | The two users are in separate groups. |
| `F` | ben | ben | `[ben]` | A user is already at the target. |
| none | ana | ben | `[]` | Neither user has a friend. |

## Constraints

The source gives no limits. These are my working limits.

- There are 0 to 200,000 friendships.
- A user name is a non-empty string. Names are compared exactly, so `Ana` and `ana` are different users.
- The data can hold repeated pairs, a pair that names one user twice, cycles and separate groups.
- A chain of friendships can pass through every user.

## Variants

The source names no variants. These are mine.

1. **Degrees of separation:** `degrees_of_separation(friendships, user_a, user_b)` returns only the number of links in a shortest chain. It returns 0 for the same user and -1 when no chain exists.
2. **Friend lists on request:** The network is too large to load. You get a function `get_friends(user)` that returns the friends of one user, and each call is expensive. `connection_path_by_lookup(get_friends, user_a, user_b, max_links=None)` returns a chain as in the base problem. When `max_links` is given, a chain with more links than that counts as no chain.
3. **Every shortest chain:** `all_connection_paths(friendships, user_a, user_b)` returns all shortest chains, sorted in list order. With `[(ana, ben), (ana, cal), (ben, dee), (cal, dee)]`, going from ana to dee gives `[[ana, ben, dee], [ana, cal, dee]]`.

## Follow-ups

The source names no follow-ups. These are likely ones.

1. The network is too large for a full scan on each query. How do you answer quickly?
2. The friend lists are spread over many machines. What changes?
3. Some users have millions of connections. How do you handle them?
4. Friendships are added and removed while queries run. What can go wrong?
5. The product only shows 1st, 2nd and 3rd degree. How does that change your design?
6. What changes when links go one way, as with followers?

## Assumptions

1. **Return value:** The title does not say whether to return the chain or its length. The base problem returns the chain, and variant 1 returns the length.
2. **Mutual links:** Friendship is mutual. In variant 2, `ben` appears in `get_friends(ana)` exactly when `ana` appears in `get_friends(ben)`.
3. **Ties:** Several chains can be equally short. The base problem and variant 2 accept any one of them. Variant 3 fixes the order.
4. **Same user:** The chain holds that user only, even when the user has no friendships.
5. **Unknown user:** A user who appears in no pair has no friends. This is not an error.
6. **No chain:** Chain functions return an empty list, and variant 1 returns -1.
7. **Repeated data:** Repeated pairs and a pair that names one user twice change nothing. Variant 3 lists each chain once.
8. **Bad input:** A name that is not a non-empty string raises `ValueError`. So does a friendship that is not a tuple or list of two names.
9. **Limit on links:** `max_links` is `None` or an integer that is 0 or more. A chain with exactly `max_links` links is allowed. Any other value raises `ValueError`.
