# t019: SQL query plan rewriter, solution

The source gave only a short summary, so this page solves the standard form that `question.md` sets out.

**Clarifying questions:**

- Which node types exist, and can joins be outer joins? Outer joins change which moves are safe.
- Do expressions follow SQL NULL rules?
- Can expressions fail, have side effects or be random? If so, they cannot move freely.
- Should I return a new tree or edit the old one? I return a new tree of immutable nodes.
- Does "runnable" mean that I also write the executor? I assume yes, because it is also my test tool.
- Is row order part of the result?

**Brute force:** Apply one local swap at a time, such as "Filter above Join becomes Join above Filter". Rescan the whole tree after each swap and stop when nothing changes. With $n$ plan nodes and $c$ conditions, each condition can move down up to $n$ levels. That allows $O(cn)$ swaps, and each swap costs a scan of $O(n)$ nodes, so the walk takes $O(cn^2)$ node visits.

**Optimal approach:** Make one trip down the tree and carry the pending conditions along.

The key insight is that a predicate `A AND B` in a Filter equals two separate filters. Each part can therefore travel alone. At every node we ask one question for each condition: can this condition be decided from the node's input, with the same answer for the final result? If yes, it goes down. If no, it stops, and a Filter is placed right above that node.

| Node | What happens to a pending condition |
|---|---|
| Filter | The node disappears, and its own conditions join the pending list. |
| Project | Each output name is replaced by its defining expression, and the condition goes down. |
| Inner Join | ON and pending conditions mix. Left-only goes left, right-only goes right, and the rest becomes the ON condition. |
| Left Join | See variant 1. |
| Aggregate | It goes down if it uses only group keys and there is at least one key. |
| Limit | It stops. |
| Scan | It stops, and the Filter sits on the Scan. |

Example 1 looks like this in the output of `explain`:

```text
Project u.name AS name, o.amount AS amount
  Join inner ON (u.id = o.user_id)
    Filter (u.country = 'US')
      Scan users u [id, name, country]
    Filter (o.amount > 30)
      Scan orders o [id, user_id, amount, note]
```

The executor uses a hash table when the ON condition has an equality between the two sides. It still checks the full condition on each candidate, so NULL keys need no special case. Without an equality it compares all pairs.

**Short version for the whiteboard:** The recursive core fits on one screen. The file uses an explicit stack because Python's default recursion limit is 1,000. I ran this sketch with the helper functions of `solution.py` on random plans, and the rows did not change. It covers only the four base nodes. It stops at a left join, an Aggregate or a Limit, and it does not look below them. `solution.py` handles those nodes too.

```python
def push(node, pending):
    if isinstance(node, Filter):
        return push(node.child, split(node.predicate) + pending)
    if isinstance(node, Project):
        definitions = dict(node.columns)
        return Project(push(node.child, [substitute(c, definitions) for c in pending]), node.columns)
    if isinstance(node, Join) and node.kind == "inner":
        left, right, both = [], [], []
        for c in split(node.condition) + pending:
            (left if refs(c) <= columns(node.left) else
             right if refs(c) <= columns(node.right) else both).append(c)
        return Join(push(node.left, left), push(node.right, right), all_of(both))
    return Filter(node, all_of(pending)) if pending else node
```

**Why it is correct:** Take the inner join. A joined row survives when ON and WHERE are both True. A left-only condition has the same value for every joined row that a given left row produces. Dropping that left row early therefore removes exactly the joined rows that would have been dropped later. The same holds on the right. For a Project, the substituted condition has the same value on the input row as the old one had on the output row. For an Aggregate, all rows of a group share the group key, so a key condition keeps or drops whole groups. Each step keeps the result, so the whole rewrite does by induction on the tree.

**Why it is optimal:** Any rewriter must read every plan node, because an unread Filter could be one that has to move. That gives a lower bound of $\Omega(n)$, and the walk visits each node once. The claim covers the rewriting time. It does not say that the new plan is the fastest one, because that depends on data sizes and on the cost of each condition (see follow-up 3).

**Complexity:**

- Let $n$ be the number of plan nodes, $h$ the plan height, $c$ the number of conditions and $s$ the largest condition size.
- `push_down_filters` visits $n$ nodes. Each condition is examined at most once per level on one path, so the condition work is $O(c \cdot h \cdot s)$. Tracking column sets adds the total width of all node outputs. A chain of $s$ ANDs nested inside each other costs $O(s^2)$ to flatten, because each level copies the list below it. A parser that emits one flat AND avoids this.
- `prune_columns` visits each node once and also handles its column sets and expressions.
- `execute` on a join with an equality costs the input rows plus the candidate pairs. Without an equality it costs $O(|L| \cdot |R|)$ condition checks.
- The executor keeps each node's output in memory. A production engine would stream rows or batches.

**Variants:**

1. **Left join:** ON and WHERE are different here. A left row that fails ON still appears, padded with NULL. WHERE runs after the padding.

   | Condition | From WHERE above | From ON |
   |---|---|---|
   | Left columns only | Move to the left input | Keep in ON |
   | Right columns only | Keep above, unless the join becomes inner | Move to the right input |
   | Both sides | Keep above, unless the join becomes inner | Keep in ON |

   To test for the inner join case, replace every right column in the condition with NULL and simplify. If the result is False or NULL, no padded row can pass, so padding is useless and the join becomes inner. `o.amount > 30` passes this test. `o.id IS NULL` fails it. The test is cautious: it can miss a case, but it does not convert a join wrongly.
2. **Aggregate and Limit:** A condition on group keys goes down, and a condition on an aggregate value stays. A global aggregate (no keys) returns one row even for empty input. Pushing `FALSE` below it would turn zero rows into one row, so nothing passes it. Nothing passes a Limit either, because filtering first changes which rows are among the first $k$.
3. **Constant simplification:** Work bottom up. `x AND FALSE` is False even when `x` is NULL, and `x AND TRUE` is `x`. `x OR NULL` cannot be reduced to `x`, because it is NULL when `x` is False. At the top of a Filter, NULL acts as False, because both drop the row.
4. **Column pruning:** Go down with the set of needed columns. Each node adds the columns that its own expressions use. Run it after pushdown, because pushdown changes where columns are needed. In a columnar format this rewrite cuts the bytes read.

**Follow-ups:**

1. **Correctness and testing:** I argue each rule separately, as above. Then I generate random plans and small random tables with many NULLs, and I compare the optimized result with a naive interpreter. Small tables with few distinct values produce matches, NULLs and empty inputs often. I also check that a second pass changes nothing, and I compare several queries with a real engine. The tests here do all of this, with SQLite as the engine.
2. **Other joins:** A right join is a left join with the inputs swapped. In a full join either side can be padded, so a WHERE condition on one side cannot simply move. It can first turn the full join into a left or right join when it rejects the padded rows. For a semi join or an anti join, a WHERE condition can use only left columns, and it can move left. An ON condition on right columns only can move right in both.
3. **When pushdown hurts:** An expensive condition, such as a Python function or a regular expression, may run on far more rows below a selective join. An engine should compare cost and selectivity. Moving a condition below a Project can compute an expression twice. A condition that can fail may see rows that the join used to remove, so `10 / x > 1` could raise a new division error. Random functions must not move at all, because that changes how often they run.
4. **Organizing rules:** Put related rules into batches. Run each batch until the plan stops changing, with a cap on the number of rounds. Give each rule a direction, such as "filters only move down", so that a measure shrinks and two rules do not undo each other. Spark's Catalyst optimizer uses batches of rules with fixed-point execution. Here one top-down pass settles all filters, so no loop is needed.
5. **Inferred filters:** Yes for an inner join. From `u.id = o.user_id` and `u.id = 5` we can add `o.user_id = 5`. I would group equal columns with union-find and copy each constant condition to the whole group. For a left join, the new condition on `o.user_id` may go into the right input. An ON clause with `u.id = 5` must still not filter the left input. The equality must also use the same type and collation on both sides.
6. **Join order:** Use table sizes and selectivity estimates. Dynamic programming over subsets finds the cheapest order under the cost model for about ten tables, and greedy search handles more. Pushdown should run first, because the estimates need the filtered sizes. Outer joins limit which orders are allowed.
7. **Data lake scans:** Give the Scan the pushed condition. Conditions on partition columns skip whole directories or files. Conditions on other columns use min and max statistics to skip files and Parquet row groups. This skipping is approximate, so the engine keeps the Filter unless the source promises exact filtering. A runtime filter can also send the build side's join keys to the scan of the large side.
8. **UNION ALL and windows:** For UNION ALL, copy the condition into each branch and rename its columns. For a window function, only a condition on the PARTITION BY columns may pass, and it must pass for every window in the node. Any other condition would change the rows that the window sees.

**Pitfalls:**

- Moving a WHERE condition on the right side below a left join. `WHERE o.id IS NULL` then returns every user.
- Moving a left-only ON condition of a left join into the left input. That deletes rows that should have been padded.
- Treating NULL as False inside `NOT`. `NOT NULL` is NULL, so the row is still dropped.
- Splitting an `OR` as if it were an `AND`. An `OR` across two tables has to stay whole.
- Forgetting to rename columns when a condition passes a Project.
- Forgetting the columns that ON and WHERE use when pruning.
- Letting a condition double in size at every Project. Sixty projects of `x + x` would give $2^{60}$ terms, so the code has a size limit.
- Comparing constants in Python with `==`. `1 == True`, so the code tests booleans with `is`.
- Judging the rewrite by total rows output by all nodes. The pushed plan has more Filter nodes, so that total can rise. Rows entering joins is the better count here.

**How to say it in the interview:**

1. "I will define four nodes, Scan, Filter, Project and Join, and a small expression language. A rewrite is correct when both plans return the same rows."
2. "I write a simple executor first, because it makes the plan runnable and it checks every rewrite."
3. "I split each predicate at its ANDs and carry the pieces down in one pass. At each node I ask whether the input alone can decide the piece."
4. "For an inner join I sort the pieces by which side's columns they use. For a Project I replace names with their definitions."
5. "Left joins need care. ON conditions may shrink only the right side, and WHERE conditions may shrink only the left side. If WHERE rejects NULL-padded rows, I turn the join into an inner join."
6. "I test with random plans against a naive interpreter. Then I would add column pruning, and I would discuss cost, because pushdown is a good default and can still lose with an expensive predicate."
