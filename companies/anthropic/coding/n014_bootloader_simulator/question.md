# n014: Run a small instruction list, find its loop and repair it

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** not stated | **Round:** phone screen and onsite coding, 55 minutes | **Reported:** Jul 2026 | **Mentions:** 3 | **Difficulty:** medium

**Source:** a reported Anthropic interview (Jul 2026). A full page with the task and notes was available. It shows no input and output example and no function signatures.

## Problem

A text file holds a tiny program. Each line has one operation and one signed integer. The machine has a single running total, which starts at 0, and it starts on the first line.

- `plus n` adds `n` to the total and moves to the following line.
- `next n` moves to the following line. The number has no effect.
- `jump n` moves `n` lines away from the current line, so line `i` leads to line `i + n`.

The program ends properly when it moves past the last line. It is stuck when it is about to run a line that it has already run. Someone swapped the words `jump` and `next` on one line of the file, and the program is stuck because of that.

**Part 1:** Run the program and report the loop. Report the line that is about to run a second time.

**Part 2:** Repair the run on the spot. When a `jump` is about to land on a line that already ran, treat it as a `next`. When a `next` is about to move to a line that already ran, treat it as a `jump`.

**Part 3:** Return the total at the moment the repaired program stops. This is the total of the `plus` lines that really ran. It is not the sum of every `plus` line in the file. The reports say that partial progress was accepted.

Write these functions. The source gives no signatures, so these are ours.

- `parse_program(text)` returns a list of `(op, operand)` instructions.
- `run_program(program)` returns `(status, accumulator, repeat_line, last_line)`. The status is `"halted"`, `"looped"` or `"bad_jump"`.
- `run_with_local_fix(program)` applies the Part 2 rule at most once and returns `(run, flipped_line)`. The answer to Part 3 is `run.accumulator`.
- `find_repairs(program)` answers the variant below. It returns `(line, accumulator)` for every single swap that makes the program end.

## Examples

The source shows no example. All four examples are ours. Lines are numbered from 0.

**Example 1:**

```
0  plus 5
1  next 0
2  plus 3
3  jump -2
4  jump 2
5  plus 100
6  plus 10
```

- `run_program` gives `("looped", 8, 1, 3)`. Line 3 is about to move to line 1 again.
- `run_with_local_fix` gives `(("halted", 18, None, 6), 3)`. The total is 18, while the sum of all `plus` lines is 118.
- `find_repairs` gives `[(3, 18)]`.

**Example 2:**

```
0  next 4
1  plus 2
2  jump -1
3  jump -3
4  plus 7
```

- `run_program` gives `("looped", 2, 1, 2)`.
- `run_with_local_fix` gives `(("looped", 2, 0, 3), 2)`, so the program is still stuck after the repair.
- `find_repairs` gives `[(0, 7)]`.

**Example 3:**

```
0  plus 5
1  next 4
2  plus 3
3  jump -2
4  plus 10
```

- `run_with_local_fix` gives `(("halted", 18, None, 4), 3)`.
- `find_repairs` gives `[(1, 5), (3, 18)]`. Two different swaps end the program.

**Example 4:**

```
0  jump 3
1  next 5
2  plus 1
3  jump -2
```

- `run_program` gives `("looped", 1, 3, 2)`. A `plus` line causes the repeat.
- `run_with_local_fix` gives `(("looped", 1, 3, 2), None)`, because a `plus` line has no opposite.
- `find_repairs` gives `[(1, 0), (3, 0)]`.

## Constraints

The source states no limits. We use these.

- The program has 0 to 100,000 lines.
- An operand is an optional `+` or `-` followed by ASCII digits. It may be 0, and it may point outside the program.
- The functions do not change their input.

## Variants

1. **Find the wrong instruction (reported, virtual onsite):** The first part asks only for the loop. The second part says that one instruction is wrong and asks which one. `find_repairs` answers this one.

## Follow-ups

The source says that no full set of follow-ups is known, because candidates used all their time on the base problem. These follow-ups are ours.

1. Why does one repeated line prove that the program never ends?
2. The Part 2 rule and the variant can disagree. Which one do you trust, and what do you do when several swaps work?
3. The program has millions of lines. Can you find every valid swap without a full run for each one?
4. Can you detect the loop with constant extra memory?
5. What if more than one line may be swapped, and you want the fewest swaps?
6. What changes if a new operation jumps only when the total is negative?

## Assumptions

1. **Line numbers:** Lines count from 0, and results use the same numbers.
2. **Which line is the bad one:** The source calls the bad line the first line that would run twice. Its repair rule acts on the line that is making the move. These are different lines in Example 1 (line 1 and line 3). We report both, as `repeat_line` and `last_line`, and the repair acts on the line that is making the move.
3. **Number of repairs:** Only one line is swapped, so `run_with_local_fix` flips at most once. If a repeat is still about to happen, it stops with `"looped"` and returns the total reached so far.
4. **A `plus` line that causes the repeat:** It has no opposite, so the local rule does nothing and the status is `"looped"`.
5. **End of the program:** A move to any line number at or beyond the line count ends the program properly. This includes the number exactly equal to the line count.
6. **Move before line 0:** The source does not cover it. The run stops with `"bad_jump"`, and that is never a proper end. `find_repairs` also looks for a swap that repairs such a program.
7. **`jump 0`:** It leads to its own line, so it is a loop.
8. **Empty program:** It ends at once with total 0, and `last_line` is `None`.
9. **Several valid swaps, or none:** `find_repairs` returns all of them sorted by line. It returns an empty list when nothing works or when the program already ends.
10. **Input format:** Operations are lowercase. Blank lines at the end are ignored. A blank line elsewhere, an unknown operation, or a malformed number raises `ValueError`.
