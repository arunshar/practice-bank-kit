# Solution r003: Extensible corporate card expense rules engine

**Clarifying questions:**

- Does "over 75" include exactly 75? I assume that it does not.
- May one expense break several rules, and do you want every violation? I assume yes to both.
- Which field marks a meal, `expense_type` or `vendor_type`? I assume `expense_type == "meals"`.
- Do you want rules as data (field, operator, value) or as one function per rule? I settle this before I write code, because a late change means a rewrite.
- Should a rule separate "which rows it covers" from "what is wrong"? That is the SQL-style form.
- What should happen when an amount is missing or unreadable? I skip numeric checks and report the row.
- Are negative amounts refunds, and do they lower the trip total? I assume yes.

**Brute force:** Write one `if` block per rule inside a loop over the expenses. For each trip rule, scan the full list again for every trip. With $n$ expenses, $R$ expense rules, $G$ trip rules and $T$ trips, this takes $O(nR + nGT)$ time. Each new rule also needs a code change, so customers cannot add rules through an API.

**Optimal approach:** The key insight is that a rule is data, and only a few small node types need code.

1. A `Condition` compares one field with one value. `And`, `Or` and `Not` combine smaller predicates. All four share one method, `matches(expense)`, so the evaluator never asks what kind of node it holds.
2. A `Rule` adds an id and a description to a predicate. `evaluate_rules` loops over expenses and rules and records a `Violation` for each match.
3. A `GroupRule` holds the group field, an optional filter, the field to sum and the threshold. The filter is an ordinary predicate, so composite filters work for trips too.
4. The group evaluator passes over the expenses once. It keeps one running total per distinct (group field, sum field, filter) and per group. Two rules with the same three settings share one total.
5. Both lists go into one `EvaluationResult`, and `to_response()` turns it into plain JSON types.

A new comparison needs one enum value and one table entry. A new predicate kind is one new class. The test `test_new_predicate_needs_no_engine_change` adds such a class without touching the engine.

**Why it is optimal:** An evaluator must read every amount, because one unread row could hold the expense that breaks a rule. This gives a lower bound of $\Omega(n)$ for any fixed non-empty policy like the base one. The base policy has a fixed number of rules with a fixed number of parts, so the code runs in $O(n)$ expected time and meets that bound, except when refunds bring a group back to its limit many times. `evaluate_group_rules` uses the stream, and `add` copies all ids of a group each time its sum goes over the limit. One trip that keeps crossing can therefore cost $O(n^2)$. Updating the totals without building these reports would remove that cost. For many rules I do not claim a lower bound. The index in the scale follow-up lowers the work per expense when rules contain equality conditions, but its worst case still runs every rule.

**Complexity:** Let $p$ be the largest number of parts in one rule, let $K$ be the number of distinct group sums, and let $V$ be the size of the output. For `evaluate_group_rules`, $V$ also counts the ids in the crossing reports that `add` builds and the function then discards.

| Function | Time | Extra space |
|---|---|---|
| `evaluate_rules` | $O(nRp)$ | $O(n)$ for the id check, plus the output |
| `evaluate_group_rules` | $O(nKp + nG + GT + V)$ | $O(nK)$ for the contributing ids |
| `GroupRuleStream.add` | $O(Kp + G)$ plus the reported ids | keeps $O(nK)$ in total |
| `evaluate_forbidden_pairs` | $O(nF + PT + V)$ for $P$ pair rules over $F$ group fields | $O(nF)$ |
| `RuleSet.evaluate` | $O(F + C \log C + D)$ per expense | $O(D)$ per expense |

In the last row, $F$ is the number of indexed fields, $C$ is the number of candidate rules, and $D$ is the number of distinct parts and links in those rules. Hash table costs are expected values.

**Variants:**

1. **SQL-style rule:** `SQLLikeRule` stores `filter_conditions` and `violation_condition` separately. `applies_to` needs every filter, and `is_violated_by` needs `applies_to` and the violation condition. It accepts the same expenses as one flat AND, but it can also tell a customer how many rows the rule covered. An empty filter list covers every row.
2. **Hardcoded functions:** This version is quick to write and easy to read. It is a fair start when the interviewer asks for it. Its limit is that a customer cannot send a Python function through an API.

```python
CHECKS = {
    "restaurant-limit": lambda e, amount: e.get("vendor_type") == "restaurant" and amount > 75,
    "no-airfare": lambda e, amount: e.get("expense_type") == "airfare",
    "no-entertainment": lambda e, amount: e.get("expense_type") == "entertainment",
    "single-expense-limit": lambda e, amount: amount > 250,
}

def evaluate_hardcoded(expenses):
    return [(e["expense_id"], rule_id)
            for e in expenses
            for rule_id, broken in CHECKS.items()
            if broken(e, float(e["amount_usd"]))]
```

The short version uses `float` and stops on a bad amount. The full solution fixes both points.

**Follow-ups:**

1. **Composite rules:** The three source rules become small trees. The third one is `And((amount > 100, Not(vendor_name == Staples)))`. `all` and `any` stop at the first part that settles the answer. An empty `And` would match every expense, so validation rejects it.
2. **Rules through an API:** `rule_from_dict` turns JSON into the same objects, so the evaluator does not change. It allows only known keys, operators and node types, and it never runs customer text as code. It also caps depth and size, because a customer could otherwise send a tree that exhausts the stack. Error messages shorten the bad value for the same reason, since printing deeply nested data is recursive too. In a real service I would store each rule as versioned JSON with a tenant id and a status. I would also offer a dry run on past expenses before a rule goes live.
3. **Rules that reference each other:** There are two separate issues.
   - **Shared parts:** If X is A AND B and Y is A AND C, then A should run once per expense. `RuleSet` gives equal predicates one number when it loads the rules. During evaluation it stores each numbered result for the current expense, so A runs at most once.
   - **Circular definitions:** The source wording defines A as A AND B. That has no single meaning, because both "true" and "false" for A fit the equation whenever B is true. `resolve_definitions` builds the definitions in dependency order and rejects any that remain. I would ask whether the interviewer meant shared parts, since that reading is the useful one.
4. **Forbidden pair:** Group once by trip and store the expense ids under each type. A trip breaks the rule when both types are present. The report lists the ids on both sides, so the customer sees what to fix.
5. **Priorities and short-circuiting:** Sort the rules by priority once, and stop at the first broken rule for each expense. This suits an approve or decline decision at the card terminal. It does not suit an audit report, because it hides the other violations. I would keep the full evaluation as the default.
6. **Scale:** Five million expenses per day is about 58 per second on average, and peaks are higher. With 30,000 rules, a plain loop needs $1.5 \times 10^{11}$ rule checks per day. I would cut this in layers.
   - **Partition by company:** A company's expenses only need that company's rules. This step likely removes most of the work.
   - **Load rules once:** Workers parse and validate rules when a version changes, and then keep them in memory.
   - **Index the conditions:** `RuleSet` stores a rule under a `field == value` pair that any match must have. An AND rule can use any one of its parts. An OR rule needs such a pair in every branch. An expense then looks up only its own values. Rules without a pair, such as `amount > 250`, still run every time. A sorted list of limits with binary search would find the broken ones quickly.
   - **Stream the trip totals:** Send events to workers partitioned by company and trip, so one worker owns each total. `GroupRuleStream.add` updates only the totals that the expense touches. A real stream also needs saved state, an expiry rule for old trips and a way to handle edited expenses.
7. **Storage and notifications:** I would keep a `violations` table with the company id, rule id, rule version, subject type, subject id, actual value, threshold, status and creation time. A unique key on company, rule, rule version, subject type and subject id makes a retry harmless. The worker writes the violation and an outbox row in one transaction. A separate sender reads the outbox, groups messages into a digest and retries failures. Each notification carries the violation id, so the receiver can drop a repeat. Old results keep the rule version, so a later rule change does not rewrite history.

**Pitfalls:**

- Text comparison says that `"100"` is less than `"75"`. Convert amounts before you compare them.
- `Decimal("NaN")`, `Decimal("1_000")` and `Decimal("1e3")` all succeed in Python, and `Decimal` also accepts non-ASCII digits. `parse_amount` checks the text first.
- `float` sums drift. In floating point, 0.1 + 0.1 + 0.1 is greater than 0.3, which would flag a trip that sits exactly at its limit. The source converts to `float`, and that is fine for one comparison. I use `Decimal` for sums.
- `!=` and NOT `==` differ when the field is missing. The first does not match, and the second does. SQL behaves differently again, because NOT of an unknown value stays unknown there.
- A bad amount in an expense is a non-match, but a bad limit in a rule is an error. If a bad limit were ignored, the rule would never fire and nobody would notice.
- A trip total needs the full trip. If the batch holds only part of a trip, the result is only a partial answer.
- Rows without a trip id must not merge into one shared group.
- With an AI assistant, fix the rule interface and the group contract first. Then ask for one small function at a time, and run it at once. Reports say that import errors left some candidates with no running code.

**Check of the source example:** The reported numbers agree with each other. The airfare is 1996.00 and the meals are 210.08, and they add up to 2206.08. With a 153.00 meal, the other meals total 57.08. Our five rows use exactly these values.

**How to say it in the interview:**

1. "I will first confirm that 'over' is strict, that one expense can break several rules, and how you want rules represented."
2. "A rule is data. A condition is a field, an operator and a value. AND, OR and NOT combine conditions, and they all answer one question: does this expense match?"
3. "Trip rules are a second type, because they judge a sum. They hold a group field, an optional filter, a sum field and a limit. I return two lists, so a client can tell an expense problem from a trip problem."
4. "I will code the expense path, run the sample rows, and then add the trip path with one pass over the data."
5. "Next I test the edges: exactly 75, a missing field, an amount of ABC, a refund and an expense with no trip."
6. "For scale, I partition by company, index rules by their equality conditions, run shared parts once, and keep trip totals in a stream. Violations go to a table with a unique key, and an outbox sends the notifications."
