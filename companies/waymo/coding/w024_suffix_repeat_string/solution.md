# w024: Decode groups with a repeat count after them, solution

All three source examples are correct, and the code reproduces them.

**Clarifying questions:**

1. What does a group without a count mean? I assume that it is written once.
2. Can a count be 0, and can it have several digits? I assume yes to both.
3. Are digits outside the braces plain characters? I assume yes in this form.
4. Can the input be malformed? I raise `ValueError` and name the position where I can.
5. How deep can groups nest, and how long can the output be? This decides between recursion and an explicit stack, and it decides whether I check the length first.
6. Can literal parentheses or braces appear? I assume no, because the format has no escape rule.

**Brute force:** Find an innermost group, which is a group with no other group inside. Replace it with its repeated content, and start again until no group is left. Without zero counts, each intermediate string has at most $N + M$ characters. With $G$ groups, the cost is $O(G(N + M))$, because each step scans and copies the whole string. The tests use this version as the reference.

The source also accepts a stack of partial strings with their counts, or a recursive function that returns at each `)`. It advises you to split the input into tokens first, so that the main loop never handles raw braces.

**Optimal approach:** The key insight is that the content of a group is the last part of the output at the moment when the group closes. The code therefore needs only one output list, plus the place where each open group began.

1. On a literal, append it to the output.
2. On `(`, push the current output size on a stack. This is where the group begins.
3. On `)`, read the count that may follow it, and pop the start. One copy of the group is already in place, so append $k - 1$ more copies.
4. Join the output list at the end.

For `a(b(c){2}){2}`, the output grows like this.

| Token | Output after it | Stack of starts |
|---|---|---|
| `a` | `a` | empty |
| `(` | `a` | 1 |
| `b` | `ab` | 1 |
| `(` | `ab` | 1, 2 |
| `c` | `abc` | 1, 2 |
| `){2}` | `abcc` | 1 |
| `){2}` | `abccbcc` | empty |

This short version is a good target for the first 20 minutes. It trusts its input.

```python
def expand_short(text):
    out, starts, i = [], [], 0
    while i < len(text):
        char = text[i]
        i += 1
        if char == "(":
            starts.append(len(out))
        elif char == ")":
            start, count = starts.pop(), 1
            if i < len(text) and text[i] == "{":
                end = text.index("}", i)
                count = int(text[i + 1:end])
                i = end + 1
            if count != 1:
                out[start:] = out[start:] * count
        else:
            out.append(char)
    return "".join(out)
```

`solution.py` splits the work into two passes. The first pass checks the string and builds tokens, and it links both ends of each group. The second pass writes the output. The split has two benefits. The parser for the other syntax can reuse everything else, and the writer knows the count when the group opens.

Knowing the count early matters for zero. In `((a){1000000}){0}`, the short version builds a million characters and then deletes them. The two-pass version jumps over the whole group.

**Why it is optimal:** The result has $M$ characters, and any program must write all of them. For the input side, take a string that holds only letters. Its output is the string itself, so a program that skips one letter cannot know that letter of the answer. On such inputs the program must read all $N$ characters. The worst case is therefore at least proportional to $N + M$.

The two-pass solution meets this bound. The parser moves forward only, so it costs $O(N)$. When a group with $k \ge 2$ closes with $L$ output pieces, the code copies $L$ pieces and appends $(k - 1)L \ge L$ new ones. No appended piece is ever removed, because zero groups are skipped. All copying together therefore costs $O(M)$.

**Complexity:** These bounds assume that each count and each length fits in a machine word, so one arithmetic step costs $O(1)$.

| Function | Time | Extra space without the output |
|---|---|---|
| `expand`, `expand_prefix` | $O(N + M)$ | $O(N + M)$ |
| `expanded_length` | $O(N)$ | $O(N)$ |
| `char_at` | $O(N)$ | $O(N)$ |

The source also states $O(N + M)$ for a stack of partial strings. That bound needs care. If each `)` joins the group into its parent string, then `((((abc))))` copies `abc` once per level. With $N/3$ levels around $N/3$ letters, this costs about $N^2/9$ copies for an output of only $N/3$ characters. The single output list avoids those copies.

**Variants:**

1. **Count before the group:** The number is read before `[`, so it is stored when the group opens. Everything after the parser stays the same. Digits are now special, so a number without a `[` after it is malformed.
2. **Length only:** Keep one running length for each open level. When a group closes, multiply its length by the count and add the result to the parent level. No output is built, so a count of a billion costs one multiplication.
3. **One character:** First compute the length of one copy of every group. Then walk through the tokens with the remaining index.
   - A literal run either holds the index, or its length is subtracted.
   - A group whose full length is at most the index is jumped over, and its full length is subtracted.
   - Otherwise the answer is inside the group. Replace the index with the index modulo the length of one copy, and step inside.

   The walk only moves forward, so it visits each token at most once. The modulo step is safe, because a group that holds the index has a length of at least 1.

**Follow-ups:**

1. **How do you protect the service from huge outputs?** I call `expanded_length` first and reject the request above a fixed limit. This check costs $O(N)$ and builds nothing. I also limit the input length and the number of digits in a count, because Python integers can grow without a fixed size.
2. **How do you allow literal parentheses and braces?** I add an escape character, for example a backslash, so `\(` is a literal. Only the parser changes: it takes the next character as a literal. A backslash itself is written as `\\`, and a backslash at the end of the input is malformed. This changes the meaning of old inputs that contain a backslash, so I would check that with the owner of the format.
3. **What if a count can follow one character?** The parser treats `b{3}` like `(b){3}`. When a literal run ends at a `{`, it splits off the last character and wraps it in an open token and a close token. In `ab{3}` only the `b` repeats, which matches the habit from regular expressions. The writer does not change.
4. **What if the output does not fit in memory?** I keep the token list and write the output as a stream. A stack holds each open group and the number of copies that are left. At a close token, I go back to the matching open token while copies are left. The memory is then $O(N)$. I also have to skip every group whose expanded length is 0, or `((){1000000}){1000000}` would loop for a very long time and write nothing. A group nested in many levels with a count of 1 can also repeat empty steps, so I would remove those levels first.
5. **How do you find a shortest compact form?** This is dynamic programming over substrings. The best form of a substring is the shortest of three choices: the plain text, the best split into two parts, or `(best form of p){k}` when the substring is `p` written $k$ times. I try every period `p` that divides the length. The splits cost $O(n^3)$ for a string of length $n$. A table of common prefix lengths makes each period test $O(1)$, so the periods stay within the same bound. The plain string must not contain the four special characters, unless the format has escapes.
6. **How would you test it?** I compare the code with the slow rewriting version on all short strings over the alphabet `a2(){}`, including the malformed ones. I add random nested inputs, and I generate each one in both syntaxes. I then add hand-written cases for zero counts, empty groups, long counts, deep nesting and huge outputs that must not be built.

**Pitfalls:**

- **End of the group and end of the count:** The source names this as the most common bug. After `)`, the position must move past the `}` only when a `{` really follows.
- **Several digits:** Read the whole number. Reading one digit turns `{12}` into a count of 1 and a syntax error.
- **Python number parsing:** `int` accepts `+2`, `1_0`, spaces around the number, and digits from other scripts. The parser checks for ASCII digits first.
- **Very long counts:** Python refuses by default to parse a string of more than 4300 digits, and leading zeros count toward that limit. The code removes leading zeros first and then checks the limit itself.
- **Empty group with a huge count:** Python raises `OverflowError` for `[] * 10**30`, although the result would be empty. The writer leaves an empty group alone.
- **Recursion:** A recursive parser is short, but Python stops at a depth of about 1000 by default. The explicit stack handles 50,000 levels in the tests.
- **Slicing strings:** Code that cuts and rebuilds the remaining string in each step becomes quadratic.

**How to say it in the interview:**

1. "This is the decode-string problem with the count after the group. I want to confirm three cases: no count means once, zero removes the group, and bad input raises an error."
2. "When a group closes, its content is the tail of my output. I only need a stack of start positions."
3. "I will trace `a(b(c){2}){2}` by hand before I code. The part to watch is where the group ends and where the count ends."
4. "Now I write the loop with three cases: open, close with an optional count, and literal."
5. "I test the given examples, then a count with two digits, a zero count, a group with no count, and an empty group."
6. "The time is linear in the input plus the output. If the output could be huge, I would compute its length first in linear time and set a limit."
