# f074: Web crawler at scale

**Metadata:** kind system-design | topic ML system design | difficulty medium | roles SWE | level not stated | round onsite system design, and a phone screen for the general variant | length not stated | reported Sep 2026 and Oct 2026, last asked 16 Oct 2026 | frequency low | mentions 2

**Source:** a reported Snowflake interview (Oct 2026). The source gives no example data and no exact scale beyond "millions of URLs". Every other number in this entry is an assumption of this bank.

## Problem

You get two helper functions, and you do not have to write them:

| Helper | What it does |
|---|---|
| `fetch_page(url) -> str` | It downloads one page and returns its text. |
| `parse_urls(content) -> list[str]` | It takes the text of a page and returns the links in it. |

Design a crawler on top of these helpers. It starts at one URL, follows links, and keeps working when some calls fail. The interview goes through three parts.

1. **One site, basic version:** Given `start_url`, find every URL that can be reached from it on the same site. A link belongs to the site when its hostname equals the hostname of `start_url`. The crawler must not process any URL twice. Breadth-first and depth-first order are both acceptable. This part is small enough to code.
2. **Scale:** The site now has millions of URLs, so visiting one page at a time takes too long. Make the crawl concurrent, and then explain how it runs on more than one machine.
3. **Failures:** Fetching or parsing can fail. Typical causes are timeouts, 5xx replies and temporary blocks by the site. One bad page must not stop the crawl.

## Examples

The source shows no examples. This bank wrote the small site below. All links use the same scheme, which the table leaves out.

| Page | Links that `parse_urls` returns |
|---|---|
| `site.test/` | `site.test/a`, `site.test/b`, `other.test/x` |
| `site.test/a` | `site.test/b`, `site.test/` |
| `site.test/b` | `site.test/c`, `site.test/c#part2` |
| `site.test/c` | none |

| Case | Input | Expected result |
|---|---|---|
| Normal crawl | start at `site.test/` | The crawler finds `/`, `/a`, `/b` and `/c`, and it fetches each one once. |
| Other hostname | the link `other.test/x` | The crawler ignores it. |
| Temporary failure | `/b` times out once and then works | The result is the same as in the normal crawl. |
| Permanent failure | `/b` always times out | `/` and `/a` finish, `/b` is reported as failed, and `/c` is never discovered. |

## Constraints

- The crawler uses `fetch_page` and `parse_urls` for all page access.
- Only hostnames that equal the starting hostname are in scope.
- A URL is processed once, even when many pages link to it or two workers find it together.
- The site can hold millions of URLs.
- The number of concurrent fetches must have a limit.
- Timeouts, 5xx replies and temporary blocks must not crash the crawler.
- The source gives no target for crawl time, request rate, page size or retry count.

## Variants

- **General crawler in a phone screen:** One phone screen asked for a general web crawler as a design exercise. It did not define the helpers, the scale or the required behavior on failure. The candidate must agree on that contract first. The crawl scope, what must be persisted, and the rule for ending the crawl are also open there.
- **Coding form of part 1:** Part 1 can be asked as a short coding task, so be ready to write it.

## Follow-ups

1. How do you make the crawler concurrent without two threads processing the same URL?
2. One machine is no longer enough. How do you split the URLs across machines?
3. Which errors do you retry, how long do you wait, and when do you give up?
4. What do you do when the whole site fails often, and where do URLs go after the last retry?
5. How do retries change the time and space cost?
6. Which states can a URL have, and at what moment is it safe to call a URL complete?
7. A worker claims a URL and then dies. How does that URL get processed?
8. How do you control the request rate for one host, and what happens when one stage is slower than another?
9. When do you choose one coordinator, and when do you split ownership across partitions?
10. Trace the states in four cases: two workers find the same URL, a fetch times out, a worker dies after a claim, and a URL uses up its retries.
11. How do you tell a finished crawl from one that still has work left?

**A practice drill:** Take 15 minutes. Draw the frontier, the workers, the URL state store and the output path. List the scale and failure assumptions that decide how the workers coordinate. Then explain one trade-off between throughput and control.

## Assumptions

- **Scale:** The site has 10 million URLs. An average page is 100 KB of text, holds 100 links and takes 0.5 seconds to fetch.
- **Request rate:** The site owner accepts 200 requests per second. Confirm this number, because it sets the crawl time.
- **Hostname rule:** Hostnames are compared exactly and without case, so `www.site.test` and `site.test` are different. The port and scheme are not part of the scope test, because the rule names only the hostname.
- **URL identity:** URLs that differ only in the fragment are one URL. The crawler also lowercases the host and drops default ports. It keeps query strings unchanged, because a query can select a different page. The source leaves the fragment case open.
- **Relative links:** `parse_urls` sees only the text, so it cannot resolve a relative link. The crawler resolves each link against the URL of the page.
- **Redirects:** `fetch_page` follows redirects inside the site and rejects a redirect to another hostname. In production I would ask for a richer helper that returns the status, headers and final URL.
- **Errors:** `fetch_page` raises an exception on failure. The exception type or status separates temporary failures from permanent ones. The helper also enforces a 10-second timeout.
- **Meaning of once:** Each URL has one accepted result. A worker that dies in the middle of a fetch can cause a second request, because no system can prevent that.
- **Retries:** A URL gets 5 attempts in total. This is a starting value to tune.
- **Failed pages:** The crawl continues past them and reports them. Pages that only a failed page links to stay unknown.
- **Output:** The result is the list of URLs with their final state, plus the stored page text. The crawl survives a restart.
- **Freshness:** This is a one-time crawl. Regular revisits are an extension.
- **JavaScript:** The helper returns the text as the server sent it. Rendering is out of scope.
- **Site rules:** The crawler obeys the site's published robots rules, even though the source does not mention them.
