# u049: Restaurant open status and delivery zone APIs

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** Software Engineer | **Level:** Senior | **Round:** onsite coding 1 | **Difficulty:** untagged | **Reported month:** Jul 2026 | **Mentions:** 1

**Source:** a reported Uber interview (Jul 2026). The report was posted in July, and its heading places the interview in June. Only a short summary was available. It gives four method names and the order in which they were asked. It gives no parameters, data model, limits or examples. A trend list adds the keywords "api design" and "interval".

**What is reconstructed:** Every rule below is mine and is written for practice. In a real round, ask the interviewer what the four methods mean before you write code.

## Problem

Restaurants stand on a long street, and each one has an integer position. All of them are closed at the start. Build a class `RestaurantMap` that records openings and answers questions about them.

**First part (the source asked for these three first):**

- `openRestaurant(position, reach=0)` opens the restaurant at `position`. It returns `True` when the restaurant was closed before, and `False` when it was already open.
- `countOpenRestaurant(left, right)` returns how many open restaurants have a position from `left` to `right`, with both ends included.
- `hasOpenRestaurant(left, right)` returns whether at least one open restaurant has a position in that range.

**Second part (the source asked for this one as the follow-up):**

- `countDeliveryZone()` returns the number of separate delivery zones.

An open restaurant delivers to every point from `position - reach` to `position + reach`, with both ends included. When two of these stretches share at least one point, they belong to the same delivery zone. Zones also join through a chain of restaurants. The `reach` value matters only for this method.

The calls arrive one at a time and in any order, so you cannot wait for the full list of openings.

## Examples

The source has no examples. All of these are mine.

**Example 1:**

| Call | Result |
|---|---|
| openRestaurant(2, 1), which covers 1 to 3 | True |
| openRestaurant(10, 2), which covers 8 to 12 | True |
| countOpenRestaurant(0, 10) | 2 |
| hasOpenRestaurant(3, 9) | False |
| countDeliveryZone() | 2 |
| openRestaurant(5, 2), which covers 3 to 7 | True |
| countDeliveryZone() | 2 |
| openRestaurant(7, 1), which covers 6 to 8 | True |
| countDeliveryZone() | 1 |
| countOpenRestaurant(2, 7) | 3 |

**Example 2:** This one shows the touching rule and a repeated opening.

| Call | Result |
|---|---|
| openRestaurant(0, 1), which covers -1 to 1 | True |
| openRestaurant(2, 1), which covers 1 to 3 | True |
| countDeliveryZone() | 1 |
| openRestaurant(5, 1), which covers 4 to 6 | True |
| countDeliveryZone() | 2 |
| openRestaurant(5, 9) | False |
| countDeliveryZone() | 2 |

**Example 3:** On a new map, `countOpenRestaurant(-5, 5)` is 0, `hasOpenRestaurant(-5, 5)` is False and `countDeliveryZone()` is 0.

## Constraints

The source gives no limits. These are mine.

- Positions and range ends are integers from $-10^9$ to $10^9$.
- `reach` is an integer from 0 to $10^9$.
- There are at most $10^5$ calls in total.

## Variants

All three variants are mine. The second and third are other plausible readings of the same method names.

1. **Restaurants that close again:** Write `ClosableRestaurantMap(reach)`, where every restaurant has the same reach. Its `openRestaurant(position)` takes no reach. Add `closeRestaurant(position)`, which returns `True` when the restaurant was open before and `False` otherwise. The other three methods keep their meaning.
   - With `reach = 1`, opening 0, 2 and 4 gives one zone. Closing 2 then gives two zones.
2. **Opening hours as the intervals:** Write `RestaurantHours()`. The call `openRestaurant(start, end)` adds one more restaurant that is open from minute `start` up to, but not including, minute `end`. `countOpenRestaurant(time)` returns how many are open at that minute, and `hasOpenRestaurant(time)` returns whether any is open.
   - After `openRestaurant(540, 720)` and `openRestaurant(600, 780)`, the count is 1 at 540, 2 at 600, 1 at 720 and 0 at 780.
3. **City blocks on a grid:** Write `RestaurantGrid(rows, cols)`. `openRestaurant(row, col)` opens one block and returns whether it was closed before. `countOpenRestaurant()` counts all open blocks, and `hasOpenRestaurant(row, col)` checks one block. `countDeliveryZone()` counts the groups of open blocks that connect up, down, left or right. Entry u004 studies this kind of grid in depth.
   - On a 2 by 3 grid, opening (0, 0) and (0, 2) gives two zones. Opening (0, 1) then gives one zone.

## Follow-ups

The first one comes from the source. The others are mine.

1. Add `countDeliveryZone()` after the first three methods work.
2. Which parts of your design change when restaurants can close and every restaurant has its own reach?
3. How would you count only the zones that touch a range from `left` to `right`?
4. How would you support a real map with two dimensions?
5. Reads are far more common than openings, and many threads call the object. What do you change?

## Assumptions

- **Meaning of the names:** The street model is a study assumption, and no source confirms it.
- **Identity:** A position holds at most one restaurant, so the position identifies it.
- **Repeated opening:** Opening an open restaurant returns `False` and changes nothing. The first reach stays.
- **Range ends:** Both ends of a query range are included. A range with `left == right` checks one position. A range with `left > right` raises `ValueError`.
- **Touching zones:** Two stretches that share only one end point join. The stretches 1 to 3 and 4 to 6 stay separate, because the points between 3 and 4 are not covered.
- **Zero reach:** A restaurant with reach 0 covers one point. It is a zone of its own unless another stretch contains that point.
- **Queries use positions:** `countOpenRestaurant` looks at where a restaurant stands. It ignores how far the restaurant delivers.
- **Opening hours:** The start minute is open and the end minute is closed. `start >= end` raises `ValueError`, so a stretch of zero length is rejected. Two identical calls add two restaurants. Hours past midnight use minutes above 1440.
- **Grid:** Corners do not connect blocks. `rows` or `cols` below 1 raises `ValueError`, and so does a block outside the grid, including one with a negative index.
- **Bad values:** A value that is not an integer raises `ValueError`, and `True` and `False` are not accepted as integers. A negative reach raises `ValueError`. A rejected call changes nothing.
- **Upper limits:** The code does not reject values beyond the limits in Constraints.
