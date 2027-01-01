# j004: Mako template engine debugging (Bug Bash)

- **Kind:** coding
- **Topic:** debugging and code reading
- **Roles:** SWE, MLE
- **Level:** untagged, and at least two related reports describe L3 sessions
- **Round:** onsite debug round, 45 to 60 minutes
- **Reported month:** Jun 2026 (last asked 30 Jun 2026). It was common in Q1 2026 and was not seen from August to October 2026.
- **Mentions:** 14 related discussions, 10 in the Q1 2026 trend report, and 0 in the Q4 2026 report. The source labels the frequency high.
- **Difficulty:** hard
- **Source:** a reported Stripe interview (Jun 2026)

The source describes the setup, the rules, the scoring and the kinds of bugs. It does not show the failing tests, the planted code or any example. The engine below is a practice model written for this bank, and it copies no code from the real repository.

## Problem

**The reported round:** You get a folder named `debug-mako` with a copy of Mako, an open-source template engine for Python. It usually arrives as an archive link, and not as a repository to clone. Three of its tests are broken, and the set of bugs differs between sessions. You find each bug, explain it and fix it with the help of the test suite.

**Reported rules:**

- You code on your own computer, and the interviewer watches your shared screen. The Mako documentation may stay open.
- The interviewer gives almost no help, and that is on purpose.
- You speak your reasoning aloud during the whole round. Clear speech is graded, next to the bugs themselves.
- Use the debugger of a real IDE with breakpoints. Debugging with print statements usually loses credit.

**Reported setup:** Practice these steps before the interview, because they are the first minutes of the round.

```bash
cd debug-mako                                                         # after you unpack the archive
pip install -r bugsquash-requirements.txt
python -m pytest test/ -v                                             # the whole suite
python -m pytest test/test_lookup.py::TestClass::test_name -v         # one failing test by its node id
```

**The practice round:** The file `buggy_engine.py` in this folder is a small template engine in the style of Mako. It has four independent planted bugs. Three of them are the core of the round, and one is a stretch task for the last 10 minutes. Put it in a separate folder, so that it feels like the real round:

```bash
mkdir -p ~/debug-practice
cp coding/j004_mako_template_debugging/buggy_engine.py ~/debug-practice/solution.py
cp coding/j004_mako_template_debugging/test_solution.py ~/debug-practice/
cd ~/debug-practice
python3 -m unittest -v test_solution                                            # the whole suite
python3 -m unittest -v test_solution.LookupTest.test_only_a_directory_matches   # one test
```

Repair the engine and do not rewrite it. For each bug, say the symptom, the root cause and the fix out loud.

**Warm-up (this bank's own):** The file `warmup_engine.py` is the same engine with a single other bug. Give yourself 15 minutes. The reports do not mention this bug. An earlier version of this entry used it as the third bug of the round.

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
- A line whose first visible character is `%` is a control line. The engine supports `for`, `if`, `elif`, `else`, `endfor` and `endif`. A Python comment may end a control line.
- A line that starts with `%%` prints one `%`. A line that starts with `##` is a comment and prints nothing.
- `<%def name="price(amount, currency='usd')">...</%def>` defines a function that returns text. A template calls it as `${price(5)}`.
- `<%include file="header.txt"/>` renders another template from the lookup with the same context.

**Constructs of the real Mako:** The source lists five constructs that the bugs touch. Know what each one should print, because that tells you what a failing test asserts.

| Construct | Meaning | In the practice engine |
|---|---|---|
| `${variable}` | prints a value | yes |
| `% for ...:` and `% endfor`, `% if ...:` | Python loops and conditions | yes |
| `<%def name="greeting(name)">` | a function that can be called in the template | yes |
| `<% ... %>` | runs any Python statements | no |
| `<%inherit file="base.html"/>` | shares the layout of another template | no |

**Map of the real repository:** Learn which file does which job, so that a failing test points you to one stage.

| File | Job |
|---|---|
| `template.py` | the main entry point for rendering |
| `lexer.py` | splits the template text into tokens |
| `parsetree.py` | defines the nodes of the parse tree, such as `ControlLine` |
| `codegen.py` | turns the parse tree into Python code |
| `pygen.py` | prints the generated Python code |
| `pyparser.py` | reads the Python expressions of a template |
| `ast.py` and `_ast_util.py` | define and change Python syntax tree nodes |
| `lookup.py` | finds and loads template files |
| `runtime.py` and `filters.py` | help a running template and filter its output |
| `cache.py`, `exceptions.py`, `cmd.py`, `compat.py`, `util.py` | caching, errors, the command line, Python versions and small helpers |

The tests have matching names, such as `test_ast.py`, `test_lookup.py`, `test_lexer.py` and `test_template.py`.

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

**Example 3:** A control line ends with a comment.

```text
% for n in ns:  ## every price
${n}
% endfor

render(ns=[3, 4]) should print "3\n4\n"
buggy engine: TemplateSyntaxError, line 3: endfor does not match an open block
```

**Example 4 (stretch):** The author forgot to close a tag.

```text
Hi
<%def name="sign()">
Bye ${name}

expected: TemplateSyntaxError, line 2: def is never closed
buggy engine: the template compiles and prints "Hi\n"
```

**Example 5:** This template already works in the buggy engine, so it must keep working.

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

**Example 6 (warm-up):** A template combines two integer flags.

```text
Template("mode ${(read | write)}").render(read=4, write=2)
expected: "mode 6"
warm-up engine: TemplateSyntaxError, line 1: unknown filter 'write)'
```

## Constraints

- Use Python 3 and the standard library only.
- The round lasts 45 to 60 minutes. Plan about 10 minutes to set up and read, 12 to 15 minutes per bug, and the rest for the stretch task and a review.
- Keep every test that passes today green. Change as little code as the root cause allows.
- Python syntax that the engine does not support must raise `TemplateSyntaxError`. It must never produce wrong text without an error.
- Templates are trusted code, because a template can run any Python expression.

## Variants

The source shows no variants of the question itself. It gives these facts about the round:

- **Reported bugs:** The source names four kinds of bugs of the real repository. They are listed under Variants in `solution.md`, so that this page does not spoil the practice.
- **Scoring:** Two of three bugs is the passing bar that most reports name, and the Q1 2026 report calls three strong. One interviewer ended the search after the second bug and was satisfied.
- **A warning:** One candidate's Python install did not work with the given repository. The candidate fell back to print statements and only described the fixes, and the result was a rejection. Install the Python version that you plan to use, and check early that a breakpoint inside the library stops the program.
- **Versions:** Work with the exact version that the interviewer hands you. The current releases are 1.3.x. An old 1.1.x copy can behave differently and mislead you when you practice.
- **Practice before the round:** Get the official Mako repository, run `pip install -e ".[testing]"` in it and then run `pytest`. Step through `ast.py` and `codegen.py` with a debugger. Then pick a library that you have never read and set one goal, such as explaining how `requests.Session` follows a redirect.
- **Newer code bases:** In late 2026 this round moved to Requests, Colander and Moshi. The debugging method matters more than the memory of one library.

## Follow-ups

The source says that an interviewer may press you on one point: is this the right fix, or does it only make the test pass? It gives no other exact wording, so the rest of these questions were written for this bank.

1. Is your fix for the lookup the right fix, or does it only make the test pass?
2. What was your method for finding each bug, and why did you use a debugger?
3. Why did the missing visitor method give wrong output with no error at that point? How do you prevent the whole class of bug?
4. The lookup reads the file after the check. What can go wrong between the two steps?
5. How would you cache compiled templates and still notice edited files?
6. How would you show the template line number when a render fails at run time?
7. Would you let customers write their own templates with this engine?
8. How would you add `<%inherit>` to the practice engine?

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
10. **Comment lines:** Only white space may stand before the `##` of a comment line. Two number signs later in a line are ordinary text, or a Python comment when the line is a control line. A block may hold nothing but comment lines.
11. **Defs:** A def stands at the top level and may be called before the place where it is written. A name that starts with two underscores is reserved. It may not name a def, a def parameter, a loop variable or a context value.
12. **Names:** Top-level loop variables stay set after the loop, as in Python. Inside a def they are local to the def. A name that is missing raises `NameError` only when the render reaches it.
13. **Includes:** An included template sees the original context and no loop variables. A chain of 50 includes below the first template works, and the next one raises `TemplateError`.
14. **Blocks:** Every open block must be closed by its own ending, and this includes a def. An `else` belongs only to an `if`, and `while` is not supported.
