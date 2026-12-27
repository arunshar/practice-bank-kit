# s111: Distributed web crawler

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, MLE | **Level:** untagged | **Round:** design slot of a Microsoft AI (MAI) phone screen, also tagged as onsite system design. The listing says 45 minutes and describes a compressed 30-minute treatment | **Difficulty:** medium | **Reported frequency:** single report | **Reported month:** May 2026 | **Mentions:** 1

**Source:** a reported Microsoft interview (May 2026).

## Problem

Design a distributed web crawler. It begins with a list of starting URLs and grows from there by following links.

The crawler must do these jobs:

1. Accept a set of seed URLs.
2. Fetch each URL, save its HTML, pull out the links, and queue the links that are new.
3. Follow the `robots.txt` file of each domain, including any crawl delay that the file sets.
4. Avoid fetching the same URL twice. Detecting the same content under different URLs is optional.

The time is short. The reported format squeezes the design into about 30 minutes, so three parts must be right before the clock runs out: the shape of the pipeline, politeness, and deduplication.

## Examples

The source shows no examples. This bank wrote the traces below to make the expected behavior concrete.

| Case | Input | Expected behavior |
|---|---|---|
| Repeated link | Page A links to `/b` and to `/b#top` | Both normalize to one URL, so the crawler queues `/b` once. |
| Politeness | One domain has 1,000 waiting URLs at 1 request per second | The domain needs at least about 1,000 seconds. Other domains continue at full speed. |
| Crawl delay | `robots.txt` asks for a delay of 10 seconds | The domain gets at most 43,200 fetches in 5 days. |
| Worker crash | A fetcher dies with 500 leased URLs | The leases expire, and other fetchers take those URLs. The crawl does not restart. |

## Constraints

- **Volume:** The crawl covers about 10 billion pages in about 5 days.
- **Politeness:** Each domain gets about 1 request per second.
- **Recovery:** The crawl survives worker failures and DNS failures, and it continues from where it was.
- **Round length:** Plan for 30 minutes of design, even when the slot is listed as 45 minutes.

## Variants

The source lists no separate variant. The source does describe two choices that change the scope:

1. **Compressed or full round:** The 30-minute form needs the pipeline, politeness and deduplication. A 45-minute or onsite form leaves room for recovery, traps and scaling.
2. **With or without content deduplication:** URL deduplication is required. Content deduplication is optional.

## Follow-ups

The source records no follow-up question from the interviewer. Its preparation notes point to the areas below, and this bank turned them into practice questions.

1. Why do you separate fetchers from parsers?
2. How do you enforce the delay for one domain when many fetchers run? Would a Redis lock with a short expiry be enough?
3. What does a Bloom filter error cost you, for URLs and for content?
4. How many pages per second do you need, and how many fetcher machines?
5. Why can DNS become the hidden bottleneck, and what happens when it fails?
6. How do you escape crawler traps, such as endless calendars and page numbers?
7. What happens to a URL that keeps failing?
8. How do you stop one busy domain from starving the others?
9. How would you change the design to keep pages fresh after the first crawl?

## Assumptions

Each item settles a point that the source leaves open.

1. **Throughput:** The target is about 23,150 pages per second, because 10 billion pages divided by 432,000 seconds gives that rate. The source states about 3,000 per second, which would take about 39 days, so this bank does not use it.
2. **Headroom:** The system is sized for 1.5 times the average, or about 35,000 pages per second.
3. **Page size:** An average page is 100 KB of HTML, or 25 KB compressed. Images, video and PDF files are out of scope.
4. **Links:** An average page has 50 links. The crawl discovers about 30 billion distinct URLs and fetches 10 billion of them.
5. **Domains:** The crawl touches about 50 million domains.
6. **Meaning of domain:** The rate limit applies to the registered domain. The `robots.txt` rules apply to each scheme, host and port, because that is how the file is published.
7. **Crawl mode:** This is one crawl pass. Regular revisits are a follow-up.
8. **JavaScript:** The crawler does not render pages in a browser.
9. **Delivery:** A page may be fetched twice after a failure. Every write is idempotent, so a repeat does no harm to our data.
10. **Content deduplication:** The design includes exact copies. Near copies are a later batch job.
11. **Robots failures:** A 4xx reply for `robots.txt` means that no rules apply, except 429, which means that the crawler waits. A 5xx reply or a timeout means that the crawler waits.
12. **Platform:** The components are generic. Azure names appear only as examples, because the source does not require a cloud.
