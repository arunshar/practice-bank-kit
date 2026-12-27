# b070: Flatten a multilevel doubly linked list and skip empty nodes

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** not specified | **Round:** SWE onsite coding, together with the best tree path sum (b014) | **Reported month:** Jul 2026 | **Difficulty:** medium | **Mentions:** 1

**Source:** a reported ByteDance interview (Jul 2026). It is a single report. It names LeetCode 430 and one change, which is that empty nodes are left out while the nodes reachable through them stay. It also gives short notes and preparation advice. It has no example, limit, variant or interviewer follow-up. The full rules below follow the standard form of the problem, and I filled the gaps. The round had two problems, so budget your time for both.

## Problem

You receive the head of a doubly linked list. Each node has four fields: `val`, `prev`, `next` and `child`. The `child` field is `None`, or it points to the first node of another doubly linked list. Nodes in that list can have child lists too, so the list can have many levels.

Turn the whole structure into one flat doubly linked list. The child list of a node goes directly after that node and before the node that used to follow it. The same rule holds at every level.

Some nodes are empty, which means that their `val` is `None`. Leave every empty node out of the result. An empty node can still have a child list, and the nodes with values in that child list must stay, in the place where the empty node was.

Write `flatten(head)`, which returns the head of the flat list. Reuse the nodes that you receive. In the result, `prev` and `next` must agree everywhere, and every `child` must be `None`.

## Examples

The source gives no example, so all of these are mine. Curly braces after a node hold its child list, and `_` marks an empty node.

| Input | Output | What it covers |
|---|---|---|
| `1, 2{3, 4}, 5` | `1, 2, 3, 4, 5` | a child list goes after its parent |
| `1, 2{_, 3, _}, 4` | `1, 2, 3, 4` | empty nodes at both ends of a child list |
| `1, _{2, 3}, 4` | `1, 2, 3, 4` | an empty parent with a child list that stays |
| `_{_{1, 2}, 3}, 4` | `1, 2, 3, 4` | the head is empty, so the head changes |
| `_, _{_, _{_}}, _` | empty list, `None` | no node has a value |
| `0, _{0}, 1` | `0, 0, 1` | zero is a real value |
| `_, 1, 2` | `1, 2` | an empty head |
| `1, 2, _` | `1, 2` | an empty tail |
| `1, _, _{_}, _, 2` | `1, 2` | several empty nodes in a row |
| `1, _{2, 3{4}, _}, _{5{_, 6}}, 7` | `1, 2, 3, 4, 5, 6, 7` | three levels |

## Constraints

- The source gives no limits on the number of nodes, on the depth, or on the values.
- Aim for $O(n)$ time, where $n$ counts the nodes on all levels, including the empty ones. This goal is mine.
- The tests nest lists 50,000 levels deep.

## Variants

The source shows no variant. Variants 1 to 3 are mine. Variants 4 to 6 follow the preparation advice on the source.

1. **Keep every node:** This is the standard problem without the change. Write `flatten_keep_all(head)`. For `1, _{2, _}, 3` the result is `1, _, 2, _, 3`.
2. **Drop the whole subtree:** An empty node takes its child list away with it, at every depth. Write `flatten_drop_subtrees(head)`. For `1, _{2, 3{4}}, 5{_, 6}, 7` the result is `1, 5, 6, 7`.
3. **Do not change the input:** Produce the values in flattened order and leave every link as it was. Write `iter_values(head)`, which returns an iterator.
4. **Use a stack:** Return the same list as `flatten`, and keep the places to return to on a stack. Write `flatten_version_b(head)`.
5. **Use recursion:** Return the same list as `flatten`, with a function that calls itself for each child list. Write `flatten_version_c(head)`.
6. **Filter in a second pass:** First flatten every node, and then unlink the empty ones. Write `flatten_version_d(head)`. The result is the same as for `flatten`.

## Follow-ups

The source shows no interviewer follow-up. Follow-ups 1 to 6 are mine. Follow-ups 7 to 9 come from the notes and preparation advice on the source.

1. Can you use $O(1)$ extra space, and is the running time still linear?
2. What happens when the nesting is 50,000 levels deep?
3. What if "empty" means something else, such as an empty string or zero?
4. How do you protect the function from a broken input, such as a cycle or a child list with two parents? Write `check_multilevel(head)`, which returns the number of nodes or raises `ValueError`.
5. Can you undo the flattening?
6. Who frees the empty nodes in a language such as C++?
7. How do you check that `prev` and `next` mirror each other? Write `checked_values(head)`, which returns the values of a flat list from front to back, or raises `ValueError`.
8. Should you filter while you flatten, or in a second pass?
9. Which nodes can be empty? Ask this at the start, and say whether the answer changes your code.

## Assumptions

- **Empty value:** The source does not define it. I treat a node as empty when its `val` is `None`. The values `0`, `False` and `""` are real values. Every function that drops nodes takes an optional second argument, `is_empty`, which replaces this rule. The rule must accept every value in the list and must not raise.
- **Which nodes can be empty:** The source says that nested nodes carry the empty values. It does not say whether a top-level node can be empty. The functions drop empty nodes at any level, so they cover both readings.
- **Child of an empty node:** The source says that the nodes reachable through an empty node stay. I put the child list where the dropped node was. Variant 2 is the opposite rule, and it is mine.
- **Nothing left:** The result is `None` when the input is `None` or when every node is empty.
- **Repeats:** Equal values are separate nodes, and all of them stay.
- **In place:** The result uses the original node objects, and no node is created. The input structure is gone afterwards.
- **Dropped nodes:** In `flatten` and in variants 4 to 6, a dropped node ends with `prev`, `next` and `child` all set to `None`. In variant 2, a dropped node keeps `child`, so the removed list stays whole.
- **Recursion depth:** Variant 5 is meant for nesting of a few hundred levels. Python's default recursion limit is 1000. The other functions have no depth limit.
- **Checked list:** `checked_values` expects a flat list. It raises `ValueError` for a `prev` link that does not match, for a `child` link, and for a cycle.
- **Head argument:** The head must be the first node of its level. A head with a `prev` link raises `ValueError`, and nothing is changed. In `iter_values` the error comes when the first value is requested.
- **Sound input:** The flattening functions expect no cycle and no node that can be reached in two ways, and they do not check this. The function `check_multilevel` does.
- **Head of a child list:** Its `prev` is `None` in a sound input. The flattening functions do not read `prev` below the top head, so they also work when it points to the parent. The function `check_multilevel` rejects that form.
