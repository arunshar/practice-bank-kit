# g049: Lowest-bid auction system (heap-backed object-oriented design)

**Metadata:** kind coding, topic heaps, top-k, intervals and sweep line, roles SWE, level L4 loop that the hiring committee down-leveled to L3, round onsite coding (object-oriented design, 45 minutes, second coding round), source a reported Google interview (Oct 2026), with the loop held Apr to Jun 2026, mentions 1.

## Problem

You are building a small auction service in which the winning bid is the lowest one. A reverse auction works this way, for example when suppliers compete to offer the cheapest price.

The class needs two operations. The first operation places a bid, which records a bidder and an amount. The second operation returns the current lowest bid.

The interviewer expects a heap for the base version. The report did not give exact method signatures, so you should agree on names and return types with the interviewer before you code.

The base problem is short on purpose. Most of the round goes to the two follow-ups, and the interviewer wants you to state the cost of each operation after every change.

## Examples

The examples below use the API from the assumptions list. They are written as data.

Base auction, one call per line:

| Call | Result of `lowest_bid()` after the call |
| --- | --- |
| `place_bid("alice", 50)` | `(50, "alice")` |
| `place_bid("bob", 30)` | `(30, "bob")` |
| `place_bid("carol", 40)` | `(30, "bob")` |
| `place_bid("dave", 30)` | `(30, "bob")` (tie, so the earlier bid wins) |

An empty auction returns `None`.

Bounded range, with bids limited to the integers 1 through 100:

| Call | Result of `lowest_bid()` |
| --- | --- |
| `place_bid("alice", 50)`, `place_bid("bob", 30)`, `place_bid("carol", 40)` | `(30, "bob")` |
| `withdraw_bid("bob", 30)` | `(40, "carol")` |

Several auctions at once:

| Call | Result |
| --- | --- |
| Auction A gets bids 50 (alice) and 30 (bob). Auction B gets bids 20 (carol) and 60 (dave). | `global_lowest()` is `(20, "B", "carol")` |
| `remove_auction("B")` | `global_lowest()` is `(30, "A", "bob")` and `lowest_bid("B")` is `None` |

## Variants

1. **Base:** One auction, with a heap of bids. Placing a bid and reading the lowest bid are the only required operations.
2. **Bounded integer bids:** The bids are integers in a known, small range. The interviewer wants a counting-sort style design with one bucket count per possible amount, which removes the heap.
3. **Removable auctions:** Several auctions exist, and the system must support removing an auction. The suggested fix is a set of removed auction ids plus lazy deletion, where stale heap entries are skipped when they reach the top.

## Follow-ups

1. Bids fall in a known bounded range. Optimize the design with bucket counts, and compare the cost per operation with the heap version out loud.
2. Support removing an auction. Explain why lazy deletion is simpler than deleting from the middle of a heap, and state its cost.
3. (Natural extension a strong candidate should expect.) Support withdrawing a single bid, and explain how the same lazy-deletion idea handles it.
4. (Natural extension.) Explain what changes when many threads place bids at the same time.

## Assumptions:

- **Bid amount:** A bid amount is an integer. The base and multi-auction versions accept any integer, including negative and very large values. The bounded version accepts only integers in `[lo, hi]` and raises `ValueError` otherwise.
- **Return value:** `lowest_bid()` returns a tuple `(amount, bidder)`, or `None` when no live bid exists. The multi-auction `global_lowest()` returns `(amount, auction_id, bidder)`.
- **Ties:** When two bids share the lowest amount, the earlier bid wins. A sequence counter records arrival order.
- **Repeat bidders:** One bidder may place several bids. Each bid is kept, and a new bid does not replace an older one.
- **Meaning of "remove an auction":** The open point in the report was whether several auctions exist at once. This entry assumes that they do. The system tracks the lowest bid inside each auction and also the lowest bid across all live auctions. A removed auction id cannot be reused.
- **Withdrawing a bid:** The heap version withdraws a bid by the id that `place_bid` returned. The bounded version withdraws by `(bidder, amount)`.
- **Concurrency:** The code is single-threaded. The follow-up answer covers locking.
