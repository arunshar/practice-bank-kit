# o022: Rebalance shards with overlapping key ranges

- **Kind:** coding
- **Topic:** heaps, top-k, intervals and sweep line
- **Roles:** SWE
- **Level:** untagged
- **Round:** untagged, 60 minutes
- **Reported month:** not shown
- **Mentions:** 4 linked discussions, not in the August to October 2026 trend tables, frequency label "medium", difficulty "medium"
- **Source:** a reported OpenAI interview (month not shown)

Only a two-sentence summary of this question was available. It gives the three operations, the limit and the three goals of trimming, filling and moving little data. It gives no example, no return value and no exact rule. The details below are a standard way to complete the problem, and the Assumptions section marks each choice.

## Problem

A storage system splits its keys among shards. Each shard has an id and one continuous key range, given by a start key and an end key. The ranges may overlap, so several shards can hold the same key. They may also leave a hole that no shard holds.

Write a class `ShardManager(limit)` and one helper function.

| Call | Meaning |
|---|---|
| `add_shard(shard_id, start, end)` | Register a shard that holds every key from `start` to `end`, with both ends included. |
| `remove_shard(shard_id)` | Forget this shard. |
| `shards()` | Return the current shards as `Shard(id, start, end)` values, sorted by start, then end, then id. |
| `rebalance()` | Change the ranges so that they satisfy the rules below, and return the same list as `shards()`. |
| `movement_cost(before, after)` | Return the number of keys that shards lost plus the number of keys that shards gained between two lists of shards. |

After `rebalance()`, these rules hold:

1. **Limit:** No key is held by more than `limit` shards.
2. **No holes:** Every key from the smallest start to the largest end before the call is held by at least one shard.
3. **One range per shard:** Each shard still holds one continuous range. A shard that has no key left is removed.
4. **Least movement:** `movement_cost(before, after)` is as small as rules 1 to 3 allow.

Several results can have the same smallest movement, and any of them is accepted.

## Examples

The source gives no examples. All of these are mine.

| Limit | Before | One valid result | Movement |
|---|---|---|---|
| 1 | A [0, 10], B [5, 15] | A [0, 10], B [11, 15] | 6 |
| 1 | A [0, 4], B [10, 14] | A [0, 9], B [10, 14] | 5 |
| 2 | A [0, 9], B [0, 9], C [0, 9] | A [0, 9], B [0, 9] | 10 |
| 2 | A [0, 10], B [2, 6], C [4, 12], D [16, 20] | A [0, 10], B [2, 6], C [7, 15], D [16, 20] | 6 |
| 1 | A [0, 4], B [5, 9] | no change | 0 |

In the first row, keys 5 to 10 are held twice, so six copies must go. In the fourth row, keys 4 to 6 are held three times, and keys 13 to 15 are held by nobody. Three copies go and three keys are gained.

**A sequence of calls:** With limit 1, add A [0, 9], B [10, 19] and C [20, 29]. Remove B and call `rebalance()`. A and C must now hold keys 10 to 19 between them, so the movement is 10.

## Constraints

- The source states no sizes. I plan for up to $10^5$ shards.
- Keys are integers and can be as large as $10^{18}$, so the running time must not depend on the length of a range.
- `limit` is an integer that is at least 1.

## Variants

The source reports none. This one is mine:

1. **Fixed key space:** `rebalance(key_space=(low, high))` must also leave no hole between `low` and the first shard, or between the last shard and `high`. Rule 2 then covers every key from `low` to `high`.

## Follow-ups

The source reports none. These are the ones that I would expect:

1. Prove that no plan can move fewer keys.
2. Some keys are much hotter or larger than others. Does your plan still move the least data?
3. The interviewer does not want small shards to disappear. What changes?
4. What changes if ranges leave out their end key, or if keys are strings?
5. A rebalance now runs after every small change on a large cluster. How do you avoid touching every shard?
6. How would you carry out the plan on live shards without losing data?
7. Every key now needs at least `r` copies, where `r` is at most `limit`. What changes?

## Assumptions

- **Range ends:** Both ends are included. The source does not say so. A range with equal ends holds exactly one key, and a range with its start after its end raises `ValueError`.
- **Touching ranges:** [0, 4] and [5, 9] share no key and leave no hole. [0, 5] and [5, 9] share key 5.
- **Movement:** The source asks for little data movement but gives no formula. I count one for each key that a shard loses and one for each key that it gains. A removed shard loses all its keys.
- **Trimming and filling choice:** The source does not say which shard is trimmed or extended. Any result with the smallest movement is accepted, so there is no required tie order.
- **Removed shards:** A shard that ends with no key is removed, and its id can be used again.
- **Edges:** Without `key_space`, keys outside the span from the smallest start to the largest end are not holes. That span is measured just before the call.
- **When ranges change:** Only `rebalance()` changes ranges. `add_shard` and `remove_shard` may leave extra overlap or holes. A trimmed shard does not remember its old range.
- **Empty manager:** `rebalance()` returns an empty list, even with a `key_space`, because no shard can take the keys.
- **Bad input:** These cases raise `ValueError` and change nothing: a limit below 1, a key or limit that is not an integer (a `bool` also counts as wrong), an empty or non-string id, a duplicate id in `add_shard`, an unknown id in `remove_shard`, a `key_space` with `low` above `high`, and a shard that reaches outside the `key_space`.
- **Movement helper:** `movement_cost` matches shards by id. It raises `ValueError` when an id appears twice in one list. An id that is only in `before` lost its whole range, and an id that is only in `after` gained its whole range.
- **Negative keys:** They are allowed.
- **Threads:** One thread uses the manager.
