# o002: Social network follow graph with timestamps, snapshots and recommendations

**Kind:** coding. **Topic:** graph traversal, topological order and union-find. **Roles:** SWE, RE. **Level:** not stated. **Round:** phone screen and onsite coding, 60 minutes. **Reported month:** Oct 2026, with an earlier report in Aug 2026. **Mentions:** 23 linked discussions, 6 of them in the Aug to Oct 2026 trend count. **Difficulty:** medium.

**Source:** a reported OpenAI interview (Oct 2026). The page gives short requirements for the timestamped form and a class outline for the snapshot form. It gives no input limits and no test file.

## Problem

Build a store for a social network where one user can follow another. Following goes one way, so A can follow B while B does not follow A. Each follow has a start time, and every question names the time it asks about.

**Part 1:** Write a class `FollowGraph` with these two methods.

- `update(follower, followee, t)` records that `follower` begins to follow `followee` at time `t`.
- `check(follower, followee, t)` returns whether `follower` follows `followee` at time `t`.

**Part 2:** Add `get_following(user_id, t)` and `get_followers(user_id, t)`. They return the people that a user follows, and the people who follow that user, at time `t`.

**Part 3:** Add `recommend(user_id, t, k)`. It suggests users who are followed by the people that `user_id` follows. A candidate who is reached through more of those people ranks higher. The user and anyone the user already follows are never suggested. Return at most `k` users.

The interviewer grades your unit tests, and also how clearly you explain each change of state.

## Examples

**Example 1 (from the source, with times added by me):**

```text
update A B 1
update B C 2
update B D 3
update A M 4
update M C 5
recommend A at time 5, k = 10  ->  [C, D]
```

C is reached through B and M, and D is reached only through B.

**Example 2 (mine):** After `update("A", "B", 5)`, `check("A", "B", 4)` is False, `check("A", "B", 5)` is True, and `check("B", "A", 6)` is False.

**Example 3 (mine):** On the data of Example 1, `recommend("A", 4, 10)` returns `[D, C]`. M does not follow C yet, so both have one path, and the follow of D is more recent.

## Constraints

- The source states no limits. Plan for many more questions than updates, and for some users with a very large number of followers.
- Times are integers, and they may be negative. Updates may arrive out of time order.
- User ids are non-empty strings, and a user needs no registration in this form.
- `k` is at least 0. The result is shorter than `k` when there are not enough candidates.

## Variants

1. **Snapshots without times (from the source):** The edges have no timestamps. The network can hand out a `Snapshot` object, which must never show a later change. The parts arrive one at a time.
   - Part 1 covers `SocialNetwork.add_user(user_id: str) -> None`, `follow(follower: str, followee: str) -> None`, `create_snapshot() -> Snapshot` and `Snapshot.is_following(follower: str, followee: str) -> bool`. Adding an existing user raises `ValueError`, and so does a follow that names a missing user. A self-follow and a repeated follow do nothing.
   - Part 2 adds `Snapshot.get_following(user_id: str) -> list[str]` and `Snapshot.get_followers(user_id: str) -> list[str]`.
   - Part 3 adds `Snapshot.recommend(user_id: str, k: int) -> list[str]`, with the same ranking by number of paths.
   - Example from the source: A follows B and C, B follows D and E, and C follows D and F. `recommend("A", 2)` returns D first, and then one of E and F, for example `["D", "E"]`.
   - A compact phone screen mixes both forms. It asks for the state, then whether a follows b, then follower lists, and then the top `k` suggestions.
2. **Cheaper snapshots (the code form is mine):** Write `LargeSocialNetwork` with the same interface. Snapshots are now frequent, and taking one must not cost time for every follow in the network.
3. **Timed posts (the page mentions this half, and the code form is mine):** Each followed person has a list of posts `(time, post_id)`, oldest first. Write `latest_posts(streams, n)`, which returns the ids of the `n` newest posts over all the lists, newest first.
4. **Unfollow (mine):** Add `FollowGraph.unfollow(follower, followee, t)`. The source reports no such operation, but its versioning follow-up stores an end time for each follow.

## Follow-ups

1. How do you keep snapshots unchangeable when the graph is very large?
2. How do you scale to millions of users and still answer questions about the past?
3. How do you handle many threads that read snapshots while others call `follow`? The code form is `ConcurrentSocialNetwork`.
4. How would you make the suggestions richer, for example with recent activity or with people three steps away? The code form is `recommend_by_distance(snapshot, user_id, k, max_hops)`. It lists nearer people first, and people at the same distance are ranked by how many users at the previous distance follow them.

## Assumptions

- **Start and end times:** A follow at time `t` is already true at `t`. An unfollow at time `t` is already false at `t`.
- **Same pair, same time:** The later call wins.
- **Out-of-order updates:** They are allowed. Each one is placed at its own time, whatever the call order.
- **Ties with timestamps:** The source suggests recency. For each path, I take the time of the latest follow event from the middle person to the candidate, at or before `t`. The candidate with the newest such time wins, and then the smaller id. A repeated follow refreshes that time and changes nothing else.
- **Ties in snapshots:** The smaller id comes first. The source leaves this open, and this choice gives its example `["D", "E"]`.
- **Order of lists:** `get_following` and `get_followers` return ids in increasing string order.
- **Self-follow:** It does nothing in every form, so `check("A", "A", t)` is False.
- **Unknown users with timestamps:** `check` returns False and the lists are empty, because users are never registered.
- **Unknown users in a snapshot:** `is_following` returns False. The other three methods raise `ValueError`. A user who was added after the snapshot is unknown to it. The source does not settle this.
- **Bad values:** An empty or non-string id in `update`, `unfollow` or `add_user` raises `ValueError`. So does a time that is not an integer, and so does a `k` or `n` that is negative or not an integer.
- **Posts:** Each list is sorted by `(time, post_id)`, and the function trusts this. Post ids are distinct integers. At equal times, the larger post id counts as newer.
- **Distance:** The distance is the smallest number of follow steps. `max_hops` below 2 raises `ValueError`.
