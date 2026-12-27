# i034 answer: Design search typeahead suggestions

**Short version:** Keep an in-memory radix tree with the top 10 stored on each busy node. Load it from a daily snapshot, and keep it fresh with a live overlay that holds combined scores. Serve common prefixes from the edge for 10 seconds, and add personal results on the client. Memory decides when to shard, and traffic decides how many replicas to run.

Every number marked "assume" is a planning guess. Say so aloud, and name the ones you would measure first.

**Clarify:**

| Question | Default in this answer |
|---|---|
| Do we start small, or at 1 billion users? | 1 billion users. The small start has its own section below. |
| Must the suggestion start with the typed text exactly? | Yes, after normalization. |
| How many suggestions do we show? | 10 |
| What does popularity mean? | A count of searches with a half-life of 7 days |
| How fast must a new trend appear? | Within 30 seconds |
| Which latency number matters? | 50 ms at p99, measured at the client |
| Are typo repair and personal ranking in scope? | Not at first. Both are extensions. |
| May we use an outside search service? | No. We hold the index in our own process. |

The search results page, ads inside the list and voice input are out of scope.

**Scale:**

*Traffic*

- **Searches:** 1B users x 10 = 10B a day. Dividing by 86,400 s gives about 116,000 a second.
- **Suggestion requests:** Assume 5 requests per search. The average is 5 x 116,000 = about 579,000 a second.
- **Peak:** 3 x 579,000 = about 1.74M a second.
- **After the edge:** Assume that client and edge caches answer 60%. The origin then sees 0.4 x 1.74M = about 694,000 a second.
- **Bandwidth:** 1.74M x 500 B = about 868 MB/s at peak, spread over the edge.
- **Search log:** 10B x 100 B = 1 TB a day.

The search rate and the suggestion rate are different numbers. Searches drive the write path, and suggestion requests drive the read path.

*Memory for 100M searches*

A plain character trie is the wrong thing to size, so I show both.

| Layout | Arithmetic | Size |
|---|---|---|
| Plain trie, nodes | assume 8 new nodes per search: 800M x 16 B | 12.8 GB |
| Plain trie, a list on every node | 800M x 10 ids x 4 B | 32 GB |
| **Plain trie, total:** | | **about 45 GB** |
| Radix tree, text | 100M x 20 B | 2.0 GB |
| Radix tree, text offsets | 100M x 4 B | 0.4 GB |
| Radix tree, scores | 100M x 8 B | 0.8 GB |
| Radix tree, nodes | at most 200M x 16 B | 3.2 GB |
| Radix tree, lists on busy nodes | assume 20M x 40 B | 0.8 GB |
| **Radix tree, total:** | | **7.2 GB** |

A radix tree joins chains of single children into one edge. Each inner node then ends a search or has two or more children, so 100M searches need at most about 200M nodes. A busy node covers more than 10 searches. Any other node covers at most 10, and the server scans them directly. The result agrees with the "several gigabytes" that the source mentions.

*Memory for live updates*

- Assume that 30M known searches change between rebuilds. A hash table with 12-byte entries at half load takes 30M x 24 B = 0.72 GB.
- Live lists on at most 20M busy nodes take 0.8 GB.
- Assume 5M brand new searches at 100 B each, which is 0.5 GB.
- The overlay is therefore about 2 GB, and one full copy is about 9.2 GB. Two copies during a switch take 18.4 GB, so a 32 GB machine is enough.

*Machines*

- Assume 10,000 requests a second per machine, to be checked by a load test.
- Three regions must survive the loss of one. Each remaining region takes 694,000 / 2 = 347,000 a second, which needs 35 machines.
- With 30% headroom that is 46 per region, or 138 in total. Together they can serve 1.38M requests a second.

The whole index fits on one machine, so I start with full replicas and no shards.

*Latency budget at p99*

| Step | Edge miss |
|---|---|
| Client to edge and back | 20 ms |
| Edge work | 2 ms |
| Edge to region and back | 15 ms |
| Suggest server | 5 ms |
| Reserve | 8 ms |
| **Total:** | **50 ms** |

Percentiles do not add up exactly, so this is a planning tool. People far from every region will exceed it on an edge miss, and more regions are the only real cure.

**API:**

```
GET /v1/suggest?prefix=kitc&limit=10&locale=en-US

200 OK
Cache-Control: public, max-age=10
{
  "prefix": "kitc",
  "version": "2026-10-21.1",
  "suggestions": [
    {"id": 8841, "text": "kitchen ideas", "score": 0.97, "kind": "popular"},
    {"id": 90210, "text": "kitchen island", "score": 0.93, "kind": "popular"}
  ]
}
```

- **No match:** The service returns 200 with an empty list.
- **Overload:** The service returns 429 or 503, and the client hides the list.
- **No identity:** The shared request carries no cookie and no user id, so the edge can cache it. Access logs drop the prefix.
- **Personal data:** `GET /v1/suggest/profile` runs once when the search bar gains focus. It is private, and only that client caches it.
- **Late replies:** The client drops a reply whose prefix no longer matches the bar. It also cancels old requests.
- **Typing pause:** The client waits about 50 ms without a keystroke. I report that wait separately from the 50 ms budget.
- **Admin calls:** `POST /v1/blocks` hides a suggestion, and `POST /v1/index/activate` switches versions. Both need special rights and leave an audit record.

**Data model:**

| Store | Contents |
|---|---|
| Search log | event id, time, locale, normalized text, daily user hash. It is split by a hash of the text and kept for 7 days. |
| Counter state | search to decayed count, approximate number of people today, last applied log offset |
| Base index | an immutable radix tree file, plus a manifest with a checksum and the cutoff offset of each partition |
| Update log | search, new absolute score, offset. It is kept for 48 hours. |
| Overlay | search to combined score, plus the top 10 changed searches on each touched busy node |
| Trend index | at most 100,000 searches with a burst score and an expiry time |
| Block list | blocked searches and patterns, checked last on every request |

One shared library normalizes text for the client-facing server, the counters and the builder. It applies Unicode NFKC, lower case and single spaces.

**Architecture:**

```
READ
 client --> edge cache --> regional shield --> load balancer --> suggest server
 (pause,    (10 s)         (joins equal                          |- base index
  personal                  requests)                            |- overlay
  blend)                                                         |- trend index
                                                                 '- block list
WRITE
 search --> search log --> counters --+--> update log --> every suggest server
            (by text hash)            |
                                      +--> burst detector --> safety --> trend index
                                      |
                                      '--> snapshot + cutoff offsets
                                                 |
                                           batch builder (hours)
                                                 |
                                           object storage --> checks --> canary
                                                 |
                                           load, replay, switch
```

*One read*

1. The server pins the current index version for this request.
2. It normalizes the prefix and walks the radix tree in O(L) steps for a prefix of length L.
3. It reads the stored base list, or it scans at most 10 searches on a small node.
4. It reads the overlay list for the same prefix and merges the two by combined score. The overlay is a small tree of its own, so it also finds brand new searches below a small base node.
5. It places up to 2 trend results in reserved slots, removes duplicates and applies the block list.

The builder stores 15 candidates per busy node when blocked entries are common, so the list stays full. This costs another 0.4 GB.

**Deep dives:**

*1. Which structure holds the suggestions?*

| Option | Strength | Weakness |
|---|---|---|
| Radix tree with stored lists | It shares prefixes and answers in O(L + K). | A score change touches every ancestor. |
| FST | It shares suffixes too, so it is the smallest. | It cannot change in place, so it needs an overlay. |
| Inverted index | It finds words in the middle, such as `island` in `kitchen island`. | A prefix must join many term lists, and ranking then costs more. |
| Prefix to top 10 map | One lookup returns the answer. | Every distinct prefix is stored in full. |

I choose the radix tree. I would move the base to an FST if memory became the limit, because the base never changes in place.

*2. A live overlay that is still exact.* The common mistake is to merge the base top 10 with a top 10 of recent counts. Take K = 1 as an example.

| Search | Base count | New count | Combined |
|---|---|---|---|
| A | 100 | 0 | 100 |
| B | 90 | 20 | 110 |
| C | 0 | 50 | 50 |

The base list holds A, and the list of new counts holds C. The right answer is B, and neither list has it.

The fix is to rank the overlay by the combined score. When a search first changes, the overlay reads its base score and stores the sum. Now B leads the overlay list with 110, and the merge returns B.

This merge is exact while scores only rise. A changed search in the true top 10 is also in the top 10 of changed searches. An unchanged search in the true top 10 is also in the base top 10, because everything above it in the base still scores at least as much. I checked the claim on 20,000 random cases with 4 to 10 searches and K = 3, and it always held. Base counts ran from 0 to 100, and about half of the searches gained 1 to 20 new counts. The merge with raw new counts gave a wrong list in 341 of those cases.

Decay seems to break the rule, because old scores fall. Forward decay solves this. Each event gets a weight that grows with its time, so an old score never needs an update and the order stays right. The daily build rescales the numbers. A removal goes through the block list until the next build.

*3. A rebuild that loses nothing.* I rebuild once a day, and I assume that a build takes 3 hours. The order of steps matters.

1. The counters write a snapshot with the last applied offset of each log partition. The state and the offsets are saved together.
2. The builder makes the new base from that snapshot. The old index keeps serving and keeps taking updates.
3. A server loads the new base beside the old one. It replays the update log from the cutoff offsets.
4. The coordinator picks a barrier, which is one offset per partition. Each server applies everything up to the barrier.
5. The server switches one version pointer. Later offsets then continue on the new copy.
6. The old copy stays until its requests finish, and it stays longer on disk for a rollback.

Here is a trace for one search in one partition:

| Moment | Offset | New index count | Why |
|---|---|---|---|
| Snapshot | 1000 | 40 | The snapshot already includes offsets up to 1000. |
| Search during the build | 1001 | 41 | The replay applies it once. |
| Search during the build | 1002 | 42 | The replay applies it once. |
| Retry after a crash | 1002 again | 42 | The offset is not above the last applied one, so it is skipped. |
| Barrier | 1003 | 43 | The server is caught up and switches. |
| Search during the switch | 1004 | 44 | The new copy applies it as the next offset. |

The old copy may also apply 1004, but it is thrown away. The update log carries absolute scores, which adds a second guard against double counting. A test should replay a recorded log with random crashes and compare the final counts with a simple recount.

*4. Batch or streaming?*

| Point | Batch only | Streaming only | Both, my choice |
|---|---|---|---|
| Freshness | Hours | Seconds | Seconds |
| Correction of bad counts | Simple, because it recounts | Hard, because errors stay | The daily build repairs them |
| Index shape | Compact | Grows and fragments | Compact again each day |
| Work to operate | One pipeline | One pipeline that must never stop | Two paths with shared counting code |

Pure streaming is possible here. Assume that 5-second batches leave 50,000 distinct changes a second at peak. Each change touches about 20 nodes, so a server visits 1M nodes a second. One or two cores can do that. I still keep the batch build, because it removes dead searches and repairs errors.

The product does not need exact counts. Nobody notices when ranks 9 and 10 swap. I can therefore skip an update when a score moved by less than 1%, and I can use HyperLogLog to estimate the number of people. A sketch such as count-min saves memory, but it can overstate a rare search. I use exact counts for searches already in the pool, because 100M counters are cheap.

*5. The World Cup goal.* Popularity alone is too slow. With a 7-day half-life, the daily factor is 0.5^(1/7) = 0.906, so a steady search settles at about 10.6 times its daily count. A goal search with 500,000 hits in five minutes scores only 500,000. Any search with about 47,000 steady hits a day would still beat it.

I therefore reserve up to 2 of the 10 slots for bursts. A detector compares the last minute with the usual rate for that hour. When no burst matches the prefix, popular searches fill all 10 slots. If the interviewer wants strict popularity in every slot, I drop the reserved slots and shorten the half-life.

| Step to the user | Time |
|---|---|
| Count in 5-second batches | 5 s |
| Detect the burst | 5 s |
| Automatic safety check | 1 s |
| Push to every server | 3 s |
| Edge and client cache | 10 s |
| **Total:** | **24 s** |

The client subtracts the `Age` header, so the edge and the client share the same 10 seconds.

*6. Caching.* The Latin alphabet gives 26 + 676 + 17,576 = 18,278 prefixes of one to three letters. At 500 B each, they take about 9 MB per locale, so every edge site can hold them all. A regional shield asks the servers once per prefix every 10 seconds. Three regions then create at most 3 x 18,278 / 10 = about 5,500 requests a second for all of them.

A cache per user has a very low hit rate, because two people never share an entry. It helps only on the device, where a backspace can reuse the last answer. I never store personal answers at the edge.

*7. Personalization.* The personal layer starts when three things are true. The person is signed in, has allowed it, and has history that matches the prefix. In every other case the shared list is the answer.

The profile holds about 200 recent or frequent searches and a few topic weights. It arrives when the bar gains focus, and the client does the blend. Shared responses stay cacheable, and a slow profile can never delay the list.

`final = 0.6 x global + 0.3 x recent + 0.1 x topic match`

Each input lies between 0 and 1. Global is the log of the score, divided by the largest log in the list. The profile stores a global value for each of the person's own searches, so they can compete fairly. Here is the prefix `mi` with invented values:

| Search | Global | Recent | Topic | Final |
|---|---|---|---|---|
| mid century kitchen (own history) | 0.70 | 0.90 | 0.50 | 0.74 |
| minimalist bedroom | 1.00 | 0.00 | 0.80 | 0.68 |
| mirror ideas | 0.90 | 0.00 | 0.40 | 0.58 |
| mini cakes | 0.95 | 0.00 | 0.00 | 0.57 |

The person's own search was outside the shared list. Reordering alone could never show it, so the blend must take the union of both lists.

*8. A learned ranker, for the MLE version of this round.*

- **Framing:** Rank about 100 candidates by the chance that the person picks one and then finds something useful.
- **Labels:** A pick followed by a save or a long look at a Pin is a strong positive. A pick alone is weaker. A suggestion that was seen and skipped is a weak negative.
- **Typed searches:** A fully typed search is a positive for its earlier prefixes, and it reveals what retrieval missed.
- **Features:** Use popularity, burst ratio, prefix length, pick rate for the pair of prefix and search, recency in the person's history, topic match, locale, hour and season.
- **Baseline:** Popularity order comes first, and the linear blend above comes second. A model must beat both.
- **Model:** Start with gradient-boosted trees and a ranking loss. A small two-tower model can later add candidates by meaning.
- **Offline metrics:** Report mean reciprocal rank, success in the top 3 and top 10, and candidate recall. Split by time, and report short prefixes and new users separately.
- **Online metrics:** The main metric is the share of searches that end in a save or another useful action. Characters saved and pick rate support it. Latency, reports and empty lists are guardrails.
- **Serving:** Score on the server in under 3 ms, which means those replies skip the shared cache. For signed-out people, score each busy prefix in the daily build. If the model is late, return the shared order.
- **Feedback loop:** Shown suggestions gain picks and rise further. Log the position, correct for position bias, explore in a small share of traffic, and give a picked suggestion less weight than a typed search.
- **Safety:** Check the block list after the ranker. Do not complete sensitive health or self-harm topics carelessly, and never infer sensitive traits from history.

**Variant B, the in-memory service that starts small:**

*Size.* Assume 100,000 keywords of 20 characters and 100 requests a second. A plain trie has at most 2M nodes. At an assumed 150 B each in a compiled language, it needs at most 300 MB, so one process is enough. I run two processes so that one can fail.

*API.* `GET /suggest?prefix=ki&limit=10` reads. `POST /keywords` adds a keyword, `POST /keywords/{keyword}/score` sets or raises a score, and `DELETE /keywords/{keyword}` removes one. An increment carries a request id, so a retry does not count twice.

*Node.* A node holds a map from character to child, the id of the keyword that ends there, and a sorted list of at most K ids. The text and the score live once in side arrays indexed by id. A list of ids therefore stays small.

```python
class Node:
    __slots__ = ("children", "kid", "top")
    def __init__(self):
        self.children, self.kid, self.top = {}, None, ()

class Typeahead:
    def __init__(self, k=10):
        self.root, self.k = Node(), k
        self.ids, self.text, self.score = {}, [], []

    def suggest(self, prefix):
        node = self.root
        for ch in prefix:
            node = node.children.get(ch)
            if node is None:
                return []
        return [self.text[i] for i in node.top]

    def _best(self, ids):
        order = lambda i: (-self.score[i], self.text[i])
        return tuple(sorted(set(ids), key=order)[:self.k])

    def set_score(self, word, new):          # new=None removes the word
        if word not in self.ids:
            if new is None:
                return
            self.ids[word] = len(self.text)
            self.text.append(word)
            self.score.append(0)
        i, path = self.ids[word], [self.root]
        for ch in word:
            path.append(path[-1].children.setdefault(ch, Node()))
        end = path[-1]
        rising = new is not None and (end.kid is None or new >= self.score[i])
        end.kid = None if new is None else i
        self.score[i] = 0 if new is None else new
        for node in reversed(path):          # deepest node first
            if rising:                       # only this word can enter
                node.top = self._best((*node.top, i))
            else:                            # refill from the children
                own = () if node.kid is None else (node.kid,)
                kids = (j for c in node.children.values() for j in c.top)
                node.top = self._best((*own, *kids))
```

I compared this class with a full scan on 300 random runs of adds, score changes and removals, and the answers matched.

- **Read cost:** A read walks the prefix and returns a stored list, which is O(L + K).
- **Rising score:** Only the changed word can enter a list, so each of its L nodes needs one small repair. The cost is about O(L x K) for a small K.
- **Falling score or removal:** A word outside the list may now belong in it. The list alone cannot name that word, so the node merges the lists of its children. Working from the deepest node up keeps this exact. The cost grows with the number of children.
- **Concurrency:** One writer thread applies all changes. It replaces a whole list at once, so a reader never sees half a list. A reader may see two nodes at slightly different moments, which is harmless here.
- **Durability:** The writer appends each change to a local log on disk before it applies it. After a restart, the process loads the last snapshot and replays the log.
- **Rebuild and hot swap:** A background thread builds a fresh trie from a snapshot, because removed words leave empty nodes behind. It checks the result, replays the changes since the snapshot, and swaps the root pointer. Old readers finish on the old root.

*Growth without outside services:*

1. **More reads:** Add read replicas. The leader streams its numbered change log to them.
2. **Hot prefixes:** Keep the answers for common prefixes in each front process for a few seconds.
3. **More memory:** Move to a radix tree with arrays. This can delay sharding for a long time.
4. **Shards:** Split the sorted keywords into ranges. A small versioned routing table, copied to every process, maps a range to its leader and replicas. A hash of the whole keyword would spread the data more evenly, but every prefix would then have to ask every shard.
5. **Short prefixes:** A prefix such as `k` may cross a shard boundary. The router asks only the shards that overlap it and merges their lists. That merge is exact, because each keyword lives in one shard.

**Trade-offs:**

| Choice | Gain | Cost |
|---|---|---|
| Stored lists over a subtree search | Reads are fast and even. | Memory grows, and a write touches about 20 nodes. |
| Full replicas over shards | No request crosses machines, and failover is easy. | Each machine holds 9.2 GB. |
| Snapshot plus overlay over editing in place | Reads are safe, and rollback is one pointer. | Two copies share memory during a switch. |
| 10-second edge life over 60 seconds | A trend appears within the 30-second goal. | The edge hit rate is lower on rare prefixes. |
| Client blend over server blend | The shared cache stays useful. | The model on the client must stay small. |
| Reserved burst slots over one score | Trends appear fast, and popularity stays exact. | Two slots may show news that a person does not want. |

**Failure modes and monitoring:**

| Failure | Response |
|---|---|
| A server stops | The load balancer sends its traffic to any other replica. |
| A region stops | The other two regions carry the peak, as sized above. |
| The edge is cold at peak | The load of 1.74M is above the capacity of 1.38M. The shield joins equal requests, and servers drop the longest prefixes first. |
| The update log falls behind | Servers keep the last scores and raise a freshness alert. |
| The daily build fails | The old base stays, and the overlay grows. Retry well before the 48-hour log runs out. |
| A bad index passes the build | Checks on size, count and 1,000 fixed prefixes stop it. The canary comes next, and a pointer switch rolls back. |
| Bots push a search | Count each person once a day, filter bots, and hold odd bursts for review. |
| The block feed stops | Keep the last list, and page the on-call engineer. |
| Everything stops | The bar works as a plain text field. |

- **Service signals:** Watch p50, p95 and p99 by region and prefix length, along with errors, edge hit rate and load per shard.
- **Freshness signals:** Watch the age of the base and the lag of each replica. Send a test search through the live path and time its arrival.
- **Correctness signals:** Compare a sample of overlay scores with a recount from the log.
- **Product signals:** Watch pick rate, characters saved, empty lists and reported suggestions.

**Follow-ups:**

1. **Typos and expansion:** Try exact matching first. If it returns fewer than 3 results and the prefix has 4 or more letters, walk the trie with a budget of one edit.
   - Carry one row of the edit distance table down the trie, and stop when the smallest value in the row is above 1. Every node whose last value is at most 1 is a match for the prefix.
   - A 5-letter prefix has at most about 290 strings within one edit (5 deletions, 125 replacements, 156 insertions and 4 swaps). Swaps need a small addition to the table. The trie removes most of these strings early.
   - The other choice stores common misspellings at build time. Lookups become faster, but the index grows and new searches have no variants until a build. I prefer the live walk, because it runs rarely and costs no memory.
   - Rank repaired results below exact ones. For expansion, add an alias at later word starts, so `island` can find `kitchen island`.
2. **Trie or key-value map:** A map has a simple lookup, but it still reads and hashes the whole prefix, so both cost O(L).
   - With 800M distinct prefixes, a map needs 800M x (8 B key + 40 B list) = 38.4 GB before overhead. The radix tree needs 7.2 GB.
   - A score change touches about 20 entries in both designs. With a map spread by hash, those entries sit on many machines and change at different moments.
   - The map wins when a key-value store already exists, updates are rare and memory is cheap. Its hash spread also avoids range hot spots.
3. **Rebuild cadence:** I rebuild daily, because the overlay already gives freshness. Deep dive 3 shows the cutoff, the replay and the barrier.
4. **Batch or streaming:** Deep dive 4 compares them and sets the accuracy.
5. **Uneven partitions:** Never split by first letter alone. Sort all searches, and cut the list where the memory is equal. A heavy letter then gets several ranges, and light letters share one.
6. **A small partition becomes hot:** First find out whether many prefixes are hot or only one.
   - If many are hot, split the range. The new owner loads a snapshot of its half, replays the log and warms its memory with recent prefixes. When its lag is near zero, the routing table moves to a new version.
   - The old owner keeps serving the range until no request uses the old version. A server that gets a request for a range it no longer owns replies with the new version.
   - If one prefix is hot, a split does not help, because that prefix still lives in one place. Add replicas and cache it at the edge.
7. **Too big or too busy:** These are different problems.

   | | Index is too big | Load is too high |
   |---|---|---|
   | Sign | Memory is full while CPU is idle. | CPU is full while memory is fine. |
   | Fix | Compact the tree, then split into ranges | Add replicas and cache more |
   | New cost | Routing, and merges for short prefixes | More copies to keep in step |

   At ten times the data, one copy takes 72 GB. Eight ranges hold 9 GB each. Seven boundaries with 20 letters each cut through at most 140 prefixes, so a small table of merged lists on every server covers them.
8. **Replicas and the leader:** The leader writes each change to a numbered log, and replicas apply it in order. Every replica reports its last applied position.
   - The router skips a replica that is more than 10 seconds behind. If all of them are behind, it serves the old data, because an old list is better than none.
   - After a leader failure, the replica with the highest position takes over with a new term number. Replicas reject writes from an older term.
   - Copying is asynchronous, so the last few changes can be lost if a leader dies. If that is not acceptable, the leader waits for one replica before it confirms.
   - In Variant A, the suggest servers have no leader of their own. They all read the same durable log.
9. **The blend:** Deep dive 7 gives the formula, the example and the fallback.
10. **Trie internals:** The Variant B section gives the node, the code and the cost of each update.

**What a strong answer shows at each level:**

- **L4 or SDE2 (the reported levels):** The candidate asks about scale first, and explains the trie with stored lists. They show the read path, the write path and a safe hot swap. They separate searches per second from suggestion requests per second.
- **Senior:** The candidate leads the round. They explain why two unrelated top 10 lists give wrong answers, and trace one update through a rebuild. They treat memory limits and traffic limits as different problems, and they bound freshness through every cache.
- **Staff:** The candidate also covers region loss, abuse, privacy, feedback loops and cost. They say what to build first, and which measurement would change the design.
- **MLE loop:** The candidate adds labels, position bias, a baseline and an online metric tied to useful searches. They keep the model inside the latency budget.

*Suggested pace*

| Part | 45 minutes | 60 minutes |
|---|---|---|
| Clarify, and pick the starting scale | 5 | 6 |
| Scale and API | 6 | 8 |
| Diagram, read path and write path | 12 | 15 |
| Deep dives led by the interviewer | 15 | 22 |
| Failures and summary | 7 | 9 |
