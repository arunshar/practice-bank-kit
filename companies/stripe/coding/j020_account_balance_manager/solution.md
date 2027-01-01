# j020: Account balance manager (solution)

**Clarifying questions:**
- Are amounts whole cents? I assume integers, so sums stay exact.
- May a balance reach exactly 0? Yes, and only a result below 0 is a problem.
- Which accounts belong in each output? Step 1 keeps only totals above 0, and Step 2 also keeps zero balances.
- Does an account appear in Step 2 when all its transactions were rejected? I leave it out, and I say so.
- Should the rejected list hold the transactions or their positions? It holds the original dictionaries in order.
- Can the platform account run out in Step 3? The statement tells us to assume that it cannot.
- Do later deposits pay the platform back? They do not, because the statement asks for the total paid.

**Brute force:** Keep a log of every accepted money movement. For each new transaction, add up the whole log to find the balance that matters. With $n$ transactions this takes $O(n^2)$ time and $O(n)$ space. The test file uses this method as its reference.

**Optimal approach:** The decision on a transaction needs only the current balances. The old transactions no longer matter, so one number per account replaces the whole log. A dictionary holds those numbers.

1. For Step 1, add each amount to its account's number. Filter once at the end and keep the totals above 0. An account may dip below 0 and recover, so a filter inside the loop would be wrong.
2. For Step 2, compute the new balance first. If it is below 0, append the transaction to the rejected list. Otherwise store the new balance. The check comes before the write, so a rejection has nothing to undo.
3. For Step 3, compute the new balance in the same way. If it is below 0 for a user, add the missing amount to the total and store 0.
4. Skip the platform's own transactions in Step 3. Nobody covers the platform, and the answer does not depend on its balance.

On Example 3, account_A falls 50 short, account_B falls 50 short, and account_A then falls 30 short. The total is 130.

**Why it is optimal:** Every amount can change the answer to each step, so a correct method must read all $n$ transactions. That takes $\Omega(n)$ time. One pass with a dictionary takes $O(n)$ expected time, so no method has a better growth rate.

**Complexity:** Let $n$ be the number of transactions, $m$ the number of accounts and $r$ the number of rejections. Each step takes $O(n)$ expected time, because it does a constant number of dictionary operations per transaction. The space is $O(m)$ for Steps 1 and 3, and $O(m + r)$ for Step 2 including the output. These bounds treat an amount as a fixed-size number and an id as a short string.

**Variants:**

*Smallest platform reserve.* Step 3 rejects nothing, so every account follows one fixed path that does not depend on the reserve. Let $d_t$ be the total change of the platform balance after $t$ transactions, with $d_0 = 0$. A reserve $R$ works exactly when $R + d_t \ge 0$ for every $t$. The smallest one is $-\min_t d_t$, which one pass finds in $O(n)$ time and $O(m)$ space. In Example 3 without its first row, the platform pays 50, 50 and 30. The lowest value is $-130$, so the answer is 130.

*The platform can run out.* This version must track the platform balance, because the balance now decides what happens. Compute `shortfall = -(balance + amount)`. A shortfall of 0 or less means that the account can pay alone. If the shortfall is positive and the platform holds at least that much, move it from the platform and set the account to 0. In every other case, reject the withdrawal. Both checks come before any write. The time is $O(n)$ and the space is $O(m + r)$.

*Later deposits pay the platform back.* Keep the unpaid debt of each account. A deposit first moves `min(amount, debt)` to the platform, and the rest goes to the account. An account has balance 0 whenever it owes money, because it was set to 0 when it borrowed and its deposits go to the debt first. The time stays $O(n)$. Payback can change later decisions, as the example in question.md shows. The platform gets its 10 back from ana and lends it to bo, so nothing is left when ana asks again.

*Text rows with timestamps, in any order.* Parse the rows, sort them by timestamp alone and run any step on the result. Python's sort is stable, so equal timestamps keep their input order. Parsing is linear in the length of the text, and the sort takes $O(n \log n)$ time. Step 1 does not need the sort, because a sum does not depend on order. Steps 2 and 3 do need it.

**Follow-ups:**

1. *Should Step 3 track the platform balance?* The returned total does not need it, so `process_with_coverage` leaves it out. The reference code in the source does track it, and both versions return the same total. I would track it as soon as somebody asks whether the platform had enough money. Then I subtract each cover from the platform balance and add the platform's own transactions to it. I would say this choice out loud, because a reader may expect to see the transfer in the code.

2. *Why integers and not floats?* A binary float cannot hold most decimal fractions exactly. In Python, `0.1 + 0.2 == 0.3` is `False`. A balance that should be 0 can then come out slightly below 0, and Step 2 would reject a valid withdrawal. Whole cents avoid this, and Python integers do not overflow.

3. *How would you test that no money is created or lost?* In Step 2, I check that the sum of the final balances equals the sum of all amounts minus the sum of the rejected amounts. I also check that no balance is below 0. A cover moves money between two accounts, so the same check holds for variant 2. The tests run it on random lists. In production I would store each movement as a debit and a credit that sum to 0, and I would compare stored balances with that ledger on a schedule.

4. *What changes for a live stream with repeated messages?* I would turn the function into a class that keeps the balances and has one `apply` method. Each transaction needs a unique id from the sender. I store the id with its result, in the same database transaction as the balance change. A repeated id returns the stored result and moves no money. A known id that arrives with a different amount is an error.

5. *How do you stop an overdraft with two servers?* The check and the write must happen as one atomic step. In SQL, one statement can do both: `UPDATE accounts SET balance = balance - :x WHERE id = :id AND balance >= :x`. Zero changed rows means that the withdrawal is rejected, or that the account does not exist. A cover touches two rows, so I put it in one transaction and lock the rows in a fixed order, such as by id. The fixed order prevents two such transfers from deadlocking on each other.

6. *What do you do with a late transaction?* It can change earlier decisions. A late deposit could make a rejected withdrawal valid, and a late withdrawal could make an accepted one invalid. Money that has left cannot simply be taken back. I would decide by arrival order, store the event time for reports, and post a correction as a new entry. If the business accepts a short delay, I would hold transactions for that window and sort them inside it.

7. *What changes with several currencies?* The key becomes `(account_id, currency)`, and amounts in different currencies are never added. Each amount is stored in the smallest unit of its currency, because some currencies have no cents. The platform then needs a balance per currency. If it may convert money, I need a rate source, a rounding rule and a record of the rate used.

8. *What happens to the platform account at high volume?* Each cover locks the same row, so covers run one after another. I would split the platform balance into several sub-accounts and pick one by a hash of the customer id. A sub-account can run out while the others still hold money. In that case I try others or rebalance them before I reject. Normal withdrawals with enough money do not touch the platform at all.

**Pitfalls:**
- Do not return zero or negative totals in Step 1, and do not drop zero balances in Step 2. The two steps have opposite rules.
- Do not use `<= 0` in the overdraft test. A withdrawal of the full balance is valid.
- Do not store 0 for an account in Step 2 before the check. An account with only rejected transactions would then appear in the output.
- Do not forget to reset the covered account to 0. Otherwise its next deposit disappears into an old debt, and the total comes out wrong.
- Do not count the platform's own withdrawals as cover.
- Do not sort on more than the timestamp in variant 4. Rows with equal timestamps would then be reordered, and a withdrawal could move ahead of its deposit.
- `str.isdigit` accepts digits from other scripts, so the parser compares with the ten ASCII digits.

**How to say it in the interview:**
1. "I will confirm the format first. Amounts are signed whole cents, and a balance of exactly 0 is fine."
2. "Step 1 is a running sum per account in a dictionary, and I filter for positive totals at the end."
3. "Step 2 adds one check before the write. I compute the new balance, and I keep the original transaction in a rejected list if it is below 0."
4. "Zero balances stay in the Step 2 result. An account that never had an accepted transaction is not there, and I can add it if you want it."
5. "Step 3 replaces the rejection with a cover. I add the missing amount to the total and set the user to 0."
6. "You told me to assume that the platform has enough money, so I do not reject anything. If it could run out, I would track its balance and check it before each cover."
7. "I will test a withdrawal on a new account, a withdrawal to exactly 0 and the platform's own transactions."
