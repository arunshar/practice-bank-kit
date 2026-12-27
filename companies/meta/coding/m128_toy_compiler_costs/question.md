# m128: Infer the instruction costs of a toy compiler

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE, MLE, Infrastructure Engineer | level not stated | round onsite AI-enabled coding, 60 minutes | reported Apr 2026 | mentions 2 | difficulty hard and frequency Low (source tags)

**Source:** a reported Meta interview (Apr 2026). Only a short summary of the task was available. The starter code, most instruction files and most test values are unknown.

## Problem

You receive a small starter project. A few folders each hold a `test.py`, an `instructionN.txt` file and a `src/` skeleton. Each instruction file is straight-line code. Each line assigns one name, for example `res1 = var1 + var2`.

Implement `extract_time_and_mem_cost(instruction_file)`. It takes the path of one instruction file and returns the pair `(time, mem)`.

The prompt does not say what `+`, `-`, `*`, `/` or `=` cost. The unit tests assert numeric results, and your function must match them.

The practice version also asks for the functions below. I added them, and the source does not show them.

- `program_cost(text, costs=None)` returns `(time, mem)` for program text. `costs=None` means the costs that the tests expect.
- `operator_counts(text)` returns a dict with the keys `+ - * / =` and the number of times each appears.
- `infer_costs(samples)` takes `(text, total_time)` pairs. It returns a dict of every operator cost that the pairs fix to one value.
- `predict_time(samples, text)` returns the time of `text` if the pairs fix it to one value, and `None` otherwise.
- `earliest_finish_time(text, costs)` and `peak_values_held(text)` are described under Variants.

## Examples

**From the source:** this is the only instruction file shown.

```text
res1 = var1 + var2
res2 = var3 - var4
res3 = res2 + var5
res  = res1 + res3
```

**From the source:** a test has the shape `assert extract_time_and_mem_cost('test/instruction1.txt') == (14, ...)`. The memory value is elided. The source does not say that this file is the one above.

**Mine (practice data):** these pairs of program and total time stand in for the hidden test files. A semicolon in the table marks a line break in the file.

| Program | Total time |
|---|---|
| `x = y` | 1 |
| `t = u + v` | 2 |
| `a = b + c; d = a - c; e = d` | 5 |
| `w = x * y` | 6 |
| `p = q * r; s = p / q` | 12 |

## Constraints

The source gives no limits and no memory rule. Every rule below is a practice assumption of mine.

- A line is `name = operand` or `name = operand op operand`, where `op` is one of `+ - * /`. Spaces are optional.
- A name is a valid Python identifier. A literal is a run of the ASCII digits 0 to 9.
- The minus sign may be the ASCII hyphen or the Unicode minus sign (U+2212).
- Blank lines are ignored. An empty program returns `(0, 0)`.
- Any other line raises `ValueError`.
- The time of a line is the cost of `=` plus the cost of its operator, if it has one. The total time is the sum over all lines.
- `mem` is the number of distinct names that appear anywhere in the program. Literals do not count.
- A cost mapping that lacks a needed operator, or holds a negative value for one, raises `ValueError`.
- `infer_costs` raises `ValueError` if the pairs contradict each other or if a cost that they fix is negative. `predict_time` also raises it if the time that they fix is negative. Neither function searches further for a set of non-negative costs.
- A fixed value that is not a whole number is returned as a `fractions.Fraction`.

## Variants

The source shows no variants. I added these two.

- **Unlimited parallel units:** `earliest_finish_time(text, costs)` returns the earliest time at which every line can be finished. A line starts after the lines that produced the values it reads. Values that no earlier line produced are ready at time 0. Only reads of earlier results create waiting, so reusing a name creates none.
- **Fewest storage slots:** `peak_values_held(text)` returns the largest number of values that must be held at once, with lines run in order. A value is held only while a later line still reads it. The target of the last line is the program result and is held to the end. An input is held from the start. A line may store its result in a slot that its own operands just freed. A result that nothing reads still needs a slot at the moment it is written.

## Follow-ups

The source lists no follow-ups. These are mine.

- Which costs can the tests fix, and which can they not fix?
- What do you do if two test files contradict every choice of costs?
- How would the design change with more operators or longer expressions?
- How do you keep your context if the AI model fails in the middle of the round?

## Assumptions

- **Costs:** the source also states the values that match its assertions. They are in `solution.md`, so derive the costs from the practice table before you read it.
- **The value 14:** the source does not tie it to the shown file, so do not force your code to give 14 for that file.
- **Parameter name:** the source writes `instruction_file` in one place and `instruction` in another. I use `instruction_file`, a path.
- **Memory rule:** unknown in the source. I count distinct names. In the real round, read the assertions and ask.
- **Line grammar, errors and literals:** they follow the Constraints section.
- **Title:** the source heading speaks of compiler optimization, but the described work is cost extraction.
