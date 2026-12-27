# g087: Web crawler at search scale

**Metadata:** kind system-design, topic ML system design, roles SWE, level not stated, round onsite system design (45 minutes), reported Aug 2026, mentions 1. The source is a reported Google interview (Aug 2026).

## Problem

You are asked to design the crawler that feeds a web search index. The crawler must visit tens of billions of pages, and it must revisit them on a schedule so the index stays fresh. Rendering JavaScript is outside the scope of the question.

The system is a closed loop. A URL frontier hands URLs to fetchers. Fetchers download pages, a parser extracts content and links, and a dedup stage drops copies before content goes to storage and the indexer. Newly found links flow back into the frontier.

The interviewer wants depth on six areas:

1. The frontier has two levels. Front queues order URLs by priority, and back queues group URLs by host. One host's requests are serialized and spaced out, while high-priority URLs still move quickly.
2. The crawler must respect robots.txt, so you must define how robots rules are cached, refreshed and handled when a fetch of robots.txt fails.
3. Duplicate URLs are removed with hashing and a Bloom filter. Duplicate content is removed with a checksum for exact copies and SimHash for near copies, which covers the same page served at several URLs.
4. Crawler traps such as endless calendars and generated URL spaces must be detected. Per-domain depth and volume limits plus URL pattern recognition are the expected tools.
5. Work is split across machines by consistent hashing on the host, so one node owns each host's politeness state. Frontier state is checkpointed, and a failed node's hosts are reassigned and recovered.
6. The whole corpus should be recrawled within 24 hours.

## Examples (data)

The record gives no numeric example. The preparation notes suggest this worked setup, which the answer uses:

| Item | Value |
|---|---|
| Priority classes in the front queues | 3 (high, medium, low) |
| Hosts in the back queues | several, each with its own robots delay |
| Example host delays | host A 1 s, host B 5 s, host C 0.5 s |
| Corpus size | tens of billions of pages |
| Recrawl target | the full corpus in 24 hours |

Trap examples named in the record are an infinite calendar (each page links to the next month forever) and a dynamic URL space (session or sort parameters that create unlimited distinct URLs for the same content).

## Variants

- **Base design:** a periodic crawler with politeness, robots handling, URL dedup and content dedup.
- **Frontier deep dive:** walk through the two-level frontier with three priority classes and several hosts that have different robots delays.
- **Distribution deep dive:** host-based sharding with consistent hashing, frontier checkpoints and recovery of ownership after a node fails.
- **Trap deep dive:** per-domain depth and volume caps plus pattern detection on URL shapes.

## Follow-ups

1. Find the bottleneck when the whole corpus must be recrawled within 24 hours. The record expects network bandwidth and DNS resolution to be the main limits, which calls for capacity planning and a dedicated DNS cache.
2. Explain how DNS caching, sharding and backpressure interact under that recrawl load.
3. State the error budget of the Bloom filter, because a false positive means a page is never fetched, and give an exact fallback for important domains.
4. Explain how recrawls avoid downloading unchanged pages, using conditional requests with ETag or Last-Modified when the origin supports them.
5. Show where state is persisted in the crawl loop.

## Assumptions

**Assumptions:**

- The corpus is 20 billion pages. This value is a midpoint of "tens of billions" and keeps the arithmetic easy to follow.
- An average HTML page is 100 KB uncompressed and about 25 KB on the wire with gzip.
- The corpus spans about 500 million distinct hosts, and the page count per host follows a heavy-tailed distribution.
- The crawler fetches HTML only. Images, video and PDF files are out of scope, as is JavaScript rendering.
- The 24-hour target applies to every page whose host's politeness limit allows it. A host with millions of pages and a 1-second delay cannot be fully crawled in a day, so those hosts get an agreed higher rate or a longer cycle for low-value pages.
- The crawler runs in a few data centers, and each host is crawled from one region to keep politeness state in one place.
- Robots.txt is cached for 24 hours by default. A fetch error with a 5xx code keeps the last good copy, and a 4xx code means "allow all", which follows common crawler practice.
- The Bloom filter false positive rate budget is 0.1 percent for ordinary hosts. Hosts on an important-domain list use an exact seen-URL set.
- Near-duplicates are pages whose 64-bit SimHash values differ in at most 3 bits.
- The indexer is a separate system. The crawler's contract ends when parsed content and metadata are written to storage and an event is published.
- The source ends partway through its preparation list, so any later preparation items are unknown and not covered here.
