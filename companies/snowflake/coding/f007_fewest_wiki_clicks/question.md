# f007: Shortest click path between wiki pages

**Metadata:** kind coding | topic graph traversal, topological order and union-find | roles SWE | level IC1 in one account, otherwise untagged | round phone screen and onsite coding, 50 minutes | reported Sep 2026 (latest) | mentions 4 | difficulty medium

**Source:** a reported Snowflake interview (Sep 2026). The full question page was available. A trend guide from November 2026 also lists this question with 2 mentions since May 2026.

## Problem

You are looking at a wiki whose pages link to each other. You cannot see the whole wiki. You only have a helper, `get_linked_pages(uri)`, which takes the URI of one page and returns a list with the URI of every page that it links to.

Given `start_uri` and `target_uri`, return the smallest number of clicks that takes a reader from the start page to the target page. One click follows one link. You only have to return the count, and returning the route itself is optional.

Pages may link back to pages that you have already seen, so your code must not go around in circles.

Write this function:

`shortest_clicks(start_uri, target_uri, get_linked_pages) -> int`

The source calls `shortest_clicks(start_uri, target_uri)` and treats the helper as a global function. This entry passes the helper as a third argument so that tests can replace it.

## Examples

**Example 1 (from the source):**

| Call | Result |
|---|---|
| `get_linked_pages("A")` | `["B", "C"]` |
| `get_linked_pages("B")` | `["D"]` |
| `get_linked_pages("C")` | `["D", "E"]` |
| `get_linked_pages("D")` | `[]` |

`shortest_clicks("A", "D")` returns `2`. The source does not show the links of page E, and the answer does not depend on them.

The other examples are mine. They use this wiki of six pages:

| Page | Links |
|---|---|
| `Home` | `Snow`, `Ice`, `Home` |
| `Snow` | `Water`, `Home` |
| `Ice` | `Water`, `Glacier` |
| `Water` | `Ocean` |
| `Glacier` | `Ocean`, `Ice` |
| `Ocean` | none |

| Example | start | target | Result | Reason |
|---|---|---|---|---|
| 2 | `Home` | `Ocean` | `3` | One route is Home, Snow, Water, Ocean. |
| 3 | `Home` | `Home` | `0` | The reader is already there. |
| 4 | `Ocean` | `Home` | `-1` | Ocean has no links, and a link works in one direction only. |
| 5 | `Glacier` | `Water` | `2` | The route is Glacier, Ice, Water. |

## Constraints

The source gives no size limits. It does say that a call to `get_linked_pages` is the expensive step, so the number of calls matters most. These limits are my choices for practice.

- Up to 100,000 pages can be reached from the start page.
- The shortest route can be tens of thousands of clicks long.
- A page can link to itself, and it can list the same link more than once.
- Use the Python standard library only.

## Variants

The first three come from the source. The last one is mine, and it combines the base question with the threading follow-up.

1. **Toy helper:** Some rounds ask you to write your own `get_linked_pages` that answers from a dictionary in memory, so that you can run your code from end to end. Write `make_get_linked_pages(links)`.
2. **Return the route:** The IC1 screen asked for the click count first and then for the actual shortest route. It asked for a space-optimal approach that uses backtracking. Write `shortest_click_path(start_uri, target_uri, get_linked_pages)`. In that round only five minutes were left, and the interviewer at first accepted an explanation without finished code. The round had no threading follow-up.
3. **Crawl everything:** There is a start page and no target. Return every page that can be reached. Explain how a depth-first traversal can fail here and why a breadth-first one may be better. Then use several threads, and still ask for each page only once. Write `crawl_all(start_uri, get_linked_pages)` and `crawl_all_parallel(start_uri, get_linked_pages, max_workers)`.
4. **Click count with threads (mine):** Write `shortest_clicks_parallel(start_uri, target_uri, get_linked_pages, max_workers)`. The answer must stay correct when the helper calls finish in any order.

## Follow-ups

The first four come from the source. The last three are mine.

1. The link API can now fail (the source calls this version `get_all_links`). Which operational problems do you expect, and how do you handle them? The IC1 discussion covered throttling, network bandwidth and slow calls.
2. What changes when the API has a rate limit? The source suggests batching and caching.
3. How do you split the traversal across threads and still ask for each page only once?
4. How do the threads know that all the work is done?
5. Would searching from both ends help? The source calls this worth a mention and rarely required.
6. What if the wiki is too large to explore fully?
7. How would you test this code?

For practice, write four small helpers for follow-ups 1 and 2: `with_retries`, `with_cache`, `with_rate_limit` and `shortest_clicks_batched`. Their signatures are in `exercise.py`. `with_cache` remembers only successful answers and returns a new list for each request. `shortest_clicks_batched` takes a helper that accepts a list of at most `batch_size` URIs and returns a mapping from each URI to its links.

## Assumptions

1. **Unreachable target:** The source leaves the choice between `-1` and `None` to the interviewer. The count functions return `-1`, and the route function returns an empty list.
2. **Start equals target:** The count is `0` and the route is `[start_uri]`. The helper is not called, so this holds even when the page links to itself.
3. **Ties:** When several shortest routes exist, any one of them is accepted.
4. **Direction:** A link works only from the page that holds it to the page that it names.
5. **URI identity:** Two URIs are the same page only when the strings are equal. Case, fragments and redirects are not normalized.
6. **Bad input:** A start or target URI that is not a string, or that is empty, raises `ValueError`. A worker count, batch size or attempt count that is not an integer of at least 1 raises `ValueError`, and `True` does not count as 1. A `first_wait` or `min_gap` that is negative or not finite raises `ValueError`. `shortest_clicks_batched` raises `ValueError` when it needs the links of a page and the answer to the batch leaves that page out. The helper itself is trusted to return a list of non-empty strings.
7. **Cost rule:** The functions call the helper at most once per page. The count and route functions call it only for pages that are fewer clicks from the start than the target is.
8. **Errors:** An exception from the helper stops the work and reaches the caller. No partial answer is returned. One case differs. `shortest_clicks_parallel` may ask for a page that `shortest_clicks` does not ask for. It may ignore an error from such a page and return the correct count.
9. **Threads:** The source does not say whether the helper is safe to call from several threads. I assume that it is.
10. **Pages without an entry:** The toy helper returns an empty list for a page that its dictionary does not contain.
11. **Crawl result:** The start page is part of the result. The order does not matter, so the crawl functions return a set.
12. **Retries:** Only `TransientApiError` is tried again. The attempt count includes the first call. The wait doubles after each failure, and there is no wait after the last one.
13. **Rate limit:** Two calls that start exactly `min_gap` seconds apart are allowed. A gap of `0` means no limit.
