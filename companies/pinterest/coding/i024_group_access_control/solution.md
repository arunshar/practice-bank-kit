# i024: Access control over a group hierarchy, solution

**Clarifying questions:**

- How do I receive the tree? A name such as `city/sf` does not tell me its country, so I need a parent for each group.
- Is the tree fixed, and how deep can it get?
- Does a grant on a country include the country itself as well as its cities?
- What should a revoke do when the entity has no grant on that exact group, or when it inherits access from above?
- Should an unknown group raise an error or return `False`?
- Does the class have `revoke_access` or `deny_access`? If it has denials, which setting wins when a grant and a denial overlap?

**Brute force:** Push each grant down to every group in the subtree, and store the access there. A check is then one lookup. A grant on a subtree with $s$ groups costs $O(s)$, so a grant on the world touches every group. Revoke is harder still. After a revoke on `country/us`, the code must know whether `city/sf` had access for another reason, so each group also needs a count of the grants that cover it. This breaks the $O(1)$ target for writes.

**Optimal approach:** Store only what the caller said, and work out the inherited part during a check. A group has access when the group itself or one of its ancestors was granted. A group can have many descendants, but it has only one path to the root. So the cheap direction is up.

1. Keep the tree as a dictionary from group to parent.
2. Keep a dictionary from entity to the set of groups that were granted to it directly.
3. `grant_access` adds one group to one set.
4. `revoke_access` removes one group from one set. It has nothing to clean up below, because inherited access was never stored.
5. `check_access` starts at the group and follows parent links. It returns `True` at the first group in the entity's set, and `False` after the root.

In Example 1, the set of `adv1` is `{country/us}`. The check on `city/sf` misses at `city/sf`, and it hits at `country/us`.

**Why it is optimal:** A write must record at least one fact, so $O(1)$ is the best order for grant and revoke. For checks, take any method that stores each grant only at its own group and learns about grants by asking "is this entity granted at this group?". Suppose every answer is no. If the method skipped one ancestor, a grant could exist there and the correct answer would be `True`, so the method would be wrong. It must therefore ask about every group on the path.

This argument covers only that kind of method. Follow-up 5 shows a different structure whose checks do not depend on the depth, but its writes are slower than $O(1)$. The walk meets both targets that the question sets.

**Complexity:** Let $h$ be the number of groups on the longest path to the root, $n$ the number of groups and $g$ the number of direct grants.

| Operation | Time |
|---|---|
| constructor | $O(n)$ |
| `grant_access`, `revoke_access` | $O(1)$ |
| `check_access` | $O(h)$ |
| `list_entities`, direct only | $O(r)$ for $r$ results |
| `list_entities`, with inherited access | $O(h + t)$ for $t$ grants on the path |

The times are expected times, because they rely on hashing, and they treat the length of a name as a constant. Space is $O(n + g)$. In the reported tree $h = 3$, so a check makes at most three set lookups.

**Variants:**

1. **Denials:** `DenyAccessControl` keeps one setting per entity and group. A setting holds a version number and a flag that says grant or deny. The version comes from a counter that goes up on each call. Every write is still $O(1)$. A check walks up, collects the settings on the path, and applies the rule:
   - `NEAREST` takes the first setting that the walk meets. A real version of this rule alone can stop there.
   - `LATEST` takes the setting with the highest version.
   - `DENY_WINS` needs at least one setting and no denial among them.

   All three checks run in $O(h)$ time. I would propose `NEAREST` first, because "the whole country except this city" then works in any call order. `DENY_WINS` is the safer choice when a denial is a legal block that no local grant may lift. `LATEST` behaves as if each call had overwritten the whole subtree.

   A denial differs from a revoke. A revoke removes a fact, while a denial adds one. If the class needs both, a revoke deletes the setting, and the group inherits from above again.

**Follow-ups:**

1. **List the entities of a group:** Keep a second dictionary from group to the entities with a direct grant there, and update both in every grant and revoke. Writes stay $O(1)$. For direct access, return that one set. For inherited access, join the sets on the path from the group to the root. An entity can appear in several of them, so the result is a set. Return a copy, because a caller who edits the returned set would otherwise change the grants. With denials, first collect the entities that have a setting on the path, and then apply the rule to each one.
2. **Push down or resolve later:** A breadth-first pass over the descendants makes a write cost $O(s)$ for a subtree of $s$ groups, and a check costs $O(1)$. It also stores up to one record per entity and group. Version numbers make a write $O(1)$ and a check $O(h)$. Here $h$ is 3 and a country can have thousands of cities, so resolving during the check is the better trade. Pushing down can win when the tree is small, writes are rare and checks are extremely frequent. Overwriting the subtree gives exactly the `LATEST` rule, and the randomized test uses that fact as its brute force.
3. **List the groups of an entity:** Start from each direct grant and walk down through child lists. Skip a grant whose ancestor is also granted, so that no subtree is visited twice. The cost is $O(gh)$ for the $g$ grants of that entity, plus the size of the output. If the caller only needs a summary, return the top granted groups.
4. **Move a group:** With this design, a move changes one parent link, and inherited access follows at the next check. The move must first walk up from the new parent to confirm that it does not lie below the moved group, because that would create a cycle. A design that pushes grants down would have to rebuild the whole moved subtree.
5. **Very deep trees:** Number the groups in depth-first order, so that each subtree becomes one range of numbers. For each entity, keep a Fenwick tree over these numbers. A new grant adds 1 at the start of the range and subtracts 1 just after its end. A revoke of an existing grant undoes both changes, and repeated calls must change nothing. A check asks for the prefix sum at the group, which counts the grants that cover it. Both operations take $O(\log n)$ time. A plain array costs $O(n)$ memory per entity, so store only the nonzero cells in a dictionary. The change makes writes slower and needs a fixed tree. It is not useful at depth 3.
6. **Threads and machines:** In one process, a lock around each write keeps the two dictionaries consistent. In a service, store one row per direct grant with the key (entity, group), and add an index on group for the listing. The tree is small and rarely changes, so each server can hold a copy in memory. A check then reads at most $h$ keys for one entity in one batch, and sharding by entity keeps them together. A cached answer may outlive a revoke, so agree on a time limit for stale access or send an invalidation on each revoke.

**Pitfalls:**

- Many candidates copy a grant to every city. The $O(1)$ write target rules this out.
- A revoke on `city/sf` does not block the city while the entity holds `country/us`. Say this aloud, because the interviewer may expect a denial there.
- A revoke on `country/us` must leave a separate grant on `city/sf` in place.
- A `defaultdict` creates an empty set for each entity that is only checked. Use `get` for reads.
- Python's `set.remove` raises `KeyError` when the item is missing, so handle a revoke without a grant.
- If you add the second dictionary, update both sides in revoke as well as in grant.
- Recursion fails on a tree deeper than about 1000 levels in Python. The loop has no such limit.
- A cycle in the parent links would make a check run forever, so the constructor rejects it.

**How to say it in the interview:**

1. "I will confirm the rules first. A grant covers the subtree, and a revoke removes only the exact grant. Is that right?"
2. "Copying a grant to all cities makes a grant slow, and you asked for constant time. So I will store only direct grants."
3. "The state is two dictionaries: group to parent, and entity to its granted groups." Write both down before any method.
4. "A check walks from the group to the root and stops at the first granted group. That is proportional to the depth." Write `check_access` first, and then the two one-line writes.
5. "I will test a city under a granted country, the parent of a granted city, a revoke with another grant still in place, and a revoke with no grant."
6. "For the listing, I keep the reverse dictionary. For denials, I need one decision from you: does the closest setting win, does the latest call win, or does any denial win?"
