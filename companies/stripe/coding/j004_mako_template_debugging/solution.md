# j004: solution

The available pages give only a summary of this question. The practice engine, its three planted bugs and all examples were written for this bank. Statements about the real Mako code are from memory, and no copy was available to check them.

**Clarifying questions:**

- May I run the whole test suite first, and are all failures caused by planted bugs?
- Are the bugs independent of each other, and are the tests themselves correct?
- Do you want the smallest fix, or a fix that also closes the same class of bug?
- May I search the Python documentation, for example for the `ast` module?
- Which Python version do we target? Syntax tree classes differ between versions.

**Brute force:** One way is to read all the code from top to bottom and guess. With $L$ lines of code and $b$ bugs, this costs $O(L)$ reading even when each bug sits on one short path. A second way is to scatter print statements and rerun. Each run then answers only the question that you thought of before the run.

**Optimal approach:** Start at a failing test and follow the data to the first wrong value.

1. Run the full suite once and group the failures by symptom. The 33 failure lines of the buggy file fall into three groups.
2. Take the smallest failing test of one group. Set a breakpoint at the last point where the data is still right.
3. Step forward and compare each value with what you expect. The first wrong value marks the root cause, and the exception often appears much later.
4. Say the root cause in one sentence, then fix it at that place.
5. Run the small test, then the full suite. Move to the next group.

The key insight is that the line that raises is often not the line that is wrong. All three bugs show this gap.

| Bug | Where it shows | Where it starts |
|---|---|---|
| 1 | `open` raises `IsADirectoryError` | `resolve` accepted a path that exists but is a folder |
| 2 | A lambda complains about 0 arguments | The source generator wrote no parameter names |
| 3 | "unknown filter 'write)'" | The scanner treated a bitwise pipe as the filter pipe |

**Bug 1 (lookup):** The code asked `os.path.exists(path)`. A folder also exists, so the search stopped in the first directory and never reached the real file in the second one. The fix asks the exact question.

```python
if os.path.isfile(path):
    return path
```

Adding `not os.path.isdir(path)` to the old check is weaker, because it still accepts a socket or a named pipe.

**Bug 2 (syntax tree visitor):** Python's `ast.NodeVisitor` calls `visit_<ClassName>` for each node. When that method is missing, it calls `generic_visit`, which only walks the children. A parameter is an `ast.arg` node whose name is a plain string field, so nothing gets written. The text `lambda n: n.upper()` becomes `lambda : n.upper()`. It is still valid Python, so the failure waits until somebody calls the lambda. The same gap drops the parameters of every `<%def>`.

```python
def visit_arg(self, node):
    self.write(node.arg)
    if node.annotation is not None:
        self.write(": ")
        self.visit(node.annotation)

def generic_visit(self, node):
    raise TemplateSyntaxError(f"unsupported Python syntax: {type(node).__name__}")
```

The first method repairs the reported symptom. The second one repairs the cause, because the next missing method now fails at once with its name. Without it, the f-string `f'{x}'` still turns into the string `'x'`.

**Bug 3 (scanner):** The scanner keeps a stack of open brackets, but the pipe branch did not look at it. In `(read | write)` the pipe is inside a bracket, so it belongs to the expression. The fix is one condition.

```python
elif char == "|" and not awaited:
```

**Why it is optimal:** A debugger lets you check any point of one failing run. If the run has $n$ steps and you can judge whether the state at a step is right, a binary search over the steps needs about $\log_2 n$ checks. This assumes that the state stays wrong after the first wrong step. For the engine itself, any correct scanner must read every character of an expression that is made of plain text up to its closing brace, because an unread character could have been an earlier closing brace. So $\Omega(m)$ is needed for such an expression of length $m$, and the scanner meets it.

**Complexity:**

- `scan_expression` takes $O(m)$ time for $m$ characters. The bracket stack takes $O(d)$ space for bracket depth $d$, and the copies of the expression and the filter list take up to $O(m)$ space.
- `expression_source` takes time linear in the size of the tree plus the output, and its recursion depth follows the depth of the tree.
- Compiling a template of $n$ characters takes $O(n)$ scanning work when every tag and expression is well formed. Each generated line is indented once per open block, and Python accepts fewer than 100 levels. Add to this the time that Python needs to parse and compile the generated code.
- `resolve` makes one file check per directory, so it costs $O(k)$ checks for $k$ directories.

**Variants:** The source reports no variants, but it names two bugs of the real repository. One concerns a check with `os.path.isdir` against `os.path.isfile`, and the other is a missing `visit_arg` function in code that walks a syntax tree. The Q1 2026 report speaks of three common bugs, and the available pages do not name the third one. Bugs 1 and 2 model the reported ones, and bug 3 was invented for this bank. For the newer code bases, use the same five steps and change only the library.

**Follow-ups:**

1. **Method:** I reproduce the bug with one small test, state a guess, and set a breakpoint that can prove it wrong. A debugger shows the whole call stack and every local value, so I do not need to choose what to print before the run. For bug 2 I would break in `Template.__init__` after the source is built and read `source`. The missing parameter is visible there, so the lexer and the runtime are cleared in one step. A conditional breakpoint helps when a line runs many times.
2. **Silent visitor:** `generic_visit` is useful for a visitor that only collects facts, since unknown nodes often do not matter there. A visitor that must translate every node needs the opposite default, so mine raises. I would also add a round-trip test. It regenerates many expressions, parses the result, and compares the two trees. That test needs no list of node types and finds a missing method when a sample uses it.
3. **Check then read:** The file can vanish or be replaced after `isfile` returns true, and `open` then raises. A stronger version tries to open each candidate and moves on when it gets `FileNotFoundError` or `IsADirectoryError`. It should not hide `PermissionError`, because that is a real deployment fault. A symbolic link can also point outside the directories. If that matters, compare `os.path.realpath` of the file with the real root.
4. **Cache:** I would key the cache by resolved path and store the modification time in nanoseconds, the size and the compiled template. On each request I call `os.stat` and recompile when either value changed. I would still resolve the uri each time, because a new file in an earlier directory must win. A lock per path stops many threads from compiling the same file at once. In production, where files do not change, I would turn the check off and warm the cache at startup.
5. **Line numbers:** The compiler knows the template line when it writes each generated line. I would keep a list that maps generated lines to template lines. When a render raises, I walk the traceback, find the frames from the generated file, and report the mapped line with the template name. Another way is to build syntax tree nodes with the right `lineno` before compiling.
6. **Customer templates:** I would not. An expression can reach any Python object, so a template author can read secrets or run commands. Blocking some names is not a safe wall, because attribute access offers many other paths. Customers should get a language with no code execution, such as plain placeholders with a fixed list of filters. Output for HTML should also be escaped by default.

**Pitfalls:**

- Fixing the place that raises. A `try` around `open` hides bug 1 and still misses the real file.
- Changing a test to match the buggy output.
- Stopping at `visit_arg`. The test for unsupported syntax stays red until the silent default is gone.
- Fixing bug 3 by splitting on the last pipe. This breaks `${x | h}` when a string or a bracket holds a later pipe.
- Forgetting the other parameter kinds. The names after `*` and `**` are `ast.arg` nodes as well.
- Losing ten minutes to the environment. Check before the round that a breakpoint inside a test stops the program.
- Fixing three things at once. One bug per edit keeps the cause of each green test clear.

**How to say it in the interview:**

1. "I will run the whole suite first and group the failures, so I know how many separate causes to expect."
2. "I start with the smallest failing test. I expect this value here, so I set a breakpoint and check it."
3. "The value is right before this call and wrong after it, so the cause is inside. The exception came later."
4. "The root cause is this one sentence. The smallest fix is here, and this extra guard stops the same class of bug."
5. "The small test is green, and now I rerun everything to check that I broke nothing."
6. "With more time I would add a round-trip test for the visitor and discuss the gap between the check and the open."
