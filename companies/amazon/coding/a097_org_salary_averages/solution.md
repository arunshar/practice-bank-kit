# a097: Solution

The source accepts a dictionary grouped by manager for Part 1. For Part 2 it points to a tree over the reporting lines, with a post-order recursion (children before parents) that returns `(sum, count)`. The proofs, the code and most of the answers below are my own work.

**Clarifying questions:**

- Does Part 2 cover only direct reports, or everyone below the manager? Ask this first, because the source says that the interviewer rewards it. I assume everyone below.
- Does the manager's own salary count in Part 2? I leave it out by default.
- How should I break a tie? I return the ID that sorts first.
- What do I return for a person with no reports? I return `None`, because an average of zero people is not defined.
- Can the data hold a cycle, a repeated employee, or a manager with no record? I raise an error for each case.
- Is there one query or many? The answer decides whether I compute every manager in one pass.

**Brute force:** For Part 1, scan the whole list once for each manager. That costs $O(n \cdot m)$ time for $m$ managers, which is $O(n^2)$ in the worst case. For Part 2, start at each employee and walk up the chain until you meet the given manager or the top. That costs $O(n \cdot h)$ time, where $h$ is the height of the chart, and it is also $O(n^2)$ on a long chain.

**Optimal approach:** An average needs only two numbers, a total and a head count.

- **Part 1:** Keep a hash map from manager to `(total, count)`. Each record adds one salary to the entry of its manager. Then scan the map for the best average. The code compares $\frac{a}{b}$ with $\frac{c}{d}$ through $a \cdot d$ and $c \cdot b$, so no rounding can hide or create a tie.
- **Part 2:** The reporting lines form a tree. Build a map from each manager to their direct reports, and then visit people from the top down. A person is below the target exactly when their manager is the target or is already known to be below the target. One pass in that order adds up the group. In an interview you can also start the walk at the target itself, which visits the same group. The code walks from the top because it checks the whole list for cycles anyway.

The same top-down visit also finds cycles. Every person on a cycle, or below one, has no path from the top. The visit then reaches fewer than $n$ people, and the code raises `ValueError`.

The key insight is that averages do not combine, but totals and counts do. Suppose one team has a single person at 100 and another has three people at 20. The average of the two averages is 60, and the true average is $\frac{160}{4} = 40$.

**Why it is optimal:** Both parts need $\Omega(n)$ time in the worst case.

- **Part 1:** Take a company with two people at the top, A and B, and let everyone else report to one of them. All of these reports earn the same positive salary, so the tie rule picks A. Suppose an algorithm skips one report. If that person reports to B, raise the salary and B must win. If that person reports to A, lower the salary and B must win. Give A and B at least two reports each, so that both still have a team in either case. The algorithm sees no difference, so it is wrong on one of the inputs. It must read every such report, and there are $n - 2$ of them.
- **Part 2:** The records arrive in no special order. A record that was not read could be a direct report of the target with a very high salary, and that would change the average.

**Complexity:** Here $n$ is the number of records. Hash map operations are counted as expected $O(1)$, and integer arithmetic is counted as $O(1)$.

| Function | Time | Extra space |
|---|---|---|
| `top_average_manager` | $O(n)$ | $O(n)$ |
| `average_org_salary` | $O(n)$ | $O(n)$ |
| `average_direct_salary` | $O(n)$ | $O(n)$ |
| `all_org_averages` | $O(n)$ | $O(n)$ |
| `top_org_average_manager` | $O(n)$ | $O(n)$ |
| `SalaryTracker` build | $O(n)$ | $O(n)$ |
| `SalaryTracker.set_salary` and `average` | $O(\log n)$ each | $O(1)$ |

Part 1 needs only $O(m)$ space for $m$ managers when the input is trusted. The code uses $O(n)$ because it validates the list first.

**Variants:**

1. **Direct reports only:** Keep each record whose manager is the target, then divide the total by the count. No walk down the tree is needed. A trusted input needs $O(1)$ extra space if you keep a running total, but the code validates the whole list first.
2. **Manager included:** Start the total at the manager's salary and the count at 1. The group is then never empty.
3. **Every manager at once:** Visit people in reverse top-down order. Each person is complete before their manager needs them, so each person adds `total + own salary` and `count + 1` to their manager once.
4. **Best whole organization:** Run Variant 3 and pick the best pair with the same exact comparison. The winner can differ from Part 1. In Example 1, ana wins on direct reports with 220, but her whole organization averages about 181.67. cy then wins with 205.
5. **Salaries that change:** List people in depth-first preorder. Everyone below one manager then sits in one contiguous block right after that manager. A Fenwick tree (an array that supports a point update and a prefix sum in $O(\log n)$) over that order gives the total of the block. The head count is fixed, so it is computed once.

**Follow-ups:**

1. **Direct or whole organization:** Direct reports need one filter and no hierarchy. The whole organization needs a walk down the tree, or a recursion that returns `(sum, count)`. The recursion below is the shape that the source suggests. Here `reports` maps a manager to their direct reports. One call on each person at the top visits everyone once. It needs a chart without cycles. Python stops at a depth of about 1000 by default, so `solution.py` uses a loop.

```python
def totals(person):
    total, count = 0, 0
    for child in reports.get(person, []):
        below_total, below_count = totals(child)
        total += below_total + salary_of[child]
        count += below_count + 1
    averages[person] = total / count if count else None
    return total, count
```

2. **Cycles and self-management:** A person who manages themselves is a cycle of length one. Nobody on a cycle can be reached from the top, so a top-down visit that reaches fewer than $n$ people shows that a cycle exists. A plain recursion that starts on a cycle would not end unless it remembers the people on the current path.
3. **People at the top:** Their manager is `None`, so they join no group. Several of them make several separate trees, and every function handles that.
4. **Many managers:** Do not repeat Part 2 for each one, because that costs $O(q \cdot n)$ for $q$ queries. Compute all totals once in $O(n)$ and answer each query in $O(1)$.
5. **Salary updates:** There are two simple options and one balanced one. You can store totals for every manager and add the change to each manager up the chain, which costs $O(h)$ per update and $O(1)$ per query. Org charts are usually shallow, so I would ship this version. The Fenwick tree in Variant 5 protects against a very deep chart with $O(\log n)$ for both.
6. **People who move:** With stored totals, take the moved person together with everyone below them. Subtract that total and head count from each old manager up the chain, and add both to each new one. That costs $O(h)$. First check that the new manager is not the moved person or anyone below them, because that move would create a cycle. The fixed preorder of Variant 5 does not support moves, so it would need a rebuild or a dynamic tree structure.
7. **Other bad data:** Decide with the interviewer whether to stop or to report and skip. The code stops with `ValueError`, because a silent skip gives a believable wrong average. In a pipeline I would write the bad rows to a separate table and alert on their number.
8. **Data on many machines:** Part 1 is a group-by. Each worker sends partial `(total, count)` pairs by manager, and the reducers add them. Part 2 needs the hierarchy. Workers can join the current level of people with the records to find the next level, which takes one round per level. The hierarchy alone may fit on one machine, and then you can send it to each worker and sum salaries locally.
9. **SQL:** Part 1 is a `GROUP BY`. Part 2 over the whole organization is a recursive query, and the direct version is one `WHERE`. `test_solution.py` runs all three on SQLite with Example 1.

```sql
-- Part 1
SELECT manager
FROM staff
WHERE manager IS NOT NULL
GROUP BY manager
ORDER BY AVG(salary) DESC, manager
LIMIT 1;

-- Part 2, for the manager 'ana'
WITH RECURSIVE below(employee, salary) AS (
    SELECT employee, salary FROM staff WHERE manager = 'ana'
    UNION
    SELECT s.employee, s.salary
    FROM staff AS s JOIN below AS b ON s.manager = b.employee
)
SELECT AVG(salary) FROM below;

-- Part 2, direct reports only
SELECT AVG(salary) FROM staff WHERE manager = 'ana';
```

The same text is valid in PostgreSQL, but I did not run it there. SQLite averages in floating point, so it can report a false tie for very large salaries. In contrast, PostgreSQL returns `numeric` for integer columns. The order of tied IDs in PostgreSQL also depends on the collation, so add `COLLATE "C"` to match Python for plain string order. `UNION` drops repeated rows, so the query ends even when the data holds a cycle. A cycle through ana would still put her in her own group.

**Pitfalls:**

- Do not average the averages of the teams. Add totals and counts, and divide once at the end.
- Do not compare rounded floats. The averages $2^{53}$ and $2^{53} + 1$ are equal after conversion to a float.
- Do not start the best average at 0 with a strict comparison. A company where every report earns 0 would then return no manager.
- Do not treat a zero total as an empty group. Test the count instead.
- Do not assume that a manager is listed before their reports. Link people after you have read every record.
- Do not use plain recursion for the visit. Python stops at a depth of about 1000 by default, and a long chain is deeper than that.
- Do not forget the person at the top, who has no manager and must not form a group under `None`.

**How to say it in the interview:**

1. "I will first confirm the group in Part 2. Do you mean direct reports, or everyone below the manager? I will assume everyone below, without the manager's own salary."
2. "For Part 1, I keep a salary total and a count for each manager in a hash map. One pass fills it, and one scan finds the best average."
3. "I compare averages by cross-multiplying, so ties are exact, and I break a tie by ID."
4. "For Part 2, I build a map from manager to reports and walk down from the target with a stack. I add salaries and counts, and I divide once at the end."
5. "Both parts take linear time, which is the best possible in the worst case, because any record I skip could change the answer."
6. "If you ask about many managers, I compute all totals bottom-up in one pass. I will now trace a small chart by hand, including a person with no reports."
