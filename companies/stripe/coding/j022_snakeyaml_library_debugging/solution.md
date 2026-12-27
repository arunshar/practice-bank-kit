# j022: solution

Only a summary of this question was available. The loader, its four planted bugs and all examples were written for this bank. Statements about the real SnakeYAML code are from memory, and no copy was available to check them. The Java snippets were not compiled or run, because this machine has no Java runtime.

**Clarifying questions:**

- May I run the whole suite first, and are the tests themselves correct?
- Are the bugs independent, and how many should I expect?
- Which YAML version does the library follow? The boolean words differ between 1.1 and 1.2.
- Do you want the smallest fix, or a fix that also prevents the same class of bug?
- May I look at the YAML specification during the round?

**Brute force:** One way is to read the whole library and guess. For $L$ lines of code this costs $O(L)$ reading, even when each bug sits on one short path. Another way is to add print statements and rerun. Each run then answers only the questions that you chose before it.

**Optimal approach:** Use the layers to cut the search. Text passes through four layers, and each one has one job.

| Layer | Its question | Model | SnakeYAML class |
|---|---|---|---|
| Scanner | Where does this scalar end? | `read_plain` | `ScannerImpl` |
| Resolver | Which type is it? | `resolve_tag` | `Resolver` |
| Constructor | Which value is it? | `construct_scalar` | `SafeConstructor` |
| Parser and composer | Which collection holds it? | `read_flow`, `load` | `ParserImpl`, `Composer` |

The key insight is that the wrong output tells you which layer to check first. Stop at the borders between layers and look at the value that crosses each one. The first border with a wrong value names the faulty layer.

1. Run the suite once and group the failures by symptom.
2. Take the smallest failing input, such as `[on]`.
3. Break after the scanner, then after the resolver, then after the constructor.
4. State the root cause in one sentence, and fix it in the layer that owns it.
5. Rerun the small test and then the full suite.

| Bug | Symptom | Root cause |
|---|---|---|
| 1 | `unexpected ','` for `columns: id,amount` | The scanner ends a plain scalar at a comma in block style too |
| 2 | `on` stays the text `"on"` | The resolver's first-character table has no entry for `o` |
| 3 | `yes` becomes `False` | The constructor compares the word with `true` only |
| 4 | `[usd, eur, ]` has a third item, `None` | The list reader treats a missing entry as null |

**Bug 1 (scanner):** The composer raises the error, but it only reports the comma that the scanner left behind. A comma separates entries only inside brackets. In block style it is ordinary text, so a CSV header line is one string.

```python
if in_flow and char in _FLOW_INDICATORS:
    break
```

```java
// not run
if (flowLevel != 0 && ",[]{}".indexOf(c) != -1) break;
```

**Bug 2 (resolver):** The pattern for booleans does contain `on` and `off`. The resolver looks up the first character before it tries any pattern, so most words skip all of them. The boolean rule was registered for `yYnNtTfF`, and the pattern was never tried for `on`. Reading the pattern alone shows nothing wrong, but one step in the debugger shows an empty rule list.

```python
"yYnNtTfFoO"
```

```java
// not run
addImplicitResolver(Tag.BOOL, BOOL, "yYnNtTfFoO");
```

**Bug 3 (constructor):** The resolver accepts six words, but the constructor knew one. Every other word fell through to false. Java has the same trap, because `Boolean.parseBoolean("yes")` returns false and raises nothing.

```python
_BOOL_VALUES = {"yes": True, "true": True, "on": True,
                "no": False, "false": False, "off": False}
return _BOOL_VALUES[text.lower()]
```

```java
// not run
Boolean value = BOOL_VALUES.get(text.toLowerCase(Locale.ROOT));
if (value == null) throw new IllegalStateException("not a boolean: " + text);
```

A table lookup also fails loudly for a word that it does not know.

**Bug 4 (flow list):** The loop checked for the closing bracket after an entry but not after a comma. It then found `]` where an entry should be and stored null. The fix tests for the bracket at the top of the loop. It also stops accepting `[a,,b]`, which the old code read as three items.

```python
while text[pos:pos + 1] != "]":
    value, pos = _read_flow_node(text, pos, depth, version)
    items.append(value)
    pos = _after_entry(text, pos, "]")
```

Bugs 2 and 3 overlap for the word `on`. After the fix to the resolver alone, `on` changes from the text `"on"` to `False`. The test is still red, but the new symptom is progress and points to the next layer.

**Why it is optimal:** Suppose a run passes $k$ borders, and a value stays wrong after the first wrong border. A binary search over the borders then needs about $\log_2 k$ checks. With four layers, two or three stops are enough. For the loader itself, take a document that is one long plain scalar of $n$ characters. The output holds every character, so a loader that skips one cannot be right for both possible values of it. Reading therefore needs $\Omega(n)$ time, and this loader meets that bound.

**Complexity:** Let $n$ be the length of the text.

- `read_plain` takes $O(m)$ time for a scalar of $m$ characters.
- `load` takes $O(n)$ time on average with hashed keys. Each character is scanned a small constant number of times, because a value without a colon is read once as a possible key and once as a value.
- The result takes $O(n)$ space. The open blocks and the recursion for flow style add at most `MAX_DEPTH` entries.
- `dump_flow` takes time linear in the size of its output, for integers of bounded length.

**Variants:**

1. **YAML 1.2:** Each version has its own rule table, and the scanner and the composer do not change. The integer rule comes before the float rule in the table, because the 1.2 float pattern also matches plain integers.
2. **Writer:** Text may stay unquoted only when the reader would return the same text. The writer therefore asks the reader's own functions. `read_plain` must return the whole text, and `resolve_tag` must say `"str"` under both versions. Control characters are written as `\xNN`. A second hand-made list of special words would drift away from the resolver, and that is the cause of bug 3 again.

**Follow-ups:**

1. **Method:** I reproduce each bug with the smallest text that shows it. I state what each layer should hand to the next one, and I set a breakpoint at that border. A debugger shows the call stack and all local values, so I do not choose what to print before the run. In a large suite I use a conditional breakpoint, for example on `text == "on"`.
2. **Most dangerous bug:** Bug 3 is the worst one. Bug 1 raises an error, so somebody notices it at once. Bug 3 returns a valid boolean with the opposite meaning, so `live: yes` turns a feature off and no log shows it. Bug 2 is also quiet, because the text `"off"` counts as true in a Python condition. In Java a typed getter would more likely fail with a cast error.
3. **Shared rules:** I would keep one table that maps each accepted word to its value, and build the pattern and the first characters from that table. I would also add a test that runs every word through both layers. A test that compares the indexed resolver with a plain loop over all patterns catches bug 2 for any future type.
4. **Norway:** Under version 1.1 the file really says false, so the loader is right and the result is still not what the customer meant. For a new product I would load with version 1.2 rules. For an existing one I would not switch silently, because files with `on` and `yes` would change their meaning. I would check the loaded value against a schema, reject a boolean where a country code belongs, and tell the customer to quote it.
5. **Untrusted files:** A loader that can build any class from a tag is unsafe, because a file can then choose which code runs. I would use a safe constructor that allows only basic types. I would also limit the input size, the nesting depth and the number of aliases, since a few nested aliases can expand into a huge structure. This model has no tags or aliases, and it limits the depth.
6. **Large files:** The composer builds the whole tree in memory. SnakeYAML also offers an event stream, so I would handle one top-level item at a time and drop it afterwards. If each record is its own document, separated by `---`, I can load the documents one by one. The memory then depends on the largest record.

**Pitfalls:**

- Fixing the line that raises. Skipping the extra text after a value would hide bug 1 and cut the value short.
- Removing the comma rule for both styles. Then `[a, b]` becomes one string, so the fix must check the context.
- Replacing the constructor's test with `text in ("true", "yes")`. This misses `on`, and it misses `Yes` and `YES`.
- Fixing bug 4 by dropping a final `None` from the list. The text `[a, ~]` holds a real null at the end.
- Resolving quoted text. The value `'yes'` must stay a string, and example 5 protects this.
- Comparing results with `==` only. In Python `True == 1`, so the tests compare types too.
- Changing a test to match the buggy output.
- Fixing several bugs in one edit. One bug per edit keeps the cause of each green test clear.

**How to say it in the interview:**

1. "I run the whole suite first and group the failures by symptom, so I know how many causes to expect."
2. "This library has layers. The scanner finds the text, the resolver picks the type, the constructor builds the value, and the parser builds the collections."
3. "I take the smallest input, `[on]`, and stop at each border. The scanner gives the right text, but the resolver says string, so the fault is in the resolver."
4. "The root cause is one sentence. The pattern knows `on`, but the first-character table never lets the pattern run."
5. "I fix that line, rerun the small test and then the full suite. The value is now false, so the constructor has a second and separate bug."
6. "With more time I would build both layers from one table of words and add a round-trip test."

**Checks:** The random tests build text and its expected value together, and they also read back what the writer produces. During the writing of this entry, the loader was also compared once with PyYAML 6.0.3 on 400,000 short random texts. When both accepted a text, the values agreed except for one base 60 number, which this subset leaves as a string. Keys were compared as text. In 8 cases this loader accepted an entry such as `[:on]` that PyYAML rejects.
