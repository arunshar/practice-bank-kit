# q044: Media sharing service with a follow feed

- **Kind:** system-design
- **Topic:** ML system design
- **Roles:** SWE
- **Level:** untagged
- **Round:** untagged (Roblox system design rounds usually take 60 minutes, according to reports about the process)
- **Difficulty:** untagged in the source, and treated as hard in this bank
- **Reported month:** untagged
- **Mentions:** 1 (a single report with no related discussions)
- **Tags in the source:** feed, social graph, storage and scaling
- **Source:** a reported Roblox interview (month untagged). Only a one-line summary was visible, so the details below follow the standard form of the problem.

## Problem

Design a service, similar to Instagram, where people share photos and videos with the people who follow them. The source names six parts, and the design must cover all of them:

1. A user publishes a post that holds media and a caption.
2. A user follows or unfollows another user.
3. A user opens a feed built from the accounts they follow.
4. A user likes a post.
5. A user comments on a post.
6. The service delivers the media to a very large audience.

Explain how a post travels from the author's phone to a follower's screen. Show how you store the follow graph, how you build the feed, and how the media bytes reach people quickly.

## Examples

The source gives no example. The small case below was made for this bank, and it only fixes the expected behavior.

| Step | Event | Expected result |
|---|---|---|
| 1 | Ana follows Ben and Cho. | Ana's home feed can include posts from both. |
| 2 | Ben starts uploading a video for post P1. | P1 is not visible to followers while its media is still processing. |
| 3 | P1 becomes ready, and then Cho publishes photo P2. | Ana's feed shows P2 first and P1 second. |
| 4 | Ana taps like on P1, and her phone sends the request twice. | P1 gains one like. |
| 5 | Ana comments on P2 and reloads the comments. | Ana sees her own comment. |
| 6 | Ana unfollows Ben. | P1 is gone from Ana's next feed page. |
| 7 | Cho deletes P2. | P2 leaves every feed, and its media links stop working soon after. |

## Constraints

The source says only that the scale is large. It gives no user count, traffic figure or latency target. The Assumptions section sets the numbers that the answer uses.

## Variants

The source reports only one form of this question. The variants below are this bank's own additions for practice.

1. **Ranked feed:** The home feed is ordered by predicted interest, and the newest post is not always first.
2. **Photos only:** The service has no video, so the media pipeline and the bandwidth are much smaller.
3. **Private accounts:** A follow needs approval, and only approved followers can load the media.

Two related questions sit elsewhere in this bank. The entry q033 covers an image feed with a frontend focus. The entry q030 covers a like and unlike service in depth.

## Follow-ups

The source lists no follow-ups. These are the ones this bank suggests preparing.

1. What happens when an account with 50 million followers publishes a post?
2. How do you serve a video that becomes popular within a few minutes?
3. How does an unfollow, a block or a delete take effect when old copies sit in many caches?
4. How do you keep like counts right when requests and events repeat?
5. How do you page through the comments of a post that is receiving thousands of comments per second?
6. How would you add ranking to the feed?
7. How do you control the cost of storage and bandwidth?
8. How does the design work in several regions?
9. How do you keep harmful media and comments away from young users?

## Assumptions

Every choice here is ours, because the source leaves all of these points open.

1. **Users:** There are 500 million accounts, and 100 million of them are active each day.
2. **Feed reads:** Each active user loads 10 feed pages per day, and a page holds 20 posts.
3. **Posts:** People publish 20 million posts per day. Of these, 16 million are photos and 4 million are videos. Each post is counted as one media file, although the API allows several.
4. **Likes and comments:** Each active user adds 10 likes and 1 comment per day on average.
5. **Peak load:** Peak traffic is 3 times the daily average.
6. **Follow graph:** An account follows 200 others on average. The graph is directed, so a follow does not need a follow back.
7. **Fan-out:** A post reaches 200 followers on average, and half of them were active in the last 14 days.
8. **Photo sizes:** An original photo is 3 MB, its resized copies add 0.6 MB, and one delivered image is 100 KB.
9. **Video sizes:** A video lasts 30 seconds. Its original is 30 MB, and its encoded copies add 25 MB.
10. **Video views:** Each active user plays 20 videos per day, and each play delivers 3 MB because many plays stop early.
11. **Order:** The home feed shows the newest post first. Ranking is a follow-up.
12. **Feed latency:** The feed response takes under 200 ms at p95 on the server. This excludes the phone's network and the media download.
13. **Freshness:** A ready post reaches active followers' feeds within 60 seconds.
14. **Strict cases:** Unfollows, deletes, blocks and privacy changes apply on the next page load. They do not get the 60-second allowance.
15. **Counts:** Like and comment counts may lag by a few seconds. A user's own like and comment must show at once.
16. **Comments:** Comments have one level of replies, and the newest comments come first.
17. **Out of scope:** Search, direct messages, stories, ads and notifications are left out.
