# Solution for n014: Run a small instruction list, find its loop and repair it

**Clarifying questions:**

- Which line is "wrong": the line that is about to run twice, or the line that moves there? I would show both on a small example.
- Is exactly one line swapped, and may I test a swap by running the whole program again?
- Do I return the total when the repaired program stops, or the sum of all `plus` lines? The reports say it is the total at the stop.
- What happens on a jump before line 0, and is a jump far past the end a proper end?
- What should I return if two swaps both work, or if none does?

**Brute force:** Swap each `jump` or `next` line in turn, and run the whole program with a visited set. Keep the swaps that end. There are $n$ candidates and each run takes at most $n$ steps, so the time is $O(n^2)$ and the space is $O(n)$. This is short, and it is correct for the variant. The test file uses it as the reference.

**Optimal approach:** There are three steps.

1. **Detect:** Keep a program counter, a total and a set of visited lines. Before each move, check whether the target is already in the set. The target is the line that would repeat, and the current line is the one that closes the loop.
2. **Local repair:** At that moment, if the current line is a `jump` or a `next`, use its other target once and carry on. This is one extra condition inside the same loop.
3. **Find every valid swap:** The key insight is that a swap outside the executed lines changes nothing, because the run never reaches it. So the candidates are only the lines that ran. For a candidate line $i$, the new run is the old run up to $i$, then the other target $t$, then the original program from $t$. Suppose the original program ends from $t$. Then that path cannot pass through $i$, because the original program never ends from $i$. So the new total is `total on arrival at i` + `total added from t to the end`. The second part depends only on $t$, so we store it for each line and compute it once.

**Why it is optimal:** Consider the program `jump 0` followed by $n - 1$ `plus` lines. The only repair is line 0, and the total then depends on every `plus` operand. An algorithm that skips one line would give the same answer for two different operands on that line, so it would be wrong for one of them. Every correct algorithm therefore reads all $n$ lines in this case, and $O(n)$ time matches that bound.

**Complexity:** $n$ is the number of lines, and we count each integer addition as one step.

| Function | Time | Space |
|---|---|---|
| `parse_program` | $O(\text{text length})$ for operands of bounded size | $O(n)$ |
| `run_program` | $O(n)$ | $O(n)$ |
| `run_with_local_fix` | $O(n)$ | $O(n)$ |
| `find_repairs` | $O(n)$, plus a sort of the repairs | $O(n)$ |

The sort costs $O(r \log r)$ for $r$ repairs. A scan over the line numbers in order would remove it. The code keeps the sort because it is easier to read.

**Variants:**

1. **Find the wrong instruction:** `find_repairs` returns every swap that works. In a 55-minute round I would write the $O(n^2)$ version first, because it is only a loop around `run_program`:

```python
def find_repairs_simple(program):
    if run_program(program).status == HALTED:
        return []
    other = {OP_JUMP: OP_NEXT, OP_NEXT: OP_JUMP}
    repairs = []
    for i, (op, n) in enumerate(program):
        if op in other:
            changed = [*program[:i], (other[op], n), *program[i + 1:]]
            result = run_program(changed)
            if result.status == HALTED:
                repairs.append((i, result.accumulator))
    return repairs
```

**Follow-ups:**

1. **Why one repeated line proves an endless run:** The next line depends only on the current line. The total never affects the path. So a second visit to a line leads to the same lines in the same order, and the run repeats forever. In the other direction, a run that never repeats a line takes at most $n$ steps, so it must stop.
2. **Which rule to trust:** I trust the full check, because it tests whether the program ends. When the local rule ends the program, its line is one of the valid swaps, because the flipped line runs only once. The reverse is false. In Example 2 the wrong line is line 0, but the loop closes at line 2, so the local rule flips the wrong line. When several swaps work, as in Example 3, the file alone does not say which line was damaged. I would return all of them and ask for more evidence, such as an expected total.
3. **Millions of lines:** Use the $O(n)$ method above. It runs the program once and stores the total from each line to the end. The code walks with loops, so a long path does not hit Python's recursion limit.
4. **Constant extra memory:** Floyd's cycle finding works, because each line has one next line. If the run loops, the slow and fast pointers first meet inside the loop. Then restart one pointer at line 0 and move both one step at a time. They meet at the first line of the loop, which is `repeat_line`. This takes $O(n)$ time and $O(1)$ extra space for the pointers, but it runs lines more than once, so compute the total in a separate pass.
5. **Fewest swaps:** Treat lines as graph nodes. Each `jump` or `next` line has an edge of cost 0 to its normal target and an edge of cost 1 to its other target. A `plus` line has one edge of cost 0. A 0-1 breadth-first search from line 0 to the end gives the fewest swaps in $O(n)$. A path with no repeated line is enough, because removing a cycle never adds cost. So each line needs only one fixed meaning.
6. **A jump that depends on the total:** The line alone no longer decides the path. The state becomes the pair (line, total), and a repeated line no longer proves a loop. A repeated pair still does. The total can grow without limit, so a run may never repeat a pair and never end. In practice I would add a step limit and report "not finished" when the run reaches it.

**Pitfalls:**

- A negative target silently reads from the end of a Python list. Check `0 <= line` before every access.
- A repair that flips `repeat_line` is wrong. In Example 1 that turns line 1 into `jump 0`, which loops on itself.
- Every `jump` that goes backward looks suspicious, but only one line is swapped. Do not relabel the others.
- A `plus` line can close the loop, so the local rule needs a case for it.
- The flipped target can also be a visited line. Check it again after the flip.
- `str.isdigit` accepts digits from other scripts, so the parser matches the digits 0 to 9 only.
- Skipping a blank line in the middle would shift all later line numbers. The parser raises an error there.

**How to say it in the interview:**

1. "Let me restate the task. I run the lines, stop at the first repeat, repair one swapped line, and return the total at the stop."
2. "I want to agree on which line is wrong. The repeated line and the line that jumps to it are different, so here is a five-line example."
3. "The total never affects the path, so one repeated line proves a loop. I will use a visited set and check the target before I move."
4. "The repair rule is one extra condition at that check. I will code it, run the example by hand, and confirm the returned total."
5. "This local rule can miss the real swap. Here is a case, and the safe version tries each swap and checks that the program ends."
6. "That version is quadratic. If time allows, I can make it linear, because only executed lines matter and the total from each line to the end can be stored."
