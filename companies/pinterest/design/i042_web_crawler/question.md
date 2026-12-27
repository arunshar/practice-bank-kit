# i042: Design a web crawler

**Metadata:** kind system-design | topic ML system design | roles SWE | level not tagged | round onsite, second design round (length not stated, onsite rounds are often 45 minutes) | difficulty not tagged | reported Aug 2026 | mentions 1

**Source:** a reported Pinterest interview (Aug 2026). The report names the task in one line, and a trend table adds the keywords "crawler" and "distributed". Every other detail below is marked as a choice of this bank.

## Problem

Design a distributed web crawler. The system starts from a set of known addresses, downloads pages, finds the links in them, and keeps going across many machines.

The report states no scale, no product use and no required features. You are expected to ask for them, or to state your own values and design for those.

The candidate had little background in the topic and said that the answer stayed general. Prepare two or three parts in depth, because a list of boxes is easy to give and hard to defend.

## Examples

The report gives no examples. This bank wrote the traces below to fix the expected behavior.

| Case | Input | Expected behavior |
|---|---|---|
| Duplicate link | Page A links to page B twice, once with a tracking parameter | The crawler keeps one record for B and schedules one fetch. |
| Politeness | One host has 1,000 waiting pages and a delay of 1 second between requests | That host takes more than 1,000 seconds, and other hosts continue at full speed. |
| Unchanged page | The origin answers a revisit with status 304 | The crawler updates the visit time and stores no new copy. |
| Trap | A calendar links to the next month forever | The crawler stops after the limit for that URL pattern, and the rest of the site continues. |
| Worker failure | A worker stops after a download and before its report | Another worker fetches the page again, and only one copy is stored. |

## Constraints

The report gives no constraints. Two facts are known.

- The system must be distributed, because the keyword is on the page.
- The question came in the second of two design rounds. The first one covered blob storage with upload, download and delete.

Use the Assumptions section when the interviewer leaves a number to you.

## Variants

The reports contain only the base design. The other forms below are practice variants from this bank.

1. **Base design:** This is a general HTML crawler that runs on many machines.
2. **Image and product crawler:** The crawler also collects the main images, titles and prices from pages, which fits a visual discovery product.
3. **Known-list crawler:** The addresses come from merchants or sitemaps, so link discovery matters less and freshness matters more.
4. **One-time crawl:** The crawler collects a fixed set of pages once, so there is no revisit schedule.

## Follow-ups

The report lists no follow-ups. These practice questions cover the parts that an interviewer can push on.

1. How do you choose the next URL, and how do you stop one large site from filling the queue?
2. How do you keep each site's request rate safe when the worker that owns the site fails?
3. How do you detect a URL that you have seen, and two pages with the same or nearly the same content?
4. How do you detect crawler traps?
5. How do you decide when to visit a page again?
6. What changes when the volume grows by ten times, or when every page must be visited daily?
7. How would you add pages that need JavaScript?
8. How would you add images and product data for Pinterest?
9. How do you protect your own network from a hostile page?

## Assumptions

Each point is open in the report, and the choice here is what `answer.md` uses.

1. **Purpose:** The crawler collects public HTML for later search, link preview and content understanding. Those consumers are separate systems.
2. **Volume:** The budget is 5 billion fetches in 30 days. The stored collection holds about 5 billion pages, and the crawler knows about 25 billion URLs.
3. **Page size:** An average page is 100 KB of HTML, or 25 KB after compression.
4. **Hosts:** The pages come from about 50 million hosts, and a few hosts are far larger than the rest.
5. **Politeness:** The default is one open request per host and a 1 second wait after each response. A slower rate from the site wins. A faster rate needs the site's agreement and an operator rule.
6. **Robots rules:** The crawler obeys robots.txt and caches it for up to 24 hours. A missing file allows crawling, and a server error does not.
7. **Content types:** Only HTML is in the base design. Images and JavaScript rendering are follow-ups.
8. **Revisits:** About 70 percent of the budget goes to known pages and 30 percent to new pages. Important pages can be visited hourly, and stable pages every few months.
9. **Delivery:** A page may be fetched more than once after a failure. Stored results must stay correct when that happens.
10. **Access:** The crawler reads public pages only. It does not log in, and it does not try to bypass a block or a paywall.
