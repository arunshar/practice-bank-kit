# g142: Find every bad pair of items with as few runTest calls as possible

**Metadata:** kind coding, topic binary search on index and on answer, roles SWE and Research Scientist, level PhD intern, round onsite coding (Round 2), 45 minutes, last asked Nov 2025, mentions 1, difficulty hard.

**Source:** a reported Google interview (Nov 2025). The page rates the frequency as a single report and tags the question with algorithm design and math reasoning. The related discussion on the page calls it a phone screen, and the page itself lists the stage as onsite coding.

## Problem

You have $N$ distinct items. Some pairs of items are bad, which means that the two items may not be together. You do not know which pairs are bad, or how many there are.

You can learn about them only through a black box.

- **`runTest(S) -> bool`:** It takes a set of items. It returns `true` when no bad pair lies completely inside $S$, and `false` when at least one does. It never says which pair.

Return every bad pair, and use as few calls to `runTest` as you can. The number of calls is the cost. The running time of your own code matters much less.

The function to write is `find_bad_pairs(items, run_test) -> list[tuple]`. It passes a `frozenset` to `run_test`.

## Examples

Example 1 and its two calls come from the source. Example 2 uses the pairs from the source's warning about an item that is in two bad pairs. Example 3 is mine.

| # | Items | Bad pairs (hidden) | Output |
|---|---|---|---|
| 1 | 1, 2, 3, 4 | (1, 2) | `[(1, 2)]` |
| 2 | 1, 2, 3, 4 | (1, 2) and (1, 3) | `[(1, 2), (1, 3)]` |
| 3 | 1, 2, 3, 4 | none | `[]` after 1 call |

For Example 1, the black box answers as follows.

| Call | Result |
|---|---|
| `runTest({1, 2, 3, 4})` | `false` |
| `runTest({1, 3, 4})` | `true` |

## Constraints

- The source gives no limits. Testing every pair on its own takes $N(N-1)/2$ calls, and the interviewer expects fewer calls than that.
- The tests count the calls of `find_bad_pairs`. They fail when the same set is tested twice, or when the calls grow out of proportion to the number of bad pairs.

## Variants

1. **Find any one bad pair (mine, a good first step):** Write `find_one_bad_pair(items, run_test)`, which returns one bad pair or `None`.
2. **No item is in two bad pairs (mine):** Write `find_disjoint_bad_pairs(items, run_test)`.
3. **Single bad items (from the source's practice advice):** Now one item can be bad on its own, and a test fails when its set holds any bad item. Cut the list into pools of a fixed size, in the order of the input, and test each pool first. Then test each member of a failed pool on its own. A failed pool with one member needs no second test. Write `find_bad_items_two_stage(items, pool_size, run_test)`, and count the calls by hand for 8 items with 1 bad item.

## Follow-ups

The source asks for the first one. The others are mine.

1. Give a quick estimate of the number of calls for $K$ bad pairs among $N$ items.
2. Could any method do much better?
3. What if almost every pair is bad?
4. Calls are slow, but many of them can run at the same time. What changes?
5. The test sometimes gives a wrong answer. What changes?
6. Now a group of three items can be bad together, even though each two of them are fine. How would you find one such group?

## Assumptions

- **Items:** They are distinct and hashable. A repeated item raises `ValueError`.
- **Order:** Each pair lists its items in the order of the input. `find_bad_pairs` sorts the list by those positions. `find_disjoint_bad_pairs` may return its pairs in any order. `find_bad_items_two_stage` keeps the order of the input.
- **The black box:** It is always right, and the same set always gets the same answer.
- **Small sets:** A set with fewer than two items cannot hold a bad pair, so the pair functions never test one.
- **Single bad items:** In variant 3, `run_test` returns `true` when the set holds no bad item. A `pool_size` below 1 raises `ValueError`.
