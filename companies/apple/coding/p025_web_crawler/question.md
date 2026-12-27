# p025: Multithreaded web crawler

**Metadata:** kind coding | topic graph traversal, topological order and union-find | role Software Engineer | level untagged | round untagged | reported Sep 2026 | mentions 1

**Source:** a reported Apple interview (Sep 2026). Only a one-line mention was available. It says that the candidate had to write a multithreaded web crawler and run it live, after being told to expect easy to medium problems. The rules below follow the well-known standard form of this problem, and they are not confirmed by the report.

## Problem

You get a start URL and a helper named `get_urls`. The call `get_urls(url)` downloads one page and returns the URLs that the page links to. The call blocks while the page loads, and it is safe to call from several threads at once.

Write `crawl(start_url, get_urls, max_workers)`. It returns every page that can be reached from the start page by following links that stay on the start page's hostname. These rules apply:

- The start page is part of the answer.
- A link to another hostname is ignored, and that page is never downloaded.
- Each page is downloaded exactly once, even when many pages link to it or when links form a loop.
- Up to `max_workers` downloads run at the same time, and no more than that.
- A slow page must not hold up other known pages while a worker is free.
- The function returns only after all the work is done, and it leaves no download running.

The code has to run in the interview, so you also need a small fake `get_urls` to try it with.

## Examples

The source shows no examples. All of these are mine.

**Example 1:** The start URL is `http://shop.example/`.

| Page | Links on the page |
|---|---|
| `http://shop.example/` | `http://shop.example/a`, `http://shop.example/b`, `http://ads.example/x` |
| `http://shop.example/a` | `http://shop.example/c`, `http://shop.example/` |
| `http://shop.example/b` | `http://shop.example/c` |
| `http://shop.example/c` | none |
| `http://ads.example/x` | `http://shop.example/hidden` |

The answer is `http://shop.example/`, `http://shop.example/a`, `http://shop.example/b` and `http://shop.example/c`. The page `/hidden` is missing because only a page on another hostname links to it.

**Example 2:** The start URL is `http://solo.example/`, and it links only to `http://ads.example/x`. The answer is `http://solo.example/` alone.

**Example 3:** The start URL is `http://shop.example/`, and it links to `http://news.shop.example/`. The answer is `http://shop.example/` alone, because a subdomain is a different hostname.

## Constraints

The source gives no limits. The page count and the download time follow the standard form as I remember it. The other two limits are my choices for practice.

- There are 1 to 1,000 reachable pages.
- One download takes about 15 milliseconds, and all other work is short next to it.
- `max_workers` is an integer of at least 1.
- Use the Python standard library only.

## Variants

The source lists no variants. These are mine, and `solution.py` has code for each one.

1. **Your own threads:** Write `crawl_with_own_threads` with the same contract, but do not use a ready-made thread pool.
2. **Depth limit:** Write `crawl_to_depth(start_url, get_urls, max_depth, max_workers)`. It returns the pages whose shortest link path from the start has at most `max_depth` links.
3. **Failing pages:** Write `crawl_with_retries(start_url, get_urls, max_attempts, max_workers)`. A failed download is tried again, up to `max_attempts` tries in total. The result lists the downloaded pages and the failed pages separately.
4. **Same page, different spelling:** Write `crawl_distinct_pages`. It treats `HTTP://Shop.example`, `http://shop.example/` and `http://shop.example/#top` as one page.

## Follow-ups

The source lists no follow-ups. These are likely ones that I added.

1. How does your crawler know that it is finished?
2. Why do threads help in Python, given the global interpreter lock? When would you use `asyncio` or processes?
3. How do you pick the number of workers?
4. How do you avoid overloading the site?
5. What changes when one download hangs forever?
6. How would you crawl billions of pages with many machines?
7. How do you test this code?

## Assumptions

1. **Hostname rule:** Two URLs match when their hostnames are equal without regard to letter case. The scheme and the port are ignored. A subdomain is a different hostname.
2. **URL identity:** The base problem compares URLs as exact strings, so `http://shop.example` and `http://shop.example/` are two pages. Variant 4 relaxes this rule.
3. **Output order:** The order does not matter in the standard form. I return a sorted list so that results are easy to compare.
4. **Bad start URL:** A start URL that is not an absolute `http` or `https` URL with a hostname raises `ValueError`.
5. **Bad links:** A link that breaks the same rule, such as `mailto:me@shop.example` or `/a`, is ignored. The helper is expected to return absolute URLs.
6. **Errors:** In the base problem and in variants 1, 2 and 4, an exception from `get_urls` stops the crawl and reaches the caller. No new download starts after the crawler sees the error, but running ones finish first.
7. **Depth:** The start page has depth 0. A page at exactly `max_depth` is included, and it is not downloaded. A negative `max_depth` raises `ValueError`.
8. **Depth and slow pages:** The depth variant may wait for all pages at one depth before it starts the next depth.
9. **Retries:** Only ordinary exceptions (`Exception`) are retried, and the retry starts at once. A page that fails every time counts as failed and gives no links.
10. **Counts:** `max_workers` and `max_attempts` must be integers of at least 1, or the call raises `ValueError`. `True` and `False` are not accepted as integers.
11. **Clean form:** Variant 4 puts the scheme and hostname in lower case, removes the default port and the fragment, and turns an empty path into `/`. It keeps the query string and the letter case of the path. Results and downloads use the clean form.
