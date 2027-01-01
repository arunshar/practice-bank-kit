# l060: Type-ahead suggestions, design answer

The source gives the P99 of 100 ms from end to end, hundreds of millions of phrases, updates within minutes, read replicas in several regions and one primary region for writes. Every other traffic, size and timing figure below is a planning assumption. State that aloud, and say which figures you would measure first.

**The picture to draw first:** The source expects this shape, so start with it and refine it later.

1. An in-memory trie is split into shards by the first few characters of the phrase, such as the first three.
2. Each node stores its own top list. A read walks to the node of the prefix and returns the stored list.
3. The service takes more than K candidates from the node and orders them again for the member with a light model.
4. A stream updates the lists in the primary region. Other regions receive snapshots and a log of changes, and they serve reads.

Then say this aloud: "A perfectly fresh list would make reads slower, and users would not notice the gain. I accept suggestions that are a few minutes old, so reads never wait for a write."

**Clarify:**

Ask these questions first, and state the default if the interviewer has no preference.

| Question | Default used here | Why it matters |
|---|---|---|
| The 100 ms is a P99 from end to end. Where does the clock start? | At the client, on a warm connection | The network takes a large part of the budget |
| What is K? | 10 on the web and 5 on a phone | It sets the response size, and the candidate count is larger than K |
| What do we complete? | Queries, titles, skills, companies and public people names | Each type has its own source and privacy rules |
| Is the order personal? | A shared list first, then a personal order from recent searches, role and region | Personal answers cannot use a shared response cache |
| How fresh must results be? | 5 minutes for rising phrases, 1 minute for blocks | This decides between a batch path and a streaming path |
| Do we match in the middle or repair typos? | Prefix first, both others as extensions | Each one enlarges the index or the lookup |

- **Functional goals:** Return the top 10 completions, rank them well, learn from selections and remove blocked phrases quickly.
- **Quality goals:** Meet 100 ms at p99 and 99.99% availability. Slightly old suggestions are acceptable, but slow ones are useless because the user has already typed more.

**Scale:**

- **Requests per day:** 100M searchers x 4 searches x 6 requests = 2.4B requests.
- **Average rate:** 2.4B / 86,400 s = about 28,000 requests per second.
- **Peak rate:** 3 x 28,000 = about 83,000, so plan for 100,000 per second worldwide.
- **Busiest region:** With three regions and a 50% share, it serves 50,000 per second. If it fails, each of the other two rises from 25,000 to 50,000. If a smaller region fails, its 25,000 must go to the other smaller region, because the busiest one is already full. With that routing rule, every region is sized for 50,000.
- **Bandwidth:** 100,000 x 1 KB per response = 100 MB/s. Bandwidth is not the constraint.
- **Phrase records:** 300M x (25 bytes of text + 16 bytes of metadata + 8 bytes of offset) = 14.7 GB.
- **Completions per prefix:** The corpus has at most 300M x 25 = 7.5B pairs of phrase and prefix. Assume prefix sharing leaves 8 new prefixes per phrase, which gives 2.4B prefixes. The average prefix therefore matches about 7.5B / 2.4B = 3 phrases. Most nodes need no stored list at all, and a few short prefixes match millions.
- **Plain trie, memory per node:** A compact node needs about 16 bytes for its character, its first child, its next sibling and its phrase ID. The stored list adds 4 bytes per entry.

  | Entries per node | Bytes per node | Total for 2.4B nodes |
  |---|---|---|
  | K = 5 | 16 + 20 = 36 | 86 GB |
  | K = 10 | 16 + 40 = 56 | 134 GB |
  | 100 candidates for a personal order | 16 + 400 = 416 | 998 GB |

  The first two sizes are fine on a few shards. The third one is too large to hold in memory cheaply, and the personal order needs it.
- **Bounded top lists:** Store a list only when a prefix matches more than 100 phrases. Each stored prefix uses up more than 100 of the 7.5B pairs, so there are fewer than 75M stored prefixes. At 408 bytes each (8-byte key + 400-byte list), the lists take at most 30.6 GB.
- **Total index:** 14.7 + 30.6 = about 45 GB before hash table overhead. With 8 shards, each one holds about 6 GB, or 12 GB while two versions are loaded.
- **Ranking compute:** Assume 1 ms of CPU to score 100 candidates. Then 50,000 requests per second keep 50 cores busy, or 125 cores at 40% utilization. That is 8 hosts with 16 cores each, plus spares.
- **Logs:** 2.4B x 200 bytes = 480 GB per day before compression.

The main lesson is that the index is modest in size once the lists are bounded. Tail latency, ranking quality and freshness are the hard parts.

**API:**

```text
GET /v1/suggest?q=data%20sc&k=10&surface=global&locale=en_US&seq=7
Authorization: member session

200 OK
Cache-Control: private, max-age=30
{
  "seq": 7,
  "request_id": "r-123",
  "index_version": "2026-12-23.1",
  "complete": false,
  "suggestions": [
    {"id": 8812, "text": "data scientist", "type": "TITLE"}
  ]
}

POST /v1/suggest/events
{"request_id": "r-123", "event": "SELECT", "id": 8812, "position": 1}

POST /internal/blocks
{"phrase_id": 8812, "reason": "POLICY"}
```

- **Member identity:** It comes from the session. The client never sends a member ID as a parameter.
- **Order of answers:** Each request carries a sequence number. The client drops any answer that is older than the text now in the box.
- **The `complete` flag:** It is true when the list holds every match for the prefix. The client can then filter that list locally for longer prefixes and skip the network call. The flag must be false whenever matches were cut off.
- **Logs:** Prefixes can hold names or private text. Access logs therefore drop the `q` value, and only the controlled event log keeps it for a short time.

**Data model:**

| Store | Key and value | Notes |
|---|---|---|
| Phrase records | phrase ID to text, type, locale, base score, flags | An immutable file sorted by text and mapped into memory |
| Top lists | prefix to 100 phrase IDs ordered by base score | Holds only prefixes with more than 100 matches |
| Delta overlay | phrase ID to new absolute score, plus a small prefix index | Kept in memory and fed by a stream |
| Block list | phrase ID or normalized text to reason | Checked last on every request |
| Member features | member ID to language, industry, recent queries | Key-value store with a short time to live for queries |
| Member connections | member ID to sorted names of connections | Serves people suggestions from the member's own network |
| Event log | request ID, prefix, shown items, positions, selection | Partitioned by day, with limited retention |

Phrase IDs follow the sorted order of the text. All matches for one prefix therefore have consecutive IDs, from `lo` to `hi - 1`. This property makes the rare-prefix case very cheap.

**Architecture:**

```text
 Client (typing pause, local cache, cancels old requests)
    |
    v
 Edge / gateway ----> Suggest service (stateless, one pool per region)
                         |        |          |           |
                shared candidate  |          |           |
                cache (prefix)    |          |           |
                         | miss   |          |           |
                         v        v          v           v
                     Index     Personal   Member     Block list
                     shards    sources    features   (in memory)
                     base+delta
                         \        |          /           |
                          v       v         v            |
                          Ranker (light model) ----------+--> top K

 Events --> Stream --> Regional counts --> Merge in the     --> Change log --> all regions
    |                                      primary region       ^              (read replicas)
    v                                                           |
 Event store --> Daily build --> Checked index files            |
                     |              |                           |
                     |              +--> regional copies --> index shards
                     +--> training data --> model registry --> Ranker
 Block tool --> Block topic (separate, high priority) --> all regions
```

The read path has six steps.

1. The gateway authenticates the member and applies a rate limit.
2. The service normalizes the prefix. It applies Unicode normalization, lowercases the text and collapses spaces. The daily build uses the same library, so both sides agree.
3. The service asks for shared candidates and personal candidates in parallel. Each call has its own deadline.
4. The service merges the candidates by phrase ID and removes duplicates.
5. The ranker scores at most about 150 candidates.
6. The block list check runs last, and then the service returns the top K.

**Deep dives:**

*1. Index lookup.* A trie with a stored top list at each node is the expected answer. It reaches a prefix of length L in O(L) steps and returns the list at once. Without the stored list, a one-letter prefix would need a walk over millions of phrases. At this size I keep the idea and change the layout. I use a sorted array for the phrases and a hash table for the busy prefixes. Together they give the same answers as a trie with stored top lists, and they need far less memory for 100 candidates.

```text
candidates(prefix):
    if prefix in top_lists:                 # more than 100 matches
        base = top_lists[prefix]
    else:                                   # 100 matches or fewer
        lo, hi = binary_search_range(phrases, prefix)
        base = ids from lo to hi - 1
    changed = overlay.lookup(prefix)
    merge base and changed by phrase ID, and let the overlay score win
    return the best 100
```

One shard holds 37.5M phrases, so each of the two binary searches needs about 26 comparisons. Even at 100 ns for each memory miss, the pair takes about 5 microseconds. A succinct trie or a finite state transducer is a good replacement if memory becomes tight.

*2. Building the lists.* The daily job sorts the phrases and scans them once. It keeps one bounded heap of size 100 for each prefix of the current phrase. When a prefix ends, its heap merges into the heap of the prefix that is one character shorter. The top 100 of a parent must lie within the top 100 lists of its children and its own exact phrase, so this merge is exact. The build can run in parallel over ranges of text.

*Updating the stored lists.* The source calls this the detail that matters most, so be ready to write it. One phrase changes the lists of its own prefixes only, so the update walks from the full phrase up to the root. I ran this Python version against a brute-force check on random updates.

```python
from bisect import insort
from heapq import nsmallest

class Node:
    __slots__ = ("children", "score", "top")
    def __init__(self):
        self.children = {}   # character -> Node
        self.score = None    # score of the phrase that ends here, if there is one
        self.top = []        # best K (-score, phrase) pairs below this node, sorted

class TopKTrie:
    def __init__(self, k):
        self.k, self.root = k, Node()

    def suggest(self, prefix):
        node = self.root
        for ch in prefix:
            node = node.children.get(ch)
            if node is None:
                return []
        return [phrase for _, phrase in node.top]

    def update(self, phrase, score):
        """Insert a phrase or replace its score."""
        path = [self.root]
        for ch in phrase:
            path.append(path[-1].children.setdefault(ch, Node()))
        fell = path[-1].score is not None and score < path[-1].score
        path[-1].score = score
        for depth in range(len(phrase), -1, -1):      # from the full phrase up to the root
            node = path[depth]
            rest = [e for e in node.top if e[1] != phrase]
            listed = len(rest) < len(node.top)
            if listed and fell and len(node.top) == self.k:
                # A phrase outside the list may now be better, so refill from the children.
                rest = [e for child in node.children.values() for e in child.top]
                if node.score is not None:
                    rest.append((-node.score, phrase[:depth]))
                node.top = nsmallest(self.k, rest)
                continue
            insort(rest, (-score, phrase))
            node.top = rest[:self.k]
            if not listed and len(rest) > self.k and rest[-1][1] == phrase:
                break                                 # it cannot enter a shorter prefix either
```

- **Score goes up, or the phrase is new:** Each node needs one insertion into a list of K entries. The walk stops early when the phrase does not enter a list, because it then cannot enter the list of any shorter prefix. The cost is O(L x K) for a phrase of length L, plus O(L) for the walk down.
- **Score goes down:** This is the hard case. A phrase outside the full list may now be better, so the node refills its list from the lists of its children. They were updated first, so the result is exact. With at most B children per node, the refill costs O(B x K x log K) for each affected node.
- **Readers:** A writer builds the new list and then replaces the reference in one step. A reader sees the old list or the new one and never a half-written one.
- **Batches:** I collect changes for about one minute and apply them together, because one busy phrase can change many times. In the sorted-array layout, the same work happens in the overlay. That layout is exact for rising scores. When a listed phrase falls, phrase number 101 is not in the stored list, so the answer can miss it until the next daily build.

*3. Sharding.* The source suggests the first few characters, such as three, as the shard key. This keeps all phrases of one prefix together, so a request normally needs one shard and does not wait for the slowest of 8 servers. Equal numbers of three-character groups would give uneven shards, because far more phrases start with `sof` than with `xzq`. So I split the sorted text into 8 ranges with equal load, and a boundary may fall inside a heavy group.

A short prefix such as `s` may cross a boundary. With 7 boundaries and about 25 characters in a boundary phrase, at most about 175 prefixes cross one. A small head table on every suggest server holds their merged lists. It can also hold every prefix of one or two characters, because 37 common characters give only 37 + 37 x 37 = 1,406 of them. Hashing phrases across shards would balance load better, but every request would then contact all 8 shards.

*4. Caching.*

- **Client:** It keeps answers for 30 seconds, which makes backspace instant.
- **Shared candidates:** The key is prefix, locale, surface and index version. The value holds candidates before personal ranking, so members can share it safely. The lifetime is 60 seconds.
- **Personal answers:** Only the member's own client caches them. A content delivery network must never store them.
- **Hot keys:** Short prefixes live in process memory on each server. When an entry expires, one request refreshes it while the others use the old value.
- **Late checks:** The overlay sits below this cache, so an update can wait up to 60 seconds more. The block list is applied after the shared cache, so a block skips that wait. A client can still show its own copy for 30 seconds. The block feed therefore has 30 seconds to reach every server, which keeps the total within 1 minute.

*5. Ranking model.* The shared list supplies recall, and a light model sets the order.

- **Framing:** Given a prefix, a member and a context, predict which candidate leads to a useful search. This is a learning-to-rank problem over about 150 candidates.
- **Labels:** The strong positive is a selection followed by an engaged result, such as a profile or job that was opened and read. A selection alone is a weaker positive. A candidate that was shown and skipped is a weak negative.
- **Typed queries:** When a member ignores the list and types a full query, that query is a positive for its earlier prefixes. It also reveals phrases that retrieval missed.
- **Bias:** Items at the top get more selections because of their position. I estimate how often each position is examined from a small randomized swap of neighboring items, and I weight selections by the inverse.
- **Sampling:** I keep one random prefix from each search session, because neighboring keystrokes give nearly the same example. I split train and test data by time.
- **Features:** The source names recent searches, role and region as the personal signals. I use the match with recent queries, popularity of the phrase among people with the same role, and popularity in the member's region and industry. Shared features are decayed popularity, prefix length, selection rate for this prefix and phrase, and entity type.
- **Baseline:** Order by decayed popularity. A model that does not beat this baseline does not ship.
- **Model:** Use gradient-boosted trees with a pairwise ranking loss. They are fast on a CPU and handle mixed features.
- **Two-tower alternative:** One network turns the member into a vector, and another turns each phrase into a vector. The dot product is the personal score. Phrase vectors are computed in the daily build, and the member vector is refreshed after a search, so 100 candidates need only 100 dot products. I would feed this score into the trees as one more feature.
- **Approximate nearest neighbor search:** The same vectors can also find candidates that the prefix list missed. The search returns the phrases closest to the member vector, and the service keeps those that match the prefix. Most neighbors do not match a given prefix, so this helps as an extra source for short prefixes only. It is also large. At 64 bytes per vector and 128 bytes of graph links per phrase, 300M phrases need 19.2 + 38.4 = 57.6 GB, which is more than the 45 GB index. I would name it, give this cost, and add it only after an online test.
- **Offline metrics:** Use mean reciprocal rank and success at 10, split by prefix length, locale and new members. Measure retrieval recall at 100 separately.
- **Online metrics:** The main metric is the share of search sessions that end in an engaged result. Selection rate and characters saved support it. Latency, reports of bad suggestions and searches with no results are guardrails.
- **Feedback loop:** Shown phrases gather clicks and rise further. A small exploration slot, impression-corrected rates and signals from fully typed queries reduce this effect.
- **Safety:** Block unsafe phrases at build time and again at serving time. Require a minimum number of distinct members before a typed query becomes a shared suggestion, so one person's private text cannot leak. Do not use protected traits as features, and audit completions of people names.

*6. Client behavior.* The client waits about 100 ms after a keystroke, cancels the previous request and keeps the connection open. The typing pause happens before the request, so I report it separately from the 100 ms service target.

**Trade-offs:**

| Choice | Gain | Cost | When I would switch |
|---|---|---|---|
| Stored top 100 for busy prefixes | Fast and predictable lookup | Extra memory and a build step | A small corpus could be scanned live |
| Sorted array and hash table over a pointer trie | Compact, simple to map from disk | Hard to update in place, so it needs an overlay | Heavy live updates favor a mutable trie |
| Range shards | One shard per request | Uneven load, needs a head table | Hash shards suit an index that needs full scans |
| 8 shards over a full copy on each host | Fast loads and room to grow | One more network hop | A full 45 GB copy per host is reasonable if growth is slow |
| Light tree model | Low CPU cost | Weak grasp of text meaning | Add the two-tower score if it wins an online test in budget |
| Eventual consistency across regions | Local reads and high availability | Suggestions can be a few minutes old, and orders may differ briefly | I would not switch for scores. Blocks already use a faster path |
| One primary region for writes | One order of changes and no write conflicts | Updates stop while the primary region is down | Several writers would only help if updates had to survive that outage |

**Failure modes and monitoring:**

| Failure | Response |
|---|---|
| Personal source or feature store is slow | Stop waiting at its deadline and rank with shared features only |
| Ranker fails | Return candidates in base score order |
| Index replica fails | The router uses one of the other two replicas of that shard |
| Whole region fails | Traffic moves to other regions, which are sized for it |
| Delta stream falls behind | Serve the base index and raise a freshness alert |
| Primary region fails | Reads continue from the last state in every region. A second region takes over the merge and continues from the last log position |
| Bad index build | Checks stop the release, and servers keep the previous version for a quick rollback |
| Bots inflate a phrase | Count distinct members, cap each member's weight and filter abusive traffic |
| Block feed is unreachable | Serve the last known list and page the on-call engineer when its age passes 30 seconds |
| Everything fails | Show an empty list, and let the user submit the plain query |

- **Release checks:** Compare phrase count, list count and size with the previous build. Replay a fixed set of prefixes and stop if recall or overlap moves past a limit. Load one canary replica first.
- **Latency signals:** Track p50, p99 and p99.9 by region, stage, shard and prefix length. Averages hide the short, busy prefixes.
- **Quality signals:** Track selection rate, empty answer rate, fallback rate and score drift.
- **Freshness signals:** Publish a test phrase through the delta path and a test block through the block path. Measure how long each one takes to reach every region.

**Follow-ups:**

*1. Personalization.* The expected answer is a second step. The index returns 100 shared candidates, and a light model orders them again with the member's recent searches, role and region. Gradient-boosted trees or a two-tower score both fit, as deep dive 5 explains. That step runs after the shared cache, so the cache stays useful for everyone.

Reordering the shared list is not enough for people names. A colleague with a rare name may never enter the shared top 100, so no ranker can recover that name. I add personal candidate sources that run beside the shared lookup. They cover recent queries and the names of the member's connections. Both lists are small, so a binary search over a sorted list is enough.

The ranker then sees both sets with member features. New members have little history, so they fall back to locale and popularity. Members can clear their history, and that deletion must reach the feature store, the caches and later training data. Private profile names must respect visibility settings at request time.

*2. Freshness across regions.* The usual answer has two parts. Each region keeps a snapshot of the top lists, and an asynchronous log ships the later changes. Each region counts events locally in one-minute windows and sends the counts to a merge in the primary region. Only the primary region writes the log. The merge publishes the new absolute score of each changed phrase, and every other region applies the log to its read replicas. An absolute score is safe to receive twice, while an increment would be counted twice. Each message also has a version, so a late message cannot replace a newer score.

Each daily index records the stream position it already includes. After a server loads a new base, it drops older overlay entries and replays only what came later. This step prevents double counting and lost updates. If 1M phrases change in a day, their prefix index needs at most 1M x 25 x 8 bytes = 200 MB, so the overlay fits in memory.

Decay needs care, because every score falls with time. I weight each new event by a factor that grows with its timestamp. The relative order of old scores then stays fixed, and only phrases with new events need an update. The daily build rescales the numbers.

If the merge in the primary region is cut off, each region keeps serving its last state. Blocks travel on a separate topic, so a backlog of score updates cannot delay them.

*3. Tail latency at hundreds of millions of phrases.* This is the budget.

| Stage | p99 budget |
|---|---|
| Network round trip on a warm connection | 40 ms |
| Gateway and authentication | 10 ms |
| Candidates and features, fetched in parallel | 15 ms |
| Ranking | 10 ms |
| Block check and response encoding | 5 ms |
| Reserve | 20 ms |
| **Total:** | **100 ms** |

Stage p99 values do not add up to the exact total p99. The table is a planning tool, and the real check is an end-to-end measurement.

- **Bounded work:** Every prefix yields at most 100 shared candidates. The size of the corpus therefore barely affects request time.
- **Little fan-out:** If one request waited for 8 shards that are each slow 1% of the time, about 1 - 0.99^8 = 7.7% of requests would hit a slow shard. This assumes independent delays. Range sharding avoids the problem.
- **Second tries:** If a replica does not answer within its usual p95 time, send one copy to another replica and take the first answer. About 5% of requests reach that point in normal times. Cap the copies near that share so they cannot deepen an overload.
- **Memory:** Load and touch a new index file before it takes traffic, because page faults cause slow requests. Keep the hot path free of long garbage collection pauses.
- **Overload:** Pass deadlines to every call and drop work that is already late. Skip personal ranking first, because a shared list on time is better than a personal list too late.

*4. Updates to the stored lists.* The code and the two cases are in the deep dives, after the daily build. A rising score is a cheap insertion on the path to the root. A falling score may need a refill from the children.

*5. Capacity numbers.* The average phrase has 25 bytes, and the average prefix has about 3 completions. A plain trie needs about 86 GB for K = 5 and 134 GB for K = 10. With 100 candidates for every node it would need about 1 TB, so I store lists only for prefixes with more than 100 matches. The whole index is then about 45 GB.

*6. Consistency.* Strong consistency would make every write wait for a distant region, and nobody notices that a suggestion is two minutes old. I therefore ship the log asynchronously and accept small differences between regions. Blocked content is the exception. It has its own topic and a deadline of 1 minute.

*7. Likely extra questions.*

- **Matches inside a phrase:** Add an alias for each later word start, so `engineer` finds `software engineer`. With three words per phrase, the index has about three times as many entries.
- **Typos:** Try an edit distance of 1 only when the prefix has at least 4 characters and too few matches. Rank repaired results below exact ones.
- **Link to the coding round:** The keypad question (l001) can lead into this design, because its dictionary form also uses a trie.
- **Other languages:** Build one index per locale group. Chinese and Japanese also need keys for the phonetic input that people type.

**What a strong answer shows at each level:**

- **Mid level:** The candidate explains prefix lookup and stored top lists, draws a working read path and uses a cache. The arithmetic is present with some help.
- **Senior:** The candidate drives the round. The answer bounds the memory, splits the latency budget, joins a daily build with a delta path and names a fallback for each dependency. It also covers how events become ranking signals.
- **Staff:** The candidate goes beyond one service. The answer covers several regions, failover capacity, index release safety, privacy limits on shared suggestions and feedback loops. It separates recall problems from ranking problems, and it says what to build first and what evidence would change the design.

**Time plan for 60 minutes:** Spend 8 minutes on questions and scale, 5 on the API and data, 12 on the main diagram, 25 on deep dives and follow-ups, and 10 on failures and a summary.
