# x012: Query nested maps by path with wildcards

**Kind:** coding | **Topic:** backtracking and recursion | **Roles:** Software Engineer, Data Platform | **Level:** not stated | **Round:** onsite coding round | **Reported:** Mar 2026, about an interview in Oct to Dec 2025 | **Mentions:** 1 full report (a trend guide counts 3 for a row that this question shares with x013 and x014) | **Difficulty:** the candidate called the base question straightforward

**Source:** a reported Netflix interview (Mar 2026). The rules and the limits were available. The worked example, the hints and the test cases were not.

## Problem

A JSON object has already been turned into nested maps, so there is no text to parse. Each map has string keys. Each value is a scalar (string, number, boolean or null) or another map. In Python the maps are `dict` objects and null is `None`.

Write `query(data, path)`, a small path lookup in the style of the `jq` tool.

- The path is a list of keys joined by dots. It may start with one extra dot, so `.contacts.cell` and `contacts.cell` mean the same thing.
- Return the value that the path reaches. Return `None` when nothing is there.
- The segment `*` is a wildcard. It matches every key at its level. For `.*.cell`, try every top-level key and look for `cell` under each one.
- When `*` is the last segment, as in `contacts.*`, return all the key and value pairs under that object as a map.
- When a wildcard can lead to several matches, return them in a list. Return `None` when there is no match at all.

## Examples

The source supplies the paths `.contacts.cell`, `.*.cell`, `contacts.*` and `.*.*`. It gave no data and no results that I could see. The object, the other paths and every result below are mine, under the rules in Assumptions.

```text
data = {
  "name": "Ana",
  "contacts": {"cell": "555-0100", "home": "555-0101"},
  "backup":   {"cell": "555-0199", "email": None},
  "office":   {}
}
```

| Path | Result | Reason |
|---|---|---|
| `.contacts.cell` | `"555-0100"` | Both keys exist. |
| `contacts.cell` | `"555-0100"` | The first dot is optional. |
| `name` | `"Ana"` | This is a top-level key. |
| `contacts` | `{"cell": "555-0100", "home": "555-0101"}` | A path may stop at a map. |
| `.contacts.fax` | `None` | The key is missing. |
| `name.first` | `None` | A string has no keys inside it. |
| `.*.cell` | `["555-0100", "555-0199"]` | Two top-level maps hold `cell`. |
| `.*.home` | `["555-0101"]` | A single match still comes in a list. |
| `.*.fax` | `None` | No map holds `fax`. |
| `.*.email` | `[None]` | The stored null is a match. |
| `contacts.*` | `{"cell": "555-0100", "home": "555-0101"}` | The last `*` returns the pairs as a map. |
| `office.*` | `None` | The map is empty, so there are no pairs. |
| `.*.*` | `[{"cell": "555-0100", "home": "555-0101"}, {"cell": "555-0199", "email": None}]` | There is one map for each non-empty object at the first level. |
| `.` | `data` itself | There are no segments. |
| `contacts..cell` | `ValueError` | One segment is empty. |

## Constraints

- The data holds at most $10^5$ nodes in total.
- The path length is at most 100.

## Variants

1. **Several wildcards (reported):** The path `.*.*` broke the reporting candidate's code, and the candidate blamed the failed round on it. The base function must handle any number of wildcards in any position.
2. **Flat list of values (mine):** Write `query_values(data, path)`. It returns a list with every matched value, and it treats a last `*` like any other segment. It returns an empty list when nothing matches. An interviewer may prefer this shape for `.*.*`.
3. **Matches with their keys (mine):** Write `query_pairs(data, path)`. It returns a list of `(keys, value)` tuples, where `keys` is the tuple of real keys from the top down to the value. It returns an empty list when nothing matches.
4. **Parse the text first (named in the trend guide, details mine):** Write `parse_json(text)`. It turns the text of one JSON object into nested maps, without a JSON library. Values are strings, numbers, `true`, `false`, `null` and nested objects. Arrays are outside this data model, so they raise `ValueError`, and so does any malformed text.
5. **Index the words or fields (named in the trend guide):** The same guide row also covers an inverted index. See x013 (phrase_search) and x014 (config_metadata_query).

## Follow-ups

The source lists no follow-ups. These are the ones that I would expect.

1. How can the caller tell a missing path from a stored null?
2. How would you support arrays, such as `items[0].price` or `items[*].price`?
3. How would you support a wildcard that matches at any depth, such as `**.cell`?
4. How would you address a key that contains a dot, or a key that is a literal star?
5. Many queries run against the same document. What do you change?
6. The result is too large to hold in memory. What do you change?
7. Which tests would you write first?

## Assumptions

1. **Return shape:** The path alone decides the shape. A `*` before the last segment gives a list, even for one match. A last `*` turns each reached object into a map of its pairs. So `contacts.*` gives one map, and `.*.*` gives a list of maps. The source does not state the shape for `.*.*`, so agree on it before coding.
2. **No match:** `query` returns `None` and never an empty list or an empty map from a wildcard. An empty map has no pairs, so a last `*` finds nothing there. A path without a wildcard may still return a stored empty map.
3. **Stored null:** Without a wildcard, a stored null and a missing key both give `None`. Under a wildcard, a stored null counts as a match and appears in the result.
4. **Scalars on the way:** A scalar has no keys, so a branch that needs to go below one is dropped. Other branches go on.
5. **Order:** Matches follow the order in which the maps hold their keys, from the top level down.
6. **Leading dot:** One leading dot is allowed. The paths `""` and `"."` have no segments and return the whole object, as `jq` does for `.`.
7. **Malformed paths:** An empty segment raises `ValueError`, so `a..b`, `a.` and `..a` are errors. A path that is not a string and data that is not a map also raise `ValueError`.
8. **Star rules:** Only a segment that is exactly `*` is a wildcard. The segment `a*` is an ordinary key. A stored key named `*` can be matched by the wildcard but cannot be picked alone.
9. **Keys:** Keys match by exact text, including case and spaces. A key that is empty or that contains a dot can be reached only through `*`.
10. **Arrays:** The source allows only scalars and maps. A list in the data counts as a scalar.
11. **No side effects:** The data never changes, even when a map creates entries on access. A last `*` returns new outer maps, while deeper values are shared with the data.
12. **Tree shape:** No map contains itself, and no map is stored in two places, as in parsed JSON.
13. **JSON text:** `parse_json` follows the JSON grammar for the supported values. It keeps the last value of a repeated key, and it returns `int` for a number without a fraction or an exponent. The top level must be an object.
