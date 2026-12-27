# s075: Subtract two numbers stored as forward-order linked lists

**Kind:** coding. **Topic:** trees, tries and linked lists. **Roles:** Software Engineer. **Level:** 62. **Round:** onsite technical round (virtual). **Reported month:** Aug 2026. **Mentions:** 1. **Difficulty:** untagged.

**Source:** a reported Microsoft interview (Aug 2026). The candidate wrote only one short line, which says that the problem resembled subtraction. The full rules below come from the question card on the same source, so they are not confirmed as the exact interview wording.

**Problem number:** The candidate's line cites LeetCode 142, which is a linked list cycle problem and does not involve subtraction. The card and a separate trend table both tie the question to LeetCode 445 (Add Two Numbers II), so this entry follows them.

## Problem

You get two singly linked lists, `l1` and `l2`. Each list stores one non-negative whole number with one decimal digit per node. The first node holds the most significant digit.

Implement `subtract_lists(l1, l2)`. It returns a new linked list that stores the value of `l1` minus the value of `l2`, also with the most significant digit first.

- The value of `l1` is at least the value of `l2`, so the answer is never negative.
- An input has no leading zeros, except that the number zero is a single `0` node.
- The answer must have no extra leading zeros. When the answer is zero, return one node that holds `0`.
- You may not turn a whole number into a built-in integer.

This entry uses a `ListNode` with the fields `val` and `next`. The online version of the task gives each number as a decimal string on its own line and expects a decimal string back. Implement that form as `subtract_strings(a, b)`.

## Examples

This example comes from the source.

| `l1` | `l2` | Output |
|---|---|---|
| `1000` | `1` | `999` |

These examples are mine.

| `l1` | `l2` | Output | What it checks |
|---|---|---|---|
| `7243` | `564` | `6679` | lists of different lengths |
| `987` | `123` | `864` | every digit of `l1` is larger |
| `5` | `5` | `0` | equal numbers |
| `0` | `0` | `0` | zero on both sides |
| `1234` | `1229` | `5` | several leading zeros disappear |
| `1000` | `999` | `1` | the answer has one digit |

## Constraints

- Each number has between 1 and $10^5$ digits.
- The value of `l1` is at least the value of `l2`.
- Every node holds one digit from 0 to 9.

## Variants

The source reports no separate variant. It only names Add Two Numbers II as a related problem, which is variant 1. Variants 2 and 3 are mine.

1. **Addition:** Write `add_lists(l1, l2)`, which returns the sum in the same format.
2. **Small memory:** Write `subtract_lists_low_memory(l1, l2)`. It gives the same answer as `subtract_lists`. Apart from the nodes of the answer, it may use only a fixed number of variables, and it may not change the inputs at any moment.
3. **Any order of size:** Write `subtract_lists_signed(l1, l2)`, where `l2` may be larger. It returns a pair `(is_negative, head)`, and `head` stores the absolute difference.

## Follow-ups

The source reports no follow-ups. These are mine.

1. Can you solve the problem without extra memory if you may change the input lists?
2. How would the task change if the least significant digit came first?
3. Why not use recursion?
4. How would you speed this up if each node could hold more than one digit?
5. How would you test this function?

## Assumptions

- **Exact wording:** The card's rules are used, because the candidate's own line has no rules.
- **New list:** The functions build new nodes and leave both inputs unchanged. The two inputs may share nodes, or be the same list.
- **Broken order:** When `l1` is smaller than `l2`, `subtract_lists`, `subtract_strings` and `subtract_lists_low_memory` raise `ValueError`.
- **Empty input:** `None` and the empty string raise `ValueError`, because the source says that the lists are non-empty.
- **Digits:** A node value must be an `int` from 0 to 9. A negative value, a value above 9, a `bool` or any other type raises `ValueError`.
- **Strings:** Only the ten ASCII digits are legal. Spaces, signs and other digit characters raise `ValueError`.
- **Leading zeros in an input:** The source rules them out. This entry accepts them, because they do not change the value. The answer still has none.
- **Ties:** Equal numbers give a single `0` node. In variant 3 the sign flag is then `False`.
- **Length:** The limit of $10^5$ digits is not enforced. The code must handle that size without deep recursion.
- **Cycles:** The lists end in `None`. The code does not check for a cycle.
