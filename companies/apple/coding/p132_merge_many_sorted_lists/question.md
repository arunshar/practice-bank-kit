# p132: Merge many sorted linked lists into one

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Difficulty:** medium | **Reported:** Apr 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Apr 2026). The question page gives a full statement and labels the frequency as a single report. It shows no function name, no variant and no follow-up. The answer is reused from the snowflake bank (f051).

## Problem

You receive an array `lists` with the heads of `k` singly linked lists. Each list is in ascending order. An empty list is `None`, and the array itself may be empty.

Merge all the lists into one linked list in ascending order, and return its head. If there are no nodes at all, return `None`.

In this bank the signature is `merge_lists(lists)`, and the node type is `ListNode(value, next=None)`. Three rules are mine, because the source leaves them open:

- The result must consist of the original nodes. You may change `next` links, but you may not create new list nodes for the result.
- When values are equal, nodes from the list with the smaller position in `lists` come first.
- Nodes of the same list keep their order.

## Examples

Examples 1 to 3 come from the source. Examples 4 and 5 are mine. An inner array shows the values of one linked list.

| Example | `lists` | Result |
|---|---|---|
| 1 | [[1, 4, 5], [1, 3, 4], [2, 6]] | [1, 1, 2, 3, 4, 4, 5, 6] |
| 2 | [] | [] |
| 3 | [[]] | [] |
| 4 | [[2, 5, 9], [1, 5], [], [3, 4, 10]] | [1, 2, 3, 4, 5, 5, 9, 10] |
| 5 | [[0], [-3, 0], [-3]] | [-3, -3, 0, 0] |

In example 1, the first 1 and the first 4 are nodes from list 0. In example 5, the first -3 comes from list 1, and the first 0 comes from list 0.

## Constraints

These limits come from the source. Let N be the total number of nodes.

- `k` is the length of `lists`, and 0 <= k <= 10^4.
- Each list has between 0 and 500 nodes.
- -10^4 <= value <= 10^4.
- Each list is in ascending order.
- N is at most 10^4.

My practice goal is harder. The tests also use N = 200,000, with up to 100,000 nodes in one list.

## Variants

The source shows none. These three are mine, for practice.

1. **Small working memory:** `merge_lists_small_memory(lists)` returns the same list as `merge_lists`. Here `lists` is a Python list, and you may overwrite its entries. Apart from that array, the merge may use only a fixed number of variables. Input checks do not count toward this limit.
2. **Keep the inputs intact:** `merge_lists_copy(lists)` returns a merged list made of new nodes. The input lists and the array stay exactly as they were.
3. **Sorted sources that are read lazily:** `iter_merged(sources)` takes any iterables of integers in ascending order, such as arrays, generators or file readers. It returns an iterator over all values in ascending order. A source may be endless. At any moment, the iterator holds at most one value per source that it has read and not yet returned. For `[[1, 4], [], [2, 4, 6]]`, it produces `1, 2, 4, 4, 6`.

## Follow-ups

The source shows none. These are mine.

1. What happens to the running time if you merge the lists one after another into a growing result?
2. The caller needs only the first n values. What changes?
3. The data is 1 TB on disk, and you have 10 GB of memory. How do you sort it?
4. One list holds almost all the nodes, and the others are tiny. What do you change?
5. How would you use several CPU cores?
6. How would you return each value only once?
7. What changes if the lists are in descending order?
8. The values lie between -10^4 and 10^4. Can you use that?

## Assumptions

- **Order:** "Ascending order" means that values never decrease, so repeated values are legal. Example 1 repeats values across lists.
- **Ties:** Equal values are ordered by the position of their list in `lists`, then by their position in the list. `iter_merged` uses the same rule for sources.
- **Ownership:** `merge_lists` and `merge_lists_small_memory` take over all the nodes. The caller must use only the returned head afterwards. `merge_lists` does not change the array `lists`.
- **Array after the small-memory version:** The entries of `lists` are unspecified after `merge_lists_small_memory` returns.
- **Empty input:** An empty array and an array of empty lists both give `None`. Empty lists between other lists are skipped.
- **Bad order:** Every linked-list function raises `ValueError` when a list is not sorted. The nodes and the array are unchanged in that case.
- **Shared nodes:** `merge_lists` and `merge_lists_small_memory` raise `ValueError` when two lists have a node in common, which includes the same nonempty list passed twice. The nodes and the array are unchanged in that case. `merge_lists_copy` accepts shared nodes.
- **Cycles:** Each list ends in `None`. A list that loops back on itself is outside the contract, and the code does not detect it.
- **Limits:** The code does not reject input beyond the limits above.
- **Errors in `iter_merged`:** It raises `ValueError` when it reads a value below the previous value of the same source. Some output may already have been returned by then. It also raises `ValueError` when one iterator object is passed twice. Both errors appear while the result is being read. Passing the same array twice is fine.
