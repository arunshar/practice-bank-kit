# g017: Active communication top users and the most-active-user API

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level not stated | round phone screen, 45 minutes | reported Sep 2026 | mentions 1 | difficulty medium

## Problem

The source is a reported Google interview (Sep 2026).

You receive a stream of user pairs, written like `A-B` or `B-C`. Each accepted pair means the two users have an active communication with each other. Keep a running count of active communications for every user. At the end, print the users from the highest count to the lowest. The prompt did not say how to order users with equal counts, so the candidate was expected to ask.

## Example

Input stream: `A-B`, `B-C`.

| User | Count |
| --- | --- |
| B | 2 |
| A | 1 |
| C | 1 |

Output order: `B, A, C` (A and C tie, and the smaller id comes first under the assumption below).

## Variant: most-active-user API

Build a class with two methods.

- `register(a, b)` records an undirected message relationship between users `a` and `b`.
- `mostActiveUser()` returns a user who has talked with the largest number of distinct other users.

Sending more messages to someone you already talked with does not add a new contact. The first follow-up asks for `mostActiveUser()` in $O(1)$ time. A later follow-up asks for the top K users when K can change from one query to the next. The source did not fix a target complexity or a tie rule for that part.

## Follow-ups

1. Handle a self pair such as `A-A`. The first version did not need it, and the interviewer added it later as a coded follow-up.
2. Deduplicate a pair that already exists, so `A-B` and a later `B-A` count once.
3. Return only the top K users, still ordered by count.
4. For the API, make `mostActiveUser()` run in $O(1)$.
5. For the API, support top K with a K that changes between queries.
6. Defend your space bound. The interviewer pushed back on a claim of linear space, because storing distinct relationships can need space quadratic in the number of users.

## Assumptions

- **Tie rule:** A higher count ranks first. On equal counts, the user with the smaller id (string order) ranks first. This rule applies to the base output, to top K and to `mostActiveUser()`.
- **Pair format:** A pair is a string `X-Y` with exactly one hyphen, or a two-item tuple. User ids do not contain hyphens. Whitespace around ids is stripped.
- **Base counting:** In the base problem every accepted pair counts, including repeats. Follow-up 2 turns on deduplication of undirected pairs.
- **API counting:** The API always counts distinct undirected contacts, as the variant states.
- **Self pairs:** By default a self pair is ignored and changes no count. When self pairs are allowed, `A-A` adds one to A, once, and counts as a distinct contact only once.
- **Who is listed:** A user appears in the output only after at least one accepted pair. A user seen only in ignored self pairs is not listed.
- **Empty state:** `mostActiveUser()` returns `None` (null) before any accepted registration. Top K on an empty tracker returns an empty list.
- **K values:** K of zero or less returns an empty list. K larger than the number of users returns every user.
- **Operations:** The API only adds relationships. There is no unregister, so counts never fall.
