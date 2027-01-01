# j027: Role resolver over an account hierarchy (RBAC)

**Kind:** coding. **Topic:** trees, tries and linked lists. **Roles:** SWE. **Level:** untagged. **Round:** phone screen and onsite coding. **Reported month:** Nov 2026 (last asked 10 Nov 2026). **Mentions:** 2 (one related discussion from Apr 2026 and one from Nov 2026, and the page labels the frequency low). **Difficulty:** medium. **Tags:** access control, hash map, tree, tree traversal, caching.

**Source:** a reported Stripe interview (Nov 2026). The source gives the input format, the class and method names, four phases with examples, the questions of each phase and some scaling topics. It also describes a second version of the question in one sentence, and Variant 1 is built on that sentence. The method `getDirectRoles`, the error rules and Variants 2 to 6 are ours.

## Problem

A platform arranges its accounts in a tree with up to three levels: an organization, its workspaces and their teams. Users receive roles on accounts, such as `admin` or `editor`. This model is called Role-Based Access Control (RBAC).

A role that a user holds on an account also counts on every account below it. It never counts on an account above it or beside it. Each account has at most one parent, and the tree has no loops.

The input is two lists of dictionaries:

- `accounts` holds `{"accountId": ..., "parent": ...}`. The parent is `None` for a top account.
- `user_role_assignments` holds `{"userId": ..., "accountId": ..., "role": ...}`.

Write the class `RBACRoleResolver(accounts, user_role_assignments)`. The source builds it in four phases, which are Parts 1 to 4 here. Run each part before you start the next one.

**Part 1: direct lookup:** `getUserRoles(userId, accountId)` returns the roles that were assigned to the user on exactly this account.

**Part 2: inheritance:** Change the same method. It now returns the direct roles and the roles from every account above. This bank keeps the Part 1 behavior under the name `getDirectRoles(userId, accountId)`, so that the tests can check both.

**Part 3: users of an account:** `getUsersForAccount(accountId)` returns every user who holds at least one role on the account, direct or inherited.

**Part 4: filter by role:** `getUsersForAccountWithFilter(accountId, roleFilters)` returns only the users who hold all the listed roles on the account. Each role can be direct or inherited. An empty list means no filter.

Every method returns a list of distinct strings. The source asks you to find out whether the order matters. This bank returns sorted lists.

The page suggests 40 minutes for all four parts.

## Examples

Examples 1 to 4 come from the source. Example 5 is ours.

**Example 1:** Overview and Part 1.

```python
accounts = [
    {"accountId": "org_1", "parent": None},
    {"accountId": "wksp_1", "parent": "org_1"},
    {"accountId": "wksp_2", "parent": "org_1"},
    {"accountId": "team_1", "parent": "wksp_1"},
]
user_role_assignments = [
    {"userId": "usr_1", "accountId": "org_1", "role": "admin"},
    {"userId": "usr_2", "accountId": "wksp_1", "role": "editor"},
    {"userId": "usr_3", "accountId": "wksp_1", "role": "viewer"},
    {"userId": "usr_1", "accountId": "wksp_2", "role": "editor"},
]
```

| User and account | Part 1 result | Part 2 result |
|---|---|---|
| `usr_1`, `org_1` | `["admin"]` | `["admin"]` |
| `usr_1`, `wksp_1` | `[]` | `["admin"]` |
| `usr_1`, `wksp_2` | `["editor"]` | `["admin", "editor"]` |
| `usr_2`, `wksp_1` | `["editor"]` | `["editor"]` |
| `usr_2`, `org_1` | `[]` | `[]` |
| `usr_3`, `org_1` | `[]` | `[]` |

The source does not show the Part 1 result for `usr_1` at `wksp_1`, `usr_2` at `org_1`, or the Part 2 result for `usr_3`. They follow from the rules.

**Example 2:** Part 2. The accounts are `org_1`, `wksp_1` below it and `team_1` below `wksp_1`. `usr_1` is `admin` at `org_1` and `editor` at `wksp_1`. `usr_2` is `viewer` at `wksp_1`.

| Call | Result |
|---|---|
| `getUserRoles("usr_1", "org_1")` | `["admin"]` |
| `getUserRoles("usr_1", "wksp_1")` | `["admin", "editor"]` |
| `getUserRoles("usr_1", "team_1")` | `["admin", "editor"]` |
| `getUserRoles("usr_2", "team_1")` | `["viewer"]` |
| `getUserRoles("usr_2", "org_1")` | `[]` |

**Example 3:** Part 3. The accounts are `org_1` with `wksp_1` and `wksp_2` below it. `usr_1` is `admin` at `org_1`. At `wksp_1`, `usr_2` is `editor` and `usr_3` is `viewer`.

| Call | Result |
|---|---|
| `getUsersForAccount("org_1")` | `["usr_1"]` |
| `getUsersForAccount("wksp_1")` | `["usr_1", "usr_2", "usr_3"]` |
| `getUsersForAccount("wksp_2")` | `["usr_1"]` |

**Example 4:** Part 4. The accounts are `org_1` and `wksp_1` below it. `usr_1` is `admin` at `org_1` and `editor` at `wksp_1`. At `wksp_1`, `usr_2` is `editor` and `usr_3` is `viewer`. All calls ask about `wksp_1`.

| `roleFilters` | Result |
|---|---|
| `[]` | `["usr_1", "usr_2", "usr_3"]` |
| `["admin"]` | `["usr_1"]` |
| `["editor"]` | `["usr_1", "usr_2"]` |
| `["admin", "editor"]` | `["usr_1"]` |
| `["superadmin"]` | `[]` |

**Example 5:** A larger tree for the variants, written as `(account, parent)` pairs and `(user, account, role)` triples to save space.

```text
accounts:    ("acme", None), ("acme-eu", "acme"), ("acme-fr", "acme-eu"),
             ("acme-de", "acme-eu"), ("acme-us", "acme"), ("zeta", None)
assignments: ("ann", "acme", "admin"), ("ann", "acme-fr", "analyst"),
             ("bob", "acme-eu", "analyst"), ("bob", "acme-fr", "support"),
             ("cat", "acme-us", "analyst"), ("dan", "zeta", "admin")
```

`getUserRoles("bob", "acme-fr")` is `["analyst", "support"]`, and `getUserRoles("dan", "acme")` is `[]` because `zeta` is a separate tree. `getUsersForAccount("acme-fr")` is `["ann", "bob"]`.

## Constraints

- The source limits the tree to three levels. Our code also handles a long chain, so its depth can be as large as the number of accounts.
- The source gives no sizes. We plan for up to about $10^5$ accounts and $10^5$ assignments.
- Role checks happen far more often than changes to the hierarchy.
- The inputs must not be changed.

## Variants

The source reports the first one. The others are this bank's own practice versions. Variants 2 to 6 have all methods of the main class, and their constructors take the same two lists first.

1. **Inheritance between users:** In a reported phone screen with four parts, the users form the hierarchy. A user may sit below another user and then holds that user's roles too. Its final part wants all users whose roles cover a given list. So ask which hierarchy carries the inheritance before you write code. The source does not show the interface, and it does not say how accounts appear. In our version the accounts are flat names. `UserTreeRoleResolver(users, user_role_assignments)` takes `{"userId": ..., "parent": ...}` rows and the same assignment rows as the main problem. It has `getUserRoles`, `getUsersForAccount` and `getUsersForAccountWithFilter`. Take the users `boss`, `lead` below `boss`, `dev` below `lead`, `ops` below `boss`, and `solo` alone. On the account `shop`, `boss` is `viewer`, `lead` is `editor` and `solo` is `admin`. Then `getUserRoles("dev", "shop")` is `["editor", "viewer"]`, and `getUsersForAccountWithFilter("shop", ["editor", "viewer"])` is `["dev", "lead"]`.
2. **Accounts of a user:** `AccountSearchResolver` adds `getAccountsWithRole(userId, role)`, which returns every account where the user holds the role, direct or inherited. In Example 5, `getAccountsWithRole("bob", "analyst")` is `["acme-de", "acme-eu", "acme-fr"]`, and `getAccountsWithRole("ann", "analyst")` is `["acme-fr"]`.
3. **Remembered answers and a new role:** The source discusses caching the results of `getUserRoles` and adding a role while the system runs. `CachedRoleResolver` remembers each answer of `getUserRoles`. Its method `addRoleAssignment(userId, accountId, role)` adds the role, drops every remembered answer that the change can affect, and returns how many it dropped. It returns 0 when the assignment already existed. Use the accounts of Example 1 and the single assignment of `editor` to `usr_1` at `wksp_1`. Ask for the roles of `usr_1` at `org_1`, `wksp_1` and `team_1`, and of `usr_2` at `team_1`. Then `addRoleAssignment("usr_1", "wksp_1", "viewer")` returns `2`.
4. **Permissions:** `PermissionResolver(accounts, user_role_assignments, role_permissions)` also takes a dictionary from a role to its permissions. It adds `getPermissions(userId, accountId)`, a sorted list, and `can(userId, accountId, permission)`, a boolean. In Example 5 with `{"admin": ["refund", "view"], "analyst": ["view"]}`, `can("ann", "acme-de", "refund")` is `True` and `can("bob", "acme-de", "refund")` is `False`.
5. **Blocked roles:** `BlockingRoleResolver(accounts, user_role_assignments, blocks)` also takes rows with `userId`, `accountId` and `role` that stop an inherited role. A block applies to its account and to everything below it, until a lower account assigns the role again. Parts 2, 3 and 4 and `getAccountsWithRole` must respect the blocks. In Example 5 with a block of `admin` for `ann` at `acme-eu`, `getAccountsWithRole("ann", "admin")` is `["acme", "acme-us"]`.
6. **Live changes:** `LiveRoleResolver` has three methods that change the data, and every query reflects the change at once. It also has `getAccountsWithRole`.
   - `addRoleAssignment(userId, accountId, role)` returns `True` when the assignment is new.
   - `removeRoleAssignment(userId, accountId, role)` returns `True` when that direct assignment existed.
   - `moveAccount(accountId, newParentId)` moves an account and everything below it. The new parent may be `None`. A move that would create a cycle raises `ValueError`.

## Follow-ups

The source asks these:

1. What is the time and space cost of each part?
2. `getUserRoles` is called very often. What would you do to make it faster?
3. What made you pick these data structures?
4. How do you make sure that a user is not listed twice?
5. How would you optimize `getUsersForAccount` for frequent use?
6. Answers are cached, and a user receives a new role on the organization. Which cached answers are now wrong, and how do the caches on other servers learn about it?
7. What would you change for a deep hierarchy, for very many users, and for a high read load?

We added these:

8. How would you store this in a SQL database and answer Part 2 with one query?
9. An account can now have two parents. What changes?
10. Support asks why a user has a role on an account. How would you answer?
11. A role must expire at a given time. What do you change?
12. A cached answer is dangerous after a role is removed. How do you limit the risk?
13. How would you test this in the interview?

## Assumptions

The source suggests four questions about the order of the roles, several roles on one account, upper and lower case, and unknown users or accounts. Our answers are in items 1 to 4.

1. **Order:** Every result is sorted in Python string order. The source's own code returns roles in no fixed order.
2. **Several roles:** A user can hold several roles on one account.
3. **Exact names:** Names are compared exactly, including case.
4. **Unknown names in a query:** An unknown user, account or role gives an empty list, and `can` returns `False`. The user then simply has no access.
5. **Additive roles:** In the main problem a child account cannot remove an inherited role. Variant 5 covers the other reading.
6. **No role ranking:** An `admin` does not hold the `editor` role unless it was assigned. Roles are plain names.
7. **Several trees:** More than one top account is allowed, a child may be listed before its parent, and an empty account list is allowed.
8. **Bad hierarchy:** The source promises one parent and no loops. Our constructor still checks. A repeated id, a parent that is not in the list, or a cycle raises `ValueError`. An account that is its own parent is a cycle. The same rules hold for the users of Variant 1.
9. **Bad rows:** A row that is not a dictionary or that misses a key raises `ValueError`. Extra keys are ignored.
10. **Bad names:** Every user id, account id, role and permission must be a non-empty string. Anything else raises `ValueError`, also in a query.
11. **Unknown account in the data:** An assignment or a block that names an unknown account raises `ValueError`, and so does a change in Variants 3 and 6. In Variant 1 the same holds for an assignment to an unknown user.
12. **Repeated assignments:** The same triple counts once, so one `removeRoleAssignment` removes it.
13. **Role filter:** The listed roles may come from different accounts on the path. Repeated names count once. A bare string in place of a list raises `ValueError`.
14. **Dropped answers:** In Variant 3 the affected answers are those of this user on the changed account and on every account below it. An answer counts even when the user already inherited the role, so that its text did not change. An unknown account has no remembered answer.
15. **Permissions:** A role that is missing from `role_permissions` gives no permissions. A bare string in place of a list of permissions raises `ValueError`.
16. **Block tie:** When the same account both assigns and blocks a role for a user, the block wins. `getDirectRoles` still shows the stored assignment. A block on a role that the user does not hold has no effect.
17. **Removal:** `removeRoleAssignment` removes only a direct assignment. It returns `False` for a role that is only inherited.
18. **Moves:** Direct assignments stay with their accounts in a move. Moving an account under itself or under one of its descendants raises `ValueError`, and nothing changes. A move to the current parent is allowed and changes nothing.
