# b041: Rewrite snake_case names inside backticks as camelCase

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE, level summer intern, round online assessment, reported Sep 2026 (the assessment was in late Aug 2026), mentions 1, difficulty not stated. A trend table lists the same question for intern or new grad candidates.

**Source:** a reported ByteDance interview (Sep 2026). The rules were available in full. The one example was incomplete, in both its input and its output.

## Problem

You are given `docstring`, one line of documentation text. The names of functions, variables and constants in it are written between backticks. One pair of backticks can hold several names with spaces between them.

There are two styles of name.

- **Function and variable names:** These are lowercase words joined by underscores, such as `read_next_line`.
- **Constants:** These are uppercase words joined by underscores, such as `MAX_SIZE`.

Write `rename_in_docstring(docstring) -> str`. It returns the same line with each function or variable name inside backticks rewritten in camelCase. The first word stays in lowercase, each later word starts with a capital letter, and the underscores are removed.

Constants do not change. Every other character also stays the same. That includes the backticks, the spaces between names, and all text outside backticks.

## Examples

Example 1 comes from the source. Its input is cut off inside the third pair of backticks, and we rebuilt the rest of the input from the part of the output that the source gives. That output also stops early, so the full line is longer than this. Examples 2 to 5 are our own.

**Example 1:** One span holds two names.

```text
docstring = "Function `some_function` has two arguments `short_arg very_long_argument`. The `very_long_argument` has a"
result    = "Function `someFunction` has two arguments `shortArg veryLongArgument`. The `veryLongArgument` has a"
```

**Example 2:** A constant shares a span with a variable.

```text
docstring = "Call `open_file` with `MAX_RETRY_COUNT time_out`."
result    = "Call `openFile` with `MAX_RETRY_COUNT timeOut`."
```

**Example 3:** The same name also appears outside backticks.

```text
docstring = "snake_case and `snake_case`"
result    = "snake_case and `snakeCase`"
```

**Example 4:** Repeated spaces and spaces at the ends of a span are kept.

```text
docstring = "`  a_b   c_d `"
result    = "`  aB   cD `"
```

**Example 5:** The last backtick has no partner. The source does not cover this case, and Assumptions states our choice.

```text
docstring = "`a_b` then `c_d"
result    = "`aB` then `c_d"
```

## Constraints

- The line has 1 to 2,000 characters.
- The text inside backticks holds only the two name styles and spaces.
- The source says that a quadratic solution is fast enough.

## Variants

The source lists no variants. These three are our own.

1. **The way back:** Write `restore_in_docstring(docstring)`. It turns camelCase names inside backticks back into snake_case and leaves constants alone.
   - Example: ``Use `someFunction MAX_SIZE` on someText.`` gives ``Use `some_function MAX_SIZE` on someText.``
2. **Name collisions:** Write `find_collisions(docstring)`. Two different names inside backticks can become equal after the renaming. Return a dictionary from each such new name to the sorted list of its old names.
   - Example: `` `v_2 v2` and `my_name` and `other v2` `` gives `{"v2": ["v2", "v_2"]}`.
3. **Text that arrives in pieces:** Write `rename_stream(chunks)`. It takes any iterable of strings, and a piece can end anywhere, even inside a name. It returns an iterator over the renamed text and releases text outside backticks without delay.
   - Example: ``["Call `open_", "file` no", "w"]`` gives ``["Call ", "`openFile`", " no", "w"]``.

## Follow-ups

The source lists no follow-ups. These are our own.

1. Can you do this with one regular expression, and is it still linear?
2. What changes if the text is Markdown, where a span can open and close with two backticks?
3. Is the renaming reversible?
4. How would you rename the same identifiers in the code itself?
5. This was an online assessment with no interviewer to ask. Which cases would you test before you submit?

## Assumptions

The source leaves these points open. This entry makes the following choices, and the tests check them.

- **Pairing:** Backticks pair up from left to right. The first opens a span, the second closes it, the third opens the next one, and so on.
- **Backtick with no partner:** Text after a last unpaired backtick is not between backticks, so it stays unchanged.
- **Touching spans and empty spans:** Two spans can touch, as in `` `a_b``c_d` ``, and both are converted. Two backticks with nothing between them are an empty span and stay as they are. The text in ``` ``a_b`` ``` is therefore outside every span and does not change.
- **Zero length:** An empty line gives an empty line, although the constraints rule it out. The length limit is not enforced.
- **Which names change:** A name changes when it has at least one lowercase letter and no uppercase letter. A name with both cases, such as `my_Name`, fits neither style and is kept.
- **Digits:** A digit is allowed in a name and has no uppercase form. So `max_v2` becomes `maxV2`, `top_10_items` becomes `top10Items`, and `v_2` becomes `v2`.
- **Underscores at the ends:** They are kept, because `_value` and `value` are different names. So `_my_value` becomes `_myValue`, and `__init__` does not change.
- **Repeated underscores inside a name:** They count as one, so `a__b` becomes `aB`.
- **Separators:** Only the space separates names. Punctuation belongs to the name beside it, so `open_file()` becomes `openFile()`.
- **Letters outside English:** Python's own case rules apply. Letters that have no case, such as Chinese characters, do not make a name lowercase.
- **Way back:** In variant 1, every capital letter starts a new word, so `parseURL` becomes `parse_u_r_l`. A name changes only if its first character after any leading underscores is a lowercase letter.
- **Collisions:** In variant 2, every name in a closed span counts, including names that do not change. The same old name written twice is not a collision.
- **Stream output:** In variant 3, the tests expect the exact pieces of the example. For other inputs they mostly compare the joined text. Our function releases an unpaired span at the end of the input, and it never yields an empty string.
