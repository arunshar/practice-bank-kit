# m049: Script that warns after repeated threshold breaches

**Metadata:** kind coding | topic arrays, hashing and prefix sums | difficulty medium (bank estimate, the source gives none) | roles MLE, Production Engineer | level not confirmed, and the candidate guessed E5 or above | round technical phone screen | reported Jun 2026 | mentions 1

**Source:** a reported Meta interview (Jun 2026). The candidate gave a short description and one sample of the data. A later write-up in the same source added the flag names, the message text, the example and the limits, so those details are not confirmed as the interviewer's. A separate trend table lists the task for production engineers, and it shows only a title and keywords.

## Problem

Write a command-line script that watches one column of a text stream, such as the output of `vmstat`. Each line is split into fields at whitespace. The script gets three settings:

- `n` is the column to watch, and the first column is number 1.
- `threshold` is a number.
- `x` is how many breaches are needed before the warning.

A line is a breach when the number in column `n` is strictly greater than `threshold`. Skip a line that has fewer than `n` fields. Also skip a line whose field `n` is not a number, which covers the header lines. The breaches add up over the whole stream and do not have to be next to each other.

When breach number `x` arrives, print one warning and stop. Print nothing if the stream ends first. The interview asked for the complete main function, so your code must read the arguments and handle standard input.

Write these functions. Their names and signatures are mine:

- `parse_number(text)` returns the exact value of a plain decimal number as a `Decimal`, or `None` when the text is not one.
- `find_alert_line(lines, column, threshold, count)` returns the 1-based number of the line that holds breach number `count`, or `None`. Every line counts in the numbering, including skipped ones.
- `warning_text(column, threshold, count)` returns the message.
- `main(argv, stdin, stdout)` runs the script and returns the exit status. All three arguments default to the real ones.

## Examples

**From the source:** The settings here are `n = 3`, `threshold = 100` and `x = 2`.

```text
procs -----------memory---------- ---swap-- -----io---- -system-- -------cpu-------
r  b   swpd   free   buff  cache   si   so    bi    bo   in   cs us sy id wa st gu
2  0   101  5630832
1  0    99  5630832
2  0   200  5630832
```

The output is below. The values 101 and 200 are breaches, and 99 is not.

```text
WARNING: column 3 exceeded 100 at least 2 times
```

The command form from the source is `python monitor.py --column n --threshold threshold --count x < input.txt`.

The candidate's own data row had 18 fields:

```text
2  0 16777204 5630832  11664 31419024    9   26   245  1775 10371   11  4  1 94  1  0  0
```

**Mine:** Each row lists the values of column 1, one per line.

| Values | `threshold` | `x` | Deciding line | Reason |
|---|---|---|---|---|
| `9, 1, 9, 1, 9` | 5 | 3 | 5 | The breaches do not have to be neighbors. |
| `5, 5.0, 4` | 5 | 1 | none | An equal value is not a breach. |
| `9, 1, 9` | 5 | 3 | none | Only two breaches arrive. |
| `nan, 99%, 99` | 5 | 1 | 3 | The first two fields are not plain numbers. |

## Constraints

These limits come from the source:

- The stream has up to $10^6$ lines, and each line has up to $10^4$ characters.
- `n` and `x` are positive integers.
- The log may be too big for memory, so the script must handle it as it arrives.

## Variants

1. **Settings on the first line (source):** When no flag is given, the first line of standard input is `n threshold x`, and the data starts on the second line. For the source example, that first line is `3 100 2`.
2. **Short command (source):** The candidate's own example was `vmstat | python alert.py --col 4 --threshold 100`. It uses `--col` and gives no count, so `main` must accept this form too.
3. **Breaches in a row (mine):** Write `find_streak_alert_line(lines, column, threshold, count)`. It returns the line that completes `count` breaches in a row, or `None`.
4. **Recent readings only (mine):** Write `find_recent_alert_line(lines, column, threshold, count, recent)`. It returns the first line where at least `count` of the last `recent` readings are breaches, or `None`.

For the column values `9, 1, 1, 9, 1, 9` with threshold 5, variant 4 with `count = 2` and `recent = 3` gives line 6. With `recent = 4` it gives line 4. Both results are mine.

## Follow-ups

The source shows no follow-ups. These are mine:

1. How would you test this script?
2. The script runs as `vmstat 1 | python monitor.py ...` and the warning comes late. Where can the delay come from?
3. How would you keep watching after the first warning without flooding the reader?
4. How would you let the user name the column, such as `free`, and not give a number?
5. How would you watch many columns or many machines?
6. What should the exit status be?

## Assumptions

- **Tie rule:** A value equal to the threshold is not a breach.
- **Cumulative rule:** The candidate's report says that the count is cumulative, so breaches do not have to be consecutive in the base problem.
- **Numbers:** A number has an optional sign, ASCII digits, an optional fraction and an optional exponent. The texts `nan`, `inf`, `1_000`, `1,000`, `99%` and `0x1f` are not numbers. A number whose exponent does not fit in Python's `Decimal` is also treated as not a number.
- **Exact comparison:** Values are compared exactly, so 9007199254740993 is greater than 9007199254740992.
- **Empty input:** An empty stream or a blank line has no readings, so it never causes a warning.
- **Bad settings:** In the functions, a column, count or `recent` that is not a positive integer raises `ValueError`. So does a threshold that is not a finite number, and so does `recent` below `count`. `True` is not accepted as an integer.
- **Bad settings in `main`:** The script prints a usage error to standard error and exits with status 2. An empty input with no flags is also a usage error, because the settings are missing.
- **Which form applies:** If any flag is given, all of standard input is data. `--column` and `--threshold` must come together. A missing `--count` means 1.
- **Message:** The text is `WARNING: column {n} exceeded {threshold} at least {x} times`, on standard output. The threshold is printed as the user typed it, so `2.50` stays `2.50` and `1e3` stays `1e3`. The word "times" stays plural when `x` is 1.
- **Exit status:** The status is 0 with or without a warning, because the source asks only for the printed line.
- **Skipped lines in variants 3 and 4:** A skipped line is not a reading. It does not break a run, and it does not use up one of the `recent` places.
- **Start of variant 4:** The rule can hold before `recent` readings have arrived, as long as `count` breaches are already there.
