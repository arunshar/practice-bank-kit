# j029: Merchant fraud score (solution)

The source gives only a short summary, so this answer solves the rebuilt problem in `question.md`. The method carries over to other rule tables, but the exact numbers and edges may differ on the day.

**Clarifying questions:**
- Does rule `i` belong to transaction `i`, or does every rule check every transaction? We pair them by position, and Variant 1 handles the shared table.
- Do all factors apply before all additions, or does each transaction act in turn? The parts are cumulative here, so factors come first.
- Does an amount equal to the minimum trigger the factor? It does not.
- Does the repeat rule reach back to the first two transactions? It does in Part 2, but the penalty in Part 3 starts at the third.
- Is the output sorted, and do merchants with no transactions appear? The output is sorted by id, and it includes every merchant.

**Brute force:** For each merchant, scan all transactions. For each of its transactions, scan the history again to count the matching customer and the matching hour. With $n$ transactions and $m$ merchants this takes $O(mn + n^2)$ time. It is easy to check by hand, so the test file uses it as the reference.

**Optimal approach:** Each rule needs only a small running summary of the past, so nothing has to be scanned twice.

1. Parse the merchants into a dictionary from id to score.
2. Pair each transaction with its rule. For Part 1, multiply the merchant's score when the amount is greater than the minimum.
3. For Part 2, keep a count and a sum of additions for each `(merchant, customer)` pair. After the pass, add the sum of every pair whose count is at least 3. The first two additions are then included without a second look.
4. For Part 3, keep a count for each `(merchant, customer, hour)` group. When the count reaches 3 or more, add, subtract or ignore the penalty of the current rule.
5. Sort the merchant ids and write the rows.

Each rule lives in its own step function that takes the scores and the pairs. Part 2 therefore adds one function and leaves Part 1 alone.

**Why it is optimal:** Any correct algorithm must read all $n$ transactions, because one unread amount or factor can change a score. That gives $\Omega(n)$. The output must also be in sorted order. With no transactions the task is still to sort $m$ ids, so an algorithm that orders ids only by comparing them needs $\Omega(m \log m)$ comparisons in the worst case. The solution matches both terms.

**Complexity:** The time is $O(n + m \log m)$ expected, when ids have bounded length and numbers fit in 64 bits. The space is $O(n + m)$ for the parsed rows, the groups and the scores.

**Variants:**

1. *Shared rule table.* Checking every pair costs $O(nr)$ for $r$ rules, which is $10^{10}$ steps at the stated sizes. The rules that match an amount are the ones with a smaller minimum. After sorting the rules by minimum, these rules form a prefix. Store the product of the factors for every prefix. A binary search then finds the prefix length for each transaction, and one multiplication finishes it. The time is $O((n + r) \log r + m \log m)$. The search must count minimums strictly below the amount, so `bisect_left` is the right call.

2. *Arrival order.* One loop updates both counts and applies the three effects to the running score. The result differs from Part 3 for two reasons. A later factor now multiplies earlier additions, and the first two additions are never paid. The example gives `m1` a score of 73 here and 82 in Part 3. The time is $O(n + m \log m)$.

3. *Live scores.* In Part 3 the final score has the form $\text{base} \times \text{product} + \text{extra}$. Factors change only the first term, while additions and penalties change only the second. Keep the two terms apart for each merchant, and a new factor never disturbs the old additions. Additions for a pair wait in a small sum until its third transaction releases them. `record` and `score` each take $O(1)$ expected time, and `report` takes $O(m \log m)$. Storing only one combined score would fail, because a late factor would also multiply the additions.

**Follow-ups:**

1. *Return the `k` riskiest merchants.* `riskiest_merchants` uses a heap of size $k$ with the key `(-score, id)`, which costs $O(m \log k)$ after parsing. A full sort is also fine at this size. The negated score gives highest first, while the id still breaks ties in rising order.

2. *Decimal factors.* Binary floats can move a score across a threshold by a tiny error, and the result can depend on the order of the multiplications. I would parse the text into `Decimal` or `Fraction`, or store the factor as whole basis points. Then I would ask for one rounding rule and apply it once at the end.

3. *Very large scores.* Repeated factors make a score grow exponentially. A 64-bit integer overflows, which is silent for Java `long` and is undefined behavior for signed integers in C++. Python integers do not overflow, but they get slower as they grow. CPython 3.11 and later also refuse by default to turn an integer of more than 4300 digits into text. In a real system I would ask for a cap, or store the logarithm of the score if every factor is positive.

4. *A file too large for one machine.* Split the transactions by merchant id, because no rule looks across merchants. Each rule must travel with its transaction, so the join by position has to happen before the split. Order inside a merchant matters for the penalty, so each row should carry its input position. One very large merchant can be split further by customer. Each worker returns a product and an extra sum, and these combine by multiplying and adding.

5. *A cancelled transaction.* The removal can drop a pair from three transactions to two, which takes back all three additions. It can also change which transaction is the third in an hour, so penalties may shift. Dividing the product by the factor works only when the factor is not zero. The simple safe answer is to keep the transactions of each merchant and recompute that merchant alone. A faster version keeps each group's transactions and a separate count of zero factors.

6. *A fourth kind of rule.* The parts are already a list of step functions with the same arguments. A new rule is one more function in that list, with its own tests. The list also makes the order of the rules visible, and the order changes the answer.

**Pitfalls:**
- Using `>=` for the amount check multiplies on a tie.
- Paying the addition only from the third transaction misses the first two in Part 2.
- Applying additions inside the Part 1 loop lets a later factor multiply them.
- Counting only the transactions that passed the amount check gives counts that are too low.
- Grouping by customer without the merchant mixes two merchants that share a customer.
- Leaving out merchants with no transactions drops rows from the output.
- Sorting the finished text rows is risky, because a comma takes part in the comparison. An id with a character below the comma, such as `a+`, would come out before `a`. Sort the ids and then write the rows.
- The lists are paired by position, so sorting or filtering the transactions first breaks the link to their rules.
- In Variant 1, large factors in a long table make the prefix products huge. The constraints rule that out here, but ask about it.

**How to say it in the interview:**
1. "I will restate the input: one rule per transaction by position, a base score per merchant, and output sorted by id. Let me confirm the tie on the amount and the order of the rules."
2. "I will parse once into named fields, then write each rule as its own step, because more parts are likely."
3. "Part 1 is one pass with a dictionary of scores. I will run the sample and check that an amount equal to the minimum does nothing."
4. "Part 2 needs a count and a sum per merchant and customer. I pay the whole sum at the end if the count is at least three, so the first two are included."
5. "Part 3 needs a count per merchant, customer and hour. From the third one on, the hour decides whether I add, subtract or do nothing."
6. "The total is linear in the transactions plus the sort of the merchants. I will test hours 8, 9, 11, 12, 17, 18, 21 and 22, a merchant with no transactions, and exactly two against three repeats."
