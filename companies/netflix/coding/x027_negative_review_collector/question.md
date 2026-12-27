# x027: Collect negative reviews from a chain of pages

**Metadata:** kind: coding | topic: arrays, hashing and prefix sums | roles: Software Engineer | level: not stated | round: not stated | reported month: Apr 2026 | mentions: 1 | difficulty: not stated

**Source:** This is a reported Netflix interview (Apr 2026). Only a table row in a trend guide was available. It gives a title, an object-oriented design label, a mention count and three short topics: a chain of URLs, a keyword filter and a follow-up about scale. No full report was available. Every other detail below is this bank's simplest reading.

## Problem

A site shows its movie reviews across many pages. Each page holds some reviews and the URL of the next page. The last page has no next URL.

Design classes that start from one URL, follow the chain to its end, and collect the negative reviews. A review is negative when its text contains at least one word from a given list of negative keywords.

The caller gives you a function that reads one page, so your code needs no network. Use these types.

- `Review(review_id, movie, text)` is one review. All three fields are strings.
- `Page(reviews, next_url)` is one page. `next_url` is `None` on the last page.
- `FetchError` is the error that the page reader raises when a page cannot be read.

**Classes to write:**

- `KeywordMatcher(keywords)` has a method `matches(text) -> bool`.
- `NegativeReviewCollector(fetch, matcher)` has a method `collect(start_url) -> list[Review]`. Here `fetch(url)` returns a `Page`.

Return the negative reviews in reading order: page by page, and from top to bottom within a page.

## Examples

The source shows no example. All examples here were written for this bank. The keywords are `awful`, `boring` and `waste`.

| Page | Reviews | Next URL |
|---|---|---|
| `p1` | `r1`: "Boring from start to end." and `r2`: "I loved it" | `p2` |
| `p2` | `r3`: "Never boringly slow" | `p3` |
| `p3` | `r4`: "What a WASTE!" and `r5`: "awful, just awful" | none |

| Call | Ids of the returned reviews | Reason |
|---|---|---|
| `collect("p1")` | `r1`, `r4`, `r5` | `boringly` is a different word from `boring`. The review `r5` appears once. |
| `collect("p2")` | `r4`, `r5` | The chain is read from the given page onward. |

In a second site, page `a` holds `r1` ("awful") and points to `b`. Page `b` holds `r2` ("awful") and points back to `a`. The call `collect("a")` returns `r1`, `r2` and reads each page once.

## Constraints

The source gives no limits. These are this bank's.

- A chain can have 20,000 pages or more.
- A page can hold no reviews and still have a next URL.
- The keyword list can hold thousands of words.
- One call to `fetch` is far slower than checking one page of text.

## Variants

All five variants were added for this bank. The source mentions none.

1. **Stream:** The caller may stop early. Write `iter_negative(start_url)`, which returns an iterator over the same reviews. A page is fetched only when the caller needs a review from it. In the first example, taking one review fetches only `p1`.
2. **Unique reviews:** The same review can appear on two pages. Write `collect_unique(start_url)`, which returns one review per `review_id`.
3. **Phrases:** A keyword may have several words, such as `waste of time`. Write `PhraseMatcher(phrases)` with the same `matches(text)` method. "A waste of time." matches, and "waste of my time" does not.
4. **Limits, retries and resume:** Write `run(start_url, *, max_pages=None, max_attempts=1)`, which returns a `RunResult` even when a page cannot be read. Write `resume(result, *, max_pages=None, max_attempts=1)`, which continues from that point without reading the old pages again. In the first example, `run("p1", max_pages=2)` returns `r1`, the pages `p1` and `p2`, the stop reason `page_limit` and the next URL `p3`.
5. **Many chains:** Write `collect_many(start_urls, workers)`, which returns one list for each start URL. Several chains are read at the same time. Two chains may join, and no URL may be fetched twice in one call.

## Follow-ups

1. This follow-up comes from the source, which only says that it is about scale. How does the design work for a very large number of pages and reviews?
2. This follow-up is added for study. New reviews arrive while you read the chain. What can go wrong?
3. This follow-up is added for study. The list of negative keywords changes every week. What do you change in the design?
4. This follow-up is added for study. How good is a keyword list at finding negative reviews, and how would you improve it?
5. This follow-up is added for study. The next URL comes from the page itself. Which checks belong in a real page reader?

## Assumptions

- **Page format:** The source does not give it. `fetch` turns a URL into a `Page`, so parsing stays outside the collector.
- **Word:** A word is a longest run of letters and digits in any script. An accent belongs to its letter. Spaces, punctuation, hyphens, apostrophes and underscores separate words. So "not_bad" and "bad's" both contain the word `bad`.
- **Matching:** A keyword must equal a whole word. Upper and lower case do not matter, and the two Unicode spellings of an accented letter are equal.
- **Keywords:** Each keyword must be exactly one word after the same split, so `isn't` and `too long` raise `ValueError` in `KeywordMatcher`. Surrounding punctuation is ignored. An empty list is allowed and matches nothing. One plain string in place of the list raises `ValueError`.
- **Fields checked:** Only the review text is checked. The movie title is not, because a title can contain a keyword.
- **Several matches:** A review with several keywords is returned once.
- **Loop:** The chain ends just before a URL that was already read. This is not an error. Two URLs are the same only when the strings are equal.
- **Failed read:** `collect`, `iter_negative` and `collect_unique` let the error reach the caller. `collect` then returns nothing, and `iter_negative` has already delivered the earlier reviews.
- **Repeated reviews:** `collect` keeps every copy. `collect_unique` keeps the first negative copy, even when an earlier copy with the same id was not negative.
- **Phrases:** The words of a phrase must be next to each other and in the same order. Only separators may stand between them. `isn't good` is a phrase of three words here.
- **Run result:** `RunResult` has the fields `reviews`, `pages`, `stopped` and `next_url`. `stopped` is `end`, `loop`, `page_limit` or `failed`. `next_url` is the URL that was not read, and it is `None` only at the end.
- **Order of stop reasons:** When the page limit is reached on the last page, the reason is `end`. When the next URL was already read, the reason is `loop`.
- **Resume:** The new result includes the old one. `max_pages` counts only the pages of the new call. A finished result comes back unchanged.
- **Retries:** Only `FetchError` is retried. `max_attempts` counts all calls for one page, including the first.
- **Many chains:** Each list equals the result of `collect` for that start URL, so a shared page adds its reviews to both lists. When chains fail, the caller gets the error of the first failing chain in input order.
- **Invalid input:** `ValueError` is raised for an empty or non-string URL, a review field that is not a string, a `fetch` result that is not a `Page`, and a limit that is not an integer of at least 1. Booleans do not count as integers here.
