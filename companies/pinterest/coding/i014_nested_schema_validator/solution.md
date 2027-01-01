# i014: Nested JSON schema validator from string input, solution

The source gives only a short summary, which says that the expected solution is a depth-first search over the nested structure and that basic string methods are worth reviewing. The contract here follows the choices in `question.md`. Agree on your own choices with the interviewer in the first five minutes.

**Clarifying questions:**

- What does the schema look like? Is it a keyword format with `type` and `properties`, or does it mirror the data?
- Is the input full JSON, or may I leave out escapes, exponents and white space at first?
- Should malformed data return `False` or raise an error? What about a malformed schema?
- Are extra fields allowed? Is a `null` field the same as a missing one?
- Is `1.0` an integer?
- Do you want a yes or no, or a list of errors with paths?
- How deep can the nesting go?

**Brute force:**

One direct method works on substrings. To check a value, look at its first character. For an object or an array, strip the outer brackets and scan the inside while counting open brackets and skipping strings. Cut at each comma at level zero, split each field at its colon, and recurse on the pieces.

Every level scans and copies its whole inside again. A character at depth $d$ is therefore read about $d$ times. The cost is $O(D \cdot d)$ for data of $D$ characters and depth $d$, which becomes $O(D^2)$ for text like `[[[[...]]]]`. The method also makes it easy to miss errors such as a trailing comma.

**Optimal approach:**

The key insight is that one position that only moves forward is enough. JSON tells you what a value is from its first character, so the parser never has to look ahead for a matching bracket. We split the work into three parts.

1. **Parse:** `parse_json` keeps a position, a list of open containers and one small state that says what may come next. The states are a value, a first element or `]`, a field name, a first field name or `}`, a comma or a closing bracket, and the end. A new container is attached to its parent at once and pushed on the list. A closing bracket pops it. The separate "first" states make `[]` legal and `[1,]` illegal.
2. **Compile the schema:** The schema text goes through the same parser. One pass then turns it into small nodes and rejects typos, unknown types and undeclared required names.
3. **Walk both together:** A depth-first walk keeps a stack of pairs (value, schema node). It pops a pair, checks the type, and pushes the children with their own nodes.

The object check has one useful detail. It loops over the fields that the data holds and counts the required ones that it sees. If the count is lower than the number of required names, a field is missing. The walk never touches an optional field that the data leaves out.

In a 45-minute round, a recursive version is shorter and is a good first version. It has one function for each value form, and each one returns the value and the next position:

```python
def read_array(text, i):          # text[i] == "["
    out, i = [], skip_space(text, i + 1)
    if text[i:i + 1] == "]":
        return out, i + 1
    while True:
        value, i = read_value(text, i)
        out.append(value)
        i = skip_space(text, i)
        if text[i:i + 1] == "]":
            return out, i + 1
        if text[i:i + 1] != ",":
            raise ValueError(f"expected , or ] at {i}")
        i = skip_space(text, i + 1)
```

The helpers `skip_space` and `read_value` are left out, and `test_solution.py` does not cover this sketch. The tested code in `solution.py` uses explicit stacks, because Python's default recursion limit is 1,000.

**Why it is optimal:**

A checker must read every character before it can say `True`. Suppose it accepts a pair of texts and skips one character of the data. Replace that character with the raw control character U+0001, which JSON allows nowhere in a text. The checker sees the same input and still says `True`, but the new text is malformed. The same argument holds for the schema text, where the right answer would become `ValueError`. So an accepting run needs $\Omega(D + S)$ reads for a data text of $D$ characters and a schema text of $S$ characters. Our method takes $O(D + S)$ expected time, which matches.

**Complexity:**

Let $D$ and $S$ be the lengths of the data and schema texts, and let $E$ be the number of reported violations. Dictionary operations count as $O(1)$ on average, apart from hashing a name once per read. The 1,000-character limit bounds the cost of converting one number.

- **`parse_json`:** $O(D)$ time and $O(D)$ space.
- **`validate`:** $O(D + S)$ time and space. Each data value is paired with at most one schema node.
- **`find_violations`:** The walk also visits declared fields that the data leaves out, because it reports in schema order. An array of $n$ empty objects against a schema with $k$ optional fields costs $O(n \cdot k)$. The general bound is $O(D \cdot S)$. Writing paths adds the total length of the output.
- **`check_dataset`:** The schema is compiled once, and the lines are then checked one by one. Each line gets one `find_violations` walk, so the bound is $O(D \cdot S)$ for a dataset of $D$ characters, plus the total length of the $E$ reported paths. This version keeps the full text in memory.

**Variants:**

1. **Report every violation:** The walk stays the same, but it goes on after a failure. Each stack entry carries its path as a small pair (parent path, step), and the path becomes text only when it is reported. A stack returns the last item first, so the children are pushed in reverse. The generator stops as soon as `limit` is reached.
2. **Dataset:** The code compiles the schema once, splits at line feeds and handles each line alone. A malformed line gives one violation, and the next line starts fresh. This works because a raw line feed cannot stand inside a JSON string.
3. **Shape notation:** The code translates the shape into the keyword schema and reuses the rest. A new notation then needs a small translator, and the checker does not change.

**Follow-ups:**

1. **Deep input:** The parser, the compiler and the walk all use their own stacks, so memory is the only limit. A test covers 50,000 levels. A public service should still set a depth limit, because very deep input is a cheap attack.
2. **Rejecting early:** Yes. I would run the check inside the parser. When the parser opens a container, it pushes the schema node beside it, and when it finishes a field name it looks up that field's node. A wrong type then fails at its first character, with one exception. A number such as `1.5` or `1e2` where an integer is required fails only at the dot or the exponent. The catch is that a type error now wins over a syntax error later in the text. This is fine for a yes or no, because both answers are `False`.
3. **A 100 GB dataset:** One record per line makes this easy. Read the file line by line, compile the schema once and keep only the current record. To use many machines, split the file into byte ranges, and let each worker except the first start after the first line feed in its range. Each worker also finishes the line that crosses the end of its range, or that starts exactly there, so no line is lost or checked twice. Workers would report byte offsets, because they do not know line numbers. I would cap the errors kept per kind and report counts.
4. **More rules:** A minimum or a list of allowed values is one more test on a scalar node, after its type test. For allowed values, compare the type and the value, because Python says `1 == True == 1.0`. A choice between schemas needs a yes or no for each branch, so I would call the boolean check on that value for each branch. Nested choices can repeat work, so I would store the answer for each pair of value and node.
5. **Self-reference:** Add a table of named schemas and a `ref` form. The compiler creates one node per name first and links them afterwards. The walk still ends, because each step into a field or an element moves to a smaller part of the data. A `ref` that leads back to itself with no field or element in between must be rejected at compile time.
6. **Better syntax errors:** The parser already knows the position and what it expected. I would return both, together with the line, the column and a short piece of the text.
7. **Testing:** I would list every grammar rule with a good and a bad text. Then I would damage valid texts at random and compare the parser with a trusted library. This is allowed in tests even when the round forbids the library in the solution. The test file does this with 20,000 texts.
8. **Library or own code:** In production I would use a standard JSON parser and an established JSON Schema library. Hand-written code makes sense for a round like this one, for a special format, or when the check must run inside a streaming parser.

**Pitfalls:**

- Splitting the text at commas or counting brackets breaks when a string holds `,` or `}`.
- A quote after a backslash does not end a string, but a quote after two backslashes does.
- `str.isdigit` and `str.isspace` accept non-ASCII characters that JSON forbids.
- `isinstance(True, int)` is `True` in Python, so a boolean passes a careless integer check.
- `data.get(name) is None` mixes up a missing field and a null field.
- Extra text after the value, such as `1 2`, is accepted when the parser stops at the first full value.
- `[1,]` is accepted when one state covers both the first element and the later ones.
- A plain dict assignment hides a repeated name, and the first value is then never checked.
- `splitlines` cuts at characters such as U+2028, which may stand inside a JSON string.

**How to say it in the interview:**

1. "I will first agree on the schema format, on what malformed input returns, and on extra fields, null and integers."
2. "I split this into a parser and a checker. Both strings are JSON, so one parser serves both."
3. "The parser holds one index that only moves forward. The first character of a value tells me which reader to call, and strings are read as a unit, so brackets inside them do no harm."
4. "The checker is a depth-first search over pairs of value and schema. It checks the type, then required fields, extra fields and children."
5. "I will trace the board example, and then test an empty array, a trailing comma, an escaped quote and a missing nested field."
6. "The total time is linear in both texts, and an accepting run has to read every character. With time left, I will add error paths or replace recursion with a stack for deep input."
