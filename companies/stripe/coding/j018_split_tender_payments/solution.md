# j018: Solution

**Clarifying questions:**

- Is a card usable at exactly `valid_before`? No, because the check is strict.
- Does expired money come back in any form? No, the balance is lost.
- Do I compare the charge with the gift balance before or after the surcharge? The split comes first, and the surcharge applies to the credit card part only.
- Does the credit card refund cap include the surcharge? Yes, it is the amount that the card really paid.
- How is a card without an expiry added? The source does not say, so I would propose an empty last field.
- Can ids mix cases? Yes. Example 5 depends on it, because `REFUND_chg_1` sorts before `gc_2`.

**Brute force:** Keep all cards in one list. For every charge, scan the list for the best valid card, debit it, and scan again until the charge is paid. Find the ZIP rate with a scan over all ranges. Let $n$ be the number of events and $m$ the number of ranges. One charge that empties $k$ cards costs $O((k+1)\,n + m)$ plus $O(k \log k)$ to sort the output. Each card is emptied at most once, so the total is $O(n^2 + nm)$. This is easy to write and it is a good test oracle.

**Optimal approach:** Three small pieces of state are enough.

1. Each customer has a min-heap of cards keyed by `(has no expiry, valid_before, card_id)`. The first field is `False` for dated cards, so a card without an expiry sorts after all of them. The third field settles ties.
2. The ZIP ranges are sorted by start. A binary search finds the last range that starts at or before the ZIP, and one comparison with its end decides whether it applies.
3. Each charge stores its customer, what the credit card paid with the surcharge, and what the gift cards paid.

The key insight is that time only moves forward. When the card at the top of the heap has expired, no later charge can use it, so it can be thrown away for good. The top card is also the next one to spend, so a charge touches only cards that it uses or discards. Each such card leaves the heap, except possibly the last one, which may keep some money.

A charge then does four things in order. It draws from the heap, computes the surcharge on the remainder, records the charge, and prints the used cards sorted by `card_id`. A refund takes `min(amount, card paid)` for the credit card and pushes the rest as a new card without an expiry.

**Why it is optimal:** The spending rule fixes the output, so there is nothing to optimize in the amounts. The remaining question is running time. Take $n$ cards with distinct ids and one charge that uses all of them. The output lists the ids in sorted order, so the function sorts $n$ arbitrary strings. Any method that orders ids only by comparing them needs $\Omega(n \log n)$ comparisons. With $m = O(n)$ ranges, our bound matches this up to a constant factor. A trie or a radix sort on the ids falls outside that argument.

**Complexity:** In `process_events`, each card is pushed once and popped at most once, and each charge does at most one partial debit. The partial-refund variant can push a drained card again after a top-up, but each such push belongs to one refund event, so the bounds below still hold. The heap work is $O(n \log n)$. Every listed card is either emptied by that charge or is its one partial debit, so the output lists at most $O(n)$ cards in total, and sorting them costs $O(n \log n)$. The ranges cost $O(m \log m)$ to sort and $O(\log m)$ per charge. The total is $O((n + m)\log(n + m))$ time and $O(n + m)$ space. These bounds treat ids as short strings and amounts as machine-size integers.

**Variants:**

- **Several refunds per charge:** Store what is still refundable instead of what was paid. Each refund lowers the credit card part first and then the gift part, so the running total cannot pass the amount paid. Store credit goes to one card. If that card was emptied earlier, its key left the heap, so the top-up must push the key again. Forgetting that push loses the customer's money without any error.

**Follow-ups:**

1. **Many cards or many ranges:** The heap keeps a charge from scanning cards that it does not use, and the binary search keeps it from scanning ranges. If the ranges are fixed, a table of 100,000 entries indexed by ZIP makes each lookup constant time. In a timed assessment, sorting the customer's card list on each charge is also acceptable. I would say that I chose it for speed of writing.
2. **Fractional surcharges:** I would agree on a rule first, such as round half up per charge, and apply it once at the end. The code keeps the rate as an exact fraction, so only one line changes. The stored card amount must be the rounded one, because the refund cap has to equal what the card paid. The current code raises an error, which is safer than rounding without telling anyone.
3. **Retries:** Each request carries an idempotency key. The server stores the key with the result in the same transaction as the balance change. A repeated key returns the stored result and changes nothing. The same key with different fields is an error. `charge_id` can serve as the key for a charge. A refund needs its own id once several refunds are allowed.
4. **Declined card:** The gift card debit and the card authorization cannot share one database transaction, because the card network is an outside system. I would place holds on the gift cards, authorize the credit card, and then capture the holds. If the card is declined, the holds are released and the balances return to what they were. A timeout leaves the state unknown, so a job must query the payment status before it releases anything. The hold should also fix the validity check at the time of the charge, so a card that expires in between is still honored.
5. **Two terminals:** All balance changes for one customer must run one at a time. A row lock on the customer inside a transaction does this. A version number with a retry on conflict works too. A queue partitioned by customer id is a third option, and it keeps the time order that expiry depends on. Different customers share no cards, so they can run in parallel.
6. **Audit:** I would write every movement as a balanced entry in an append-only ledger. Balances then come from the ledger and can be recomputed. For each customer, the gift money issued must equal the money spent, plus the money expired, plus the money still on cards. For each charge, the refunds must not exceed the credit card total plus the gift total. An expiry needs its own ledger entry, because otherwise the lost money looks like a gap.

**Pitfalls:**

- Printing cards in spending order fails Examples 2 and 5. The output needs its own sort by `card_id`.
- Comparing times as strings puts `10` before `9`. Parse them first.
- Using `now <= valid_before` lets a card pay at the moment it expires.
- Adding the surcharge before the split charges a customer whose gift card covers the full price.
- Capping the card refund at the amount before the surcharge sends too much money to store credit.
- Truncating a float product loses a cent. In Python, `int(100 * 1.15)` is 114, and the right answer is 115.
- Stripping the leading zeros of a ZIP is harmless for comparison if both sides become numbers. Mixing strings and numbers is the error.
- Listing a card that paid 0 cents breaks the output format.

**How to say it in the interview:**

1. "I will keep three things: the cards per customer, the ZIP ranges, and a record per charge for refunds."
2. "The order for spending and the order for printing differ, so I will sort by expiry to spend and by card id to print."
3. "I will write Parts 1 and 2 first and run their examples. I will also test a charge at exactly `valid_before`."
4. "For Part 3, I split first and then apply the rate to the card part only. I will keep the rate exact, because floats can lose a cent."
5. "For Part 4, the charge record stores what the card paid with the surcharge. A refund fills that first, and the rest becomes a card without an expiry."
6. "Time only moves forward, so an expired card can be dropped for good. That makes the whole run $O((n+m)\log(n+m))$."

The assessment plan in the source gives 25 minutes to Parts 1 and 2, 15 minutes to Part 3, and 20 minutes to Part 4. All five source examples agree with the code.
