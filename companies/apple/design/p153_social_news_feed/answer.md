# p153: Design answer

**Short version:** When a normal account posts, workers copy the post's ID into the cached feed of each active follower. When a very large account posts, nothing is copied, and each reader fetches that account's recent posts at read time. A read merges the two sources by time, drops anything the reader may not see, and loads the posts. Ranking comes last. It takes the same merged candidates, scores them in two stages and saves the order for the session, so the system below it does not change.

**A 45-minute plan:** Use 4 minutes for questions, 4 for scale, 5 for the API and tables, 12 for the two ways to deliver posts, 6 for caches and paging, 10 for ranking and 4 for failures. Tell the interviewer this order at the start. The report says that the feed architecture had to come before ranking, even in an ML round.

**Clarify:**

| Question | Assumption |
|---|---|
| Is the feed in time order or ranked? | Time order first, and ranking as a later layer |
| Does it show only people I follow? | Yes |
| How many users, posts and followers? | 500M daily users, 200M posts a day, 200 followers on average and 50M at most |
| How fresh is "almost real time"? | 10 seconds for most posts, 30 for very large accounts |
| How fast must a page load? | 200 ms at p95 on the server |
| What must always be correct? | Deletes, blocks and privacy. The order and the like count may be a little old. |

**Scale:**

All inputs are assumptions from `question.md`. Peak traffic is 3 times the average.

| Quantity | Arithmetic | Average | Peak |
|---|---|---|---|
| Feed pages | 500M x 10 / 86,400 s | 58,000/s | 174,000/s |
| Feed sessions | 500M x 4 / 86,400 s | 23,000/s | 69,000/s |
| New posts | 200M / 86,400 s | 2,300/s | 6,900/s |
| Likes | 2.5B / 86,400 s | 29,000/s | 87,000/s |
| Copies if every follower gets one | 200M x 200 / 86,400 s | 463,000/s | 1.39M/s |
| Copies to active followers only | half of that | 231,000/s | 694,000/s |
| Posts loaded for display | pages x 20 | 1.16M/s | 3.5M/s |

- **One huge post:** An account with 50 million active followers would need 50M / 694,000 = 72 seconds of the whole fleet's peak capacity for one post. Everyone else's posts would wait.
- **Reading everything at read time:** Each session would fetch the lists of 200 followed accounts. That is 69,444 x 200 = 13.9 million reads per second at peak, which is 20 times the number of copies.
- **Feed cache:** 300 entries x 20 bytes = 6 KB per user. For 500 million users this is 3 TB, or 6 TB with two copies.
- **Post records:** 200M x 1 KB = 200 GB per day, or 73 TB per year before copies.

The first two numbers give the design. Copying alone fails for huge accounts, and reading alone is far too expensive for everyone else.

**API:**

```text
POST   /v1/posts                 {text, media_ids, audience}   Idempotency-Key  -> {post_id}
DELETE /v1/posts/{post_id}
PUT    /v1/follows/{user_id}     DELETE /v1/follows/{user_id}
PUT    /v1/posts/{post_id}/like  DELETE /v1/posts/{post_id}/like
GET    /v1/feed?limit=20&cursor=...   -> {items, next_cursor, order: "time" | "ranked"}
GET    /v1/feed/head                  -> {newest_id}          cheap check for new posts
POST   /v1/feed/events                what was on screen, for how long, hides
```

- `PUT` makes a repeated follow or like harmless.
- The reader's identity comes from the login token.
- The cursor is opaque to the client. Deep dive 4 shows what it holds.

**Data model:**

| Data | Key | Fields | Store |
|---|---|---|---|
| `post` | `post_id` | author_id, text, media_ids, audience, state, version, created_at | replicated database |
| `author_posts` | `author_id`, newest first | created_at, post_id | wide-column store, newest 50 cached |
| `following` | `follower_id, followee_id` | delivery mode, created_at | wide-column store |
| `followers` | (`followee_id`, bucket), `follower_id` | active flag | derived from `following` |
| `likes` | (`post_id`, bucket), `user_id` | created_at | wide-column store |
| `like_count` | `post_id, part` | count | cache with a periodic write |
| `feed_cache` | `user_id` | newest 300 of (created_at, post_id, author_id) | memory cache |
| `feed_session` | `session_id` | ordered post IDs, expires after 30 minutes | memory cache |

- The feed cache holds IDs and never the text. An edit or a like then changes one post record and no cached feed.
- The author ID in each entry lets a read drop unfollowed accounts without another lookup.
- Post IDs rise with time, and the ID breaks a tie between two posts from the same moment.

**Architecture:**

```text
WRITE
 client -> API -> Post service -> post + author_posts
                       | change log, after the commit
                       v
                 [Event log] -> [Delivery workers]
                                  |              |
                     normal account              very large account
                                  |              |
                  add the ID to each             change only the author's
                  active follower's cache        own recent list

READ
 client -> API -> Feed service
                    1. feed_cache of the reader
                    2. recent lists of large accounts they follow  (local memory)
                    3. merge by time, remove repeats
                    4. drop unfollowed, blocked, private and deleted posts
                    5. [ranking goes here later]
                    6. load 20 posts and like counts

 impressions and actions -> [Event log] -> training data and metrics
```

**Deep dives:**

**1. Work at write time or at read time**

| Approach | Good for | Problem |
|---|---|---|
| Copy when written | Reads are one cache lookup | One post can cause millions of writes |
| Gather when read | Writes are one insert | A reader who follows 1,000 accounts needs 1,000 lists |
| Both | Most accounts are copied, and huge ones are gathered | Two paths and a merge |

**Average cost:** The average cost does not decide where huge accounts belong, because the follower count cancels. Take an author with F active followers who writes p posts per day, and assume that one write costs the same as one read. Copying costs p x F writes per day. Gathering costs 4 x F reads per day, because each follower opens the feed 4 times. F cancels, so copying is cheaper when p is below 4. Our average user writes 0.4 posts per day, so copying wins by about 10 times.

So why treat huge accounts differently? There are two reasons.

- **The burst:** All F copies are due at once. The 72 seconds above is the real problem.
- **Sharing:** Millions of readers need the same short list, so each feed server can keep it in its own memory. The cost of gathering then almost disappears.

**2. Very large accounts**

- **Threshold:** I start at 100,000 active followers. Such a post needs 100,000 / 694,000 = 0.14 seconds of fleet capacity, so a few of them at once do no harm. I would raise or lower the number by watching the delay of the delivery queue.
- **Two limits:** An account changes to gathering at 100,000 and returns to copying below 80,000. One limit would make an account switch back and forth.
- **The change itself:** Readers start to gather an account's posts before the copying stops. A post may then arrive twice for a while, and the merge removes the repeat.
- **Memory:** If one million accounts are over the limit, their lists take 1M x 50 entries x 20 bytes = 1 GB. Each feed server holds all of them and fetches changes every 10 seconds. This fits the 30-second target.

**3. Delivery workers**

- The post service writes the post, and the database's change log feeds the event log. A crash between the two cannot lose the event.
- A worker splits the followers into groups of 5,000 and handles groups in parallel. A group may run twice, which is safe because the cache keeps one entry per post ID.
- People who were inactive for 14 days get no copies. This halves the writes.
- Accounts just below the limit get their own queue, so they cannot delay people with 50 followers.
- **Freshness:** An open app asks for `/feed/head` once a minute. 25 million open apps make about 417,000 small memory reads per second. The app then shows a "new posts" button, and the list does not jump while the person reads. The 10-second target is measured at the server, from the post to its place in the cached feed.

**4. Merge and paging**

The cursor is the last entry that the reader saw, and the next page starts strictly after it. New posts land above the cursor, so pages neither repeat nor skip. I ran this sketch against a simple sort on random inputs.

```python
import heapq

Entry = tuple[int, int, int]          # (created_at, post_id, author_id)

def feed_page(lists: list[list[Entry]], follows: set[int], hidden: set[int],
              cursor: Entry | None, limit: int) -> tuple[list[Entry], Entry | None]:
    """Return one page and the cursor for the next one. Each list has its newest entry first."""
    page: list[Entry] = []
    previous = None
    for entry in heapq.merge(*lists, reverse=True):
        if entry == previous or (cursor is not None and entry >= cursor):
            continue                  # a repeat, or already shown
        previous = entry
        _, post_id, author_id = entry
        if author_id in follows and post_id not in hidden:
            page.append(entry)
            if len(page) == limit:
                return page, entry
    return page, None
```

With k lists and n entries read, the merge costs O(n log k). The sketch reads from the top each time. The real service first jumps to the cursor with a binary search in each list.

A ranked feed has no natural position to continue from. The service saves the ranked IDs in `feed_session`, and the cursor holds the session ID and an index.

**5. Caches and correctness**

- **Unfollow:** The relation is deleted first. Every page checks the author against the reader's current follow set, which is about 200 IDs or 1.6 KB. A later job cleans the cached feed.
- **Delete, block and privacy:** The post record gets a new state and a higher version. Every page reads the current state in one batch. If this check fails, the post is hidden.
- **Old data written back:** A slow server could refill the cache with a post that was just deleted. The cache accepts a record only if its version is higher, and it keeps the deleted marker for an hour.
- **Returning users:** A person who was away has no current cached feed. The service reads the recent lists of the followed accounts in parallel, merges them and fills the cache. With 200 accounts this is a few batched reads. A reader who scrolls past the 300 cached entries gets older pages in the same way.
- **New follow:** A job adds that author's last 20 posts to the cached feed.
- **Own posts:** The service merges the reader's own recent posts, so nobody thinks that a post was lost.

**6. Likes and hot posts**

- The `likes` row has the post and the user in its key, so a second like changes nothing.
- The count is shown from memory and may be a few seconds old. A viral post would overload one counter, so the count is split into 64 parts for hot posts and added up every second.
- A hot post is also read very often. Each feed server keeps the text of hot posts for a few seconds. The state check still goes to the replicated cache.
- When a hot entry expires, one request refills it and the others wait for that result.

**7. Ranking, added last**

**What changes:**

| Part | Time order | With ranking |
|---|---|---|
| Delivery, caches, filters | As above | No change |
| Candidates | One page | Up to 500 recent posts per session |
| Paging | Position in time | Saved order for the session |
| New dependencies | None | Feature store, model servers, a log of what was shown |
| Fallback | Not needed | Time order |

**Framing:** For one reader and one candidate post, the model predicts several actions. The score is a weighted sum.

```text
score = w1*P(like) + w2*P(reply or share) + w3*P(reads for 10 s or more)
        - w4*P(hide) - w5*P(report)
```

The weights are a product decision, and I tune them with experiments. The probabilities must be calibrated, because the sum has no meaning when one of them is off by a factor of two.

**Labels:** Every post that was on screen gives one row with what the reader did. A post that never reached the screen has no label. The reader sees the top of the page more, so a like is partly a sign of position. I log the position and give it to the model in training, and I use one fixed value when serving. A random swap on 1% of sessions checks that this correction works.

**Features:**

| Group | Examples |
|---|---|
| Time | Age of the post, time since the last visit |
| Relation | Past likes, replies and visits between reader and author |
| Post | Smoothed action rates so far, media type, text and image embeddings |
| Reader | Recent actions, language, usual hours |
| Context | Device, connection speed |
| Safety | Scores from the content checks |

The service logs the values that it used. Training on those values prevents a difference between training and serving, and it keeps future information out of the features.

**Models:**

1. Time order is the first baseline. A rule such as "recent and from a close friend" is the second.
2. Boosted trees on about 50 features are the first learned model.
3. A light model then cuts 500 candidates to 100, and a multi-task network orders those 100.

At peak, the light model scores 69,444 x 500 = 35 million pairs per second, and the heavy one scores 6.9 million. At an assumed 100,000 heavy scores per second for one accelerator, this needs 70 accelerators, or about 116 at 60% use. Without the light step it would need about 350 before headroom.

**Latency budget at p95:**

| Step | Budget |
|---|---|
| Login check and routing | 15 ms |
| Cached feed and large-account lists, in parallel | 20 ms |
| Merge and filters | 10 ms |
| Features, in one batch | 25 ms |
| Light model | 15 ms |
| Heavy model | 50 ms |
| Variety and safety rules | 5 ms |
| Load posts and counts | 20 ms |
| Build the answer | 10 ms |
| **Total** | **170 ms, with 30 ms to spare** |

The sum of p95 values is only a planning figure, so traces must confirm it. The time-ordered feed skips the three model steps and needs about 80 ms.

**Offline tests:** I split the data by time. I check log loss and calibration for each action, AUC within one reader's session, and NDCG on the final order. For the light model, I measure how many of the heavy model's top 20 it keeps.

**Online tests:** The control group sees time order, or the current model later on. The main metrics are return visits over several weeks and sessions with a like or a reply. Guardrails are hides, reports, latency and the share of views that small accounts get. If 25% of daily users like or reply, finding a change of 0.5 points takes about 16 x 0.25 x 0.75 / 0.005^2 = 120,000 users in each group at 80% power. Friends influence each other, so I would also run a test on whole groups of connected users.

**Feedback loops:** The model learns from posts that it chose to show. I keep about 1% of slots for posts picked at random from the candidates. New authors get a small minimum of views, and a long-term group stays on time order so that slow effects can be seen.

**Safety and privacy:** Posts that break the rules are removed before ranking, so no score can bring them back. Borderline posts are lowered by a separate rule. At Apple I would also ask which signals may leave the device. A small model on the phone could reorder the last 100 posts with private signals, and the server would then never see them.

**Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| Copy for normal, gather for huge accounts | Bounded writes and fast reads | Two paths and a merge | A small product can gather for everyone |
| IDs in the cached feed | Cheap edits and deletes | One more lookup per page | I would keep it |
| Check follows and deletes at read time | Correct on the next page | About 10 ms per page | I would keep it |
| No copies for inactive users | Half the writes | The first visit after a break is slower | Return visits become common |
| Saved order per session | Stable pages and fewer model calls | Later pages can be 30 minutes old | The reader pulls to refresh |
| Ranking | Better use of a short visit | Accelerators, more data, feedback loops | Time order wins the experiment |

**Failure modes and monitoring:**

| Failure | Response |
|---|---|
| Ranking is slow or down | Return the same candidates in time order, and mark the answer |
| A feed cache node is lost | Read the second copy, then rebuild from the authors' lists at a limited rate |
| The delivery queue grows | Serve the smallest accounts first, and lower the limit for gathering for a while |
| The state check fails | Hide the affected posts. An old post is better than a leaked one. |
| Large-account lists are stale | Show the copied posts, and raise an alert at 60 seconds |
| A region is lost | Send readers to another region. Their feeds may miss the newest posts for a short time. |

**Signals to watch:**

- **Freshness:** I track the time from a post to its place in followers' feeds at p95, for small and very large accounts.
- **Read path:** I track latency per step at p50, p95 and p99, and the share of pages that fell back to time order.
- **Caches:** I track hit rates and the share of traffic that goes to the hottest keys.
- **Correctness:** A test account follows, posts, unfollows and deletes every few minutes, and then checks the feed.
- **Models:** I track calibration, missing features and score changes for each model version.

**Follow-ups:**

1. **Why not always copy at write time?** One post from the largest account would take the whole fleet for 72 seconds. Copies for people who never open the app are also wasted.
2. **Where is the limit?** I start at 100,000 active followers and defend it with the burst, which is 0.14 seconds of capacity. Queue delay then tells me whether to move it.
3. **What is in the cache?** It holds the newest 300 entries, each with a time, a post ID and an author ID. That is 6 KB per user.
4. **Unfollow or block:** The old entries stay in the cache for a while, but every page filters them out.
5. **Back after three weeks:** The service gathers the recent lists of the followed accounts, fills the cache and turns copying on again.
6. **A viral post:** The post record and its like counter get hot. Local copies, replicas and a split counter spread the load. The cached feeds are not affected.
7. **Stable pages:** In time order, the cursor is the last entry seen. With ranking, the order is saved for the session.
8. **What does ranking change?** It adds candidates, features, model servers and a log. Delivery, caches and filters stay the same.
9. **Labels:** They come from what readers did with posts on screen. They favor the top positions and the posts that the old model liked.
10. **Ranking is down:** The user sees the feed in time order and may not notice.
11. **Is ranking better?** An experiment against time order must show more return visits without more hides or reports. Clicks alone do not decide it.

**What a strong answer shows at each level:**

The report names no level, so these bars are this bank's own judgment.

- **ICT3:** The candidate draws the write path and the read path, explains both delivery choices, and stores IDs in the cached feed.
- **ICT4:** The candidate combines the two approaches with numbers, handles unfollows and deletes at read time, and keeps pages stable. Ranking arrives as a separate layer with labels, features and a fallback.
- **ICT5:** The candidate explains that follower count cancels in the average cost and that the burst is the real reason for a limit. The candidate plans the switch of an account between modes, finds the stale refill, and says how to prove that ranking helps.

**Mistakes to avoid:**

- Do not open with a neural network. The interviewer wanted the feed first.
- Do not name a follower limit without a reason.
- Do not delete a post from millions of cached feeds on the request path.
- Do not use page numbers, because new posts shift them.
- Do not treat posts that were never on screen as negative examples.
