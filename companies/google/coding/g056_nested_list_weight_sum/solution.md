# g056: Solution notes

**Clarifying questions:**

- Can integers be negative or zero, and how large can they get? This decides the result type in a typed language.
- Can a list be empty, and can empty lists appear inside other lists?
- How deep can the nesting go? A depth in the thousands rules out plain recursion in Python.
- For the string version, can there be spaces, negative signs or malformed input? Should malformed input raise an error?
- Is the input always a single top-level list, or can it be a bare integer?

**Brute force:**

The direct approach is already close to optimal. A weaker version first computes the depth of every integer in one pass, stores the pairs in a list, and then sums them in a second pass. That still takes $O(n)$ time but uses $O(n)$ extra memory for the pairs. For the string follow-up, a weaker version first parses the whole string into a nested list and then runs DFS. That takes $O(L)$ time for a string of length $L$, but it builds an $O(L)$ structure that the problem does not need.

**Optimal approach:**

The key insight is that each integer's contribution depends only on its own depth. So any traversal that knows the current depth when it reaches an integer can add `value * depth` right away and keep a single running total.

- **DFS:** Call `walk(list, depth)`. For each item, add `item * depth` when it is an integer, or recurse with `depth + 1` when it is a list.
- **BFS:** Put the top-level items in a queue with `depth = 1`. Process the whole level, push the children of every sublist into the next level, and then raise the depth by one.
- **String parser:** Scan the characters once and keep four pieces of state: the depth, the buffered number, its sign, and a flag that says a number is buffered. At `[` raise the depth. At a digit extend the number. At `,` flush the number. At `]` flush the number first and then lower the depth. At the end of input flush once more. A flush adds `sign * num * depth` only when the flag is set, so empty lists and `],` sequences add nothing.

Hand trace of `[2, [91]]`:

| Char | Depth | Buffer | Sum |
| --- | --- | --- | --- |
| `[` | 1 | none | 0 |
| `2` | 1 | 2 | 0 |
| `,` | 1 | none | 2 |
| `[` | 2 | none | 2 |
| `9`, `1` | 2 | 91 | 2 |
| `]` | 2 then 1 | none | 184 |
| `]` | 0 | none | 184 |

The 91 must be flushed at depth 2, before the bracket lowers the depth. Flushing after the decrement gives 93, which is a common bug.

**Why it is optimal:**

Every integer can change the answer, so any correct algorithm must read every integer and every bracket that sets its depth. That gives a lower bound of $\Omega(n)$ for $n$ total items, or $\Omega(L)$ for a string of length $L$. Each method above touches every item once, so it meets the bound. The string parser uses $O(1)$ extra space, which is the least possible.

**Complexity:**

| Method | Time | Extra space |
| --- | --- | --- |
| Recursive DFS | $O(n)$ | $O(d)$ call stack for maximum depth $d$ |
| Iterative DFS | $O(n)$ | $O(n)$ worst case for the explicit stack, which lives on the heap |
| BFS by level | $O(n)$ | $O(w)$ for the widest level $w$ |
| String parser | $O(L)$ | $O(1)$ |

**Variants:**

- **Recursive DFS:** This is the shortest code. It is the right first answer when the nesting depth is small.
- **BFS by level:** It needs no recursion, and the depth is simply the round number. Its memory grows with the width of a level, so a very wide and shallow list costs more memory than DFS.
- **Iterative DFS:** Push `(list, depth)` pairs on an explicit stack. This keeps DFS order and avoids the call-stack limit. Python's default recursion limit is about 1,000 frames, so the test suite builds a list deeper than that to show the recursive version fail and the other two pass.
- **Inverse weight sum (LC 364, related):** Let the maximum depth be $D$. An integer at depth $k$ gets weight $D - k + 1$. A BFS keeps a running sum of all integers seen so far and adds that running sum to the answer once per level. An integer found at level $k$ is then counted $D - k + 1$ times, and $D$ never has to be known in advance. My code records each level's sum and stops at the deepest level that holds an integer, so trailing empty lists do not inflate the answer.

**Follow-ups:**

- **Raw string input:** Use the single-pass state machine above. It needs $O(1)$ extra space and never builds the nested list. The flag `has_num` matters because a closing bracket right after another closing bracket, or after `[`, must not add a phantom zero. The sign must reset at every flush. If the interviewer wants the structure itself (LC 385), the same flush rules work with a stack of lists, where `[` pushes a new list and `]` pops it. `parse_nested` in `solution.py` does this.
- **Stack behavior:** Recursive DFS uses one frame per nesting level. In Python this fails past roughly 1,000 levels, and in Java or C++ it can overflow the thread stack at tens of thousands of levels. BFS and iterative DFS keep their state on the heap, so they only fail when memory runs out. I would ship iterative DFS or the string parser for untrusted input, because an attacker can send deeply nested brackets on purpose.

**Pitfalls:**

- The last number before the end of the string is never flushed. This was the bug in the reported interview, and the candidate found it by tracing a small case.
- The number is flushed after the depth decrement at `]`, so it gets the wrong weight.
- A flush without the `has_num` flag adds a zero, which is harmless for the sum but wrong when building the structure.
- The sign is not reset after a flush, so later numbers turn negative.
- Spaces between digits are silently joined, so `"[1 2]"` reads as 12. My parser rejects it.
- Stray commas and missing commas pass silently, so `"[1,,2]"`, `"[1,]"` and `"[[1][2]]"` return a sum. My parser keeps the previous token and rejects them. A value may follow only `[` or a comma, a comma may follow only a value, and `]` may not follow a comma.
- The top-level depth starts at 0 by mistake, so every weight is one too small.
- In a typed language the running total overflows a 32-bit integer.

**How to say it in the interview:**

1. "Each integer contributes its value times its depth, and nothing else matters, so one traversal with a running total is enough."
2. "I will write recursive DFS first, passing depth down. It is $O(n)$ time and $O(d)$ stack space."
3. "Deep nesting can overflow the call stack, so here is BFS by level, which uses $O(w)$ heap memory. An iterative DFS with an explicit stack also works."
4. "For the raw string, I keep depth, a buffered number, its sign and a has-number flag. I flush at a comma, at a closing bracket before lowering the depth, and at the end."
5. "Let me trace `[2, [91]]`. After the inner bracket closes, the sum is 2 plus 91 times 2, which is 184."
6. "Edge cases are empty lists, negatives, multi-digit numbers, spaces and malformed input, and I would raise an error on malformed input."

**Source check:** The reported example `[3, 8, [2, 14], [2, [91]]]` sums to 320, and my code agrees. The report gave no output for `[2, [91]]`, so 184 is my own computation.
