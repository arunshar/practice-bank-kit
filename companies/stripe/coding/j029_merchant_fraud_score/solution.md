# j029: Merchant fraud score (solution)

The source confirms the three inputs, the additive values and the fact that every matching rule applies. It does not confirm what each value means, so this answer isolates that part and solves one possible reading.

**Clarifying questions:**
- Is the rule list shared by all transactions? The task says that every matching rule applies, so I check every rule against every transaction.
- What makes a rule match, and does an amount equal to the threshold count? I assume that the amount must be greater.
- Which property does each of the three values belong to? I ask for one worked example, because the row format alone cannot answer this.
- Does a repeat look at earlier rows only, and are the rows sorted by time? I assume the input order.
- What is the unit of the timestamp? Our reading only compares timestamps for equality, so the unit does not matter.
- In what order should the merchants come out? I assume the order of the merchants list.

**Brute force:** For each pair of a transaction and a rule, scan all earlier rows to find out whether the customer or the timestamp repeats. Let $T$, $R$ and $M$ be the numbers of transactions, rules and merchants. This takes $O(T^2 R + T + R + M)$ time. The test file uses it as the reference.

**Optimal approach:**

1. Parse the merchants into a dictionary from id to base score, and parse the rules into records.
2. Parse the transactions in input order. Keep a set of the `(merchant, customer)` pairs and a set of the `(merchant, customer, timestamp)` triples seen so far. Each record then carries two flags, so no later step scans the history.
3. For every transaction and every rule, ask `rule_matches`. When it says yes, add `rule_contribution` to the merchant's score.
4. Write one row per merchant in input order.

The key idea is the boundary between the scorer and the rule meaning. Parsing, matching, the points and the summing are four separate pieces, and only two small functions depend on the unconfirmed text. When the interviewer corrects the meaning, one function changes and the other tests stay valid. The source recommends the same shape for practice. It suggests a small function `apply_rule(transaction, rule, current_score)`, so that several rules can follow one another.

**Why it is optimal:** The scorer accepts any pair of functions. For an arbitrary `matches` function, an unchecked pair could match and change a score, so each of the $T \cdot R$ pairs must be checked. The direct loop does exactly that. A faster method needs a known structure in the rule, and Variant 1 uses such a structure.

**Complexity:** The time is $O(T \cdot R + T + R + M)$ expected, when ids have bounded length, numbers fit in 64 bits and the two rule functions take constant time. The parsed rows, the two sets and the scores take $O(T + R + M)$ space.

**Variants:**

1. *A large rule table.* The rules that match an amount are the ones with a smaller threshold. After sorting the rules by threshold, these rules form a prefix. Store the running sums of the three point columns. A binary search finds the prefix length for each transaction, and at most three additions finish it. The time is $O(T + R + M + (T + R) \log (R + 1))$ expected. The search must count thresholds strictly below the amount, so `bisect_left` is the right call. This works because the match depends on one number. A rule that also names a customer would need a different index.

2. *Another reading of the rules.* Pass a different function: `final_scores(..., matches=at_least)` or `final_scores(..., contribution=add_everything)`. The tests run both. In Variant 1, the same change to the tie means `bisect_right`.

**The practice version:**

- *Parts A, B and C.* Pair each transaction with its rule. Part A multiplies the score when the amount is greater than the minimum. Part B keeps a count and a sum of additions for each `(merchant, customer)` pair, and after the pass it adds the sum of every pair whose count is at least 3. The first two additions are then included without a second look. Part C keeps a count for each `(merchant, customer, hour)` group and applies the penalty from the third one on. Each rule is its own step function. With $n$ transactions and $m$ merchants, the time is $O(n + m \log m)$ expected, and the space is $O(n + m)$.

- *Shared factor table.* This is the same prefix idea as Variant 1 with products in place of sums. The time is $O(n + r + (n + r) \log (r + 1) + m \log m)$ expected for $r$ rules, as long as the prefix products fit in machine integers.

- *Arrival order.* One loop updates both counts and applies the three effects to the running score. The result differs from Part C for two reasons. A later factor now multiplies earlier additions, and the first two additions are never paid. The example gives `m1` a score of 73 here and 82 in Part C. The time is $O(n + m \log m)$ expected.

- *Live scores.* In Part C the final score has the form $\text{base} \times \text{product} + \text{extra}$. Factors change only the first term, while additions and penalties change only the second. Keep the two terms apart for each merchant, and a new factor never disturbs the old additions. Additions for a pair wait in a small sum until its third transaction releases them. `record` and `score` each take $O(1)$ expected time, and `report` takes $O(m \log m)$. Storing only one combined score would fail, because a late factor would also multiply the additions.

**Follow-ups:**

1. *Return the `k` riskiest merchants.* `riskiest_merchants` uses a heap of size $k$ with the key `(-score, id)`, which costs $O(m \log (k + 1))$ after parsing when $k \le m$. A full sort is also fine at this size. The negated score gives highest first, while the id still breaks ties in rising order.

2. *Decimal values.* Binary floats can move a score across a limit by a tiny error, and the result can depend on the order of the operations. I would parse the text into `Decimal` or `Fraction`, or store the value as whole basis points. Then I would ask for one rounding rule and apply it once at the end.

3. *Very large scores.* Sums grow slowly, but the factors of the practice version make a score grow exponentially. A 64-bit integer overflows, which is silent for Java `long` and is undefined behavior for signed integers in C++. Python integers do not overflow, but they get slower as they grow. CPython 3.11 and later also refuse by default to turn an integer of more than 4300 digits into text. In a real system I would ask for a cap.

4. *A file too large for one machine.* Split the transactions by merchant id, because no rule looks across merchants, and send the rule table to every worker. Order inside a merchant matters for the repeat flags, so each row should carry its input position. In the base problem one very large merchant can be split further by customer. Each worker then returns a sum of points, and these sums simply add up.

5. *A cancelled transaction.* Removing a row takes back its own points, and it can also clear the repeat flag of a later row. Keep the rows of each `(merchant, customer)` pair and recompute that pair alone. The rest of the merchant's score does not change, because the points are additive.

6. *A new kind of rule.* Add a field to the rule record and one condition to `rule_contribution`, with its own tests. If the rules stop sharing one row format, give each rule row a type name and keep a dictionary from type to a pair of functions.

**Pitfalls:**
- Pairing rule `i` with transaction `i` is wrong here. The lists have independent lengths, and every rule is checked against every transaction.
- Stopping at the first matching rule loses points, because all matching rules add up.
- Using `>=` for the threshold adds points on a tie.
- Recording only the matching rows as earlier rows misses repeats.
- Grouping by customer without the merchant mixes two merchants that share a customer.
- Adding a row to the sets before reading its flags makes every row a repeat of itself.
- Leaving out merchants without transactions drops rows from the output.
- Guessing the meaning of a value and spreading it through the loop makes a correction expensive.
- In the practice version, sorting the finished text rows is risky, because a comma takes part in the comparison. An id with a character below the comma, such as `a+`, would come out before `a`. Sort the ids and then write the rows.

**How to say it in the interview:**
1. "I will restate the input: transactions, a shared rule table and a base score per merchant. Every matching rule adds to the merchant's score."
2. "The meaning of the last three numbers is not clear to me from the text. Can we work through one transaction and one rule by hand?"
3. "I will put the meaning behind two functions. The first one tests a rule against a payment, and the second one returns the points. If I misread something, only those change."
4. "I parse the rows once into named fields, and I note whether the customer or the timestamp repeats while I read them."
5. "The direct loop is the number of transactions times the number of rules. That is fine for a small rule table. If the table is large, I sort it by threshold and use running sums with a binary search."
6. "I will test an amount equal to the threshold, two rules that match the same payment, the same customer at two merchants, and a merchant with no transactions."
