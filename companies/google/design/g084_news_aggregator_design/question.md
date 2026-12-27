# g084: News Aggregator System Design

**Metadata:** kind system-design, topic ML system design, roles SWE, level L5, round onsite round 1 (system design), reported Oct to Dec 2026, mentions 1.

**Source:** A reported Google interview (Dec 2026). The report named only the topic. The requirements below are a practice version, and the interviewer did not confirm them.

## Problem

Design a service that gathers news articles from many publishers and shows them to readers as feeds. The system pulls articles from publisher websites, RSS feeds, and partner APIs. It stores every article, assigns it to topics, finds duplicate copies, and groups articles that cover the same story.

Readers see two kinds of feeds. A topic feed lists recent stories for a topic such as "Sports" or "Technology", one page at a time. A personalized feed orders stories by what each reader cares about. Every article must keep a link to its original publisher and its original URL.

The interviewer expects you to cover the core APIs and data models. You should explain collection, parsing, duplicate detection, story clustering, and indexing. You should also explain how feeds are built, ranked, paginated, and cached, and you should discuss scale, availability, and consistency.

## Example data

The practice version gives these numbers.

```text
daily active users (DAU):        10,000,000
new articles per day:             1,000,000
read to write ratio:              far more reads than writes
freshness target:                 an article is visible within about 1 minute of discovery
```

A small worked example of grouping:

```text
A1  publisher P1  "Storm hits coast, 3 dead"         topic Weather   t=10:00
A2  publisher P2  "Storm hits coast, 3 dead"         (syndicated copy of A1)  t=10:02
A3  publisher P3  "Coastal storm death toll rises"    topic Weather   t=10:40
A4  publisher P1  "Storm hits coast, 3 dead" (edited body, same URL)  t=11:00

Expected: A2 is a duplicate of A1. A4 is an update of A1, not a new article.
A1 and A3 belong to one story cluster. The Weather feed shows one story card with two sources.
```

## Variants

The report gave no variants. These are likely directions an interviewer could take.

1. Topic feeds only, with no personalization. This turns the problem into ingestion plus an indexed, cached feed.
2. Personalized feed as the main product. This shifts weight onto candidate generation and ranking (the ML system design angle of topic ML system design).
3. Breaking-news focus. The interviewer stresses a very short delay from publish to display and sudden traffic spikes.
4. Search over articles, with keyword and topic filters, added to the feed.

## Follow-ups

1. A publisher's site or feed goes down, or starts returning errors. What happens?
2. The same article arrives several times, from one source or from many. How do you avoid duplicates?
3. A breaking story causes a large spike in both new articles and reads. How does the system cope?
4. A publisher edits or retracts an article after you ingested it. How do updates flow to readers?
5. How do you paginate a feed that keeps changing while the user scrolls?
6. Which parts need strong consistency, and where is eventual consistency fine?
7. How do you rank the personalized feed, and how do you measure whether it is good?

## Assumptions

**Assumptions:**

- Scope covers web and mobile readers worldwide, with an English-first launch. Translation is a non-goal.
- About 50,000 sources exist. Most publish a few articles a day, and a few hundred large sources publish hundreds a day.
- Each reader loads about 10 feed pages a day, with 20 stories per page.
- The freshness target is 1 minute at p95 from fetch to feed visibility for topic feeds. Personalized feeds may lag by up to 5 minutes.
- We store article metadata, extracted text, and a thumbnail link. We show a snippet and send readers to the publisher for the full text, so copyright stays with the publisher.
- Users sign in for personalization. Anonymous users get topic and regional feeds.
- Reader interests come from explicit follows (topics, publishers) plus implicit signals (clicks, dwell time, hides).
- Ingestion is at-least-once, and the system must make that safe through idempotent writes.
- Readers may see a new story a minute late. They must never see a retracted article for more than a few minutes.
- Comments, social sharing, and paid publisher placement are non-goals.
