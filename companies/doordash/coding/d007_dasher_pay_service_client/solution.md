# d007 solution: Dasher pay behind a mock order service

**Clarifying questions:**

1. Is a minute with two open orders paid once or twice? This decides the whole algorithm, so ask it first.
2. What is the unit of the timestamps? This solution uses whole minutes.
3. Can orders arrive out of order, have zero length or sit inside each other? This solution accepts all three.
4. Where do we round, and how? This solution rounds the final total once, and half a cent goes up.
5. What should happen for an unknown dasher, and when the service fails? This solution raises an error and never reports 0.

**Brute force:** Put every covered minute of every order into a set, and count the set. With $n$ orders of total length $L$ minutes, this takes $O(n + L)$ expected time and up to $O(L)$ space. It is easy to trust, so the randomized test uses it. It grows with the length of the orders, and it stops working when times are not whole numbers.

**Optimal approach:** Sort the orders by start time and walk through them once. Keep one number, `covered_until`, which is the latest end seen so far.

The key insight is that sorted order makes this one number enough. When we reach an order, every earlier order started no later than this one. So any minute from this order's start up to `covered_until` is already counted. The new part runs from `max(start, covered_until)` to `end`. We add its length only when `end` is past `covered_until`. An order inside another one, a duplicate and an order of zero length then add nothing, and they need no special case.

The code has two layers. The pure functions take plain data and a rate. `DasherPayClient.getPay` does four small things: it checks the ID, fetches the orders, calls the pure function and rounds. The service is never an argument of a pay function, so the pay rule can be tested with a literal list.

Trace for `[(0, 30), (20, 50)]` at 0.30:

| Order | `covered_until` before | New minutes | Total |
|---|---|---|---|
| (0, 30) | 0 | 30 | 30 |
| (20, 50) | 30 | 50 - 30 = 20 | 50 |

The pay is $50 \times 0.30 = 15.00$ dollars.

**Why it is optimal:** A correct method must read all $n$ orders, because an unread order could be the only one that covers some minute. This gives a lower bound of $\Omega(n)$, so the only extra cost here is the sort.

There is also a reason to expect the sort in a comparison-style method. Take $n$ integers $x_i$ and build the orders $(x_i, x_i + 1)$. Their covered time equals $n$ exactly when all the integers differ. So a method for covered time also decides whether $n$ integers are distinct. That problem has a known $\Omega(n \log n)$ bound in the algebraic decision tree model, which I cite here and do not prove.

The bound does not hold for bounded whole minutes. For one day with $T = 1440$ minutes, an array of count changes gives $O(n + T)$ time. The sorted version is still my choice, because it works for any time range and is short.

**Complexity:** Part 1 takes $O(n \log n)$ time and $O(n)$ space for the checked and sorted copy. Part 3 has the same cost for $n$ activities. The scan alone is $O(n)$ when the activities already arrive in order. The client adds one service call.

**Variants:**

**Payout endpoint with pay per open order:** Each open order now earns the base rate, so overlapping time must not be merged. Sort the activities by minute and start `active_count` at 0. At each activity, first add the minutes since the previous activity times `active_count`. Then change the count. Activities in the same minute add zero, because no time passes between them.

For the same two orders, the scan adds $20 \times 1 + 10 \times 2 + 20 \times 1 = 60$ order minutes. The pay is 18.00 dollars. The Part 1 pay was 15.00, and the difference is the 10 shared minutes at 0.30.

A simple check exists for this rule. The total equals the rate times the sum of all order lengths, because each order earns the base rate for its own full length. For valid data, one pass could therefore add the end minutes and subtract the start minutes with no sort at all. The scan is still useful when the rate changes with the count or the time of day, and it also catches an end that has no start.

The handler `PayoutEndpoint.handle` takes a method, a path and a body, and it returns a status and a dictionary. It has no web framework in it, so the tests call it directly. A framework route would only pass the request in and write the response out. Bad data from the upstream gives 502, because the caller did nothing wrong.

**Follow-ups:**

1. **Several overlapping orders:** Pay for the union of the intervals. The walk above counts each covered minute once. Summing the lengths would give 60 minutes for the example, although only 50 minutes passed.
2. **The interviewer says that the single-counted total is wrong:** Do not change the code at once. Write the two orders on a line, show 50 minutes on the clock, and give both totals: 15.00 when time is paid once and 18.00 when each order is paid. Then ask which total they expect. One candidate was told that both versions were wrong. The source does not explain why. A disagreement about the pay rule is one possible cause, and the start and end rule or the rounding are others. If they want pay per order, only the pure function changes.
3. **The service fails:** `getPay` lets the error out, because a pay of 0 after a timeout would look like a real answer. In production I would set a timeout and retry a small number of times with growing, randomized waits. A read has no side effects, so a retry is safe. An unknown dasher is not retried. This logic belongs in a wrapper that has the same `fetchOrders` method, so neither the client nor the pay function changes.
4. **Open orders and midnight:** Pass a window to the calculation. Skip an order that ends before the window starts or starts after the window ends, because clipping it would put its start after its end. Clip every other order with `max(start, day_start)` and `min(end, day_end)`, and treat an open order as ending at the time of the request. Label that result as an estimate, because it will grow. A business rule must say which day owns an order that crosses midnight. Clipping gives each day its own minutes, and the two parts add up to the whole.
5. **Many requests:** A finished day rarely changes, so store its result under the dasher, the day and the version of the pay rule. Use a short lifetime for the current day, and drop the stored value when a late order arrives. The endpoint only computes an amount. If it also moved money, it would need an idempotency key, so that a repeated POST pays once.

**Pitfalls:**

- Passing the service into the pay function. This is what the round is reported to check.
- Setting `covered_until = end` for every order. An inner order then moves it backwards, and `[(0, 100), (10, 20), (30, 110)]` is overcounted.
- Using the per-order rule in Part 1, or merging intervals in Part 3.
- Updating `active_count` before adding the pay for the time that has passed.
- Using a binary float for money. In Python, `0.1 + 0.2` is not equal to `0.3`.
- Trusting `Decimal` to be exact at any length. Python rounds each product to 28 digits by default, so the code sets the precision that each product needs.
- Rounding each order separately. Three one-minute orders at 0.125 give 0.39 that way, and the correct total is 0.38.
- Catching every error in the client and returning 0.

**Practice plan:** This plan follows the advice in the source.

1. Drill LeetCode 56 (Merge Intervals), and then change it to return the covered length.
2. Write the client class in 5 minutes, with the pay function kept separate from the data source.
3. Write the per-order scan in 15 minutes. Test an empty list, overlapping orders, and orders that start or end in the same minute.
4. Compare the per-order total with the sum of all order lengths times the rate. Then check that Part 1 pays shared time once.

**How to say it in the interview:**

1. "Before I code, I want to settle one rule. If two orders overlap for 10 minutes, do we pay 10 minutes or 20?"
2. "I will write a pure function that takes intervals and a rate. It knows nothing about the service, so I can test it with plain lists."
3. "I sort by start and keep the latest end so far. Each order adds only the part after that point. This is $O(n \log n)$ because of the sort."
4. "Here is a check by hand. Orders 0 to 30 and 20 to 50 cover 50 minutes, so at 30 cents the pay is 15 dollars."
5. "For the API layer, I add a small class. It fetches the orders, calls the function and rounds once. In a test I give it a fake service."
6. "I would test an empty list, touching orders, a nested order, a zero-length order and a service error. If you want pay per open order, I replace the pure function and keep the rest."
