# d024: Count changed nodes between two menu trees

**Kind:** coding. **Topic:** trees, tries and linked lists. **Roles:** SWE. **Level:** untagged. **Round:** phone screen, with no reported length. **Reported month:** Jan 2026. **Mentions:** 1.

**Source:** a reported DoorDash interview (Jan 2026). A full question page was available. It gives the counting rules and two worked examples. It shows no function signature, no limits, no variants and no follow-ups. It rates the question medium.

## Problem

DoorDash stores a restaurant's menu as a tree. The merchant sends a new version of the whole menu, which is also a tree. Count how many nodes changed between the stored menu and the new one.

Each node has a `key`, a `value` and a list of `children`. A node may have more than two children. The rules are these:

- A node is identified by its key together with its parent. The key alone is not enough. Two nodes below the roots match when their keys are equal and their parents match.
- A matched pair whose values differ counts as 1 change.
- A node of the old menu with no match is deactivated, together with everything below it. Each of those nodes counts as 1.
- A node of the new menu with no match was added, and it counts as 1. Each node of an added branch counts.
- A node that moved to another parent therefore counts twice, once where it was and once where it now is.
- The order of the children does not matter.

These rules come from the source. The source does not say what happens when the two roots have different keys. I assume that they do not match.

Write `count_changed_nodes(old, new)`. A menu is given by its root `MenuNode(key, value, children)`, or by `None` when there is no menu.

## Examples

A node is written as `key=value`, and its children follow in square brackets. The source draws its trees as diagrams, and I rewrote them in this notation. Source examples 1 and 2 keep the source's data. All later examples are mine.

**Source example 1:**

```text
old: a=1 [ b=2 [ d=4, e=5 ], c=3 [ f=6 ] ]
new: a=1 [ c=3 [ f=66 ] ]
result: 4
```

`b`, `d` and `e` are deactivated, and `f` has a new value.

**Source example 2:**

```text
old: a=1 [ b=2 [ d=4, e=5 ], c=3 [ g=7 ] ]
new: a=1 [ b=2 [ e=5, d=4, f=6 ], h=8 [ g=7 ] ]
result: 5
```

`f` was added. `c` and the old `g` are deactivated. `h` and the new `g` were added. The new order of `d` and `e` is no change. The source's explanation line is cut off after `h`, so the part about `h` and the new `g` follows from the rules.

**My main example:**

```text
old: menu=Lunch [ mains=Mains [ burger=10, pasta=12 ], drinks=Drinks [ tea=3, cola=2 ] ]
new: menu=Lunch [ mains=Mains [ burger=11, pasta=12, salad=9 ], desserts=Desserts [ cake=6 ] ]
result: 7
```

`burger` has a new value, which is 1 change. `salad` was added, which is 1. `drinks`, `tea` and `cola` were removed, which is 3. `desserts` and `cake` were added, which is 2.

| old | new | result | reason |
|---|---|---|---|
| the old menu above | the same menu | 0 | Nothing changed. |
| `menu=Lunch` | `menu=Dinner` | 1 | The keys match and the values differ. |
| `a=1 [ b=2 ]` | `z=1 [ b=2 ]` | 4 | The roots do not match, so two nodes were removed and two were added. |
| no menu | the old menu above | 7 | All seven nodes were added. |
| no menu | no menu | 0 | There are no nodes. |
| `m=0 [ a=1, b=2 ]` | `m=0 [ b=2, a=1 ]` | 0 | The order of the children does not matter in the base problem. |

## Constraints

The source gives no limits. These are my working limits.

- Each menu has 0 to 100,000 nodes.
- A menu can be as deep as its number of nodes, and one node can have any number of children.
- In the base problem, two children of the same node never have the same key.

## Variants

The source names none. All of these are mine.

1. **List the changes:** Write `list_changes(old, new)`. It returns one `Change(kind, path, old_value, new_value)` for each counted node. The kind is `"changed"`, `"removed"` or `"added"`, and the path is the tuple of keys from the root to the node. Assumption 8 gives the order. For the main example the first two entries are `("changed", ("menu", "mains", "burger"), 10, 11)` and `("added", ("menu", "mains", "salad"), None, 9)`.
2. **The index counts:** The word "position" in the source could also mean the index in the list of children. The source defines position by the parent, so this is a what-if. Now two children match only when their parents match, their keys are equal and their indexes are equal. Write `count_changed_nodes_by_index(old, new)`. For `m=0 [ a=1, b=2, c=3 ]` and `m=0 [ b=2, c=3 ]` the result is 5, while the base problem gives 1.
3. **Repeated keys:** Children of one node may now share a key. The first child with a key matches the first child with that key on the other side, the second matches the second, and so on. Write `count_changed_nodes_repeated_keys(old, new)`. For `m=0 [ a=1, a=2 ]` and `m=0 [ a=2 ]` the result is 2.
4. **Moves:** Each key now appears at most once in a whole menu. A node that is in both menus counts as 1 when its value differs, when its parent's key differs, or when both differ. A node that is in one menu only counts as 1. Write `count_changed_nodes_with_moves(old, new)`. When `tea` moves from one section to another together with its one child, the result is 1, while the base problem gives 4.

## Follow-ups

The source names none. All of these are mine.

1. A menu can be 20,000 levels deep. Does your code still work?
2. Most updates change two or three items in a large menu. How do you avoid comparing everything each time?
3. How would you apply the changes to the stored menu safely?
4. In the repeated-keys variant, is the count the smallest one possible?
5. Each node now has several fields, such as a price and an availability flag. How should the count work?
6. How would you test this beyond a few examples?

## Assumptions

1. **Removed and added nodes:** Each node counts as 1, and this includes every node below it. The source states this rule.
2. **Different keys at the same place:** They do not match. This counts as one removal plus one addition, together with everything below both nodes. The same rule holds for the roots.
3. **Position:** The source ties it to the parent. I read it as the whole chain of parents up to the root, so a node below a moved node has moved too. The order of the children does not matter.
4. **Moved nodes:** A node that moved to another parent counts as removed and added. The source states this rule. So do all the nodes below it, because each one has no match either.
5. **Values:** They are compared with Python's `==`. The values `5` and `5.0` are equal, and `5` and `"5"` differ. A node whose value is `None` is still a node.
6. **Keys:** A key is a non-empty string, and upper and lower case differ. Any other key raises `ValueError`.
7. **Bad menus:** A repeated key among the children of one node raises `ValueError` in the base problem and in variant 1. In variant 4, a key that appears twice anywhere in one menu raises it. A menu that reaches the same node object twice is not a tree, so it raises `ValueError` too. So does anything that is not a `MenuNode`. The check covers the whole menu, including the parts without a match. The `children` field is always a list.
8. **Order of the change list:** A node comes before everything below it. Below a matched pair, the children of the old node come first in their old order, and then the added children come in their new order. If the roots do not match, all the removals come before all the additions. A missing old or new value is `None`.
9. **Empty menu:** `None` is a menu with no nodes, so the result is the size of the other menu.
10. **Inputs:** The function does not modify either menu.
