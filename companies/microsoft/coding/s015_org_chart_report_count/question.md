# s015: Org chart report count with edge updates and moves

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding, 45 minutes | **Difficulty:** medium | **Reported month:** May 2026 | **Frequency:** low | **Mentions:** 2

**Source:** a reported Microsoft interview (May 2026). The two mentions are one question write-up and its listing entry. The source gives the three method signatures, the workload and the follow-ups. It gives no examples and no limits.

## Problem

A company stores its reporting lines as pairs `(manager_id, employee_id)`. Together the pairs form a tree, because each person has at most one manager.

Write a class `OrgChart(edges)` with three operations.

- **`count_reports(person_id) -> int`:** Return how many people report to this person, directly or through other managers.
- **`add_edge(manager_id, employee_id) -> None`:** Record a new reporting line.
- **`move(employee_id, new_manager_id) -> None`:** Give an employee a different manager. Everyone below the employee moves too.

Reads are much more frequent than writes. The interviewer says that `count_reports` must be fast and that `move` may be expensive.

## Examples

The source shows no examples. All of these are mine. They start from the pairs `(1,2) (1,3) (2,4) (2,5) (5,6)`, unless the example says otherwise.

```text
1
├── 2
│   ├── 4
│   └── 5
│       └── 6
└── 3
```

| # | Calls | Counts afterward |
|---|---|---|
| 1 | none | 1 has 5, 2 has 3, 5 has 1, and 3, 4 and 6 have 0 |
| 2 | `add_edge(3, 7)` | 1 has 6, 2 has 3, 3 has 1, 7 has 0 |
| 3 | `move(5, 3)` | 1 has 5, 2 has 1, 3 has 2, 5 has 1 |
| 4 | `move(2, 6)` | `ValueError`, because 6 is below 2, and no count changes |
| 5 | start from `(1,2) (8,9)`, then `add_edge(2, 8)` | 1 has 3, 2 has 2, 8 has 1, 9 has 0 |

## Constraints

- The source states no size limits. Its follow-up mentions 10 million people.
- An org chart may be one long chain, so the code must not depend on a small depth.
- The input should be a tree, but the interviewer may pass a malformed one with a cycle. The code must report an error and must not loop forever.

## Variants

1. **List version:** Some loops ask for all the people below a person, not only the number. Write `list_reports(person_id)` on `OrgChart`. The class also has a small helper, `top_people()`, which returns the ids of everyone without a manager.
2. **REST version:** Some loops give the list version as a follow-up to an in-memory create, read, update and delete store behind a REST API. The tests use a FastAPI-style client. They call `client.post('/user/', json=...)` and check `response.json()`. The source does not give the data model, so the routes below are mine. Write `UserClient`. Each call returns a `Response` with a `status_code` attribute and a `json()` method:

| Call | Success | Meaning |
|---|---|---|
| `post("/user/", json={"id": 2, "name": "Bo", "manager_id": 1})` | 201, the user | create a user, and `manager_id` may be missing or `None` |
| `get("/user/2")` | 200, the user | read one user |
| `put("/user/2", json={"name": "Bo", "manager_id": 3})` | 200, the user | replace the name and the manager |
| `delete("/user/2")` | 200, the deleted user | delete a user who has no reports |
| `get("/user/2/reports")` | 200, a list of users | everyone below the user |

**Example 6 (mine):** Create users 1, 2, 3 and 4 with managers `None`, 1, 1 and 2. Then `get("/user/1/reports").json()` lists the users 2, 3 and 4 in that order.

## Follow-ups

1. How do you update the stored answers when one reporting line changes?
2. What if the org has 10 million people and changes constantly? Write `BusyOrgChart`, which has the same three operations as `OrgChart`.
3. (Implied by the source's advice.) Which operation is more frequent, and how does the answer change your design?

## Assumptions

- **The count leaves out the person:** The source's comment calls the value the total subtree size and also says "direct + indirect reports". Its formula counts the person too. This bank returns only the reports, so a person with no reports has count 0.
- **Ids:** An id is a non-negative `int`, and 0 is allowed. Anything else raises `ValueError`, including `True` and strings.
- **Unknown person:** `count_reports`, `list_reports` and `move` raise `ValueError`. The source does not state this case.
- **Bad edges:** A cycle, a self edge, a second manager for one person and a repeated edge all raise `ValueError`. The source asks for an error on a cycle and does not name its type.
- **More than one top person:** The edges may describe several separate trees, because `add_edge` can build the org in any order. An empty chart is valid.
- **`add_edge`:** It creates unknown people. An employee who already leads a separate tree brings that tree along. An employee who already has a manager is an error, and `move` is the right call.
- **`move`:** Both people must exist and the employee must have a manager. A move to the current manager changes nothing. A move to oneself or to someone below is an error. A move into another tree is allowed.
- **Failed calls:** A call that raises changes nothing and creates nobody.
- **Order of `list_reports`:** The nearest level comes first. The reports of one manager appear in the order in which they joined that manager. A moved employee joins at the end.
- **REST errors:** Status 404 means an unknown user or route. Status 422 means a malformed body. Status 409 means a taken id, an unknown manager, a cycle, or a delete of someone who still has reports. Extra keys in a body are ignored.
