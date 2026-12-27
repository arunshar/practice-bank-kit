# i009: Shortest way to form a string

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** Software Engineer (SWE) | **Level:** SDE2 in one report, not tagged in the other | **Round:** the round before the onsite in one report (probably the technical screen), and onsite coding 1 in the other | **Reported month:** Sep 2026 | **Difficulty:** not tagged | **Mentions:** 3

**Source:** reported Pinterest interviews (Sep 2026). Both reports name LeetCode 1055, and the onsite report says only that its question was similar. In the first report, the candidate passed part 2 with recursion, and then the interviewer asked for loops. The task below comes from the problem cards on the two pages, so the interviewers' exact words are not known. A trend page counts 3 mentions but gives only a title and keywords.

## Problem

You receive two strings, `source` and `target`. A subsequence of `source` is what remains after you delete any number of its characters and keep the others in their original order.

You want to spell `target` by writing subsequences of `source` one after another. Each new subsequence is taken from the full `source` again, so its letters can be reused. The interview had two parts:

1. **Part 1:** Write `can_form(source, target)`, which returns `True` when `target` can be spelled this way and `False` when it cannot.
2. **Part 2:** Write `shortest_way(source, target)`, which returns the smallest number of subsequences that spell `target`, or `-1` when it cannot be spelled.

## Examples

The first two rows come from the source, and the others are mine. The source gives the count for both rows and the pieces for the first one. The `can_form` values follow from the count.

| `source` | `target` | `can_form` | `shortest_way` | Reason |
|---|---|---|---|---|
| `"abc"` | `"abcbc"` | `True` | `2` | The pieces are `abc` and `bc`. |
| `"abc"` | `"acdbc"` | `False` | `-1` | The letter `d` is not in `source`. |
| `"xyz"` | `"xzyxz"` | `True` | `3` | The pieces are `xz`, `y` and `xz`. |
| `"abc"` | `"cba"` | `True` | `3` | Every letter needs its own piece. |
| `"aa"` | `"aaaaa"` | `True` | `3` | The pieces are `aa`, `aa` and `a`. |

## Constraints

- Both strings contain only lowercase English letters.
- One page limits both lengths to between 1 and 1,000. The other page allows up to 100,000. `shortest_way` must handle the larger limit.

## Variants

1. **Short inputs with little memory (based on the first report):** Write `shortest_way_small(source, target)` for lengths up to 1,000. It returns the same number and keeps only a few counters besides the inputs.
2. **Return the pieces (mine):** Write `shortest_pieces(source, target)`, which returns the pieces of one shortest answer in order, or `None` when there is none. Assumption 4 gives the tie rule. For `"abc"` and `"abcbc"` it returns `["abc", "bc"]`.
3. **One source and many targets (mine):** Write a class `RepeatedSource(source)` with a method `fewest(target)`. The method returns the same number as `shortest_way`, and it should not read the whole `source` again on every call.

## Follow-ups

The first one comes from the source. The onsite report says that there were basic follow-ups but does not record them, so the others are mine.

1. Your first version is recursive. Can you write it with loops, and why might that be better?
2. How do you know that your count is the smallest one?
3. Both strings grow to 100,000 characters. What is the worst input for your first version, and what do you change?
4. The same `source` serves millions of targets. What do you prepare in advance, and what does it cost in memory?
5. `target` arrives one character at a time. Can you keep the count up to date?
6. Each piece may hold at most `L` letters. What changes?

## Assumptions

1. A piece is never empty, and it may be the whole `source`. Pieces may repeat.
2. An empty `target` needs no pieces, so `can_form` returns `True`, `shortest_way` returns `0` and `shortest_pieces` returns `[]`. The stated limits exclude this case.
3. An empty `source` with a non-empty `target` gives `False`, `-1` and `None`.
4. When several shortest answers exist, `shortest_pieces` returns the one with the longest first piece, then the longest second piece, and so on. For `"aba"` and `"abab"` it returns `["aba", "b"]`, although `["ab", "ab"]` is equally short.
5. Letters match exactly, so case matters. The code accepts any character, although the source promises lowercase letters.
6. The larger length limit of 100,000 applies to every function except `shortest_way_small`.
