# l039: Intersection node of two linked lists

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE | **Level:** untagged | **Round:** phone screen | **Reported month:** Sep 2026 | **Mentions:** 1

**Source:** a reported LinkedIn interview (Sep 2026). A trends report also names the question, but it gives only a title and keywords. The statement below comes from the source's own write-up of the problem (LeetCode 160). The candidate did not describe the second coding question, so the link between the report and this problem is likely but not stated. The source's hint and test case panels were closed, so their content is missing here.

## Problem

You receive the heads of two singly linked lists, `head_a` and `head_b`. Neither list contains a cycle. The lists may run into each other. From that point on they consist of the very same node objects, down to the last node.

Write `first_shared_node(head_a, head_b)`. It returns the first node that belongs to both lists, or `None` when they have no node in common.

Two nodes that hold equal values are still different nodes. Only the identity of a node counts.

## Examples

This example comes from the source:

```text
A: 4 -> 1 -> 8 -> 4 -> 5
B: 5 -> 6 -> 1 -> 8 -> 4 -> 5
The lists share the nodes 8 -> 4 -> 5, so the answer is the node with value 8.
```

Both lists also hold a 1 just before the 8. Those are two separate nodes, so neither of them is the answer.

These examples are mine:

```text
A: 1 -> 2 -> 3     B: 1 -> 2 -> 3, built from separate nodes   -> None
A: 7 -> 9          B: the same head node as A                  -> the node 7
A: 1 -> 2 -> 3     B starts at A's node 3                      -> the node 3
A: empty           B: 1 -> 2                                   -> None
```

## Constraints

The source gives these limits:

- The lists must not be modified.
- The time must be $O(m + n)$, where $m$ and $n$ are the list lengths.
- The extra space must be $O(1)$.
- Node values are between $-10^4$ and $10^4$.
- The total number of nodes is at most $3 \cdot 10^4$.

## Variants

The candidate reported no variants. The first one comes from the source's input format, and the other two are mine.

1. **Text input:** Implement `intersection_value_text(text)`. Line 1 holds the values that only list A has, line 2 holds the values that only list B has, and line 3 holds the values of the shared part. Values are separated by commas, and an empty line means that the part is empty. Return the value of the first shared node, or `-1` when there is none. The source example becomes `"4,1\n5,6,1\n8,4,5"`, and the answer is 8.
2. **Lists that may contain cycles:** Implement `first_shared_node_maybe_cyclic(head_a, head_b)`. Either list may now loop back into itself. Return the first node in the order of list A that can also be reached from `head_b`, or `None`. The limits on time, space and modification still hold.
3. **Many lists:** Implement `first_node_shared_by_all(heads)`. It takes one or more heads of acyclic lists and returns the first node that belongs to every list, or `None`.

## Follow-ups

The source shows no follow-ups. These are mine.

1. How would you solve it if extra memory were allowed, and when would you prefer that version?
2. Does the loop end when the lists share nothing, and why?
3. Which clue tells you quickly that two acyclic lists share a node, before you find the first one?
4. What goes wrong in the base solution when a list contains a cycle?
5. How is this related to the lowest common ancestor of two tree nodes that have parent pointers?
6. Another thread may append to or change the lists while you read them. What do you do?

## Assumptions

- **Return value:** The function returns the node object itself. Only the text variant returns a value.
- **Empty lists:** A head may be `None`, which means an empty list. An empty list shares no node with anything.
- **Same head:** When both heads are the same node, that node is the answer.
- **One list inside the other:** When `head_b` is a node inside list A, the answer is `head_b`. The same holds with the roles swapped.
- **Bad head:** A head that is neither a `Node` nor `None` raises `ValueError`.
- **Cycles in the base problem:** The caller promises that there are none, and the function does not check. Variant 2 handles them.
- **Cycles in variant 2:** Two lists can enter one cycle at two different nodes. The order of list A then decides, so swapping the arguments can change the answer.
- **Many lists:** One head alone returns that head. An empty collection of heads raises `ValueError`.
- **Text lines:** Missing lines at the end count as empty, because tools often strip trailing newlines. A fourth line that is not blank raises `ValueError`. Blanks around a value are ignored.
- **Text values:** A value is an optional minus sign followed by ASCII digits. Anything else, an empty item such as in `1,,2`, a value outside the limits, or more than $3 \cdot 10^4$ values in total raises `ValueError`.
- **Ambiguous -1:** The text variant returns `-1` both for no shared node and for a shared node with value -1. The source defines the output this way, so I keep it.
