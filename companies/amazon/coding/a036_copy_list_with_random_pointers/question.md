# a036: Deep-copy a linked list with random pointers

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** not stated | **Round:** coding, 30 minutes (the stage is not stated) | **Reported:** month not stated | **Mentions:** 2 | **Difficulty:** medium

**Source:** a reported Amazon interview (month not stated). Only a two-sentence listing summary was available. The listing calls the question a variant of LeetCode 138, so the details below follow the standard form of that problem.

## Problem

You receive the head of a singly linked list. Each node holds three fields.

- `val` is the value of the node.
- `next` points to the following node, or is `None` at the end of the list.
- `random` points to any node of the same list, or is `None`. It may point backward, forward or to its own node, and several nodes may share one target.

Write `copy_random_list(head)`, which returns the head of a deep copy. The copy has one new node for each original node, in the same order and with the same values. If the `random` pointer of the node at position $i$ leads to the node at position $j$, then the same must hold in the copy. No pointer in the copy may lead to an original node, and the original list must be unchanged when the function returns.

## Examples

The source shows no examples. All three examples below are mine. Each list is written as pairs of (value, position of the random target), and positions start at 0.

| Input | Copy, in the same notation | What it shows |
|---|---|---|
| `[(5, 2), (8, 1), (5, 0), (2, None)]` | `[(5, 2), (8, 1), (5, 0), (2, None)]` | Values repeat, and node 1 points to itself. |
| `[(9, 0)]` | `[(9, 0)]` | The random pointer of the copy leads to the copy. |
| `[]` (the head is `None`) | `[]` (return `None`) | The list is empty. |

The notation looks the same for the input and the copy, but every node object in the copy is new.

## Constraints

- The running time must be $O(n)$ for $n$ nodes. The source states this limit.
- The source gives no limit on $n$, on the values or on extra memory.
- The code should handle a list of 200,000 nodes. This limit is mine.
- The source does not say whether the code is run. Be ready to check it by hand on a small list.

## Variants

The listing uses the word "variant" but does not describe any change from the public problem. The variants below are mine, and they are common extensions.

1. **Fixed extra memory:** Write `copy_random_list_low_memory(head)`. Apart from the new nodes, it may use only a fixed number of extra variables. It may change the input while it works, but it must restore the input before it returns.
2. **Pointers without the list rules:** Write `copy_reachable(start)`. The `next` pointers may now form a loop, and a `random` pointer may lead to a node outside the `next` chain. Copy every node that can be reached from `start` through either pointer.

## Follow-ups

The source lists no follow-ups. These are mine.

1. Which version would you ship, and what changes when other threads read the list during the copy?
2. How would you save such a list to a file and load it again? Write `to_pairs(head)` and `from_pairs(pairs)` with the notation of the examples.
3. How would you test that a copy is really deep?
4. What happens if the values are mutable objects?
5. Can you use `copy.deepcopy` from the Python library?

## Assumptions

1. **Which variant:** The page does not explain the change, so I solve the standard problem.
2. **Interface:** The input is the head node, and the output is the head of the copy. An empty list gives `None`.
3. **Equal values:** Values may repeat, so a value does not identify a node. Two nodes are the same only if they are the same object.
4. **Self pointers:** A node may be its own random target. Its copy then points to itself.
5. **Values:** The copy shares the value objects with the original. Only the nodes are duplicated.
6. **Malformed input:** `copy_random_list` raises `ValueError` if the `next` pointers form a loop, or if a random pointer leads to a node outside the list. The input stays unchanged in both cases.
7. **Low-memory version:** It also raises `ValueError` for a loop. The caller must guarantee that every random target is in the list, because this version does not check it.
8. **Position rule for `from_pairs`:** A position is `None` or an integer from 0 to $n-1$. A negative position, a position of $n$ or more, and a non-integer (including `True` and `False`) raise `ValueError`.
9. **Loops in `to_pairs`:** It raises `ValueError` for the same malformed lists as `copy_random_list`.
