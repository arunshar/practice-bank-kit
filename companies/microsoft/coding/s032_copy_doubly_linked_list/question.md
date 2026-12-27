# s032: Deep copy of a doubly linked list with special pointers

**Metadata:** kind coding | topic trees, tries and linked lists | difficulty medium | roles SWE | level not stated | round onsite coding, 60 minutes | reported Oct 2026 | mentions 1

**Source:** a reported Microsoft interview (Oct 2026). The source gives the rules in four points. It shows no examples, no size limits and no method names for the list class. Its answers to the follow-ups were not available, so the answers in this entry are mine.

## Problem

You have a doubly linked list. Each node holds four things:

- `value` is the data.
- `left` leads to the previous node, or is null at the front.
- `right` leads to the next node, or is null at the back.
- `special` leads to any node of the same list, or is null. It may lead to the node itself.

Return a deep copy of the list. The copy has the same values in the same order, and each special pointer leads to the matching position. Every `left`, `right` and `special` pointer in the copy must lead to a node of the copy. None of them may lead back into the input list.

The interviewer adds three rules:

- Write your own `Node` class.
- Write your own `LinkedList` class that owns the nodes. A ready-made linked list from the language library is not allowed.
- Do not add a field to `Node`, such as an index, to make the copy easier. Any extra bookkeeping belongs inside the copy function.

The source fixes no method names, so this entry uses these:

- `Node(value, left=None, right=None, special=None)` is one node.
- `LinkedList()` is an empty list with `head` and `tail`. Its `append(value)` adds a node at the back and returns that node. Iterating over the list gives its nodes from front to back.
- `clone_list(source)` returns the deep copy as a new `LinkedList`.
- `build_list(values, special_indices)` builds a list from two arrays.
- `describe_list(linked)` returns the pair `(values, special_indices)`.
- `is_independent(original, copy)` returns whether the copy is free of nodes from the original. The source advises writing a check like this one.

## Examples

The source shows no examples, so all of these are mine. Each list is written as its values and its special indices. An index is the 0-based position of the special target, and -1 means null. The copy must describe itself with the same two arrays.

| Values | Special indices | What it covers |
|---|---|---|
| `[10, 20, 30, 40]` | `[2, -1, 0, 3]` | It mixes a forward pointer, a null, a backward pointer and a pointer to itself. |
| `[1, 2]` | `[1, 1]` | Two nodes share one target. |
| `[7, 7, 7]` | `[-1, 0, 1]` | Equal values belong to different nodes. |
| `[5]` | `[0]` | The only node leads to itself. |
| `[5]` | `[-1]` | The only node has a null special pointer. |
| `[]` | `[]` | The list is empty, so the copy is an empty list. |

## Constraints

- The source states no limit on the number of nodes. This entry tests lists of 50,000 nodes.
- `Node` has exactly the four fields above.
- The input list is unchanged when the function returns.

## Variants

The source lists no variants. This one is mine, because it is a common next step for this family of problems.

1. **Small memory:** Write `clone_list_small_memory(source)`. Apart from the returned list, its extra memory may not grow with the number of nodes. It may change the input for a short time, but the input must be exactly as before when the function returns or raises an error.

## Follow-ups

1. **From the source:** Can you do it without changing the definition of `Node`?
2. **From the source:** Are the copy's `left` and `right` pointers fully independent of the input list?
3. **Mine:** How would you prove in a test that the copy shares nothing with the input?
4. **Mine:** Can the extra memory be constant?
5. **Mine:** Why not call the library's general deep copy function?
6. **Mine:** What changes when other threads use the list during the copy?

## Assumptions

- **Identity:** Two nodes are the same only when they are the same object. Values may repeat.
- **Values:** A value may be any object. The copy holds the same value object, so a mutable value would be shared. The source speaks only about pointers.
- **Empty list:** The copy of an empty list is a new empty `LinkedList`.
- **Special target:** It is null or a node of the same list, including the node itself. `clone_list` and `describe_list` raise `ValueError` when it is a node outside the list.
- **Broken links:** Each node's `left` must be the node before it, the first `left` must be null, and `tail` must be the last node. `clone_list`, `clone_list_small_memory` and `describe_list` raise `ValueError` otherwise. A cycle breaks this rule, so it also raises `ValueError`.
- **Unchecked input:** `clone_list_small_memory` does not check that special targets are inside the list. The caller must keep that rule.
- **Temporary changes:** Nobody else uses the input while `clone_list_small_memory` runs. `clone_list` never writes to the input.
- **Array checks:** `build_list` raises `ValueError` when the lengths differ, when an index is not an integer, or when an index is outside -1 to n - 1. `True` and `False` are not accepted as indices.
- **Independence check:** `is_independent` looks at every node that can be reached from the copy's `head` and `tail` by any pointer. Two empty lists are independent. A non-empty list is not independent of itself.
