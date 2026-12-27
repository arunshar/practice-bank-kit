# p052: Happy number service at very high traffic

**Metadata:** kind coding, topic arrays, hashing and prefix sums, role SWE, level senior, round onsite coding, difficulty easy, reported May 2026, 1 mention, reported frequency single report.

**Source:** a reported Apple interview (May 2026). The sources are a question page and one candidate report for a senior ASE role in Core Services. The report tags its season as October to December 2025, and its heading says phone screen, while the question page says onsite coding. The source gave no hint, no solution and no test cases.

## Problem

Start with a positive integer. Add up the squares of its decimal digits, and use that sum as the next number. Keep doing this.

Some starts arrive at 1, and such a number is called happy. Every other start ends up going around a loop of values that does not contain 1, and such a number is not happy.

Write `is_happy(n)`, which returns `True` when `n` is happy and `False` when it is not. The interviewer calls this a service, so expect to discuss how it runs after the function works.

`digit_square_sum(n)` does one replacement, and it is also part of the exercise.

## Examples

The first two examples come from the source. The other three are mine.

| Input | Output | Values along the way |
| --- | --- | --- |
| 19 | `True` | 19, 82, 68, 100, 1 |
| 2 | `False` | 2, 4, 16, 37, 58, 89, 145, 42, 20, 4, and so on |
| 1 | `True` | 1 |
| 7 | `True` | 7, 49, 97, 130, 10, 1 |
| 1000000000000000000 | `True` | $10^{18}$, 1 |

The source gives only the answer for input 2, and I added its values.

## Constraints

- $n$ is a positive integer that fits in 64 bits, for example $1 \le n \le 10^{18}$. This limit appears in the structured summary of the report. The candidate's own text does not state it.

## Variants

1. **Fixed memory:** Write `is_happy_fixed_memory(n)`. It gives the same answers as `is_happy`, but it may keep only a fixed number of integers. The question page suggests practicing this version too.
2. **The service:** Write a class `HappyNumberService`. `answer(n)` returns the answer for one number, and `answer_many(numbers)` returns a list of answers in the same order. Many threads share one object. The scaling follow-up comes from the source, and the class shape is mine.
3. **Count the replacements:** Write `steps_to_fall_below(n, bound)`, which returns how many replacements `n` needs before its value is less than `bound`. For example, `steps_to_fall_below(10**18 - 1, 1000)` is 2. This function is my addition, and it lets you check your answer to follow-up 2.
4. **Very long numbers:** Write `is_happy_decimal(text)` for a number that arrives as a string of digits, perhaps a million of them. This variant is my addition.

## Follow-ups

The first five come from the source. The last two are mine.

1. The service must now handle billions of requests. The question page and the candidate's own text give no time unit, and the structured summary says billions per second. What do you change?
2. Why do values fall so quickly into a small range, such as below 1,000?
3. How does that fact help you prepare answers in advance?
4. How large should the cache be, and how do you update it?
5. What do you have to do about concurrency?
6. Would you put the answers in a shared cache such as Redis?
7. How would you test and monitor the service?

## Assumptions

1. **Base:** Digits are decimal digits.
2. **The number 1:** It is happy, because the process is already at 1.
3. **Bad numbers:** Zero, negative numbers, floats, strings, `None`, `True` and `False` raise `ValueError`. This holds for every function that takes an integer.
4. **Upper limit:** The code accepts integers above 64 bits and still gives the right answer. The 64-bit limit matters only for the speed discussion.
5. **Meaning of below:** In variant 3, below means strictly less than. A start that is already below the bound needs 0 replacements, and a value equal to the bound still needs one.
6. **Smallest bound:** In variant 3, `bound` is an integer of at least 5, and anything smaller raises `ValueError`. Some starts never go below 4, so a smaller bound could run forever.
7. **Batches:** `answer_many` keeps order and duplicates. An empty batch gives an empty list. One bad number raises `ValueError` for the whole batch.
8. **Text format:** In variant 4, only the ten ASCII digits are allowed, and leading zeros are fine. An empty string, a sign, a space, a non-ASCII digit, a text with value zero or a non-string raises `ValueError`.
9. **Traffic:** I answer the harder reading, which is billions of requests per second.
