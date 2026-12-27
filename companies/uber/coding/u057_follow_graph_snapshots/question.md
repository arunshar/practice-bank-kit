# u057: Follow graph with historical snapshots

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding, 60 minutes | **Difficulty:** medium | **Reported:** Jun 2026 | **Mentions:** 1

**Source:** a reported Uber interview (Jun 2026). The page gives a full statement and one example. It gives no size limits, variants or follow-up questions.

## Problem

Build a class `SocialNetwork` that records who follows whom and can answer questions about the past.

- `follow(followerId, followeeId)` makes the first user follow the second. The relation goes one way only.
- `unfollow(followerId, followeeId)` removes that relation.
- `createSnapshot()` saves the current state of all follow relations and returns the id of the saved version.
- `isFollowing(followerId, followeeId, snapId)` returns whether the relation existed in version `snapId`.

The network starts empty, in version 0. Every `follow` and `unfollow` changes the current version. Only `createSnapshot` ends the current version and starts the next one, so the returned ids are 0, 1, 2 and so on. A saved version never changes, and it can still be queried after any later edits.

## Examples

Example 1 comes from the source. Examples 2 and 3 are mine.

**Example 1:**

| Call | Result |
|---|---|
| follow(1, 2) | none, the edit belongs to version 0 |
| createSnapshot() | 0, and the current version becomes 1 |
| unfollow(1, 2) | none, the edit belongs to version 1 |
| isFollowing(1, 2, 0) | true |
| isFollowing(1, 2, 1) | false |

**Example 2:** One relation is followed, removed and followed again across versions.

| Call | Result |
|---|---|
| follow(1, 2), createSnapshot() | 0 |
| unfollow(1, 2), createSnapshot() | 1 |
| createSnapshot() | 2 |
| follow(1, 2), createSnapshot() | 3 |
| isFollowing(1, 2, v) for v = 0, 1, 2, 3, 4 | true, false, false, true, true |
| isFollowing(2, 1, 3) | false |

**Example 3:** Several edits fall in one version, and the last one decides.

| Call | Result |
|---|---|
| follow(5, 6), unfollow(5, 6), createSnapshot() | 0 |
| follow(5, 6), unfollow(5, 6), follow(5, 6), createSnapshot() | 1 |
| isFollowing(5, 6, 0) | false |
| isFollowing(5, 6, 1) | true |

## Constraints

The source states no size limits. It does ask that repeated edits of one relation within one version do not pile up in memory. The working limits below are mine.

- User ids are integers of at least 0, and they need not be close together.
- There are at most 10^5 calls in total, in any mix.
- There can be many relations and many snapshots at the same time.
- A relation that is added and removed again within one version should leave no stored data behind.

## Variants

The source has no variants. Both of these are mine.

1. **Lists at a version:** Write `SocialNetworkWithLists`, which has the four base methods and two more. `getFollowing(userId, snapId)` returns the sorted ids that the user followed in that version. `getFollowers(userId, snapId)` returns the sorted ids that followed the user in that version.
2. **Forgetting old versions:** Write `SocialNetworkWithRetention`, which has the four base methods and one more. `dropSnapshotsBefore(snapId)` makes every version below `snapId` unavailable and frees memory that only those versions needed. Every version from `snapId` onward keeps its answers, and version ids do not change.

## Follow-ups

The source has no follow-ups. These are mine.

1. What does it cost to create thousands of snapshots when nobody edits anything?
2. What would you change if almost every call were `isFollowing` and it had to be as fast as possible?
3. How do you make the class safe for many threads?
4. How do you store this for hundreds of millions of users on many machines?
5. One account has tens of millions of followers. How do you list its followers at an old version?

## Assumptions

- **Current version:** The version that is still open can be queried too. The source example needs this, because it asks about version 1 after only version 0 was saved. The answer can change until the next `createSnapshot`.
- **Snapshot ids:** They are consecutive integers from 0, as the source says.
- **Unknown version:** A `snapId` below 0 or above the current version raises `ValueError`. The source does not define this case.
- **Repeated edits:** Following someone twice has the same effect as following once. Removing a relation that does not exist does nothing.
- **Edits within one version:** Only the state after the last edit counts.
- **Unknown users:** Users need no registration. A user that was never seen follows nobody and has no followers.
- **Following yourself:** `follow` and `unfollow` with two equal ids raise `ValueError`. `isFollowing` with two equal ids returns false.
- **Bad ids:** A user id or `snapId` that is negative or not an integer raises `ValueError`. A boolean is not accepted. A rejected call changes nothing.
- **Dropping versions:** The argument of `dropSnapshotsBefore` can be any id from 0 to the current version. The version `snapId` itself stays available. A value at or below the oldest available version changes nothing. A query for a dropped version raises `ValueError`.
