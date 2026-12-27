# c026: Sort more numbers than memory can hold

**Metadata:** kind: coding | topic: heaps, top-k, intervals and sweep line | roles: SWE (C++) | level: Bachelor's tag | round: Citadel Securities initial phone screen | reported: Jul 2026 | mentions: 1

**Source:** a reported Citadel interview (Jul 2026). The candidate described the screen in only a few words. The source then adds a full practice statement, which I restate here. That statement also names the method to use, and solution.md covers the method so that this page does not give it away. The hint and test case panels of the source were closed.

## Problem

You must sort `n` integers, but the machine can hold only `m` of them in memory at one time. The rest have to wait in storage outside memory. Produce all `n` integers in ascending order, with every repeated value kept.

The practice version is a simulation, so it may keep the stored data in ordinary lists. It reads text and prints text:

- The input starts with `n` and `m`. The `n` integers follow, and they may be spread over several lines.
- The output is the `n` integers in ascending order, separated by single spaces.

Write two functions for this version:

- `sort_with_limit(values, m)` takes the integers and returns them as a sorted list.
- `sort_text(text)` takes the whole input text and returns the output line.

## Examples

**Example 1, from the source:**

```text
input:
8 3
5 1 9 2 8 3 7 4

output:
1 2 3 4 5 7 8 9
```

**Example 2, mine (several lines, repeated and negative values):**

```text
input:
5 2
3 -1
3
0 -1

output:
-1 -1 0 3 3
```

**Example 3, mine (no integers):** the input `0 1` gives an empty output line.

## Constraints

- $0 \le n \le 200000$
- $1 \le m \le \max(1, n)$
- $-10^9 \le x_i \le 10^9$

## Variants

The source shows no variants. This one is mine, because the simulation does not enforce the memory limit.

**Variant 1, real files:** Write `sort_file(in_path, out_path, m, max_open=16)`. The input file has one integer per line, and the output file must have the same integers in ascending order, one per line. The function obeys these rules:

- It holds at most `m` integers in memory at a time.
- It holds at least one integer for each file that it is reading, so it reads from at most `m` files at a time.
- It has at most `max_open` files open at a time, and this count includes the file being written.
- It leaves no temporary files behind.

## Follow-ups

The source shows no follow-ups. These are mine, and they are natural next questions for this problem.

1. What changes when `n` is far larger than `m * m`?
2. Where does the time go on a real disk, and how do you choose the buffer sizes?
3. How would you use several cores or several machines?
4. The integers lie between $-10^9$ and $10^9$. Can you use that range?
5. What changes if only the smallest `k` integers are needed?
6. What changes if you sort records by a key and equal keys must keep their input order?
7. The process crashes halfway through. What does the user see, and what can you reuse?

## Assumptions

- **Ties:** Equal integers are all kept. Nobody can tell equal integers apart, so their relative order does not matter.
- **Memory in the simulation:** `sort_with_limit` may hold all `n` integers, because its lists stand in for storage. Only `sort_file` enforces the limit.
- **Size of m:** `m` below 1 raises `ValueError`. A value of `m` above `n` is accepted and has no special effect. In `sort_file`, `m` below 2 raises `ValueError`, because this design compares two integers in memory.
- **Open files:** `max_open` below 3 raises `ValueError`, because this design needs at least three files open at once.
- **What counts as memory:** The limit counts integers that the program holds. It ignores the text buffers of open files and one integer in transit between a file and the program.
- **Bad text:** An integer is an optional minus sign followed by the digits 0 to 9. Any other token raises `ValueError`. In `sort_text`, a missing `n` or `m`, a negative `n`, or a count that differs from `n` also raises `ValueError`.
- **Range:** The code does not reject integers outside the stated range.
- **Input file:** Each line holds exactly one integer, and a blank line raises `ValueError`. The last newline is optional. An empty file gives an empty output file.
- **Output file:** `out_path` may equal `in_path`. If the input is bad, the function raises and leaves any existing file at `out_path` unchanged.
