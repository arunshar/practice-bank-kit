# s112 answer: Search autocomplete (typeahead)

**Short version:** Compute the best completions for each prefix offline, and keep them in memory on every serving machine. Add a small second index for trending queries, and check a denylist at read time. The main insight is that one locale fits in the memory of one machine, so the service needs replicas and does not need shards at first.

All traffic and size figures below are assumptions from question.md. The report gives no numbers. It asks only for low latency, so say each target aloud before you use it.

**Clarify:**

Ask these questions in the first five minutes, and state the default if the interviewer has no preference.

| Question | Default |
|---|---|
| Do we complete queries, or do we return results? | We complete whole queries. |
| Must the suggestion start with what the user typed? | Yes, after normalization. Spelling repair is a fallback. |
| How many suggestions do we show? | At most 10. |
| What does "best" mean? | Popular and recent, with an optional learned ranker later. |
| How fresh must the list be? | Daily for normal queries, and 5 minutes for trending ones. |
| How fast must it be? | 100 ms at p99 from the client, with 20 ms at p99 on the server. |
| Is it personal? | Only recent searches on the device, at first. |
| Which languages? | One locale first, with a separate index per locale later. |

Out of scope are the search engine itself, ads in the list, and voice input.

**Scale:**

*Reads*

- Searches are 100M users x 10 = 1B a day.
- Autocomplete requests are 1B x 6 = 6B a day.
- The average rate is 6B / 86,400 s = about 69,400 requests a second.
- The peak rate is 3 x 69,400 = about 208,000 requests a second.
- If the browser and edge caches answer half, the origin sees about 104,000 requests a second. The 50% hit rate is a guess to measure early.
- A response of about 500 bytes gives 208,000 x 500 B = 104 MB/s at peak, which is about 0.83 Gbit/s.

*Writes*

- The search log grows by 1B x 100 B = 100 GB a day.
- The event rate is about 11,600 a second on average and 35,000 a second at peak.

*Index memory for one locale*

| Part | Arithmetic | Size |
|---|---|---|
| Query text | 100M x 24 B | 2.4 GB |
| Text offsets, one per query | 100M x 4 B | 0.4 GB |
| Scores | 100M x 4 B | 0.4 GB |
| Radix tree nodes | at most 200M x 16 B | 3.2 GB |
| Stored top 10 lists | 20M busy nodes x 10 ids x 4 B | 0.8 GB |
| Total | | 7.2 GB |

A radix tree over 100M queries has at most about 200M nodes, because every inner node either ends a query or has at least two children. A 4-byte id is enough for 100M queries, and a 4-byte offset can address the 2.4 GB of text. The count of 20M busy nodes is an assumption, and a sample build would confirm it. During an update, the machine holds two versions, so it needs 14.4 GB. A machine with 32 GB is enough.

*Machines*

- Assume a safe rate of 10,000 requests a second for each machine, to be confirmed by a load test.
- Use three regions, and plan for the loss of one. Each remaining region then takes 104,000 / 2 = 52,000 requests a second.
- That needs 6 machines a region. With about 30% headroom it becomes 8, so the total is 24.

Traffic decides the number of machines here. Data size does not, and this observation drives the design.

**API:**

```
GET /v1/suggest?q=weat&locale=en-US&limit=10

200 OK
Cache-Control: public, max-age=60
{
  "prefix": "weat",
  "index_version": "2026-12-01.1",
  "suggestions": [
    {"id": 8841, "text": "weather today"},
    {"id": 1207, "text": "weather tomorrow"}
  ]
}
```

- **Errors:** A prefix with no match returns 200 with an empty list. Overload returns 429 or 503, and the client then hides the list.
- **Identity:** The request carries no user id and no cookies. This keeps the response shareable in a cache and limits what the logs reveal.
- **Sensitive text:** The typed text appears in the URL so that the edge can cache it. Access logs must therefore drop or shorten the `q` value. If policy forbids that text in URLs, use POST and give up edge caching.
- **Client pause:** The client waits for about 50 ms without a keystroke before it sends a request.
- **Client order:** The client cancels old requests and ignores any reply whose `prefix` differs from the box. Without this check, a slow reply for `we` can replace the list for `weat`.
- **Client cache:** The client keeps an answer until it is 60 seconds old, so a quick backspace needs no request. It counts the time already spent at the edge, which the `Age` header gives. The limit matters because a removed suggestion could otherwise stay in an open tab.
- **Internal calls:** `POST /v1/denylist` adds a blocked query or pattern. `POST /v1/index/activate` switches the index version. Both need special permission and an audit record.

**Data model:**

*Search event, kept in the log*

`event_id, time, locale, normalized_query, user_day_hash, source`

The `user_day_hash` changes its secret key every day. It supports counting different users inside one day and does not link a person across days. The privacy threshold must therefore be met within a single day. Adding daily counts would let one person who repeats a query on 50 days pass as 50 users.

*Query statistics, one row per locale and query*

`locale, normalized_query, display_text, decayed_score, max_daily_users, last_seen, safety_state`

*Serving index, an immutable file per locale and version*

- A sorted array of queries, so that every prefix equals one contiguous range.
- A radix tree whose nodes point to those ranges.
- A top 10 list of query ids on each node that covers more than 10 queries.
- A header with the version, a checksum and the normalization rules version.

*Trending index and denylist*

Both are small maps in memory. The trending index holds perhaps 100,000 queries, and each entry carries its full score.

*Normalization*

The offline job and the server must share one library. It applies Unicode normalization (NFKC), lower case, and single spaces. It keeps a trailing space, because `new ` and `new` have different intent. The display text keeps the common written form.

**Architecture:**

```
READ PATH
 browser --> edge cache --> load balancer --> suggest server
 (pause,     (60 s TTL)                       |- base index      (daily)
  cache,                                      |- trending index  (minutes)
  recents)                                    '- denylist        (seconds)

WRITE PATH
 search service --> event log --+--> daily batch job --> query statistics
                                |        |                     |
                                |        v                     v
                                |   safety filter ------> index builder
                                |                              |
                                |                        object storage
                                |                              |
                                |                     check, canary, activate
                                |                              v
                                |                        suggest servers
                                |
                                '--> stream job --> safety filter --> trending
                                     (windowed counts)               index push
```

*One read, step by step*

1. The server normalizes the prefix and walks the radix tree. The work grows with the prefix length L.
2. If the node has a stored list, the server reads it. Otherwise the range holds at most 10 queries, and the server scans them.
3. The server collects matching entries from the trending index.
4. The server merges both lists, removes duplicates and applies the denylist.
5. The server returns the best 10.

```python
def suggest(prefix, k=10):
    p = normalize(prefix)
    if not p:
        return []
    found = {q: s for q, s in base.top(p)}      # list or tiny range scan
    for q, s in trending.top(p):                # s is a full score
        found[q] = max(s, found.get(q, 0))
    allowed = [(s, q) for q, s in found.items() if not denylist.blocks(q)]
    allowed.sort(key=lambda t: (-t[0], t[1]))   # stable order on ties
    return [q for _, q in allowed[:k]]
```

A lookup costs O(L) for the walk plus a small constant merge. If the denylist removes entries, the list can be shorter than 10. The builder can store 15 candidates per node to leave a reserve, which adds 0.4 GB.

**Deep dives:**

*1. The lookup structure*

| Option | Strength | Weakness |
|---|---|---|
| SQL `LIKE 'we%'` with an index | It is simple and fine for a small product. | A short prefix matches millions of rows that must be ranked. |
| Trie without stored lists | It is small and easy to update. | A one-letter prefix visits a huge subtree. |
| Hash map from prefix to list | A lookup is one step. | It repeats many prefixes and uses much more memory. |
| Radix tree with stored lists | A lookup is fast and memory is moderate. | An update must change every ancestor. |

I choose the last option. Its weakness matters little, because the index is immutable and a batch job rebuilds it. The builder fills the lists from the bottom up. Each parent merges the lists of its children, adds its own query if it ends one, and keeps the best 10. This is correct because any other query in a parent's top 10 is also in the top 10 of the child that holds it.

The source tags this question with trie, so be ready to sketch the structure. The version below is a plain trie, and the radix tree is the same idea with single-child chains merged into one edge.

```python
from heapq import nsmallest

class Node:
    def __init__(self):
        self.kids = {}
        self.score = None      # set only when a query ends here
        self.top = []          # best k as (-score, query)

def build(scores, k=10):
    root = Node()
    for query, score in scores.items():
        node = root
        for ch in query:
            node = node.kids.setdefault(ch, Node())
        node.score = score
    fill(root, "", k)
    return root

def fill(node, text, k):       # depth is limited by the query length
    pool = [] if node.score is None else [(-node.score, text)]
    for ch, kid in node.kids.items():
        fill(kid, text + ch, k)
        pool += kid.top
    node.top = nsmallest(k, pool)

def lookup(root, prefix):
    node = root
    for ch in prefix:
        node = node.kids.get(ch)
        if node is None:
            return []
    return [query for _, query in node.top]
```

A lookup takes O(L + k) time for a prefix of length L. The real builder stores query ids in place of text, as the memory table assumes. It also caps the query length.

*2. The score*

Popularity should fade with time. I use a decayed count with a half-life of 7 days:

`score_today = 0.906 x score_yesterday + count_today`

The factor is 0.5^(1/7) = 0.906. A query with a steady 1,000 searches a day settles near 1,000 / (1 - 0.906), which is about 10,600. The job needs only yesterday's score and today's counts, so it does not reread old logs.

Each user counts at most once a day for each query. This rule reduces the effect of one person or one script.

*3. Trending queries*

A daily build cannot show an event that started ten minutes ago. A stream job therefore counts searches in 5-minute windows that advance every minute. It compares each count with the query's usual rate for that hour, and it promotes a query when the excess is large.

The trending entry must carry a full score, computed as the base score plus a boost for the excess. A bare window count would be compared with a decayed weekly score, and the two have different units. The entry expires after a few hours unless the stream job renews it.

The distinct user rule and the safety filter still apply. A promotion takes one minute for the window, about one minute for the filter and push, and up to 60 seconds for the edge cache. This stays inside the 5-minute goal.

*4. Safe index updates*

1. The builder writes a new versioned file and a checksum to object storage.
2. Automatic checks compare it with the current version. They look at the query count, the size, a set of fixed prefixes and the share of top lists that changed.
3. One canary machine loads the file and serves a small share of traffic.
4. Other machines download it in small groups. At 1 Gbit/s, 7.2 GB takes about 58 seconds.
5. Each machine loads the file beside the old one, warms it, and then swaps one pointer.
6. The old file stays for a fast rollback.

*5. Caching*

There are 26 + 676 + 17,576 = 18,278 possible prefixes of one to three letters in the basic Latin alphabet. At 500 bytes each, they need about 9 MB for a locale. These prefixes are common and change slowly, so the edge cache holds them well. Longer prefixes are more varied and usually reach the server.

The 60-second lifetime is a deliberate limit. The edge and the browser share it, because the browser subtracts the `Age` header. A removed suggestion therefore survives for at most 60 seconds after the servers get the denylist entry. The 2-minute goal holds even if a purge call fails. Without the `Age` rule, the two caches could add up to 120 seconds and miss the goal.

*6. A learned ranker*

This part is optional for a software engineering round. It matters if the interviewer moves toward machine learning.

- **Framing:** Given a prefix and a context, rank about 50 candidates by the chance that the user accepts each one.
- **Labels:** An accepted suggestion is a positive example. Suggestions shown above it are stronger negatives than those below, because the user probably saw them. If the user typed the full query, that query is also a positive example.
- **Features:** Use the decayed score, the trend ratio, the prefix length, the completion length, the hour, the locale and the past acceptance rate. The region is coarse, and no personal identity is used.
- **Baseline:** Rank by popularity alone, which is often called most popular completion. The new model must beat it.
- **Model:** Start with gradient-boosted trees and a ranking loss. They are fast on a CPU and easy to inspect.
- **Offline metrics:** Report mean reciprocal rank, hit rate in the top 3 and top 10, and results by prefix length and locale. Split the data by time to avoid leakage.
- **Online metrics:** Report keystrokes saved, acceptance rate, time to a successful search and later search success. Latency and reported suggestions are guardrails.
- **Serving:** Store 50 candidates for busy prefixes and score them on the server. Fall back to popularity when scoring takes more than 5 ms. For prefixes with no personal input, the batch job can score them in advance.
- **Feedback loops:** Shown suggestions get more clicks, so popularity feeds itself. Record the shown position, correct for position bias, and use a small exploration share. Count accepted suggestions with a lower weight than fully typed queries.
- **Safety:** The safety filter runs after the ranker, so a high score cannot restore a blocked query.

**Trade-offs:**

- **Precomputed lists or live ranking:** Precomputed lists give low and steady latency, but they are less fresh. The trending index repairs the most visible part of that loss.
- **Replicas or shards:** Full replicas avoid network calls between machines and make failover simple. They cost more memory, which is acceptable at 7.2 GB.
- **In-process index or shared Redis:** Redis is easier to update for each key. An in-process index removes a network call and one dependency from a very hot path.
- **Two update paths or one:** A batch path plus a stream path means two sets of counting code. One stream path is cleaner, but replay and correction become harder. I would share the counting library between the two.
- **Edge caching or personalization:** A shared response is easy to cache. Merging recent searches on the device gives useful personal results and leaves the shared cache intact.
- **Longer or shorter pause:** A longer pause saves traffic and makes the box feel slow. I would test values near 50 ms.
- **High or low privacy threshold:** A threshold of 50 users hides rare but useful queries. I accept that loss, because a shared list must never expose one person's search.

**Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| A suggest server stops | Capacity falls a little. | The load balancer removes it, and any replica can answer. |
| A region stops | Traffic moves to two regions. | Each region has capacity for half of the total. |
| The whole service stops | No list appears. | The search box works as a plain text field. |
| The daily build fails | Rankings become older. | Servers keep the last good version and raise an alert at 36 hours. |
| The new index is bad | Lists look wrong. | Checks and the canary stop it, and a pointer swap restores the old file. |
| The stream job falls behind | Trending queries are late or stale. | Entries expire on time, and the base index still answers. |
| The denylist feed stops | New removals do not arrive. | Servers keep the last copy and alert the on-call engineer. |
| An edge cache is cleared | Origin load can double to 208,000 requests a second. | Merge identical requests at the edge, shed long prefixes first, and add machines. |
| Bots repeat a query | A false trend appears. | Count users once, filter known bots, and require varied networks. |

The last cache row deserves attention in the interview. With 24 machines at 10,000 each, total capacity is 240,000 requests a second. The fleet survives a cold edge when all three regions are up. It does not survive a cold edge and a lost region together, so load shedding is required.

*What to watch*

- **Service health:** Watch request rate, error rate, and p50, p95 and p99 latency for each region and prefix length.
- **User experience:** Watch client latency, acceptance rate, keystrokes saved and the share of empty lists.
- **Data health:** Watch the age of the index, stream delay, query counts and top list changes for each build.
- **Safety:** Watch reported suggestions, denylist hits and the time from a removal request to its effect.

A useful end-to-end check adds a harmless test query to a private locale and measures how long it takes to appear and to disappear.

**Follow-ups:**

The source shows no follow-ups. These are practice additions, in the same order as question.md.

1. **Breaking news:** The stream job promotes the query with a full score, and deep dive 3 shows the time budget.
2. **Spelling mistakes:** Run the repair only when the exact prefix gives fewer than 3 results and has at least 4 letters. Search the radix tree with one allowed edit, and rank repaired matches below exact ones. Limit the number of visited nodes to protect latency.
3. **Personalization:** Keep recent searches on the device and merge them there. For deeper personalization, fetch a small user profile and rerank on the server, and accept that those replies cannot use the shared cache.
4. **Harmful suggestion:** Push the entry to the denylist on every server, purge the edge, and let the next build remove it for good. The 60-second cache lifetime covers a failed purge.
5. **Bots:** Count each user once a day, require many different users and networks, and hold sudden trends with unusual traffic patterns for review.
6. **Larger index:** Split by locale first, because a request names its locale. If one locale is still too large, split by ranges of the sorted query space and balance the ranges by measured traffic. Splitting by first letter alone gives uneven load. Prefixes that cross a range boundary use a small top index that is copied everywhere.
7. **Files and people inside a company:** Two users with the same prefix may be allowed to see different items, so a shared list can leak a private title. Keep a separate index for each company, and never cache a reply across users at the edge. Fetch more candidates than needed, check permissions on each one before returning it, and fetch again if too few remain. Recent and shared files make a strong first candidate source. When access is removed, the check at read time must see the change, because the index may be old. The 50-user threshold does not fit here, so permissions replace it.
8. **Learned ranker:** Deep dive 6 gives the plan. Run it in shadow mode first, and then compare it with popularity in an A/B test.

**What a strong answer shows at each level:**

The report gives no level, so the bands below are general guidance.

- **SDE:** The candidate defines the API, explains a trie with stored top lists, and separates the read path from log processing.
- **SDE II:** The candidate also shows the arithmetic, notices that one locale fits in memory, and chooses replicas. They handle caching, safe updates, late replies and the main failures with little prompting.
- **Senior:** The candidate leads the discussion. They fix the score units for trending queries, bound the removal time through every cache, plan for the loss of a region, and defend each choice against an alternative.
- **Principal:** The candidate also treats the system as a long-lived product. They cover feedback loops, privacy policy, abuse, several languages, ownership between teams and a staged launch with clear metrics.

*Suggested pace for 45 minutes*

| Minutes | Part |
|---|---|
| 0 to 5 | Clarify and fix the goals |
| 5 to 10 | Scale and API |
| 10 to 20 | Data model and architecture |
| 20 to 35 | Two deep dives: the index and freshness |
| 35 to 42 | Failures, safety and monitoring |
| 42 to 45 | Summary and next steps |
