# r003: Extensible corporate card expense rules engine

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE and MLE | **Level:** not stated (tagged hard) | **Round:** phone screen and onsite coding, 60 minutes, AI allowed | **Reported:** a reported Rippling interview (Oct 2026) | **Mentions:** 8

## Problem

A company gives its employees corporate cards. You must build the engine that checks card expenses against company policy.

Each expense is a dictionary whose keys and values are all strings. The usual fields are `expense_id`, `trip_id`, `amount_usd`, `expense_type`, `vendor_type` and `vendor_name`. The amount arrives as text such as `"49.99"`.

**Task:** Implement `evaluate_rules(rules, expenses)`. You choose the rule representation and the return type, and you must defend both. The result must show which expense or which trip broke which rule.

The first policy has four rules about a single expense:

1. A restaurant expense (`vendor_type` is `restaurant`) may not be over 75 dollars.
2. Airfare is not allowed.
3. Entertainment is not allowed.
4. No single expense may be over 250 dollars.

It also has two rules about a whole trip:

5. The expenses of one trip may not total more than 2000 dollars.
6. The meals of one trip may not total more than 200 dollars.

New kinds of rule will come later, and customers will one day add rules through an API. Your design must allow both.

**Entry points:** The source shows two functions, and this bank keeps their shape.

- `evaluate_rules(rules, expenses)` returns a list of `Violation` records. Each one holds the expense id, the rule id and the rule description. This bank adds the trip id.
- `evaluate_group_rules(group_rules, expenses)` returns a list of `GroupViolation` records. A group rule names the field to group by, an optional filter, the field to sum and a threshold. A record holds the actual sum, the threshold and the ids of the expenses that went into the sum.

This bank adds two wrappers. `evaluate_all(rules, group_rules, expenses)` returns one `EvaluationResult` with both lists, and its `to_response()` gives plain JSON types. `evaluate_base_policy(expenses)` runs the six rules above.

**Names the tests use for the base policy:** The rule ids are `restaurant-limit`, `no-airfare`, `no-entertainment`, `single-expense-limit`, `trip-total-limit` and `trip-meals-limit`, in the order above. The description of rule 4 is `exceeds $250`, and the description of rule 6 is `exceeds $200 in meals`.

## Examples

**Expense row (from the source):**

```json
{"expense_id": "001", "trip_id": "001", "amount_usd": "49.99",
 "expense_type": "client_hosting", "vendor_type": "restaurant", "vendor_name": "Outback Roadhouse"}
```

**Violation payload (from the source):**

```json
{"rule_id": "single-expense-limit", "expense_id": "004", "trip_id": "002", "message": "Expense 004 exceeds $250"}
```

**Reported flags (from the source):** The source describes these results in words, and it does not show the full input.

- A restaurant meal of 153 dollars breaks the restaurant limit.
- An airfare row of 1996 dollars gets two violations, one for airfare and one for the 250 limit.
- An entertainment row of 59.50 dollars is flagged.
- A trip that totals 2206.08 dollars breaks the trip limit, and its meals total 210.08 dollars, which breaks the meal limit.
- An expense can be fine alone and still belong to a flagged trip.

**Full input (ours):** Row 001 is the source row. We wrote the other four rows so that they give every flag above.

| expense_id | trip_id | amount_usd | expense_type | vendor_type |
|---|---|---|---|---|
| 001 | 001 | 49.99 | client_hosting | restaurant |
| 002 | 001 | 59.50 | entertainment | theater |
| 003 | 002 | 153.00 | meals | restaurant |
| 004 | 002 | 1996.00 | airfare | airline |
| 005 | 002 | 57.08 | meals | restaurant |

The expense violations are (002, `no-entertainment`), (003, `restaurant-limit`), (004, `no-airfare`) and (004, `single-expense-limit`). Trip 002 breaks `trip-total-limit` with 2206.08 from expenses 003, 004 and 005. It also breaks `trip-meals-limit` with 210.08 from expenses 003 and 005. Expense 005 has no violation of its own.

**Group payload (ours):** The message holds the name of the group field, the group key and the rule description. In the field name, a final `_id` is dropped, each underscore becomes a space, and only the first letter is upper case. A rule on `vendor_name` therefore gives a message such as `Vendor name Cafe exceeds $5`.

```json
{"rule_id": "trip-meals-limit", "group_by": "trip_id", "group_key": "002",
 "message": "Trip 002 exceeds $200 in meals", "actual_value": "210.08", "threshold": "200",
 "expense_ids": ["003", "005"]}
```

## Constraints

- The source gives no size limits for the base problem. The scale follow-up speaks of a daily load in the millions of expenses, with a rule count in the tens of thousands.
- Every expense value is a string. A field can be missing, and an amount can be text such as `"ABC"`.
- An amount must be compared as a number and never as text.
- A group with no matching rows sums to 0 and is never flagged.

## Variants

1. **SQL-style rule (from the source):** Some interviewers split a rule in two. `filter_conditions` works like a WHERE clause and says which rows the rule covers, and all of them must match. A separate `violation_condition` says what makes a covered row wrong. `applies_to(expense)` checks the filters, and `is_violated_by(expense)` needs both. Build `SQLLikeRule(rule_id, description, filter_conditions, violation_condition)` so that `evaluate_rules` accepts it next to a normal rule.
2. **Hardcoded functions (from the source):** One interviewer first accepted a general design with fields and operators, and then asked for one plain function per rule. Be ready to show both.

## Follow-ups

The source shows most of these as headings only, because their answers were not available. The function names are ours.

1. **Composite rules:** Support AND, OR and NOT, with nesting. The source gives three rules: (restaurant AND meals AND amount > 50), then (entertainment AND amount > 100) OR client_hosting, and then (amount > 100) AND NOT vendor_name == Staples. The classes here are `Condition(field, operator, value)`, `And(parts)`, `Or(parts)` and `Not(part)`.
2. **Rules through an API:** Build a rule from JSON data with `rule_from_dict(data)`. Bad data must be rejected.
3. **Rules that reference each other:** The source asks how to optimize compound rules when A is defined as A AND B while B is defined as A AND C. Read literally, A refers to itself. Handle the shared part, and decide what a circular definition means. Here `resolve_definitions(definitions)` builds named predicates, and `RuleSet(rules).evaluate(expenses)` must run each distinct predicate at most once per expense.
4. **Forbidden pair:** Two given expense types may not appear in the same trip. Here this is `evaluate_forbidden_pairs(pair_rules, expenses)`.
5. **Priorities and short-circuiting:** Rules have priorities, and evaluation may stop early. Here `evaluate_first_violations(rules, expenses)` reports at most one violation per expense.
6. **Scale:** The load grows to millions of expenses a day, checked against tens of thousands of rules. `RuleSet` must not run the other parts of an AND rule when its `field == value` part cannot match the expense. `GroupRuleStream(group_rules)` accepts one expense at a time through `add` and reports each group when it goes over a limit.
7. **Storage and notifications:** Explain how you store evaluation results and tell customers about violations.

**JSON format for follow-ups 2 and 3 (ours):**

```json
{"scope": "expense", "rule_id": "r3", "description": "is a large non-Staples expense", "priority": 2,
 "when": {"all": [{"field": "amount_usd", "op": ">", "value": "100"},
                  {"not": {"field": "vendor_name", "op": "==", "value": "Staples"}}]}}
```

```json
{"scope": "group", "rule_id": "g", "description": "exceeds $200 in meals", "threshold": 200,
 "group_by": "trip_id", "aggregate_field": "amount_usd",
 "filter": {"field": "expense_type", "op": "==", "value": "meals"}}
```

`"any"` is the OR form. `priority`, `group_by`, `aggregate_field` and `filter` are optional. A definition may also use `{"ref": "NAME"}`, and only `resolve_definitions` accepts that form.

## Assumptions

Each line settles a point that the source leaves open.

1. **Limits:** "Over" means strictly greater. An amount of exactly 75, 250, 200 or 2000 passes.
2. **Meals, airfare and entertainment:** These are values of `expense_type`, namely `meals`, `airfare` and `entertainment`. The source does not show the value that marks a meal.
3. **Several rules on one expense:** Every broken rule gives its own violation. The 1996 airfare row in the source has two.
4. **Result order:** Expense violations follow expense position and then rule position. Group violations follow rule position and then the first counted row of the group. Pair violations follow rule position and then the first row of the group.
5. **Readable amounts:** An amount is an optional sign, 1 to 15 ASCII digits, and an optional point with 1 to 6 digits. Text such as `"1,000"`, `"$5"`, `"1e3"`, `".5"`, `" 5"` and `"NaN"` is not a number.
6. **Exact money:** Sums are exact decimal values. Three amounts of `"0.1"` do not go over a limit of 0.3.
7. **Missing or unreadable values:** A condition on a missing field does not match, and this includes `!=`. A numeric condition on an unreadable amount does not match. A sum leaves that row out. `EvaluationResult.unreadable_expense_ids` lists such expenses so that they do not pass unseen.
8. **NOT on a missing field:** NOT flips the answer. If `vendor_name` is missing, then `vendor_name == Staples` is false and its NOT is true.
9. **Text comparison:** `==` and `!=` compare exact text, so case matters and `"1"` differs from `"001"`.
10. **Negative and zero amounts:** Both are valid. A negative amount is a refund, and it lowers the sum of its trip. A threshold must be at least 0.
11. **Missing trip:** An expense with a missing or empty `trip_id` belongs to no trip. Expense rules still check it, and its violation shows `None` when the field is missing.
12. **Ids:** A missing, empty or repeated `expense_id` in one batch raises `ValueError`. So does an empty or repeated `rule_id`. In `evaluate_all`, an expense rule and a group rule may not share an id either. The stream ignores a repeated `expense_id`, because a queue can deliver one event twice.
13. **Bad rules:** A malformed rule raises `ValueError`, even when the expense list is empty. Examples are an empty AND, an unknown operator, a limit of `"ABC"` and an unknown key in the JSON.
14. **Rule size:** One rule may nest 50 levels (`MAX_DEPTH`) and hold 1000 parts (`MAX_NODES`). A larger one raises `ValueError`.
15. **Priority:** The lowest number is the most urgent, and ties keep the order of the rule list.
16. **Stream:** `add` reports a rule and group each time the sum goes from at or under the limit to over it. A refund can bring the sum back down, and a later crossing is reported again.
17. **Circular definitions:** These are configuration errors, so `resolve_definitions` raises `ValueError`.
18. **Forbidden pair:** The two types must differ. Unreadable amounts do not matter for this rule.
