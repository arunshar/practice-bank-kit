# j027 solution: Role resolver over an account hierarchy (RBAC)

**Clarifying questions:** The source suggests questions 1 to 5, and the first one decides the whole design.

1. Which hierarchy carries the roles down? It is the account tree in the main version and the user tree in a reported phone screen.
2. Should the roles come back in a fixed order? I return a sorted list, so tests can compare it.
3. Can a user hold several roles on one account? I assume yes.
4. Are role names case-sensitive? I assume yes.
5. What should a query return for a name that is not in the data? I return an empty list, because no access is the safe answer. I would mention that an error finds typing mistakes earlier.
6. Can a child account remove a role that it inherits? I assume no in the main problem.
7. How often do roles and accounts change compared with reads? The answer decides whether to cache.

**Brute force:** Keep the assignments as a plain list. For one role check, walk up from the account, and scan the whole list at each step. Let $h$ be the number of accounts on the path to the top and $A$ the number of assignments. One check costs $O(hA)$ time. Part 3 repeats this for every user.

Another simple idea copies each role to every descendant at the start. Reads are then fast, but a chain of $n$ accounts with a different role on each account needs $O(n^2)$ stored entries. Every change must also touch a whole subtree. With only three levels this idea is reasonable, and Follow-up 2 returns to it.

**Optimal approach:** Store each assignment only where it was made, and use the tree at query time. The key insight is that an account can receive roles only from itself and its ancestors, so every question about one account is a walk up the parent links.

The class keeps two maps:

1. `account -> parent` serves the walk up.
2. `account -> user -> roles` gives a direct lookup on each step.

The parts then grow from each other:

- **Part 1:** Read `roles[account][user]`.
- **Part 2:** Walk up from the account and take the union of the user's roles on each step.
- **Parts 3 and 4:** Walk up once and merge the roles of all users on the path into `user -> roles`. Part 4 keeps a user when the required set is a subset of the merged set. Part 3 is Part 4 with an empty filter.

A common version of Part 4 first lists the users and then calls `getUserRoles` for each one. That is correct, but it repeats the walk for every user. One walk that merges all users does the same work once.

The source's own layout uses the key `(user, account)` for the roles and a second map from an account to its users. That is also fine. The nested map holds both facts in one place, so an update cannot change one and forget the other.

The constructor checks for a cycle before any query runs. It walks down from the top accounts and counts the accounts that it reaches. An account on a cycle or below one has no top account above it, so the walk never reaches it. The count is then too small.

**Why it is optimal:** Assume that roles are stored only where they were assigned. An answer to Part 2 must then look at every account on the path. If an algorithm skipped one ancestor, that ancestor could hold a role that appears nowhere else, and the answer would be wrong. So $\Omega(h)$ lookups are needed in this storage model, and the walk uses exactly $h$ of them. A different storage model can beat this bound, and Follow-up 2 shows how.

**Complexity:** Let $n$ be the number of accounts, $A$ the number of assignments, and $h$ the number of accounts on the path to the top. Let $m$ be the number of roles of the user on the path, counted with repeats. Let $P$ be the number of assignments on the path for all users. Hash operations on short names are expected $O(1)$. I leave out the final sort, which adds $O(k \log k)$ comparisons for $k$ results.

| Operation | Time before sorting | Extra space |
|---|---|---|
| Constructor | $O(n + A)$ | $O(n + A)$ |
| `getDirectRoles` | $O(k)$ | $O(k)$ |
| `getUserRoles` | $O(h + m)$ | $O(k)$ |
| `getUsersForAccount` | $O(h + P)$ | $O(P)$ |
| `getUsersForAccountWithFilter` with $q$ roles | $O(h + P + q)$, plus up to $q$ checks for each user found | $O(P + q)$ |
| `getAccountsWithRole` (Variant 2) | $O(k)$ | $O(k)$ |
| `addRoleAssignment`, `removeRoleAssignment` (Variant 6) | $O(1)$ | $O(1)$ |
| `moveAccount` (Variant 6) | $O(h)$ for the new parent's path | $O(1)$ |

With three levels, $h \le 3$, so a role check is a handful of dictionary reads.

**Variants:**

1. **Inheritance between users:** The walk up now follows `user -> parent user` and reads the roles on one fixed account. The reverse question changes more. In the main version, the users of an account are found by walking up from the account. Here a role spreads down from its direct holders to all users below them. So the index changes to `account -> role -> direct holders`, and the code also needs child links between users. For a filter, it finds the group of users at or below the holders of each required role and then intersects the groups. The cost is the sum of the group sizes. `getUserRoles` still costs $O(h + m)$, where $h$ is now the depth in the user tree.
2. **Accounts of a user:** This question looks down the account tree. A second map from `(user, role)` to accounts gives the starting points, and the walk follows the child links. It marks visited accounts, so a grant below another grant does no extra work. Every account that it visits is a result, so the walk costs $O(k)$ for $k$ results.
3. **Remembered answers and a new role:** The cache key is `(user, account)`. A new role for one user on one account can change only the answers of that user on that account and below it. The code walks down that subtree and drops those keys, which costs $O(s)$ for $s$ accounts in the subtree. Answers are stored as tuples and returned as new lists, so a caller cannot change them. A real cache also needs a size limit, because every pair that is asked for stays in memory.
4. **Permissions:** `PermissionResolver` finds the held roles and then takes the union of their permissions. `can` stops at the first role that gives the permission. The role map stays separate from the tree, so a change to one role takes effect on all accounts at once.
5. **Blocked roles:** The nearest decision on the path wins. The walk up keeps a set of stopped roles. At each account it adds the blocks first, and then it takes the grants that are not stopped. A role that was found lower on the path is already in the result, so a higher block cannot remove it. The walk down does not enter an account that blocks the role. A lower account that grants the role again is its own starting point, so the walk still finds it. In Parts 3 and 4, blocks can only remove users, so the code takes the base answer and checks each of those users again. That costs $O(h)$ more for each candidate user, plus the roles that it reads.
6. **Live changes:** The methods for roles update both assignment maps. `moveAccount` changes one parent link and one or two child sets. No role is copied, so the subtree needs no work. Before the move, the code walks up from the new parent. If it meets the moved account, the move would create a cycle.

**Follow-ups:**

1. **Cost of each part:** Part 1 is one lookup. Part 2 costs one lookup per level plus the roles that it reads. Parts 3 and 4 cost one walk plus all assignments on the path. The maps take $O(n + A)$ space. The table above has the exact terms.
2. **Faster role checks:** I would measure first, because three lookups are already cheap. If the walk is too slow, I would consider these options.
   - Store the list of ancestors for each account at the start. With three levels that is at most three names per account, and the walk needs no parent lookups.
   - Cache the result for each (user, account) pair, as in Variant 3. The cost is invalidation.
   - For a deep tree that rarely changes, number the accounts in depth-first order, so that each subtree is a range of numbers. "Does this user hold this role here?" then asks whether any grant's range contains the account's number. After overlapping ranges are merged, binary search answers this in $O(\log g)$ for $g$ grants of that role to that user.
   - Python's `lru_cache` on the method looks easy, but one cache then serves all resolver objects and keeps them alive. Its `cache_clear` also drops everything at once.
3. **Why these structures:** Every query starts from an exact id, so a dictionary gives an expected constant-time lookup. A set removes repeated roles and makes "holds all required roles" a subset test. The parent map is enough for the walk up, so the main class needs no tree objects and no recursion.
4. **No user twice:** The merged result is a dictionary with the user as the key. A user with roles on three accounts of the path still has one key.
5. **Frequent use of `getUsersForAccount`:** Cache the merged `user -> roles` map for each account. It answers Part 3 and every filter of Part 4. A change on an account makes the cached maps of that account and its whole subtree old. If changes are frequent, merge the change into the maps of the subtree and do not rebuild them. A removal is harder, because another account on the path may still give the same role.
6. **A new role at the organization level:** The stale answers are those of `getUserRoles` for this one user on every account of the organization. The cached user lists and filter results of every account in the organization are stale too. Answers for other users, and for other organizations, stay correct. One server drops these keys after it saves the change. For several servers, I would publish a change event that names the user and the account, and each server drops its own keys. An event can be late or lost, so I would also set a short expiry. Follow-up 12 gives a stricter method.
7. **Scaling:** For a deep hierarchy, store the ancestor lists or the depth-first numbers. For very many users, split the data by organization. Splitting by account id alone is a mistake, because one role check would then read up to three machines. For a high read load, put a shared cache such as Redis in front, and keep the change events from Follow-up 6.
8. **SQL storage:** I would use `accounts(id, parent_id)` and `role_assignments(user_id, account_id, role)` with a unique key on all three columns. A recursive query walks up the tree. The test file runs this query in SQLite on the example data and on random trees, and it matches `getUserRoles` for every user and account. The same `WITH RECURSIVE` form is valid in PostgreSQL, but the `:name` placeholders depend on the driver.

```sql
WITH RECURSIVE path(id, parent_id) AS (
    SELECT id, parent_id FROM accounts WHERE id = :account_id
    UNION ALL
    SELECT a.id, a.parent_id FROM accounts a JOIN path p ON a.id = p.parent_id
)
SELECT DISTINCT r.role
FROM role_assignments r JOIN path p ON r.account_id = p.id
WHERE r.user_id = :user_id
ORDER BY r.role;
```

   For heavy reads I would add a closure table with one row for each (ancestor, descendant) pair. Reads become a single join, but a deep tree needs many rows and a move rewrites many of them.
9. **Two parents:** The tree becomes a directed graph without cycles. The parent map holds a set of parents, and the walk up becomes a graph search with a visited set. Without that set, an account that is reachable by many routes would be processed many times. Roles still combine by union. Blocks need a new rule, because two routes can disagree. I would propose that a block on any route wins, since that is the safer choice, and I would confirm it.
10. **Why does the user have this role?** I would return the granting account along with the role. The walk up already visits it, so the code can record `(role, account)` pairs. I would return all of them, because support must remove every one of those grants to take the role away.
11. **Expiring roles:** I would store an expiry time with each assignment and pass the current time into the query. The walk ignores expired grants, so the answer is right even if cleanup runs late. A background job can delete old rows. Passing the time in also makes the tests repeatable.
12. **Safe caches after a removal:** A stale answer after a removal is a security problem. I would keep a version number for each organization and put it in the cache key. Any change to roles or accounts in that tree raises the number, so old entries stop matching. A move between trees raises both numbers. This drops more entries than needed, but it is simple to get right. The version itself must be read from a fresh source. I would also set a short expiry and read sensitive actions, such as payouts, from the primary store.
13. **Testing:** I would check a user who gets one role directly and a second one from above, both on the same account. I would also check that the parent and the sibling do not gain the role. Then I would add an unknown account, an unknown user, a filter with two roles and a cycle. With time left, I would compare random small trees with a slow function that applies the definition directly.

**Pitfalls:**

- Coding the account version when the interviewer described parent users. Repeat the rule in your own words first.
- Roles flow down only. A mistake in the direction gives a team user power over the whole organization, so test the parent case first.
- Treating the filter as "any of these roles". The source asks for all of them.
- Returning nobody for an empty filter. It means no filter.
- Checking only the direct roles in Part 4. A required role may be inherited.
- In a recursive solution, a chain of more than about 1000 accounts hits Python's default recursion limit.
- A cycle in the input makes the walk up run forever. Reject it in the constructor and in `moveAccount`.
- Reading a missing key from a `defaultdict` creates it. A query would then add empty users to the data.
- A bare string passed as `roleFilters` is read as single letters. The code rejects it.
- Returning the internal set. A caller could change it and grant a role by accident.

**How to say it in the interview:**

1. "I will confirm the rules first. Accounts form the tree, and a role on a parent account counts on everything below it. Do users have parents too?"
2. "For Part 1, I store roles by account and then by user, so a direct lookup reads one entry. I will write it and run it now."
3. "For Part 2, only the account and its ancestors matter. I walk up the parent links and take the union. With three levels that is at most three steps."
4. "For the users of an account, I walk up the same path once and merge everyone's roles. The filter is then a subset test, and an empty filter keeps everyone."
5. "I will test the parent, the sibling, a user whose roles come from two levels, and an unknown account."
6. "If reads dominate, I would cache by user and account. A new role at the organization level makes that user's answers old for the whole organization, so I drop exactly those."
7. Keep to about 10 minutes per part, because the suggested total is 40 minutes for four parts.
