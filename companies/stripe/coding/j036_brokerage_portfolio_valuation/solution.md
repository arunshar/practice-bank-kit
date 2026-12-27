# j036: Brokerage portfolio valuation, solution

The source gave only a short summary of Part 1. The rules solved here are the ones in the Assumptions section of `question.md`.

**Clarifying questions:**

- Is the list a record of finished trades or a list of orders? This decides whether a trade that does not fit is an error or a refusal.
- What should happen when a held symbol has no current price?
- Is money in cents or in decimals, and can shares be fractions?
- Is the list already sorted, and does `day` matter in this part?
- Should a closed position appear with value 0, or not at all?
- Are there fees or short sales?

**Brute force:** Scan the list once for the cash. Then, for each of the $S$ symbols, scan the full list again and add its buys and subtract its sells. Multiply each count by its current price. With $T$ trades this takes $O(T \cdot S)$ time, which can reach $O(T^2)$ when each trade has its own symbol. It also needs a separate pass to find an overdraft in the middle of the list.

**Optimal approach:** The key insight is that the past matters only through two things: the cash now and the share count of each symbol now. Keep one number for the cash and one dict from symbol to shares.

1. For a buy, compute `price * quantity`. Raise if it is above the cash. Otherwise subtract it and add the shares.
2. For a sell, raise if the quantity is above the shares held. Otherwise add the proceeds and subtract the shares. Delete the symbol when it reaches 0.
3. After the last trade, multiply each count by its current price. The total is the cash plus those values.

Trade prices change only the cash. Current prices change only the final values. Example 1 shows this: the 6 ACME shares are worth $6 \cdot 5500 = 33000$, although they were bought at 5000.

**Why it is optimal:** Suppose a correct method skips the price field of some buy in a valid list. Take an account with plenty of cash, and raise that price by one cent. The list is still valid, but the final cash falls by the quantity, so the right answer changes while the method's answer does not. So a correct method reads every trade, which costs $\Omega(T)$. The same argument holds for the current price of each held symbol. So the lower bound is $\Omega(T + S)$. The one-pass method matches it, with dict operations counted as expected $O(1)$, when every listed price belongs to a held symbol. Prices of other symbols add only the time to check their form, and that check is a choice made in question.md.

**Complexity:** Let $P$ be the number of current prices. The time is $O(T + P)$ expected, where the $P$ part comes from checking each price. The extra space is $O(S)$ for the symbols that are held.

**Variants:**

1. **Refuse trades that do not fit:** The replay is the same. It records the position and moves on where the base version raises. Both functions share one helper, so the two rules cannot drift apart. Time and space stay the same, plus the list of refused positions.
2. **Account value on past days:** Replaying from the start for each requested day costs $O(D \cdot (T + H))$ for $D$ days and $H$ price points. The better method sorts the requested days and moves forward through trades and prices once. It keeps the cash and the market value, which is the sum of shares times latest price. A trade changes the market value by the share change times the latest price. A price change adds the shares held times the price difference. A set holds symbols that are owned but have no price yet, and a requested day with a non-empty set raises. The time is $O(T + H \log H + D \log D)$.
3. **Profit per symbol:** Keep a queue of purchases for each symbol, with the shares left and the price paid. A sale takes shares from the front of the queue and may use several purchases. Each purchase is added once and removed at most once, and each sale leaves at most one purchase partly used. The total time is therefore $O(T + P)$, and the space is $O(T)$.

**Follow-ups:**

1. **One rule that checks the result:** The sum of all realized and unrealized gains equals `total - initial_cash`. Every cent of change comes from a trade profit or from a price move. The randomized test checks this rule on 3000 lists. A second check values each position at its own trade prices, where a trade must not change the total at the moment it happens.
2. **Live prices:** Keep the shares, the latest price per symbol and the current total. A tick for one symbol changes the total by `shares * (new - old)`, which takes $O(1)$. Variant 2 uses the same update. With many accounts, index accounts by symbol so that a tick reaches only the holders. Ticks can also be grouped for a short time, because a screen does not need every one.
3. **Short sales:** Allow a negative share count. Its value is negative, because the account must buy the shares back, so the total formula stays the same. The limit on a sale is no longer the shares held. It becomes a margin rule, which compares the account's total with a required part of the short value. That rule must be checked on price moves too, because a price rise alone can break it.
4. **Fractions and small decimals:** Keep integers and choose a smaller unit, such as millionths of a share and ten-thousandths of a dollar. The product has both scales, so round once at the end with a stated rule. `Decimal` also works and is easier to read, but it is slower. Binary floats cannot store 0.1 exactly, so an exact cash comparison can fail by a tiny amount.
5. **Stock split:** The old share count no longer matches the new price, so the position looks half as large as it is. Add a split event with a day and a ratio. Handling it multiplies the shares by the ratio, and it divides the price paid in each purchase lot by the same ratio. The total cost of a lot must stay the same, so store the total cost of the lot when the division is not exact.
6. **Late trade:** Store the trades as an append-only log, and treat balances as a result computed from it. Insert the late trade at its place and replay from the last snapshot before that day. The replay can show that a later trade no longer fits. That case needs a person or a stated policy, and the system must not hide it.
7. **Millions of accounts:** Accounts do not depend on each other, so split them by account id and process each account in order. Save cash and shares after each trade, with the position of the last trade included, so that a restart does not repeat a trade. Prices are shared and small, so each worker keeps its own copy. All parts of one report must use the same price snapshot, and the report should show its time.

**Pitfalls:**

- Using the trade price for the final value, or the current price for a sale.
- Checking only the final cash. A later sale can hide an overdraft in the middle of the list.
- Writing `>=` in the cash or share check, which refuses a trade that fits exactly.
- Leaving closed positions in the dict. They then show up with value 0, or they raise because they have no price.
- Using `current_prices.get(symbol, 0)`, which turns missing data into a wrong total.
- Using floats for money.
- In Variant 2, adding a trade at its own price and forgetting that the market value uses the latest listed price.

**How to say it in the interview:**

1. "I will treat the list as finished trades, so a trade that does not fit means bad data and I will raise. If these are orders, I can refuse and continue."
2. "The account needs only the cash and a share count per symbol, so one pass over the trades is enough."
3. "Trade prices move the cash. Current prices are used only at the end."
4. "I check each trade before I change anything, and an exact match with the cash or the shares is allowed."
5. "Let me run a small example: 1000 dollars, two buys and one partial sell, and I expect 1060 dollars in total."
6. "This is linear in the number of trades. I kept the replay in its own helper, because the next part will probably change the rules or use the day."
