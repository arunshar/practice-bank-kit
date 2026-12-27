# w058: Arithmetic mean of a list

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Data Science and Analytics, full time | **Level:** not stated | **Round:** online assessment | **Reported month:** Jul 2026 | **Mentions:** 1

**Source:** a reported Waymo interview (Jul 2026).

## Problem

Write `average(table)`. The argument `table` is a list of numbers. Return the arithmetic mean of those numbers. Return `0` when the list is empty.

The source also shows a text form. One line of input holds the numbers separated by spaces, and the output is their mean.

## Examples

These three examples come from the source.

| Input | Output |
|---|---|
| `average([1, 2, 3])` | `2.0` |
| `average([])` | `0` |
| the line `1 2 3` | `2.0` |

These examples are mine.

| Input | Output |
|---|---|
| `average([-5, 5])` | `0.0` |
| `average([1, 2])` | `1.5` |
| `average([7])` | `7.0` |
| an empty line | `0` |

## Constraints

The source gives no limits on the length of the list or the size of the values.

## Variants

The text form is the only variant that the source shows. The others are my practice additions.

1. **Text form (source):** `average_from_line(line)` takes the line of numbers and returns the text to print.
2. **Extreme floats (mine):** `precise_average(values)` returns the true mean rounded once to the nearest float, even for values of very different sizes.
3. **One value at a time (mine):** `RunningAverage` accepts values through `add(value)` and reports the current mean through `value()`. It also has a `count` attribute.
4. **Partial results (mine):** `combine_averages(parts)` takes `(mean, count)` pairs from separate batches and returns the mean of all the values.

## Follow-ups

The source shows no follow-ups. These are my practice questions.

1. What happens when the values are huge, such as two copies of `1e308`?
2. Can floating-point rounding change the answer, and how would you reduce the error?
3. How would you compute the mean of a stream that does not fit in memory?
4. The data sits on many machines. What does each machine need to send?
5. How should missing or non-numeric entries be handled?
6. When is the mean a poor summary, and what would you report next to it?

## Assumptions

- **Empty input:** The result is the integer `0`, as the source states. A non-empty list gives a float.
- **Item types:** The items of `table` are `int` or `float` values. The base function does not check types.
- **NaN and infinity:** The base function follows normal float arithmetic. The other variants raise `ValueError` for a value that is not finite.
- **Input changes:** No function changes its argument.
- **Text form:** Numbers are separated by any whitespace. A number uses the ASCII digits, with an optional sign, decimal point and exponent. Any other token raises `ValueError`, including `nan`, `inf`, `1_000` and a decimal too large for a float. A mean of huge integers that does not fit in a float also raises `ValueError`.
- **Text output:** The output is the Python string of the result, so it is `2.0` for a mean and `0` for a blank line.
- **Counts:** A count in `combine_averages` is a non-negative integer. A negative or non-integer count raises `ValueError`. A pair with count zero is ignored, and no remaining values gives `0`.
