# c019: Five short Python tasks for an SRE screen

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Infra Eng (SRE) | **Level:** not stated | **Round:** first technical screen on CoderPad, 60 min shared with a spoken system design (c052) | **Reported:** Aug 2026 | **Mentions:** 1

**Source:** a reported Citadel interview (Aug 2026). The source gave all five task statements, six examples and some coaching notes.

## Problem

Write five small, independent Python functions. Tasks 1 and 3 print to standard output. Tasks 2, 4 and 5 return a value and print nothing.

1. **Repeat a message:** `print_repeated(n, message)` prints `message` `n` times. One blank line separates each copy from the next one.
2. **Squares backwards:** `squares_reversed(numbers)` returns a new list with the square of every number. The square of the last number comes first.
3. **FizzBuzz:** `print_fizzbuzz(n)` prints the values from 1 to `n`. A multiple of 3 becomes `Fizz`, a multiple of 5 becomes `Buzz`, and a multiple of both becomes `FizzBuzz`.
4. **Word counts:** `count_words(text)` returns a dictionary that maps each word of `text` to the number of times it occurs.
5. **Second-largest distinct value:** `second_largest(numbers)` returns the second-largest value among the distinct integers in the list. It returns `None` when the list has fewer than two distinct values.

## Examples

These examples come from the source.

| Task | Input | Result |
|---|---|---|
| 2 | `[1, 2, 3]` | `[9, 4, 1]` |
| 3 | `n = 5` | prints `1`, `2`, `Fizz`, `4`, `Buzz` |
| 4 | `"the cat sat on the mat"` | `{"the": 2, "cat": 1, "sat": 1, "on": 1, "mat": 1}` |
| 5 | `[3, 1, 4, 4, 5, 5, 2]` | `4` |
| 5 | `[7, 7, 7]` | `None` |
| 5 | `[-1, -2]` | `-2` |

These examples are mine. `\n` is the newline character.

| Task | Input | Result |
|---|---|---|
| 1 | `n = 3`, `"hi"` | prints `hi\n\nhi\n\nhi\n` |
| 1 | `n = 1`, `"hi"` | prints `hi\n` |
| 2 | `[]` | `[]` |
| 4 | `"The the end."` | `{"The": 1, "the": 1, "end.": 1}` |
| 5 | `[]` | `None` |

## Constraints

- The source states no size limits.
- The five tasks share one hour with a system design discussion, so each one should take only a few minutes. The source does not give an exact split.
- The input list or string must not change.
- The practice file uses only the standard library.

## Variants

The source shows no variants. Both of these are mine.

- **Normalized word counts:** `count_words_normalized(text)` ignores letter case and punctuation. For example, `"The the end. Don't end!"` gives `{"the": 2, "end": 2, "don't": 1}`.
- **k-th largest distinct value:** `kth_largest_distinct(numbers, k)` returns the k-th largest distinct integer, or `None` when there are fewer than `k` distinct values. For example, `[3, 1, 4, 4, 5, 5, 2]` with `k = 3` gives `3`.

## Follow-ups

The source shows no follow-ups for the coding part. The round then moves to the design question c052. All of these are mine.

1. What is the difference between printing a result and returning it, and how do you test a function that prints?
2. Which inputs do you try first on task 5, and what mistake does each one expose?
3. What are the time and extra memory of your task 5, and can you improve them?
4. How would you change FizzBuzz so that new rules, such as 7 to `Bazz`, need no new branches?
5. How would you count words in a log file that is larger than memory?

## Assumptions

- **Order of arguments:** Task 1 takes `n` first and `message` second, in the order that the source names them.
- **Range of n:** `n = 0` prints nothing in tasks 1 and 3. A negative `n` raises `ValueError` before any output.
- **Blank lines in task 1:** Every copy ends with one newline. There is no blank line before the first copy or after the last copy.
- **Message content:** The message is printed exactly as given. A message that ends with its own newline therefore shows one more empty line, and an empty message prints as an empty line.
- **FizzBuzz layout:** Each value goes on its own line. The source writes its example with commas, and this bank reads that as a list of lines.
- **Numbers in task 2:** Integers and floats are both legal, and duplicates stay. The result has the same length as the input.
- **Words in task 4:** A word is a longest run of characters without whitespace, where whitespace is what `str.split()` with no argument uses. That includes tabs, newlines and the no-break space. Case and punctuation count, so `The` and `the` differ and `end.` keeps its period.
- **Empty text:** Empty or all-whitespace text gives an empty dictionary.
- **Ties in task 5:** Equal values count once, so `[5, 5, 4]` gives `4`.
- **Words in the normalized variant:** A word is a run of letters and digits, as `str.isalnum` defines them. A straight apostrophe (`'`) stays only when it stands between two such characters. Every other character separates words, including underscores, hyphens and curly apostrophes. Keys use `str.casefold()`.
- **Range of k:** `k` below 1 raises `ValueError`, even for an empty list.
