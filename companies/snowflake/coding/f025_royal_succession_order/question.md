# f025: Throne inheritance

**Kind:** coding | **Topic:** trees, tries and linked lists | **Difficulty:** medium | **Roles:** SWE | **Level:** untagged | **Round:** untagged | **Reported:** month not shown | **Mentions:** 1

**Source:** a reported Snowflake interview. Only a two-line summary was available. It names the class, its three operations and the order rule. The signatures, limits and guarantees below follow the widely known standard form of this problem. The examples are ours.

## Problem

A kingdom keeps a family tree that starts with one king. Children are born, people die, and at any time someone may ask who stands in line for the throne.

Write a class `ThroneInheritance` with these operations.

- `ThroneInheritance(kingName)` starts the family with the king alone.
- `birth(parentName, childName)` records a new child. The child is younger than every child that this parent already has.
- `death(name)` records that a person has died. The death does not change anyone else's place in the family.
- `getInheritanceOrder()` returns the names of the living people in the order of inheritance.

The order follows two rules.

1. A person comes before all of their own descendants.
2. When two people have the same parent, the older one and all of the older one's descendants come before the younger one.

Dead people are left out of the answer, but their descendants keep their places.

## Examples

The source shows no examples. All of these are ours.

1. The king is `rex`. The calls are `birth(rex, ana)`, `birth(rex, ben)`, `birth(ana, cal)`, `birth(ben, dee)` and `birth(ana, eva)`.
   - The order is `[rex, ana, cal, eva, ben, dee]`.
   - `eva` is born last, but she stands before `ben` because her mother `ana` is older than `ben`.
2. After `death(ana)` in example 1, the order is `[rex, cal, eva, ben, dee]`.
3. After `death(rex)` as well, the order is `[cal, eva, ben, dee]`.
4. A king with no children gives `[rex]`. After his death the order is `[]`.

## Constraints

The source gives no limits. These come from the standard form.

- There are up to $10^5$ calls to `birth` and `death` together.
- There are up to 10 calls to `getInheritanceOrder`.
- All names are different.
- The family may be one long chain, so it can be $10^5$ generations deep.

## Variants

The source shows no variants.

## Follow-ups

The source shows no follow-ups. These are ours, and they are natural next questions.

1. **Only the front of the line:** Write `firstHeirs(limit)`, which returns the first `limit` living people. It should not build the whole order when `limit` is small.
2. **Next in line:** Write `nextAfter(name)`, which returns the living person who comes next after `name`, or `None` when nobody does. The person `name` may be dead.
3. **Many reads:** Suppose that `getInheritanceOrder` is called very often and the family rarely changes. Write `ReadHeavyThroneInheritance` with the same behavior, and say what it saves.
4. **Position in line (spoken):** How would you answer "what number is this person in line?" quickly on a large tree?
5. **Many threads (spoken):** What must change when several threads call the class at once?

## Assumptions

- **The king may die:** He is then skipped like anyone else, and his descendants stay in line.
- **Everyone is dead:** The order is an empty list.
- **A dead parent:** The standard form promises that the parent in `birth` is alive. We raise `ValueError` for a dead parent. Ask whether a child may be recorded after a parent's death, because allowing it removes only one check.
- **A second death:** We raise `ValueError` when the person is already dead.
- **Unknown names:** An unknown name raises `ValueError` in every operation that takes a name.
- **Reused names:** A new child may not take a name that is already in the tree, even the name of a dead person. We raise `ValueError`.
- **Name format:** A name is any non-empty string, and names are compared exactly, so `Ana` and `ana` differ. An empty or non-string name raises `ValueError`.
- **Failed calls:** A call that raises leaves the family unchanged.
- **Ties in age:** Two children of one parent never tie. The earlier `birth` call is the older child, which also covers twins.
- **Limit in `firstHeirs`:** A limit of 0 gives `[]`, and a limit above the number of living people gives all of them. A negative or non-integer limit raises `ValueError`.
- **Returned lists:** The caller owns each returned list and may change it without affecting the class.
