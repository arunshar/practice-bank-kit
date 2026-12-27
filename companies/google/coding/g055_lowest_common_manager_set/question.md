# g055: Nearest common manager for a set of employees (LCA of many nodes)

**Metadata:** kind coding | topic trees, tries and linked lists | roles SWE (useful for Research Scientist / Engineer coding rounds) | level L4 | round phone screen | reported Sep 2026 (interview window Jul to Sep 2026) | mentions 1

**Source:** a reported Google interview (Sep 2026).

## Problem

A company stores its reporting structure as a binary tree. Every node is one employee, and the parent of a node is that employee's direct manager. Each employee therefore has at most two direct reports.

You receive a list of employees. Return their lowest common manager, which is the deepest employee who has every listed employee in their own subtree. An employee counts as part of their own subtree, so a listed employee can be the answer. Let $K$ be the number of employees and $H$ the height of the tree. The interviewer asked you to optimize the running time and to state time and space for one query.

### Input format (practice version)

The first line holds $K$. Employees are numbered $0$ to $K-1$. The next $K$ lines each hold two integers, `left[i] right[i]`, which are the direct reports of employee $i$, with `-1` for a missing report. The next line holds $M$, and the last line holds the $M$ target IDs. Print the ID of the lowest common manager.

### Constraints

- $1 \le K \le 2 \cdot 10^5$ and $1 \le M \le K$.
- The links form exactly one rooted binary tree. The root has no manager.
- Every target ID exists in the tree. If only one employee is listed, that employee is the answer.

## Examples

All examples use this tree.

```text
              0
            /   \
           1     2
          / \   / \
         3   4 5   6
            / \
           7   8
```

Input data: `left = [1, 3, 5, -1, 7, -1, -1, -1, -1]`, `right = [2, 4, 6, -1, 8, -1, -1, -1, -1]`.

| Targets | Answer | Reason |
|---|---|---|
| `[3, 7, 8]` | `1` | Employee 1 manages 3 directly and 7 and 8 through 4. |
| `[7, 8]` | `4` | Both report directly to 4. |
| `[7, 5]` | `0` | They sit on opposite sides of the root. |
| `[4, 7, 8]` | `4` | Employee 4 is listed and manages the other two. |
| `[7]` | `7` | A single target is its own answer. |
| `[7, 7, 8]` | `4` | Duplicates do not change the answer. |

The full stdin form of the first row is `9`, then the nine `left right` lines above, then `3`, then `3 7 8`. The expected output is `1`.

## Variants

1. **Pair version:** find the lowest common manager of exactly two employees.
2. **Many queries:** the tree is fixed and many target sets arrive, so preprocessing is allowed.
3. **Very large target sets:** $M$ is close to $K$, and the cost per query should depend on $M$, not on $K$.
4. **General org chart:** each employee can have any number of reports, and the input gives a `parent` array.
5. **K-th manager:** return the manager $k$ levels above an employee (a natural binary-lifting side query).

The report linked this question to two known problems, Lowest Common Ancestor of a Binary Tree (LC 236) and its set version (LC 1676).

## Follow-ups

- How would you preprocess the tree when the target set is very large or when queries arrive often?
- What are the time and space costs of one query, and of the preprocessing?
- The tree can be a chain of $2 \cdot 10^5$ employees. How do you avoid a stack overflow?

**Assumptions:**

- Targets may repeat, and repeats are ignored.
- A listed employee can be the answer when it manages every other listed employee.
- The root is the one employee who is nobody's report. It is not assumed to be employee 0.
- An empty target list is invalid input, and the code raises `ValueError`.
- All target IDs are valid. The single-query code raises `ValueError` if a target is missing from the tree.
- The tree is given once per query in the base problem, so building it costs $O(K)$ and sets the floor for one query.
- In the many-query variant the tree does not change between queries.
