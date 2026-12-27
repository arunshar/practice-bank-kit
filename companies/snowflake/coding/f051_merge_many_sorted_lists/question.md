# f051: Merge K sorted lists

**Metadata:** kind: coding | topic: heaps, top-k, intervals and sweep line | roles: SWE | level: not stated | round: not stated | reported: month not stated | mentions: 1 (single report) | difficulty: not visible

**Source:** a reported Snowflake interview. Only the title, some topic tags and a one-sentence summary were available. The summary says that the input is an array of k linked lists, each in ascending order. The task, signatures, examples, limits, variants and follow-ups below are mine, and they follow the standard form of this well-known problem.

## Problem

You receive an array `heads` with the heads of k singly linked lists. Each node holds an integer `value` and a `next` link. Inside each list, the values never decrease from head to tail. An empty list is `None`, and the array itself may be empty.

Join all the lists into one list whose values never decrease, and return its head. The result must consist of the original nodes. You may change `next` links, but you may not create new list nodes for the result. If there are no nodes at all, return `None`.

When values are equal, nodes from the list with the smaller position in `heads` come first. Nodes of the same list keep their order.

The signature is `merge_lists(heads)`, and the node type is `ListNode(value, next=None)`.

## Examples

All of these examples are mine, because the source shows none.

**Example 1:**

```text
heads  = [2 -> 5 -> 9,  1 -> 5,  (empty),  3 -> 4 -> 10]
result = 1 -> 2 -> 3 -> 4 -> 5 -> 5 -> 9 -> 10
```

The first 5 in the result is the node from list 0, and the second 5 is the node from list 1.

**Example 2:**

```text
heads  = []
result = (empty)
```

**Example 3:**

```text
heads  = [(empty), (empty)]
result = (empty)
```

**Example 4:**

```text
heads  = [0,  -3 -> 0,  -3]
result = -3 -> -3 -> 0 -> 0
```

The first -3 comes from list 1, and the first 0 comes from list 0.

## Constraints

The source states no limits. The standard form usually allows at most 10,000 lists and 10,000 nodes in total. I raised the node limit for practice. Let N be the total number of nodes.

- k is between 0 and 10,000.
- N is between 0 and 200,000. One list may hold all the nodes.
- Values are integers. They may be negative and may repeat.
- A solution that scans all k heads for each output node is too slow at these limits.

## Variants

The source reports no variants. These three are mine, for practice.

1. **Small working memory:** `merge_lists_small_memory(heads)` returns the same list as `merge_lists`. Here `heads` is a Python list, and you may overwrite its entries. Apart from that array, the merge may use only a fixed number of variables. Input checks do not count toward this limit.
2. **Keep the inputs intact:** `merge_lists_copy(heads)` returns a merged list made of new nodes. The input lists and the array stay exactly as they were.
3. **Sorted sources that are read lazily:** `iter_merged(sources)` takes any iterables of integers in ascending order, such as arrays, generators or file readers. It returns an iterator over all values in ascending order. A source may be endless. At any moment, the iterator holds at most one value per source that it has read and not yet returned. For `[[1, 4], [], [2, 4, 6]]`, it produces `1, 2, 4, 4, 6`.

## Follow-ups

The source reports no follow-ups. These are mine, and they are natural next questions for a data company.

1. What happens to the running time if you merge the lists one after another into a growing result?
2. The caller needs only the first n values, as in a query with a limit. What changes?
3. The data is 1 TB on disk, and you have 10 GB of memory. How do you sort it?
4. One list holds almost all the nodes, and the others are tiny. What do you change?
5. How would you use several CPU cores?
6. How would you return each value only once?
7. What changes if the lists are in descending order?

## Assumptions

- **Order:** "Sorted in ascending order" means that values never decrease, so repeated values are legal.
- **Ties:** Equal values are ordered by the position of their list in `heads`, then by their position in the list. `iter_merged` uses the same rule for sources.
- **Ownership:** `merge_lists` and `merge_lists_small_memory` take over all the nodes. The caller must use only the returned head afterwards. `merge_lists` does not change the array `heads`.
- **Array after the small-memory version:** The entries of `heads` are unspecified after `merge_lists_small_memory` returns.
- **Empty input:** An empty array and an array of empty lists both give `None`. Empty lists between other lists are skipped.
- **Bad order:** Every linked-list function raises `ValueError` when a list is not sorted. The nodes and the array are unchanged in that case.
- **Shared nodes:** `merge_lists` and `merge_lists_small_memory` raise `ValueError` when two lists have a node in common, which includes the same nonempty list passed twice. The nodes and the array are unchanged in that case. `merge_lists_copy` accepts shared nodes.
- **Cycles:** Each list ends in `None`. A list that loops back on itself is outside the contract, and the code does not detect it.
- **Errors in `iter_merged`:** It raises `ValueError` when it reads a value below the previous value of the same source. Some output may already have been returned by then. It also raises `ValueError` when one iterator object is passed twice. Both errors appear while the result is being read. Passing the same array twice is fine.
