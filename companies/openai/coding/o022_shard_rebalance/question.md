# o022: Rebalance shards with overlapping key ranges

- **Kind:** coding
- **Topic:** heaps, top-k, intervals and sweep line
- **Roles:** SWE
- **Level:** untagged
- **Round:** phone screen, 60 minutes, and a newer onsite form with two parts (see Variants)
- **Last asked:** Jun 2026
- **Mentions:** 4 linked discussions, not in the August to October 2026 trend tables, frequency label "medium", difficulty "medium"
- **Source:** a reported OpenAI interview (Jun 2026)

The class names, the methods, the trimming rule, the string form and the source examples follow the page. The page gives no return value and no exact measure of movement, so the Assumptions section marks each choice of this bank.

## Problem

A storage system splits its keys among shards. Each shard has an id and one continuous key range, given by a start key and an end key. Both ends belong to the range. The ranges may overlap, so several shards can hold the same key. They may also leave a hole that no shard holds.

Write the class `Shards(limit)`. A shard is a value `Shard(id, start, end)`.

| Call | Meaning |
|---|---|
| `add_shard(shard)` | Register this shard. |
| `remove_shard(shard_id)` | Forget this shard. |
| `rebalance()` | Change the ranges so that they satisfy the rules below, and return the shards sorted by start, then end, then id. |

After `rebalance()`, these rules hold:

1. **Limit:** No key is held by more than `limit` shards. When too many shards overlap, the later range gives up its part.
2. **No holes:** Every key from the smallest start to the largest end before the call is held by at least one shard.
3. **One range per shard:** Each shard still holds one continuous range. A shard that has no key left is removed.
4. **Least movement:** As little data as possible moves.

This bank adds two helpers for its tests. The method `shards()` returns the current shards in the same order as `rebalance()`. The function `movement_cost(before, after)` returns the number of keys that shards lost plus the number of keys that shards gained between two lists of shards.

## Examples

**Example 1 (source, class form):** The limit is 1. Add A [0, 100] and B [80, 180]. After `rebalance()`, A holds [0, 100] and B holds [101, 180].

**Example 2 (source, string form):** See Variants for the rules of this form.

| Limit | Input | Result |
|---|---|---|
| 2 | `A:0:30`, `B:0:31`, `C:0:32`, `D:0:100` | `A:0:30`, `B:0:31`, `C:31:32`, `D:32:100` |
| 2 | `A:0:100`, `B:40:110`, `C:80:200`, `D:210:300` | `A:0:100`, `B:40:110`, `C:101:209`, `D:210:300` |

**Example 3 (mine, class form):**

| Limit | Before | One valid result | Movement |
|---|---|---|---|
| 1 | A [0, 10], B [5, 15] | A [0, 10], B [11, 15] | 6 |
| 1 | A [0, 4], B [10, 14] | A [0, 9], B [10, 14] | 5 |
| 2 | A [0, 9], B [0, 9], C [0, 9] | A [0, 9], B [0, 9] | 10 |
| 2 | A [0, 10], B [2, 6], C [4, 12], D [16, 20] | A [0, 10], B [2, 6], C [7, 15], D [16, 20] | 6 |
| 1 | A [0, 4], B [5, 9] | no change | 0 |

In the first row, keys 5 to 10 are held twice, so six copies must go. In the fourth row, keys 4 to 6 are held three times, and keys 13 to 15 are held by nobody. Three copies go and three keys are gained.

**A sequence of calls (mine):** With limit 1, add A [0, 9], B [10, 19] and C [20, 29]. Remove B and call `rebalance()`. A and C must now hold keys 10 to 19 between them, so the movement is 10.

## Constraints

- **String form (from the source):** `limit` lies between 1 and $10^5$, there are at most $10^4$ shards, and every key lies between $-10^9$ and $10^9$. The list can be empty.
- **Class form (mine):** I plan for up to $10^5$ shards. Keys are integers and can be as large as $10^{18}$, so the running time must not depend on the length of a range. `limit` is an integer that is at least 1.

## Variants

**Reported:**

1. **String form (common):** Write a function `rebalance(limit, shards)` that takes and returns strings of the form `"id:start:end"`. The ids are distinct and contain no colon. This form fixes the result with four rules.
   - Go through the shards by start and then by end.
   - If a shard would lift any key above the limit, move its start forward to the first key that fewer than `limit` shards hold.
   - If the start passes the end, drop the shard.
   - If a hole is left between the smallest original start and the largest original end, move the end of the most recently kept shard forward to close it.

   The output may come in any order.
2. **Two parts (newer onsite form):** Part 1 is the rebalance above. Part 2 asks for running code for `add_shard` and `remove_shard` together with a way to assign keys to shards by hashing. You choose the hashing method, and a spoken sketch is not enough. In this bank, write the class `KeyRouter` with `add_shard(shard_id)`, `remove_shard(shard_id)` and `get_shard(key)`, which returns a shard id. Adding a shard may move keys only to the new shard. Removing a shard may move only the keys that it held. The shards should hold similar numbers of keys.

**This bank's own:**

3. **Fixed key space:** `rebalance(key_space=(low, high))` of the class must also leave no hole between `low` and the first shard, or between the last shard and `high`. Rule 2 then covers every key from `low` to `high`.

## Follow-ups

**Reported questions to settle early:**

1. Does "little data movement" count bytes or the length of the key ranges?
2. Does Part 2 of the onsite form build on the ranges of Part 1, or is it a separate interface?

**Mine:**

3. Prove that no plan can move fewer keys.
4. Some keys are much hotter or larger than others. Does your plan still move the least data?
5. The interviewer does not want small shards to disappear. What changes?
6. What changes if ranges leave out their end key, or if keys are strings?
7. A rebalance now runs after every small change on a large cluster. How do you avoid touching every shard?
8. How would you carry out the plan on live shards without losing data?
9. Every key now needs at least `r` copies, where `r` is at most `limit`. What changes?

## Assumptions

- **Range ends:** A range with equal ends holds exactly one key. A range with its start after its end raises `ValueError`.
- **Touching ranges:** [0, 4] and [5, 9] share no key and leave no hole. [0, 5] and [5, 9] share key 5.
- **Movement:** I count one for each key that a shard loses and one for each key that it gains. A removed shard loses all its keys.
- **Accepted results of the class form:** Several results can have the same smallest movement. The tests accept any of them, except that Example 1 must match exactly.
- **Later range:** The range with the larger start is later, and the larger end decides between equal starts. In the string form, two equal ranges keep their input order, so the first one stays. In the class form, this entry keeps the one that was added first.
- **Hole:** A hole is a key that no shard holds. In the string form, the most recently kept shard is the last one in the sorted walk before the hole. This can move more keys than the class form allows, because an older and longer shard may end closer to the hole.
- **Removed shards:** A shard that ends with no key is removed, and its id can be used again.
- **Edges:** Without `key_space`, keys outside the span from the smallest start to the largest end are not holes. That span is measured just before the call.
- **When ranges change:** Only `rebalance()` changes ranges. `add_shard` and `remove_shard` may leave extra overlap or holes. A trimmed shard does not remember its old range.
- **No shards:** `rebalance()` of the class returns an empty list, even with a `key_space`, because no shard can take the keys.
- **Bad input of the class:** These cases raise `ValueError` and change nothing: a limit below 1, a key or limit that is not an integer (a `bool` also counts as wrong), an empty or non-string id, a duplicate id in `add_shard`, an argument of `add_shard` that is not a `Shard`, an unknown id in `remove_shard`, a `key_space` with `low` above `high`, and a shard that reaches outside the `key_space`.
- **Bad input of the string form:** A string in another format, a repeated id, a start after its end or a bad limit raises `ValueError`. Numbers use ASCII digits with an optional minus sign. The function does not check the upper limits under Constraints.
- **Movement helper:** `movement_cost` matches shards by id. It raises `ValueError` when an id appears twice in one list. An id that is only in `before` lost its whole range, and an id that is only in `after` gained its whole range.
- **Key router:** It is separate from `Shards`. Keys and ids are strings, and an id is not empty. The answer for a key depends only on the key and the set of shards, and not on the order of the calls. Bad arguments raise `ValueError`, and so does `get_shard` without any shard. For ten shards and 20,000 keys, the tests accept between 1,000 and 3,000 keys for each shard.
- **Threads:** One thread uses each object.
