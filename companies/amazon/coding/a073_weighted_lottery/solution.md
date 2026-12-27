# a073 solution: Weighted lottery that picks k winners

The source gave only a short description, with no examples to check. The exact chance rule used here is an assumption from question.md.

**Clarifying questions:**

- Is the chance proportional to the bid, or does it only have to rise with the bid? This solution uses proportional chances within each draw.
- Can one person win twice? This solution says no, and variant 1 covers yes.
- Does the output order matter? This solution returns the draw order.
- How large can `n` and `k` be, and are the bids whole numbers from 1 to 100? The small bid range matters for the fast solution.
- What should happen when `k > n`? This solution raises `ValueError`.
- Is the whole list in memory, and will the lottery run many times on changing data?

**Brute force:** Give each person as many tickets as their bid. For each draw, pick a random ticket number below the number of tickets left. Then walk through the people and subtract bids until the ticket falls inside someone's block. Remove that person and repeat. This is correct and takes $O(nk)$ time and $O(n)$ space. With $n = 200{,}000$ and $k = 100{,}000$ it needs billions of steps.

**Optimal approach:** People with the same bid are interchangeable, and there are only 100 possible bids. The solution therefore puts people into 100 groups by bid.

1. A group with bid $b$ and $c$ people owns $b \cdot c$ tickets.
2. For each draw, pick a random whole number `ticket` from 0 up to, but not including, the tickets left.
3. Walk through at most 100 groups and subtract group totals until `ticket` falls inside a group.
4. Inside that group, person number `ticket // bid` wins, because each member owns `bid` tickets in a row.
5. Remove the winner by moving the last group member into the empty place. Then subtract the bid from the tickets left.

Exactly `bid` ticket numbers lead to each person, so the chance is `bid / tickets_left`. The code uses whole numbers only, so there is no rounding error.

**Why it is optimal:** The contract says that any bad bid raises an error. Suppose a correct algorithm accepted a valid input without reading bid $i$. Changing that bid to 0 would not change what the algorithm saw, so it would wrongly accept the bad input. It must therefore read all $n$ bids, which gives a lower bound of $\Omega(n)$. The solution takes $O(n + Bk)$ time with $B = 100$ and $k \le n$, which is $O(n)$ for a fixed $B$. The bound depends on the input check. Without that check, variant 4 shows that a draw does not need to read every bid.

**Complexity:** The time is $O(n + Bk)$, where $B = 100$ is the largest bid. The space is $O(n + B)$. A Fenwick tree over the 100 groups would reduce the draw cost to $O(\log B)$, but the simple loop is easier to write correctly.

**Variants:**

1. **Repeat wins allowed:** The ticket ranges never change, so build prefix sums once. Each draw picks a ticket and uses binary search to find its owner. The time is $O(n + k \log n)$. `bisect_right` is the correct call, because a ticket equal to a person's end value belongs to the next person.
2. **Bids without an upper limit:** Groups no longer help, because every bid can be different. A Fenwick tree stores the bids and supports "find the owner of this ticket" and "set this bid to zero" in $O(\log n)$ each. The total time is $O(n + k \log n)$, and Python whole numbers keep it exact.
3. **Stream of people:** Give each person a random waiting time from an exponential distribution whose rate is their bid. The $k$ shortest times win, in order of time.
   - The minimum of independent exponential times belongs to person $i$ with probability $b_i / \sum_j b_j$, which is the rule for the first draw.
   - After the first winner, the exponential distribution has no memory, so the remaining times behave like a fresh race among the remaining people. This gives the rule for every later draw.
   - A heap of size $k$ keeps the shortest times. The worst-case time is $O(n \log k)$ and the space is $O(k)$.
   - This method uses floating point numbers, so the chances carry a tiny rounding error.
4. **Bids in a slow store:** Pick a person uniformly. Accept that person with probability `bid / 100`, and otherwise start the draw again. Skip people who already won. An accepted person is then chosen in proportion to the bid. When $k \le n/2$, at least half of the people are still available and each is accepted with probability at least 1/100. The expected number of tries per draw is therefore at most 200, whatever the size of $n$. The method becomes slow when $k$ is close to $n$, so use the main solution there.
5. **Live lottery:** Keep the 100 groups and add a dictionary from each person to their bid and place in the group. Joining, changing a bid and leaving take $O(1)$ expected time. A draw checks at most 100 groups.

**Follow-ups:**

1. **How do you test a function whose output is random?** I pass the random source in, so a seed makes each run repeatable. I first test facts that hold for every seed, such as different winners, valid numbers and the right count. For small inputs I compute the exact probability of every ordered result with fractions. I then draw thousands of times and compare the counts with a chi-square score. The limit is loose enough that a correct program is very unlikely to fail.
2. **Is a person's chance of being among the k winners proportional to the bid?** It is for $k = 1$ and in general it is not for larger $k$. With bids 1, 2 and 3 and $k = 2$, the chances are 5/12, 11/15 and 17/20, while the bids have the ratio 1 to 2 to 3. For $k = n$ everyone wins with chance 1.
   - A higher bid still gives a strictly higher chance when $k < n$. Take any winner list that has the lower bidder and lacks the higher one, and swap in the higher one. The numerator grows, and the sums left after that place shrink, so the new list is more likely.
   - If the business needs chances of exactly $k b_i / S$, where $S$ is the sum of the bids, systematic sampling gives them. This works only when no value is above 1.
3. **The people are spread over many machines. How do you pick k winners?** Each machine runs the stream method and returns its $k$ shortest waiting times with the person ids. A coordinator merges the lists and keeps the $k$ shortest overall. This is correct because any global winner is also among the $k$ shortest on its own machine. Each machine needs its own independent random source.
4. **How do you make the draw fair and possible to audit?** A secure source such as `random.SystemRandom` prevents prediction, but its draws cannot be replayed. For an audit, freeze the list of bids and publish its hash and a hash of a secret seed before the draw. Afterwards reveal the seed, so anyone can rerun a documented generator and get the same winners. Mixing in a public random value that appears after the freeze stops the operator from trying many seeds. I would also store the winners once under a draw id, so a retry cannot produce a second result.
5. **How would you change the link between bid and chance?** Replace the bid with a weight $w(b)$ that rises with $b$. A square root or a logarithm of $1 + b$ reduces the advantage of large bidders. The group method still works, because it needs only one weight for each possible bid. I would scale the weights to whole numbers to keep the draw exact.

**Pitfalls:**

- `random.choices` allows repeat winners, so it does not solve the base problem.
- The ticket must come from `randrange(total)`. A range that includes `total` has one ticket with no owner.
- The comparison is `ticket < group_tickets`. Using `<=` gives one group an extra ticket.
- The tickets left must shrink after each win. Otherwise the chances are wrong and a ticket may have no owner.
- Picking a group by its bid alone ignores how many people it holds.
- Sorting by `random() * bid` looks natural, but it does not give proportional chances. With bids 1 and 2, the second person would win with chance 3/4 when it should be 2/3.
- Python treats `True` as the number 1, so the input check rejects booleans separately.

**How to say it in the interview:**

1. "I want to confirm the rule first. I will treat the chance as proportional to the bid, and each person can win once. Is that right?"
2. "The simple way is to give each person as many tickets as their bid, draw a ticket and scan for the owner. That takes $O(nk)$ time."
3. "Bids run only from 1 to 100, so I can group people by bid. A draw then scans at most 100 groups."
4. "One random number picks both the group and the person. I remove the winner by swapping with the last member, and I subtract the bid from the total."
5. "I will trace bids 1, 2 and 3. There are six tickets, so ticket 0 is person 0, tickets 1 and 2 are person 1, and tickets 3 to 5 are person 2."
6. "The total time is $O(n + 100k)$. If bids had no limit I would use a Fenwick tree, and for a stream I would keep the k shortest exponential waiting times."

The round gave about 30 minutes for two coding problems, so plan about 15 minutes for this one. State the rule out loud early, because the candidate reported that the interviewer did not explain the problem.
