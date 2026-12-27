# i024: Access control over a group hierarchy

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** untagged | **Round:** phone screen and onsite coding, 60 minutes | **Reported:** Aug 2026 | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported Pinterest interview (Aug 2026). The question page was available in full, but it is short. It gives the interface, one example and one variant.

## Problem

An ads platform controls which advertisers may use which geographic groups. The groups form a fixed tree with three levels: the world, then countries, then cities. A group has a name such as `world`, `country/us` or `city/sf`. The same class should work for any kind of entity, so an advertiser is only one case.

Write a class `AccessControl` with three methods:

- `grant_access(entity, group)` gives the entity access to the group.
- `revoke_access(entity, group)` takes back the grant that the entity holds on that exact group.
- `check_access(entity, group)` returns `True` when the entity may use the group, and `False` otherwise.

A grant also covers every group below the named one. An entity that holds `country/us` may therefore use every city in the United States.

A revoke undoes only the grant with the same entity and the same group. If the entity also holds a grant on a higher or a lower group, that other grant stays in force.

The source does not say how the class receives the tree. In this entry, the constructor takes a dictionary from each group to its parent, and the root maps to `None`.

## Examples

All examples use this tree. The names `world`, `country/us` and `city/sf` come from the source, and the other names are mine.

```python
parents = {
    "world": None,
    "country/us": "world",
    "country/fr": "world",
    "city/sf": "country/us",
    "city/nyc": "country/us",
    "city/paris": "country/fr",
}
```

Example 1 comes from the source.

```
grant_access("adv1", "country/us")
check_access("adv1", "city/sf")      -> True
```

Example 2 is mine. It continues from Example 1.

```
check_access("adv1", "country/us")   -> True
check_access("adv1", "world")        -> False
check_access("adv1", "city/paris")   -> False
check_access("adv2", "city/sf")      -> False
```

Example 3 is mine. It starts from a new object and shows that grants are independent.

```
grant_access("adv1", "country/us")
grant_access("adv1", "city/sf")
revoke_access("adv1", "country/us")
check_access("adv1", "city/sf")      -> True
check_access("adv1", "city/nyc")     -> False
```

Example 4 is mine. It starts from a new object.

```
grant_access("adv1", "country/us")
revoke_access("adv1", "city/sf")     (there is no grant on this exact group)
check_access("adv1", "city/sf")      -> True
```

## Constraints

- `grant_access` and `revoke_access` must run in $O(1)$ time.
- `check_access` must run in time proportional to the depth of the tree.
- The tree does not change after construction.
- The source gives no limits on the number of groups, entities or grants.

## Variants

1. **Denials (from the source, reported less often):** The class has `deny_access(entity, group)` where the base problem has `revoke_access`. Both a grant and a denial apply to the whole subtree of the named group. The source tells you to ask which one wins when they overlap, and it does not give an answer. Write `DenyAccessControl(parents, rule)` so that the caller picks one of three rules, which are my own wording of the choices:
   - `NEAREST`: the setting on the closest group wins, counting the queried group itself and then moving up.
   - `LATEST`: the most recent call that covers the queried group wins.
   - `DENY_WINS`: one denial that covers the queried group is enough to refuse access.

The next example is mine. It makes the three calls in this order on a new object.

```
grant_access("adv1", "country/us")
deny_access("adv1", "city/sf")
grant_access("adv1", "world")

check_access("adv1", "city/sf")
    NEAREST    -> False   (the denial is on the city itself)
    LATEST     -> True    (the grant on the world came last)
    DENY_WINS  -> False   (a denial covers the city)
check_access("adv1", "city/nyc")     -> True under all three rules
```

## Follow-ups

The first two come from the source. The others are likely next questions that I added.

1. Add `list_entities(group)`, which returns the entities that have access to a group. How do you serve it without scanning every entity?
2. In the denial variant, how does the cost of updating every group in the subtree compare with the cost of storing a little extra information per call and settling conflicts during a check?
3. How would you list every group that an entity can use?
4. What changes if a group can move to a new parent?
5. The tree becomes very deep. Can a check be faster than its depth?
6. How would you run this as a service with many threads, or on many machines?

## Assumptions

- **Tree input:** The constructor takes a dictionary from group to parent. A name such as `city/sf` does not show its country, so the parent must be given.
- **Tree checks:** The tree needs exactly one root, every parent must be a listed group, and cycles are not allowed. A bad tree, or an argument that is not a dictionary, raises `ValueError`. The class copies the dictionary, so later changes by the caller have no effect.
- **Depth:** The class accepts any depth, and three levels is only the reported case.
- **Names:** Entities and groups are nonempty strings, and they are case-sensitive. Any other value raises `ValueError`.
- **Unknown group:** Every method raises `ValueError` for a group that is not in the tree, because a silent `False` would hide a typing mistake.
- **Unknown entity:** The class has no entity list. An entity that never received a grant simply has no access.
- **Repeated grant:** A second identical grant changes nothing, and one revoke removes it.
- **Revoke without a direct grant:** The call does nothing and raises no error, even when access is inherited from above. The source leaves this open.
- **A group covers itself:** A grant on a group includes the group itself. It never reaches the parent or a sibling.
- **`list_entities`:** The source does not say whether inherited access counts. By default, the method returns exactly the entities for which `check_access` is `True`. With `direct_only=True`, it returns only the entities with a grant on that exact group. The result is a new set.
- **Denials, default:** With no covering setting, the answer is `False`.
- **Denials, same group:** An entity has one setting per group, and the later call replaces the earlier one under all three rules. This also holds for `DENY_WINS`, so a grant on the same group lifts a denial there.
- **Denials, repeated call:** Under `LATEST`, repeating a call counts as a new call and makes that setting the most recent.
- **Denials, ties:** Two settings never tie, because each call has its own place in the order and each group holds one setting per entity.
- **Threads:** The class serves one thread. Follow-up 6 covers the rest.
