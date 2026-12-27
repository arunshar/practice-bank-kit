# j020: Account balance manager (solution)

The source gave only a short summary with a cut-off last sentence. This solution follows the choices in the Assumptions list of question.md.

**Clarifying questions:**
- Is a withdrawal a negative amount, or is there a type field? We use a signed integer number of cents.
- May a balance reach exactly 0? Yes, and only a result below 0 is a problem.
- What should happen to a rejected withdrawal? We change nothing, record its position and continue.
- Does the platform pay the full withdrawal or only the missing part? It pays only the missing part.
- Can the platform account run out? It can in our reading, and then the withdrawal is rejected.
- Do later deposits pay the platform back? They do not in the base step. Variant 1 adds payback.
- Is the list already in time order? The summary says that it is ordered. Variant 3 handles rows in any order.

**Brute force:** Keep a log of every accepted money movement. For each new transaction, add up the whole log to find the balances that matter. With $n$ transactions this takes $O(n^2)$ time and $O(n)$ space. The test file uses this method as its reference.

**Optimal approach:** The decision on a transaction needs only the current balances. The old transactions no longer matter, so one number per account replaces the whole log. A dictionary holds those numbers.

1. For Step 1, add each amount to its account's number.
2. For Step 2, compute the new balance first. If it is below 0, record the position. Otherwise store it.
3. For Step 3, compute `shortfall = -(balance + amount)`. A shortfall of 0 or less means that the account can pay alone.
4. If the shortfall is positive and the platform holds at least that much, take it from the platform and set the account to 0. Add it to the total covered for that account.
5. In every other case, record the position. Both checks come before any write, so a rejection has nothing to undo.
6. The platform account never gets cover, because it would be lending money to itself.

**Why it is optimal:** Every amount can change the answer to Step 1, so a correct method must read all $n$ transactions. That takes $\Omega(n)$ time. One pass with a dictionary takes $O(n)$ expected time, so no method has a better growth rate. Step 1 must also return one number for each of the $m$ accounts, so its output alone has size $m$.

**Complexity:** Let $n$ be the number of transactions, $m$ the number of accounts and $r$ the number of rejections. Each of the three steps takes $O(n)$ expected time, because it does a constant number of dictionary operations per transaction. The space is $O(m + r)$ including the output. These bounds treat an amount as a fixed-size number and an id as a short string.

**Variants:**

*Later deposits pay the platform back.* Keep the unpaid debt of each account. A deposit first moves `min(amount, debt)` to the platform, and the rest goes to the account. An account has balance 0 whenever it owes money, because it was set to 0 when it borrowed and its deposits go to the debt first. The time stays $O(n)$. Payback can change later decisions, as the example in question.md shows. The platform gets its 10 back from ana and lends it to bo, so nothing is left when ana asks again.

*Smallest platform reserve.* If nothing is rejected, every account follows one fixed path that does not depend on the reserve. Let $d_t$ be the total change of the platform balance after $t$ transactions on that path, with $d_0 = 0$. A reserve $R$ works exactly when $R + d_t \ge 0$ for every $t$. The smallest one is $-\min_t d_t$, which one pass finds in $O(n)$ time. In Example 2 the platform gains 100 and then loses 50, 60, 50 and 1. The lowest value is $-61$, so the answer is 61.

*Text rows with timestamps, in any order.* Parse the rows, sort them by timestamp alone and run any step on the result. Python's sort is stable, so equal timestamps keep their input order. The sort takes $O(n \log n)$ time. Step 1 does not need the sort, because a sum does not depend on order. Steps 2 and 3 do need it.

**Follow-ups:**

1. *How would you test that no money is created or lost?* I check that the sum of all final balances equals the sum of all accepted amounts. A cover moves money between two accounts, so it does not change that sum. I also check that no balance is below 0 after Steps 2 and 3. The tests run both checks on random lists. In production I would store each movement as a debit and a credit that sum to 0, and I would compare stored balances with that ledger on a schedule.

2. *What changes for a live stream with repeated messages?* I would turn the function into a class that keeps the balances and has one `apply` method. Each transaction needs a unique id from the sender. I store the id with its result, in the same database transaction as the balance change. A repeated id returns the stored result and moves no money. A known id that arrives with a different amount is an error.

3. *How do you stop an overdraft with two servers?* The check and the write must happen as one atomic step. In SQL, one statement can do both: `UPDATE accounts SET balance = balance - :x WHERE id = :id AND balance >= :x`. Zero changed rows means that the withdrawal is rejected, or that the account does not exist. A cover touches two rows, so I put it in one transaction and lock the rows in a fixed order, such as by id. The fixed order prevents two such transfers from deadlocking on each other.

4. *What do you do with a late transaction?* It can change earlier decisions. A late deposit could make a rejected withdrawal valid, and a late withdrawal could make an accepted one invalid. Money that has left cannot simply be taken back. I would decide by arrival order, store the event time for reports, and post a correction as a new entry. If the business accepts a short delay, I would hold transactions for that window and sort them inside it.

5. *What changes with several currencies?* The key becomes `(account_id, currency)`, and amounts in different currencies are never added. Each amount is stored in the smallest unit of its currency, because some currencies have no cents. The platform then needs a balance per currency. If it may convert money, I need a rate source, a rounding rule and a record of the rate used.

6. *What happens to the platform account at high volume?* Each cover locks the same row, so covers run one after another. I would split the platform balance into several sub-accounts and pick one by a hash of the customer id. A sub-account can run out while the others still hold money. In that case I try others or rebalance them before I reject. Normal withdrawals with enough money do not touch the platform at all.

**Pitfalls:**
- Do not use `<= 0` in the overdraft test. A withdrawal of the full balance is valid.
- Do not take money from the account before you know that the platform can pay. A rejection must leave both balances as they were.
- Do not let the platform cover itself. The money would come from an account that is already too low.
- Do not use floats for money. In Python, `0.1 + 0.2 == 0.3` is `False`.
- Do not sort whole tuples in variant 3. Rows with equal timestamps would then be reordered by account id, and a withdrawal could move ahead of its deposit.
- Do not forget accounts whose only transaction was rejected. State whether they appear in the output.
- `str.isdigit` accepts digits from other scripts, so the parser compares with the ten ASCII digits.

**How to say it in the interview:**
1. "I will confirm the format first. Amounts are signed whole cents, and a balance of exactly 0 is fine."
2. "Step 1 is a running sum per account in a dictionary, so it is one pass."
3. "Step 2 adds one check before the write. I compute the new balance, and I record the position if it is below 0."
4. "The Step 3 rule needs a decision. I will have the platform pay only the shortfall, and I will reject the withdrawal if the platform cannot pay all of it. Does that match what you want?"
5. "I do both checks before any write, so a rejection leaves the state alone. The whole run is linear time."
6. "I will test the exact-balance case, the exact-reserve case and the platform's own withdrawal. Then I will check that the balances add up to the accepted amounts."
