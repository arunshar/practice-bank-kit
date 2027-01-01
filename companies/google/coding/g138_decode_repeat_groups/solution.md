# g138: Decode a string that holds nested repeat groups

**Clarifying questions:**

- Does the count come before the group or after it? Google has asked both forms.
- Can a count have more than one digit? Can it be 0 or 1?
- Is the input always well formed, or should I report errors?
- Can digits or brackets appear as plain text? If so, is there an escape rule?
- How deep can groups be nested, and does the output fit in memory?

Below, $N$ is the length of the input, $M$ is the length of the output, and $D$ is the largest nesting depth.

**Brute force:** Find a group that contains no other group. Replace it with its repeated text, and start again until no group is left. Each round scans and copies the whole string. When every count is at least 1, no round works on more than $N + M$ characters. With $G$ groups, the cost is $O(G(N + M))$. The tests use this version as the reference.

**Optimal approach:** When a group closes, its decoded text is exactly the last part of the output so far. So I keep one output list and a stack. The stack holds, for each open group, the place where its output begins, and its count.

- A digit extends the current count.
- An opening bracket pushes the current output size and the count, and then resets the count.
- A closing bracket pops them. One copy is already in the output, so the code adds the missing copies.
- A letter goes to the output.

This is form 1. It trusts its input, and it needs a count before every group:

```python
def decode(text):
    out, groups, count = [], [], 0
    for char in text:
        if char in "0123456789":
            count = count * 10 + int(char)
        elif char == "[":
            groups.append((len(out), count))
            count = 0
        elif char == "]":
            start, times = groups.pop()
            if times != 1:
                out[start:] = out[start:] * times
        else:
            out.append(char)
    return "".join(out)
```

Here is the trace for `3[a2[c]]`.

| Character | Output | Stack of (start, count) |
|---|---|---|
| `3`, `[` | empty | (0, 3) |
| `a` | `a` | (0, 3) |
| `2`, `[` | `a` | (0, 3), (1, 2) |
| `c` | `ac` | (0, 3), (1, 2) |
| `]` | `acc` | (0, 3) |
| `]` | `accaccacc` | empty |

For form 2, the source suggests recursion with an index. The count is read after the group, so nothing has to be stored before it:

```python
def decode_suffix(text):
    def block(i):
        """Decode from i to the next unmatched ')' or to the end."""
        out = []
        while i < len(text) and text[i] != ")":
            if text[i] == "(":
                inner, i = block(i + 1)        # text[i] is now ")"
                end = text.index("}", i)
                out.append(inner * int(text[i + 2:end]))
                i = end + 1
            else:
                out.append(text[i])
                i += 1
        return "".join(out), i

    return block(0)[0]
```

`solution.py` splits the work into two passes. A parser checks the text and builds a list of tokens, in which both ends of a group know each other and the count. A writer then builds the output. The two forms differ only in the parser, so the writer, the length function and the stream function work on the same tokens.

**Why it is optimal:** The output has $M$ characters, and every program must write them. For the input side, take a string of $N$ letters without groups. Its output is the string itself, so a program must read all $N$ characters. The worst case is therefore at least proportional to $N + M$. The writer meets this bound. When a group with a count of $k \ge 2$ and $L$ output pieces closes, the code copies $L$ pieces and adds $(k-1)L \ge L$ new ones. No added piece is ever removed, because groups with a count of 0 are skipped. All copying together takes $O(M)$ time.

**Complexity:** The bounds count one operation on a repeat count or a length as one step.

| Function | Time | Extra space without the output |
|---|---|---|
| `decode`, `decode_suffix`, `decode_escaped` | $O(N + M)$ | $O(N + M)$ |
| `decoded_length` | $O(N)$ | $O(N)$ |
| `decode_chunks` | $O(N + M \cdot D)$ | $O(g)$, where $g$ is the length of the longest outermost group, plus one chunk |
| `encode_shortest` for $n$ letters | $O(n^3)$ | $O(n^3)$ characters |

The source describes a stack of partial strings. When each of them is a list or a string builder and every count is at least 2, that version is linear too, because each group at least doubles its text. With counts of 1, it can copy the same letters once per level, which is quadratic for a deep nest. With plain strings, `previous + group * count` also copies all the text before the group, so many groups side by side can cost quadratic time.

**Variants:**

1. **Curly braces:** Only the two bracket characters change, so the parser takes them as parameters.
2. **Escape character:** When the parser meets a backslash, it takes the next character as a letter, whatever it is. The writer does not change, because it never looks at the characters of a text token.
3. **The reverse task:** This is dynamic programming over substrings. The best form of `text[i:j]` is the shortest of three choices:
   - the plain text,
   - a split into two parts, each in its best form,
   - `k[best form of p]`, when `text[i:j]` is the part `p` written `k` times.

   A substring of length $s$ has the period $p$ when it equals itself after a shift by $p$. A table of common prefix lengths answers this in constant time. There are $O(n^2)$ substrings with $O(n)$ splits each, which gives $O(n^3)$. I try every period that divides $s$, because a proof that the smallest one is enough costs more time than the loop. For 200 letters my code took 0.3 to 0.4 seconds on a laptop.
4. **Length only:** Keep one running length for each open group. When a group closes, multiply its length by the count and add it to the level outside. Nothing is written, so a count of a billion costs one multiplication.

**Follow-ups:**

1. **An extremely long input:** I would change the interface from one string to streams. The function takes an iterator of chunks and returns an iterator of pieces, so neither side is in memory as a whole.
   - Plain text outside a group goes out at once.
   - A group has to be written several times, so its short form must be kept until its end. `decode_chunks` stores only the current outermost group.
   - The output of a group is not built. The code walks over its tokens and jumps back to the start of the group while copies are left.
   - Groups that write nothing are taken out before the walk. Without this rule, `1000000000[1000000000[]]` would loop for a very long time. Empty groups inside a repeated group would also cost time in every copy, and the bound $O(M \cdot D)$ would be wrong.
   - If one outermost group is too long for memory and the input is a file, I would store file positions on the stack and read the group again for each copy. The memory is then $O(D)$ plus a buffer.
   - Form 2 tells the count only after the group. If the count is never 0, the first copy can be written while the group is read.
2. **Protection:** I would compute `decoded_length` first and reject the input above a fixed limit. This takes linear time and builds nothing. I would also limit the input length and the number of digits in a count.
3. **Recursion or a stack:** Recursion is shorter and follows the grammar. Python allows about 1000 nested calls by default, and a deeper input raises `RecursionError`. The explicit stack has no such limit, and it fits a stream, because its state can wait between two chunks. I would write the one that the interviewer prefers and name this trade-off.
4. **One character:** Compute the length of one copy of every group first. Then walk over the tokens with the remaining index. Skip a part when the index lies behind it, and subtract its length. Inside a group, take the index modulo the length of one copy. This takes $O(N)$ time and builds no output.
5. **Testing:** I would run the source examples, a count with two digits, letters between two groups, an empty group, and a deep nest. Then I would compare with the slow version on all short strings over a small alphabet, including malformed ones. For the stream, I would cut each input at every position. For the encoder, I would check that decoding gives the text back, and I would compare the length with a list of all short encodings.

**Pitfalls:**

- A count can have several digits. Code that reads one digit fails on `12[a]`.
- The count must be reset after an opening bracket. Otherwise it leaks into the next count.
- Letters between two groups are easy to lose, as in `a(b){2}c(d){3}`. The source names this case.
- In form 2, the index must move past the whole `{k}` and not only past the closing parenthesis.
- Adding single characters to a string inside nested loops can copy the text again and again.
- `str.isdigit` also accepts digits such as `²`, which `int` rejects.
- In the reverse task, a group is not always shorter. For `aaaa`, the group `4[a]` also has four characters, so it brings no gain.

**How to say it in the interview:**

1. "I want to fix the grammar first. Does the count come before or after the group, and can it have several digits?"
2. "When a group closes, its text is the tail of my output. So I need one output list and a stack with the start of each open group and its count."
3. "I will trace `3[a2[c]]`. The inner group turns `c` into `cc`, and the outer one repeats `acc` three times."
4. "For the other form, only the parsing changes. I read the count after the closing parenthesis."
5. "The time is linear in the input plus the output, which is the least possible, because I must read one and write the other."
6. "For a very long input, I would read chunks and yield pieces. Only the current outermost group stays in memory."

**Time plan:** The page advises writing the stack version from memory in less than ten minutes. Then practice form 2, and practice the decoder together with the reverse task. It also says that recursion looks cleaner, while the explicit stack copes better with strange input and with streams.
