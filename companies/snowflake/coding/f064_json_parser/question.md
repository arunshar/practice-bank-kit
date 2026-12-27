# f064: JSON parser

**Kind:** coding | **Topic:** backtracking and recursion | **Difficulty:** untagged | **Roles:** untagged | **Level:** untagged | **Round:** untagged | **Reported:** Jun 2026 | **Mentions:** 1 (May to Oct 2026)

**Source:** a reported Snowflake interview (Jun 2026). Only the title and two keywords were available. The source shows no statement, signature, example, variant or follow-up. The text below is the standard form of the problem, and every detail in it is ours. One keyword hints at the approach, so it appears only in solution.md.

## Problem

You get a string that should hold one JSON document. Turn it into native Python values, or reject it with an error that says where the problem is. You may not use a JSON library or `eval`.

| JSON | Python |
|---|---|
| object | `dict` with `str` keys |
| array | `list` |
| string | `str` |
| number with no fraction and no exponent | `int` |
| any other number | `float` |
| `true`, `false`, `null` | `True`, `False`, `None` |

The grammar has these rules:

- **Document:** It holds exactly one value of any kind. Spaces, tabs, newlines and carriage returns may surround any token.
- **Object:** It is a pair of braces around zero or more `"key": value` entries with commas between them. A key must be a string.
- **Array:** It is a pair of brackets around zero or more values with commas between them. A comma after the last item is an error, in an array and in an object.
- **String:** It sits between double quotes. A backslash starts one of the escapes `\"`, `\\`, `\/`, `\b`, `\f`, `\n`, `\r`, `\t` or `\u` plus four hex digits. A raw character below code point 32 is an error.
- **Number:** It has an optional minus sign and an integer part. An optional fraction and an optional exponent follow. The integer part is `0`, or it starts with 1 to 9. A plus sign may appear only inside the exponent.
- **Words:** `true`, `false` and `null` are lower case.

Write these names:

| Name | Result |
|---|---|
| `parse_json(text, max_depth=200, duplicate_keys="last")` | The value, for a document whose nesting is at most `max_depth` |
| `JSONParseError` | A `ValueError` with an integer attribute `position` |
| `parse_json_any_depth(text, duplicate_keys="last")` | Variant 1 |
| `to_json(value)` | Variant 3 |

## Examples

All of these examples are ours, because the source shows none.

| Input text | Result |
|---|---|
| `{"a": [1, 2.5, -3e2], "b": {"c": null}}` | `{"a": [1, 2.5, -300.0], "b": {"c": None}}` |
| ` [true, false, "x\ny"] ` | `[True, False, "x` newline `y"]` |
| `"\u0041\ud83d\ude00"` | The letter A and one emoji (code point U+1F600) |
| `{}` | `{}` |
| `7` | `7` |
| `[1, 2,]` | error at position 6 |
| `{"a" 1}` | error at position 5 |
| `01` | error at position 1 |
| `[1, 2` | error at position 5, the end of the text |

## Constraints

The source gives no limits. We assume these:

- The text has up to about $10^6$ characters.
- `parse_json` must accept nesting up to 200 by default. The caller may choose any limit from 0 to 400.
- An integer has at most 4300 digits, which is the default limit of Python's own `int` conversion.

## Variants

The source lists no variants. These three are ours.

1. **Any depth:** The nesting can reach 100,000 levels or more. `parse_json_any_depth` must return the same values and the same errors, with no depth limit.
2. **Strict keys:** With `duplicate_keys="error"`, a key that repeats inside one object is an error at the opening quote of the second copy.
3. **Writer:** `to_json(value)` turns native values back into compact JSON text. Parsing that text must give the same value back.

## Follow-ups

The source lists no follow-ups. An interviewer could ask these.

1. How would you parse a file that is larger than memory?
2. How would you keep a value such as `0.1` or a 30-digit decimal exact?
3. How would you turn a position into a helpful error message?
4. What can a hostile document do to your parser?
5. How would you test the parser?
6. The caller needs only one field from millions of documents. What would you change?

## Assumptions

- **Output type:** We return native Python values. An interviewer may ask for a node class instead, and then only the construction lines change.
- **Subset:** We support the full grammar above. Ask first, because an interviewer may drop escapes or floats to save time.
- **Input type:** The input is a `str`. Anything else raises `TypeError`.
- **Error position:** It is the zero-based index of the first character that cannot continue the document. It equals `len(text)` when the text ends too soon.
- **Special positions:** A bad or cut-off escape reports its backslash. A misspelled word, or a number that is out of range, reports its first character. Nesting that is too deep reports the bracket or brace that crosses the limit.
- **Depth:** A scalar has depth 0, and each open array or object adds 1. So `[]` has depth 1 and needs `max_depth` of at least 1. A document exactly at the limit is accepted.
- **Bad options:** A `max_depth` that is not an integer from 0 to 400 raises a plain `ValueError`. So does an unknown `duplicate_keys` value.
- **Duplicate keys:** The last value wins by default. Two keys are equal when their decoded strings are equal, so `"a"` and `"\u0061"` are the same key.
- **Negative zero:** `-0` gives the integer `0`, and `-0.0` gives the float `-0.0`.
- **Number range:** A float that overflows to infinity is an error. A float too small to represent becomes zero. `NaN` and `Infinity` are errors, because JSON has no such words.
- **Surrogates:** A `\u` high surrogate followed at once by a `\u` low surrogate makes one character. A surrogate without its partner is an error, and so is a raw surrogate character in the text.
- **Digits and spaces:** Only the ten ASCII digits and the four whitespace characters above count. A byte order mark or a no-break space is an error outside a string.
- **Writer:** `to_json` keeps the key order, adds no spaces and leaves non-ASCII characters as they are. It raises `ValueError` for infinity, NaN, a key that is not a string, a surrogate, an integer with more than 4300 digits, a container that contains itself and any other type.
