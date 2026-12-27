# j027: Role resolver over an account hierarchy (RBAC)

**Kind:** coding. **Topic:** trees, tries and linked lists. **Roles:** SWE. **Level:** untagged. **Round:** untagged. **Reported month:** untagged. **Mentions:** 2. **Difficulty:** untagged. **Tags:** access control, tree, hash map, tree traversal, and two hidden tags.

**Source:** a reported Stripe interview (month not shown). Only a short listing summary was available, and its last sentence is cut off. Two titles on the same listing appear to describe the same question, and both mention inheritance of roles. The summary gives four facts: users have roles on accounts, accounts form a hierarchy, a role on a parent reaches all of its descendants, and the API grows over several phases that start with direct lookup. The signatures, Phases 3 and 4, all examples, the limits, the variants and the follow-ups are ours.

## Problem

A payments platform lets a business arrange its accounts in a tree. A company account can have regional accounts below it, and a regional account can have store accounts below it. Users receive roles on accounts, such as `admin` or `analyst`. This model is called Role-Based Access Control (RBAC).

A role that a user holds on an account also counts on every account below it, at any depth. It never counts on an account above it or beside it.

Write a class `RoleResolver(accounts, assignments)`.

- `accounts` is a list of `(account_id, parent_id)` pairs. The parent is `None` for a top account. There can be several top accounts, and a child may be listed before its parent.
- `assignments` is a list of `(user_id, account_id, role)` triples.

Build the API in phases, and run each phase before you start the next.

**Phase 1: direct lookup:** `direct_roles(user_id, account_id)` returns the roles that were assigned to the user on exactly this account.

**Phase 2: inherited roles:** `effective_roles(user_id, account_id)` returns the roles that the user holds on this account, both direct and inherited.

**Phase 3: users of an account:** `users_with_access(account_id, required_roles=())` returns the users who hold at least one role on the account, direct or inherited. When `required_roles` is given, a user must hold every role in it.

**Phase 4: accounts of a user:** `accounts_with_role(user_id, role)` returns every account where the user holds the role, direct or inherited.

Every method returns a sorted list of distinct strings.

## Examples

The source shows no examples. All of these are ours.

```text
acme
  acme-eu
    acme-fr
    acme-de
  acme-us
zeta
```

```python
accounts = [("acme", None), ("acme-eu", "acme"), ("acme-fr", "acme-eu"),
            ("acme-de", "acme-eu"), ("acme-us", "acme"), ("zeta", None)]
assignments = [("ann", "acme", "admin"), ("ann", "acme-fr", "analyst"),
               ("bob", "acme-eu", "analyst"), ("bob", "acme-fr", "support"),
               ("cat", "acme-us", "analyst"), ("dan", "zeta", "admin")]
```

| Call | Result | Reason |
|---|---|---|
| `direct_roles("ann", "acme-fr")` | `["analyst"]` | The `admin` role sits on another account. |
| `direct_roles("ann", "acme-de")` | `[]` | Nothing was assigned there. |
| `effective_roles("ann", "acme-fr")` | `["admin", "analyst"]` | `admin` comes from `acme`. |
| `effective_roles("bob", "acme-fr")` | `["analyst", "support"]` | `analyst` comes from `acme-eu`. |
| `effective_roles("bob", "acme")` | `[]` | Roles do not move up. |
| `effective_roles("dan", "acme")` | `[]` | `zeta` is a separate tree. |
| `users_with_access("acme-fr")` | `["ann", "bob"]` | `cat` has a role only on `acme-us`. |
| `users_with_access("acme-fr", ["admin", "analyst"])` | `["ann"]` | `bob` is not an admin there. |
| `accounts_with_role("bob", "analyst")` | `["acme-de", "acme-eu", "acme-fr"]` | This is `acme-eu` and all accounts below it. |
| `accounts_with_role("ann", "analyst")` | `["acme-fr"]` | The role was given on a bottom account. |

## Constraints

The source states no limits. We plan for these:

- There can be up to about $10^5$ accounts and $10^5$ assignments.
- The hierarchy can be a single chain, so its depth can be as large as the number of accounts.
- Role checks happen far more often than changes to the hierarchy.
- The inputs must not be changed.

## Variants

The visible part of the source names no variants. These are ours, and each one is a likely later phase.

1. **Permissions:** `PermissionResolver(accounts, assignments, role_permissions)` also takes a dictionary from a role to its permissions. It adds `permissions(user_id, account_id)`, a sorted list, and `can(user_id, account_id, permission)`, a boolean. With `{"admin": ["refund", "view"], "analyst": ["view"]}`, `can("ann", "acme-de", "refund")` is `True` and `can("bob", "acme-de", "refund")` is `False`.
2. **Blocked roles:** `BlockingRoleResolver(accounts, assignments, blocks)` also takes `(user_id, account_id, role)` triples that stop an inherited role. A block applies to its account and to everything below it, until a lower account assigns the role again. Phases 2, 3 and 4 must respect the blocks. With the block `("ann", "acme-eu", "admin")`, `accounts_with_role("ann", "admin")` is `["acme", "acme-us"]`.
3. **Live changes:** `LiveRoleResolver(accounts, assignments)` adds three methods, and every query reflects the change at once.
   - `assign(user_id, account_id, role)` returns `True` when the assignment is new.
   - `revoke(user_id, account_id, role)` returns `True` when that direct assignment existed.
   - `move_account(account_id, new_parent_id)` moves an account and everything below it. The new parent may be `None`. A move that would create a cycle raises `ValueError`.

## Follow-ups

These are ours.

1. Role checks run on every API request. How would you make `effective_roles` faster, and what does it cost?
2. How would you store this in a SQL database and answer Phase 2 with one query?
3. An account can now have two parents. What changes?
4. Support asks why a user has a role on an account. How would you answer?
5. A role must expire at a given time. What do you change?
6. How would you keep a cache safe when a role is revoked?
7. How would you test this in the interview?

## Assumptions

1. **Additive roles:** In the base problem a child account cannot remove an inherited role. The source does not say. Variant 2 covers the other reading.
2. **No role ranking:** An `admin` does not hold the `analyst` role unless it was assigned. Roles are plain names.
3. **Input shape:** The source does not show the input. We chose pairs and triples of strings.
4. **Several trees:** More than one top account is allowed, and an empty account list is allowed.
5. **Bad hierarchy:** A repeated account id, a parent that is not in the list, or a cycle raises `ValueError`. An account that is its own parent is a cycle.
6. **Bad names:** Every user id, account id, role and permission must be a non-empty string. Anything else raises `ValueError`.
7. **Unknown account:** A query, an assignment or a block that names an unknown account raises `ValueError`.
8. **Unknown user or role:** A query returns an empty list, because a user without roles is normal.
9. **Repeated assignments:** The same triple counts once, so one `revoke` removes it.
10. **Required roles:** An empty `required_roles` means any user with at least one role. The required roles may come from different accounts on the path. A bare string raises `ValueError`.
11. **Exact names:** Names are compared exactly, including case. Sorting uses Python string order.
12. **Permissions:** A role that is missing from `role_permissions` gives no permissions. A bare string in place of a list of permissions raises `ValueError`.
13. **Block tie:** When the same account both assigns and blocks a role for a user, the block wins. `direct_roles` still shows the stored assignment.
14. **Block scope:** A block on a role that the user does not hold has no effect.
15. **Revoke:** `revoke` removes only a direct assignment. It returns `False` for a role that is only inherited.
16. **Moves:** Direct assignments stay with their accounts in a move. Moving an account under itself or under one of its descendants raises `ValueError`, and nothing changes. A move to the current parent is allowed and changes nothing.
