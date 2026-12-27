# a010 solution: Allocate inventory by bid priority

**Clarifying questions:**

- In what order should I return the ids? I will use increasing order.
- Does a customer who asked for zero units count as receiving nothing? I will say yes.
- Who goes first when both the bid and the timestamp are equal? I will use the smaller id.
- Can one customer send several requests? I will treat a repeated id as invalid input.
- How large are the quantities and the stock? The answer decides whether a unit-by-unit simulation is fast enough.

An online assessment has no interviewer to ask. In that case, read the page for these rules, state each choice in a comment, and check it against the sample tests.

**Brute force:** Sort by bid descending and then by timestamp. In each bid group, cycle through the customers and hand out one unit per turn. Drop a customer when the quantity is met, and stop when the stock is empty. Let $n$ be the number of requests, $I$ the stock and $D$ the total demand. Each turn hands out one unit, so the time is $O(n \log n + \min(I, D))$. This is correct, but it is too slow when the stock is near $10^{12}$.

**Optimal approach:** The question asks only who gets zero units, so the first round of each bid group is the only round that matters.

Take a group of $k$ customers who each want at least one unit, and let $S$ be the stock when the group starts. The first round gives one unit to each customer in turn order until the stock runs out.

- If $S \ge k$, everybody in the group gets a unit, so nobody in it is in the answer.
- If $S < k$, the first $S$ customers get one unit each and the stock is then empty. The other $k - S$ customers get nothing.

So the customers with zero units are exactly those at positions $S, S+1, \dots$ (counting from 0) in the turn order. In Python that is the slice `tier[S:]`. The group then uses $\min(S, \text{group demand})$ units, so the next group starts with $\max(0, S - \text{group demand})$.

Example 1 runs as follows. The bid 8 group starts with 18 units and uses 7. The bid 5 group starts with 11 units and has two customers, so both are served. Its demand is 12, so the stock falls to 0. The bid 3 group starts with 0 units, so customer 4 is in the answer.

**Why it is optimal:** The answer is listed in increasing id order, and that alone forces a sort. Set the stock to 0. The output is then all $n$ ids in sorted order, so any algorithm for this problem also sorts $n$ distinct integers. A comparison-based algorithm needs $\Omega(n \log n)$ comparisons for that, so $O(n \log n)$ is the best possible in the comparison model. If any output order were allowed, this argument would not apply. A selection-style partition on the bid could then find the group where the stock runs out in expected $O(n)$ time, and a second selection by timestamp would split that group.

**Complexity:** The time is $O(n \log n)$ for the two sorts plus $O(n)$ for the scan. The extra space is $O(n)$. Neither depends on the stock or the quantities.

**Variants:**

- **Full allocation:** Every group that the stock can cover gets its full demand. At most one group is covered only in part, and every later group gets nothing. For the partial group, find how many complete rounds fit. Sort the quantities and jump from one distinct quantity to the next, because the number of active customers does not change in between. A jump from level $a$ to level $b$ with $m$ active customers costs $(b - a) \cdot m$ units. When the next jump costs too much, divide the remaining stock by $m$. The quotient is the number of extra complete rounds. The remainder goes one unit each to the first customers, in turn order, who still want more. The time is $O(n \log n)$.
- **Smallest sufficient stock:** Every better group must be filled before the lowest bid group starts. That group then needs one complete round. The answer is the total demand of all better groups plus the number of customers in the lowest group. Customers who asked for zero are ignored. In Example 1 this is $7 + 12 + 1 = 20$.

**Follow-ups:**

1. **Very large stock and quantities:** The method above never loops over units, so the time does not change. Python integers do not overflow. In Java or C++ I would use a 64-bit type for the running stock and the group demand. With $2 \times 10^5$ requests of $10^{12}$ units, the total is $2 \times 10^{17}$, which fits in a signed 64-bit integer.
2. **Many inventory values:** Each customer has a threshold, which is the smallest stock that gives that customer one unit. It equals the demand of all better groups plus the customer's position in the turn order, counting from 1. Thresholds increase along the sorted order. After one $O(n \log n)$ sort, a binary search finds the first customer who is not served, in $O(\log n)$ per query. Everyone from there on gets nothing, and so do the customers who asked for zero. Listing the ids costs extra time for the size of the output.
3. **Several requests per customer:** I would first ask whether each request takes its own turn. If it does, I run the same method with a request id, and a customer is in the answer only when none of that customer's requests got a unit. If the requests should merge, I need a rule for which bid and timestamp survive.
4. **Requests that arrive over time:** The batch rule needs all bids before it starts, because a later and higher bid changes the result. The usual choice is to collect requests in short windows and allocate each window as a batch. If stock must go out immediately, a priority queue ordered by bid and then by round and timestamp gives the next unit in $O(\log n)$. I would also say clearly that units already shipped cannot be taken back, so the result can differ from the batch result.
5. **Fairness and gaming:** Taking turns protects small buyers from a large buyer with the same bid. A buyer can get extra turns by splitting into several accounts, and can move ahead of a group by bidding slightly more. A limit per verified customer reduces the first problem. A low-bid customer may never be served, so the business could reserve part of the stock if that matters.

**Pitfalls:**

- Filling one customer completely before the next one in the same group is the common mistake. The source example does not catch it, because both methods return `[4]` there. Example 2 does catch it: the wrong method returns `[10, 12, 13]`.
- The stock must not go below zero. In Python, a negative stock makes `tier[stock:]` count from the end of the list, and the answer is then silently wrong.
- A customer who asked for zero must not take a position in the first round. Otherwise that customer pushes someone else out.
- The sort has mixed directions, with bid descending and timestamp ascending. The key `(-bid, timestamp, id)` handles this.
- A simulation that keeps finished customers in the loop can waste time on empty turns.

**How to say it in the interview:**

1. "I will confirm the rules first: higher bids go first, equal bids take turns by timestamp, and I return the ids that get nothing."
2. "The direct solution simulates one unit at a time. It is correct, but its time grows with the stock."
3. "I only need to know who gets zero. That is decided in the first round of each bid group, because anyone missed in that round finds the stock empty."
4. "So I sort by bid and timestamp and walk the groups. If a group starts with S units, everyone after the first S customers gets nothing. Then I subtract the group's demand and stop at zero."
5. "On the example, 18 becomes 11 after the top bid and 0 after the next group, so customer 4 is the answer."
6. "The time is O(n log n) and it does not depend on the stock. I would test zero stock, zero quantity, equal timestamps and a group that uses the stock exactly."
