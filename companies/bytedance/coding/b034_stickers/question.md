# b034: Fewest stickers that spell a target word

**Kind:** coding. **Topic:** dynamic programming on sequences, knapsack and intervals. **Roles:** SWE. **Level:** untagged. **Round:** onsite coding, 45 minutes. **Reported month:** Aug 2026. **Mentions:** 1. **Difficulty:** hard.

**Source:** a reported ByteDance interview (Aug 2026). Two sources feed this entry. The full question page was available, but it describes the task in a few sentences and gives no example. The listing card gives only a short summary. Both sources match the task to LeetCode 691, and the question page says that nothing was changed.

## Problem

You have several types of stickers, and each type has a word printed on it. You can cut a sticker into its single letters and use those letters in any order. You have an unlimited supply of every type.

You also have a target word. Every character of the target needs its own letter, so a target with two `e` characters needs two `e` letters.

Return the smallest number of stickers that gives you enough letters to build the target. Return `-1` when no number of stickers is enough. Letters that are left over do not matter.

The source gives no function signature. The tests of this bank use these names:

- `fewest_stickers(stickers, target)` answers the base question. `fewest_stickers_alt` takes the same arguments and gives the same answer by a second method of your choice.
- `fewest_stickers_limited(stickers, copies, target)` and `cheapest_stickers(stickers, prices, target)` answer variants 1 and 2.
- `sticker_plan(stickers, target)` and `useful_stickers(stickers, target)` return lists of positions and answer follow-ups 1 and 2.

## Examples

The source shows no example. I wrote all of these:

| Stickers | Target | Output | Reason |
|---|---|---|---|
| `["let", "tree", "tile"]` | `"letter"` | `2` | `tree` and `let` together cover one `l`, two `e`, two `t` and one `r`. |
| `["banana"]` | `"nab"` | `1` | The letters can be used in any order. |
| `["ab"]` | `"aaab"` | `3` | Each copy gives only one `a`. |
| `["cat", "dog"]` | `"cow"` | `-1` | No sticker has a `w`. |
| `["abde", "abc", "def"]` | `"abcdef"` | `2` | `abc` and `def` are enough. |
| `["xyz", "", "ab"]` | `"ba"` | `1` | The first two types have no useful letter. |
| `["abc"]` | `""` | `0` | An empty target needs no sticker. |

## Constraints

- The target has a length around the low teens. This is the only limit that the source gives.
- The interviewer confirmed that the letters of one sticker can fill target positions in any order.
- The source does not limit the number of sticker types, their lengths or the letter set.

## Variants

The source shows no variant. I wrote both of these for practice.

1. **Limited copies:** Type `i` has only `copies[i]` copies. Return the smallest number of stickers, or `-1`. With every entry equal to 1, each sticker can be used at most once.
2. **Prices:** One sticker of type `i` costs `prices[i]`, and the supply is unlimited again. Return the lowest total price that builds the target, or `-1`.

## Follow-ups

The source shows no follow-up. Question 3 comes from its practice advice, and I wrote the others.

1. Return which stickers to use, in addition to their number.
2. Which sticker types can you throw away before you start, without changing the answer?
3. Why does it fail to always take the sticker that covers the most missing letters?
4. The stickers stay the same, but many target words arrive. What work can you share?
5. Is there a polynomial-time algorithm? What would you do for a target of 30 letters?

## Assumptions

1. **Empty target:** The answer is 0, with or without stickers. The source does not state this.
2. **Letter set:** Any character is allowed, and characters match exactly. `A` and `a` are different, and the code does not assume the letters `a` to `z`. The source does not state the letter set.
3. An empty sticker, or one without any target letter, is allowed and useless.
4. An empty list of stickers returns `-1` for a target that is not empty.
5. Two types with the same letters are allowed. In variant 1 their copies add up, and in variant 2 the cheaper one is used.
6. **Input checks:** A target or sticker that is not a string raises `ValueError`. A single string in place of the list also raises `ValueError`, because Python would read it as a list of one-letter stickers.
7. **Amounts:** `copies` and `prices` need exactly one non-negative integer per type. A negative number, a float, a boolean or a wrong length raises `ValueError`. Zero is allowed, so a type can be sold out or free.
8. **Ties:** When several smallest sets exist, follow-up 1 may return any one of them. It lists positions in increasing order, repeats a position for each copy, and returns `None` when the target cannot be built.
9. **Follow-up 2:** A type is thrown away when another type holds at least as many of every target letter. Letters beyond what the target needs do not count. Among equal types the first one stays.
10. The code does not enforce a limit on the target length, and it does not change its input.
