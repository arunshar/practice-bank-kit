# a148 answer: Product search with filters at Amazon scale

**Short version:** The catalog, price and inventory services own the truth. Search keeps a denormalized copy of their data in a sharded inverted index. Changes flow through a versioned event stream, with a separate fast path for price and stock. Each query goes to every shard, which filters, counts and scores locally. The service then merges, reranks and checks live price and stock. Checkout always asks the owning services again.

**Plan for a short round:** Spend 3 minutes on questions, 3 on numbers, 7 on the diagram and data model, 10 on two deep dives and 2 on failures. The update path and the facet and paging behavior are the best two deep dives.

**Clarify:**

I ask these questions first and state a default for each one.

1. "Do you want a system design, or classes and code for the filters?" My default is the design, with a class sketch at the end.
2. "How many products, searches and updates should I plan for?" My defaults are 500 million SKUs, 1 billion searches per day and 160 million changes per day.
3. "How stale can price and stock be in the results?" My default is 60 seconds at p99, with a fresh check at purchase.
4. "Must facet counts be exact?" My default is exact for small result sets and approximate for very large ones.
5. "Is ranking in scope?" My default is to design the hook for it and describe one model briefly.

**Functional goals:** The system supports keyword search, filters, sorting, paging and facet counts. New filters must not need a new deployment of the search engine.

**Quality goals:** The p99 is 200 ms at the edge, and availability is 99.99%. Search should return a simpler page before it returns an error.

**Scale:**

All inputs are my assumptions, so I say them aloud and invite corrections.

| Quantity | Arithmetic | Result |
|---|---|---|
| Average queries | 1,000,000,000 / 86,400 s | about 12,000 per second |
| Peak queries | 12,000 x 5 | 60,000 per second |
| Peak queries after a 30% cache hit rate | 60,000 x 0.7 | 42,000 per second |
| Index size, one copy | 500M documents x 2 KB | 1 TB |
| Shards | 1 TB / 64 | about 16 GB and 7.8M documents each |
| Shard queries at peak | 42,000 x 64 | about 2.7M per second |
| CPU at 5 ms per shard query | 2.69M x 0.005 s | about 13,400 busy cores |
| Average updates | 160,000,000 / 86,400 s | about 1,850 per second |
| Peak updates | 1,850 x 10 | 18,500 per second, or about 290 per shard |
| Event log, 7 days | 160M x 1 KB x 7 days x 3 copies | about 3.4 TB |

**Fleet size:** I give each shard copy its own 64-core node. Six copies of 64 shards need 384 nodes, or 24,576 cores. The fleet is then 55% busy at peak. I place two copies in each of three zones. If one zone fails, 16,384 cores remain and they run at 82%. That is tight, so load shedding must work.

**Main lesson from the numbers:** Storage is small and fits in memory. The cost comes from fan-out, because each query touches all 64 shards. I must measure the 5 ms figure early, because the fleet size depends directly on it.

**Latency budget:**

| Step | p99 budget |
|---|---|
| Gateway and authentication | 10 ms |
| Query parsing | 15 ms |
| Shard retrieval and facets | 85 ms |
| Reranking | 45 ms |
| Live price and stock check | 25 ms |
| Assembly and slack | 20 ms |
| Total | 200 ms |

These p99 values do not strictly add up, so I treat the table as a planning limit and measure the total directly.

**API:**

```
GET /v1/search
    ?q=headphones
    &category=electronics
    &minPrice=50&maxPrice=200
    &brand=A&brand=B              repeated value means OR
    &filter=screen_size:gte:6     generic form for newer filters
    &sort=relevance|price_asc|price_desc|rating|newest
    &limit=48
    &cursor=<opaque token>
    &facets=brand,rating,price

200 OK
{
  "items":  [{"productId","skuId","title","price","currency","rating","inStock"}],
  "facets": {"brand": [{"value":"A","count":2,"selected":true}]},
  "total":  {"value": 10000, "relation": "at_least"},
  "nextCursor": "...",
  "degraded": ["personalization"]
}
```

- **Validation:** The service returns 400 for an unknown filter, a minimum above the maximum or a limit above 100. A silent drop of a bad filter would show wrong products.
- **Cursor:** The token holds the sort key of the last result scanned, the ID that breaks ties, a hash of the query and the index version. It is signed. If the query hash does not match, the service returns 400.
- **Total:** The exact total is costly and rarely useful. The service counts up to 10,000 and then says "at least".
- **Degraded:** This field names the features that were turned off, so clients and dashboards can see them.

**Data model:**

**Owners of the truth:** The catalog service owns text, category and attributes. The price service owns offers. The inventory service owns stock. Search owns nothing and can always be rebuilt.

**Search document, one per SKU:**

| Field group | Fields | Index structure | Change rate |
|---|---|---|---|
| Text | title, description, brand name | Inverted index with language analyzers | Low |
| Exact filters | brandId, categoryIds, fulfillment, attributes | Term postings | Low |
| Fast columns | price in cents, inStock, sellable | Updatable in-memory columns | Very high |
| Ranking signals | rating, reviewCount, popularityScore | Columns, refreshed in batches | Medium |
| Versions | catalogVersion, priceVersion, stockVersion | Stored | Every change |

- **SKU and product:** Filters must match one real SKU. A shopper who wants a red shirt under $20 must not match a product whose red shirt costs $40 and whose blue shirt costs $15. I therefore index SKUs and group them by product at query time. All SKUs of a product sit next to each other in the same shard, so grouping and counting stay local.
- **Category:** The document stores the IDs of the leaf category and all its ancestors. A filter on "Electronics" or on "Headphones" is then one term lookup.
- **Attributes:** New attributes go into one generic field as `name=value` terms, plus one generic numeric field. A registry holds the type, display name, allowed operators and categories of each attribute. This avoids adding thousands of columns to the index.
- **Price:** Price is an integer in the smallest currency unit, which avoids rounding errors.

**Merged document store:** A key-value table keyed by SKU holds the latest merged document. The indexer uses it to rebuild shards without calling the owning services.

**Architecture:**

```
WRITE PATH
 Catalog DB --+
 Price DB   --+-- outbox + CDC --> event stream (key = productId)
 Stock DB   --+                          |
                       +-----------------+------------------+
                       v                 v                  v
                content indexer    fast updater      removal channel
                       |          (price, stock)     (urgent delisting)
                merged doc store         |                  |
                       v                 v                  v
                +------------------------------+    blocklist held in
                | search shards 0..63          |    every query node
                | text segments + fast columns |            |
                +------------------------------+            |
                               ^                            |
READ PATH                      | fan-out to 64 shards       |
 Client -> CDN/gateway -> search API -> query service <-----+
            (throttle)        |              |
                        result cache    reranker -> live price/stock check
                                             |
                                        response, plus click and purchase logs
```

**One read:**

1. The gateway applies rate limits and sends the request to the nearest healthy region.
2. The query service normalizes the text, fixes spelling, adds synonyms and turns filters into a query tree.
3. It checks the result cache with the normalized query as the key.
4. On a miss, it sends the query to one copy of each shard. Each shard applies filters, scores text, groups SKUs by product and counts facets.
5. The service merges the shard results and reranks the top 500 products.
6. It reads live price and stock for the page, drops the items that no longer match and applies the blocklist.
7. It returns the page, the facets and a cursor.

**One write:**

1. The price service updates its row and an outbox row in the same transaction. Change data capture (CDC) then publishes the outbox row.
2. The stream is partitioned by product ID, so changes to one product stay in order.
3. The fast updater compares the event's price version with the stored one. It ignores the event if the version is not newer.
4. It writes the new price into the fast column in every shard copy. No text is reindexed.

**Deep dives:**

### 1. Frequent updates

Most search engines store text in immutable segments. An "update" to one field then deletes the old document and indexes the whole document again. In OpenSearch, a partial update also works this way inside the engine. At 18,500 changes per second, this creates heavy merge work and hurts query latency.

I split the document by change rate:

- **Slow path:** Text, category and attributes go through the content indexer into segments, which refresh about every 30 seconds.
- **Fast path:** Price, stock and the sellable flag live in memory columns that can be changed in place. At about 32 bytes per SKU, the columns take 500M x 32 B = 16 GB in total, or 250 MB per shard.

The cost is a custom engine feature. If the interviewer wants only managed parts, I would start with full reindexing in OpenSearch, measure the merge load and publish only stock changes that cross zero. A stock count that moves from 40 to 39 does not affect search.

**A price filter on a fast column:** The shard first uses postings to find the candidates, then checks the price column for each one. A category with 10 million SKUs gives about 156,000 candidates per shard. That is a short memory scan.

### 2. Consistency with the owners

- **One version per owner:** Three services write to the same document. A single document version would be wrong, because a new price event could make an older but unseen catalog event look stale. Each field group keeps the version from its own owner.
- **Duplicates and replays:** The stream may deliver an event twice. The version check makes the second one harmless.
- **Deletes:** A delete leaves a tombstone with its version, so a late update cannot bring the product back. The tombstone must live longer than the stream's retention time.
- **Lost updates:** The outbox closes the gap between the database commit and the publish step.
- **Repair:** A background job compares samples from the index with the owners every hour and republishes any difference. It reports the mismatch rate as a metric.
- **Purchase:** The cart and checkout read price and stock from the owners. The index never decides what a shopper pays.

### 3. Facets

- **Meaning:** The count for each brand must ignore the brand filter but respect all the others. The page can then show what happens if the shopper adds another brand. The shard keeps one match set for each selected facet with that facet's own filter removed.
- **Products, not SKUs:** The shard counts each product once per facet value. This is exact because all SKUs of a product share a shard.
- **Many values:** For the top 20 brands, each shard returns its top 100. The merged result can still miss a brand that is just below the cut on many shards, so I report the counts as approximate.
- **Very large sets:** Above a set number of matches, the shard counts a sample and scales it. The page shows a rounded number.
- **Extra cost:** Facets do not change between pages, so only page one computes them.

### 4. Sorting and paging

Offset paging is costly, because page 200 forces each shard to return 200 pages of results. A cursor lets each shard start after the last sort key.

- **Price, rating and newest:** The key is the sort value plus the product ID. The ID makes the order complete when prices tie. In a price sort, a product uses the price of its cheapest matching SKU when the order is ascending.
- **Relevance:** Reranking changes the order of the top 500, so the shard score cannot serve as a cursor. I store the 500 ranked IDs for 5 minutes and page through that list. I assume that 40,000 of the 60,000 peak requests per second are first pages sorted by relevance. At 8 bytes per ID, a list takes 4 KB, so the memory is 40,000 x 4 KB x 300 s = 48 GB. After 500 results, paging continues by shard score and skips the IDs already shown.
- **Changes during paging:** A price change can make a product appear twice or not at all. I accept this and let the client drop repeated IDs. A frozen snapshot for each shopper would cost much more.
- **Dropped items:** The cursor moves from the last item scanned, not the last item shown. If the live check removes an item, the next page does not repeat anything. The service fetches about 10% extra to fill the page.

### 5. Sharding and tail latency

I shard by a hash of the product ID. Data and load are even, and SKUs of one product stay together. The price is full fan-out. If each shard is slow 1% of the time, a query over 64 shards meets at least one slow shard 1 - 0.99^64 = 47% of the time.

- **Hedged requests:** If a shard does not answer by its p95 time, the service asks another copy. This adds about 5% load.
- **Partial results:** At the deadline, the service returns what it has and marks the response as degraded. It does not cache that response.
- **Two tiers:** I can place the most popular 10% of products in 8 shards and search them first. If half of the queries stop there, the shard queries fall from 2.69M to 42,000 x 8 + 21,000 x 56 = 1.51M per second, a cut of 44%. Price sorts and exact facets must still search both tiers.

### 6. Ranking

- **Stage one:** Each shard scores with a text formula (BM25) plus popularity. This is the baseline that any model must beat.
- **Stage two:** A gradient-boosted tree model reranks the top 500. Its features cover text match, historical click and purchase rates for the query and product, price, rating, delivery speed and shopper category interest.
- **Labels:** Purchases, cart adds and clicks give graded labels. Shoppers click high positions more often, so I correct for position with a small amount of randomized ranking traffic.
- **Offline check:** I use NDCG@10 on later days than the training data, plus human relevance ratings. I report rare queries separately.
- **Online check:** An A/B test measures purchases per search. Guardrails cover latency, returns, zero-result rate and seller exposure.
- **Feedback loop:** Popular items get more clicks and then rank higher. New products receive a small, limited share of exposure so that the system can learn about them.
- **Safety:** Removed and restricted products are filtered by rules after the model. The model never decides eligibility.

### 7. Caching

- **Result cache:** The key is marketplace, normalized query, sorted filters, sort order and index version. The value is the list of candidate IDs and facets. The TTL is 60 seconds.
- **No personal data:** Personal reranking happens after the cache, so shoppers share entries safely.
- **Live fields:** Price and stock are read after the cache. A cached list therefore never shows an old price.
- **Hot keys:** One request refreshes an expired popular entry while the others receive the old one for a few seconds.
- **Load of the live check:** At peak it reads 60,000 x 48 = 2.9M items per second. It uses batched reads against a replicated memory store that follows the price and stock stream.

### 8. If they want classes

This is the smallest sketch that shows how filters extend. Each filter knows how to test one document, and a new filter is a new entry or a new small class.

```python
from abc import ABC, abstractmethod
from collections import Counter
from dataclasses import dataclass

def as_values(v):                  # a field may hold one value, a list or nothing
    if v is None:
        return set()
    return set(v) if isinstance(v, (list, tuple, set)) else {v}

class Filter(ABC):
    field: str

    @abstractmethod
    def matches(self, doc: dict) -> bool: ...

@dataclass(frozen=True)
class TermFilter(Filter):          # brand, category, fulfillment
    field: str
    values: frozenset

    def matches(self, doc):
        return bool(self.values & as_values(doc.get(self.field)))

@dataclass(frozen=True)
class RangeFilter(Filter):         # price, rating
    field: str
    lo: float = float("-inf")
    hi: float = float("inf")

    def matches(self, doc):
        v = doc.get(self.field)
        return v is not None and self.lo <= v <= self.hi

class ProductIndex:
    def __init__(self):
        self.docs, self.postings = {}, {}

    def upsert(self, doc):
        self.delete(doc["skuId"])
        self.docs[doc["skuId"]] = dict(doc)     # a later change by the caller is not seen
        for word in set(doc["title"].lower().split()):
            self.postings.setdefault(word, set()).add(doc["skuId"])

    def delete(self, sku):
        old = self.docs.pop(sku, None)
        if old:
            for word in set(old["title"].lower().split()):
                self.postings[word].discard(sku)

    def _candidates(self, text):
        words = text.lower().split()
        if not words:
            return set(self.docs)
        return set.intersection(*(self.postings.get(w, set()) for w in words))

    def search(self, text, filters, sort_field, limit, after=None):
        if limit < 1:
            raise ValueError("limit must be at least 1")
        rows = []
        for sku in self._candidates(text):
            doc = self.docs[sku]
            key = (doc[sort_field], sku)       # the SKU breaks ties
            if all(f.matches(doc) for f in filters) and (after is None or key > after):
                rows.append((key, doc))
        rows.sort(key=lambda r: r[0])
        page = rows[:limit]
        cursor = page[-1][0] if len(rows) > limit else None
        return [d for _, d in page], cursor

    def facet(self, text, filters, field):
        others = [f for f in filters if f.field != field]   # ignore its own filter
        return Counter(v for s in self._candidates(text)
                       if all(f.matches(self.docs[s]) for f in others)
                       for v in as_values(self.docs[s].get(field)))
```

With C candidates and F filters, a search costs O(C x F + C log C) after the word sets are intersected. A heap of size `limit` lowers the sort to O(C log limit). The sketch returns SKUs, sorts only in ascending order, needs the sort field in every document and leaves out the grouping by product. I say these limits aloud.

**Trade-offs:**

| Choice | Alternative | Why I choose it | When I would switch |
|---|---|---|---|
| Separate search index | Query the catalog database | A database index does not handle text, many filters and facets together | A small catalog fits in one relational database |
| Shard by product hash | Shard by category | Load stays even and any query works | Most traffic is browsing inside one category |
| Fast columns for price and stock | Reindex the full document | It removes most of the merge work | Updates are rare, or only managed engines are allowed |
| Ancestor IDs in each document | Expand the category at query time | Reads are one lookup | The category tree changes every day |
| Eventual consistency | Write to the index inside the transaction | A search outage must not block a price change | I would not switch |
| Approximate facets on large sets | Exact counts | Shoppers do not use the difference between 48,112 and 48,000 | The filters serve an audit tool |
| Two full regions | One region with backups | A region failure does not stop sales | The business accepts hours of downtime |

**Failure modes and monitoring:**

| Failure | What the shopper sees | Response |
|---|---|---|
| One shard copy fails | Nothing | Requests move to another copy, and a new copy loads from a snapshot plus the stream |
| All copies of a shard fail | About 1/64 of products are missing | The service returns partial results and pages the on-call engineer |
| A zone fails | Slightly slower pages | The other zones carry the load at about 82% CPU |
| The indexer stops | Older text and categories | Queries continue. The stream holds 7 days of events, and the indexer catches up |
| The live price and stock check fails | Prices from the fast columns | A circuit breaker opens, and checkout still checks the truth |
| The reranker is slow | Simpler ordering | The service falls back to the stage-one score |
| A bad event breaks the indexer | One old product | The event goes to a dead-letter queue after a few retries |
| A bad index build | Wrong results for test traffic only | A small share of traffic tests the new build before the switch |

**Overload:** The gateway limits each client. As load rises, the service turns features off in this order: personal reranking, facets on large sets, the second index tier, then fresh results for popular queries. It rejects bots and scrapers before it rejects shoppers.

**Disaster recovery:** Two regions each build their own index from a replicated stream. A corrupt index in one region is therefore not copied to the other. Each region is sized for the full peak, so the total is 768 nodes. Traffic moves within 5 minutes. A cursor from the lost region restarts at page one.

**Full rebuild:** A new index is built next to the live one from the merged document store. At 100,000 documents per second, 500M documents take 5,000 seconds, or about 83 minutes. The build then replays the stream from its start time. An alias switch makes it live, and the old index stays ready for rollback.

**Metrics and alarms:**

- **Serving:** I track p50, p95 and p99 latency, error rate, degraded rate, cache hit rate and the slowest shard.
- **Freshness:** I track the time from the owner's commit to visibility in search, for each field group. The alarm fires when p99 is above 60 seconds. A test product whose price changes every minute checks the whole path.
- **Correctness:** I track the mismatch rate from the repair job, the share of items dropped by the live check and the dead-letter count.
- **Search quality:** I track zero-result rate, click-through rate, purchases per search and reformulated queries. I split these by marketplace and by common and rare queries.

**Follow-ups:**

1. **An item at $55 appears under $50:** The price changed after the shard matched it. The live check catches this case and drops the item. If the check is down, the page shows the column price and checkout corrects it. I would alarm on the drop rate, because a rise means that the index is falling behind.
2. **Urgent removal:** The policy team writes to a small separate channel. Every query node holds the blocklist in memory and applies it after the merge. The channel sends a heartbeat every second, and a node whose list is more than 5 seconds old leaves the load balancer. If most nodes are stale, the channel itself has failed. They then stay in service and page the on-call engineer, because removing them all would stop search. The normal delete then removes the product from the index.
3. **A subcategory with 5 million products moves:** The query service at once adds the moved subcategory to filters on the new parent and excludes it from filters on the old parent. Filters are therefore right immediately. A low-priority job then reindexes the documents. At 5,000 per second it takes 1,000 seconds, or about 17 minutes. The temporary mapping is removed afterwards.
4. **A new "screen size" filter:** The team registers the attribute with its type, unit and categories. The catalog feed starts sending it, and a backfill reindexes the affected categories. The API already accepts the generic filter form. The filter appears only when enough products have a value.
5. **Five times the normal traffic:** The fleet is planned for this peak and is tested before the event. Popular queries are loaded into the cache early. If load goes higher, the service follows the order in the overload section.
6. **Page 200:** Page 200 at 48 items is result 9,600. The cursor makes it possible, but few shoppers need it and scrapers do. I cap paging at about 10,000 results and suggest more filters.
7. **Wrong prices for two hours:** I stop the faulty updater. The live check already corrects the shown prices, because the price service is still right. Price filters and price sorts still use the bad column, so some matching products stay hidden until the repair ends. I fix the bug and republish current prices for the affected products from the owner. The bad records may hold valid versions, so the repair job must be allowed to overwrite an equal version.
8. **Semantic search:** I add an embedding for each product and a vector index on each shard. The service merges the keyword and vector candidates before reranking. Filters are the hard part, because a strict filter can remove most of the nearest vectors. The shard scans exactly when the filtered set is small. I launch only if rare queries improve in an A/B test.
9. **Classes for the filters:** I use the sketch in deep dive 8 and explain how a new filter fits in.

**What a strong answer shows at each level:**

- **L4:** The candidate draws a search index beside the database and explains an inverted index. The candidate supports filters and paging with some prompting.
- **L5:** The candidate gives numbers, a clean API and a CDC pipeline with version checks. The candidate explains facets, cursors, sharding and caching, and states that checkout checks the truth.
- **L6:** The candidate settles the "code or design" question early and leads the round. The candidate finds that fan-out drives the cost, splits fields by change rate and uses one version per owner. The candidate also plans rebuilds, urgent removals and overload behavior without being asked.
- **Principal:** The candidate ties each choice to shopper trust and cost. The candidate defines contracts with the catalog, price and inventory teams and plans the path from a managed engine to a custom one, with measurements that decide each step.

**Common misses:** Candidates often forget that a price can change after the match. They also use one version for three writers, use offset paging or count SKUs as products.

**Leadership Principles in this answer:** The freshness target and the live price check show Customer Obsession. The arithmetic and the repair job show Dive Deep. The two-tier estimate shows Frugality.
