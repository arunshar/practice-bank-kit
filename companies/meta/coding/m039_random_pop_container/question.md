# m039: Container with insert and uniform random removal

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding (second coding round) | **Difficulty:** medium | **Reported month:** Jul 2026 | **Mentions:** 1

**Source:** a reported Meta interview (Jul 2026). The candidate's own report gives only the two method signatures and one line on each. A question card on the source adds the uniqueness rule, the text format, the example and the limit on `q`. The report links the problem to LeetCode 380.

## Problem

Build a container that holds elements of any type and offers two operations:

- `insert(element)` stores the element. Inserting an element that is already stored changes nothing.
- `popRandom()` picks one of the stored elements at random, removes it and returns it. If $n$ elements are stored, each one must be picked with probability $1/n$. The call returns `None` when nothing is stored.

The elements that stay behind must remain available to later `popRandom()` calls. Both operations must run in expected $O(1)$ time, and the cost of producing a random number is not counted.

**Text form:** The first line holds `q`, the number of operations. Each of the next `q` lines is either `insert x` or `popRandom`. Print the result of every `popRandom`, one per line. Seed the random generator with 0.

The names to implement in Python are:

- `UniqueRandomContainer`, with `insert`, `pop_random` and `discard` (a follow-up)
- `RepeatingRandomContainer` (first variant), with `insert` and `pop_random`
- `run_operations` (the text form)

## Examples

This example comes from the source:

```
Input
5
insert 10
insert 20
insert 30
popRandom
popRandom

Output
20
30
```

The output depends on how a program uses its random generator. A different correct program can print another order.

These examples are mine:

| Operations | Result |
|---|---|
| `popRandom` on a new container | `None` |
| `insert 7`, `insert 7`, `popRandom`, `popRandom` | `7`, then `None` |
| `insert 7`, `popRandom`, `insert 7`, `popRandom` | `7`, then `7` |
| `insert 1`, `insert 2`, `popRandom` | `1` or `2`, each with probability 1/2 |

## Constraints

- $1 \le q \le 2 \cdot 10^5$ (from the source).
- Both operations run in expected $O(1)$ time (from the source).
- The source does not state the type or the range of `x`.

## Variants

1. **Repeated values:** The candidate's report never says that elements are unique. In this version every `insert` adds one more copy, and each stored copy is equally likely to be picked. A value stored three times is therefore three times as likely as a value stored once.
2. **Unspecified cases:** One source leaves both repeated values and an empty container open, and it tells you to ask about them before you code.

## Follow-ups

This follow-up comes from the source:

1. Prove that the choice stays uniform after any sequence of inserts and removals.

These follow-ups are mine:

2. Which parts of your stored state would you drop if repeated values were allowed?
3. Add `discard(element)`, which removes one given element in expected $O(1)$ time.
4. Support `discard(element)` when repeated values are allowed.
5. Several threads call the container at once. What do you change?

## Assumptions

- **Repeated values:** The base problem keeps elements unique, as the question card says. The first variant keeps every copy.
- **Empty container:** `pop_random` returns `None`, as the question card says. Both classes follow this rule.
- **None as an element:** `insert(None)` raises `ValueError`, because a returned `None` must mean that the container was empty.
- **Return value of insert:** The unique container returns `True` when it stores the element and `False` when an equal one was there. The source does not state a return value.
- **Equality:** Two elements are the same when Python's `==` says so and their hashes agree. So `1` and `1.0` are one element, and the first one stored stays.
- **Element types:** The unique container needs hashable elements, and an unhashable one raises `TypeError`. The repeating container accepts any element except `None`.
- **Independence:** Each pick is a fresh draw that does not depend on earlier picks or on insertion order.
- **Text elements:** In the text form, `x` is one token without spaces, and it is compared as text. So `1` and `01` differ. An empty container prints `None`. The token `None` is ordinary text, so popping it prints the same word.
- **Bad text:** `run_operations` raises `ValueError` when `q` is not made of ASCII digits, is outside its limits, or does not match the number of operation lines. It does the same for an unknown or malformed operation. Blank lines are ignored.
