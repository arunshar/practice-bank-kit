# p125: First shared node of two linked lists

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Difficulty:** easy | **Reported:** Mar 2026 | **Mentions:** 1 (the page calls it a single report)

**Source:** a reported Apple interview (Mar 2026). The full question page was read. It gives the task, the test format, three examples and the limits. The answer starts from the linkedin bank (l039).

## Problem

Two singly linked lists start at `head_a` and `head_b`, and they may run into each other. From that point on they consist of the very same node objects, down to the last node.

Write `first_shared_node(head_a, head_b)`. It returns the first node that belongs to both lists, or `None` when they have no node in common. In this bank the node type is `Node(value, next=None)`.

Two nodes that hold equal values are still different nodes. Only the identity of a node counts.

**Test format:** The source describes a test case with four parts: `list_a`, `list_b`, `skip_a` and `skip_b`. The two lists hold node values. After `skip_a` nodes of A and `skip_b` nodes of B, both lists continue with the same node objects. Two skip counts of -1 mean that the lists stay separate. The test code builds the lists in this way and then calls your function. The printed answer is the value of the node that you return.

## Examples

These examples come from the source.

| `list_a` | `list_b` | `skip_a` | `skip_b` | Answer |
|---|---|---|---|---|
| `[4, 1, 8, 4, 5]` | `[5, 6, 1, 8, 4, 5]` | 2 | 3 | the node with value 8, which starts the shared part 8, 4, 5 |
| `[1, 9, 1, 2, 4]` | `[3, 2, 4]` | 3 | 1 | the node with value 2, which starts the shared part 2, 4 |
| `[2, 6, 4]` | `[1, 5]` | -1 | -1 | `None` |

In the first example, both lists also hold a 1 just before the 8. Those are two separate nodes, so neither of them is the answer.

These examples are mine.

| `list_a` | `list_b` | `skip_a` | `skip_b` | Answer |
|---|---|---|---|---|
| `[1, 2, 3]` | `[1, 2, 3]` | -1 | -1 | `None`, because equal values are not shared nodes |
| `[7, 9]` | `[7, 9]` | 0 | 0 | the node with value 7, which is the head of both lists |
| `[1, 2, 3]` | `[3]` | 2 | 0 | the node with value 3, which is the head of B |
| `[]` | `[1, 2]` | -1 | -1 | `None` |

## Constraints

These limits come from the source.

- Each list has 0 to $3 \cdot 10^4$ nodes.
- Node values are between 1 and $10^5$.
- `skip_a` is between 0 and the length of A, or it is -1. The same holds for `skip_b` and B.

The source sets no limit on time or memory. This bank adds these targets, which are the usual ones for this problem.

- The time is $O(m + n)$, where $m$ and $n$ are the list lengths.
- The extra space is $O(1)$.
- The function does not modify the lists.

## Variants

The first variant writes the source's test format as code. The other two are the bank's own practice variants.

1. **Build the test case:** Implement `build_lists(list_a, list_b, skip_a, skip_b)`, which returns the two heads. Then implement `intersection_value(list_a, list_b, skip_a, skip_b)`, which returns the value of the first shared node or `None`.
2. **Lists that may contain cycles:** Implement `first_shared_node_maybe_cyclic(head_a, head_b)`. Either list may now loop back into itself. Return the first node in the order of list A that can also be reached from `head_b`, or `None`. The targets for time, space and modification still hold.
3. **Many lists:** Implement `first_node_shared_by_all(heads)`. It takes one or more heads of acyclic lists and returns the first node that belongs to every list, or `None`.

## Follow-ups

The source shows no follow-ups. These are mine.

1. How would you solve it if extra memory were allowed, and when would you prefer that version?
2. Does your loop end when the lists share nothing, and why?
3. Which clue tells you quickly that two acyclic lists share a node, before you find the first one?
4. What goes wrong in the base solution when a list contains a cycle?
5. How is this related to the lowest common ancestor of two tree nodes that have parent pointers?
6. Another thread may append to or change the lists while you read them. What do you do?

## Assumptions

- **Return value:** `first_shared_node` returns the node object itself. Only `intersection_value` returns a value.
- **Cycles in the base problem:** The source does not mention cycles, and its test format cannot build one. The caller promises that there are none, and the function does not check. Variant 2 handles them.
- **Empty lists:** A head may be `None`, which means an empty list. An empty list shares no node with anything.
- **Same head:** When both heads are the same node, that node is the answer.
- **One list inside the other:** When `head_b` is a node inside list A, the answer is `head_b`. The same holds with the roles swapped.
- **Bad head:** A head that is neither a `Node` nor `None` raises `ValueError`.
- **Test cases that do not fit:** `build_lists` raises `ValueError` for a skip count outside the allowed range or of a wrong type. It does the same when only one skip count is -1, and when the values after the skips differ.
- **Empty shared part:** When both skip counts equal the list lengths, no node is shared and the answer is `None`.
- **Sizes and values:** The code does not enforce the length limit or the value range.
- **Cycles in variant 2:** Two lists can enter one cycle at two different nodes. The order of list A then decides, so swapping the arguments can change the answer.
- **Many lists:** One head alone returns that head. An empty collection of heads raises `ValueError`.
