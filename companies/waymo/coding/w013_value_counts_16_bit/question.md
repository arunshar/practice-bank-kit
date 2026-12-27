# w013: Count 16-bit values without a hash table

**Metadata:** kind coding, topic arrays, hashing and prefix sums, role Software Engineer (full time), level new grad, technical phone screen, reported Aug 2026, 1 mention.

**Source:** a reported Waymo interview (Aug 2026). The candidate's own report describes the task in a few sentences. The source page adds a cleaned-up full statement, and the Problem section below restates that statement. The whole interview lasted 45 minutes. A resume discussion and a 30 minute C++ lock debugging task came first, so this problem had less than 15 minutes. The candidate passed.

## Problem

You receive an array of n integers. Every integer is an unsigned 16-bit value, so it lies between 0 and 65535.

Find each distinct value that occurs in the array and the number of times it occurs. Report the values from smallest to largest. Leave out every value that does not occur.

Two rules apply:

- You may not use a hash table. In Python, this rules out `dict`, `set` and `Counter`.
- You may rely on the fixed upper limit of 65535.

The interview used C++. There the array may arrive as a pointer to the first element and a length, with no `std::vector` around it.

**Input format:** The first line holds the integer n. The second line holds the n integers, with spaces between them.

**Output format:** Print one line for each value that occurs. The line holds the value, one space, and its count.

**Functions to write:** `count_values(values)` returns a list of (value, count) pairs. `render_input(text)` takes the full input text and returns the full output text.

## Examples

**Example 1 (from the source):**

```text
Input:
8
5 1 5 65535 1 0 5 65535

Output:
0 1
1 2
5 3
65535 2
```

**Example 2 (added for this bank):** One value fills the whole array.

```text
Input:
4
7 7 7 7

Output:
7 4
```

**Example 3 (added for this bank):** The array is empty, so there is no output.

```text
Input:
0

Output:
```

## Constraints

- 0 <= n <= 1,000,000
- 0 <= nums[i] < 65536

## Variants

1. **The version in the interview (from the source):** The candidate first got the plain task of counting frequencies in a vector, with no ban on hash tables. The discussion of hash table weaknesses came next, and then the bounded version above.
2. **Pointer and length (from the source, function added for this bank):** Write `count_values_prefix(buffer, length)`. It counts only the first `length` items of `buffer`, as C++ code does with a pointer and a length. In C++, write `count_values(const std::uint16_t* nums, std::size_t n)`.
3. **32-bit values (added for this bank):** Write `count_values_32_bit(values)`. Each value now lies between 0 and 4294967295. The output rules stay the same, and hash tables are still banned.

## Follow-ups

1. (From the source) What is the weakness of a hash table? Answer from the way it is built.
2. (From the source) How can the bound on the values remove the risk of collisions?
3. (Added) Which integer type should hold a count, and what goes wrong if it is too small?
4. (Added) The array has only 50 items, and the function runs millions of times. What would you change?
5. (Added) Several threads must count one large array. How do you avoid a slow shared lock?

## Assumptions

- **Which bound matters:** The candidate's report says that the vector size is below 2^16. The source page bounds the values and allows n up to 1,000,000. This entry follows the source page.
- **Bad values:** A value below 0 or above 65535 raises `ValueError`. The values 0 and 65535 themselves are valid.
- **Types:** An item that is not an `int` raises `ValueError`. A `bool` also raises it, although Python treats `bool` as a kind of `int`.
- **Empty array:** `count_values([])` returns an empty list, and `render_input` returns an empty string.
- **Ties:** Two values may have the same count. The order depends only on the value, and each value appears once, so no tie rule is needed.
- **Input list:** The functions do not change the list that they receive.
- **Input text:** Any whitespace may separate the numbers. The second line may be missing when n is 0. A number uses only the digits 0 to 9, so a sign raises `ValueError`. Leading zeros are allowed.
- **Wrong number of items:** `render_input` raises `ValueError` if the text does not hold exactly n values.
- **Output text:** The lines are joined by one newline, with no newline after the last line.
- **Size limit:** The code does not reject n above 1,000,000.
- **Length argument:** `count_values_prefix` raises `ValueError` if `length` is negative or larger than the buffer. A length of 0 gives an empty list. Items after the first `length` are not checked.
