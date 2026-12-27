# a111: Get a nested value by a path string

**Kind:** coding | **Topic:** backtracking and recursion | **Roles:** SWE | **Level:** not stated | **Round:** onsite coding, 30 minutes | **Reported month:** Apr 2026 | **Mentions:** 1 (a single report) | **Difficulty:** medium

**Source:** a reported Amazon interview (Apr 2026). A full question page was available, and it is restated here in our own words. The exact rules for missing values and malformed paths are my own choices, and the Assumptions section lists them.

## Problem

You have a value built from maps and arrays that can sit inside each other to any depth, like parsed JSON. In Python the maps are `dict` objects with string keys and the arrays are `list` objects.

Write `get(obj, path, default=None)`. The `path` string says how to walk from `obj` to one value inside it.

- A name such as `ab` or `.c` picks the entry with that key from a map.
- A number in square brackets such as `[2]` picks the element at that zero-based position in an array.
- A dot separates a name from whatever comes before it. A bracket follows directly, with no dot.

Return the value that the path reaches. Return `default` when the path is well formed but the structure has no such value. Raise `ValueError` when the path itself is malformed.

## Examples

The first example comes from the source. It shows the object with an innermost list of 50 items, but it does not list them. I filled that list with the numbers 0 to 49, so the result 13 is mine.

`ab[1].c.d[2][13]` reads as: key `ab`, position 1, key `c`, key `d`, position 2, position 13.

```text
obj  = {"ab": [None, {"c": {"d": [None, None, [0, 1, 2, ..., 49]]}}]}
path = "ab[1].c.d[2][13]"
result = obj["ab"][1]["c"]["d"][2][13] = 13
```

The source also suggests `a.b[0].c[2][13]` as a test path, with no object. The source names `a..b`, `a[]`, `a[1.2]`, a trailing dot and a trailing `[` as paths to discuss. My choice is that each one raises `ValueError`.

All the examples below are mine. They use this object.

```text
obj = {"a": {"b": [10, 20, {"c": None}]}, "0": "zero", "n": 0}
```

| Path | Default | Result | Reason |
|---|---|---|---|
| `a.b[1]` | `None` | `20` | Every step exists. |
| `a.b` | `None` | `[10, 20, {"c": None}]` | A path may stop at a map or an array. |
| `a.b[2].c` | `"none"` | `None` | The stored value is `None`, so the default is not used. |
| `n` | `99` | `0` | Zero is a real value. |
| `0` | `None` | `"zero"` | A bare number is a key. |
| `a.b[3]` | `-1` | `-1` | The position is past the end. |
| `a.x.y` | `-1` | `-1` | The key `x` is missing. |
| `n.b` | `-1` | `-1` | A number has nothing inside it. |
| `a.b.0` | `-1` | `-1` | A key cannot pick from an array. |
| empty string | `None` | `obj` itself | There are no steps to take. |
| `a..b` | any | `ValueError` | A name is empty. |
| `a.b[-1]` | any | `ValueError` | An index holds digits only. |
| `a[1.2]` | any | `ValueError` | An index is a whole number. |
| `a.` or `a[` | any | `ValueError` | The path stops too early. |

## Constraints

The source states no limits. I use these.

- The path can hold up to $10^5$ characters.
- The structure can be nested up to $5 \times 10^4$ levels deep.
- Map keys are strings.
- An index has 1 to 18 digits and no extra leading zero.

## Variants

The source names the first six. The exact signatures and rules are mine. I added the last one. Each variant uses the rules of `get` unless it says otherwise.

1. **Set a value (source):** Write `set_value(obj, path, value)`, which stores a value at the path and changes `obj` in place. Missing maps and arrays along the way are created. An index equal to the array length appends one element. A larger index raises `IndexError`. A step that does not fit the container already there raises `TypeError`. An empty path or a malformed path raises `ValueError`. When the call raises, `obj` must stay unchanged.
2. **Existence test (source):** Write `has(obj, path)`, which returns `True` when the path reaches a value that exists. A stored `None` exists.
3. **Strict lookup (source):** Write `get_strict(obj, path)`, which raises in place of returning a default. It raises `KeyError` for a missing key, `IndexError` for a position past the end and `TypeError` for a step that does not fit.
4. **Library style lookup (source):** Write `get_loose(obj, path, default=None)`, in the spirit of the `get` function in the Lodash library. A name made of digits, as in `a.0`, may also pick from an array. A bracketed number may also pick the matching string key from a map. A stored `None` is returned, and the default covers only a missing value. This is a chosen part of the library behavior and not a full copy.
5. **Escaped dots (source):** Write `get_escaped(obj, path, default=None)`. A backslash before a dot, a square bracket or another backslash makes that character part of the name. So `a\.b` is the single key `a.b`.
6. **Negative indices (source):** Write `get_with_negative(obj, path, default=None)`. The step `[-1]` picks the last element.
7. **Quoted keys (mine):** Write `get_quoted(obj, path, default=None)`. It accepts everything that `get` accepts, plus a key in double quotes inside brackets, such as `a["x.y"][0]`. A quoted key may hold any character. A backslash comes before a double quote or another backslash that belongs to the key.

## Follow-ups

The source names the first four topics. The rest are ones that I would expect.

1. Should a missing segment give a default value or raise an error? (source)
2. How do you write `set` and `has` for the same paths? (source)
3. How do you support a key that contains a dot? (source)
4. What do you do with malformed paths and negative indices? (source)
5. How do you tell a missing value from a stored `None`?
6. The same few paths are read from millions of objects. What do you change?
7. What happens when the nesting is very deep?
8. How would you support a wildcard such as `items[*].price`?
9. What would you tell the caller when a lookup fails in production?

## Assumptions

1. **Missing values:** `get` returns `default` for a missing key, an index past the end, and a step whose type does not fit the current value. A name fits only a map, and a bracketed index fits only an array.
2. **Stored falsy values:** `None`, `0`, `False`, `""` and empty containers are real values, so `get` returns them as they are.
3. **Malformed paths:** `get` raises `ValueError` even when an earlier step is missing. A malformed path is a caller bug, so the data does not hide it. A path that is not a string also raises `ValueError`.
4. **Empty path:** The empty string has zero steps, so `get` returns `obj` itself.
5. **Names:** A name has at least one character and holds no dot and no square bracket. All other characters are literal, including spaces, quotes and non-English letters. Upper and lower case differ.
6. **Bare numbers:** `a.0` uses the string key `"0"`. Only `a[0]` uses position 0.
7. **Indices:** Only the ten ASCII digits count. The text `[01]`, `[-1]`, `[+1]`, `[ 1]`, `[]` and any index above 18 digits are malformed. The last valid position is the array length minus 1, and an index equal to the length is missing.
8. **Start of the path:** A path may start with a bracket, as in `[0].a`, because the outer value may be an array. A path may not start with a dot.
9. **After a bracket:** The next character must be a dot, another opening bracket or the end. So `a[0]b` and `a.[0]` are malformed.
10. **Strings are single values:** An index does not pick a character out of a string.
11. **No side effects:** `get` never changes the structure, even when a map creates entries on access.
12. **Empty quoted key:** `[""]` is valid in `get_quoted` and picks the empty string key. A backslash before any other character is malformed.
13. **Missing or raise:** The source leaves this to the interviewer. `get` returns a default, and `get_strict` raises.
14. **Keys on arrays:** The source leaves this to the interviewer. `get` does not allow it, and `get_loose` does.
15. **Escapes:** In `get_escaped`, a backslash before any other character, or at the end, is malformed. In `get`, a backslash is an ordinary character.
16. **Negative indices:** `[-k]` with $k \ge 1$ counts from the end. `[-0]` and `[-01]` are malformed. A position before the start is missing.
17. **Digit names in `get_loose`:** A name picks from an array only when it is written like a valid index, so `a.01` is missing. Strings are still single values.
