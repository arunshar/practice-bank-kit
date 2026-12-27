# j004: Mako template engine debugging (Bug Bash)

- **Kind:** coding
- **Topic:** debugging and code reading
- **Roles:** SWE, MLE
- **Level:** untagged on the listing
- **Round:** onsite debug round, 60 minutes
- **Reported month:** untagged on the listing. It was common in Q1 2026 and was not seen from August to October 2026.
- **Mentions:** 14 related discussions on the listing, 10 in the Q1 2026 trend report, and 0 in the Q4 2026 report
- **Source:** a reported Stripe interview (Q1 2026)

Only a short summary of this question was available. The source describes the round and names two of the bugs. It does not show the failing tests, the planted code or any example. The engine below is a practice model written for this bank, and it copies no code from the real repository.

## Problem

**The reported round:** You clone Mako, an open-source template engine for Python. Some of its tests fail. You find and fix 2 to 3 bugs in 60 minutes with the debugger of your IDE. The interviewer watches how you work and asks for the root cause of each bug.

**The practice round:** The file `buggy_engine.py` in this folder is a small template engine in the style of Mako. It has three independent planted bugs. Copy it over `exercise.py`, run the tests, and repair the engine. Do not rewrite it. For each bug, say the symptom, the root cause and the fix out loud.

```bash
cp coding/j004_mako_template_debugging/buggy_engine.py coding/j004_mako_template_debugging/exercise.py
practicebank test j004
```

If you have more time, you can also write the engine from the blank `exercise.py`. The contract below is complete enough for that.

**Public interface:**

- `scan_expression(text, start)` reads the inside of a `${...}`. The index `start` is just past the `${`. It returns the expression text without outer spaces, the list of filter names, and the index just past the closing `}`.
- `expression_source(code)` parses one Python expression and writes it back as Python source. The result must parse to the same syntax tree as the input.
- `signature_source(signature)` does the same for a signature such as `price(amount, currency='usd')`.
- `Template(text, lookup=None)` compiles a template, and `render(**context)` returns its text.
- `TemplateLookup(directories)` has two methods. `resolve(uri)` returns the path of the first matching template file, and `get_template(uri)` returns the compiled `Template`.
- `TemplateSyntaxError` and `TemplateNotFound` are subclasses of `TemplateError`. The constant `MAX_INCLUDE_DEPTH` is 50.

**Template language:**

- `${expression}` prints `str(value)`. A filter list may follow a pipe, as in `${name | trim,h}`. The filters run from left to right. The filter `h` escapes HTML, `u` quotes for a URL query, and `trim` strips outer white space.
- A line whose first visible character is `%` is a control line. The engine supports `for`, `if`, `elif`, `else`, `endfor` and `endif`.
- A line that starts with `%%` prints one `%`. A line that starts with `##` is a comment and prints nothing.
- `<%def name="price(amount, currency='usd')">...</%def>` defines a function that returns text. A template calls it as `${price(5)}`.
- `<%include file="header.txt"/>` renders another template from the lookup with the same context.

## Examples

The source shows no examples. All of these examples were written for this bank.

**Example 1:** The directory `first` holds a folder named `receipt`. The directory `second` holds a file named `receipt` with the text `Total: ${total}`.

```text
TemplateLookup([first, second]).get_template("receipt").render(total=5)
expected: "Total: 5"
buggy engine: IsADirectoryError
```

**Example 2:** A template joins names after it changes them to upper case.

```text
Template("${', '.join(map(lambda n: n.upper(), names))}").render(names=["ann", "bo"])
expected: "ANN, BO"
buggy engine: TypeError, because a lambda takes 0 arguments but 1 was given
```

**Example 3:** A template combines two integer flags.

```text
Template("mode ${(read | write)}").render(read=4, write=2)
expected: "mode 6"
buggy engine: TemplateSyntaxError, line 1: unknown filter 'write)'
```

**Example 4:** This template already works in the buggy engine, so it must keep working.

```text
% for n in ns:
  % if n < 0:
neg
  % else:
${n}
  % endif
% endfor

render(ns=[-1, 7]) prints "neg\n7\n" for the text above without its last blank line
```

## Constraints

- Use Python 3 and the standard library only.
- The round lasts 60 minutes. Plan about 10 minutes to read, 15 minutes per bug, and 5 minutes to review.
- Keep every test that passes today green. Change as little code as the root cause allows.
- Python syntax that the engine does not support must raise `TemplateSyntaxError`. It must never produce wrong text without an error.
- Templates are trusted code, because a template can run any Python expression.

## Variants

The source shows no variants of the question itself. It gives these facts about the round:

- **Reported bugs:** The source names two bugs of the real repository. They are listed under Variants in `solution.md`, so that this page does not spoil the practice.
- **Scoring:** The Q1 2026 report calls 2 fixed bugs acceptable and 3 strong. Print-based debugging usually loses signal.
- **Newer code bases:** In late 2026 this round moved to Requests, Colander and Moshi. The debugging method matters more than the memory of one library.

## Follow-ups

The source says that interviewers ask about the method and the root cause. It gives no exact wording, so these questions were written for this bank.

1. What was your method for finding each bug, and why did you use a debugger?
2. Why did the missing visitor method give wrong output with no error at that point? How do you prevent the whole class of bug?
3. The lookup reads the file after the check. What can go wrong between the two steps?
4. How would you cache compiled templates and still notice edited files?
5. How would you show the template line number when a render fails at run time?
6. Would you let customers write their own templates with this engine?

## Assumptions

1. **Search order:** The first directory in the list that holds a regular file at the uri wins. A folder with the same name never counts. A symbolic link to a file counts as a file.
2. **Uri rules:** Leading slashes are dropped and the path is normalized, so `mail/../mail/a.txt` works and a trailing slash is ignored. A uri that leaves the directories raises `TemplateNotFound`. An empty uri raises it too.
3. **Filter pipe:** A pipe starts the filter list only outside all brackets and string literals. A bitwise or must therefore stand in parentheses.
4. **Filter names:** An unknown, empty or repeated-comma filter name is a `TemplateSyntaxError`. A filter may appear twice.
5. **Expression text:** Braces, pipes and quotes inside a string literal or after a Python `#` comment have no meaning for the scanner. An expression may span lines only inside brackets, as in Python.
6. **Index check:** `scan_expression` raises `ValueError` for a `start` below 0 or above the text length. A `start` equal to the length reads an unclosed expression, so it raises `TemplateSyntaxError`.
7. **Same tree:** Extra parentheses and different spacing are fine in regenerated source. The tests compare syntax trees, and they do not compare text.
8. **Unsupported syntax:** f-strings, `:=`, `yield`, `await` and async comprehensions raise `TemplateSyntaxError`. An expression that nests too deeply for Python also raises it.
9. **White space:** A control line or a comment line disappears with its line break. A tag such as `</%def>` keeps the line break after it. A `%` in the middle of a line is plain text.
10. **Defs:** A def stands at the top level and may be called before the place where it is written. A name that starts with two underscores is reserved. It may not name a def, a def parameter, a loop variable or a context value.
11. **Names:** Top-level loop variables stay set after the loop, as in Python. Inside a def they are local to the def. A name that is missing raises `NameError` only when the render reaches it.
12. **Includes:** An included template sees the original context and no loop variables. A chain of 50 includes below the first template works, and the next one raises `TemplateError`.
13. **Blocks:** Every open block must be closed by its own ending. An `else` belongs only to an `if`, and `while` is not supported.
