# m056: Online assessment: ad slot bidding

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Difficulty:** hard | **Roles:** SWE | **Level:** not stated | **Round:** online assessment, four levels on one class | **Reported:** May 2026 | **Mentions:** 1

**Source:** a reported Meta interview (May 2026). Only a short summary of the four levels was available. It names the methods and the main rules, but it gives no return values, no examples and no size limits. The reporter calls this theme less frequent and says that it also appeared at TikTok.

## Problem

You write one in-memory class, `AdAuction`, in four levels. Advertisers bid whole amounts of money for ad slots. Each level adds methods to the same class and keeps the earlier behavior.

**Level 1:** Bids.
- `submit_bid(advertiser, slot, amount)` places a bid and returns `True`. An advertiser has at most one active bid on a slot, so a second bid on the same slot replaces the first one.
- `cancel_bid(advertiser, slot)` removes the active bid and returns `True`. It returns `False` when there is no active bid to remove.
- `get_winning_bid(slot)` returns the best bid on the slot as `(advertiser, amount)`, or `None` when the slot has no bid.

**Level 2:** Ranking.
- `top_advertisers(n)` returns up to `n` pairs `(advertiser, total)`, largest total first. The total is the sum of the amounts with which that advertiser is winning.

**Level 3:** Closing.
- `close_slot(slot)` ends the auction for one slot and returns the winner as `(advertiser, amount)`. The highest active bid wins, and every other bid on the slot is released. From then on, `submit_bid` on this slot returns `False`.

**Level 4:** Budgets.
- `set_budget(advertiser, budget)` sets a spending limit for one advertiser.
- `submit_bid` must now also protect the limit. Every active bid holds its amount, in the way that a card pre-authorization does. The holds plus the amounts already won may not exceed the budget. A bid that would break this rule returns `False`.
- `get_budget_remaining(advertiser)` returns the budget minus the holds and minus the amounts won.
- When a slot closes, the winning hold turns into a won amount, and each losing hold is given back.

## Examples

The source gives no examples. All four examples below are ours, and they follow the choices in the Assumptions section. Each one starts with a new `AdAuction()`.

**Example 1:** Levels 1 and 2.

| Call | Result | Reason |
|---|---|---|
| `submit_bid("ana", "s1", 50)` | `True` | |
| `submit_bid("bo", "s1", 70)` | `True` | |
| `get_winning_bid("s1")` | `("bo", 70)` | |
| `submit_bid("ana", "s2", 40)` | `True` | |
| `submit_bid("ana", "s1", 90)` | `True` | It replaces the bid of 50. |
| `get_winning_bid("s1")` | `("ana", 90)` | |
| `top_advertisers(5)` | `[("ana", 130)]` | Bo is not winning any slot. |
| `cancel_bid("ana", "s1")` | `True` | |
| `get_winning_bid("s1")` | `("bo", 70)` | The bid of 50 does not come back. |
| `cancel_bid("ana", "s1")` | `False` | |
| `top_advertisers(5)` | `[("bo", 70), ("ana", 40)]` | |
| `top_advertisers(1)` | `[("bo", 70)]` | |
| `get_winning_bid("s9")` | `None` | |

**Example 2:** Level 3.

| Call | Result | Reason |
|---|---|---|
| `submit_bid("ana", "s1", 30)` | `True` | |
| `submit_bid("bo", "s1", 20)` | `True` | |
| `submit_bid("bo", "s2", 50)` | `True` | |
| `close_slot("s1")` | `("ana", 30)` | |
| `submit_bid("cy", "s1", 99)` | `False` | The slot is closed. |
| `cancel_bid("ana", "s1")` | `False` | A won bid cannot be cancelled. |
| `get_winning_bid("s1")` | `("ana", 30)` | |
| `close_slot("s1")` | `None` | It was already closed. |
| `top_advertisers(5)` | `[("bo", 50), ("ana", 30)]` | Bo leads the open slot. |
| `top_advertisers(5, settled_only=True)` | `[("ana", 30)]` | This is Variant 1. |
| `close_slot("s3")` | `None` | Nobody bid on it. |
| `submit_bid("ana", "s3", 5)` | `False` | It is closed now. |

**Example 3:** Level 4.

| Call | Result | Reason |
|---|---|---|
| `set_budget("ana", 100)` | `True` | |
| `submit_bid("ana", "s1", 60)` | `True` | |
| `get_budget_remaining("ana")` | `40` | |
| `submit_bid("ana", "s2", 50)` | `False` | 60 + 50 is more than 100. |
| `submit_bid("ana", "s2", 40)` | `True` | The limit may be reached exactly. |
| `get_budget_remaining("ana")` | `0` | |
| `submit_bid("ana", "s1", 70)` | `False` | 40 + 70 is more than 100. |
| `get_winning_bid("s1")` | `("ana", 60)` | The old bid is still active. |
| `submit_bid("ana", "s1", 50)` | `True` | |
| `get_budget_remaining("ana")` | `10` | |
| `submit_bid("bo", "s1", 55)` | `True` | |
| `close_slot("s1")` | `("bo", 55)` | |
| `get_budget_remaining("ana")` | `60` | The hold of 50 was given back. |
| `close_slot("s2")` | `("ana", 40)` | |
| `get_budget_remaining("ana")` | `60` | The hold became a won amount. |
| `set_budget("ana", 39)` | `False` | 40 is already committed. |
| `set_budget("ana", 40)` | `True` | |
| `get_budget_remaining("ana")` | `0` | |
| `get_budget_remaining("bo")` | `None` | Bo has no budget. |

**Example 4:** Tied bids.

| Call | Result | Reason |
|---|---|---|
| `submit_bid("bo", "s1", 10)` | `True` | |
| `submit_bid("ana", "s1", 10)` | `True` | |
| `get_winning_bid("s1")` | `("bo", 10)` | Bo bid first. |
| `submit_bid("bo", "s1", 10)` | `True` | The new bid counts as a later one. |
| `get_winning_bid("s1")` | `("ana", 10)` | |

## Constraints

- The source states no size limits. Plan for about $10^5$ calls in total.
- Amounts and budgets are integers. An amount is at least 1, and a budget is at least 0.
- Advertiser and slot ids are non-empty strings.
- Everything stays in memory, and calls arrive one at a time.

## Variants

The source reports no variants. These two are ours, and each one covers a rule that the source leaves open.

1. **Settled ranking:** `top_advertisers(n, settled_only=True)` counts only the amounts won on closed slots.
2. **Ties by name:** `AdAuction(tie_break=TIE_NAME)` gives a tied slot to the advertiser whose id comes first in string order. The default is `TIE_EARLIEST`.

## Follow-ups

The source lists only the four levels as the progression, and they are the problem above. The questions below are ours.

1. The winner now pays the second-highest bid. What changes?
2. `top_advertisers` is called far more often than `submit_bid`. What do you change?
3. Each slot gets an end time and must close by itself. How do you add that?
4. The auction runs on many machines. How do you keep budgets correct?
5. A client may send the same request twice after a timeout. How do you handle that?

## Assumptions

1. **Tied bids:** The source gives no rule. The bid that was accepted first wins. Every accepted `submit_bid` counts as a new bid, even when the amount is unchanged.
2. **Winning amount before closing:** The source does not define it. We count the current best bid on each open slot plus every amount won on a closed slot. Variant 1 is the other reading.
3. **Ties in the ranking:** Equal totals are ordered by advertiser id, ascending. The source recommends this order for the top-N lists of all its assessment themes.
4. **Who is ranked:** An advertiser who is winning nothing is left out. `n = 0` gives an empty list, and a negative `n` raises `ValueError`.
5. **Return shapes:** The source names no return types. We return pairs and booleans as described above. A real assessment may ask for strings.
6. **Closed slots:** `get_winning_bid` still returns the final winner. `cancel_bid` returns `False`, and a second `close_slot` returns `None` and changes nothing.
7. **Slots without bids:** A slot needs no registration. Closing a slot that nobody bid on works, returns `None`, and blocks later bids.
8. **Replacing under a budget:** The old hold is given back before the check, because the new bid replaces it. If the new bid is refused, the old bid stays active and keeps its place in a tie.
9. **Touching the limit:** Holds plus won amounts may be equal to the budget.
10. **No budget set:** The advertiser has no limit, and `get_budget_remaining` returns `None`. Bids made before the budget was set count toward it.
11. **Budget below the commitments:** `set_budget` returns `False` and keeps the old state when the new budget is smaller than the holds plus the won amounts. It returns `True` otherwise.
12. **Bad input:** An empty or non-string id raises `ValueError`. So does an amount below 1, a budget below 0, or a number that is not an `int`. A `bool` is not accepted as a number. This check comes before every other rule.
