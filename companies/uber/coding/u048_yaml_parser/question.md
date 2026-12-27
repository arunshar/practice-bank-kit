# u048: Simplified YAML parser that prints JSON

- **Kind:** coding
- **Topic:** backtracking and recursion
- **Difficulty:** not tagged
- **Roles:** Software Engineer, grocery backend
- **Level:** not given
- **Round:** phone screen
- **Reported month:** Jul 2026, for an interview between Apr and Jun 2026. The trend guide lists it under Aug 2026.
- **Mentions:** 1 between May and Oct 2026
- **Source:** a reported Uber interview (Jul 2026)

**What the source holds:** The candidate wrote only that the task was to implement a parser, and the title calls it a YAML parser. The report points to a similar question elsewhere, which is not included here. The page adds the full statement, two examples, limits and a short solution outline. The candidate said that the question is not a common one.

## Problem

Write a program that reads YAML text from standard input, builds the nested value that it describes, and prints that value as a single line of JSON.

Only this part of YAML is needed:

- **Indentation:** It uses spaces, and it is consistent inside each nesting level.
- **Mappings:** A line `key: value` adds one entry to an object.
- **Nested blocks:** A line `key:` with no value takes the deeper block below it as its value.
- **Lists:** Each line that begins with `- ` adds one element to a list.
- **Scalars:** A value is a string, an integer, a floating-point number, `true`, `false`, `null` or `~`. The last two both mean null. A string can be plain, in single quotes or in double quotes.
- **Skipped lines:** Blank lines have no effect. Lines whose first visible character is `#` are comments and also have no effect.

You do not need anchors, aliases, strings that span lines, inline collections, complex keys or tags.

The JSON must list object keys in lexicographic order, and it must have no unneeded spaces.

The tests call these functions:

| Call | Result |
|---|---|
| `parse_scalar(token)` | The Python value of one scalar token |
| `parse_yaml(text, inline_comments=False)` | The nested dicts, lists and scalars |
| `to_json(value)` | One line of JSON |
| `yaml_to_json(text, inline_comments=False)` | The two steps above together |
| `main()` | Reads standard input and prints the JSON line |

The source names only the standard input form. I chose the function names.

## Examples

Examples 1 and 2 come from the source. Examples 3 and 4 are mine.

**Example 1:**

```
server:
  host: localhost
  port: 8080
```

```
{"server":{"host":"localhost","port":8080}}
```

**Example 2:**

```
service:
  enabled: true
  replicas: 3
  tags:
    - backend
    - production
```

```
{"service":{"enabled":true,"replicas":3,"tags":["backend","production"]}}
```

**Example 3:** Quotes keep a value as text, and a key without a value is null.

```
# release settings
port: '8080'
limit: 2.5

owner:
backup: ~
```

```
{"backup":null,"limit":2.5,"owner":null,"port":"8080"}
```

**Example 4:** A list can hold lists and objects.

```
-
  - 1
  - 2
-
  a: true
```

```
[[1,2],{"a":true}]
```

## Constraints

- The input has at most 100,000 characters.
- The input has at most 10,000 lines.
- The nesting depth is at most 1,000.

## Variants

The source has one form. I added these three variants, because real YAML files use all of them.

- **Compact items:** An item can hold the first key of an object on the same line, as in `- name: build`. The other keys of that object line up under `name`. An item can also hold another item, as in `- - 1`.
- **Lists at the indent of their key:** The items of a list can start at the same column as the key that owns the list.
- **Inline comments:** With `inline_comments=True`, a `#` that follows a space outside quotes starts a comment that runs to the end of the line.

## Follow-ups

The source reports no follow-up. These are likely ones that I added.

1. What happens at a nesting depth of 1,000 or more?
2. How would you handle a file that is too large to hold as text in memory?
3. How would you report errors in a way that helps the person who wrote the file?
4. How would you add inline collections such as `[1, 2]` and `{a: 1}`?
5. How would you add anchors and aliases?
6. How would you test this parser?
7. Why should a production service use a library, and what is the risk with it?

## Assumptions

**Scalars:**

- A quoted token is always a string, so `'8080'` and `"true"` stay text.
- Single quotes have one special form, where `''` means one quote. Double quotes accept the escapes `\"`, `\\`, `\/`, `\n`, `\t` and `\r`. Any other escape is an error.
- Only the exact lowercase words `true`, `false` and `null`, and `~`, are special. `True` and `yes` are strings.
- An integer is an optional sign and ASCII digits. Leading zeros are allowed, so `007` is 7. More than 4,300 digits raise `ValueError`.
- A float needs a digit plus a decimal point or an exponent, so `1.`, `.5` and `1e3` are floats. A number that overflows to infinity stays a string, because JSON has no infinity.
- Anchors, tags and inline collections are not decoded. A value such as `[1, 2]` stays a string.

**Keys:**

- A key ends at the first `:` that a space or the end of the line follows. `http://h:80` therefore has no key, and `m: b: c` gives the string `b: c`.
- Keys are always strings, because JSON needs strings. `8080: a` has the key `"8080"`. A key can be quoted.
- An empty plain key and a duplicate key in one object raise `ValueError`.

**Blocks:**

- Any deeper indent opens a block, and sibling blocks can use different indents. The first content line sets the indent of the document.
- A key or an item with no value and no block is null.
- Text with no content lines gives `null`.
- The document must be a mapping or a list. A line that is neither a key nor an item, such as `hello` or `---`, raises `ValueError`.
- These cases also raise `ValueError`: a deeper line after an inline value, an indent that matches no open block, keys and items mixed in one block, and a tab in the indentation of a content line.
- Every parse error starts with the line number, which counts from 1 and includes skipped lines.

**Text and output:**

- A `#` inside a value is part of the value in the base problem, because the source ignores only full-line comments.
- Only a newline ends a line. Spaces, tabs and a carriage return at the end of a line are removed.
- Lexicographic order means order by Unicode code point, so `"10"` comes before `"9"` and `"B"` before `"a"`.
- Non-ASCII characters are printed as `\u` escapes, which is valid JSON.
