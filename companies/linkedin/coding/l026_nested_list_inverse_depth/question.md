# l026: Nested list sum weighted by inverse depth

**Kind:** coding | **Topic:** backtracking and recursion | **Roles:** SWE | **Level:** untagged | **Round:** phone screen, second coding question | **Reported month:** Sep 2026 | **Mentions:** 1

**Source:** a reported LinkedIn interview (Sep 2026). The candidate said that the interviewer asked LeetCode 364 without changes. The statement and limits below come from the source's own write-ups of that problem, so the interviewer's exact wording is not known. The source's hint and test case panels were closed, so their content is missing here.

## Problem

You receive a nested list. Each element is either an integer or another list of the same kind.

The depth of an integer is the number of lists around it, so an integer that sits directly in the outermost list has depth 1. Let `max_depth` be the depth of the deepest integer. An integer at depth `d` has the weight `max_depth - d + 1`. The deepest integers therefore have weight 1, and integers closer to the outside weigh more.

Write `inverse_depth_sum(nested)`. It returns the sum of every integer times its weight.

## Examples

These two examples come from the source:

```text
[[1, 1], 2, [1, 1]] -> 8       (four 1s with weight 1, and a 2 with weight 2)
[1, [4, [6]]]       -> 17      (1*3 + 4*2 + 6*1)
```

These examples are mine:

```text
[3, -5, 4]  -> 2       (every integer has weight 1)
[5, [0]]    -> 10      (the deepest integer is a zero, and it still sets max_depth to 2)
[1, [[]]]   -> 1       (an empty list holds no integer, so max_depth is 1)
[[], [[]]]  -> 0       (there are no integers)
```

## Constraints

The source gives these limits:

- The total number of integers and lists is between 1 and $10^4$.
- Each integer is between $-10^4$ and $10^4$.
- The nesting depth is at most $10^3$.

## Variants

The candidate reported no variants. The first one below comes from the source's input format, the second comes from a disagreement between the source's write-ups, and the third is mine.

1. **Text input:** Implement `inverse_depth_sum_text(text)`. The input is one JSON-style string such as `"[1,[4,[6]]]"`, and the answer is the same as in the base problem. Do not build the nested list in memory.
2. **Every element counts for the depth:** Implement `inverse_depth_sum_any_element(nested)`. Now `max_depth` is the depth of the deepest element of any kind, so an inner list counts at the depth where it sits, even when it is empty. For `[1, [[]]]` the empty list sits at depth 2, so the answer is 2. For `[1, []]` the empty list sits at depth 1, so the answer is 1.
3. **Ordinary weights:** Implement `depth_sum(nested)`, where the weight of an integer is its depth. This is LeetCode 339. For `[[1, 1], 2, [1, 1]]` the answer is 10, and for `[1, [4, [6]]]` it is 27.

## Follow-ups

The source says that no follow-up was reported. These are mine.

1. Why must an empty list not raise the maximum depth in the base problem, and which common solution gets this wrong?
2. What happens when the nesting is 100,000 levels deep?
3. Can you solve it without first making a separate pass to find the maximum depth?
4. Can the answer overflow a 32-bit integer under the given limits?
5. The outermost list is very large and split across many machines. How do you combine the partial results?
6. The interviewer gives you an interface with `isInteger()`, `getInteger()` and `getList()` in place of Python lists. What changes?

## Assumptions

- One write-up in the source says that only integers set `max_depth`. The other says "maximum nesting depth", and its sample code counts some empty lists. I use the integer rule for the base problem and keep the other reading as variant 2.
- A zero is an integer, so it does count toward `max_depth`.
- When there are no integers, every function returns 0. This includes the empty outermost list `[]`.
- Integers at the same depth share the same weight, and the order of elements does not matter.
- The outermost value must be a `list`. Each element must be an `int` or a `list`. Anything else, such as a `bool`, a float, a string, a tuple or `None`, raises `ValueError`.
- The same inner list object may appear in several places, and it counts once for each place. A list that contains itself is outside the problem, and the code does not detect it.
- The code does not enforce the size limits. It must work far beyond 1000 levels.
- The functions do not change the input.
- In the text variant, the text holds one list of integers in JSON form. Only space, tab, newline and carriage return count as blank characters, and only the digits 0 to 9 count as digits. `-0` is allowed. A plus sign, a leading zero such as `01`, a decimal, a missing or extra comma, unbalanced brackets, extra text after the list and an outermost value that is not a list all raise `ValueError`. An input that is not a `str` also raises `ValueError`.
- Python by default refuses to convert a decimal string of more than 4300 digits, and it raises `ValueError`. The text variant keeps that behavior.
