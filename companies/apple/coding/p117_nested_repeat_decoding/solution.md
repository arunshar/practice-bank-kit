# p117: Expand a string with nested bracketed repeats

**Clarifying questions:**

- Can counts have more than one digit? Yes, they go up to 300.
- Can groups nest, and how deep? They can nest. With 30 characters there are at most 10 levels, because each level needs a digit and two brackets.
- Can a count of 0 or a bracket without a count occur? The source says no.
- Is the input always valid? Yes. I still ask whether a broken input should raise an error.
- How long can the result be? It has at most $10^5$ characters, so it fits in memory.

**Brute force:** Find an innermost group, which is a group whose content holds only letters. Replace it with its repeated content, and scan again until no group is left. Let $N$ be the input length, $M$ the output length and $G$ the number of groups. Every intermediate string has at most $N + M$ characters, so this takes $O((G + 1)(N + M))$ time. The tests use this version as the reference.

**Optimal approach:** When a group closes, its content is the last part of the output so far. So one shared output list is enough, plus a stack that remembers where each open group began and what its count is.

1. On a letter, append it to the output.
2. On a digit, extend the current number: `count = count * 10 + digit`.
3. On `[`, push the pair (output size, count) and reset the number.
4. On `]`, pop the pair. One copy is already in place, so append $k - 1$ more copies of everything from the start position.
5. Join the output once at the end.

For `3[a2[c]]` the state changes like this.

| Read | Output after it | Stack of (start, count) |
|---|---|---|
| `3[` | empty | (0, 3) |
| `a` | `a` | (0, 3) |
| `2[` | `a` | (0, 3), (1, 2) |
| `c` | `ac` | (0, 3), (1, 2) |
| `]` | `acc` | (0, 3) |
| `]` | `accaccacc` | empty |

This short version is a good target for the phone screen. It trusts the input, as the source allows.

```python
def decode_short(s):
    out, groups, count = [], [], 0
    for ch in s:
        if "0" <= ch <= "9":
            count = count * 10 + int(ch)
        elif ch == "[":
            groups.append((len(out), count))
            count = 0
        elif ch == "]":
            start, k = groups.pop()
            out[start:] = out[start:] * k
        else:
            out.append(ch)
    return "".join(out)
```

`solution.py` first splits the input into checked tokens, and then writes the output from the tokens. The variants reuse the same tokens.

**Why it is optimal:** The result has $M$ characters, and every correct program must write all of them. On an input of letters only, the result is the input itself, so a program must also read all $N$ characters there. The algorithm takes $O(N + M)$ time, so on those inputs no method can be faster by more than a constant factor.

The linear bound holds for this reason. The parser only moves forward, which costs $O(N)$. A group with $k \ge 2$ and $L$ output pieces copies $L$ pieces and appends $(k-1)L \ge L$ new ones. No appended piece is ever removed, and each piece holds at least one letter. All copying together therefore costs $O(M)$. Groups with a count of 1 are skipped, because copying them at every level would add cost without adding output. The short version above does not skip them. So deep nesting with counts of 1 can cost it $O(N \cdot M)$ steps, which does not matter for 30 characters.

**Complexity:** I assume that each count fits in a machine word.

| Function | Time | Space, including the result |
|---|---|---|
| `decode_string`, `decode_mixed` | $O(N + M)$ | $O(N + M)$ |
| `decoded_length` | $O(N)$ | $O(N)$ |
| `char_at` | $O(N)$ | $O(N)$ |

The $O(N)$ bounds for the last two also assume that one arithmetic step on a length costs constant time. Python integers keep the result exact when lengths grow past 64 bits, but the steps then cost more.

The well-known answer keeps a stack of partial strings. Each `]` joins the repeated content to its parent string, and a join can copy up to $M$ characters. That gives $O(N + GM)$ in the worst case. It is easily fast enough for 30 characters and is a fine answer here, but the single output list has the better bound.

**Variants:**

1. **Length only:** Keep one running length per open group. When a group closes, multiply its length by the count and add the result to the parent's length. Nothing is built.
2. **One character:** First compute the length of one copy of every group. Then walk through the tokens with the remaining index. A run of letters either holds the index, or its length is subtracted. If the whole repeated group ends at or before the index, subtract its full length and jump over it. Otherwise replace the index by the index modulo the length of one copy, and step inside. The modulo is safe, because a group that holds the index has a length of at least 1. The walk only moves forward, so it visits each token at most once.
3. **Wider format:** After a count, the next character decides. A `[` opens a group, and a letter is written `count` times. Anything else is an error.

**Follow-ups:**

1. **Recursion:** A recursive function that decodes until its `]` is short and clear. At 30 characters it goes at most 10 levels deep, so it is safe under the source's limits. CPython stops at about 1000 nested calls by default, so I use the explicit stack when the input can be long.
2. **Huge results:** I call `decoded_length` first and reject the request above a fixed limit. The check costs $O(N)$ and builds nothing. I also limit the input length and the number of digits in a count.
3. **Output larger than memory:** I keep the tokens and stream the result. A stack holds each open group and the number of copies that are left, so memory stays $O(N)$. I first remove groups whose decoded length is 0 and unwrap groups with a count of 1. Without that step, `1000000000[]` would loop a billion times and write nothing.
4. **Digits and brackets as data:** I add an escape character such as a backslash. Only the parser changes, because it takes the character after the backslash as text. A backslash itself is then written as two backslashes.
5. **Shortest compact form:** I use dynamic programming over substrings. The best form of a substring is the shortest of three choices. They are its plain text, the best split into two parts, and `k[best form of p]` if the substring is `p` written $k$ times. The splits cost $O(n^3)$ steps for a string of length $n$. A table of common prefix lengths makes each period test constant time, so the periods stay within that bound.
6. **Testing:** I compare the code with the slow rewriting version on all strings of up to 6 characters over `a20[]`, including the broken ones. I add random nested inputs, two-digit counts, empty groups, deep nesting and a huge result that must not be built.

**Pitfalls:**

- Reading one digit at a time as a full count turns `12[a]` into a wrong result.
- Forgetting to reset the number after `[` makes the inner count wrong.
- Repeating the whole output at `]`, without the start position, also repeats the text before the group.
- `str.isdigit` accepts digits outside ASCII, such as a superscript 2, and `int` rejects some of them.
- Python raises `OverflowError` when even an empty list is repeated a huge number of times, so the code leaves an empty group alone.

**How to say it in the interview:**

1. "I will confirm that counts can have several digits, that groups nest, and that the input is valid."
2. "When a bracket closes, its content is the tail of my output. So I need a stack of start positions and counts."
3. "I will trace `3[a2[c]]` by hand before I code."
4. "The loop has four cases: digit, open bracket, close bracket and letter."
5. "I test the examples, a two-digit count, no group at all, and three nested groups."
6. "The time is linear in the input plus the output. If the output could be huge, I would compute its length first."

Entry p011 in this bank is the flat version, where a number follows a single letter and nothing nests.
