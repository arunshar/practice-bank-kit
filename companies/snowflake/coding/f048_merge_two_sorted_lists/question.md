# f048: Merge two sorted lists

**Metadata:** kind: coding | topic: trees, tries and linked lists | roles: SWE | level: not stated | round: not stated | reported: month not stated | mentions: 1 | difficulty: easy

**Source:** a reported Snowflake interview. Only a listing entry was available. It gives the title and one line, which says that the input is the heads of two sorted linked lists. The task itself follows from the title. The source shows no full statement, no limits and no examples, so the rest of the text follows the standard form of the problem. The answer is reused from the Citadel bank (c047).

## Problem

You receive the heads of two singly linked lists. Each node holds an integer `value` and a `next` link, and the values in each list never decrease from head to tail. Either list may be empty, and an empty list is `None`.

Join the two lists into one list whose values never decrease, and return its head. The result must consist of the original nodes, so you may change `next` links but you may not create new list nodes for the result. If both lists are empty, return `None`.

The signature is `merge_lists(first, second)`, and the node type is `ListNode(value, next=None)`.

## Examples

All of these examples are mine, because the source shows none.

**Example 1:**

```text
first  = 1 -> 3 -> 5
second = 2 -> 3 -> 8 -> 9
result = 1 -> 2 -> 3 -> 3 -> 5 -> 8 -> 9
```

The first 3 in the result is the node from `first`.

**Example 2:**

```text
first  = (empty)
second = 0
result = 0
```

**Example 3:**

```text
first  = 7 -> 8
second = -2 -> -2 -> 4
result = -2 -> -2 -> 4 -> 7 -> 8
```

**Example 4:**

```text
first  = (empty)
second = (empty)
result = (empty)
```

## Constraints

The source states no limits. These are my choices for practice.

- Each list has between 0 and 100,000 nodes.
- Values are integers and may be negative or repeated.
- Aim for time linear in the total number of nodes and for constant extra memory.

## Variants

The source reports no variants. These four are mine, for practice.

1. **Keep the inputs intact:** `merge_lists_copy(first, second)` returns a merged list made of new nodes. Both input lists stay exactly as they were.
2. **Each value once:** `merge_lists_distinct(first, second)` reuses the original nodes, but every value appears exactly once in the result. For `1 -> 1 -> 2` and `2 -> 3`, the result is `1 -> 2 -> 3`.
3. **Plain arrays:** An interviewer may ask for the same task on arrays. `merge_arrays(first, second)` returns a new sorted Python list and leaves the inputs unchanged. For `[1, 4]` and `[2, 4, 6]`, the result is `[1, 2, 4, 4, 6]`.
4. **Array with spare room:** `merge_into(target, count, extra)` changes `target` and returns `None`. The first `count` entries of `target` are sorted, and the other `len(extra)` entries are free space with arbitrary content. Afterwards `target` holds all the real values in order. For `target = [2, 5, 0, 0]`, `count = 2` and `extra = [1, 5]`, `target` becomes `[1, 2, 5, 5]`.

## Follow-ups

The source reports no follow-ups. These are mine, and they are common next questions for this problem.

1. Would you write this with recursion in production?
2. What changes if both lists are sorted in descending order?
3. How would you merge k lists?
4. One input has 10 values and the other has 10 million. Can you do better, for linked lists and for arrays?
5. How would you handle the case where the two lists share nodes?
6. What happens if another thread reads one of the lists during the merge?

## Assumptions

- **Task:** The source line describes only the input. I take the task from the title, so the result is one sorted list with every node of both inputs.
- **List type:** The source says linked lists, and I take them as singly linked. Variants 3 and 4 cover arrays.
- **Reusing nodes:** The source does not say whether new nodes are allowed. The base problem reuses the original nodes, and variant 1 builds new ones.
- **Order:** "Sorted" means that values never decrease, so repeated values are legal.
- **Ties:** When two values are equal, the ones from `first` come before the ones from `second`. Nodes from the same list keep their relative order.
- **Ownership:** `merge_lists` and `merge_lists_distinct` take over both inputs. The caller must use only the returned head afterwards.
- **Empty input:** An empty list is `None`. If one list is empty, `merge_lists` returns the head of the other list.
- **Bad order:** Every function raises `ValueError` when an input is not sorted. The inputs are unchanged in that case.
- **Shared nodes:** `merge_lists` and `merge_lists_distinct` raise `ValueError` when the two lists have a node in common, which includes passing the same nonempty list twice. The inputs are unchanged in that case. `merge_lists_copy` accepts shared nodes.
- **Cycles:** Each list ends in `None`. A list that loops back on itself is outside the contract, and the code does not detect it.
- **Distinct variant:** The node that survives for each value is the one that comes first under the tie rule. The `next` links of the dropped nodes are unspecified.
- **Spare room:** `merge_into` raises `ValueError` when `count` is negative or when `len(target)` differs from `count + len(extra)`. `target` is unchanged in that case. `extra` is a separate list and is never changed.
