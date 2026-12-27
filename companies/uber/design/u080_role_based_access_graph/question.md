# u080: Role-based access control in a graph database

**Kind:** system-design | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** untagged | **Round:** onsite system design | **Reported month:** Oct 2026 (the post is tagged with a Jul to Sep 2026 interview) | **Mentions:** 1

**Source:** a reported Uber interview (Oct 2026). The candidate confirmed four points: a graph database, access tied to roles, migration from the existing database, and schema and scaling questions. The source page added the sharper sub-questions and the numbers for practice.

## Problem

A company wants to keep its authorization data in a graph database. The data says which resources each person can reach, and people reach resources only through roles. Design this data model and the paths that read and write it. The interviewer cares about the authorization model, so you do not need to design a whole business product around it.

Your design must answer five questions.

1. **Model:** Which parts of users, roles, resources and permissions become nodes, edges, properties and indexes?
2. **Check:** How does the system decide whether one user may take one action on one resource?
3. **Migration:** How do you move the data from the current database, prove that the result is correct, and go back if something fails?
4. **Scale:** How do storage and query traffic grow while latency stays under control?
5. **Change:** What happens when a permission changes or is revoked, and how do caches stay correct?

Deliver the core schema, the check path, the stages of the migration, and the main consistency trade-offs.

## Examples

The report gives no examples. The data below was written for practice.

```text
Tenant T1
  alice  HAS_ROLE  dispatcher
  alice  HAS_ROLE  viewer
  bob    HAS_ROLE  viewer
  dispatcher  GRANTS {write}  trip-board
  viewer      GRANTS {read}   trip-board
Tenant T2
  carol  HAS_ROLE  admin
  admin       GRANTS {read}   payroll
```

| Check | Result | Reason |
|---|---|---|
| T1, alice, write, trip-board | allow | The `dispatcher` role grants it. |
| T1, bob, write, trip-board | deny | The `viewer` role grants only `read`. |
| T1, alice, read, payroll | deny | `payroll` does not exist inside T1. |
| T1, dave, read, trip-board | deny | The user does not exist. |
| T1, alice, write, trip-board, after `dispatcher` is removed from alice | deny | No remaining role grants `write`. |

## Constraints

The source page supplied these values for practice, and the original report did not state them.

- There are 10 million users, 1 million resources and 100 thousand roles.
- The peak load is 50 thousand authorization checks per second.
- A user can hold many roles, and a role can grant access to many resources.
- A grant names an action, such as `read` or `write`.
- The base version has allow rules only. It has no deny rules and no role inheritance.
- Tenants must be isolated from each other.

## Variants

The bank holds one reported form. The trend guide lists the same question with the keywords graph database, RBAC and migration.

## Follow-ups

The report names these discussion topics:

- How would you migrate from the existing database?
- How would you design the schema?
- How would the design scale?

The source page expands them:

- How do you validate the migrated data, and how do you roll back?
- How do you apply a permission change or a revocation, and how do you keep the cache consistent?

These extra follow-ups are for practice, and they were not reported:

- How would you add role inheritance?
- How would you add deny rules?
- What changes if one tenant holds most of the users?
- How would you list every resource that a user can reach?
- Is a graph database the right choice here?

## Assumptions

- **Current database:** It is relational, with a user-role table and a role-permission table. The report does not name it.
- **Edges:** A user holds 5 roles on average, and a role has 200 grants on average. One grant is one role, one resource and one action.
- **Role limit:** A user can hold at most 200 roles, so one check has bounded work.
- **Writes:** Permission changes peak at 100 per second across all tenants.
- **Revocation:** Ordinary checks may be stale for at most 5 seconds. Sensitive checks see every revocation that finished before the check began.
- **Strict share:** 10% of checks are sensitive and use the strict path.
- **Default answer:** The system denies access when data is missing or when it cannot prove an answer.
- **Latency:** The targets inside one region are a p99 of 10 ms for ordinary checks and 25 ms for strict checks.
- **Authentication:** Another service proves who the caller is. This design starts with a verified user and tenant.
- **Region:** The base version runs in one region with three zones.
