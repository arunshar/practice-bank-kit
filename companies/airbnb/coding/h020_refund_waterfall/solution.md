# h020: Refund waterfall across payment methods, solution

The source gives only a short summary, so the payment order and the signatures are our choices. Confirm the order with the interviewer before you write code.

**Clarifying questions:**

- Which payment is refunded first? The answer may depend on the method, the date or the position in the list.
- How are ties broken when the method and the date are the same?
- Does each earlier refund name its payment, or is only a total known?
- What should happen when the refund is larger than what is left?
- Are amounts in whole cents and in one currency?

**Brute force:** Give back the refund one cent at a time. For each cent, scan all payments and pick the first one in refund order that still has money. For a refund of $A$ cents over $n$ payments this takes $O(A \cdot n)$ time. The test file uses this version as its oracle.

**Optimal approach:** The key insight is that the cents never need separate decisions. Once the payments are in refund order, each payment gives the smaller of two numbers: the cents it has left, and the cents still to refund.

1. Build a map from payment id to refundable cents, and subtract every earlier refund.
2. Reject the refund when it is larger than the sum of the map.
3. Sort the payments by the key (method rank, date descending, position descending).
4. Walk through the sorted payments. Take `min(left, remaining)` from each one, skip payments with nothing left, and stop when `left` is 0.

**Why it is optimal:** The rule allows one result only. The first payment with money left must be drained before the next one is used, so it gives exactly `min(left, remaining)`. The same argument then applies to the rest of the refund.

For the time bound, take a full refund over one method with different dates. The output then lists all payments from newest to oldest, so the function has sorted them. Any algorithm that only compares dates therefore needs $\Omega(n \log n)$ comparisons in the worst case. Dates are small integers, so a radix sort could avoid that bound, but the gain is not worth the extra code here.

**Complexity:** With $n$ payments, $r$ earlier refunds and $m$ methods, the time is $O(n \log n + r + m)$ and the space is $O(n + m)$. When only $d$ payments are touched, a heap built in $O(n)$ lowers the ordering cost to $O(n + d \log n)$.

**Variants:**

- **No earlier refunds:** The list is empty, so every payment starts with its full amount. The code path is the same.
- **History order:** The list is already in refund order, so the sort is dropped. The time is $O(n + r)$. This is linear, and a full refund has $n$ entries in its output, so linear time is needed in the worst case.
- **Live ledger:** `RefundLedger` keeps the open payments in a heap with the same key. Adding a payment costs $O(\log n)$. A refund that drains $d$ payments costs $O(1 + d \log n)$. Each payment is drained at most once, so $n$ payments and $q$ refunds cost $O(n \log n + q)$ in total. A sorted list with a pointer is simpler when no payment can arrive after the first refund.

**Follow-ups:**

1. **Refund larger than the rest:** I reject the whole request before any allocation, because a partial refund that looks like a success hides a bug. If the product wants a partial refund, I return the allocation together with the amount that was not covered, so the caller has to handle it.
2. **Many refunds on one booking:** I keep state between calls, as `RefundLedger` does. Calling the base function each time repeats the sort and reads the whole refund history again.
3. **Retries and parallel requests:** Each request carries an idempotency key with a unique constraint, and a retry returns the stored result. The service locks the booking row, computes the allocation, and writes the refund rows in one database transaction. Without the lock, two requests can read the same remaining amount and both spend it.
4. **Provider rejects one part:** I store each entry as its own row with a status such as pending, succeeded or failed. Pending entries hold their money, so another refund cannot take it. A failed entry is retried when the error is temporary. For a closed card, the policy may send that part to a bank transfer or to credit. The parts that succeeded stay as they are.
5. **Split in proportion:** Each payment gets the floor of $A \cdot r_i / R$, where $r_i$ is its remaining amount and $R$ is the total. Fewer than $n$ cents are left over, and they go to the payments with the largest fractional parts, with a fixed tie rule. Integer arithmetic keeps the sum exact. No payment exceeds $r_i$, because $A \le R$, and a payment with a fractional part has a floor below $r_i$.
6. **Several currencies:** I store the currency on each payment and refund in that currency. The refund amount needs one reference currency, and the policy must say which exchange rate applies. I would use the rate stored with the original payment, so the guest gets back what was charged. Amounts stay in the minor unit of each currency, and that unit is not always one hundredth.

**Pitfalls:**

- Subtract earlier refunds before the walk. Otherwise a payment can be refunded twice.
- Do not add an entry of 0 cents for a payment that was already refunded, or when the refund ends exactly at a payment boundary.
- Reversing the whole sort to get the newest date first also reverses the method order. Negate only the date and the position.
- Check the total before changing any state. Otherwise a rejected refund leaves the ledger half updated.
- Do not use floats for money, because `0.1 + 0.2` is not equal to `0.3`.
- In Python, `True` passes `isinstance(x, int)`, so the code compares the exact type.

**How to say it in the interview:**

1. "First I want to confirm the refund order. I will assume method priority, then newest payment first, and I will pass the priority as an argument."
2. "I subtract the earlier refunds from each payment, so I know what is still refundable."
3. "If the new refund is larger than that total, I reject it before I allocate anything."
4. "Then I sort the payments in refund order and take the minimum of what is left on the payment and what is left to refund."
5. "Sorting the $n$ payments takes $O(n \log n)$ time. I also read each of the $r$ earlier refunds once and rank the $m$ methods once, so the time is $O(n \log n + r + m)$ and the space is $O(n + m)$."
6. "I will test a refund that ends exactly at a payment boundary, a payment that was already refunded, a tie on the date, and a refund that is one cent too large."
