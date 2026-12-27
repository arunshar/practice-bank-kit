# s061: Sort distinct integers from 0 to 32000 with very little memory

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not shown | **Round:** Azure storage hiring manager round, 30 minutes | **Reported month:** not shown | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Microsoft interview (month not shown). Only a short listing summary was available. It gives the value range, the rule that no value repeats, the two helpers and the wish for minimal memory. The source calls it a classic problem from Bell Labs and Jon Bentley. Everything else here is my own choice, and the Assumptions section lists those choices.

## Problem

A file holds integers in no particular order. Every integer lies between 0 and 32000, with both ends included, and no integer appears twice.

Write the same integers to an output file in increasing order. You may touch the files only through two helpers:

- `getNum()` reads the next integer from the input file.
- `putNum(x)` appends the integer `x` to the output file.

Use as little memory as you can.

In Python the helpers arrive as two functions. Write `sort_distinct(get_num, put_num)`. `get_num()` returns the next integer, or `None` when the input has ended. `put_num(x)` writes one integer. The function returns nothing.

## Examples

The source shows no examples. These are mine:

```text
input file: 5, 32000, 0, 17      -> output file: 0, 5, 17, 32000
input file: 3, 2, 1              -> output file: 1, 2, 3
input file: 0                    -> output file: 0
input file: (empty)              -> output file: (empty)
```

## Constraints

These come from the source:

- Every value is an integer from 0 to 32000, with both ends included.
- No value repeats.
- `getNum()` and `putNum()` are the only ways to reach the files.
- Memory should be minimal. The source gives no number.

These are mine:

- The input can be read once, from front to back.
- The tests feed a file that holds all 32,001 values and allow 16 KB of Python memory at the peak.

## Variants

The source shows no variants. These three are mine, for practice.

1. **Any range:** Write `sort_range(get_num, put_num, low, high)`. The values are distinct and lie from `low` to `high`, with both ends included. Either end may be negative. Input 3, -2, 0 with `low = -2` and `high = 3` gives -2, 0, 3.
2. **A hard memory limit:** Write `sort_in_passes(open_input, put_num, max_bytes)`. The values are distinct and lie from 0 to 32000, as before. The working storage may take at most `max_bytes` bytes, but the input can now be read again. Each call to `open_input()` starts a new pass and returns a fresh `get_num`. Use as few passes as your storage method allows, and return their number. The tests fix the expected counts, and a limit of 1000 gives 5 passes. One test sorts the full file with a limit of 500 and allows 4,000 bytes of Python memory at the peak.
3. **Bounded repeats:** Write `sort_with_repeats(get_num, put_num, max_repeats)`. Each value from 0 to 32000 may now appear up to `max_repeats` times, and the output keeps every copy. Input 7, 2, 7, 7 with `max_repeats = 3` gives 2, 7, 7, 7.

## Follow-ups

The source shows no follow-ups. All of these are mine.

1. Can a single pass use less memory than your solution?
2. The file holds only a few hundred numbers. Would you store them differently?
3. The values become arbitrary 32-bit unsigned integers. What changes?
4. The values are 64-bit, or each one carries a record. What changes?
5. How would you use several threads?
6. The process may crash while it writes the output. How do you keep the output file safe?
7. Why not call the library sort?

## Assumptions

- The source does not say how `getNum()` reports the end of the file. I chose `None` in Python. The code does not call `get_num` again after the first `None` of a pass.
- The input and the output are separate files.
- An empty input produces an empty output.
- 0 and 32000 are both valid values, so there are 32,001 possible values.
- The file does not start with a count, so the size is unknown until the end.
- A value outside the range, a `bool`, or any type other than `int` raises `ValueError`.
- A repeated value raises `ValueError` in `sort_distinct`, `sort_range` and `sort_in_passes`. More than `max_repeats` copies raises it in `sort_with_repeats`.
- `sort_distinct`, `sort_range` and `sort_with_repeats` write nothing when they raise `ValueError` for a bad value. `sort_in_passes` writes nothing when a value is out of range or has the wrong type. It may have written some smaller values before it finds a repeat.
- `low` and `high` must be integers with `low <= high`. `max_bytes` and `max_repeats` must be integers of at least 1. Anything else raises `ValueError` before any read.
- Every pass of `sort_in_passes` must return the same numbers. The code does not check this.
- The pass count depends only on `max_bytes`. An empty input takes the same number of passes as a full one.
- `max_bytes` covers the storage that remembers values. It does not cover loop variables or Python's own overhead for each object.
