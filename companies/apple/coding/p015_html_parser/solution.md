# p015 solution: HTML parser with a deliberately vague prompt

**What is known:** The report gives a title and short advice only. It advises asking for examples early, treating the HTML as a tree, and visiting the tree with depth-first search (DFS). The rules in question.md are practice choices, so the real round may ask for something else.

**Clarifying questions:**

- Can you show me one input and the exact output you expect? This question matters most, because it settles many others.
- What should the function return: a tree, the text, a count, or only whether the input is valid?
- Is the input always well formed? If not, should I raise an error or repair it?
- Which features are in scope: attributes, comments, void tags such as `<br>`, script content, and references such as `&lt;`?
- Does whitespace matter, and does the case of a tag name matter?
- How large and how deep can the input be? The depth decides whether recursion is safe.

**Brute force:** For each start tag, scan forward to find its own end tag, and count nested tags with the same name on the way. Then cut out the inside and parse it as a new string. Each character can be scanned again at every level above it. With $n$ characters and nesting depth $d$, that costs $O(n \cdot d)$ time, which is $O(n^2)$ when the nesting is deep.

**Optimal approach:** Read the input once from left to right, and keep a stack of the elements that are open right now.

1. A piece of text goes into the innermost open element.
2. A start tag creates an element and attaches it to the innermost open element. The new element is then pushed on the stack, unless it is void or self-closed.
3. An end tag must match the element on top of the stack. That element is popped.
4. The stack must be empty when the input ends.

The key insight is that the last element opened must be the first one closed, and a stack gives exactly that order. The stack is also the path from the top of the tree to the current place. An element is attached to its parent when it opens, so nothing needs to be moved later.

Here is a trace of `<p>a<b>c</b></p>`:

| Read | Action | Stack after |
|---|---|---|
| `<p>` | attach to the top level, push | `p` |
| `a` | add text to `p` | `p` |
| `<b>` | attach to `p`, push | `p`, `b` |
| `c` | add text to `b` | `p`, `b` |
| `</b>` | matches the top, pop | `p` |
| `</p>` | matches the top, pop | empty |

Two details keep the code simple. Text pieces wait in a list until the next tag that changes the tree, so text on both sides of a comment becomes one string without repeated copying. Script and style content is found by a direct search for the end tag, because a `<` inside it is plain text.

**Why it is optimal:** Take an input of $n$ letters with no tags. The answer is one string with those $n$ letters. If a method skips one position, changing that letter changes the correct answer, but the method returns the same result. So every correct method needs $\Omega(n)$ time in the worst case, and the single scan matches that bound.

**Complexity:** Time is $O(n)$ on average. The position only moves forward, and each element is pushed and popped at most once. The word average is there because the attribute dictionary uses hashing. Space is $O(n)$ for the output, and the stack adds at most the nesting depth $d$.

**Variants:**

1. **Deepest nesting:** `max_depth` runs DFS with its own stack of (node, depth) pairs. It takes $O(m)$ time for $m$ nodes.
2. **Visible text:** `text_pieces` uses the same walk and skips text whose parent is `script` or `style`. The time is $O(m + t)$, where $t$ is the number of text characters.
3. **Find by tag:** `find_elements` filters the same walk. Children are pushed in reverse, so the first child is popped first and the result is in document order.
4. **Repair bad nesting:** An end tag pops until its match has been popped. Searching the whole stack for a match can cost $O(n^2)$, for example with many `<a>` tags followed by many `</b>` tags. A dictionary with the number of open elements per tag answers that question in constant time on average. Each pop removes one element for good, so the total stays $O(n)$.
5. **Write HTML back:** `to_html` pushes the end tag on its stack first and the children after it, so the end tag is written last. It escapes `&` before the other characters. Script text is written without escaping. The result does not copy the original text exactly, because comments, letter case and quote style are lost. The nodes are the same after a second parse.

**Follow-ups:**

1. **First questions:** Ask for one example with its output, and then propose two small ones yourself, such as `<p>a<b>c</b></p>` and a broken one. Write the agreed rules as comments at the top of the file. Offer a small first version, for example tags and text with no attributes, and add features after it runs.
2. **Chunks and memory:** Split the work into a tokenizer and a tree builder. The tokenizer keeps an unfinished tag, comment or reference until the next chunk arrives. It emits start, text and end events, and the caller handles each event at once. Checking the nesting then needs memory for the open tags and the unfinished token only. The full tree still needs memory for the whole document, so this helps only when the task can work on events.
3. **Real browsers:** The HTML standard defines a result for every input and does not reject any. It adds missing `html`, `head` and `body` elements, and it closes a `p` when another block starts. It ignores the slash in `<div/>`, so the `div` stays open. It has special repair rules for tables and for formatting tags such as `<b>`. It also decodes many more character references. In production I would use a tested library that follows the standard.
4. **Untrusted input:** Limit the input size and the nesting depth. Avoid recursion, because deep input can exceed Python's default limit of 1000. This parser does not make HTML safe. A cleaner should keep only an allowed list of tags and attributes, check the scheme of each link, and write new HTML from the tree. It should use a parser that follows the standard, because a different reading in the browser can bring an attack back.
5. **One regular expression:** A regular expression in the formal sense cannot match nesting of unlimited depth, because it has a fixed number of states. Two different depths beyond that number must share a state, and then the same ending is accepted for both. Regular expressions still work well for one tag or one attribute, and the solution uses them that way.
6. **Queries with an ancestor:** Run the same DFS and carry one flag that says whether a `div` is above the current node. For a longer chain of tags, carry the number of steps matched so far. Matching each step as early as possible is safe for this kind of query, because it leaves the most elements below for the later steps. If queries are frequent, build a dictionary from tag to elements once.

**Pitfalls:**

- Starting to code before the output is agreed wastes the round, because the open prompt is part of the test.
- Forgetting the check for an empty stack at the end accepts `<p>x`.
- Reading `</p>` with an empty stack must raise a clear error and not an `IndexError`.
- Pushing `<br>` makes every later node its child.
- Searching for the next `>` to end a tag breaks on `title="x > y"`.
- Reading `<a href=/x/>` as self-closing is wrong, because the slash belongs to the value.
- Decoding `&amp;` first and `&lt;` second turns `&amp;lt;` into `<`. One pass avoids this.
- Lowercasing the whole input to find `</script>` can shift positions, because `İ` becomes two characters. Python's `re.IGNORECASE` also lets `ſ` match `s` unless `re.ASCII` is set.
- `str.isspace` accepts characters that HTML does not treat as whitespace, such as the no-break space.
- The parser and the walks here use no recursion. The generated `==` and `repr` of the `Element` dataclass do recurse, so do not call them on very deep trees.

**Source examples:** The source shows none, so there was nothing to check against the code.

**How to say it in the interview:**

1. "The prompt is open, so I would like one sample input and the output you expect. I will write the rules down as we agree on them."
2. "I will start with tags and text, treat wrong nesting as an error, and add attributes and void tags after that. Is this scope right?"
3. "HTML is nested, so I will build a tree. A stack holds the open elements, because the last one opened must close first."
4. "Each start tag attaches to the top of the stack and is pushed. Each end tag must match the top. The stack must be empty at the end."
5. "Now I will trace `<p>a<b>c</b></p>` by hand, and then run a crossed pair, an unclosed tag and an empty string."
6. "The scan is linear in the input. With the tree in place, your actual question becomes a depth-first walk. I would use a library that follows the standard for real pages."
