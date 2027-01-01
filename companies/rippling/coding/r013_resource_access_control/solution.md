# r013: Resource access control with roles, solution

**Clarifying questions:**

- Do users get permissions only through roles, or can one user also hold a personal permission?
- Can a user have several roles, and does one role that allows the operation suffice?
- Is the set of operations fixed? Does write include read?
- Are there denials? If so, which rule wins when a denial and a grant overlap?
- Can resources contain other resources? This is the reported follow-up, so it is good to ask early.
- Which is more frequent, a check or a change? Do we also need to list the users who have access?
- Should an unknown resource raise an error or return `False`?

**Brute force:** Keep one list of (user, role) pairs and one list of (role, operation, resource) grants. A check scans both lists. With $a$ assignments and $g$ grants, collecting the user's roles in a set and then scanning the grants costs $O(a + g)$ per check. The result is correct, but every check gets slower as the company grows.

Another simple idea copies each permission to every user who has the role. A check is then one lookup, but a grant to a role with a million users needs a million writes. A revoke is also hard, because the user may still have the same permission through another role.

**Optimal approach:** Store each fact once, at the place where the caller stated it, and combine the facts during the check. The key insight is that a check joins two small sets: the roles of this user, and the roles that may run this operation on this resource. The user is allowed when the two sets share a role.

1. `_roles_of` maps a user to a set of roles.
2. `_rules` maps a resource to its operations, and each operation to the roles that have a rule there.
3. `is_allowed` fetches both sides, walks the smaller one, and looks each role up in the larger one. It stops at the first match.
4. `grant`, `revoke`, `assign_role` and `unassign_role` each change a fixed number of dictionary entries.
5. `_users_of` maps a role to its users, and `_targets_of` maps a role to the places where it has a rule. These reverse maps serve `users_with_access` and let `delete_role` find everything it must clean up.

In Example 1, `ana` has the roles `{editor}`, and write on `budget` belongs to `{editor}`. The sets share `editor`, so the answer is `True`. For `bo` the first set is `{viewer}`, so the answer is `False`.

The reported follow-up changes only one step. In `FolderAccessControl` a check asks the same question at the resource, then at its folder, and so on up to the top level. The method `_covering` yields these places. The base class yields only the resource itself, so both classes share the same check.

**Why it is optimal:** Each write records at least one fact, so $O(1)$ is the best order for a write.

For a check, take the methods that store only the stated facts. Such a method can list one role from a set, or test whether one role is in a set. Let $A$ be the user's roles, and let $B$ be the roles with the permission at one place. Suppose the sets share no role, and the method takes fewer than $\min(|A|, |B|)$ steps on $B$. Then some role $b$ in $B$ was never seen, and some role $a$ in $A$ was never compared with $B$. The method cannot tell this input from one where $b$ equals $a$, and there the answer is `True`. So a refusal needs at least $\min(|A|, |B|)$ steps at each place, and the method must look at every folder on the path. Our walk takes that many steps, up to a constant factor.

The argument does not cover methods that store computed answers. They can check in $O(1)$ time, and they pay for it on every change. Follow-up 6 discusses that trade.

**Complexity:** Let $R$ be the number of roles of the user, $B_p$ the number of roles with a rule for the operation at place $p$, and $h$ the number of places from the resource to the top level. In the base problem $h = 1$.

| Operation | Time |
|---|---|
| `grant`, `revoke`, `deny`, `undo_deny` | $O(1)$ |
| `assign_role`, `unassign_role`, `create_role`, `add_resource` | $O(1)$ |
| `is_allowed` | $O(h + \sum_p \min(R, B_p))$ |
| `allowed_operations` | one check for each operation |
| `users_with_access` | $O(h + \sum_p B_p)$ to scan the rules, plus the size of the role's user set for each matching grant, plus one check per candidate |
| `delete_role` | $O(\text{rules of the role} + \text{users of the role})$ |
| `remove_resource` | $O(\text{resources removed} + \text{rules on them})$ |
| `move_resource` | $O(h)$ of the new parent, for the cycle test |

The times are expected times, because they rely on hashing. Space is $O(\text{resources} + \text{roles} + \text{assignments} + \text{rules})$.

**Variants:**

1. **Folders:** The class adds a parent link and a set of children for each resource. A grant on a folder stays one record on the folder. A check walks up, because a resource has one path to the top and a folder can have millions of descendants. A new file is covered at once, since nothing was copied. Child links are needed only to remove a folder with its contents.
2. **Denials:** A rule now stores `True` or `False`. The check walks up and stops at the first place that has any rule for the user's roles. It answers `True` only if all rules at that place are grants. This rule supports "the whole folder except payroll" and also "except this one file inside payroll". A stricter policy lets any denial on the path win. It is safer for legal blocks, but then no local grant can reopen a file. Ask which one the interviewer wants.

**Follow-ups:**

1. **Inheritance:** Keep the grant on the folder and walk up during the check, as in variant 1. The other choice is to copy the grant to each descendant. Copying makes checks fast, but a grant on a large folder is slow, new files need a copy, and a revoke must know why each file had access. I would copy or cache only after measurements show that checks are too slow.
2. **Moving a file:** One parent link changes, and the next check uses the new path. Direct rules move with the file. The code must reject a move into the folder's own contents, since that would create a cycle and an endless walk. A move can also expose a file by accident, so a product should show the user who gains access.
3. **Personal permissions:** The smallest change gives that user a private role, for example one named after the user id. All methods then work unchanged. The other choice is a second table of rules by user, and the check looks there too. The private role keeps one code path. Many personal permissions are harder to audit, so roles should stay the normal way.
4. **Roles that include roles:** Add edges from a role to the roles it includes. At check time, expand the user's roles with a graph search and a visited set, and then run the same check. Reject cycles when an edge is added. The role graph is usually small and changes rarely, so the expanded set can be cached per role and cleared when an edge changes.
5. **List readable resources:** Start from the user's roles and read their places from `_targets_of`. For each place with a read grant, walk down through the children. Keep a visited set so that nested grants are not walked twice. The cost is close to the size of the output. With denials, carry the nearest decision down during the walk. Return the result in pages.
6. **Database and cache:** Use the tables `user_role(user_id, role_id)`, `role_rule(role_id, operation, resource_id)` and `resource(id, parent_id)`. Give the first two a primary key over all their columns. Add indexes on `user_role(role_id)`, `role_rule(resource_id, operation)` and `resource(parent_id)`. A recursive query, or a stored path column, returns the folders above a file. Then one join answers the check. For speed, cache the roles of a user and the rules of a resource as two separate entries. A role change then clears one small entry, while a cache of final answers would need to clear many. Agree on how long a revoked permission may still work, and send sensitive checks to the primary database.
7. **Who may change permissions:** Treat a permission change as an operation too, for example `manage` on the resource. The service checks it before a grant. A grant to a role reaches every member, so nobody should be able to grant what they do not hold. Write each change to an append-only log with the actor, the time, the old rule and the new rule, in the same transaction as the change.
8. **Threads:** One grant changes two dictionaries, so another thread could see half of it. A single lock around each public method fixes this. If reads dominate, use a read-write lock, or publish an immutable snapshot that readers use without a lock. A check followed by an action also has a gap, because a revoke can happen in between. Run both in one transaction when that matters.

**Pitfalls:**

- Many candidates store permissions on the user. Then a role change must visit every user.
- When a role or resource is removed, its rules and assignments must go too. Otherwise a new one with the same name inherits old access, which is a security bug.
- A revoke on one role does not block a user who has another role with the same permission. Say this aloud.
- A revoke on a file does nothing when the access comes from the folder. Only a denial creates an exception.
- A `defaultdict` creates an entry for each unknown user who is only checked. Use `get` for reads.
- A bare string such as `"read"` is also a collection of letters, so the constructor rejects it.
- Recursion on folders fails in Python near 1000 levels, so all walks here are loops.
- The rule for denials needs a stated tie rule. Without one, the result may depend on the order of a set.

**How to say it in the interview:**

1. "I will confirm the model first. Roles hold permissions, users hold roles, and access is refused by default. Is one matching role enough?"
2. "A check asks whether the user's roles and the roles allowed on this resource overlap. So I will store those two sets and keep every write constant time."
3. Write the state first: user to roles, and resource to operation to roles. Then write `assign_role`, `grant` and `is_allowed`, and run Example 1.
4. "Now I will add the removals. I also keep the reverse maps, so that deleting a role cleans up everything." Test a role name that is deleted and used again.
5. "For folders, I leave the grant on the folder and walk up from the file. A new file is covered at once, and a move changes one link." Add the parent link, the walk and the cycle test.
6. "The next decisions are yours. Do we need exceptions inside a folder, and how stale may a cached answer be after a revoke?"
