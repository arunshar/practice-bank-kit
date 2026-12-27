# i014: Nested JSON schema validator from string input

**Kind:** coding | **Topic:** backtracking and recursion | **Roles:** SWE | **Level:** IC14 | **Round:** second algorithm round of the virtual onsite, 45 minutes | **Reported month:** Aug and Sep 2026 | **Mentions:** 2 | **Difficulty:** untagged

**Source:** reported Pinterest interviews (Aug and Sep 2026). Only a short summary was available. It says that the task is a schema validator for nested JSON, that every input arrives as a string, and that the parsing is done by hand without `json.loads`. A trend list also shows a "dataset schema validator" with two mentions and the keywords validation and parsing. I treat both as one question, and the shared topic and months are the only evidence for that. The schema format, the signatures, the examples, the variants and the follow-ups below are mine.

## Problem

You receive two strings. The first holds a JSON document. The second holds a schema, which is also written in JSON. Decide whether the document has the shape that the schema describes.

You may not use `json.loads` or any other ready-made parser, and you may not use `eval`. Write two functions:

- `parse_json(text)` returns the value that a JSON text describes, and it raises `ValueError` when the text is malformed.
- `validate(data_text, schema_text) -> bool` returns whether the data conforms to the schema.

A schema is a JSON object, and its `type` says what it accepts:

| Schema | Accepts |
|---|---|
| `{"type": "string"}` | a string |
| `{"type": "integer"}` | a number written without a fraction or an exponent, such as `3` |
| `{"type": "number"}` | any number |
| `{"type": "boolean"}` | `true` or `false` |
| `{"type": "null"}` | `null` |
| `{"type": "any"}` | every value |
| `{"type": "array", "items": S}` | an array in which every element conforms to the schema `S` |
| `{"type": "object", "properties": {name: S}, "required": [names], "allow_extra": bool}` | an object that follows the three rules below |

The object rules are:

- Every name in `required` must be present in the data.
- Each declared field that is present must conform to its own schema.
- When `allow_extra` is `false`, the data may not hold a field that `properties` does not declare. The default is `true`.

Any schema may also hold `"nullable": true`, and then it accepts `null` as well. Objects and arrays can nest inside each other to any depth.

Malformed data text does not conform, so `validate` returns `False`. A malformed schema is a mistake by the caller, so it raises `ValueError`.

## Examples

All examples are mine, because the source shows none. The first four use this schema for a board:

```json
{
  "type": "object",
  "required": ["id", "pins"],
  "allow_extra": false,
  "properties": {
    "id": {"type": "integer"},
    "title": {"type": "string", "nullable": true},
    "pins": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["url", "saves"],
        "properties": {"url": {"type": "string"}, "saves": {"type": "integer"}}
      }
    }
  }
}
```

```text
1. {"id": 7, "title": null, "pins": [{"url": "a.png", "saves": 2}]}   -> True
2. {"id": 7, "pins": [{"url": "a.png"}]}                              -> False, saves is missing
3. {"id": "7", "pins": [{"url": "a.png", "saves": true}, {"saves": 1}], "vip": 1}
   -> False, for four separate reasons
4. {"id": 7, "pins": []                                               -> False, the text ends too early
```

These small cases fix the edge rules. `NEED_A` is `{"type": "object", "required": ["a"], "properties": {"a": {"type": "any"}}}`.

```text
data              schema                                          result
true              {"type": "integer"}                             False
1.0               {"type": "integer"}                             False
[]                {"type": "array", "items": {"type": "string"}}  True
{"a": null}       NEED_A                                          True
{}                NEED_A                                          False
"}, {"            {"type": "string"}                              True
{"\u0061": 1}     NEED_A                                          True, the escape spells a
{"a": 1, "a": 2}  NEED_A                                          False, the name repeats
```

## Constraints

The source gives no limits. These are my choices:

- Each text can hold up to about one million characters.
- Nesting can be 50,000 levels deep.
- Strings can hold every JSON escape, including `\uXXXX`.
- A number literal may have at most 1,000 characters.

## Variants

All variants are mine.

1. **Report every violation:** `find_violations(data_text, schema_text, limit=None)` returns a list of `Violation(path, code)`. The root path is `$`, a field adds `.name`, and an array index adds `[i]`. The codes are `type`, `missing`, `unexpected` and `malformed`. With `limit`, it returns only the first `limit` violations. Example 3 gives:

   ```text
   ("$.id", "type"), ("$.pins[0].saves", "type"), ("$.pins[1].url", "missing"), ("$.vip", "unexpected")
   ```

   Example 4 gives `("$", "malformed")`.
2. **Dataset:** `check_dataset(dataset_text, schema_text)` receives one JSON record per line. It returns a list of `(line number, Violation)`. One bad line must not stop the check of the others. The schema below requires an integer `id`.

   ```text
   line 1: {"id": 1}
   line 2: (blank)
   line 3: {"id": "2"}
   line 4: {"id": 3
   line 5: {}
   result: (3, ("$.id", "type")), (4, ("$", "malformed")), (5, ("$.id", "missing"))
   ```

3. **Shape notation:** `matches_shape(data_text, shape_text) -> bool` uses a schema that looks like the data. A string names a scalar type, and a `?` at its end also allows `null`. `[S]` is an array of `S`, and `[]` is an array of anything. An object lists its fields, a `?` at the end of a name makes that field optional, and extra fields are not allowed.

   ```text
   shape: {"id": "integer", "title?": "string?", "pins": [{"url": "string", "saves": "integer"}]}
   Example 1 -> True.  {"id": 7, "pins": []} -> True.  {"id": 7} -> False.  Example 3 -> False.
   ```

## Follow-ups

The source shows no follow-up questions. These are mine:

1. What happens in your code when the input is nested 50,000 levels deep?
2. Can you reject bad data before you have read all of it?
3. The dataset is 100 GB. How do you check it?
4. How would you add rules such as a minimum value, a list of allowed values, or a choice between two schemas?
5. Can a schema refer to itself, so that it describes a comment thread?
6. How would you make the error for malformed text more useful?
7. How would you test a parser that you wrote by hand?
8. When would you use a library in place of this code?

## Assumptions

- **Grammar:** The text follows standard JSON. Single quotes, comments, trailing commas, `NaN`, `Infinity`, a leading `+` and leading zeros are malformed. White space is only space, tab, line feed and carriage return.
- **Top level:** Any JSON value may stand at the top level. Empty text is malformed.
- **Numbers:** `1.0` and `1e2` are numbers and are not integers. JSON Schema drafts from 6 onward accept `1.0` as an integer, so confirm this in the round. `-0` is the integer 0. A number with a fraction or an exponent that is too large for a float, such as `1e999`, is malformed. An integer is exact at any allowed length. A literal of exactly 1,000 characters is accepted, and one of 1,001 is malformed.
- **Strings:** A raw control character below U+0020 is malformed. Two `\u` escapes that form a surrogate pair become one character. A lone surrogate escape is kept as it is.
- **Repeated names:** An object that repeats a field name is malformed, and names are compared after escapes are decoded. Standard JSON discourages repeats and leaves the behavior open.
- **Missing and null:** A field that is present with the value `null` is not missing. It then has to pass its own schema.
- **Empty containers:** `[]` conforms to every array schema, and `{}` conforms to every object schema with no required field. An array schema with no `items` accepts any elements.
- **Malformed schemas:** Unknown types, unknown schema keys, a required name that is not declared and a required name that repeats all raise `ValueError`. The schema is checked in full first, so its error wins over malformed data.
- **Order of violations:** Array elements follow by index. Declared fields follow in schema order, and unexpected fields come last in data order. A nested value is reported fully before the next one starts. A value with a `type` violation is not checked further.
- **Malformed data:** It gives the single violation `("$", "malformed")`.
- **Paths:** A name made of ASCII letters, digits and underscores that does not start with a digit is written as `.name`. Any other name is written in brackets and quotes, such as `$["a.b"]`. Inside the quotes, a quote and a backslash get a backslash, and a control character becomes a `\u` escape.
- **Limit:** It must be a positive integer. Zero, negative numbers and `True` raise `ValueError`.
- **Dataset lines:** Only a line feed ends a record. Lines that hold only JSON white space are skipped but still counted, and numbering starts at 1.
- **Shape notation:** The notation has no way to write a nullable array or object. A field declared both as `a` and `a?` raises `ValueError`, and so does an array shape with two or more elements.
- **Argument types:** An argument that is not a string raises `ValueError`.
