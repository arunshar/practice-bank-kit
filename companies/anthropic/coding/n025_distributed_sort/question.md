# n025: Sort a dataset that is spread across many nodes

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** not given | **Level:** not given | **Round:** not given, listed under general coding | **Reported month:** Sep 2026 | **Difficulty:** not given | **Mentions:** 1

**Source:** a reported Anthropic interview (Sep 2026). Only a title and two keywords (distributed, sorting) were available. The problem below is the standard form of that title. The interface, the function names, the limits, the examples, the variants and the follow-ups are all the bank's. The source also says that the onsite for infrastructure and performance roles can have a distributed coding round. This question may belong there, but the source does not say so.

## Problem

A large dataset is split across `p` nodes, and each node holds one part, called a shard. The whole dataset does not fit on one node. Every node runs your code at the same time.

Rearrange the data so that all of these hold at the end:

- Each node holds a sorted shard.
- Every value on node `i` is at most every value on node `i + 1`.
- The final shards together hold exactly the original values, with duplicates kept.
- The shards have similar sizes, and little data crosses the network.

Each node has this interface:

- `node.node_id` is a number from 0 to `node_count - 1`, and `node.node_count` is the number of nodes.
- `node.send(target, payload)` queues a list for another node and does not wait for the receiver. A node may not send to itself.
- `node.recv(source)` waits for the next list from that node. Lists from one sender keep their order.

Write these two functions. Each node calls the same function with its own shard, and each node returns its own final shard as a list.

- `gather_sort(node, values)` is the simple version. Node 0 collects everything, sorts it and hands out the shards. The final sizes differ by at most one, and the first nodes get the extra values.
- `distributed_sort(node, values)` never collects the data in one place. It must meet the limits under Constraints.

## Examples

The source shows no examples. All of these are mine. Each row uses three nodes, and the last column is the result of `gather_sort`. `distributed_sort` may cut the same sorted order at other places.

| Start | Sorted order | Shards after `gather_sort` |
|---|---|---|
| `[9, 1, 5]`, `[4, 8, 2]`, `[7, 3, 6]` | 1 to 9 | `[1, 2, 3]`, `[4, 5, 6]`, `[7, 8, 9]` |
| `[5, 5, 5, 5]`, `[5]`, `[5, 1]` | one 1, then six 5s | `[1, 5, 5]`, `[5, 5]`, `[5, 5]` |
| `[]`, `[2, -7]`, `[]` | -7, 2 | `[-7]`, `[2]`, `[]` |

## Constraints

Let `N` be the number of values over all nodes. The source gives no sizes, so these limits are mine.

- The code should work for any `p >= 1`, for empty shards and for shards of very different sizes.
- `distributed_sort` leaves at most `1.5 * N / p + 1` values on any node, for every input. This includes data in which all values are equal.
- The cost of a message is the number of values and numbers inside its list, and nested ones count too.
- With 10 nodes, 40,000 values and equal starting shards, no node may send and receive more than `0.35 * N` in total. All messages together must stay under `1.2 * N`.

## Variants

The source shows none. The bank added all four.

1. **Exact sizes:** Write `exact_sort(node, values)`. The final sizes differ by at most one, and the first nodes get the extra values. The network limits are `0.4 * N` for one node and `1.5 * N` for all messages.
2. **Records with a key:** Write `sort_records(node, records, key)`. It sorts whole records by `key(record)` with the size limit of `distributed_sort`. Records with equal keys keep their starting order, first by node and then by position in the shard.
3. **Check the result:** Write `is_globally_sorted(node, shard)`. Every node returns the same answer, which is `True` when the shards are in the required order. Each node other than node 0 may send and receive at most 10 values. Empty shards may appear anywhere.
4. **A shard larger than memory:** Write `external_sort(values, memory_items, folder=None)`. It returns an iterator over the sorted integers and never holds many more than `memory_items` of them in memory. It may use temporary files inside `folder`, and it removes them when the iterator is finished or closed.

## Follow-ups

The source shows none. These are the ones to expect.

1. How much data must cross the network, and how close is your solution?
2. Half of the values are the same number. What happens to your shard sizes?
3. What changes for 1,000 or 10,000 nodes?
4. One node is slow, or a node fails in the middle. What do you do?
5. `send` blocks until the receiver is ready. Does your code still finish?
6. `recv()` returns a message from any sender and does not say who sent it. What changes?
7. How do you check that no value was lost or duplicated, without collecting the data?
8. Reading the local disk is 10 times faster than the network. Where does the time go?
9. When is the simple version the right choice?

## Assumptions

- **Values:** The type is not given. Any values that compare with `<` work, and the tests use integers, floats and strings. NaN has no place in an order, so the node that holds it raises `ValueError`.
- **Equal values:** They may lie on both sides of a node boundary, because the rule says "at most".
- **Balance:** The source says nothing about sizes. The base allows 1.5 times the average plus one, and Variant 1 asks for exact sizes.
- **Few values:** When `N < p`, some nodes end with an empty list. When there is no data, every node returns `[]`.
- **Memory:** One shard, both before and after the sort, fits on its node. Variant 4 drops this assumption for the local step.
- **Network:** Messages are reliable, and `send` has an unlimited queue. Bandwidth is the cost, and there is no fixed price per message.
- **Input lists:** The functions do not change the lists that they receive.
- **Failures:** No node fails. When one node raises an error, the harness stops the others.
- **Limits of Variant 4:** `memory_items < 2` raises `ValueError` at the call. A value that is not an integer raises `ValueError` when it is read.
