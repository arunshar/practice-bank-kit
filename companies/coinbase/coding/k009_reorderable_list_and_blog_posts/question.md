# k009: Frontend assessment with a reorderable list and sorted blog posts

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Difficulty:** untagged | **Roles:** Frontend | **Level:** untagged | **Round:** CodeSignal online assessment | **Reported:** May 2026 | **Mentions:** 2

**Source:** a reported Coinbase interview (May 2026). Only a short summary was available. It names CodeSignal, the three frameworks, a list with reordering, and blog posts with an API and sorting. The signatures, the rules and the examples below are this bank's own.

## Problem

You build small components in React, Vue or Angular. The summary names two tasks.

**Task 1, reorderable list:** Show a list of items, and let the user change the order of the items.

**Task 2, blog posts:** Load blog posts from an API, show them, and let the user sort them.

This entry practices the state logic behind both components in Python, so that tests can check it. Then you write the real component in your framework.

Part A models the list. No function here changes its input.

- `move_up(items, index)` returns the new order after the item at `index` moves one place toward the front.
- `move_down(items, index)` returns the new order after the item at `index` moves one place toward the back.
- `button_states(items)` returns one pair `(can_move_up, can_move_down)` for each row.

Part B models the posts. A post is a dictionary with the keys `id`, `title`, `author` and `published_at`.

- `parse_posts(payload)` checks the decoded API response and returns clean posts in the same order.
- `sort_posts(posts, field, descending=False)` returns the posts in the order that the screen shows.
- `next_sort(field, descending, clicked)` returns the pair `(field, descending)` that holds after the user clicks a column header.
- `PostFeed()` holds the state of the component. It has three attributes and five methods:
  - `status` is `"idle"`, `"loading"`, `"ready"` or `"error"`. `error` is the message or `None`. `sort` is the current pair `(field, descending)`.
  - `start_request()` begins a load and returns its request id, which is 1, 2, 3 and so on.
  - `receive(request_id, payload)` handles an answer from the API, and `fail(request_id, message)` handles a failure. Each returns whether it changed the feed.
  - `click_header(field)` applies a click on a column header.
  - `visible_posts()` returns copies of the loaded posts in the order that the screen shows.

## Examples

The source shows no examples. All of these were written for this bank.

**Example 1:** moving by one place

```text
items = ["BTC", "ETH", "SOL"]
move_up(items, 2)    -> ["BTC", "SOL", "ETH"]
move_down(items, 0)  -> ["ETH", "BTC", "SOL"]
move_up(items, 0)    -> ["BTC", "ETH", "SOL"]
button_states(items) -> [(False, True), (True, True), (True, False)]
```

**Example 2:** sorting three posts

```text
id  title     author  published_at
1   Wallets   Mia     2026-03-02
2   custody   Leo     2026-04-10
3   Staking   Mia     2026-03-02

sort by title, ascending          -> ids 2, 3, 1
sort by published_at, descending  -> ids 2, 1, 3
sort by author, descending        -> ids 1, 3, 2
```

**Example 3:** clicking headers

```text
next_sort("published_at", True, "published_at") -> ("published_at", False)
next_sort("published_at", True, "title")        -> ("title", False)
```

**Example 4:** two requests that overlap

```text
first = feed.start_request()
second = feed.start_request()
feed.receive(second, new_payload)  -> True, and the new posts show
feed.receive(first, old_payload)   -> False, and nothing changes
```

## Constraints

The source gives no numeric limits. This bank uses these limits:

- A list holds 0 to 10,000 items, and labels may repeat.
- A response holds 0 to 10,000 posts.
- A post id is a positive integer, and ids are unique within one response.
- `published_at` is a real calendar date written as `YYYY-MM-DD` with ASCII digits.
- The sort fields are `title`, `author` and `published_at`.

## Variants

- **Framework (from the source):** The candidate can work in React, Vue or Angular.
- **Later round (from the source):** The onsite rounds of the frontend track also include a trading screen that is built from an animated mockup. That is k023 in this bank.
- **Move to a position (added for practice):** `move_item(items, from_index, to_index)` returns the order in which the moved item sits at `to_index`.
- **Drag and drop (added for practice):** `drop_in_gap(items, from_index, gap)` receives the gap where the user lets go. Gap 0 is before the first row, and gap `len(items)` is after the last row. Gaps are counted before the item is lifted. For `["a", "b", "c", "d"]`, dropping row 0 into gap 2 gives `["b", "a", "c", "d"]`.

## Follow-ups

The source reports none. These are likely ones that we wrote.

1. How do you choose the key of each row, and what goes wrong with the array index?
2. How can a keyboard or screen reader user reorder the list?
3. How do you save the new order on the server, and what happens when the save fails?
4. When should the server sort the posts?
5. What changes when the list has 100,000 rows?
6. How would you test the two components?

## Assumptions

1. **Reorder control:** The source does not say how the user reorders. The base uses Up and Down buttons, and drag and drop is a variant.
2. **Ends of the list:** Moving the first item up or the last item down returns an unchanged copy. The order does not wrap around.
3. **Bad positions:** A position that is negative, too large, or not a plain integer raises `ValueError`. `True` and `False` are not positions.
4. **No movement:** `move_item` with equal positions returns an unchanged copy. `drop_in_gap` does the same for the two gaps that touch the lifted row.
5. **Response shape:** The payload is a list of objects with the four keys. Extra keys are dropped. Anything else that breaks the constraints raises `ValueError`, but the limit of 10,000 posts is not checked. An empty title or author is allowed.
6. **Text order:** Titles and authors compare without regard to case, by code point after `str.casefold`. Real screens may want language rules.
7. **Ties:** Posts with equal sort values appear by ascending `id`, in both directions. Two titles that differ only in case are equal.
8. **Header clicks:** A click on the active column flips the direction. A click on another column starts ascending. An unknown field raises `ValueError`.
9. **First view:** `PostFeed` starts with status `idle`, no posts, and the newest posts first.
10. **Overlapping requests:** Only the latest request may change the feed, and only once. `receive` and `fail` return `False` and change nothing for an older or already answered request. A request id that was never handed out raises `ValueError`.
11. **Loading and errors:** The statuses are `idle`, `loading`, `ready` and `error`. Old posts stay visible during a reload and after a failure. The old error clears when a new request starts. A malformed payload for the current request puts the feed in `error`, and `receive` still returns `True`.
12. **One assessment or two:** The source does not say whether both tasks come together, so prepare for both.
