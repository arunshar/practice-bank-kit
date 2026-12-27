# m054: Online assessment: inventory and warehouses

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** not stated | **Round:** online assessment, four levels | **Reported:** May 2026 | **Mentions:** 1

**Source:** a reported Meta interview (May 2026). Only two short summaries were available. One is a title with three keywords (the assessment platform, inventory, FIFO). The other is a short outline of the four levels, and it links the problem to teams at DoorDash and Amazon. So the outline below is not confirmed as the exact Meta version.

## Problem

You write one in-memory `Inventory` class in four levels. Each level adds methods to the same class and keeps the earlier behavior. The source names the methods of each level. The return values, the clock and the exact rules are our choices.

**Level 1:** Basic stock.
- `add_stock(item, quantity)` adds units that never expire and returns the new quantity.
- `remove_stock(item, quantity)` removes units and returns the new quantity. It returns `None` and changes nothing when there are too few units.
- `get_quantity(item)` returns the current quantity, and 0 for an unknown item.

**Level 2:** Ranking.
- `top_items(n)` returns the `n` items with the largest total movement, largest first. The movement of an item is all units ever added plus all units ever removed. Each entry is a pair `(item, movement)`, and equal totals are ordered by item name, ascending.

**Level 3:** Batches that expire.
- `add_stock_with_expiry(item, quantity, expires_at)` adds one batch that stops counting at time `expires_at`. One item can hold many batches with different expiry times. The method returns the new quantity, or `None` when the batch is already expired.
- `remove_stock` now takes units from the batch that expires first. Expired units cannot be removed, and `get_quantity` does not count them.
- `set_time(now)` sets the current time, which starts at 0. The source gives no clock, so this method is ours.
- `get_batches(item)` returns the live batches as pairs `(expires_at, quantity)`, in the order in which they would leave. This method is also ours, and it lets a test see the batches.

**Level 4:** Warehouses.
- Every method that works on one item now accepts a warehouse name as its last argument. The default is `"main"`. `top_items` still covers the whole business.
- `transfer(src_wh, dst_wh, item, quantity)` moves units between two warehouses and returns `True`. It returns `False` and changes nothing when the move is not allowed. Each moved unit must keep its own expiry time.

## Examples

The source gives no examples. All four examples are ours, and they follow the choices in the Assumptions section. Each example starts with a new inventory.

**Example 1:** Levels 1 and 2.

| Call | Result |
|---|---|
| `add_stock("bolt", 10)` | `10` |
| `remove_stock("bolt", 4)` | `6` |
| `remove_stock("bolt", 7)` | `None` |
| `get_quantity("bolt")` | `6` |
| `get_quantity("nut")` | `0` |
| `add_stock("nut", 14)` | `14` |
| `add_stock("cap", 20)` | `20` |
| `top_items(2)` | `[("cap", 20), ("bolt", 14)]` |
| `top_items(9)` | `[("cap", 20), ("bolt", 14), ("nut", 14)]` |

**Example 2:** Level 3.

| Call | Result | Reason |
|---|---|---|
| `add_stock("milk", 5)` | `5` | |
| `add_stock_with_expiry("milk", 4, 20)` | `9` | |
| `add_stock_with_expiry("milk", 3, 10)` | `12` | |
| `remove_stock("milk", 5)` | `7` | It takes 3 units that expire at 10 and 2 that expire at 20. |
| `get_batches("milk")` | `[(20, 2), (None, 5)]` | Units without an expiry leave last. |
| `set_time(19)`, then `get_quantity("milk")` | `7` | |
| `set_time(20)`, then `get_quantity("milk")` | `5` | A batch is expired at its own expiry time. |
| `add_stock_with_expiry("milk", 1, 20)` | `None` | It is already expired. |
| `top_items(1)` | `[("milk", 17)]` | The total is 5 + 4 + 3 + 5. |

**Example 3:** Level 4.

| Call | Result | Reason |
|---|---|---|
| `add_stock_with_expiry("milk", 3, 10, "east")` | `3` | |
| `add_stock_with_expiry("milk", 4, 20, "east")` | `7` | |
| `add_stock_with_expiry("milk", 2, 15, "west")` | `2` | |
| `transfer("east", "west", "milk", 5)` | `True` | |
| `get_batches("milk", "east")` | `[(20, 2)]` | |
| `get_batches("milk", "west")` | `[(10, 3), (15, 2), (20, 2)]` | The moved units kept their expiry times. |
| `transfer("east", "west", "milk", 3)` | `False` | Only 2 units are left in `east`. |
| `set_time(10)`, then `get_quantity("milk", "west")` | `4` | |
| `top_items(1)` | `[("milk", 9)]` | A transfer is not movement. |

**Example 4:** The arrival-order variant, compared with the base rule.

| Call | Base rule | `by_arrival=True` |
|---|---|---|
| `add_stock_with_expiry("milk", 5, 20)` | `5` | `5` |
| `add_stock_with_expiry("milk", 3, 10)` | `8` | `8` |
| `remove_stock("milk", 3)` | `5` | `5` |
| `set_time(10)`, then `get_quantity("milk")` | `5` | `2` |

## Constraints

- The source states no limits on the number of calls, items, batches or warehouses.
- The source does not state the time for this problem. Other reports of the same assessment format give 70 to 90 minutes for four levels.
- Quantities are integers of at least 1. Times are integers, and the clock never goes backward. These limits are ours.

## Variants

**Arrival order (coded as `Inventory(by_arrival=True)`):** The two summaries can be read in different ways. The keyword says only FIFO, which normally means that the units added first leave first. The outline says that the earliest expiry leaves first. The base problem follows the outline because it is more detailed. The variant follows the plain meaning of FIFO:
- `remove_stock` and `transfer` take the units that were added first, whatever their expiry time is.
- Expired units still do not count and still cannot leave.
- A transfer keeps the expiry time and also the place in the arrival order.
- `get_batches` shows one pair for each addition.

## Follow-ups

The source lists no separate follow-ups, because levels 2 to 4 play that role. These questions are ours, and they suit a review conversation about the finished code.
1. What changes if `top_items` is called far more often than stock changes?
2. What changes if many threads or many servers use the inventory at once?
3. The business wants a report of all units that expired before anybody used them. How would you add it?
4. How would you support reservations, where an order holds units for a while before it takes them?
5. What changes if transfers take time, so that units are on the road for some hours?
6. In which order would you build and test the four levels?

## Assumptions

1. **Removal order:** The earliest expiry leaves first, and units without an expiry leave last. The variant covers plain arrival order.
2. **Expiry boundary:** A unit with `expires_at = t` counts while the current time is below `t`. At time `t` it is expired.
3. **Already expired batch:** `add_stock_with_expiry` with `expires_at` at or before the current time returns `None`, changes nothing and adds no movement.
4. **Equal expiry:** Units of one item with the same expiry in the same warehouse are interchangeable, so `get_batches` shows them as one pair. In the variant each addition stays separate, and the older one leaves first.
5. **Too few units:** `remove_stock` and `transfer` do all of the work or none of it. There is no partial removal.
6. **Movement:** Successful additions and removals count. Refused calls, expired units and transfers do not count. The source does not say how transfers count, and we treat a transfer as a change of place inside the business.
7. **Ranking details:** Any item that was ever added stays in the ranking, even at quantity 0. When `n` is larger than the number of items, all items are returned, and `n = 0` gives an empty list. Names compare as plain Python strings, so `"a10"` comes before `"a2"`, and capital letters come before small ones.
8. **Clock:** The time starts at 0. Setting the same time again is allowed. An earlier time raises `ValueError`.
9. **Warehouses:** A warehouse needs no setup call. It exists as soon as stock arrives there, and an unknown warehouse holds 0 units.
10. **Same warehouse:** A transfer from a warehouse to itself returns `False`.
11. **Transfer order:** A transfer moves the same units that a removal would take.
12. **Bad arguments:** An empty or non-string name, a quantity below 1, a negative `n` and a non-integer number raise `ValueError`. Python's `True` and `False` do not count as integers here. Such a call changes nothing.
