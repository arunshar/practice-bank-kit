# t011: Lazy array with recorded transformations

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE, MLE | **Level:** untagged | **Round:** not shown (60 minutes) | **Reported month:** not shown | **Mentions:** 4 | **Difficulty:** medium | **Frequency:** Medium

**Source note:** This is a reported Databricks interview question (month not shown). Only a two-sentence summary and a related title were visible. The task and the emphasis on testing laziness come from the source. The method names `map` and `indexOf` come from the related title. Every signature, rule and example below is ours.

## Problem

Build an array wrapper called `LazyArray`. A caller can ask it to transform its elements, but the wrapper only takes note of the request. The transformation runs later, when somebody reads an element or loops over the array.

Implement these operations:

- `LazyArray(source)` wraps the items of a finite iterable.
- `map(fn)` returns a new `LazyArray` whose element at position `i` is `fn` applied to this array's element at `i`. It must not call `fn`, and it must not change this array. Calls can be chained and can branch.
- `get(index)` returns one element. It must not evaluate any other position.
- `index_of(target)` returns the smallest position whose element equals `target`, or -1. It must not evaluate positions after the match.
- `len(array)` returns the number of elements and evaluates nothing.
- Iterating over the array yields the elements in order, one at a time. An element is evaluated only when the loop asks for it.
- `to_list()` returns all elements in a new list.

After a recorded function has returned a value for one position, it must not run again for that position. This holds across repeated reads, and also when two arrays were both derived from the same mapped array.

You must also write tests. The interviewer cares about how you show that evaluation is lazy, and correct output alone does not show it.

## Examples

All of these examples are ours, because the source shows none.

| Setup | Action | Result | Calls that ran |
|---|---|---|---|
| `a = LazyArray([1, 2, 3, 4])`, `b = a.map(double)` | none | none | none |
| same | `b.get(2)` | `6` | `double(3)` |
| same, after the row above | `b.get(2)` | `6` | none |
| same, after the row above | `b.index_of(4)` | `1` | `double(1)`, `double(2)` |
| same, after the row above | `b.to_list()` | `[2, 4, 6, 8]` | `double(4)` |
| same, after the row above | `b.index_of(5)` | `-1` | none |
| `c = LazyArray([1, 2]).map(double).map(add_one)` | `c.get(0)` | `3` | `double(1)`, then `add_one(2)` |

A branching example uses `m = LazyArray([1, 2]).map(double)`, `p = m.map(add_one)` and `q = m.map(negate)`. Reading `p.get(0)` returns 3 and `q.get(0)` returns -2. `double(1)` runs once in total.

## Constraints

The source states no limits. We use these:

- The source of a `LazyArray` is finite and may be empty.
- A chain may hold several thousand `map` calls.
- Values may be of any type, and `None` is a valid element.
- An invalid `index` raises `ValueError`. A `fn` that is not callable raises `TypeError` when it is recorded.

## Variants

1. **Cached map and indexOf (the related title in the source):** The title joins a cache with both operations. The base problem already remembers mapped values. The second reading is that repeated searches should also be cheap. Implement `SearchableLazyArray` with the same contract, where a new search does not compare again the positions that earlier searches on that array covered.
2. **Filter and unbounded input (ours):** Implement `LazyStream(source)` with `map(fn)`, `filter(predicate)`, `get(index)`, `index_of(target)`, `first(count)` and iteration. The source may be an endless generator, so `len` and `to_list` do not exist. Nothing may be pulled from the source before a read needs it.

## Follow-ups

1. How do you test that evaluation is really lazy, beyond checking the output? (This one comes from the source.)
2. Should each array in a chain keep its values, or only the array that was read? (ours)
3. What happens when a recorded function raises an exception? (ours)
4. What changes when `filter` is added? (ours)
5. How do you make it safe for several threads? (ours)
6. How do you bound the memory? (ours)
7. How does this relate to Spark? (ours)

## Assumptions

- **Names:** The source does not give signatures. We use Python names, so `indexOf` becomes `index_of`.
- **Source data:** The constructor takes a shallow copy. Later changes to the caller's list do not show in the array.
- **Index rule:** Valid positions are 0 to `len - 1`. A negative index, an index past the end, a bool or any other type raises `ValueError` before any function runs.
- **No match:** `index_of` returns -1.
- **Equality:** An element matches when `element == target`. A NaN value therefore never matches, even against the same object. With duplicates, the smallest position wins.
- **Scope of remembered values:** Every mapped array remembers its own values, and arrays derived from it reuse them.
- **Functions:** Recorded functions are deterministic, so running one once is enough. A function must not read the very element that it is producing.
- **Exceptions:** An exception reaches the caller. The failed position is not remembered, so a later read runs the failed function again. Earlier steps that succeeded are not repeated. A `StopIteration` from a function reaches a loop or `to_list` as `RuntimeError`, because Python converts it inside a generator.
- **Mutable values:** A read returns the stored object itself. A caller who changes it changes what later reads see.
- **Hashing (variant 1):** Hashable values follow Python's rule that equal values have equal hashes. Unhashable values and targets must still give the right answer, but they may be slower.
- **Streams (variant 2):** `first(count)` returns fewer items when the stream ends early, and a negative or non-integer `count` raises `ValueError`. `get` past the end raises `ValueError`. A search for a missing value in an endless stream does not finish. The source iterator itself does not raise. Two streams derived from one parent share the source items, but each runs its own functions. After a failure, the next read runs all steps of that item again, from the first one.
- **Threads:** The base version is for one thread.
