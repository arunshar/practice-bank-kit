# h020: Refund waterfall across payment methods, solution

The source gives the payment order, so the main work is clean code and careful edge cases. Say the sort key aloud before you write code, because the interviewer often questions it.

**Clarifying questions:**

- The methods go CREDIT, CREDIT_CARD, PAYPAL, and the newest payment goes first inside a method. Is that right?
- How are ties broken when the method and the date are the same? I keep the order of the list.
- What should happen when the refund is larger than what is left? I raise an error, and I can add an option that pays what is there.
- Can a payment have the amount 0? I accept it and leave it out of the result.
- Are amounts integers in one currency?

**Brute force:** Give back the refund one unit at a time. For each unit, scan all payments and pick the first one in refund order that still has money. For a refund of $A$ units over $n$ payments and $r$ prior refunds this takes $O(r + A \cdot n)$ time. The test file uses this version as its oracle.

**Optimal approach:** The key insight is that the units never need separate decisions. Once the payments are in refund order, each payment gives the smaller of two numbers: the amount it has left, and the amount still to refund.

1. Build a map from payment id to the amount left, and subtract every prior refund.
2. Compare the refund with the sum of the map. Raise an error when it is larger, unless a short fill was asked for.
3. Sort the payments by the key (method rank, date descending). The sort is stable, so equal keys keep the list order.
4. Walk through the sorted payments. Take `min(left, remaining)` from each one, skip payments with nothing left, and stop when `left` is 0.
5. Give each part the next label. The labels follow the allocation order and not the order of the input.

Here is the reported example. The amounts left are 20, 60 and 40, and the refund is 50.

| Payment in refund order | Left on it | Taken | Still to refund | Output |
|---|---|---|---|---|
| 1, CREDIT, 15 January | 20 | 20 | 30 | `(a, 1, CREDIT, 20)` |
| 3, PAYPAL, 20 January | 40 | 30 | 0 | `(b, 3, PAYPAL, 30)` |
| 2, PAYPAL, 10 January | 60 | not reached | 0 | none |

**Why it is optimal:** The rules allow one result only. The first payment with money left must be drained before the next one is used, so it gives exactly `min(left, remaining)`. The same argument then applies to the rest of the refund.

For the time bound, take a full refund over one method with different dates. The output then lists all payments from newest to oldest, so the function has sorted them. Any algorithm that only compares dates therefore needs $\Omega(n \log n)$ comparisons in the worst case. Dates are small integers, so a radix sort could avoid that bound, but the gain is not worth the extra code here.

**Complexity:** With $n$ payments and $r$ prior refunds, the time is $O(n \log n + r)$ and the space is $O(n)$. The labels of $p$ parts cost $O(p \log p)$ characters, and $p \le n$, so the bound already covers them. When only $d$ payments are touched, a heap built in $O(n)$ lowers the ordering cost to $O(n + d \log n)$.

**Variants:**

- **No earlier refunds:** The list is empty, so every payment starts with its full amount. The code path is the same.
- **Short fill:** The walk already stops when the payments run out. The option only skips the check in step 2. The caller must compare the sum of the parts with the request, because the result is smaller without an error.
- **Another ordering rule:** All rules live in one key function, so a new rule is one line. `lambda p: p.paid_on` gives the oldest payment first, and `lambda p: -p.amount` gives the largest first. `allocate_refund` and the next two variants call this function.
- **Another method list:** The rank of a method is its position in the list. With $m$ methods the time is $O(n \log n + r + m)$.
- **History order:** The key is the same for every payment, so the stable sort returns the list as it is. Python's sort detects the sorted input and takes $O(n)$ time, so the total is $O(n + r)$ apart from the labels.
- **Live ledger:** `RefundLedger` keeps the open payments in a heap with the same key and the position as the tie-break. Adding a payment costs $O(\log n)$. A refund that drains $d$ payments costs $O(1 + d \log n)$. Each payment is drained at most once, so $n$ payments and $q$ refunds cost $O(n \log n + q)$ in total. A sorted list with a pointer is simpler when no payment can arrive after the first refund.

**Follow-ups:**

1. **The ordering rule:** I give the reason as a guess and ask for the real one. Credit is cheap for the company and arrives at once, a card refund has fees, and the newest payment is the least likely to have a closed card. Then I show that the rule sits in one key function: `(rank[method], -date)`. If the rule changes, I change the tuple and the tests, and the walk stays the same.
2. **Refund larger than the rest:** I reject the whole request before any allocation, because a partial refund that looks like a success hides a bug. If the product wants a partial refund, `short_fill=True` allocates what is left. In a real service I would also return the amount that was not covered, so the caller has to handle it.
3. **Many refunds on one booking:** I keep state between calls, as `RefundLedger` does. Calling the base function each time repeats the sort and reads the whole refund history again.
4. **Retries and parallel requests:** Each request carries an idempotency key with a unique constraint, and a retry returns the stored result. The service locks the booking row, computes the allocation, and writes the refund rows in one database transaction. Without the lock, two requests can read the same remaining amount and both spend it.
5. **Provider rejects one part:** I store each part as its own row with a status such as pending, succeeded or failed. Pending parts hold their money, so another refund cannot take it. A failed part is retried when the error is temporary. For a closed card, the policy may send that part to a bank transfer or to credit. The parts that succeeded stay as they are.
6. **Split in proportion:** Each payment gets the floor of $A \cdot r_i / R$, where $r_i$ is its remaining amount and $R$ is the total. Fewer than $n$ units are left over, and they go to the payments with the largest fractional parts, with a fixed tie rule. Integer arithmetic keeps the sum exact. No payment exceeds $r_i$, because $A \le R$, and a payment with a fractional part has a floor below $r_i$.
7. **Several currencies:** I store the currency on each payment and refund in that currency. The refund amount needs one reference currency, and the policy must say which exchange rate applies. I would use the rate stored with the original payment, so the guest gets back what was charged. Amounts stay in the minor unit of each currency, and that unit is not always one hundredth.

**Pitfalls:**

- Subtract prior refunds before the walk. Otherwise a payment can be refunded twice.
- Do not add a part of 0 for a payment that was already drained or that had the amount 0, or when the refund ends exactly at a payment boundary. An empty part would also use up a label.
- Reversing the whole sort to get the newest date first also reverses the method order and the ties. Negate only the date.
- Sorting the method names as text gives the right order by luck, because CREDIT, CREDIT_CARD and PAYPAL are in alphabetical order. A rank table survives a new method.
- Return the parts in allocation order. The source says that interviewers check this.
- Check the total before changing any state. Otherwise a rejected refund leaves the ledger half updated.
- Do not use floats for money, because `0.1 + 0.2` is not equal to `0.3`.
- In Python, `True` passes `isinstance(x, int)`, so the code compares the exact type.

**How to say it in the interview:**

1. "First I want to confirm the refund order. My key is the method rank and then the date, newest first, and ties keep the input order."
2. "I subtract the prior refunds from each payment, so I know what is still refundable."
3. "If the new refund is larger than that total, I raise an error. Tell me if you prefer to refund what is left."
4. "Then I sort the payments by the key and take the minimum of what is left on the payment and what is left to refund."
5. "Sorting the $n$ payments takes $O(n \log n)$ time, and I read each of the $r$ prior refunds once. The time is $O(n \log n + r)$ and the space is $O(n)$."
6. "The ordering rule is one key function, so I can change it without touching the rest."
7. "I will test one payment that covers everything, a refund across two methods, a prior refund, and a refund above the total. Then I will add a date tie and a payment of 0."
