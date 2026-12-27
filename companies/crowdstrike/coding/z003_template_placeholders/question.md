# z003: Fill template placeholders from a dictionary

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles Software Engineer (full time, Canada), level untagged, round untagged, reported Nov 2025, mentions 1.

**Source:** a reported CrowdStrike interview (Nov 2025).

## Problem

You receive a template string and a dictionary of replacements. The template contains markers. A marker is a key written inside one pair of braces, such as `{db_host}`.

Write `replace_placeholders(template: str, replacements: dict) -> str`. It returns the template with every marker swapped for the value stored under its key.

- A value can be a number, such as `5001`. It appears as ordinary text in the result.
- Every marker in the template has a key in the dictionary.
- You do not need exception handling.

The interviewer also asks how you would make the work faster for large inputs.

## Examples

Example 1 comes from the source.

    template:     "application is now connecting to {db_host}:{db_port}"
    replacements: {"db_host": "example.com", "db_port": 5001}
    output:       "application is now connecting to example.com:5001"

Example 2 has its input from the source. The source did not show the output, so this output is derived from the stated rules.

    template:     "Hello {name}, welcome to {location}"
    replacements: {"name": "Alice", "location": "Wonderland"}
    output:       "Hello Alice, welcome to Wonderland"

Examples 3 to 5 are the bank's own. They show the choices listed under Assumptions.

    template:     "{a} and {a}"
    replacements: {"a": 0}
    output:       "0 and 0"

    template:     "{a}"
    replacements: {"a": "{b}", "b": "x"}
    output:       "{b}"

    template:     "set {} and {{a}} and {zz} and {a"
    replacements: {"a": "1"}
    output:       "set {} and {1} and {zz} and {a"

## Constraints

- The source gave no size limits.
- For practice, assume the template can hold up to a few million characters.
- For practice, assume the dictionary can hold up to 100,000 keys.
- The keys are strings.

## Variants

The source showed no variants. The bank added these four for practice.

1. **Same template, many dictionaries:** Write `prepare_template(template)`. It returns an object whose `fill(replacements)` method gives the same result as `replace_placeholders(template, replacements)`. The caller fills one template many times.
2. **Template in pieces:** Write `replace_in_chunks(chunks, replacements)`. The template arrives as a sequence of strings, and a marker can be cut across two or more of them. Yield output strings that join to the same result as the base problem. The whole template may not fit in memory.
3. **Markers inside values:** Write `expand_nested(template, replacements, max_length=1_000_000)`. A value can contain markers, and those are replaced too, to any depth. Raise `ValueError` when a value depends on itself, directly or through other values. Also raise `ValueError` when any expanded text would be longer than `max_length`.
4. **No regular expressions:** Write `replace_placeholders_by_hand(template, replacements)`. It gives the same result as the base problem and does not use the `re` module.

## Follow-ups

1. How would you make the solution faster for large inputs? (This one comes from the source.)
2. What would you change if a marker could have no key in the dictionary? (Added by the bank.)
3. How would you let a template print a literal brace pair around a key? (Added by the bank.)
4. Is it safe to use Python's `str.format` when a user writes the template? (Added by the bank.)

## Assumptions

The source left these points open. Each line states the choice used here.

- **Marker shape:** A marker is `{`, then one or more characters that are not braces, then `}`. Spaces are part of the key, and keys are case-sensitive.
- **Empty braces:** `{}` stays as literal text, even if the dictionary has an empty string as a key.
- **Stray and unmatched braces:** They stay as literal text.
- **Nested braces:** Only an innermost pair can be a marker, so `{{a}}` with `a = 1` gives `{1}`. There is no escape syntax.
- **Unknown key:** The source rules this case out. The code leaves such a marker unchanged and raises nothing.
- **Unused keys:** They are ignored.
- **Values:** The result holds `str(value)`, so `None` appears as `None`.
- **One pass:** In the base problem, text that came from a value is not searched for markers again.
- **Large inputs:** The phrase can mean a long template, many keys or many calls. The solution answers all three.
- **Marker across strings (variant 3):** A marker must be written entirely inside the template or inside one value. Text joined from two sources does not form a new marker.
- **Similar problem number:** The source lists a similar problem as "927. Replace Words". That number looks wrong, so do not rely on it.
