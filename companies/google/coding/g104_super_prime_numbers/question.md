# g104: Super primes (right-truncatable primes): check, list and count

**Metadata:** kind coding, topic backtracking and recursion, roles software engineering intern, level intern, round phone screen, reported Dec 2026, difficulty not stated, mentions 1 (three source entries appear to come from the same intern report).

**Source:** a reported Google interview (Dec 2026).

## Problem

A **super prime** (also called a super prime cut, or SPC) is defined like this:

- The primes below 10, which are 2, 3, 5 and 7, are super primes.
- A number of two or more digits is a super prime exactly when it is prime and deleting its last digit leaves a super prime.

So the number stays prime each time you delete its rightmost digit, until one digit is left. All numbers are written in base 10.

The task comes in three forms.

- **Variant A, count:** You get a positive integer `n`. Return how many super primes are in `[1, n]`. The method must be efficient.
- **Variant B, list:** You get an integer `limit`. Return all super primes that are at most `limit`, in ascending order. The printed form separates them with single spaces, and it is an empty line when there are none. `limit` can be very large, so testing every integer up to it is not acceptable.
- **Variant C, check:** You get a positive integer `n`. Decide whether it is a super prime. The printed form is `true` or `false`.

In Python the functions are `count_super_primes(n)`, `list_super_primes(limit)` and `is_super_prime(n)`. The printed forms are `format_super_primes(limit)` and `format_check(n)`.

## Examples

These examples come from the source.

| Variant | Input | Output | Why |
|---|---|---|---|
| Definition | `23` | super prime | 23 and 2 are prime |
| Definition | `13` | not a super prime | 1 is not prime |
| A | `10` | `4` | 2, 3, 5, 7 |
| A | `100` | `13` | 2, 3, 5, 7, 23, 29, 31, 37, 53, 59, 71, 73, 79 |
| B | `10` | `2 3 5 7` | |
| B | `30` | `2 3 5 7 23 29` | |
| B | `100` | `2 3 5 7 23 29 31 37 53 59 71 73 79` | |
| C | `7393` | `true` | 7393, 739, 73 and 7 are all prime |
| C | `29` | `true` | 29 and 2 are prime |
| C | `89` | `false` | deleting the last digit gives 8 |

These examples were written for this bank.

| Variant | Input | Output | Why |
|---|---|---|---|
| A | `1` | `0` | 1 is not prime |
| A | `23` | `5` | the upper end is included |
| B | `1` | empty line | there are no super primes up to 1 |
| C | `1` | `false` | 1 is not prime |
| C | `233` | `true` | 233, 23 and 2 are prime |

## Constraints

- Variant A: $1 \le n \le 10^9$, as the source states.
- Variant B: the source gives $10^{18}$ only as an example of how large `limit` can be.
- Variant C: $1 \le n \le 10^9$, which the source marks as an assumption.

## Variants

- **A, count:** return the number of super primes up to `n`. The original report only asked to find the super primes up to `n`. The source added the count, so the count is not confirmed.
- **B, list:** return the super primes up to `limit` in ascending order.
- **C, check:** test one number.

## Follow-ups

The sources show no follow-ups. The four below were added for practice.

1. You must answer very many count queries. What do you prepare in advance?
2. How far does the list go as `limit` grows without bound? Justify your answer.
3. How does your method change for another base, such as base 16?
4. What changes if digits are deleted from the left end instead?

## Assumptions

- **Base:** numbers are written in base 10, with no leading zeros.
- **Ends of the range:** both ends are inclusive. A super prime equal to `n` or `limit` is counted and listed.
- **Count output:** variant A returns the count. This comes from the source and not from the original report.
- **Invalid input for A and C:** `n` must be an integer of at least 1. Zero, negative numbers, booleans and non-integers raise `ValueError`.
- **Invalid input for B:** `limit` must be an integer of at least 0. The values 0 and 1 give an empty list. Negative numbers, booleans and non-integers raise `ValueError`.
- **Large inputs:** the code accepts values above the stated bounds, because Python integers have no fixed size.
- **Return types:** the list is a list of integers. The two format functions return the string without a trailing newline.
