# m056: Solution

**Clarifying questions:**

1. Who wins when two bids on a slot are equal? We pick the bid accepted first, and we count a replacement as a new bid.
2. What is a winning amount before a slot closes? We use the current best bid on each open slot, plus the amounts won on closed slots.
3. Does a replacement release the old hold before the budget check? We say yes, because the two bids never exist together.
4. What happens to the old bid when its replacement is refused? It stays active.
5. May a budget be set below the money that is already committed? We refuse the change.
6. What does an advertiser without a budget get? There is no limit, and the remaining budget is `None`.
7. What exact return types do the tests expect? The report does not say, so read the given signatures first.

**Brute force:** Keep one flat list of active bids and one map of closed results. Scan the list for each question. With $B$ active bids and $C$ closed slots, `get_winning_bid` costs $O(B)$, and a budget check costs $O(B + C)$. `top_advertisers` rescans the list for each open slot, so it costs $O(S \cdot B + C + A \log A)$ for $S$ open slots and $A$ advertisers. This version is short and useful as a test oracle. It is too slow when many calls arrive.

**Optimal approach:** The key insight is to store each fact once and to update the sums only where a bid changes.

- Each slot has a map from advertiser to the active `(amount, order)`. The map decides which bids are real.
- Each slot also has a heap with the best bid on top. A cancelled or replaced bid stays in the heap for a while. When an entry on top does not match the map, we remove it. This is called lazy deletion.
- The slot remembers its current leader. After each change we find the new leader. If it differs, we subtract the old leading amount from one advertiser and add the new one to another.
- Three counters per advertiser hold the leading amounts, the won amounts and the holds. The committed money is holds plus won amounts.
- `submit_bid` runs all its checks before it changes anything. The budget check adds only the difference between the new amount and the old one.
- `close_slot` gives back every hold on the slot, and then adds the winning amount to the won counter. The winner's committed money does not change, because the amount moves from one counter to the other.

The leader is easy to maintain because only one slot changes per call. The ranking then reads counters and never looks at bids.

**Why it is optimal:** Take $m$ advertisers with different amounts on one slot. Submit all bids, then repeat two steps: read the winner and cancel it. The winners come out in descending order, so these $3m$ calls sort $m$ numbers. Sorting by comparisons needs $\Omega(m \log m)$ comparisons in the worst case. Therefore at least one of submit, read and cancel must cost $\Omega(\log m)$ amortized when amounts are only compared. Our submit and cancel cost $O(\log h)$ and our read costs $O(1)$, so the total for this sequence meets the bound. The bound does not cover methods that use the digits of the amounts, such as buckets for small integers. We also do not claim that `top_advertisers` is optimal, and Follow-up 2 gives a faster read.

**Complexity:** Let $h$ be the number of entries in the heap of one slot, $k$ the active bids on it, and $A$ the number of advertisers.

| Method | Time |
|---|---|
| `submit_bid`, `cancel_bid` | $O(\log h)$ amortized, because each entry is pushed once and removed at most once |
| `get_winning_bid`, `set_budget`, `get_budget_remaining` | $O(1)$ expected |
| `top_advertisers(n)` | $O(A \log n)$ for $2 \le n \le A$ |
| `close_slot` | $O(k)$ to release the holds, which is paid for by the $k$ submits, plus $O(h)$ to clear the heap |

The space is $O(A)$ for counters, one record per slot, one map entry per active bid, and one heap entry per accepted bid that has not been removed. If one losing advertiser replaces a bid many times, old entries stay in the heap. You can rebuild the heap from the map when it is more than twice as large as the map, and the amortized cost stays the same.

**Variants:**

1. **Settled ranking:** The won counter is separate from the leading counter. `settled_only=True` skips the leading counter, so nothing else changes.
2. **Ties by name:** The second part of the heap key becomes the advertiser id, where the default uses the order number. The order number stays in the entry, because the code needs it to detect outdated bids.

**Follow-ups:**

1. **Second-price auction:** At closing, take the winner off and read the next live entry. The winner pays that amount, or a reserve price when there is no other bid. The hold must still be the full bid, because that is the most the advertiser can pay. At closing, add only the price to the won counter and give back the rest. The ranking also needs a decision about which amount counts for open slots.
2. **Many ranking calls:** Keep the totals in a balanced ordered structure with the key `(-total, id)`. Each leader change then costs $O(\log A)$, and a read of $n$ entries costs $O(\log A + n)$. Python has no such structure in its standard library, and `sortedcontainers` may be missing in the assessment. A cached sorted list that is dropped on each leader change is a simple alternative.
3. **End times:** Add a timestamp to every method and keep a heap of `(end_time, slot)`. At the start of each call, close every slot whose end time has passed. Decide whether a bid at exactly the end time is still valid, and test that case.
4. **Many machines:** Partition slots by slot id and budgets by advertiser id. A bid first reserves money at the budget owner, and then goes to the slot owner. If the slot refuses the bid, the reservation is released. Each reservation has an id and an expiry, so a crash does not lock money forever. Closing sends a commit for the winner and a release for each loser. These messages are retried, so they must be safe to repeat.
5. **Repeated requests:** The client sends a request id, and the server stores the result under it for a limited time. A repeat returns the stored result. This matters here because a repeated `submit_bid` with the same amount would lose its place in a tie.

**Pitfalls:**

- Checking the budget without giving back the old hold refuses valid replacements. For a budget of 100 and a bid of 60, a change to 80 must pass.
- Removing the old bid before the checks loses it when the new bid is refused.
- Matching outdated heap entries by amount alone is wrong. Suppose a bid of 10 is replaced by another bid of 10. The old entry would match again, and the bid would keep its old place in the tie.
- Charging the winner at closing without releasing the hold counts the same money twice.
- A second `close_slot` call must not add the won amount again.
- The leader can lower its own bid. The leading total must then drop, even when the leader stays the same.
- Sorting the ranking by descending total needs the minus sign on the total only, so that ids stay ascending.

The source has no examples, so there is no source example to dispute.

**How to say it in the interview:** This round is an online assessment without an interviewer, so use these steps as your own plan. They also work in a live round.

1. "I will read all four levels first. Closing and budgets tell me to keep holds, won amounts and leading amounts apart."
2. "For level 1, each slot has a map of active bids and a heap for the best one. I remove outdated heap entries only when they reach the top."
3. "When the leader of a slot changes, I move the amount between two advertisers. The ranking for level 2 then sorts counters and breaks ties by id."
4. "For level 3, closing releases every hold, moves the winning amount to the won counter, and marks the slot as closed."
5. "For level 4, a new bid is allowed when committed money minus the old hold plus the new amount is within the budget. I check first and change state after that."
6. "I submit after each level. Then I test ties, an exact budget match, a refused replacement and a double close."
