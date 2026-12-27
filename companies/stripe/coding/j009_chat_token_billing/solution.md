# j009 solution: Chat token billing with two plans

**Clarifying questions:**

- Do I add up a user's tokens for the month before I count blocks, or do I count blocks per session? I assume monthly totals for each plan.
- How do I round a fraction of a cent? I assume the nearest cent, and an exact half cent goes up.
- Does a fractional included amount stay exact? I assume that it does.
- Does a fixed session with zero tokens still bring the fee and count in the ratio? I assume that it does.
- Can a record be malformed? I assume it should raise an error, because a silent skip would lose money.

**Brute force:** Collect the distinct user ids. For each user, scan the whole list again and add up the tokens and the session counts for each plan. Then apply the price rules. With $N$ sessions and $U$ users this takes $O(N \cdot U)$ time, which is $O(N^2)$ when every session has a new user.

**Optimal approach:** One pass over the sessions is enough, because the bill depends on only six numbers per user. For each plan these are the input tokens, the output tokens and the session count.

1. Parse each record and add it to the usage of that user and that plan.
2. Price the `payg` usage with a helper that counts whole blocks above an included amount. The included amount is 0 here.
3. Price the `fixed` usage with the same helper and the scaled included amount, and then add the scaled fee.
4. Sort the users by id and format the cents.

The key insight is that all three levels are one formula. Let $f$ be the number of fixed sessions and $t$ the number of all sessions of a user. A user with only fixed sessions has $f = t$, so Level 3 becomes Level 2. A user with only `payg` sessions has no fixed part, so Level 3 becomes Level 1.

The second insight is that the money can stay in integers. The prices are 3 cents and 4 cents per block, and the fee is 1,500 cents. For $T$ used tokens and $A$ included tokens, the overage blocks are

$$\left\lfloor \frac{T - A f / t}{100} \right\rfloor = \left\lfloor \frac{T t - A f}{100\,t} \right\rfloor$$

when $T t \ge A f$, and 0 otherwise. The right side uses only integers. The fee in cents, rounded with a half going up, is $\lfloor (2 \cdot 1500 f + t) / (2t) \rfloor$. Block charges are whole cents, so rounding the fee gives the same result as rounding the total.

**Why it is optimal:** Any session can change the bill, so a correct algorithm must read all $N$ records. This gives a lower bound of $\Omega(N)$. When every user has one session, the output lists the ids in sorted order. A method that only compares ids then needs $\Omega(U \log U)$ comparisons in the worst case. The solution matches both bounds. A radix sort on the characters avoids the comparison bound, but it gives no practical gain here.

**Complexity:** The time is $O(N + U \log U)$ and the space is $O(U)$, plus the output. This treats ids as short strings and token counts as machine-size integers.

**Variants:**

- **Level 1 alone:** `calculate_payg_billing` prices one plan with an included amount of 0. It rejects a `fixed` session, so a wrong level is visible at once.
- **Level 2 alone:** `calculate_unprorated_billing` calls the fixed-plan helper with a ratio of 1/1. It differs from Level 3 only for users with both plans. In the third example it gives $15.14, and Level 3 gives $7.71.
- **New grad version:** The report describes the same rules with a different story, so the same code applies. Budget time for reading and parsing.
- **Wording to watch:** A short summary of this question says to split the usage proportionally. The full statement scales the fee and the included amounts, and it does not move tokens between plans. The full statement wins.

**Follow-ups:**

The source shows no follow-ups. These answers are for the practice questions in `question.md`.

1. **Ten more plans:** I would add a small immutable `Plan` record with a fee, the included amounts and the block prices. A dictionary would map the plan name to its record. Pay as you go is then a plan with a fee of 0 and included amounts of 0, so one function `cost(usage, share, whole)` prices every plan. A new plan becomes a data change. I would keep a version and a start date on each price, so an old invoice can be computed again.
2. **Ratio by days:** Only the two integers `share` and `whole` change. They become the days on the plan and the days in the month. The input must then carry plan start and end times. I would ask which time zone defines a day and who pays for the day of a switch.
3. **Invoice lines:** I would store each line as whole cents and define the total as the sum of the lines. In this problem only the fee can have a fraction of a cent, so the lines add up already. With several scaled fees, separate rounding can miss the total by a cent or more. The largest remainder method then gives the spare cents to the lines with the largest fractions.
4. **Stream with duplicates:** Each session needs a unique id. I would record the id and update the running totals in one transaction, so a second delivery changes nothing. The running totals are the same six integers per user. I would compute the bill from the totals at the end of the month, because each new session can change the ratio.
5. **Too much data for memory:** If the users fit in memory, the single pass already works on a file that is read line by line. If they do not fit, I would partition the records by a hash of the user id and process each partition alone. Each partition writes a sorted file, and a merge of those files gives the final order.
6. **Fairness of the ratio:** A session count ignores the size of a session. A user with one large fixed session can add nine empty `payg` sessions. The ratio falls to 0.1, so the fee falls from $15.00 to $1.50, and the included amounts fall too. This helps a user whose fixed usage is small. A ratio by days is harder to game, and I would raise this with the product team.

**Pitfalls:**

- **Float blocks:** The source's suggested solution uses floats, and this can lose a block. Take 7 fixed sessions out of 25 and 11,300 fixed input tokens. Exactly 11,200 tokens are included, so 1 block is due and the bill is $4.23. In floats, `40000 * (7 / 25)` is `11200.000000000002`, so the overage is just below 100 and the result is $4.20.
- **Float rounding:** The format `:.2f` turns 5.625 into `5.62`, because an exact tie goes to the even digit. This solution gives $5.63. The source does not state the rule. If a hidden test with a ratio such as 3/8 fails by one cent, try the other tie rule and say so in a comment.
- **Blocks per session:** Counting blocks for each session undercharges a user with many small sessions. The first example does not reveal this error, because both methods give the same answer there.
- **Rounding the included amount:** Turning $40000/3$ into 13,333 changes the result when the usage is 13,433. The exact overage is $99\frac{2}{3}$ tokens, so no block is due.
- **Missing maximum with zero:** Usage below the included amount must not become a credit.
- **Wrong test for a subscriber:** Check the number of fixed sessions. A user with a fixed session and zero tokens still pays the fee.
- **Sorting finished lines:** The line `a!: $0.00` sorts before `a: $0.00`, but the id `a` sorts before `a!`. Sort by id.
- **Digit check:** `str.isdigit` accepts characters such as `²` and Arabic-Indic digits. Compare with the ten ASCII digits.

**How to say it in the interview:**

1. "The bill needs only six totals per user, so I will parse once and add up tokens and sessions for each plan."
2. "I will write one helper that charges whole blocks above an included amount. Pay as you go uses it with an included amount of zero, and the fixed plan uses it for overage."
3. "I will keep money in whole cents, and I will keep the ratio as two integers. Floats can lose a block when the ratio is something like 7/25."
4. "Level 3 scales the fee and the included amounts by fixed sessions over all sessions. A user with only fixed sessions has a ratio of one, so the Level 2 tests still pass."
5. "The statement does not say how to round a fraction of a cent. I round a half cent up, and I keep that in one line so it is easy to change."
6. "The time is $O(N + U \log U)$. I will test the edges at 99 and 100 tokens, usage equal to the included amount, and a user with both plans."
