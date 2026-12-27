# f026: Deep copy a linked list with random pointers

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE, and the trend guide ties it to an intern loop | **Level:** untagged | **Round:** phone screen and onsite coding | **Difficulty:** medium | **Reported:** Aug 2026 | **Mentions:** 1

**Source:** a reported Snowflake interview (Aug 2026). The full problem page was available. It holds the task, two examples and the limits, and it shows no solution and no follow-up. The answer is reused from the apple bank (p030) and adapted to the input format of this source.

## Problem

You get the head of a singly linked list. Each node holds an integer value and two links. The `next` link leads to the following node, or to null at the end. The `random` link leads to any node of the list, including the node itself, or to null.

Return the head of a deep copy of the list:

- Every node of the copy is a new node.
- The copy has the same values in the same order.
- If the random link of node `i` leads to node `j`, then the random link of copy `i` leads to copy `j`. A null link stays null.
- No link in the copy leads to an original node.

For testing, the source writes a list as an array with one entry `[val, randomIndex]` per node, in `next` order. The number `randomIndex` is the position of the random target, and -1 means null.

Write these functions:

- `copy_list(head)` returns the head of the copy. This is the question itself.
- `build_list(nodes)` builds a list from the array form and returns its head.
- `describe_list(head)` returns the array form of a list.
- `copy_array(nodes, copier=copy_list)` builds the list, copies it with `copier`, and returns the array form of the copy.

## Examples

The first two examples come from the source. The others are mine. The copy must have the same array form as the input.

| `nodes`, and also the expected output | From | What it covers |
|---|---|---|
| `[[7,-1],[13,0],[11,4],[10,2],[1,0]]` | source | It mixes a null link, backward links and a forward link. |
| `[[1,1],[2,1]]` | source | Two nodes share a target, and one node targets itself. |
| `[[3,-1],[3,0],[3,-1]]` | mine | Equal values belong to different nodes. |
| `[[5,0]]` | mine | The only node targets itself. |
| `[[5,-1]]` | mine | The only node has a null random link. |
| `[]` | mine | The list is empty, so the copy is null. |

An equal array form is not enough for a correct answer. A function that returns `head` would also produce it, so the tests check that every node is new.

## Constraints

- The number of nodes satisfies 0 <= n <= 1000.
- Each value is from -10^4 to 10^4.
- Each `randomIndex` is -1 or a valid position from 0 to n - 1.

## Variants

The source reports no variant. These three are mine.

1. **Small memory:** Write `copy_list_small_memory(head)`. It may use only O(1) extra space, not counting the new nodes. It may change the original during the call, but it must restore it before it returns.
2. **Read-only original:** Write `copy_list_read_only(head)`. It has the same O(1) space limit, and it may never write to an original node, not even for a moment. It may be slower.
3. **Any shape:** Write `copy_any_shape(head)`. The `next` links may form a cycle, and a random link may lead to a node that no `next` link reaches. Copy every node that is reachable from the head by either link.

## Follow-ups

The source reports no follow-up. These are mine. The trend guide says that follow-ups in mid-level phone screens often ask for a better complexity after the first working solution, so prepare the first one as code.

1. Can you reduce the extra space to O(1)?
2. If you changed the original on the way, how do you show that every node is back in its first state?
3. How would you test that the copy is really deep and that the original is unchanged?
4. What if other threads read the list while you copy it?
5. What if creating a node fails halfway through the small-memory version?
6. Can you use `copy.deepcopy` from the Python library?

## Assumptions

- **Interface:** The source shows only the array form and gives no signature. I assume that the function takes the head node and returns the head of the copy.
- **Original list:** The source asks for an independent clone and does not say whether the input may change. I require that the original is exactly as it was when the function returns.
- **Identity:** Two nodes are the same only when they are the same object. Values may repeat.
- **Empty list:** The copy of `None` is `None`, and its array form is `[]`.
- **Limits:** The size and value limits are not enforced, and larger lists also work.
- **Random target:** In the base problem it is null or a node of the same list. `copy_list`, `copy_list_read_only` and `describe_list` raise `ValueError` when it is a node outside the list.
- **End of the list:** In the base problem the `next` links end at null. `copy_list` and `describe_list` raise `ValueError` on a cycle.
- **Unchecked input:** `copy_list_small_memory` checks neither of these two rules, and `copy_list_read_only` does not check for a cycle. The caller must keep the rules.
- **Temporary changes:** `copy_list_small_memory` may change the original during the call, so assume that nobody else uses the list at that time.
- **Index base:** Positions count from 0, which follows from the limit in the source.
- **Array checks:** `build_list` raises `ValueError` when an entry does not hold exactly two numbers, when a number is not an integer, or when an index is outside -1 to n - 1. `True` and `False` are not accepted.
