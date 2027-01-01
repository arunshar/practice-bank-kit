# m088: Distributed web crawler or flight price aggregator

**Metadata:** kind system-design | topic ML system design | difficulty medium | roles SWE, Infra Eng | level not stated in the reports, with notes for E4 and for E5 and above | round onsite system design, 45 minutes | reported Apr 2026 | mentions 2 | frequency low

**Source:** a reported Meta interview (Apr 2026). The full question page was available. It gives the scale, the main decisions, one follow-up and the expected depth by level. Numbers and details that go beyond it are marked as assumptions of this bank.

## Problem

Design a distributed crawler that downloads and stores content from the public web at the scale Meta would need. The system starts from known addresses, fetches pages and extracts their content and links. It removes duplicates and stores the result for indexing. It also keeps its stored copies reasonably fresh.

**Reported scale:** The crawler handles about 1 billion URLs per day. An average page is about 10 KB, so about 10 TB of new content arrives per day.

Some candidates got the same problem as a flight price aggregator. In that form, the system collects fares from many travel sites and lets a user compare them. The collection side is still a crawler, but it revisits a known set of queries and freshness matters much more. Each "URL" is then a query for one airline route, and the duplicate check compares price snapshots. The source page also warns that flight search does not depend on crawling alone, so a pure crawler answer is not enough for this form.

The source names four areas where the interviewer usually goes deep:

1. **URL frontier:** Decide which address to fetch next, and hold the very large set of waiting addresses.
2. **DAG scheduling:** Run stages that depend on each other, such as fetch, parse, deduplicate and store. A DAG is a directed graph of tasks with no cycles.
3. **Politeness rules:** Limit the load on each site and respect the rules that the site publishes.
4. **Storage:** Keep page content, address records and crawl history at a reasonable cost.

**Expected depth by level:** The source says that E5 and above need a sharded design with explicit handling of hot shards. An E4 candidate can pass with one master and a pool of workers.

## Examples

The source shows no examples. The two traces below are written by this bank to make the expected behavior concrete.

| Case | Input | Expected behavior |
|---|---|---|
| General crawl | Page A links to page B twice, once with a tracking parameter | The system stores one record for B and schedules one fetch. |
| Politeness | One host has 1,000 waiting pages and a limit of 1 request per second | The host takes at least about 1,000 seconds, and other hosts continue at full speed. |
| Flight fares | Two sources return the same flight at 210.00 USD and 198.50 USD | The user sees one flight with two offers, sorted by price, and each offer shows its age. |

## Constraints

The source gives these values:

| Item | Value |
|---|---|
| URLs per day | about 1 billion |
| Average page | about 10 KB |
| New content per day | about 10 TB |
| Default limit per domain | 1 request per second |

It gives no freshness target, no peak factor and no storage period. Ask for these, and use the Assumptions section when the interviewer leaves the choice to you.

- The round lasts 45 minutes.
- The crawler must run on many machines and must keep working when some of them fail.
- The crawler must respect the limits of each site.

## Variants

1. **General web crawler:** The set of addresses is open and grows through link discovery. Coverage, deduplication and politeness are the hard parts.
2. **Flight price aggregator:** The set of queries is known in advance as route, date and source. Freshness, source quotas, fare normalization and user reads are the hard parts.

## Follow-ups

The source reports the first two. The others are practice follow-ups that this bank wrote from the four areas in the Problem section.

1. Now the crawler must also handle pages that are rendered with JavaScript. What changes?
2. Defend your storage for the HTML. Would you take HBase or Cassandra, and why?
3. How do you choose the next address, and how do you stop one large site from filling the frontier?
4. What happens to politeness when the worker that owns a host fails?
5. How do you detect two addresses with the same page, and two pages that are almost the same?
6. How do you schedule stages that depend on each other, and how do you retry one stage?
7. How do you decide when to visit a page again?
8. How do you handle crawler traps?
9. How does the design change for flight prices, where a stored price can be wrong within minutes?
10. What do you change when the volume grows by ten times?

## Assumptions

1. **Scope of the main answer:** The answer designs the general crawler in full and then shows what changes for flight prices. The source calls the flight form occasional.
2. **Crawl volume:** The source gives 1 billion URLs per day. We assume that each one is fetched and that the peak rate is twice the average.
3. **Page size:** The source gives 10 KB. We treat it as the size on the network and in storage. Images and video are out of scope.
4. **Known addresses:** The system knows 50 billion addresses, and about 200 million new ones appear each day.
5. **Links:** An average page has 50 links.
6. **Freshness:** Important news pages are revisited within minutes to one hour. The average page is revisited about every 50 days, because 50 billion addresses share 1 billion fetches per day.
7. **Politeness:** The default is one request at a time and, as in the source, one request per second for each host. A stricter published rule wins. A higher rate needs an agreement with the site.
8. **Storage period:** Content is kept for 90 days.
9. **Consumers:** Search, link previews and other internal teams read the stored content. Building the search index is out of scope.
10. **Delivery:** Each stage may run more than once, and every write is idempotent. The design does not promise exactly one fetch.
11. **JavaScript:** About 5% of pages need a real browser to render.
12. **Flight volume:** The aggregator covers 200 sources, 50,000 routes and 330 departure dates. An average route and date is sold by 10 sources.
13. **Flight quota and access:** Each source allows 10 requests per second on average. Fares come through partner interfaces or with the permission of the site.
14. **Flight scope:** Booking and payment happen at the source. The aggregator only sends the user there.
