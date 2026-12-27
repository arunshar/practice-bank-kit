# z003: Fill template placeholders from a dictionary

**Clarifying questions:**

1. Can a value contain a marker, and if so, should I replace that one too?
2. Can braces appear as ordinary text, or be nested or unmatched?
3. The statement says every marker has a key. May I leave an unknown marker unchanged anyway?
4. What does "large" mean here: a long template, many keys or many calls?

**Brute force:** Loop over the dictionary and call `template.replace("{" + key + "}", str(value))` for each key. With $m$ keys and a template of length $n$, this scans the string $m$ times. The cost is about $O(m \cdot n)$ when the text does not grow, and it builds a new string each time a key is found. It also has a correctness problem. A value that contains `{other}` gets replaced by a later loop step, so the result depends on the order of the keys.

**Optimal approach:** Read the template once, from left to right. Copy ordinary text to a list of pieces. When you meet a complete `{key}`, look the key up and add its value instead. Join the pieces at the end. The key insight is that the template tells you which keys you need, so you never loop over the dictionary. The regular expression `\{([^{}]+)\}` with `re.sub` does exactly this in one call.

    def substitute(match):
        key = match.group(1)
        return str(replacements[key]) if key in replacements else match.group(0)

    return re.sub(r"\{([^{}]+)\}", substitute, template)

`replace_placeholders_by_hand` in `solution.py` is the same idea as a plain loop. It remembers the latest unclosed `{`. It never searches forward for a `}`, so a long run of `{` characters stays linear.

**Why it is optimal:** Let $r$ be the length of the result. Any correct program must write those $r$ characters. It must also read all $n$ template characters in the worst case. A template with no braces shows this, because the answer is the template itself. So $\Omega(n + r)$ is a lower bound, and the single pass meets it.

**Complexity:** The time is $O(n + r)$, counting a dictionary lookup as average time linear in the length of the key. The extra space is $O(n + r)$ for the pieces and the result. The number of keys $m$ does not appear, because the caller has already built the dictionary.

**Variants:**

- **Same template, many dictionaries:** Split the template once into literal pieces and keys. `re.split` with a capturing group returns them alternately. Each `fill` then walks $k$ markers and copies $r$ output characters, where the walk is a short Python loop. This helps most when the literal text is long and the markers are few.
- **Template in pieces:** Keep only the text after the latest unclosed `{`. Let $L$ be the length of the longest key. Once the held text grows past $L$, it cannot be a known marker, so release it as ordinary output. The held text is then at most $L$ characters plus one chunk. Finding $L$ costs one pass over the keys, which is $O(m)$ per call. A single long value still has to fit in memory.
- **Markers inside values:** Treat each key as a node that points to the keys named in its value. Expand a key only after the keys it needs, and remember each finished result. A key that is met again while it is still waiting means there is a cycle. The code uses an explicit stack, because a chain of thousands of keys would pass Python's recursion limit. The output can double at each level, so the code checks the length before it builds a string. The limit is per expanded string. Many large values could still use much memory in total, and a total budget would cover that.

**Follow-ups:**

1. **Faster for large inputs:** First ask what is large. For a long template, the single pass is already linear, so only constant factors remain. `re.sub` does the scanning in C. For many keys, do not loop over them, and the number of keys then has little effect on the cost. For many calls on one template, split it once. For a template that does not fit in memory, process it in chunks and write output as you go. For many independent templates, run them in parallel processes. One huge template can also be split, but only at places that are not inside a marker. Measure before you add any of this.
2. **A key can be missing:** Choose a rule with the interviewer. You can leave the marker as it is, which this code does. You can raise a `KeyError` that names the key, which is safer for configuration files. You can also accept a default value. A strict mode is a small change to the `substitute` function.
3. **Literal braces:** Add an escape, such as `{{` for one `{` and `}}` for one `}`. Then match escapes before markers with `\{\{|\}\}|\{([^{}]+)\}`, and return one brace for an escape match. This changes the meaning of `{{a}}` from `{1}` to `{a}`, so agree on it first.
4. **`str.format` on a user's template:** It is not safe. A format field can reach attributes and items, such as `{x.__class__}`, so a crafted template can read data you did not mean to expose. It also raises on a stray brace, and it treats `{a:>5}` and `{{` specially. `template.format_map(replacements)` passes both source examples, but it solves a different grammar.

**Pitfalls:**

- Calling `str.replace` once per key replaces markers that came from values, and the result depends on key order.
- Passing a value as the replacement string of `re.sub` breaks on backslashes. Pass a function instead.
- Forgetting `str()` fails on the numeric port in example 1.
- Building the result with repeated `result += piece` can turn quadratic in some Python implementations. Collect pieces and join once.
- Searching for the next `}` from every `{` is quadratic on input such as `{{{{{{`.
- A chunked version that handles each chunk alone misses markers that cross a boundary.

**How to say it in the interview:**

1. "Let me confirm the marker shape, and whether values can contain markers."
2. "Calling replace once per key works on the examples, but it rescans the template and it can replace text that came from a value."
3. "I will read the template once and look up only the keys that appear in it."
4. "The time is linear in the template plus the output, and in the worst case a correct method has to read the one and write the other."
5. "I will test repeated keys, a number value, stray braces, an empty template and a value that looks like a marker."
6. "For large inputs, I would ask whether the template is long, reused or too big for memory, and pick the matching change."
