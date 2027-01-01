# c008: Print the lines of a file from last to first

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE (C++), SDE intern | **Level:** intern for one phone screen, not stated for the rest | **Round:** phone screen, and an HFT onsite in Singapore for the last-n version, 60 min | **Reported:** May 2026 | **Mentions:** 2

**Source:** a reported Citadel interview (May 2026). The source gave a short task statement, a ladder of follow-ups and some coaching notes. It showed no sample input or output. In the intern phone screen, the interviewer reportedly taught the candidate `seekg` and `tellg` during the round. A spoken round, kept in this bank as c060, also asks for the design of the last-n version.

## Problem

You receive the path of a text file. Print the lines of the file in the opposite order, so the last line comes out first and the first line comes out last. The characters inside each line keep their normal order. The Unix command `tac` does this job.

Start with the simplest version that is correct. The interviewer then tightens the limits step by step, as the Constraints section describes.

## Examples

The source shows no examples. All of these are mine. `\n` is the newline byte.

| File content | Printed output | Point of the example |
|---|---|---|
| `red\ngreen\nblue\n` | `blue\ngreen\nred\n` | This is the normal case. |
| `red\ngreen\nblue` | `blue\ngreen\nred\n` | The last line has no newline in the file. |
| `a\n\nb\n` | `b\n\na\n` | An empty line in the middle is a line. |
| `\n` | `\n` | The file holds one empty line. |
| (empty file) | (nothing) | The file holds no lines. |

For the last-n variant, the file `red\ngreen\nblue\n` with `n = 2` prints `green\nblue\n`.

## Constraints

- **Step 1:** Any correct version is accepted, and memory is not limited.
- **Step 2:** Extra memory must be $O(1)$. The program may not hold the whole file, or all of its lines, in memory.
- **Step 3:** The file can be very large, so reduce the running time or the cost of input and output.
- **Language:** The reported phone screen was for a C++ role, so expect to write C++.

The practice file asks for these functions. Each one writes bytes to `out`, a binary output stream.

- `print_reversed_simple(path, out)` solves step 1.
- `print_reversed(path, out, buffer_size)` solves steps 2 and 3. No single read may ask for more than `buffer_size` bytes.
- `print_reversed_alternative(path, out)` gives the same output through a second way of accessing the file.
- `print_last_lines(path, n, out, buffer_size)` solves the variant below. No single read may ask for more than `buffer_size` bytes here either, and the extra memory must stay $O(1)$.

## Variants

- **Last n lines (reported at the HFT onsite):** Print only the last `n` lines of a file that may be huge, in their original order, as `tail -n` does. Say which optimizations from the main problem still apply.

## Follow-ups

1. How do you reach $O(1)$ extra memory?
2. What do you change to make the program fast on a very large file?
3. Can you offer another approach, and what does it cost?
4. What does `seekg(0, std::ios::end)` do, and how do you read the current position in the file?
5. Which other `ifstream` calls does your solution need, and how do you know how many bytes a read returned?
6. (Mine) What happens when one line is longer than your buffer?
7. (Mine) What happens when the input is a pipe, or when another process appends to the file while you read it?

## Assumptions

- **Line separator:** Only the byte `\n` ends a line. A carriage return is ordinary content, so it stays inside its line.
- **Missing final newline:** The source does not specify this case. Here every printed line ends with exactly one `\n`, even when the last line of the file had none.
- **Final newline present:** A newline at the very end closes the last line. It does not start another empty line.
- **Empty file:** The program prints nothing.
- **Encoding:** The program copies raw bytes. This is safe for ASCII and UTF-8, and UTF-16 is out of scope.
- **Range of n:** `n = 0` prints nothing. When `n` is at least the number of lines, the whole file is printed. A negative `n` raises `ValueError`.
- **Range of buffer_size:** Any value of at least 1 is legal. Zero or a negative value raises `ValueError`.
- **Order of checks:** Arguments are checked before any output is written. A missing file raises `FileNotFoundError`.
- **Meaning of O(1) memory:** Memory may depend on `buffer_size`, but it may not grow with the file size, the number of lines or the longest line.
- **Input type:** The path names a regular file that supports random access. The file does not shrink during the run, and bytes appended after the start are ignored.
