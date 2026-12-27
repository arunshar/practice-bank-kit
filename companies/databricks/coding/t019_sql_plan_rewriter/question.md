# t019: SQL query plan rewriter

**Kind:** coding | **Topic:** trees, tries and linked lists | **Difficulty:** hard | **Roles:** SWE, Infra Eng | **Level:** untagged | **Round:** not shown, 60 minutes | **Reported:** month not shown | **Mentions:** 1 (single report)

**Source:** a reported Databricks interview (month not shown). Only a one-sentence summary was available. It names a query plan built from nodes, optimizer rewrites with predicate pushdown as the one example, and a rewritten plan that still runs. The node types, signatures, examples, variants and follow-ups below are ours.

## Problem

A database turns a SQL query into a plan, which is a tree of operator nodes. Rows flow from the leaves up to the root. Write a rewriter that takes such a plan and returns a cheaper plan with the same result. Then run both plans on in-memory tables to show that they agree.

**Plan nodes for the base problem:**

| Node | Meaning |
|---|---|
| `Scan(table, columns, alias="")` | Read the listed columns. With alias `u`, column `id` is output as `u.id`. |
| `Filter(child, predicate)` | Keep the rows for which the predicate is True. |
| `Project(child, columns)` | Output one column per `(name, expression)` pair. |
| `Join(left, right, condition, kind="inner")` | Join two inputs on a condition. |

**Expressions:** `Col(name)`, `Lit(value)`, `Compare(op, left, right)`, `Arith(op, left, right)`, `And(parts)`, `Or(parts)`, `Not(part)` and `IsNull(part)`. `Lit(None)` is SQL NULL, and expressions follow SQL three-valued logic.

**Write these functions:**

- `execute(plan, tables)` returns the rows as a list of dictionaries. `tables` maps a table name to a list of row dictionaries.
- `push_down_filters(plan)` returns an equivalent plan in which each filter condition runs as close to the scans as is safe.
- `output_columns(plan)` returns the output column names in order. It raises `ValueError` for a bad plan.
- `join_input_rows(plan, tables)` returns the total number of rows that enter all joins in one run. It lets you show that a rewrite saved work.
- `explain(plan)` returns the plan as text, with one node per line, the root first and two spaces of indent per level. Each line starts with the class name of the node.

A rewrite never changes the plan it was given.

## Examples

The source page shows no examples. All of these are ours, and they use two tables.

| users: id | name | country |
|---|---|---|
| 1 | Ana | US |
| 2 | Bo | CA |
| 3 | Cy | US |

| orders: id | user_id | amount | note |
|---|---|---|---|
| 10 | 1 | 50 | gift |
| 11 | 1 | 20 | NULL |
| 12 | 2 | 90 | rush |
| 13 | 9 | 70 | NULL |

**Example 1:** `SELECT u.name, o.amount FROM users u JOIN orders o ON u.id = o.user_id WHERE u.country = 'US' AND o.amount > 30`

```text
before                                        after push_down_filters
Project name, amount                          Project name, amount
  Filter country = 'US' AND amount > 30         Join u.id = o.user_id
    Join u.id = o.user_id                         Filter country = 'US'
      Scan users                                    Scan users
      Scan orders                                 Filter amount > 30
                                                    Scan orders
```

Both plans return `[{"name": "Ana", "amount": 50}]`. The join reads 7 rows before the rewrite and 5 rows after it.

**Example 2:** A Project outputs `id` and `twice = o.amount * 2`, and a Filter above it asks for `twice >= 140`. After the rewrite the Filter sits below the Project and asks for `o.amount * 2 >= 140`. Both plans return `[{"id": 12, "twice": 180}, {"id": 13, "twice": 140}]`.

## Constraints

- The source gives no limits.
- A plan or an expression may be nested more than 1,000 levels deep.
- Column names are unique within the output of every node.
- Values are numbers, strings, booleans or NULL.

## Variants

The source page lists no variants. These are ours.

1. **Left join:** Add `kind="left"`. A left row with no match appears once, with NULL in every right column. Decide which conditions may move, both from a Filter above the join and from the ON condition. When a Filter above provably rejects every NULL-padded row, the join must become an inner join.
2. **Aggregate and Limit:** Add `Aggregate(child, group_by, aggregates)`, where each aggregate is `(name, function, column)` and the function is count, sum, min or max. Add `Limit(child, count)`. Decide which filters may pass each node.
3. **Constant simplification:** `simplify_expression(expr)` works out constant parts, such as `2 + 3 * 4` or `x AND TRUE`. `simplify_plan(plan)` does it for a whole plan and drops a filter that keeps every row.
4. **Column pruning:** `prune_columns(plan)` makes each Scan read only the columns that the plan needs. It also drops computed columns and aggregates that nobody reads. `optimize(plan)` applies all the rewrites.

**Example 3 (variant 1):** Left join users to orders on the user id, then filter by `u.country = 'US' AND o.id IS NULL`. The country condition moves to users, and the `IS NULL` condition stays above the join. The result has one row, for Cy.

**Example 4 (variant 2):** Group orders by `user_id`, compute `total = sum(amount)` and `n = count(*)`, then filter by `total > 80 AND user_id < 5`. The condition on `user_id` moves below the Aggregate, and the condition on `total` stays above it. The result is `[{"o.user_id": 2, "total": 90, "n": 1}]`.

**Example 5 (variant 4):** `optimize` on Example 1 also makes the orders Scan read only `user_id` and `amount`.

## Follow-ups

The source page lists no follow-ups. These are likely ones.

1. How do you know that a rewrite is correct, and how do you test it?
2. Which conditions may move through right, full, semi and anti joins?
3. When does pushing a filter down make a query slower or change its behavior?
4. How do you organize many rules so that they finish and do not undo each other?
5. The query has `u.id = o.user_id AND u.id = 5`. Can you also filter orders?
6. How would you choose the join order?
7. How does this look for files in a data lake, where the scan itself can skip data?
8. How would you push a filter through a UNION ALL or a window function?

## Assumptions

1. **Meaning of runnable:** The new plan runs through the same `execute` function on in-memory rows.
2. **Same result:** Two plans agree when they return the same rows with the same duplicates. SQL promises no order without ORDER BY. Our executor also keeps a fixed order: table order for a Scan, left order and then right order for a Join, and first appearance for groups. The tests compare exact lists, so your executor must keep this order.
3. **NULL:** A comparison or arithmetic with NULL gives NULL. A Filter or a join condition accepts a row only when the value is True. NULL values form one group in an Aggregate, `count` with a column skips NULL, and `sum`, `min` and `max` of no values give NULL.
4. **Expressions are safe to move:** They have no side effects, no randomness and no errors on well-typed data. For this reason there is no division.
5. **Condition values:** A condition that evaluates to something other than True, False or NULL raises `ValueError`.
6. **Shape of a rewritten condition:** One condition stands alone. Several conditions form one flat `And`, and nested `And` nodes are flattened. The condition that was lower in the plan comes first, and an ON condition comes before one from a Filter above. A join with no condition left gets `Lit(True)`.
7. **Constants in conditions:** `push_down_filters` works out constant parts and drops conditions that are True. When one condition works out to False or NULL, the whole set in that place becomes `Lit(False)`.
8. **Conditions on both sides:** On an inner join, a condition that needs both inputs becomes part of the ON condition.
9. **Large conditions:** Moving a condition below a Project may make it longer. It stays above the Project when it would grow past 1,000 expression nodes.
10. **Empty group_by:** Such an Aggregate returns exactly one row, even for empty input. With a non-empty `group_by`, empty input gives no rows.
11. **Limit:** The count is a non-negative integer, and 0 returns no rows. A boolean is rejected.
12. **Bad input:** Unknown columns, operators, join kinds, functions, tables and node types raise `ValueError`. Duplicate output names do too.
13. **Root columns:** No rewrite changes the output columns of the root or their order. A Scan may end up with no columns, and it still outputs one empty row per table row.
14. **No statistics:** The base problem has no table sizes, so it does not choose join orders.
