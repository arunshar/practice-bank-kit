# u009: Solution

**Clarifying questions:**

1. Can spaces appear between tokens and at the ends? I assume yes.
2. Can integers be negative? I assume yes, with the minus sign directly before the digits.
3. Is a bare integer such as `"42"` a legal expression? I assume yes.
4. Does each operator take exactly two arguments, and are `add` and `sub` the only names?
5. Can the input be malformed? If so, should I raise an error or return null?
6. How long can the string be, and how deep can the nesting go? This decides whether recursion is safe.

I would then write the grammar on the board, because the interviewer did not give one:

```text
expr := integer | name "(" expr "," expr ")"
name := "add" | "sub"
```

**Brute force:** Find an innermost call, which is one whose two arguments are plain integers. Replace it with its value and scan again until one integer is left. Each scan and each rebuilt string costs $O(n)$, and there can be $O(n)$ calls, so the time is $O(n^2)$. The space is $O(n)$. The test file uses this method as its reference.

A second slow method looks for the comma that separates the two arguments, cuts the string there and recurses on both halves. The cut must use the comma at bracket depth zero. The first comma is wrong for `add(add(1, 1), 2)`, and the source says that several candidates failed on this case. The method rescans the same text at every level, so it is also $O(n^2)$ on deep input.

**Optimal approach:** Read the text once from left to right and never search for the comma. The key insight is that a comma or a closing bracket belongs to the innermost call that is still open. A stack keeps the open calls in exactly that order.

Each stack frame holds the operator name and the first argument, which is empty until we know it. The scan is always in one of two states.

1. **An operand must start here:** Read an integer, or read a name and `(` and push a new frame.
2. **An operand was just completed:** Look at the top frame.
   - With no open frame, the value is the answer, and only spaces may follow.
   - When the first argument is empty, expect `,`, store the value as the first argument, and go back to state 1.
   - When the first argument is present, expect `)`, pop the frame, and apply the operator. The result is again a completed operand, so we stay in state 2.

Trace of `add(1, sub(3, 1))`:

| Read | Stack after the step | Completed value |
|---|---|---|
| `add(` | `(add, empty)` | none |
| `1` | `(add, empty)` | 1 |
| `,` | `(add, 1)` | none |
| `sub(` | `(add, 1)`, `(sub, empty)` | none |
| `3` | `(add, 1)`, `(sub, empty)` | 3 |
| `,` | `(add, 1)`, `(sub, 3)` | none |
| `1` | `(add, 1)`, `(sub, 3)` | 1 |
| `)` | `(add, 1)` | 2 |
| `)` | empty | 3 |

The recursive version below is shorter, and the source calls it the cleanest one. It uses the call stack for the same frames. It is a good first answer when the depth is small. In Python it raises `RecursionError` near 1,000 levels, so `solution.py` uses the explicit stack.

```python
def evaluate_recursive(s: str) -> int:
    def skip(i: int) -> int:
        while i < len(s) and s[i] == " ":
            i += 1
        return i

    def expect(i: int, ch: str) -> int:
        i = skip(i)
        if i >= len(s) or s[i] != ch:
            raise ValueError(f"expected {ch!r} at index {i}")
        return i + 1

    def parse(start: int) -> tuple[int, int]:
        """Return (value, index after the expression)."""
        i = skip(start)
        name = s[i:i + 3]
        if name in ("add", "sub"):
            first, i = parse(expect(i + 3, "("))
            second, i = parse(expect(i, ","))
            i = expect(i, ")")
            return (first + second if name == "add" else first - second), i
        j = i + 1 if s[i:i + 1] == "-" else i
        k = j
        while k < len(s) and s[k] in "0123456789":
            k += 1
        if k == j:
            raise ValueError(f"expected an operand at index {i}")
        return int(s[i:k]), k

    value, end = parse(0)
    if skip(end) != len(s):
        raise ValueError(f"unexpected text at index {end}")
    return value
```

**Why it is optimal:** Take the nested input `add(d, add(d, add(d, d)))`, extended to any depth, where every literal `d` is one digit. If an algorithm skips one of those digits, we can change that digit. The true value changes and the algorithm's answer does not. So a correct algorithm must read every literal, and nested inputs can hold a number of literals proportional to $n$. The time is therefore $\Omega(n)$, and the scan reaches this bound.

**Complexity:** Let $n$ be the length of the text and $d$ the deepest nesting. The time is $O(n)$, because the index only moves forward and each call is pushed and popped once. The extra space is $O(d)$ for the stack, and $d$ can be proportional to $n$. These bounds count one arithmetic operation as $O(1)$, which holds for 32-bit values.

**Variants:**

1. **Infix form, `calculate`:** Keep a running result and the sign of the next operand. A number adds `sign * number` to the result. At `(`, save the result and the sign, then start a new level with result 0 and sign $+1$. At `)`, the new result is `saved_result + saved_sign * result`. A leading minus needs no special arithmetic, because the level starts at 0 and $0 - x = -x$. The code also remembers the kind of the last token, and that is enough to reject `+1`, `1--2`, `1 2` and `()`. The time is $O(n)$ and the space is $O(d)$.

**Follow-ups:**

1. **Input validation:** The scan already knows which token must come next, so each check is local.
   - A missing `)` shows up when the text ends while a frame is open. An extra `)` shows up as text after the complete value.
   - An unknown name fails the table lookup.
   - An argument such as `x`, `1.5` or an empty one fails either where an operand must start or where a comma or bracket must follow.
   - I raise `ValueError` with the index, because the caller learns what went wrong. `evaluate_or_none` turns that into `None` for a caller that prefers null. Its caller must test `is None`, because 0 is a valid result.
2. **Multiplication and division:** Keep two numbers for each level, `total` and `last`. The value of the level is `total + last`, and only `last` can still change. A `+` or `-` moves `last` into `total` and starts a new term. A `*` or `/` changes `last` in place, and this gives those two operators their higher rank. A `(` saves `total`, `last` and the waiting operator, and `)` folds the inner value back as one operand. One pass covers the form without brackets and the form with them, still in $O(n)$ time. Division uses integers only, because a float quotient loses digits for large values and Python's `//` rounds down instead of toward zero.
3. **Deep nesting:** The explicit stack lives on the heap, so 100,000 levels work, and the tests run that depth. The recursive version would need a higher recursion limit and could still exhaust the thread's stack.
4. **New operators:** `mul` is one new line in the operator table, and the parser does not change. For operators with other argument counts, a frame stores a list of arguments. A comma appends to the list, and `)` checks the count against the table before it applies the function.
5. **Streaming input:** The algorithm reads forward and never goes back, so it can take one character at a time. Only the stack and the current token must stay in memory. The memory is $O(d)$, so a stream that is long but shallow is fine. The validation error may come late, after most of the stream was read.

**Pitfalls:**

- Do not split at the first comma. It fails as soon as the first argument is a nested call.
- Do not rely on one regular expression for the whole input. Nesting of any depth is not a regular pattern. A regular expression is fine for one token.
- Keep the argument order for `sub`. Popping from an operand stack gives the second argument first.
- `str.isdigit` accepts characters such as a superscript two. Compare with the ten ASCII digits.
- Check that nothing follows the complete expression. Without that check, `add(1,2))` returns 3.
- Do not delete all spaces before parsing. That turns the malformed `add(1 2, 3)` into a legal text with a different meaning.
- `int` in recent Python versions raises `ValueError` for text above 4,300 digits by default. The 32-bit limit does not rule this out, because a small number can have thousands of leading zeros. `solution.py` strips the zeros first, and the short recursive version above does not.
- In a language with 32-bit integers, build the number carefully. The text `-2147483648` is legal, but its digits alone do not fit.

**How to say it in the interview:**

1. "You gave me examples but no grammar, so let me confirm spaces, negative integers, a bare integer and what to do with bad input."
2. "The grammar has two rules. An expression is an integer, or a name with two expressions in brackets."
3. "I will not search for the middle comma. I read left to right, and each comma or closing bracket belongs to the innermost open call."
4. "A recursive parse function that returns the value and the next index does this directly. Depth could be large, so I will keep the frames on my own stack."
5. "Let me trace `sub(add(2, 3), sub(4, 1))`. The first call gives 5, the second gives 3, and the answer is 2."
6. "It takes linear time and space proportional to the depth. I would test nested first arguments, negative numbers, an extra bracket, a missing argument and an unknown name."
