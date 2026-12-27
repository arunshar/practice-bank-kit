# g114: Top K most frequent keys in large logs

**Metadata:** kind coding, topic heaps, top-k, intervals and sweep line, roles SWE and MLE, level L4 in one report and not stated in the others, round phone screen and onsite coding, difficulty medium, 45 minutes, frequency medium, reported Dec 2025 to Jul 2026 (last asked 19 Jul 2026), mentions 4.

**Source:** a reported Google interview question. The mention count of 4 is the number of related reports that the source lists. They are dated Dec 2025, Feb 2026 and Jul 2026 (two). It is not a count of separate confirmed reports. A second list in the same source shows 5 for this question, and this entry keeps 4.

## Problem

The input is either an integer array, or a log or chat stream. Each line of a log ties one key to an event. The key can be a user id, an IP address or a word.

Return the `k` keys with the highest counts. The order inside the result is usually not specified.

The discussion starts with whether you can beat $O(n \log n)$. Then compare these builds and choose one:

- a full sort of the counts, as the baseline
- quickselect on the (key, count) pairs
- a min-heap of size `k` over the count map
- bucket sort, where the count is the index

Be ready to write pseudocode for at least two of them. One candidate had to go through quickselect, the heap and the buckets. The discussion of the trade-offs matters as much as working code.

The functions to write are `top_k_quickselect(items, k)`, `top_k_heap(items, k)`, `top_k_buckets(items, k)` and `top_k_from_log(lines, k)`.

## Examples

**Example 1 (reported):** Five chat lines come from the speakers A, B, A, C, A, in the form "A says hi". With `k = 2` the counts are A 3, B 1 and C 1. Both A with B and A with C are correct, because B and C tie.

**Example 2 (added for practice):** `[1, 1, 1, 2, 2, 3]` with `k = 2` gives 1 and 2 in any order.

## Constraints

The source states no exact limits. A recent variant uses a list of IP addresses with a size of gigabytes.

## Variants

1. **Same task with other keys:** The source lists the top IPs, the top chatters and the top words. Only the function that reads the key changes.
2. **Gigabyte list of IP addresses:** The interviewer asks for an exact analysis of time and space.

## Follow-ups

The first three are reported follow-ups. The last two come from the preparation advice in the source.

1. **Very large file:** Read it as a stream, add to the counts line by line, and then select the top `k`.
2. **The count map does not fit in memory:** Sort the data by key on disk, scan it once to get each count, and then select the top `k`.
3. **Distributed logs:** Partition by a hash of the key, find the top `k` of each shard, and merge the results. A count-min sketch is acceptable for an approximate answer.
4. **Answers during the stream:** Keep the map and a heap of size `k` up to date after every event.
5. **Bad pivots:** Explain how quickselect recovers from a bad pivot, and state the average and the worst case of each build.

## Assumptions

- **Ties:** Any key may win a tie for the last place, as the example allows.
- **Too few keys:** If fewer than `k` distinct keys exist, the result holds all of them. Empty input gives an empty result.
- **`k`:** It must be an integer of at least 1, and other values raise `ValueError`.
- **Key of a line:** It is the text before the first white space. Blank lines are skipped. A caller can pass another function.
- **Case:** Keys are compared exactly, so `A` and `a` are different.
