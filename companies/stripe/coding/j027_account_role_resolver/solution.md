# j027 solution: Role resolver over an account hierarchy (RBAC)

Only a short, cut-off summary of this question was available. Phases 1 and 2 follow it closely. Phases 3 and 4 and the variants are our best guess at the later phases, so listen for the interviewer's own version.

**Clarifying questions:**

1. Can a child account remove a role that it inherits? I assume no in the base problem.
2. Does one role include another, such as admin including analyst? I assume no.
3. Is the hierarchy a tree with one parent for each account, and can there be several trees? I assume yes to both.
4. How deep can it get? I plan for a long chain, so I use loops and no recursion.
5. What should a query return for an unknown user and for an unknown account? I return an empty list for the user and raise an error for the account.
6. How often do roles and accounts change compared with reads? The answer decides whether to cache.

**Brute force:** Keep the assignments as a plain list. For one role check, walk up from the account, and scan the whole list at each step. Let $h$ be the number of accounts on the path to the top and $A$ the number of assignments. One check costs $O(hA)$ time. Phase 3 repeats this for every user, and Phase 4 repeats it for every account.

Another simple idea copies each role to every descendant at the start. Reads are then fast, but a chain of $n$ accounts with a different role on each account needs $O(n^2)$ stored entries. Every change must also touch a whole subtree.

**Optimal approach:** Store each assignment only where it was made, and use the tree at query time. The key insight is that one question looks up the tree and the other looks down.

- "What does this user hold here?" depends only on the account and its ancestors. Walk up the parent links and take the union of the roles found.
- "Where does this user hold this role?" is the set of all descendants of the accounts with a direct grant. Walk down the child links from those accounts.

So the class keeps four maps:

1. `account -> parent` serves the walk up.
2. `account -> children` serves the walk down and the cycle check.
3. `account -> user -> roles` gives a direct lookup on each step of the walk up.
4. `(user, role) -> accounts` gives the starting points of the walk down.

Phase 3 walks up once and merges the roles of all users on the path. This is better than one walk for each user.

Phase 4 marks the accounts that it has visited. When a grant lies below another grant, the walk stops at the marked account. Each account is expanded at most once.

The constructor checks for a cycle before any query runs. It walks down from the top accounts and counts the accounts that it reaches. An account on a cycle or below one has no top account above it, so the walk never reaches it. The count is then too small.

**Why it is optimal:** Assume that roles are stored only where they were assigned. An answer to Phase 2 must then look at every account on the path. If an algorithm skipped one ancestor, that ancestor could hold a role that appears nowhere else, and the answer would be wrong. So $\Omega(h)$ lookups are needed in this storage model, and the walk uses exactly $h$ of them. A different storage model can beat this bound, and Follow-up 1 shows how.

Phase 4 must output every account that it finds, so it needs at least $k$ steps for $k$ results. The walk down does $O(k)$ work before sorting, because every grant is itself a result and every tree edge below a result is used once.

**Complexity:** Let $n$ be the number of accounts, $A$ the number of assignments, and $h$ the number of accounts on the path to the top. Let $m$ be the number of roles of the user on the path, counted with repeats. Let $P$ be the number of assignments on the path for all users. Hash operations are expected $O(1)$. I leave out the final sort, which adds $O(k \log k)$ comparisons for $k$ results.

| Operation | Time before sorting | Extra space |
|---|---|---|
| Constructor | $O(n + A)$ | $O(n + A)$ |
| `direct_roles` | $O(k)$ | $O(k)$ |
| `effective_roles` | $O(h + m)$ | $O(k)$ |
| `users_with_access` with $q$ required roles | $O(h + P + q)$, plus up to $q$ checks for each user found | $O(P + q)$ |
| `accounts_with_role` | $O(k)$ | $O(k)$ |
| `assign`, `revoke` | $O(1)$ | $O(1)$ |
| `move_account` | $O(h)$ for the new parent's path | $O(1)$ |

**Variants:**

1. **Permissions:** `PermissionResolver` finds the held roles and then takes the union of their permissions. `can` stops at the first role that gives the permission. The role map stays separate from the tree, so a change to one role takes effect on all accounts at once.
2. **Blocked roles:** The nearest decision on the path wins. The walk up keeps a set of stopped roles. At each account it adds the blocks first, and then it takes the grants that are not stopped. A role that was found lower on the path is already in the result, so a higher block cannot remove it. The walk down does not enter an account that blocks the role. A lower account that grants the role again is its own starting point, so the walk still finds it. In Phase 3, blocks can only remove users, so the code takes the base answer and checks each of those users again. That costs $O(h)$ more for each candidate user, plus the roles that it reads.
3. **Live changes:** `assign` and `revoke` update both assignment maps. `move_account` changes one parent link and one or two child sets. No role is copied, so the subtree needs no work. Before the move, the code walks up from the new parent. If it meets the moved account, the move would create a cycle.

**Follow-ups:**

1. **Faster role checks:** I would first measure, because $h$ is small in most real hierarchies. If the walk is too slow, I would cache the result for each (user, account) pair. The cost is invalidation: a change on one account affects every account below it. Another choice numbers the accounts in depth-first order, so that each subtree is a range of numbers. "Does this user hold this role here?" then asks whether any grant's range contains the account's number. After overlapping ranges are merged, binary search answers this in $O(\log g)$ for $g$ grants of that role to that user. A move forces new numbers, so this fits a hierarchy that rarely changes.
2. **SQL storage:** I would use `accounts(id, parent_id)` and `role_assignments(user_id, account_id, role)` with a unique key on all three columns. A recursive query walks up the tree. The test file runs this query in SQLite on the example data and on random trees, and it matches `effective_roles` for every user and account. The same `WITH RECURSIVE` form is valid in PostgreSQL, but the `:name` placeholders depend on the driver.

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
3. **Two parents:** The tree becomes a directed graph without cycles. The parent map holds a set of parents, and the walk up becomes a graph search with a visited set. Without that set, an account that is reachable by many routes would be processed many times. Roles still combine by union. Blocks need a new rule, because two routes can disagree. I would propose that a block on any route wins, since that is the safer choice, and I would confirm it.
4. **Why does the user have this role?** I would return the granting account along with the role. The walk up already visits it, so the code can record `(role, account)` pairs. I would return all of them, because support must remove every one of those grants to take the role away.
5. **Expiring roles:** I would store an expiry time with each assignment and pass the current time into the query. The walk ignores expired grants, so the answer is right even if cleanup runs late. A background job can delete old rows. Passing the time in also makes the tests repeatable.
6. **Safe caches:** A stale answer after a revoke is a security problem. I would keep a version number for each top account and put it in the cache key. Any change to roles or accounts in that tree raises the number, so old entries stop matching. A move between trees raises both numbers. This drops more entries than needed, but it is simple to get right. The version itself must be read from a fresh source. I would also set a short expiry and read sensitive actions, such as payouts, from the primary store.
7. **Testing:** I would check a direct role, an inherited role, a parent that must not gain the role, and a sibling that must not gain it. Then I would add a nested grant, an unknown account and a cycle. With time left, I would compare random small trees with a slow function that applies the definition directly.

**Pitfalls:**

- Roles flow down only. A mistake in the direction gives a store user power over the whole company, so test the parent case first.
- In a recursive solution, a chain of more than about 1000 accounts hits Python's default recursion limit.
- A cycle in the input makes the walk up run forever. Reject it in the constructor and in `move_account`.
- Do not return the internal set. A caller could change it and grant a role by accident.
- Reading a missing key from a `defaultdict` creates it. A query would then add empty users to the data.
- After a revoke, remove a user who has no roles left on the account. Otherwise Phase 3 lists that user.
- `revoke` on a child does not remove an inherited role. Say this aloud, because an interviewer may expect the caller to be told. Our method returns `False`.
- A bare string passed as `required_roles` is read as single letters. The code rejects it.

**How to say it in the interview:**

1. "I will confirm the rules first. Roles flow down to all descendants, and a child cannot remove an inherited role. Is that right?"
2. "For Phase 1, I store roles by account and then by user, so a direct lookup reads one entry. I will write it and run it now."
3. "For Phase 2, only the account and its ancestors matter. I walk up the parent links and take the union. The cost is the depth of the account."
4. "For the users of an account, I walk up the same path once and merge everyone's roles. I do not repeat the walk for each user."
5. "For the accounts of a user, I turn the question around. I start at the direct grants and walk down, and I mark visited accounts so that nested grants do no extra work."
6. "I will test the parent, the sibling, a nested grant and a cycle. If reads dominate, I would add a cache, and I would explain how a revoke clears it."
