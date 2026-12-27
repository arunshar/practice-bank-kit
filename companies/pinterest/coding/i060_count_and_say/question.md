# i060: Count and Say

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles not tagged | level not tagged | round not tagged | reported month not shown | mentions 1

**Source:** a reported Pinterest interview (month not shown). Only the title was available, in a list of other Pinterest problems. The title matches the well-known count-and-say problem. The statement below is the standard form in this bank's words, and it is not confirmed how Pinterest asked it.

## Problem

A sequence of digit strings starts with `"1"`. Each later term describes the term just before it.

To describe a term, read it from left to right as runs. A run is a longest possible stretch of one repeated digit. For each run, write the length of the run and then the digit. Join these pieces in order.

Write `count_and_say(n)`, which returns term number `n` as a string. Term 1 is `"1"`.

## Examples

The source shows no examples. These come from the standard form of the problem, and the last column is this bank's explanation.

| Call | Result | What was read in the term before |
|---|---|---|
| `count_and_say(1)` | `"1"` | this is the start |
| `count_and_say(2)` | `"11"` | one 1 |
| `count_and_say(3)` | `"21"` | two 1s |
| `count_and_say(4)` | `"1211"` | one 2, then one 1 |
| `count_and_say(5)` | `"111221"` | one 1, then one 2, then two 1s |
| `count_and_say(6)` | `"312211"` | three 1s, then two 2s, then one 1 |

## Constraints

The source shows no limits. This bank uses these choices:

- `n` is an integer with `1 <= n <= 30`.
- A value outside that range raises `ValueError`.

## Variants

The source reports no variants. All of these are additions for this bank.

1. **One description:** Write `say(digits)`, which returns the description of any string of the digits `0` to `9`.
2. **Another start:** Write `term_from(seed, n)`, which returns term `n` of the sequence whose term 1 is `seed`. Here `seed` has 1 to 100 digits and `1 <= n <= 30`.
3. **One character at a time:** Write `iter_term(n)`, which returns an iterator over the characters of term `n` of the sequence that starts from `"1"`, for `1 <= n <= 100`. The caller may read only the first few characters. A whole term near the upper limit is far too large to hold in memory.

## Follow-ups

The source reports no follow-ups. All of these are additions for this bank.

1. Which digits can appear in a term of the sequence that starts from `"1"`, and why?
2. How fast does the length of a term grow, and what does that mean for time and memory?
3. Is there a start value for which the sequence never changes?
4. Given a term, can you recover the term before it?
5. Which test cases would you write?

## Assumptions

Every item is a choice made for this bank, because the source shows only the title.

1. Terms are numbered from 1, so `count_and_say(1)` is `"1"`.
2. The answer is a string. It is not converted to an integer.
3. The limit of 30 follows the common form of the problem. The source states no limit.
4. `n` must be a Python `int`. A `bool`, a float or a string raises `ValueError`.
5. Only the ten ASCII digits count as digits. Any other character in `digits` or `seed` raises `ValueError`.
6. `say("")` returns `""`. An empty `seed` raises `ValueError`.
7. A run of 10 or more digits is written with its full decimal length, so twelve `1`s become `"121"`. Such an output can be read in more than one way. This cannot happen in the sequence that starts from `"1"`.
8. The digit `0` is an ordinary digit, so `say("000")` is `"30"`.
9. `iter_term` checks `n` when it is called, before the first character is read.
