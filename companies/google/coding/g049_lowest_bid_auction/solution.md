# g049 solution: Lowest-bid auction system

## Clarifying questions:

1. Is a bid amount an integer or a decimal, and can it be zero or negative?
2. What should `lowest_bid()` return: the amount alone, or the amount and the bidder? What should it return when there are no bids?
3. How should ties break? A common choice is that the earliest bid wins.
4. Can one bidder bid more than once, and does a new bid replace the old one?
5. Do several auctions run at the same time, and does "remove an auction" mean dropping one of them?
6. Can a bidder withdraw a bid? Is the bid range known ahead of time?

## Brute force:

Keep every bid in a plain list. Placing a bid appends to the list in $O(1)$. Reading the lowest bid scans the whole list in $O(n)$.

A sorted list flips the costs. The lowest bid sits at index 0, so the query is $O(1)$, but each insert shifts elements and costs $O(n)$.

## Optimal approach:

**Key insight:** The service only ever asks for the minimum, so it does not need a full sort. A min-heap keeps the smallest element at the root and pays only $O(\log n)$ to restore order after an insert.

Store each bid as the tuple `(amount, seq, bid_id, bidder)`. Python's `heapq` compares tuples left to right. The amount decides first, and the sequence number breaks ties in favor of the earlier bid. The sequence number also stops Python from ever comparing two bidder strings.

`place_bid` pushes the tuple in $O(\log n)$. `lowest_bid` reads `heap[0]` in $O(1)$.

**Withdrawing a bid:** A heap cannot cheaply delete an element from the middle. Lazy deletion solves this problem. A withdraw adds the bid id to a `withdrawn` set in $O(1)$. When a query runs, it pops entries from the top while their id sits in that set, and then it reads the new top. Each entry is popped at most once, so the cleanup cost is $O(\log n)$ amortized per withdrawn bid.

## Why it is optimal:

The two base operations do not need a heap. One variable that holds the best `(amount, bidder)` so far, and that changes only for a strictly lower amount, gives $O(1)$ time for both calls and $O(1)$ space. Say this out loud, and then explain that the heap is there for withdrawals.

Once a bid can be withdrawn, the service must be able to recover the next lowest bid. By comparisons alone, insert and remove-min cannot both run in $o(\log n)$ amortized time. If they could, then $n$ inserts and $n$ removals would sort $n$ numbers in $o(n \log n)$ comparisons, which is impossible. The heap meets this bound. The bound does not apply to the bounded design, because that design uses the amount as an array index, which lies outside the comparison model.

## Complexity:

| Design | place_bid | lowest_bid | withdraw | Space |
| --- | --- | --- | --- | --- |
| Unsorted list | $O(1)$ | $O(n)$ | $O(n)$ | $O(n)$ |
| Sorted list | $O(n)$ | $O(1)$ | $O(n)$ | $O(n)$ |
| Min-heap with lazy deletion | $O(\log n)$ | $O(1)$ amortized, plus pops of stale entries | $O(1)$, cleanup $O(\log n)$ amortized | $O(n)$ |
| Bucket counts over range $R$ | $O(1)$ | $O(1)$ | $O(b + R)$ worst case, where $b$ is the bucket size and $R$ covers the pointer scan | $O(n + R)$ |
| Auction house, global heap | $O(\log n)$ | $O(1)$ per auction, $O(\log n)$ amortized global | remove auction $O(1)$ | $O(n)$ |

## Variants:

**Bounded integer bids:** Allocate one bucket per possible amount in `[lo, hi]`, which gives $R = hi - lo + 1$ buckets. Each bucket is a FIFO queue of bidders, so its length is the bucket count and its head is the earliest bidder for ties. Keep a pointer `min_idx` to the smallest non-empty bucket.

A new bid appends to its bucket and sets `min_idx = min(min_idx, idx)` in $O(1)$. The query reads `buckets[min_idx][0]` in $O(1)$. A withdraw removes the bidder from its bucket in $O(b)$, where $b$ is that bucket's size, and walks `min_idx` upward past empty buckets in $O(R)$ in the worst case. If the interviewer only needs counts and not bidder names, a plain integer array replaces the queues.

This design is the right choice when $R$ is small compared with the number of bids, for example prices in whole dollars from 1 to 1000. When $R$ is huge, such as 64-bit prices, the array wastes memory and the heap wins.

**Removable auctions:** Keep a per-auction min-heap for local queries and one global min-heap of `(amount, seq, auction_id, bidder)` for the system-wide minimum. `remove_auction` deletes the auction's local heap and adds its id to a `removed` set in $O(1)$. `global_lowest` pops global entries while their auction id is in `removed`, then reads the top. Every global entry is pushed once and popped at most once, so the total cleanup cost across all calls is $O(n \log n)$.

## Follow-ups:

**1. Bounded range with bucket counts:** Say the trade-off out loud. The heap pays $O(\log n)$ per bid and needs no knowledge of the range. Bucket counts pay $O(1)$ per bid and per query, but they need $O(R)$ memory and a withdraw can scan $O(R)$ buckets. A two-level bitmap over the buckets can find the next non-empty bucket in $O(\sqrt{R})$ or $O(\log_{64} R)$ steps if withdraws are frequent.

**2. Removing an auction:** Deleting from the middle of a binary heap requires knowing each element's index, which means an extra index map that every swap must update. Lazy deletion avoids that bookkeeping. The removal itself is $O(1)$, and the stale entries leave the heap only when they reach the top. The cost is extra memory, because dead entries stay until popped. If dead entries ever outnumber live ones, rebuild the heap from live entries in $O(n)$ with `heapify`, which keeps memory within a constant factor of the live size.

**3. Withdrawing one bid:** The same idea works at the bid level. `place_bid` returns a bid id, and `withdraw_bid` moves that id from a `live_ids` set to a `withdrawn` set. Checking `live_ids` first rejects a double withdraw or an unknown id.

**4. Many concurrent bidders:** The simplest safe design wraps each method in one mutex. The heap operations are short, so one lock is enough for moderate traffic. For higher traffic, shard by auction id so each auction has its own lock, and keep the global minimum as a small heap of per-shard minimums that is updated when a shard's top changes.

## Pitfalls:

- Pushing `(amount, bidder)` alone makes ties break by bidder name, and that is not arrival order. Add a sequence number.
- Pushing an object without a sequence number can make Python compare two objects and raise `TypeError` on a tie.
- Calling `lowest_bid()` on an empty auction must return `None`, not raise `IndexError`.
- With lazy deletion, the top must be cleaned before every read. Forgetting this returns a withdrawn bid or a removed auction.
- A double withdraw must not corrupt counts. Track live ids so the second call returns `False`.
- In the bounded version, check the range before indexing. A negative index silently wraps around in Python.
- In the bounded version, a withdraw of the last bid in the minimum bucket must move the pointer. An empty structure needs a sentinel pointer value.

## How to say it in the interview:

1. "I will confirm the API first. `place_bid(bidder, amount)` records a bid, and `lowest_bid()` returns the amount and bidder, or `None` when empty. Ties go to the earliest bid."
2. "With only these two calls, one variable would be enough. I will use a min-heap because bids may later be withdrawn. A bid costs $O(\log n)$ and a peek costs $O(1)$. I store a sequence number in each tuple so ties break by arrival order."
3. "I will code the class and walk through the alice, bob, carol example, including the empty case and a tie."
4. "For the bounded range, the amount can index an array of buckets. Insert and query both drop to $O(1)$, and the price is $O(R)$ memory plus an $O(R)$ pointer scan on withdraw."
5. "To remove an auction, I add its id to a removed set and skip stale entries when they reach the top of the global heap. Removal is $O(1)$, cleanup is amortized $O(\log n)$, and I can rebuild the heap if dead entries pile up."
6. "Finally, I would add a lock per auction for concurrency and mention the rebuild threshold for memory."

## Note on the source:

The report gave no concrete input and output examples. Every example in `question.md` was constructed for this entry and matches the stated assumptions. The report also described the methods once as placing bids and once as submitting bids, and this entry treats both words as the same operation.
