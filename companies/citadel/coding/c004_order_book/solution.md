# c004: Limit order book for one symbol (solution)

**Clarifying questions:**

- Does this round include matching, or does the book only store orders?
- Are prices integers in ticks? Is there a known price range?
- What should a cancel return when the id is unknown or already filled?
- Can an order id be used again?
- For matching, does the trade use the resting price? Does the remainder rest? Is the policy price-time priority?
- Should top-of-book volume return both sides? What does an empty side return?
- Which calls are most frequent? In many markets most orders are canceled before they trade, so cancel must be fast.

**Brute force:** Keep one flat list of orders and scan it on each call. An add is $O(1)$, or $O(N)$ with a scan for duplicate ids. Cancel, best price and top volume are each $O(N)$ for $N$ resting orders. This is fine as a two-minute sketch, but the reports say that the interviewer pushes past it at once.

**Optimal approach:** Three questions must be answered fast, and each one gets its own structure.

1. **Which price is best?** Each side needs an ordered structure over its *active prices*. Many orders share a price, so there are only $P$ prices to order, not $N$ orders.
2. **Who is first at that price?** Each price level holds a FIFO queue of its orders and a running total of quantity. The total makes `top_of_book_volume()` a read.
3. **Where is order 42?** A hash map goes from the order id to its place in the book, so a cancel does not search.

The key insight is that a cancel touches one order, one total and one id entry. It touches the price order only when the level becomes empty.

In C++ the ordered structure is `std::map`, the queue is `std::list`, and the id map stores both iterators. The file `order_book.hpp` has this version with FIFO matching. The Python standard library has no sorted map, so `solution.py` uses a dictionary from price to level plus a heap of prices. A heap cannot delete from the middle cheaply. A dead price therefore stays in the heap until one of two things happens:

- It reaches the top, and then the same cancel pops it. The top is live after every call, so reading the best price is one lookup.
- Dead entries outnumber live ones by more than 8, and then the heap is rebuilt from the live prices.

A set records which prices are in the heap. If a dead price becomes active again, its old entry is simply live again and nothing is pushed.

**Why it is optimal:** The reads are $O(1)$, which cannot be improved beyond a constant. The $O(\log P)$ update is also needed when prices can only be compared. Here is the argument. Take $n$ distinct prices, each tagged with its order id. Add them all as sell orders, then repeat $n$ times: read the best ask and cancel that order. The answers come out in sorted order, so these $3n$ calls sort $n$ items. Comparison sorting needs $\Omega(n \log n)$ comparisons in the worst case, so the average call in this sequence needs $\Omega(\log n)$. Integer ticks in a small range escape this bound, because an array index is not a comparison. Variant 1 uses that fact.

**Complexity:** $P$ is the number of active prices on one side, and $N$ is the number of resting orders. Hash map costs are expected costs.

| Call | Python `OrderBook` | C++ `std::map` version |
|---|---|---|
| `add_order` | $O(\log P)$ for a new price, $O(1)$ for an active one | $O(\log P)$ |
| `cancel_order` | $O(\log P)$ amortized | $O(1)$ amortized with stored iterators |
| `best_bid`, `best_ask` | $O(1)$ | $O(1)$ |
| `top_of_book_volume` | $O(1)$ | $O(1)$ |
| Space | $O(N)$ | $O(N)$ |

The amortized bound for the heap has two parts. Each entry is pushed once and popped at most once. A rebuild runs only when the heap size $H$ exceeds $2P + 8$, so more than half of the entries are dead. Each dead entry came from its own level removal since the last rebuild, so those removals pay for the $O(H)$ work. A single cancel can still be slow in the worst case.

**Variants:**

1. **Known price range:** `BoundedOrderBook` keeps one slot per tick and an index of the best slot. Add and both reads are $O(1)$. A cancel is $O(1)$ unless it empties the best level. In that case the index walks to the next live slot, which costs $O(W)$ in the worst case for a range of $W$ ticks. Real books are usually dense near the best price, so the walk is usually short. A bitmap of live slots shortens it further, because one machine instruction finds the next set bit in a 64-bit word. The memory is $O(W + N)$ even when the book is nearly empty.
2. **Matching engine:** While the incoming order has quantity left and its limit reaches the best opposite price, fill against the oldest order there. Then rest the remainder. An order that causes $k$ trades costs $O(k + \log P)$ amortized, because each trade except possibly the last removes a resting order for good, and each emptied level is paid for by the add that created it. All checks run before the first trade.
3. **Pro-rata and hybrid:** Only the function that splits a quantity over one level changes. The price loop stays the same. The split reads every order at the level, so its cost is linear in the number of orders there.

   In Example 3 with $p = 40$, the FIFO part is $\lfloor 60 \cdot 0.4 \rfloor = 24$ lots, and order 1 takes all of them. The open quantities are now 26, 30 and 17, which add up to 73. The other 36 lots split as $\lfloor 12.82 \rfloor$, $\lfloor 14.79 \rfloor$ and $\lfloor 8.38 \rfloor$, which gives 12, 14 and 8. Two lots remain from rounding, and order 1 takes them. The result is 38, 14 and 8.

**Follow-ups:**

1. **What APIs do you need?** "I need add, cancel, best bid, best ask and top-of-book volume. If matching is in scope, add returns the trades. I would offer modify and a depth view of the top $k$ levels as extensions." Then state the types: integer ticks, integer quantity, and a cancel that returns a boolean.
2. **Compare the containers:**
   - `std::map` keeps prices sorted, so both ends are $O(1)$ and an insert is $O(\log P)$. The book therefore needs no separate cache of the best price. It works for any price range. Each node is a separate allocation, so walking it causes cache misses.
   - `std::unordered_map` finds a known price or id in expected $O(1)$. It has no order, so it cannot give the next best price without a scan. It is the right choice for the id index and the wrong choice as the only price structure.
   - A flat array indexed by tick gives $O(1)$ access with no hashing and good cache locality. It needs a known range, wastes memory on a sparse book, and needs a plan for prices that leave the range. One plan is a moving window with a map for far prices.
   - The short pitch is this: "I start with the sorted map because it is correct for any range. I move to the tick array when the range is bounded and latency matters, and I measure both."
3. **Pro-rata or hybrid:** Put the allocation rule behind one function that takes a level and a quantity and returns the fills. Price-time priority rewards the trader who was early. Pro-rata rewards size, so traders may post more than they want. A hybrid gives part of the fill to early orders. The rounding rule must be exact and written down, because every lot must be assigned and the result must be the same on replay. Real venues differ in minimum sizes and rounding, so ask for the rulebook.
4. **Modify an order:** A common rule is that a smaller quantity keeps the place in the queue, while a new price or a larger quantity loses it. The first case changes the order and the level total in place. The second case is a cancel plus an add, and in the engine it may trade.
5. **Other order types:** A market order is a match with no price limit, and its remainder is dropped. An immediate-or-cancel order matches at its limit and drops the remainder. A fill-or-kill order first adds up the level totals within its limit, and it trades only if they cover the full quantity. None of the three rests.
6. **Many threads:** I would give each symbol one thread that owns the book and takes orders from a queue. The queue fixes the order of arrival, which time priority needs, and it makes replay exact. The book then needs no locks. Readers get a published snapshot of the top of the book. One lock per side does not work well, because a match touches both sides.

**Pitfalls:**

- Prices held as floats break equality at a level. Use integer ticks.
- A cancel that leaves an empty level behind makes the best price wrong.
- The level total must change on add, cancel and partial fill. A partial fill is the one that people forget.
- A plain Python `dict` keeps insertion order, but reading its first key slows down after many deletions at the front. `OrderedDict` does not have this problem.
- In C++, a cancel erases from the middle of the queue. In a `std::vector` or `std::deque` that can invalidate stored iterators and pointers to other orders. `std::list` iterators stay valid until their own element is erased.
- In C++, the default copy of this class would keep iterators into the original book, so `order_book.hpp` deletes the copy operations.
- A duplicate id must be refused before matching starts. Otherwise half of a bad order may already have traded.
- In the array version, a price below the range gives a negative index, and Python silently reads from the other end.
- The trade price is the resting price. The incoming order's price is only a limit.

**How to say it in the interview:**

1. "Let me list the API first: add, cancel, best bid, best ask and top volume. Is matching in scope today?"
2. "I will use integer ticks. A cancel of an unknown id returns false, and a duplicate live id is an error."
3. "Each side is a sorted map from price to level. A level is a FIFO queue with a running total. A hash map from id to location makes cancel fast."
4. "Add is $O(\log P)$ in the number of active prices, and the reads are $O(1)$. With stored iterators in C++, cancel is amortized $O(1)$. In Python I use a heap that drops dead prices, so cancel is amortized $O(\log P)$."
5. "For matching, I walk the other side from the best price while the limit allows it, fill the oldest order first, and rest the remainder. Let me trace a partial fill across two levels."
6. "If the price range is fixed, I would switch to an array indexed by tick. It costs memory on a sparse book, and I would measure before switching."

**Files:** `solution.py` holds the base book and all three variants. `order_book.hpp` holds the C++17 book with FIFO matching, and `order_book_test.cpp` checks it against a flat list. The first line of the test file has the build command. The C++ code does not include Variants 1 and 3.
