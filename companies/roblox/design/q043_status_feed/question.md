# q043: Status update feed

**Metadata:** kind system-design | topic ML system design | roles SWE | level untagged | round system design, exact stage untagged | reported month untagged | mentions 1 | difficulty untagged (this bank rates it medium)

**Source:** a reported Roblox interview (month not given). Only a one-sentence summary of this question is available.

**Tags on the listing:** feed, presence, social graph and backend.

## Problem

Design the backend of an app where people share short status updates. The report names three jobs:

1. **Store:** The app saves the updates that users post.
2. **Serve:** The app returns timelines of those updates.
3. **Stay fresh:** A new update shows up in timelines in real time or close to it.

The report gives no more detail. This bank reads the tags as two further hints. The social graph decides whose updates a user sees. Presence, meaning whether a person is online now, may also be part of the app.

Explain the write path, the read path and the way fresh data reaches an open screen. Give the APIs, the data model and the reason for each main choice.

## Examples

The source gives no example. The small case below was made for this bank, and it only fixes the expected behavior.

| Step | Event | Expected result |
|---|---|---|
| 1 | Ana and Ben are friends. Ana follows the creator Cho. | Ana's timeline may hold updates by Ana, Ben and Cho. |
| 2 | Ben posts U1, "Building a new map". | Ana has the app open, and she is told about U1 within seconds. |
| 3 | Cho posts U2, and Cho has 5 million followers. | Cho's request returns quickly. Ana's timeline is U2, U1. |
| 4 | Ana posts U3 and reloads at once. | Ana's timeline is U3, U2, U1. |
| 5 | Ben's phone loses its connection for 5 seconds. | Ana still sees Ben as online. |
| 6 | Ben closes the app. | Ana sees Ben as offline in less than a minute. |
| 7 | Ben deletes U1. | Ana's next load is U3, U2. |
| 8 | Ana loses her connection, and Cho posts U4 before she returns. | Ana's first refresh after she reconnects contains U4. |

## Constraints

- The timeline must be fresh in real time or near real time. This is the only quality target that the source states.
- The source gives no user count, request rate, latency target, text length or retention period.
- Ask for these numbers, or state your own and show the arithmetic.

## Variants

The source reports no variant. These versions were written for this bank as practice.

1. **Current status only:** Each user has one status, and a new one replaces the old one. The timeline becomes a list of friends with their latest status.
2. **Friends only:** Nobody has a large one-way audience, and the friend count has a cap.
3. **No presence:** The interviewer drops online status and spends the time on fan-out and storage.
4. **Presence first:** The interviewer cares most about online status, and the feed is small.

## Follow-ups

The source reports no follow-up. These questions were written for this bank as practice.

1. Do you push updates to followers, pull them at read time, or do both? Where is the switch point?
2. How does a new update reach a screen that is already open?
3. How does a client catch up after it was offline?
4. How do you know that someone is online, and how do you avoid flicker?
5. Why should a presence change not take the same path as a post?
6. How do delete, unfriend, block and an audience change take effect?
7. What are the exact cache keys, partition keys and queries?
8. What happens when a gateway node, a cache shard or a region fails?
9. How would you screen text before others see it, when many users are young?
10. How would the design change if the feed were ranked?

## Assumptions

None of these numbers comes from the source or describes Roblox's real traffic.

| Open point | Choice |
|---|---|
| How many users are there? | 100 million are active each day, and 10 million are online at the peak. |
| How often do they post? | One update for every five active users each day, which is 20 million a day. |
| How often do they read? | 10 timeline loads per active user each day, with 20 updates per page. |
| What is the ratio of peak to average? | 5 to 1. |
| What does the graph look like? | Friendship is mutual, with an average of 100 and a cap of 1,000. Following is one-way and has no cap on audience. |
| How large is an average audience? | An update reaches 200 friends and followers on average, and half of them were active recently. |
| Is presence in scope? | Yes, because the listing tags it. It covers online, in an experience, and offline, and only friends can see it. |
| How fresh is "near real time"? | An update reaches active followers within 5 seconds at p95. A presence change reaches a watching friend within 5 seconds, after a 20-second grace period for offline. |
| How fast is a page? | 200 ms at p95, measured at the server. |
| What about the author's own update? | The author sees it on the next load. |
| What order does the timeline use? | Newest first. Ranking is a follow-up. |
| What is an update? | Text up to 280 characters with an optional media reference. It can be deleted, but it cannot be edited. |
| How long are updates kept? | They stay until the author deletes them. The fast timeline holds the newest 500 entries. |
| How fast must a delete act? | At once for the author, and within 5 seconds for everyone else. |
| Is text screened? | Yes. A safety check runs before anyone but the author can see the update. |
| What is out of scope? | Likes, comments, direct messages, search, ads and offline push notifications are out of scope. |
