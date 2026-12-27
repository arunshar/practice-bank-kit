# a015: Lowest common manager in an org chart

**Metadata:** kind coding | topic trees, tries and linked lists | roles SWE, SDE intern and new grad | level L6 for the org-chart version, intern and new grad for the plain binary-tree version | round phone screen and onsite coding | reported Aug 2026 and Oct 2026 | mentions 3 | difficulty medium | frequency low

**Source:** a reported Amazon interview (Aug 2026 and Oct 2026). The full question page was available. It gave requirements and notes, but it showed no worked example and no size limits.

## Problem

A company has one person at the top. Everyone else has exactly one direct manager. You are given this hierarchy and the names of two employees.

Return the closest person in the hierarchy who has both employees in their organization. A person counts as part of their own organization. So if one of the two employees is above the other, at any distance, the answer is that higher employee.

The source does not fix the input format. The base version here uses a map called `manager_of`, which takes each employee to their direct manager and takes the top person to `None`.

Implement `lowest_common_manager(manager_of, first, second)`.

## Examples

The source shows no examples. All of these are mine. They use this hierarchy:

```text
Ana
|-- Ben
|   |-- Dev
|   |   |-- Gus
|   |   `-- Hal
|   `-- Eve
`-- Cy
    `-- Fay
```

```text
manager_of = {"Ana": None, "Ben": "Ana", "Cy": "Ana", "Dev": "Ben",
              "Eve": "Ben", "Fay": "Cy", "Gus": "Dev", "Hal": "Dev"}
```

| first | second | answer | reason |
|---|---|---|---|
| Gus | Hal | Dev | They share a direct manager. |
| Gus | Eve | Ben | They sit at different depths. |
| Gus | Fay | Ana | Only the top person covers both. |
| Ben | Gus | Ben | Ben is above Gus. |
| Ana | Fay | Ana | One of the two is the top person. |
| Eve | Eve | Eve | The same employee was given twice. |

## Constraints

- The source gives no numeric limits.
- My working target is up to 100,000 employees. The hierarchy may be one long chain, so it can be as deep as the number of employees.
- Names are unique in the hierarchy.

## Variants

1. **Reports list (source):** The hierarchy arrives as `reports`, a map from each manager to the list of their direct reports. The person at the top is not named separately. Implement `lowest_common_manager_in_reports(reports, first, second)`.
2. **Plain binary tree (source):** Intern and new-grad loops ask for the lowest common ancestor of two nodes in a binary tree, which is LeetCode 236. Implement `lowest_common_ancestor(root, first, second)`, where `first` and `second` are nodes of the tree.

## Follow-ups

1. **A whole list of employees (source, L6):** The query is now a list of many employees. The answer is the lowest person whose organization contains every one of them. The interviewer turned down an answer that combines the employees two at a time. The list may repeat a name, and it may include the top person. Implement `lowest_common_manager_of_group(manager_of, employees)` and `lowest_common_manager_of_group_in_reports(reports, employees)`.
2. **Strictly above (mine):** What changes if the answer may not be one of the queried employees?
3. **Many queries (mine):** What changes if the hierarchy is fixed and a million pair queries arrive?

## Assumptions

- **Own manager:** An employee counts as covering themselves, both for a pair and for a list. The source states this for a pair where one manages the other. I extend it to equal names and to the list version, and I would confirm that in the interview.
- **Same name twice:** Two equal names return that employee. A repeated name in the list counts once.
- **One employee in the list:** The answer is that employee.
- **Empty list:** No answer is defined, so the function raises `ValueError`.
- **Unknown name:** A queried name that is not in the hierarchy raises `ValueError`. `None` is never a valid name.
- **Top person in `manager_of`:** The top person is a key with the value `None`. A manager who is not a key raises `ValueError` when the search meets that manager.
- **People without reports:** In `reports`, they may map to an empty list or be missing as keys. A team may be any iterable of names except a bare string.
- **Bad hierarchies:** The `manager_of` functions raise `ValueError` when the search meets a cycle or finds no shared person. They do not check parts of the map that the query never touches. The `reports` functions read everything, so they reject any input that is not one tree.
- **Name types:** A name is any hashable value except `None`. An empty string and the number 0 are valid names. A list of people must not be a bare string, because Python would split it into letters.
- **Binary tree:** Nodes are compared by identity, so repeated values are allowed. A target that is missing from the tree raises `ValueError`. The input is a real tree with no shared children.
- **Validation in the round:** The L6 interviewer called input checks out of scope, such as two employees with one name. The checks here protect the practice code. In the interview, mention them in one sentence and move on.
