# a154: Playlist and guide voting system

**Kind:** system-design, asked as an object-oriented design exercise | **Topic:** ML system design | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding | **Reported:** May 2026 | **Mentions:** 1 (single report) | **Difficulty:** medium | **Tags:** object-oriented design, sorting

**Source:** a reported Amazon interview (May 2026).

**Detail level:** A full question page was available. It gives the three methods and the sort rule. It gives no worked examples and no sizes. Every detail that the bank added is marked.

## Problem

Design the classes for a product with many playlists. Each playlist holds many guides. Users vote on the guides, and the votes decide the order in which a playlist shows them. You choose all the data structures and the class boundaries.

The design must support these three methods:

1. `addGuide(guideId, userId, playlistId)` adds a guide to a playlist. It returns nothing.
2. `vote(guideId, userId, playlistId, vote)` records an upvote or a downvote on a guide. It returns nothing.
3. `getPlaylist(playlistId)` returns all guides of one playlist. More votes rank higher, and the timestamp decides between guides with equal votes.

## Examples

The source shows no worked examples. I wrote the following example for practice, and it uses the choices in the Assumptions section. All calls use one playlist, p1. User u0 adds every guide.

| Step | Call | Net votes after the call |
|---|---|---|
| 1 | `addGuide(A, u0, p1)` at time 1 | A 0 |
| 2 | `addGuide(B, u0, p1)` at time 2 | A 0, B 0 |
| 3 | `addGuide(C, u0, p1)` at time 3 | A 0, B 0, C 0 |
| 4 | `vote(A, u1, p1, UP)` | A 1, B 0, C 0 |
| 5 | `vote(B, u1, p1, UP)` | A 1, B 1, C 0 |
| 6 | `vote(C, u2, p1, DOWN)` | A 1, B 1, C -1 |
| 7 | `getPlaylist(p1)` returns B, A, C | B and A tie, and B is newer |
| 8 | `vote(A, u2, p1, UP)`, sent two times | A 2, B 1, C -1 |
| 9 | `getPlaylist(p1)` returns A, B, C | the second upvote changed nothing |
| 10 | `vote(A, u1, p1, DOWN)` | A 0, B 1, C -1 |
| 11 | `getPlaylist(p1)` returns B, A, C | the downvote replaced the earlier upvote |

## Constraints

- There are many playlists, and each one holds many guides.
- The order uses the vote count first, highest first, and the timestamp second.
- The source gives no sizes, traffic numbers or latency targets.
- The source does not give the direction of the timestamp sort.
- The source leaves the meaning of a second vote by the same user for you to settle with the interviewer.

## Variants

The source reports no variants. An earlier listing summary and the full question page describe the same single report.

## Follow-ups

**Reported follow-ups:**

1. Support other sort orders without changing the body of `getPlaylist`.
2. Settle whether a user can vote more than once, and whether a user can switch an upvote to a downvote.

**Notes from the report (read them after your attempt):**

- For the first follow-up, the report expects the Strategy pattern. It names a `SortStrategy` interface with implementations such as `byVotesThenTime` and `byRecency`, and it advises against `if` branches inside `getPlaylist`.
- A common shape is a `Playlist` that maps each guide id to a `Guide`.
- Each `Guide` keeps its id, the user who created it, its creation time and a vote tally.
- A map from user id to vote value on each guide makes a repeated vote harmless.
- Write the class skeleton quickly, so that time remains for sorting and extension.

**Practice follow-ups that I added (not reported):**

1. How do you make votes correct when many users vote at the same moment?
2. How do you avoid a full sort on every read?
3. How does the design change when it becomes a service with a database and many servers?
4. What happens when one playlist suddenly receives thousands of votes per second?
5. You switch to a sort by the share of upvotes. How do you stop a guide with one upvote and no downvotes from ranking above a guide with 90 upvotes and 10 downvotes?

## Assumptions

1. **Meaning of votes:** The vote count is net votes, which are upvotes minus downvotes. The value can be negative.
2. **Scope of a vote:** A vote belongs to a guide inside one playlist. The same guide can sit in two playlists with two separate scores.
3. **Repeat votes:** A user has at most one active vote per guide per playlist. The same vote again changes nothing, and the opposite vote replaces the old one.
4. **Removing a vote:** A user can clear a vote. The source does not ask for this, but it needs almost no extra code.
5. **Timestamp:** It is the time at which the guide was added to the playlist. A vote does not change it.
6. **Tie direction:** Newer guides come first when net votes are equal. I would confirm this with the interviewer.
7. **Final tie:** Guide id in ascending order breaks a tie on both fields, so the result is always the same for the same data.
8. **Meaning of `userId` in `addGuide`:** It is stored as the creator of the guide entry.
9. **Adding a guide twice:** The second call changes nothing. The entry keeps its first creator, timestamp and votes.
10. **Playlists and unknown ids:** I add a `create_playlist` call. A call that names a missing playlist or guide raises a not-found error.
11. **Permissions:** Any signed-in user can add and vote. An owner-only rule for adding would be a check in the service, outside the class model.
12. **Order of work:** The first version runs in one process and keeps data in memory. The service version comes after the class model is complete.
