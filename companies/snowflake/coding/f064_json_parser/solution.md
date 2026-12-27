# f064: JSON parser, solution

The source gave only the title and the keywords "parsing" and "recursion". This solution answers the standard form that question.md describes.

**Clarifying questions:**

- Do I return native values, or a node class that you define?
- Do you want the full grammar? Escapes, `\u` pairs and exponents take the most time, so I would like to confirm them first.
- What should happen on malformed text? I will raise one error type that carries a position.
- How deep can the nesting go? This decides between recursion and an explicit stack.
- Which value wins when an object repeats a key?
- Does the text fit in memory, and is it already decoded into characters?

**Brute force:** First cut the text into tokens. Then search for an innermost container, which is a bracket pair that holds only finished values. Replace it with one finished value, and search again from the start. The text is valid when exactly one value is left.

Each replacement can rescan the whole token list. With $n$ characters there are up to $O(n)$ containers, so the time is $O(n^2)$ and the space is $O(n)$. The tests use this method as an independent reference.

**Optimal approach:** The key insight is that one character decides what comes next. After spaces are skipped, `{` starts an object, `[` starts an array, `"` starts a string, a minus sign or a digit starts a number, and `t`, `f` or `n` starts a word. The parser never has to guess and go back.

This gives one function for each grammar rule, and the method is called recursive descent:

1. `read_value(i)` skips spaces, looks at one character and calls the matching function.
2. Every function returns the value and the index of the first character after it. That index is the only state that moves.
3. `read_array` calls `read_value` for each item, and `read_object` reads a key and a colon before each call. This is where the recursion follows the nesting of the text.
4. After an item, only a comma or the closing mark is legal. After a comma, a new item must start, so a trailing comma fails without a special check.
5. The top level reads one value, skips spaces and requires the end of the text.

**Why it is optimal:** The index moves only forward, so the parser does $O(n)$ work. Any correct parser must also read every character of some inputs. Take the text of $k$ opening brackets followed by $k$ closing brackets. Changing any single character of it to `x` makes it invalid. A parser that skips one character would give the same answer for both texts, and one answer would be wrong. So the worst case needs $\Omega(n)$ reads.

**Complexity:** Let $n$ be the text length and $d$ the nesting depth.

- Time is $O(n)$ expected. The word "expected" covers the hash table inserts for object keys.
- Converting an integer from decimal takes more than linear time in its digit count. The cap of 4300 digits keeps this cost bounded for each number.
- The result takes $O(n)$ space. The parser itself adds $O(d)$ call frames, or $O(d)$ stack entries in the variant.

**Variants:**

1. **Any depth:** `parse_json_any_depth` keeps its own stack of open containers. Each entry holds the container and the key that waits for a value. The loop has two steps. It reads the start of a value, and then it stores each finished value in the container on top. A closing mark pops the container, which becomes the next finished value. Both parsers share the same scanners, so they report the same errors.
2. **Strict keys:** The check happens after the key is decoded, so `"a"` and `"\u0061"` count as the same key. It adds one hash lookup for each key.
3. **Writer:** `to_json` uses a stack of jobs, so deep values are safe. It tests `bool` before `int`, because `True` is an `int` in Python. It also tracks the open containers, so a list that contains itself raises an error and does not loop without end. A shared list that is not a cycle is written twice.

**Follow-ups:**

1. **A file larger than memory:** I would make the scanner return events such as "array starts", "key", "scalar" and "array ends". It reads the file in chunks and keeps only the open containers and the current token. A token can be cut at a chunk boundary, so the scanner must keep the unfinished part. A number needs extra care, because `12` at the end of a chunk may continue as `123`. It is finished only when another character or the end of the file arrives. Memory is then $O(d)$ plus the longest token.
2. **Exact decimals:** A binary float cannot hold `0.1` exactly. I would let the caller pass a function that turns the number text into a value, with `float` as the default and `decimal.Decimal` as the exact choice. Integers are already exact here. In many other languages a 64-bit integer or a double would lose digits, so I would ask about the target type.
3. **Helpful messages:** The line number is one plus the count of newlines before the position. The column is the distance from the last newline. I compute both only when an error occurs, so the normal path pays nothing. I would also show a short piece of text around the position.
4. **Hostile input:** Deep nesting can exhaust the call stack, so there is a depth limit or an explicit stack. A very long integer makes the conversion slow, so there is a digit cap. Repeated keys can make two systems read the same document differently, so strict mode rejects them. I would also cap the total size. Using `eval` would run code from the document, so I never use it.
5. **Testing:** I use a table of small valid and invalid texts with exact error positions. I add every short text over a small alphabet and compare the result with the brute force. Random documents check the round trip through the writer, and damaged copies check rejection. In a real project I would also compare with a trusted library on real files.
6. **One field from many documents:** I would still scan the text, but I would skip the values that are not needed. A skipped container needs only depth counting and correct handling of strings, because a bracket inside a string does not count. This builds no objects. The cost is that errors inside skipped parts may go unseen. If the same fields are read often, I would extract them once and store them as separate columns.

**Pitfalls:**

- `str.isdigit` accepts characters such as `²`, and then `int` fails with a different error. Compare with the ten ASCII digits.
- `int("+123", 16)` and `int(" 123", 16)` both succeed in Python. Check the four hex digits before converting.
- `"" in "abc"` is true in Python. A test such as `c in "-0123456789"` therefore passes at the end of the text unless `c` is checked first.
- `01` must fail. The scanner stops after the `0`, and the caller then finds an unexpected `1`.
- Finding the closing quote with `text.find('"')` breaks on `"a\\"` and on `"a\""`.
- An emoji in `\u` form is two escapes that make one character.
- The base parser uses two Python frames per level. Python's default recursion limit is 1000 frames, so the module caps `max_depth` at 400. A caller that is already hundreds of frames deep should use the any-depth version.
- Extra text after the document, such as `1 2`, is easy to accept by mistake.

**How to say it in the interview:**

1. "I will return native values and raise one error type with a position. Let me confirm escapes, number formats and duplicate keys."
2. "The first character of each value tells me its type, so I need one function per grammar rule and no going back."
3. "Each function takes an index and returns the value with the next index. I will write the value, array and object functions first, and then strings and numbers."
4. "I will run `[1, 2,]`, `01`, an unfinished string and `1 2` by hand, because these catch the usual mistakes."
5. "Time is linear, and extra space is the nesting depth. Deep input can overflow the call stack, so I set a limit."
6. "If you want no limit, I replace the calls with a stack of open containers, and the scanners stay the same."
