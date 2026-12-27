# r019: News aggregator in the style of Google News

**Metadata:** kind system-design, topic ML system design, roles SWE and EM, level not stated for most reports (one variant is a staff phone screen), round phone screen or onsite system design (60 minutes), last reported Nov 2026, mentions 14 (7 May to 3 Nov 2026, up from 4 in the six months before).

**Source:** A reported Rippling interview (Nov 2026).

## Problem

Design a service that gathers news from a large set of publishers and turns it into feeds. The service is an index of other people's articles, so a click sends the reader to the publisher's own page. It does not host the full text.

The service must do the following.

1. **Collect:** Bring in articles by crawling sites, reading RSS, taking the output of an existing crawler, or calling publisher and third-party APIs.
2. **Cluster:** Put articles about one real event into a single story entry. The entry keeps a link to every publisher's version.
3. **Subscribe:** Let a user follow topics and publishers. The minimum is publisher follows plus a choice of preferred categories.
4. **Top stories:** Show every reader the same general list of leading stories.
5. **Personalized feed:** Give each user a feed built from that user's follows and preferences.
6. **Rank:** Order story clusters by freshness, relevance to the user, source quality and variety of sources.
7. **Remove repeats:** Show one event once in a personalized feed. Two publishers have two URLs for the same event, so different URLs do not prove that the stories differ.

The interviewer grades three areas in particular. They are the ingestion pipeline, the caching strategy and personalization at scale.

## Examples

The reports give scale numbers and no worked example.

```text
publishers:              more than 50,000
new articles:            5,000,000 per day (about 58 writes per second on average)
traffic shape:           strong daily peaks and breaking-news spikes
monthly active users:    10,000,000
feed read latency:       about 100 ms at P99
```

This small case was written for practice and did not come from a report.

```text
A1  publisher P1  "Storm hits coast, 3 dead"           topics Weather, US   10:00
A2  publisher P2  "Storm hits coast, 3 dead"           wire copy of A1      10:02
A3  publisher P3  "Death toll rises after storm"       topic Weather        10:40
A4  publisher P1  same URL as A1 with an edited body                        11:00

User U follows Weather, US and publisher P3.

Expected: A4 updates A1 and creates no new article. A1, A2 and A3 form one story.
U sees one story card with links to P1, P2 and P3, although three of U's follows match it.
```

## Constraints

- Feed reads must return in about 100 ms at P99.
- Ingestion must absorb about 58 new articles per second on average and much higher bursts.
- The service stores links and short metadata for display, and it never serves full article text.
- The interviewer may ask for one concrete database per kind of data, with schemas, partition keys and secondary indexes.
- The round lasts 60 minutes, and the drawing tool may be the HackerRank whiteboard.
- The candidate should raise trade-offs and failure modes without being asked.

## Variants

1. **Metadata only:** The system calls publisher APIs and stores a title, summary, category and URL for each article. It writes no content of its own. The interviewer asks four things.
   - How often should the system poll, and when should a poll stop?
   - How do you avoid repeated feed entries when an article belongs to several categories?
   - How do you keep feeds from growing without limit?
   - What happens when a publisher API is down or limits your request rate?
2. **Topic ID ingestion:** Every article receives a topic ID. The candidate explains how pull workers are scheduled, what happens after a failed pull, how article records are stored, and how reads stay inside the latency target.
3. **Staff phone screen with a topic classifier:** Tens of thousands of publishers expose APIs, and the system polls them on a schedule. A classifier that the candidate treats as a black box gives every article at least one topic. A user may follow hundreds of topics. The candidate leads the whole path with little prompting: ingestion, classification, storage per topic, and feed assembly. The starting requirement is that users shape their feed by interest.
4. **Article data already exists:** Some loops skip collection and spend the time on ranking and trending stories.

## Follow-ups

1. Should feeds be built by push (on write) or by pull (on read)?
2. How do you find very popular publishers, and how do you handle them?
3. How do you design the search index?
4. What do you cache, and why use a separate cache in front of the database?
5. How accurate is the clustering, and how do you know?
6. How does personalization work once articles are clustered?
7. How do you paginate a personalized feed?
8. How do you remove repeats when an article falls under several followed topics?
9. The most recent article IDs per topic are already cached. How do you make feed reads faster still?
10. How do you quickly remove a fake article from every user's feed?
11. How do you count clicks per publisher?
12. How do you handle a new user or a new story with no history?

## Assumptions

- **Ingestion scope:** Collection is in scope, because it is one of the three graded areas. If the interviewer says that the articles already exist, the design starts at the clustering stage.
- **Daily users:** The reports give only monthly users. This entry assumes that 20% are active on a given day, which is 2,000,000 people.
- **Reads per user:** Each daily user loads 10 feed pages of 20 stories.
- **Follows:** An average user follows 20 topics and 10 publishers. The design must also hold for a user with 300 topics.
- **Topics:** The system has about 10,000 topics, and an article carries 3 on average.
- **Cluster count:** The 5,000,000 daily articles form about 2,000,000 stories, and many of those stories have one article.
- **Freshness:** An article reaches topic feeds within 1 minute of being fetched at P95. The polling delay before the fetch is measured separately.
- **Latency scope:** The 100 ms target is measured at the server and excludes the reader's network.
- **Consistency:** Feeds may be a few minutes stale. A user's own follow change must show on the next refresh. A takedown must reach every reader within 1 minute.
- **Stored text:** The system keeps extracted text privately for clustering and search, within each publisher's terms. Readers see only a title, a short summary and a link.
- **Languages:** The first version groups articles within one language.
- **Out of scope:** Comments, social sharing, paid placement and full-text hosting are left out.
