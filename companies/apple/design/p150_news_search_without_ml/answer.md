# p150: Design answer

**The answer in five sentences:** Build an inverted index with a proven engine and split it by article. Each shard scores its articles with a transparent sum of text match, recency, publisher authority and category match. A broker merges the shard lists, folds copies of the same story into one entry and returns ten results. A change log feeds the index, so a new article is searchable in less than three minutes. Every search, every shown result and every click is logged from the first day, because that log becomes the training data for the ranker that replaces the hand-set weights.

**How to spend the time:** Plan for 45 minutes. Use 5 on questions, 5 on scale, 10 on the diagram and data model, 15 on ranking, 5 on freshness and 5 on the path to machine learning. Ranking is the center of this question, so do not spend the time on feed parsing.

## **Clarify:**

| Question | Default used here | Why it matters |
|---|---|---|
| What counts as "no model"? | Rules, word lists and hand-set weights are fine | It decides whether tuning on a labeled set is allowed |
| Does freshness count from publication or from arrival? | From arrival for slow feeds, from publication for push partners | We cannot index a story before we receive it |
| Must all query words match? | Yes at first, then relax if there are few results | It trades precision against empty pages |
| Is every article public? | Yes | Access rules would add a filter per user |
| Do we need an exact result count? | No | An exact count blocks early stopping |
| Do we have people who can judge results? | Yes, a few editors | They replace clicks before launch |

Say this early: the storage is small. The hard parts are ranking without feedback, and freshness.

## **Scale:**

The traffic and size figures come from the question. The CPU and cache figures are my estimates, and a load test must confirm them.

| Quantity | Arithmetic | Result |
|---|---|---|
| Active articles | 5M per year x 2 years | 10 million |
| Raw text | 10M x about 6 KB | 60 GB |
| Index with positions | 40% to 80% of 60 GB | 24 to 48 GB, plan for 40 GB |
| Average intake | 5M / 31.5M seconds | about 0.16 per second |
| Burst intake | 50 per second x 6 KB | 300 KB/s |
| Average queries | 50M x 2 / 86,400 s | about 1,160 per second |
| Peak queries | given | 5,000 per second |
| Shard size | 40 GB / 10 shards | 4 GB and 1 million articles |
| Shard calls at peak | 5,000 x 10 | 50,000 per second |

**CPU:** Assume 5 ms of CPU for one query on one shard.

- Without a cache, the peak needs 5,000 x 10 x 5 ms = 250 busy cores.
- If the result cache answers 40% of queries, the index sees 3,000 per second and needs 150 busy cores.
- I plan 300 cores: 10 shards x 3 replicas x 10 cores each.
- The normal peak load is then 150 / 300 = 50%. It rises to 75% if one of the three replicas of every shard is lost.
- With an empty cache the load is 250 / 300 = 83%. An empty cache and a lost replica together are more than the fleet can carry, so the gateway must shed load in that case.

**Conclusion:** The whole index fits in the memory of a few machines. We shard for latency and failure isolation. Intake is tiny, so frequent index refreshes are cheap.

## **API:**

```text
GET /v1/search?q=tesla+earnings&time=past_week&category=business
              &language=en&region=US&limit=10&cursor=<opaque>

200 OK
{
  "search_id": "s_81f...",
  "results": [
    { "article_id": "...", "title": "...", "summary": "...", "publisher": "...",
      "published_at": "...", "other_sources": 12 }
  ],
  "next_cursor": "...",
  "partial": false
}

POST /v1/search/events      { search_id, type: shown | opened, article_id, position, ms }
POST /internal/index        { article_id, version, op: upsert | delete }
```

- `search_id` connects clicks with the results that were shown.
- `other_sources` counts the copies of the same story.
- `partial` is true when a shard did not answer in time.
- The internal call carries a version, so a late or repeated message cannot bring back old text.

## **Data model:**

**Article (source of truth):** PostgreSQL holds the metadata, and object storage holds the body.

```text
article_id | version | status (live, retracted) | publisher_id | title | summary
language | region | categories[] | tags[] | published_at | received_at
story_id (group of near copies) | body_ref
```

**Publisher:** `publisher_id`, `authority` from 0 to 1, `feed_type` (push or poll), `poll_interval` and `blocked`.

**Index entry for one term:**

```text
term -> document count
        [ article, {title: (count, positions), body: (count, positions), tags: yes/no}, ... ]
```

Store the count for each field separately. A single count with a flag for "appears in the title" cannot give a separate title score and body score. The index also stores the length of each field.

**Columns beside the index, read while scoring:** `published_at`, `authority`, `categories`, `language`, `region`, `story_id` and `clickbait_flags`.

**Ranking settings:** One versioned record holds all weights, half-lives and word lists. Every log line names the version that it used.

## **Architecture:**

```text
 INTAKE
 push feeds --> receiver --+
 RSS / Atom --> poller  ---+--> normalize --> find near copies --> article store
 editors    ---------------+    (text, language,                   (PostgreSQL + objects)
                                 time, category)                          |
                                                                   change log (Kafka)
                                                                          |
                                                                     indexer workers
                                                                          |
 SEARCH                                                                   v
 app -> gateway -> search API -> broker ==== fan out ====> 10 shards x 3 replicas
                     |   ^         |                        filter, match, score
                     v   |         v
               result cache    merge, fold copies, limit per publisher, take 10
               (30 to 60 s)        |
                                   v
                     load titles and status from the article cache
                                   |
                                   v
                     response  -->  event log (search, shown, opened)
```

**Path of one query:**

1. The search API cleans the query with the same text rules that the indexer uses. It looks up category words and known names in hand-made lists.
2. It checks the result cache by cleaned query, filters, page and settings version. The cache holds article ids only, and a hit continues with step 6.
3. The broker sends the query to one replica of each shard.
4. Each shard applies the filters, finds the matches, computes the full score and returns its best 50.
5. The broker merges the lists, folds copies, limits each publisher and takes 10.
6. The API loads the display fields, drops retracted articles and answers.

**Latency budget at P95:**

| Step | Budget |
|---|---|
| Gateway and query cleaning | 15 ms |
| Shard fan-out, slowest shard | 90 ms |
| Merge, fold and limit | 15 ms |
| Load display fields and status | 30 ms |
| Spare | 50 ms |
| Total | 200 ms |

## **Deep dives:**

### 1. Text rules

- Normalize Unicode with NFKC, fold case and split on spaces and punctuation.
- Use one set of rules per language, with a light stemmer, so that "wildfires" also finds "wildfire".
- Keep a second field without stemming, for exact phrases in quotes.
- **Stop words need care:** News is full of short names such as "WHO", "US" and "IT". After case folding they look like stop words. I keep stop words in the index. I drop them from a query only when other words remain and the user did not type them in capitals.
- The query and the article must pass through the same version of the rules. A mismatch here loses results without any error.

### 2. Find the candidates

First require every query word. If fewer than 20 articles match, run again and accept articles that miss one word. This keeps "tesla earnings" precise and still avoids an empty page for a long query.

Words that stand close together in the text get a small bonus, because "interest rate" as a phrase means more than both words far apart.

**Filters run first:** Time, category, language and region are cheap tests on the shard. Filtering after the top results are chosen could leave a page half empty.

### 3. The ranking formula

This is the heart of the answer.

$$S = 0.35\,T + 0.20\,B + 0.25\,F + 0.10\,A + 0.10\,C - P$$

Every signal lies between 0 and 1, so a weight shows how much the signal can matter. The weights here are a starting point that people tune.

| Signal | Definition | Reason |
|---|---|---|
| $T$, title match | BM25 on the title, squeezed by $x/(x+c)$ | A title match is the strongest sign of the topic |
| $B$, body match | BM25 on the body, squeezed in the same way | It supports the title |
| $F$, freshness | $2^{-\text{age}/H}$ | News loses value quickly |
| $A$, authority | A score per publisher, set by editors | Weak sources should not win on text alone |
| $C$, category | 1 if the query words point to the article's category | "earnings" points to business |
| $P$, penalties | Fixed amounts for clickbait patterns | It pushes down all-capital titles and strings of "!!!" |

**BM25 in one line:** For each query word, the score grows with its count in the field but levels off. Rare words count more, and long fields are discounted.

$$\text{BM25} = \sum_q \text{idf}(q) \cdot \frac{f(q)\,(k_1+1)}{f(q) + k_1\,(1 - b + b\,\ell/\bar\ell)}$$

Here $f(q)$ is the count of the word in the field, $\ell$ is the field length and $\bar\ell$ is the average field length. Common starting values are $k_1 = 1.2$ and $b = 0.75$.

**Why squeeze BM25:** It has no fixed upper limit, and its size depends on the query. Without the squeeze, the same freshness weight would be huge for one query and invisible for another.

**Half-life:** $H$ is the age at which freshness drops to one half. I start with 36 hours. A writer of $e^{-\text{age}/H}$ gets 0.37 at age $H$, not 0.5, so name the formula exactly. Breaking news can use 12 hours, and guides or recipes can use 30 days.

**Worked example for "tesla earnings":**

| Article | T | B | F | A | C | Text part only | Full score |
|---|---|---|---|---|---|---|---|
| A, 3 hours old | 0.80 | 0.60 | 0.944 | 0.70 | 1 | 0.400 | 0.806 |
| B, 2 years old | 0.95 | 0.90 | 0.000 | 0.90 | 1 | 0.513 | 0.703 |

Text alone puts the two-year-old article first. The full score puts today's news first. This answers the question "why not only BM25?".

**Score completely on the shard:** A common design lets each shard return its best few hundred by text match, and adds recency later at the broker. That can lose the right answer. A popular name may match 20,000 articles per shard, and today's story may be number 900 by text match. It is gone before recency is considered. Once the shard has the query words, their rarity and the average field lengths, all five signals depend only on the article. So the shard can compute the whole sum. The broker then handles only what needs a view across shards: copies, limits per publisher and the final cut.

**Word rarity per shard:** A word's rarity is slightly different on each shard. Articles are spread by a hash and each shard holds 1 million, so the difference is small for common words. For rare words, send shared statistics to all shards once a day.

### 4. Choosing weights without training data

1. Collect about 300 queries: breaking news, names, broad topics, old events and odd long queries.
2. Freeze a copy of the index and the clock. Relevance in news changes by the hour, so a label without a time is useless.
3. Collect the top results from several settings, and let editors grade each query and article pair from 0 to 3.
4. Compare settings with NDCG@10, a measure that rewards good results near the top. Also track the share of stale results and of weak sources in the top 10.
5. Change one weight at a time over a small grid. Keep 100 queries aside, and use them only for the final check.

At about 30 graded articles per query, this is 9,000 judgments. At 30 seconds each, that is 75 hours of work, which a few editors can finish in a week.

Be open about the limits. Hand-set weights cannot express that recency matters for "earthquake" and hardly matters for "chocolate cake recipe", except through rules. A learned ranker should replace these weights before any other part.

### 5. Freshness

| Step | Budget |
|---|---|
| Poll a busy publisher | up to 60 s |
| Normalize, find copies and store | 10 s |
| Wait in the log | 5 s |
| Index refresh | 30 s |
| Age of a cached result page | up to 60 s |
| Total | 165 s |

- **Polling:** If 3,000 busy publishers are polled every minute and 27,000 every 10 minutes, the load is 50 + 45 = 95 fetches per second. Large publishers should push new articles to us.
- **How refresh works:** The engine collects new articles in memory and opens them for search at each refresh. Small pieces are merged in the background.
- **Cost:** A refresh of 30 seconds holds about 5 new articles on average and 1,500 in a burst, over all shards. That is little work. So I refresh every shard at the same rate. Slower refreshes for hobby topics, such as every 10 minutes, would save little here. They would also miss the 5-minute target and need separate indexes by category. They become useful when intake is hundreds of times higher.
- **Updates:** The log is keyed by article, and the indexer ignores an older version.

### 6. Copies of the same story

Agency texts appear on many sites with small edits. Without a rule, one story fills the first page.

1. Compute a 64-bit SimHash of the cleaned body. Similar texts get values that differ in few bits.
2. Treat two articles as copies when at most 3 bits differ.
3. To find them quickly, split the 64 bits into 4 blocks of 16 bits. If at most 3 bits differ, at least one block is identical. So look up the 4 blocks in a table and compare only those articles.
4. Keep a window of 7 days, which is about 96,000 articles. One block value then holds about 1.5 articles on average.
5. Give all copies the same `story_id`.

The index keeps every copy. The broker shows the best one per story for the current filters and counts the rest. Deleting the copies at intake would lose results when the user filters by region or publisher. Shards return 50 entries each so that enough remain after folding. If the page is still short, the broker asks for more.

SimHash is a fixed formula and not a trained model, so it is allowed. It works poorly on very short texts, so I also compare normalized titles for those.

### 7. Stable pages

Page 1 is a plain search. The cursor holds the time of the search, the settings version and the article ids already shown.

When the user asks for page 2, the broker runs the search again with the clock fixed at that time. Each shard now returns up to 1,000 ids with scores, and the broker keeps the best 1,000 after folding. It removes the articles already shown and stores the list of ids for 5 minutes. All later pages read that list. If 10% of 5,000 searches per second go to page 2, this is 500 lists x 300 s x 16 KB, or 2.4 GB. An expired cursor makes the app start again from page 1.

### 8. The log that makes machine learning possible

Record these facts for each search:

- the cleaned query, the filters and the settings version
- each shown article with its position and the exact signal values at that moment
- each opened article and the reading time

**Signal values:** They must be stored at serving time. Freshness computed again next week would not match what the user saw.

**Position bias:** Users open the first result more often because it is first. For about 1% of searches, swap two neighboring results at random. That small sample shows how strong the effect is.

**Size:** 100 million searches x about 1 KB is 100 GB per day.

**Privacy:** Search words can reveal health or politics. Use a random id that rotates often, and do not store the account. Keep the region coarse, delete raw logs after a short time such as 90 days, and drop queries that only a few people typed before analysts see the data. Agree on this with the privacy team before launch, because the training plan depends on it.

## **Trade-offs:**

| Decision | Chosen | Alternative | Reason |
|---|---|---|---|
| Engine | OpenSearch or Elasticsearch | Own index | It already has segments, refresh, BM25 and filters. I would build my own only if it missed the latency target. |
| Sharding | By hash of the article id | By term | One article update touches one shard, and common words do not create a hot shard. Every query must visit all 10 shards. |
| Sharding | By hash | By time | Time shards make "past 24 hours" cheap, but the newest shard takes nearly all the load. |
| Recency | Part of the sum | Sort by time | Sorting by time lets weak matches win. |
| Copies | Fold at query time | Delete at intake | Filters keep working. It costs extra entries per shard. |
| Cache time | 30 to 60 s | 10 minutes | News changes quickly, and a short time still catches popular queries. |
| Number of shards | 10 | 20 | Each query waits for the slowest shard. Ten already keeps a shard at 4 GB. |

**Tail latency:** With 10 independent shards, each shard call must meet its target 0.95^(1/10) = 99.5% of the time for a fan-out target at P95. The broker sends a second request to another replica when a shard is late, and it limits these extra requests to a few percent of traffic.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| One replica is down | Load on that shard rises from 50% to 75% | Use the other two replicas |
| A whole shard is down | One tenth of the articles are missing | Answer with `partial: true` and alert |
| The change log or indexer stops | Results become old | Search still works, and an alert fires on index age |
| A feed sends broken times, such as next year | The article looks fresh forever | Limit `published_at` to the arrival time |
| A publisher edits the time to look new | Old stories rise | Score by the first publication time that we saw |
| The cache is lost at peak | Load rises to 83% | Let one request per query fill the cache, and shed load if a replica is also down |
| A bad settings change | Ranking gets worse everywhere | Roll out to 1% first, and return to the old version with one switch |
| The article store is slow | Status cannot be checked | Use the article cache. Skip an article whose status is unknown. |

**Watch these signals:**

- **Speed:** Track P50, P95 and P99 for the whole search and for each shard.
- **Freshness:** Track the age of the newest article in each shard. A probe publishes a test article every minute, in a hidden category, and measures how long it takes to appear.
- **Quality without labels:** Track the share of searches with no result, with no click and with a second query within 30 seconds.
- **Content:** Track the share of each publisher in the top 10, the median age of the top 10 and the number of folded copies.
- **Intake:** Alert when a publisher that normally sends articles goes silent.

## **Path to machine learning:**

| Step | What changes | What stays |
|---|---|---|
| 1. Learned ranking | A boosted tree model or a small network takes the same signals and replaces the sum | Candidates, filters, folding and logs |
| 2. Query understanding | Spelling, names and intent rewrite the query before the search | The index |
| 3. Semantic retrieval | A vector index adds candidates beside the text index, and both lists are merged | Text search, for names and exact words |
| 4. Personalization | The ranker also receives user features, ideally on the device | Everything before ranking |

The design prepares for this in three ways. The scorer has one interface: signals in, score out. The signal values are logged. The hand-set formula stays in service as a fallback and as the baseline that each model must beat in an online test.

## **Follow-ups:**

1. **Why not text match only?** News readers usually want recent stories from sources they can trust. In the worked example, a two-year-old article wins on text and loses on the full score.
2. **Weights without training data:** Use the graded query set from deep dive 4. After launch, test changes online by mixing the results of two settings in one list and counting which side gets more clicks.
3. **Freshness and cost:** At this intake, a 30-second refresh is cheap. Polling takes up to 60 of the 165 seconds for a busy publisher, and up to 10 minutes for a small one. So money is better spent on push feeds.
4. **Peak load:** Three replicas, a short result cache and hedged requests carry 5,000 queries per second. During a large event many people type the same query, so the cache helps most exactly then.
5. **Old articles:** Move articles older than two years to a smaller and slower cluster. Search it only when the user picks an older time range or the main index has few matches. The article stays readable by its id.
6. **What machine learning replaces first:** It replaces the weights, because the signals and the logs already exist. Semantic retrieval comes later, because it needs a new index and a new serving path.
7. **Quality before launch:** Use the graded set, ask editors to compare whole result pages from two settings, and let employees use the service for some weeks.
8. **An agency story on 200 sites:** The user sees one entry, with a count of other sources. The page also shows at most two articles per publisher.
9. **Retraction:** The status in the article store changes first, and the article cache entry is removed. Every response checks the status, including responses from the result cache, because that cache holds only ids. The index entry follows within a minute.
10. **Publishers that game the rules:** Limit how much each signal can add, and count a repeated title word only once. Watch for publishers whose share rises suddenly. Keep the exact weights private, and let editors lower the authority of a source.
11. **A typing error:** The first version has no spelling correction, so "californa wildfire" finds little with both words. The relaxed search then accepts articles that match "wildfire" only. A simple next step without a model is a suggestion from the index's own word list, limited to one or two changed letters.
12. **Stable pages:** See deep dive 7. The clock and the list are fixed, so an article does not move between pages.
13. **Logging and privacy:** See deep dive 8. Keep a rotating id, a short storage time and a minimum group size.

## **What a strong answer shows at each level:**

The report names no level. These bars are a coaching judgment.

- **ICT3:** The candidate builds an inverted index, explains BM25 in words and adds recency. The candidate names shards, replicas and a cache.
- **ICT4:** The candidate puts all signals on one scale, explains the half-life and scores fully on the shard. Numbers support the shard count. Freshness has a budget, copies are folded and quality is measured with graded queries.
- **ICT5:** The candidate also questions the targets, such as freshness by category. The candidate plans for position bias, stored signal values, privacy and safe changes of the settings. The path to machine learning names what each step needs and how it is judged.

**Common mistakes:**

- The candidate adds embeddings or a learned ranker, although the question forbids them.
- Recency is applied only after the candidates were cut by text match.
- BM25 is added to other signals without a common scale.
- The design spends most of its time on feeds and storage.
- The logs miss the results that were shown and not opened.

p155 is a related search design in this bank.
