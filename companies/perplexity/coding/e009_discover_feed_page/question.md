# e009: Discover-style news feed page with infinite scroll

- **Kind:** coding
- **Topic:** arrays, hashing and prefix sums
- **Roles:** SWE
- **Level:** not stated
- **Round:** not stated, 120 minutes
- **Reported month:** not shown
- **Mentions:** 1
- **Source:** a reported Perplexity interview (month not shown)

**What was available:** Only a two-sentence summary, the tags and a second title were available. They give the task, the language and the main work areas. The API shape, the numbers, the examples and the Python model below are this bank's own additions.

## Problem

**The reported task:** You build a web page in TypeScript that looks and behaves like the Discover page of Perplexity, which is a feed of news cards. The interviewer gives you dummy data and helper functions that fetch it. You load the feed page by page and keep loading as the reader scrolls. You also split the page into sensible components and lay it out with CSS. The tags mention React and API integration, and the second title adds that the card layout repeats.

**The practice version:** The interview answer is front-end code, so first sketch the components, the data hook and the CSS. Then write the page logic in Python so that it can be tested:

1. `page_after(articles, cursor, limit)` plays the server. It returns the `Page` that follows a cursor.
2. `FeedLoader(page_size)` holds the state of one feed.
   - `start_load()` begins the next page and returns a `LoadRequest`, or `None` if a load may not start now.
   - `resolve(token, page)` applies the answer to that request and returns the number of articles added.
   - `reject(token, message)` records a failure and returns whether it applied.
   - `retry()` asks again for the page that failed.
   - `reset()` returns to an empty feed.
   - The properties `articles`, `status` and `error` describe what to draw. The status is `"idle"`, `"loading"`, `"error"` or `"done"`.
3. `should_load_more(scroll_top, viewport_height, content_height, threshold)` says whether the reader is close enough to the end.
4. `grid_columns(pattern)` and `card_slot(index, pattern)` place the cards. The pattern `(1, 3)` means one full-width card, then a row of three cards, and then the same again.

The data types are:

```text
Article(id: str, title: str)
Page(articles: tuple of Article, next_cursor: str or None)
LoadRequest(token: int, cursor: str or None, limit: int)
CardSlot(row: int, column: int, span: int)
```

The feed follows these rules:

- Only one request may be active at a time.
- A story appears once, even when two pages both contain it.
- An answer to an old request changes nothing.
- A failure keeps the loaded stories on the page, and only `retry()` continues after it.
- The feed ends when the server sends no next cursor.

## Examples

The source showed no examples. All of these are this bank's own.

**Example 1, the server:** The articles have the ids `a, b, c, d, e`, and the limit is 2.

| Cursor | Ids returned | Next cursor |
|---|---|---|
| `None` | a, b | `"b"` |
| `"b"` | c, d | `"d"` |
| `"d"` | e | `None` |

**Example 2, overlapping pages:** The page size is 3.

| Step | Result | Status after |
|---|---|---|
| `start_load()` | a request with cursor `None` | loading |
| `start_load()` again | `None` | loading |
| `resolve` with a, b, c and next cursor `"p2"` | 3 | idle |
| `start_load()` | a request with cursor `"p2"` | loading |
| `resolve` with c, d, e and next cursor `None` | 2 | done |

The feed then shows a, b, c, d, e.

**Example 3, the scroll trigger:** The viewport is 800 pixels tall, the content is 3000 and the threshold is 600.

| `scroll_top` | Pixels left below | Result |
|---|---|---|
| 0 | 2200 | `False` |
| 1599 | 601 | `False` |
| 1600 | 600 | `True` |

**Example 4, the layout with pattern `(1, 3)`:** The grid has 3 columns.

| Index | Row | Column | Span |
|---|---|---|---|
| 0 | 0 | 0 | 3 |
| 1 | 1 | 0 | 1 |
| 2 | 1 | 1 | 1 |
| 3 | 1 | 2 | 1 |
| 4 | 2 | 0 | 3 |

With the pattern `(2, 3)` the grid has 6 columns, and card 4 is at row 1, column 4, with span 2.

## Constraints

- The reported language is TypeScript, and the round lasts 120 minutes.
- The source gives no numeric limits. This bank assumes at most 10,000 loaded articles and at most 100 per page.
- The page size, the limit and every pattern value are integers of at least 1.
- Invalid numbers, an empty pattern and an unknown cursor raise `ValueError`.

## Variants

1. **Repeating layout (reported in a title only):** The cards follow a layout that repeats down the page. The source does not describe the layout, so `card_slot` accepts any pattern of row sizes.
2. **Drawing only part of a long feed (this bank's addition):** Write `visible_rows(row_count, row_heights, scroll_top, viewport_height, overscan)`. Row heights repeat with the pattern. Return the range `(first, stop)` of rows to draw, with `overscan` extra rows on each side. With heights `(400, 200)`, 10 rows, `scroll_top` 450 and a viewport of 500, the answer is `(1, 3)`. With `overscan` 1 it is `(0, 4)`.

## Follow-ups

The source reported no follow-ups. These are likely ones, written by this bank.

1. The server only supports page numbers or offsets. What goes wrong when new stories arrive, and what do you do?
2. The first page is shorter than the screen. How does the second page get loaded?
3. The reader switches from one topic tab to another while a request is active. What must happen?
4. The feed holds thousands of cards and scrolling becomes slow. What do you change?
5. How do you keep the page from jumping while images and new cards load?
6. How do you make the feed usable with a keyboard and a screen reader?
7. The reader opens a story and then presses Back. How do you restore the scroll position?
8. How would you test this page?

## Assumptions

1. **Fetch helper:** The real signature was not shown. This bank uses a cursor and a limit, and the answer holds the articles and the next cursor.
2. **Cursor:** It is an opaque string. `None` means the first page in a request and the end of the feed in an answer. An empty string is an ordinary cursor.
3. **Page size:** The caller chooses it. The server may return fewer articles than asked, or none, and the feed still continues if a next cursor is present.
4. **Repeated story:** Two articles are the same story when their ids are equal. The first copy keeps its place and its text.
5. **Repeated cursor:** An answer whose next cursor was already requested would loop forever. The feed adds nothing from it, and the status becomes `"error"`. A retry asks for the same page again.
6. **Old answers:** A token is valid only while its request is active. An answer after a failure, after a reset or for the second time does nothing.
7. **Scroll tie:** Exactly `threshold` pixels left counts as close enough. A negative `scroll_top` is allowed because some browsers report it during a bounce at the top.
8. **Layout:** The default pattern is `(1, 3)`. It is this bank's choice, because the reported layout is unknown. Rows and columns count from 0.
9. **Last row:** It may be only partly filled. Its cards keep their normal places.
10. **Touching rows:** In `visible_rows`, a row that only touches the edge of the viewport is not visible. A viewport of height 0 shows nothing, and the answer is then `(0, 0)` for any overscan.
11. **Row gaps:** `visible_rows` treats rows as stacked with no gap. A gap can be included in the row height.
12. **States on the page:** The source does not mention loading, error, empty or end states. This bank expects all four.
