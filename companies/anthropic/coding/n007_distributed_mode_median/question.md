# n007: Global mode and median over 10 bandwidth-limited nodes

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** Software Engineer, ML Engineer, Infrastructure Engineer | **Level:** not given | **Round:** phone screen and onsite coding, 55 minutes, coding question 4 | **Reported month:** Sep 2026 | **Difficulty:** hard | **Frequency:** medium | **Mentions:** 7

**Source:** a reported Anthropic interview (Sep 2026). The full question page was available. It gives the task, strategy notes and follow-ups, but it shows no examples, no function signatures and no input format.

## Problem

Ten nodes each hold one part of a large set of numbers, and no element is stored twice across nodes. Every node runs your code at the same time. Compute two results for the whole set:

1. **Mode:** the value that occurs most often across all nodes.
2. **Median:** the element in the middle of all the data, at the 50th percentile.

A node reads its own part at 10 bytes per second. Data between nodes moves at 1 byte per second. The data is large, so copying all of it to node 0 is not an acceptable answer. The report says that the grade depends on how you keep improving a working solution under these two speeds.

Each node has this interface. The four calls come from the source, and the bank added the two attributes and the details.

- `node.node_id` and `node.node_count` say who you are and how many nodes exist.
- `node.read(n)` returns the next 1 to `n` bytes of the local part, or `b""` at the end.
- `node.send(target, payload)` queues bytes for another node and does not wait for the receiver.
- `node.recv(source)` waits for the next payload from that node. Payloads from one sender keep their order.
- `node.barrier()` waits until every node has called it.

Write these functions. The names are the bank's. Every node calls the same function, node 0 returns the answer, and all other nodes return `None`.

- `read_counts(node, chunk_bytes=65536)` returns `{value: local count}` for the node's own part.
- `first_mode(node, counts)` is your first working mode, in which every node sends its counts to node 0.
- `global_mode(node, counts)` returns the same answer and must take less than a third of the network time of `first_mode` when each node has about 1,000 different values.
- `global_median(node, counts)` returns the median. Its network time must stay under 1,000 seconds for 32-bit values, even when the data grows.
- `mode_and_median(node)` reads the part once and returns both answers.

Also write down the cost model as code:

- `node_seconds(bytes_read, bytes_sent, bytes_received)` returns how long one node is busy.
- `predicted_mode_seconds(node_count, shard_bytes, distinct_values, entry_bytes)` returns the predicted seconds for copying all raw data to node 0, for `first_mode` and for your `global_mode`, in that order. Each node holds `shard_bytes` of data and `distinct_values` different values, and one (value, count) entry takes `entry_bytes`. The tests allow a small error in the third figure, because designs differ.

## Examples

The source shows no examples. All of these are mine.

| Data on each node | Mode | Median |
|---|---|---|
| `[5, 5, 1]`, `[5, 2, 2]`, `[2, 9, 2]` | `2` | `2` |
| `[1, 1, 1, 7, 7]`, `[2, 2, 2, 7, 7]`, `[3, 3, 3, 7, 7]` | `7` | `3` |
| `[4, 8]`, `[8, 4]` | `4` (tie) | `4` (even count) |
| `[]`, `[-3]`, `[]`, `[-3, 10, 11]` | `-3` | `-3` |

A node that reads 100 bytes, sends 7 and receives 5 is busy for `100 / 10 + 7 + 5 = 22.0` seconds.

## Constraints

- The source fixes 10 nodes, 10 bytes per second for reads and 1 byte per second between nodes. The code should work for any node count of at least 1.
- The source gives no data size beyond "too large to copy to one node".
- For practice, each value is a signed 32-bit little-endian integer, so it takes 4 bytes in the local part.
- One read can end in the middle of a value.

## Variants

The first three come from the source. The bank added the last three to make the source's discussion points codeable.

1. **Small performance screen:** There are 10 nodes and 1,000 elements in total. Discuss how a tree or a ring for group communication changes the traffic, and how uniform or skewed data changes it. The median is discussed but not coded.
2. **Smaller harness:** Only `send(worker_id, data)` and a blocking `recv()` exist, together with your `worker_id` and a constant `WORKER_NUM`, which is usually 10. `recv()` returns data from any sender. Write `mode_with_plain_recv(worker_id, worker_num, values, send, recv)`.
3. **Mode only:** The task stops after the mode. The smaller harness is usually used for this form.
4. **Few dominant values:** Write `skewed_mode(node, counts, summary_size=256)` for data in which a few values make up most of the elements but many rare values exist. `summary_size` may change the cost and must not change the answer.
5. **Uneven nodes:** Write `uneven_mode(node, counts)` for the case in which one node holds most of the data.
6. **Approximate median:** Write `median_interval(node, counts, max_width)`, which returns `(lo, hi)` around the median with `hi - lo <= max_width`. A wider interval must not cost more network time.

## Follow-ups

1. One node holds 90% of the data. Discuss work stealing and moving data between nodes.
2. The values are floats and the median must be exact. The source expects a fallback that sorts and merges real elements under a stated bandwidth budget. Write `float_median(node, values, element_budget=0)`, where the budget limits the bytes spent on sending elements.
3. The interviewer asks you to write down a bandwidth model. Check in the editor that each strategy finishes inside it.
4. The first solution sometimes wins on a small test input. Explain why, and say when the improved version wins.
5. Can each node send only its few most frequent values? Say whether that is exact.
6. What would you do when the range of values is huge and an approximate median is enough?

## Assumptions

- **Median of an even count:** The source does not define it. The bank returns the lower middle element, which has rank `ceil(N / 2)` counted from 1. The result is always an element of the data.
- **Mode tie:** The source gives no rule. The smallest value wins.
- **No data:** Node 0 returns `None`. Some nodes may be empty while others hold data.
- **Cost of a transfer:** The source does not say how links are measured. A payload of `L` bytes keeps the sender busy for `L` seconds and the receiver busy for `L` seconds. A node does one transfer at a time, and a transfer can use both ends at once. There is no fixed cost per message, and computing is free. The finish time is the latest clock over all nodes.
- **Memory:** One node can hold a table of its own different values and counts. It cannot reread its data for free.
- **Buffering:** `send` never blocks on the receiver.
- **Bad input:** A value outside 32 bits, a count below 1, a part that ends inside a value, `chunk_bytes < 1`, `summary_size < 1`, a negative width or budget, NaN, or a worker id outside its range raises `ValueError`. `mode_with_plain_recv` does not check the range of its values, so the 32-bit rule does not apply to it.
- **Floats:** They are 64-bit, infinities are allowed, and `-0.0` counts as `0.0`.
- **Element budget:** It is a limit over all nodes together. Counts and control messages do not use it, and 0 forbids sending elements. The tests treat an exact fit as allowed.
- **Smaller harness:** `recv()` does not say who sent the data. Objects from one sender keep their order, and objects from different senders arrive in any order.
