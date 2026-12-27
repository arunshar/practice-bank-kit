# u048: Solution

**Clarifying questions:**

- Which scalars exist, and does a quoted `'8080'` stay a string? It does.
- Can a list item hold a key on the same line, as in `- name: build`? The source does not say. I support it.
- Can a `#` start a comment after a value? The base problem allows only full-line comments.
- What should bad input do? I raise an error with the line number.
- What do an empty document, a key with no value and a duplicate key mean? I return null for the first two and raise an error for the third.
- How deep can the nesting go? The limit is 1,000, and that matters for recursion in Python.

**Brute force:** Remove blank and comment lines. Take the indent of the first line, cut the block into chunks that start at that indent, and solve each chunk again as its own block. This copies every line once per level above it. With $L$ lines, $n$ characters and depth $d$, it takes $O(n \cdot d)$ time. The test file uses this method as its reference.

**Optimal approach:** The key insight is that indentation alone says which block a line belongs to. The only blocks that can still grow are the ones on the path from the root to the last line. A stack holds exactly that path, as pairs of indent and container.

I also keep one open slot. It is the place that the last line left empty, such as the value of `tags:`. For each content line I do this:

1. If a slot is open and the line is deeper than the line that made it, create a new container, put it in the slot and push it.
2. Otherwise, pop every block with a larger indent. The top block must now have exactly the indent of this line, or the input is wrong.
3. Check that the block type matches the line. A list takes items and a dictionary takes keys.
4. Add the entry with the value `None`. An inline value replaces it at once. A missing value leaves the slot open for the next line.

The null rule needs no extra code, because an unfilled slot already holds `None`.

A scalar goes through its tests in this order: quoted, special word, integer, float, string. The quote test must be first. The page lists booleans, null, integers, floats and then strings, and it does not mention quotes there. A solution that removes the quotes first would turn `'8080'` into a number.

The output step also uses its own stack of pending pieces. It pushes the parts of a container in reverse order, so they come off in the right order.

**Why it is optimal:** Each line pushes at most one block per item marker or key on it, and each block is popped at most once. The stack work is therefore at most linear in the input. Each character is read a constant number of times. A correct program has to read the input, because changing one character of a value changes the answer, so parsing needs $\Omega(n)$ time in the worst case.

The page states $O(n)$ for the whole task. That is right for parsing, but sorted keys add work. Merge sort does $O(\log k)$ rounds on $k$ keys, and each round compares at most as many characters as the keys hold. Sorting therefore costs $O(n \log k)$ in total. A radix sort on the bytes of the keys would remove the log factor, but it is not worth the code here.

**Complexity:** Let $n$ be the input length and $k$ the largest number of keys in one object.

- Parsing takes $O(n)$ time. The digit limit bounds the cost of each integer conversion.
- Printing takes $O(n \log k)$ time because of the sort.
- Space is $O(n)$ for the lines, the tree and the output. The stack needs $O(d)$ of that.

**Variants:**

- **Compact items:** After `- `, I treat the rest of the line as a new line that starts at its own column. In `- name: build`, the key `name` sits two columns to the right, so it opens a dictionary with that indent. The next key lines up with it and joins the same dictionary. A loop handles `- - 1` in the same way. The loop moves an index and does not slice the line, so many markers on one line still take linear time.
- **Lists at the indent of their key:** One extra test lets an item at the same indent fill the open slot of a dictionary key. The stack then holds two blocks with the same indent, and the next key at that indent pops the list.
- **Inline comments:** I cut the line at the first ` #` outside quotes. Quotes matter only where a token starts, so I check the start of the key and the start of the value. The apostrophe in `don't` is plain text.

**Follow-ups:**

1. **Depth of 1,000 or more:** Python stops at 1,000 nested calls by default, and the caller already uses some of them. A recursive parser with two functions per level can fail at half of the stated depth. My parser and printer use explicit stacks, and a test runs them at depth 40,000. In the base form, one deeper line per level needs about $d^2/2$ characters of indentation, so 100,000 characters reach only about 445 levels. Compact items such as `- - - 1` do reach 1,000. The standard `json.dumps` also has a depth limit, and it differs between Python versions.
2. **Very large files:** The parser already works one line at a time, so it can read from a file object. The tree still needs memory. To avoid the tree, emit events such as "start object" and "key", and let the consumer keep only what it needs. Sorted keys conflict with streaming, because an object cannot be printed before its last key is known. I would ask to drop the sorting or sort on disk.
3. **Error reports:** Give the line number, the column and what was expected. For a bad indent, also list the indents that are open at that point. To report several errors in one run, skip to the next line at the indent of an open block and continue. The code here reports the line number and stops at the first error.
4. **Inline collections:** Add a small character parser that starts when a value begins with `[` or `{`. It keeps a stack of brackets, splits on commas outside quotes, and calls the same scalar function. A plain scalar inside brackets must also stop at a comma or a closing bracket. The block parser does not change.
5. **Anchors and aliases:** Store the finished value in a dictionary under the anchor name, and look it up at the alias. The printer then expands a shared value every time, so a tiny file can produce a huge output. Limit the total expanded size, and reject an alias that points to a block that is still open.
6. **Testing:** Use a table for scalars, one test per error rule, and the limits. Then build random trees, write each one as YAML with random indents and comments, and check that parsing returns the tree. I also compared 3,000 random documents with the YAML library in Ruby, and the results were equal. I left out exponents without a decimal point and lines that hold only a tab, because that library treats them differently.
7. **Library or own code:** A production service should use a maintained library, because full YAML has many rules that this subset leaves out. The main risk is a loader that can create arbitrary objects from tags, so use the safe loading mode. Versions also differ. YAML 1.1 reads `no` as false, and the YAML 1.2 core schema reads it as text.

**Pitfalls:**

- Removing quotes before the type test turns `'true'` into a boolean.
- Splitting at the first colon breaks `http://h:80` and `10:30`. The colon needs a space or the end of the line after it.
- Python's `int` accepts `1_000` and non-ASCII digits, and `float` accepts `nan` and `inf`. I match a pattern first.
- `str.splitlines` also cuts at characters such as U+2028, which can appear inside a value.
- A comment at the left margin must not close the open blocks, so skip it before you look at its indent.
- After popping, check for an exact indent match. Without the check, a badly indented line joins the wrong block silently.
- In Python, `True` equals `1`, so tests on scalars must compare types as well as values.

**How to say it in the interview:**

1. "I will confirm the subset first: quotes, null, compact items, comments and what bad input should do."
2. "Indentation tells me which block a line belongs to, so I keep a stack of the open blocks with their indents."
3. "A key without a value leaves an open slot. A deeper line fills it with a new block, and otherwise it stays null."
4. "I will write the scalar function on its own. It checks quotes first, then words, integers, floats and strings."
5. "I trace example 2: `tags:` leaves a slot, the first dash opens a list, and the second dash finds that list on top of the stack."
6. "Parsing is linear, and the sorted keys add a log factor. I use explicit stacks because a depth of 1,000 is too close to the recursion limit in Python."
