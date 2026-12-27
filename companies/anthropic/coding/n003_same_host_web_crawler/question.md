# n003: Crawl every page on one hostname, first serially and then concurrently

**Metadata:** kind coding | topic graph traversal, topological order and union-find | roles SWE, MLE, Infra Eng | level not given | round phone screen and onsite coding, 55 minutes | reported Oct 2026 (last asked 28 Oct 2026) | mentions 15 | difficulty medium

**Source:** a reported Anthropic interview (Oct 2026). The problem rules, one variant and the pitfalls were visible. The source's own solution was collapsed, and only the titles of its four follow-ups could be read. This is one of two problems that share the label "coding question 1", and the other one is n001 (image_processing_pipeline). The recruiter's note is the same for both, and the recruiter usually does not say which one you will get. Prepare both.

## Problem

You get a start URL and a parser object. The call `htmlParser.getUrls(url)` downloads one page and returns the list of URLs that the page links to. The interviewer supplies the parser, so you do not write any HTML or network code.

Write this function:

```python
def crawl(startUrl: str, htmlParser: HtmlParser) -> list[str]
```

It returns every URL that can be reached from `startUrl` under these rules:

- A URL counts only when its hostname is exactly equal to `urlparse(startUrl).hostname`. Other URLs are neither returned nor fetched.
- No URL is fetched twice, even though pages can link back to each other in cycles.
- The start URL is part of the answer.

The round has two parts:

1. **Part 1:** Write `crawl` with a single thread, run it, and discuss it briefly.
2. **Part 2:** Rewrite it so that several pages are fetched at the same time. Most of the round goes into this part. Call it `crawl_concurrent(startUrl, htmlParser, max_workers)`, and run at most `max_workers` fetches at once. (The function name and the worker argument are mine.)

The code must run in CodeSignal. The source says that the tests pass when the number of returned URLs is under a bound, and that the bound is often 100. It does not show the exact check.

## Examples

The source shows one pair of URLs and no worked example.

**Source pair:** `http://x.com/p#section` and `http://x.com/p#section2`. You are expected to ask whether these are one page or two. Under the rules of Part 1 as written here they are two URLs. Under the fragment variant below they are one page, `http://x.com/p`.

The next three examples are mine.

**Example 1:** The start URL is `http://shop.example/`.

| Page | Links on the page |
|---|---|
| `http://shop.example/` | `http://shop.example/a`, `http://shop.example/b`, `http://ads.example/x` |
| `http://shop.example/a` | `http://shop.example/c`, `http://shop.example/` |
| `http://shop.example/b` | `http://shop.example/c` |
| `http://shop.example/c` | none |
| `http://ads.example/x` | `http://shop.example/hidden` |

The answer is `http://shop.example/`, `http://shop.example/a`, `http://shop.example/b` and `http://shop.example/c`, in any order. The page `/hidden` is missing because only a page on another hostname links to it.

**Example 2:** The start URL is `http://solo.example/`, and it links only to `http://ads.example/x`. The answer is `http://solo.example/` alone.

**Example 3:** The start URL is `http://shop.example/`, and it links to `http://news.shop.example/`. The answer is `http://shop.example/` alone, because a subdomain is a different hostname.

## Constraints

- From the source: all links use `http` and carry no port number, unless the interviewer says otherwise.
- From the source: the link graph can contain cycles.
- From the source: use the supplied `getUrls`. Your own HTML parser and text encoding problems are out of scope.
- From the source: language documents and web search are allowed. CodeSignal replaced Replit in 2025, and it shows no lint errors before a run. The interviewer watches how you choose between a thread pool and `asyncio`, so pick one and defend it.
- My choices for practice: there are at most a few thousand pages, one fetch takes far longer than all other work on a page, `max_workers` is an integer of at least 1, and only the Python standard library is used.

## Variants

1. **Ignore fragments (from the source):** Everything after `#` must be removed before URLs are compared and deduplicated. A phone screen in September 2026 tested other hostnames, URLs with fragments, and cycles after the concurrent rewrite. Write `crawl_ignoring_fragments(startUrl, htmlParser, max_workers)`, which is concurrent and returns URLs without fragments.
2. **Coroutines (from the source's practice advice):** Assume that `getUrls` is a coroutine method. Write `async def crawl_async(startUrl, htmlParser, max_in_flight)` with the same result, and with at most `max_in_flight` fetches at once.
3. **Your own threads (mine):** Write `crawl_with_own_threads(startUrl, htmlParser, max_workers)` with the same contract as `crawl_concurrent`, but without a ready-made thread pool.

## Follow-ups

Only the titles of the first four were visible in the source, so the wording is mine.

1. **Concurrent version:** Where are the race conditions, and how does the crawler know that it is finished?
2. **CPU bound versus IO bound:** Would you use threads, processes or `asyncio` here? What changes if parsing becomes the slow part?
3. **Distributed crawler:** How do you spread the crawl over many machines, remove duplicates across them, and stay polite to each host?
4. **Coroutine semantics:** When does a coroutine give up control? Does your async version need a lock? What happens when somebody calls a blocking function inside it?

These two are likely extras that I added.

5. What happens when one fetch fails or never returns?
6. How do you test this code?

## Assumptions

1. **Hostname rule:** I compare `urlparse(url).hostname` values. That property is in lower case and leaves out the port, so letter case and ports in the hostname part do not matter. The scheme is not checked, because the source says that all links use `http`. A subdomain is a different hostname.
2. **URL identity:** In the base problem two URLs are equal only when their strings are equal. So `http://x.com/p#section`, `http://x.com/p` and `http://x.com/p/` are three URLs.
3. **Fragment rule:** The variant removes the first `#` and everything after it, and changes nothing else. An empty fragment such as `http://x.com/p#` becomes `http://x.com/p`. The start URL is cleaned in the same way. The parser is called with cleaned URLs only. Other normalization is out of scope.
4. **Output order:** Any order is fine, and each URL appears once.
5. **Size bound:** I treat the bound as a check inside the tests, so the code has no page limit.
6. **Bad start URL:** A start URL without a hostname raises `ValueError`.
7. **Bad links:** A link without a hostname, such as `/a` or `mailto:me@shop.example`, or a link that `urlparse` rejects, is ignored. The parser is expected to return absolute URLs.
8. **Parser:** `getUrls` blocks during the download and may be called from several threads at once. A page without links gives an empty list.
9. **Slow pages:** A slow page must not hold up other known pages while a worker is free.
10. **Errors:** An exception from `getUrls` stops the crawl and reaches the caller. No new fetch starts after the crawler sees the error. Threads that are already running finish first, and coroutines that are already running are cancelled.
11. **Counts:** `max_workers` and `max_in_flight` must be integers of at least 1, or the call raises `ValueError`. `True` and `False` are not accepted.
12. **End of the call:** Every version returns only after all of its fetches have ended.
