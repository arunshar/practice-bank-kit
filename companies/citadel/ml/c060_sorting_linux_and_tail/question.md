# c060: Sorting costs, Linux basics and reading the end of a huge file

- **Kind:** ml-fundamentals (spoken computer science fundamentals)
- **Topic:** arrays, hashing and prefix sums
- **Roles:** SWE
- **Level:** not stated
- **Round:** Citadel Securities HFT onsite round 3 in Singapore, 60 minutes, spoken only
- **Reported month:** not stated
- **Mentions:** 1
- **Difficulty:** not stated
- **Source:** a reported Citadel interview (month not stated)
- **Evidence limit:** Only a short, cut-off summary was available. The topics below are reported, but the exact wording of each question is not.

## Problem

You sit down for an hour of spoken questions and you submit no code. The interviewer moves across three areas and pushes for depth in each one.

1. **Sorting costs:** Compare the common sorting algorithms by time and space. Explain in detail when quicksort reaches its worst case.
2. **Linux basics:** Explain core operating system mechanisms. The report names shared memory and interrupts.
3. **The end of a huge file:** Design a tool that behaves like `tail -n`. It prints the last $n$ lines of a file that is far too large to read in full.

## Examples

The report shows no examples. These small cases were written for this bank, and they fix the meaning of a line for part 3.

| File content | n | Output |
|---|---|---|
| `a\nb\nc\n` | 2 | `b\nc\n` |
| `a\nb\nc` | 2 | `b\nc` |
| `a\n\n` | 1 | `\n` (the last line is empty) |
| `a\nb\n` | 5 | `a\nb\n` |
| empty file | 3 | nothing |

## Constraints

- The round lasts 60 minutes and the answers are spoken.
- The file in part 3 is very large. The report gives no size, no line length and no limit on $n$.
- The report gives no memory limit or latency target.

## Variants

The report shows no variants. Entry c008 holds the coding version, which prints a whole file from its last line to its first. That entry also records `tail -n` as a related HFT onsite question in Singapore.

## Follow-ups

The report shows no follow-ups. The following ones are likely, and they were written for this bank. `answer.md` answers each of them.

1. Which inputs make quicksort quadratic, and how do library sorts prevent that?
2. What happens to quicksort when every key is equal?
3. Why can no comparison sort beat $n \log n$, and how does radix sort avoid that limit?
4. How do two processes synchronize inside shared memory, and what happens if one of them crashes while it holds a lock?
5. What may an interrupt handler do, and why does the kernel split the work into two halves?
6. How would you keep interrupts away from a latency-critical thread?
7. How does `tail` change when the input is a pipe, when one line is enormous, or when $n$ is in the billions?
8. How would you follow a file that is still growing and may be rotated?

## Assumptions

- **Question list:** The full list was not shown. This entry covers the four named topics and the closest supporting ideas, such as virtual memory and context switches.
- **Format:** No code is required. The short Python function in `answer.md` is there only to make the design exact.
- **Sorting model:** Cost means comparisons in the random-access model unless the answer names moves, cache misses or disk passes.
- **Quicksort version:** The baseline is the textbook in-place version with one pivot. Pivot rules and partition schemes are stated each time.
- **Platform:** The machine runs modern Linux on x86-64 with 4 KB base pages and 64-byte cache lines.
- **Line definition:** A line ends with the byte `\n`. A last line without `\n` still counts as a line, as it does in GNU `tail`.
- **Encoding:** The text is ASCII or UTF-8, so the byte `0x0A` always means a newline.
- **File access:** The file is a regular, seekable file. Pipes are handled as a separate case.
- **Changing file:** The tool reads the size once at the start and ignores bytes that are appended later. Follow mode is a separate feature.
- **Edge values:** The tool prints nothing for $n = 0$, and it prints the whole file when $n$ exceeds the number of lines.
