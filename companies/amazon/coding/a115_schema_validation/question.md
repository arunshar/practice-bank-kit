# a115: Recursive schema validation

**Metadata:** kind: coding | topic: backtracking and recursion | roles: RE, MLE | level: the page says that the original was a Principal SDE round, and it also mentions Staff-level grading | round: onsite coding for a team the page calls FAR, 60 minutes | reported: Mar 2026 (last asked 21 Mar 2026) | mentions: 1 | difficulty: hard | frequency: single report

**Source:** a reported Amazon interview (Mar 2026). A full page was available. It gives the problem, one example, a follow-up on references and some preparation notes. The page calls its list of notes a guide to the round, so the exact interface in the room may differ. The first schema format below, the extra examples, variants 1 to 5 and follow-ups 1 to 8 are mine.

## Problem

You receive two things. The first is a piece of JSON-like data, made of dicts, lists, strings, numbers, booleans and `None`. The second is a schema that describes the shape the data must have. Decide whether the data conforms to the schema.

Write `conforms(data, schema) -> bool`. A schema is itself a dict, and `type` names what it accepts:

| Schema | Accepts |
|---|---|
| `{"type": "string"}` | a string |
| `{"type": "integer"}` | a whole number such as `3` |
| `{"type": "number"}` | an integer or a finite float |
| `{"type": "boolean"}` | `True` or `False` |
| `{"type": "null"}` | `None` |
| `{"type": "any"}` | every value |
| `{"type": "array", "items": S}` | a list in which every element conforms to the schema `S` |
| `{"type": "object", "properties": {name: S}, "required": [names], "allow_extra": bool}` | a dict that follows the three object rules below |

The object rules are:

- Every name in `required` must be present in the data.
- Each declared field that is present must conform to its own schema.
- When `allow_extra` is `False`, the data may not hold a field that `properties` does not declare. The default is `True`.

Any schema may also hold `"nullable": True`, and then it accepts `None` as well. Objects and arrays can nest inside each other to any depth.

On failure, the report says that you may also be asked for the failing path. It names primitive types, lists with a schema for the items, objects with required and optional keys, and fields that may be `None`. The report's own example uses the key names of JSON Schema, and variant 6 covers that spelling.

The report says that the round looks closely at class design and edge cases. I also assume that new kinds of rules will arrive during the round, so plan for them.

## Examples

**From the source:** this is the only example that the report gives. It returns `True`.

```python
schema = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "tags": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["name"],
}
data = {"name": "foo", "tags": ["a", "b"]}
# validate(data, schema) -> True
```

All the examples below are mine. The first three use this order schema:

```python
ORDER = {
    "type": "object",
    "required": ["id", "lines"],
    "allow_extra": False,
    "properties": {
        "id": {"type": "integer"},
        "note": {"type": "string", "nullable": True},
        "lines": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["sku", "qty"],
                "properties": {"sku": {"type": "string"}, "qty": {"type": "integer"}},
            },
        },
    },
}
```

```text
1. {"id": 7, "note": None, "lines": [{"sku": "A1", "qty": 2}]}   -> True
2. {"id": 7, "lines": [{"sku": "A1"}]}                           -> False, qty is missing
3. {"id": "7", "lines": [{"sku": "A1", "qty": True}, {"qty": 1}], "vip": 1}
   -> False, for four separate reasons
```

These small cases fix the edge rules:

```text
conforms(True, {"type": "integer"})   -> False
conforms(1.0,  {"type": "integer"})   -> False
conforms([],   {"type": "array", "items": {"type": "string"}})   -> True
conforms({"a": None}, {"type": "object", "required": ["a"], "properties": {"a": {"type": "any"}}})  -> True
conforms({},          {"type": "object", "required": ["a"], "properties": {"a": {"type": "any"}}})  -> False
```

## Constraints

The source gives no limits. These are my choices:

- The data and the schema can each hold up to about $10^5$ nodes.
- Nesting can be deeper than 1,000 levels.
- One schema is often used to check many documents.
- A malformed schema raises `ValueError` before any data is checked.

## Variants

Variants 1 to 5 are mine. They use a class, `SchemaValidator(schema, definitions=None, custom_types=None)`, with the methods `is_valid(data) -> bool` and `errors(data, limit=None) -> list[Violation]`.

1. **Report every error:** `errors` returns all violations as `Violation(path, code)`. The root path is `$`, a field adds `.name`, and a list index adds `[i]`. Example 3 gives:

   ```text
   ("$.id", "type"), ("$.lines[0].qty", "type"), ("$.lines[1].sku", "missing"), ("$.vip", "unexpected")
   ```

   With `limit`, it returns only the first `limit` violations.
2. **Limits and choices:** Numbers accept `minimum` and `maximum`. Strings and arrays accept `min_length` and `max_length`. The form `{"enum": [...]}` accepts only the listed scalars.
3. **Alternatives:** The form `{"any_of": [S1, S2, ...]}` accepts a value that conforms to at least one branch.

   ```text
   schema: {"type": "array", "items": {"any_of": [{"type": "integer", "minimum": 0}, {"enum": ["auto", "off"]}]}}
   data:   [3, "auto", -1, "on"]
   errors: ("$[2]", "no_match"), ("$[3]", "no_match")
   ```

4. **Named schemas:** `definitions` maps names to schemas, and `{"ref": "name"}` stands for one of them. A definition may refer to itself, so a schema can describe a tree.

   ```text
   definitions: {"node": {"type": "object", "required": ["value"], "allow_extra": False,
                          "properties": {"value": {"type": "integer"},
                                         "children": {"type": "array", "items": {"ref": "node"}}}}}
   schema: {"ref": "node"}
   data:   {"value": 1, "children": [{"value": 2}, {"value": 3, "children": [{}]}]}
   errors: ("$.children[1].children[0].value", "missing")
   ```

5. **Custom types:** `custom_types` maps a new type name to a function that returns `True` for an accepted value. With an `even` type, the list `[2, 3, "4"]` gives a `type` error at `$[1]` and at `$[2]`.

The error codes are `type`, `missing`, `unexpected`, `enum`, `too_small`, `too_large`, `too_short`, `too_long` and `no_match`.

6. **JSON Schema spelling (from the source):** The report says that JSON Schema draft-07 is the implied reference, and that you should pick a subset and state it. Write `validate(data, schema, documents=()) -> bool` and `pointer_errors(data, schema, documents=(), limit=None) -> list[PointerError]`. A `PointerError(pointer, message)` holds a JSON Pointer and a message. The interface and the subset below are my choices.

   | Keyword | Meaning |
   |---|---|
   | `type` | `object`, `array`, `string`, `integer`, `number`, `boolean` or `null`, or a pair such as `["string", "null"]` |
   | `properties`, `required`, `additionalProperties` | the object rules; `additionalProperties` is `True` or `False` and defaults to `True` |
   | `items`, `minItems`, `maxItems` | the array rules |
   | `minLength`, `maxLength`, `minimum`, `maximum` | string and number limits |
   | `enum`, `anyOf`, `nullable` | choices, alternatives, and `None` allowed |
   | `$ref`, `$id`, `definitions` | references; see below |

   A `$ref` can be `#` (the current document), `#/definitions/NAME`, the `$id` of a document, or `ID#/definitions/NAME`. `documents` lists the other schemas, and each of them has an `$id`.

   ```text
   person: {"$id": "person", "type": "object", "required": ["name"],
            "properties": {"name": {"type": "string"}, "pet": {"$ref": "pet"}}}
   pet:    {"$id": "pet", "type": "object", "properties": {"owner": {"$ref": "person"}}}
   pointer_errors({"name": "a", "pet": {"owner": {}}}, person, [pet])
     -> [("/pet/owner/name", "required field is missing")]
   ```

   The messages are:

   | Situation | Message |
   |---|---|
   | wrong type | `wrong type` |
   | required field absent | `required field is missing` |
   | field not allowed | `field is not allowed` |
   | not in `enum` | `value is not one of the choices` |
   | below `minimum` | `number is too small` |
   | above `maximum` | `number is too large` |
   | string or array too short | `value is too short` |
   | string or array too long | `value is too long` |
   | no `anyOf` branch matches | `value matches no branch` |

## Follow-ups

Follow-ups 1 to 8 are mine. Follow-ups 9 and 10 come from the source.

1. How would another engineer add a new rule without changing your existing code?
2. What happens when the data is nested 50,000 levels deep?
3. Two `any_of` branches overlap and the schema refers to itself. How slow can the check get?
4. How would you give a useful error when no `any_of` branch matches?
5. The service checks one million documents a minute against a few schemas. What would you change?
6. The document is 10 GB and does not fit in memory. What can you still check?
7. A team changes the schema. How do you know whether old data still conforms?
8. How would you test this?
9. How would you support `$ref`, including schemas that refer to each other in a loop?
10. Which parts of JSON Schema draft-07 does your version support, which does it leave out, and what will you finish first if time runs short?

## Assumptions

- **Numbers:** `True` and `False` are not numbers. `1.0` is a number. It is not an integer in the first format, and it is an integer in variant 6, as in draft-07. Confirm this in the round. `NaN` and infinities are not accepted as numbers. No value is ever converted to another type.
- **Containers:** Only a `dict` is an object, and only a `list` is an array. A tuple is neither. A dict that has a non-string key gets a `type` error at its own path.
- **Missing and null:** A field that is present with the value `None` is not missing. It then has to pass its own schema.
- **Absent optional field:** It produces no error.
- **Required names:** Each one must be declared in `properties`, and none may repeat. Otherwise the schema is malformed.
- **Bounds:** Every minimum and maximum is inclusive. A value equal to a bound passes. A string length counts Python characters (code points).
- **Empty containers:** `[]` conforms to every array schema that sets no positive `min_length`. An array with no `items` accepts any elements.
- **`any` values:** The check does not look inside a value that `any` accepts.
- **Enum:** A choice matches only when both the type and the value match, so `1`, `1.0` and `True` are three different choices.
- **Error order:** A container's own length error comes first. Array elements follow by index. Declared fields follow in schema order, and unexpected fields come last in data order.
- **After an error:** A `type` error stops the check of that value. A length error does not stop the check of the elements.
- **Alternatives:** A value that matches no branch gives one `no_match` error at its own path. The errors inside the branches are not reported.
- **Paths:** A field name made of ASCII letters, digits and underscores that does not start with a digit is written as `.name`. Any other name is written as a JSON string in brackets, such as `$["a.b"]`.
- **Malformed schemas:** Each schema has exactly one of `type`, `enum`, `any_of` and `ref`. Unknown keys, unknown types, unknown names, a minimum above its maximum and a custom type that reuses a built-in name all raise `ValueError`. Definitions that nobody uses are checked too.
- **Endless definitions:** A definition that reaches itself without moving to a nested value, such as `a = {"ref": "a"}`, raises `ValueError`.
- **Data that contains itself:** JSON cannot express it. If the check runs into such a loop, it raises `ValueError`.
- **Variant 6, shared rules:** The assumptions above also hold for variant 6, except for `1.0` as an integer and the key names. An empty pointer names the root. In a pointer, `~` is written `~0` and `/` is written `~1`.
- **Variant 6, stricter than draft-07:** Each schema has exactly one of `type`, `enum`, `anyOf` and `$ref`. An unsupported keyword raises `ValueError`, while draft-07 ignores unknown keywords. `title` and `description` are ignored. `$schema`, `$id` and `definitions` are read only at the top of a document. Every required name must be in `properties`. `enum` treats `1` and `1.0` as different choices.
- **Variant 6, left out:** `additionalProperties` as a schema, a list of schemas in `items`, `allOf`, `oneOf`, `not`, `pattern` and `format` are not supported. A `$ref` with any other shape raises `ValueError`. Names after `#/definitions/` are read as written.
- **Variant 6, `nullable`:** This keyword comes from OpenAPI, not from draft-07. It is supported because the report speaks of nullable fields.
- **Variant 6, missing references:** A `$ref` to an unknown target raises `ValueError` before any data is checked, even in a part that the data never reaches. Do not reuse one dict object in two documents.
