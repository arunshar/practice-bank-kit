# m088: Distributed web crawler or flight price aggregator

**Metadata:** kind system-design | topic ML system design | difficulty medium (assigned by this bank, not stated by the source) | roles SWE, Infra Eng | level not stated | round 45-minute system design, stage not stated | reported month not stated | frequency low | mentions 2

**Source:** a reported Meta interview (month not stated). The source gives only a two-sentence summary and a set of tags. Every number and detail that goes beyond that summary is marked as an assumption of this bank.

## Problem

Design a distributed crawler that downloads and stores content from the public web at the scale Meta would need. The system starts from known addresses, fetches pages, finds new links, and keeps its stored copies reasonably fresh.

Some candidates got the same problem as a flight price aggregator. In that form, the system collects fares from many travel sites and lets a user compare them. The collection side is still a crawler, but it revisits a known set of queries and freshness matters much more.

The source names four areas where the interviewer usually goes deep:

1. **URL frontier:** Decide which address to fetch next, and hold the very large set of waiting addresses.
2. **DAG scheduling:** Run stages that depend on each other, such as fetch, parse, deduplicate and store. A DAG is a directed graph of tasks with no cycles.
3. **Politeness rules:** Limit the load on each site and respect the rules that the site publishes.
4. **Storage:** Keep page content, address records and crawl history at a reasonable cost.

The source's tags also name scaling, queues and scheduling.

## Examples

The source shows no examples. The two traces below are written by this bank to make the expected behavior concrete.

| Case | Input | Expected behavior |
|---|---|---|
| General crawl | Page A links to page B twice, once with a tracking parameter | The system stores one record for B and schedules one fetch. |
| Politeness | One host has 1,000 waiting pages and a limit of 1 request per second | The host takes at least about 1,000 seconds, and other hosts continue at full speed. |
| Flight fares | Two sources return the same flight at 210.00 USD and 198.50 USD | The user sees one flight with two offers, sorted by price, and each offer shows its age. |

## Constraints

The source says only that the crawler works at Meta scale. It gives no page count, request rate, freshness target or storage limit. Ask for these numbers first, and use the Assumptions section when the interviewer leaves the choice to you.

- The round lasts 45 minutes.
- The crawler must run on many machines and must keep working when some of them fail.
- The crawler must respect the limits of each site.

## Variants

1. **General web crawler:** The set of addresses is open and grows through link discovery. Coverage, deduplication and politeness are the hard parts.
2. **Flight price aggregator:** The set of queries is known in advance as route, date and source. Freshness, source quotas, fare normalization and user reads are the hard parts.

## Follow-ups

The source does not list any exact follow-up question. It does name the four deep-dive areas in the Problem section. The questions below are practice follow-ups that this bank wrote from those areas.

1. How do you choose the next address, and how do you stop one large site from filling the frontier?
2. What happens to politeness when the worker that owns a host fails?
3. How do you detect two addresses with the same page, and two pages that are almost the same?
4. How do you schedule stages that depend on each other, and how do you retry one stage?
5. How do you decide when to visit a page again?
6. How do you handle crawler traps and pages that need JavaScript?
7. How does the design change for flight prices, where a stored price can be wrong within minutes?
8. What do you change when the volume grows by ten times?

## Assumptions

1. **Scope of the main answer:** The answer designs the general crawler in full and then shows what changes for flight prices. The source calls the flight form occasional.
2. **Crawl volume:** The crawler fetches 10 billion pages every 30 days. The peak rate is twice the average.
3. **Page size:** An average page is 100 KB of HTML, or 25 KB after compression. Images and video are out of scope.
4. **Known addresses:** The system knows 50 billion addresses, and about 5 billion new ones appear each month.
5. **Links:** An average page has 50 links.
6. **Freshness:** Important news pages are revisited within minutes to one hour. The average page is revisited about once a month.
7. **Politeness:** The default is one request at a time and one request per second for each host. A stricter published rule wins. A higher rate needs an agreement with the site.
8. **Consumers:** Search, link previews and other internal teams read the stored content. Building the search index is out of scope.
9. **Delivery:** Each stage may run more than once, and every write is idempotent. The design does not promise exactly one fetch.
10. **JavaScript:** About 5% of pages need a real browser to render.
11. **Flight volume:** The aggregator covers 200 sources, 50,000 routes and 330 departure dates. An average route and date is sold by 10 sources.
12. **Flight quota and access:** Each source allows 10 requests per second on average. Fares come through partner interfaces or with the permission of the site.
13. **Flight scope:** Booking and payment happen at the source. The aggregator only sends the user there.
