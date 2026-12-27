# f012: Solution

**Clarifying questions:**

- Does the total start at 0, or at 1 for sequences that only multiply?
- Do commands apply strictly from left to right, with no precedence?
- Is division exact or integer division, and what should a zero divisor do?
- Should an unknown operator raise an error or leave the total unchanged?
- What does a function receive? I assume that it transforms the running total and takes no other argument.
- Can a function be redefined, call a later function, or call itself?

**Brute force:** The flat version is a loop with one operation per command, so there is nothing to improve in it. The slow version appears with functions. On each `CALL`, it runs the whole body again, and it does the same for every call inside the body.

- Take $f_0$ with one `ADD`, and let each $f_k$ call $f_{k-1}$ twice. The program has $N = 2k + 1$ steps, and one call of $f_k$ runs $f_0$ exactly $2^k$ times. The growth is therefore exponential in $N$.
- The $O(2^N)$ bound in the source holds as an upper limit. Say function $i$ has $s_i$ steps, and let $F_i$ be 1 plus the steps that it executes. Each step costs at most the largest $F_j$ among the functions that it calls, so $F_i \le (1 + s_i) \max_j F_j$. There are no cycles, so $F \le \prod_i (1 + s_i) \le 2^{\sum s_i} = 2^N$.
- $M$ outer calls cost $O(M \cdot 2^N)$.

**Optimal approach:** Every command turns the total $x$ into $a x + b$ for some constants $a$ and $b$.

| Step | Effect on the pair $(a, b)$ |
|---|---|
| `ADD c` | $(a, b + c)$ |
| `SUB c` | $(a, b - c)$ |
| `MULT c` | $(ac, bc)$ |
| `DIV c` | $(a / c, b / c)$ |
| `CALL g`, where $g$ is $(c, d)$ | $(ca, cb + d)$ |

The key insight is that a list of such steps is again one pair. The whole body of a function, with every call inside it, shrinks to two numbers. The code works out the pair at the first call and stores it with the function. Each later call is one multiplication and one addition.

A nested operand is also a list of steps. It starts from 0, so its value is $a \cdot 0 + b = b$. It never depends on the outer total, so it counts as a constant $c$ in the table.

The code has three parts:

1. The parser turns one command string into a block, which is a list of steps. It keeps the open brackets in a list, so one loop handles any depth.
2. The function `_reduce` turns a block into its pair. It keeps its own list of unfinished blocks. When a step needs a pair that is missing, it works on that block first and then returns to the step.
3. The calculator applies the pair of the command to the total. It changes the total only after everything has succeeded.

A block that is needed while it is still unfinished means that a function reaches itself, so the code raises `ValueError`.

**Why it is optimal:** Each step is reduced once, so the number of arithmetic operations is linear in the program length. Any correct method must read the whole input, because in a list of `ADD` commands every number affects the answer. The $M$ outer results also need at least $M$ units of work to report. The bound $O(N + M)$ on arithmetic operations and visited steps therefore matches the lower bound up to a constant factor.

**Complexity:** Let $N$ be the total input length and $M$ the number of outer calls.

| Part | Time | Extra space |
|---|---|---|
| `running_totals` | $O(N)$ | $O(1)$ besides the output |
| `total_with_precedence` | $O(N)$ | $O(1)$ |
| Functions by expansion | $O(M \cdot 2^N)$ | $O(N)$ |
| Functions with stored pairs | $O(N + M)$ | $O(N)$ |

- These counts treat one arithmetic operation as one unit. Exact numbers can grow. If $f_0$ is `MULT 2` and each function calls the previous one twice, the value is $2^{2^k}$, and writing it down takes $2^k$ bits. No exact method avoids that output size. Floats or a fixed modulus keep the numbers small, but floats lose exactness.
- A call that fails, for example on `DIV 0`, stores no pair for the function that failed. Repeating it can cost $O(N)$ each time, so the $O(N + M)$ bound counts only calls that succeed. Storing the error would fix the zero divisor case, but an undefined name can be defined later.
- Name lookup climbs the enclosing definitions, so a call written $D$ definitions deep can cost $O(D)$ once. With definitions only at the top level, $D$ is 1.

**Variants:**

- **Nested operand:** The same grammar is used inside the brackets, so the parser needs no second set of rules.
- **Named functions:** `DEF` stores a block under a name, and `CALL` looks the name up.
- **Functions that call functions:** The lookup happens when the call runs, so a body can name a later function.
- **Faster version:** Stored pairs replace expansion, as described above.
- **Definitions inside definitions:** Each body has its own table of names and a link to the enclosing table. The lookup starts in the nearest table and moves outward. A stored pair stays valid because names cannot be redefined.
- **Precedence:** `total_with_precedence` keeps the sum of finished terms and one open term. `MULT` and `DIV` change the open term. `ADD` and `SUB` close it and start a new one. Brackets with precedence need a full parser with an operator table (shunting-yard or precedence climbing).

**Follow-ups:**

1. **An operand that is a list of commands:** I evaluate the list first with the same rules, starting from 0, and then apply the outer operator. Recursion is the shortest way to write it. I use an explicit list of open blocks because Python's default recursion limit is 1000.
2. **Functions that call other functions:** I keep a table from name to parsed body. An undefined name raises an error when the call runs. I also track the functions that are in progress, so a cycle gives a clear error and does not loop forever.
3. **Cost of nested calls:** Expansion is exponential in the worst case. Storing the pair makes the first use linear in the program size and each later call constant in arithmetic operations.
4. **Definitions inside definitions:** I add one table of names per body, plus a link to the enclosing body. In a short round I would say three rules aloud. The nearest definition wins, a name is resolved where it is written, and inner names are not visible outside.
5. **Integer division:** Pairs no longer work, because truncation is not of the form $a x + b$. For example, `DIV 2; MULT 2` maps 3 to 2, while the pair would give 3. I would store results by (function, input total). That removes repeated work when the same inputs come back, but many different inputs can still make it slow.
6. **Redefinition:** A stored pair becomes stale when a function that it uses changes. I would keep a reverse map from each function to its callers. A redefinition then clears the pairs of all direct and indirect callers, and they are worked out again on the next call.
7. **An operand that reads the total:** `MULT TOTAL` gives $x^2$, so one pair is not enough. With `ADD`, `SUB` and `MULT`, each function becomes a polynomial, and its degree can double with each call. With `DIV` it becomes a ratio of polynomials.
8. **Long streams and threads:** The calculator needs only the total and the function table, so commands can arrive one at a time. For parallel work, I split the commands into chunks and reduce each chunk to a pair. Combining pairs is associative, so the chunk pairs can be combined in any grouping as long as their order is kept. For a shared calculator, one lock around `execute` protects the total and the table.

**Pitfalls:**

- Do not spend the round on parsing. Write a small tokenizer first and keep it separate from evaluation. The source suggests about 10 minutes for the flat version.
- The interviewer may keep adding stages, and the round may end early. Keep each stage working and tested before you start the next one.
- Do not build the parser for flat calls only, even when the interviewer says that nesting is out of scope. The report says that such a parser had to be mostly rewritten.
- The order matters in a composition. Applying $(a, b)$ and then $(c, d)$ gives $(ca, cb + d)$, and swapping the two gives a different result.
- `MULT` and `DIV` must change both $a$ and $b$.
- `str.isdigit` accepts digits outside ASCII, so the code matches `[0-9]`.
- `bool` is a subclass of `int` in Python, so `True` needs its own check as a start value.
- A nested operand starts from 0 even when the calculator starts from 1.
- Python refuses to convert decimal text longer than 4300 digits to an integer by default. It raises `ValueError`, so the code rejects such a number even though the grammar allows it.

**How to say it in the interview:**

1. "I will confirm the start value, left-to-right order, exact division, and what a bad command should do."
2. "I will write a tokenizer and the flat loop first, and check four or five commands by hand."
3. "I will use one grammar for commands, operands and function bodies, so nesting later is a small change."
4. "Now functions work by expansion. If each function calls the previous one twice, the work doubles at every level, so this is exponential."
5. "Each command maps the total $x$ to $ax + b$, and combining two such maps gives another one. I store one pair per function, so each call takes constant arithmetic."
6. "I will test an undefined name, a cycle, a zero divisor and a deep call chain, and compare with the expanding version on small programs."

**Note:** This entry was written from scratch.
