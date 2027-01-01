# j022: SnakeYAML library debugging (Java)

- **Kind:** coding
- **Topic:** stacks, queues and monotonic structures
- **Difficulty:** hard
- **Roles:** SWE
- **Level:** untagged on the page
- **Round:** onsite coding (debug round), 60 minutes
- **Reported month:** May 2026 (last asked 23 May 2026). A Q1 2026 trend report also counts it.
- **Mentions:** 3 related discussions on an earlier listing, and 1 in the Q1 2026 trend report. The page gives the frequency as low.
- **Tags:** debugging, code reading
- **Source:** a reported Stripe interview (May 2026)

The source describes the symptoms of the bugs in two sessions, and they are listed below. It does not show the repository, the failing tests or the faulty lines, and it says that much less is known about this round than about the Mako round. The loader below is a practice model in Python. Its contract was written for this bank, and it copies no code from SnakeYAML.

## Problem

**The reported round:** You clone a Java repository in the style of SnakeYAML, a library that reads and writes YAML 1.1. You install the dependencies and run the failing tests in your own IDE. Then you find the faults inside the YAML parser and fix them. The setup is the same as in the Mako debug round (j004 in this bank). This is the standard replacement for candidates who code in Java, because recent rounds did not offer Mako in Java.

**The reported bugs:**

| Session | First bug | Second bug |
|---|---|---|
| One | The word `On` is not converted to a boolean. | A path that parses CSV throws an error while the YAML is parsed. |
| Another | `flag: on` fails to parse as the YAML 1.1 boolean. | CSV parsing drops the quotes around quoted fields. |

**The practice round:** The file `buggy_loader.py` in this folder is a small YAML loader with the same layers. It has five planted bugs. Three of them model the reported symptoms, which are the switch words, the CSV error and the lost quotes. The other two were added for this bank. Copy the file over `exercise.py`, run the tests, and repair the loader without a rewrite. For each bug, say the symptom, the root cause and the fix out loud.

```bash
cp coding/j022_snakeyaml_library_debugging/buggy_loader.py coding/j022_snakeyaml_library_debugging/exercise.py
practicebank test j022
```

You can also write the loader from the blank `exercise.py`, because the contract below is complete.

**Public interface:**

| Call | Result |
|---|---|
| `read_plain(text, start, in_flow)` | The unquoted scalar that begins at `start`, without trailing blanks. `in_flow` is true inside `[...]` or `{...}`. |
| `resolve_tag(text, version="1.1")` | The tag of an unquoted scalar, which is `"null"`, `"bool"`, `"int"`, `"float"` or `"str"` |
| `construct_scalar(text, tag, version="1.1")` | The Python value of the text under that tag |
| `read_flow(text, start, version="1.1")` | The flow node that begins at `start`, and the index just past it |
| `load(text, version="1.1")` | The nested dicts, lists and scalars of a whole document |
| `dump_flow(value)` | One line of YAML for a value (see Variants) |

`YamlError` is a subclass of `ValueError`, and `MAX_DEPTH` is 50.

**The supported part of YAML:**

- **Block style:** Indentation with spaces gives the nesting. A line `key: value` adds to a mapping, and a line `- value` adds to a list. An item can hold a mapping or another item on the same line, as in `- id: 7`.
- **Flow style:** `[a, b]` is a list and `{a: 1, b: 2}` is a mapping, on one line. A comma after the last entry is allowed and adds nothing.
- **Plain scalars:** An unquoted scalar ends at a colon that a blank or the end follows. It also ends at a `#` that follows a blank. Inside flow style, each of the characters `,[]{}` ends it too.
- **Quoted scalars:** A scalar that begins with a quote is a quoted scalar, and it is always a string. In single quotes, `''` means one quote. Double quotes accept backslash escapes. A quote later in a plain scalar is an ordinary character, and the value keeps it.
- **Booleans in version 1.1:** The words are `yes`, `no`, `true`, `false`, `on` and `off`. Each may be written in lower case, in upper case or with one capital, as in `Yes`.
- **Comments:** A `#` at the start of a line or after a blank starts a comment.

## Examples

The source gives one input, which is the line `flag: on` in Example 2. All other text and all results were written for this bank.

**Example 1:** A block value holds commas.

```text
columns: id,amount,currency
limit: 3

expected: {"columns": "id,amount,currency", "limit": 3}
buggy loader: YamlError, line 1: unexpected ',' after a value
```

**Example 2:** A file uses switch words.

```text
flag: on
sandbox: Off

expected: {"flag": True, "sandbox": False}
buggy loader: {"flag": "on", "sandbox": "Off"}
```

**Example 3:** A file uses `yes` and `No`.

```text
live: yes
refunds: No

expected: {"live": True, "refunds": False}
buggy loader: {"live": False, "refunds": False}
```

**Example 4:** A list ends with a comma.

```text
currencies: [usd, eur, ]

expected: {"currencies": ["usd", "eur"]}
buggy loader: {"currencies": ["usd", "eur", None]}
```

**Example 5:** A value is a CSV row with a quoted field. The quotes are part of the text, because the value does not begin with one.

```text
row: 7,"Smith, Jo",usd

expected: {"row": '7,"Smith, Jo",usd'}
buggy loader: YamlError, line 1: unexpected ',' after a value
```

This example has two causes. After a repair of the first one, the value still loses its quotes and becomes `7,Smith, Jo,usd`.

**Example 6:** This text already works in the buggy loader, so it must keep working.

```text
accounts:
  - id: 7
    name: 'yes'
  - id: 8
    name: ~

expected: {"accounts": [{"id": 7, "name": "yes"}, {"id": 8, "name": None}]}
```

## Constraints

- Use Python 3 and the standard library only.
- The round lasts 60 minutes. Plan about 10 minutes to read, 10 to 12 minutes per bug, and 5 minutes to review.
- Keep every test that passes today green. Change as little code as the root cause allows.
- Text outside the supported part must raise `YamlError`, and from `load` the message starts with the line number. It must never give a wrong value without an error.
- Collections nest at most `MAX_DEPTH` levels deep.

The source gives no limits, so the last two points were chosen for this bank.

## Variants

The source shows no variants. These two were added for this bank, and the tests cover both.

1. **YAML 1.2:** With `version="1.2"`, only the `true` and `false` words are booleans. The text `country: no` then gives the string `"no"`, while version 1.1 gives `False`. Numbers change too, so `010` is 10 in version 1.2 and 8 in version 1.1.
2. **Writer:** `dump_flow(value)` writes one line that `load` reads back as the same value under both versions. It puts double quotes around text only when they are needed. For `{"country": "no", "row": "a,b", "n": 5}` it returns `{country: "no", row: "a,b", n: 5}`.

These facts about the round come from the source:

- **Scoring:** The Q1 2026 report calls 2 fixed bugs acceptable and 3 strong. Interviewers ask about the debugging method and the root cause.
- **Other Java repositories:** The same report lists a JSON parser and a circuit breaker library called Failsafe.

## Follow-ups

The source gives no follow-up questions. It does say that the interviewer probably knows this code even when you do not. These questions were written for this bank.

1. How did you find each bug, and why did you use a debugger?
2. Which of the bugs is the most dangerous in production, and why?
3. How would you stop the resolver and the constructor from disagreeing again?
4. A customer's file has `country: no` for Norway. What would you change?
5. A plain value holds a CSV row with quoted fields. Which code should remove those quotes, and when?
6. Is it safe to load YAML that a customer uploads?
7. How would you support files that are too large for memory?

## Assumptions

**Scope:**

1. Anchors, aliases, explicit tags, block text with `|` or `>`, document markers, and values or flow collections that span lines are outside the supported part. They raise `YamlError`.
2. A document may be a single value, such as `hello, world` or `[a, b]`. A document with no content gives `None`.
3. A list entry such as `[a: 1]` is legal in full YAML, but it raises `YamlError` here.

**Scalars:**

4. Only the listed spellings are special. `yEs`, `y` and `n` are strings, and `nULL` is a string. The null words are `~`, `null`, `Null`, `NULL` and the empty text.
5. Version 1.1 integers are decimal, octal with a leading zero, hexadecimal with `0x` and binary with `0b`. Underscores are allowed. The text `089` is not octal, so it is a string.
6. Version 1.2 integers are decimal, `0o` octal and `0x` hexadecimal, with no underscores.
7. A float needs a digit plus a decimal point or an exponent. Base 60 numbers such as `1:30`, dates, `.inf` and `.nan` stay strings.
8. Only ASCII digits count. A float that overflows and a decimal integer that Python refuses to convert because of its length raise `YamlError`.
9. A plain scalar cannot begin with a blank or with one of ``,[]{}#&*!|>'"%@` ``. It can begin with `-`, `?` or `:` only when that character does not end a token.
10. The escapes are `\"`, `\\`, `\/`, `\0`, `\n`, `\t`, `\r`, `\xNN`, `\uNNNN` and `\UNNNNNNNN`. A code for half of a surrogate pair or above `10FFFF` raises `YamlError`.

**Collections:**

11. Keys are always strings, so `on: 1` has the key `"on"`. Full YAML also resolves the type of a key.
12. A duplicate key raises `YamlError`. A key with no value gives `None`, and so does an empty item.
13. An empty entry such as `[a,,b]`, `[,]` or `{,}` raises `YamlError`. Only one comma may follow the last entry.
14. In flow style, `{a}` gives `{"a": None}`. The text `{a:1}` has the key `"a:1"`, because no blank follows the colon. After a quoted key the blank is optional.
15. The items of a list may start in the same column as the key that owns the list.
16. Exactly 50 open collections are allowed, and the next one raises `YamlError`. Block and flow collections count together.
17. A `#` directly after a closing quote or bracket is an error, because a comment needs a blank before it.
18. Only a newline ends a line, and blanks and a carriage return at the end of a line are dropped. A tab in the indentation raises `YamlError`. A tab after the dash of an item is a blank that fills one column.
19. A byte order mark at the very start of the text is ignored. Raw control characters inside a scalar are kept as they are.

**Arguments:**

20. `start` may equal the text length, and the read then raises `YamlError`. A `start` below 0 or above the length raises a plain `ValueError`.
21. An unknown version or tag raises a plain `ValueError`. Text that does not fit its tag raises `YamlError`.
22. `dump_flow` raises `ValueError` for other types, for keys that are not strings, for numbers that are not finite and for nesting above 50.
