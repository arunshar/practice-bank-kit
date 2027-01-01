# g152: Solution

**Clarifying questions:**

1. What are the exact operator names, and does each one take two arguments in the first version?
2. What should division return when it is not exact, and which way does it round for negative values? I would offer two choices: an integer rounded toward zero, or an exact fraction.
3. Can an integer be negative in the text, and can spaces appear between tokens?
4. Can an exponent be negative or very large?
5. Is the input valid? If not, should I raise an error?
6. How deep can the nesting go? The source says that it is arbitrary, and this decides whether recursion is safe.

I would then write the grammar on the board:

```text
expr := integer | name "(" expr ("," expr)* ")"
name := "add" | "sub" | "mul" | "div" | "pow"
```

**Brute force:** Find the brackets that belong to the outermost call, cut the text between them at the commas with bracket depth zero, and recurse on each part. This is correct, but every level reads its whole text again. A deep input such as `add(1, add(1, ...))` therefore costs $O(n^2)$ time, where $n$ is the length of the text. The test file uses this method as its reference.

**Optimal approach:** Read the text once from left to right. The key insight is that a comma or a closing bracket belongs to the innermost call that is still open, so nobody has to search for the matching comma. The open calls form a stack.

The short version is a recursive function that returns the value and the next index. This is the version to write first in the interview, and it already collects any number of arguments until `)`.

```python
def evaluate_recursive(s: str) -> int:
    def skip(i: int) -> int:
        while i < len(s) and s[i] == " ":
            i += 1
        return i

    def parse(start: int) -> tuple[int, int]:
        """Return (value, index after the expression)."""
        i = skip(start)
        j = i
        while j < len(s) and "a" <= s[j] <= "z":
            j += 1
        name = s[i:j]
        if name:
            j = skip(j)
            if name not in TABLE or s[j:j + 1] != "(":
                raise ValueError(f"expected a call at index {i}")
            args = []
            while not args or s[j:j + 1] == ",":
                value, j = parse(j + 1)
                args.append(value)
                j = skip(j)
            if s[j:j + 1] != ")":
                raise ValueError(f"expected ')' at index {j}")
            if len(args) != 2:  # the follow-up changes only this check
                raise ValueError(f"{name} needs two arguments")
            return reduce(TABLE[name], args), j + 1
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

`TABLE` maps each name to a function of two integers. `reduce` comes from `functools`, and it combines the arguments from left to right. With two arguments it makes one call, and the follow-up needs no new line there. This version has two limits. It raises `RecursionError` when the nesting gets close to Python's default limit of 1,000 calls, and it does not check the 64-bit range.

`solution.py` keeps the same information in its own list of frames. Each frame holds the operator, the number of arguments so far and their combined value. The scan is always in one of two states.

1. **An operand must start here:** Read an integer, or read a name and `(` and push a new frame.
2. **An operand was just completed:** Look at the next character.
   - With no open frame, the value is the answer, and nothing may follow.
   - A comma adds the value to the top frame, and we go back to state 1.
   - A `)` adds the value, checks the number of arguments and pops the frame. The result is again a completed operand, so we stay in state 2.

Trace of `add(2, mul(3, pow(4, 5)))`:

| Read | Open frames after the step | Completed value |
|---|---|---|
| `add(` | `add` | none |
| `2,` | `add 2` | none |
| `mul(` | `add 2`, `mul` | none |
| `3,` | `add 2`, `mul 3` | none |
| `pow(` | `add 2`, `mul 3`, `pow` | none |
| `4,` | `add 2`, `mul 3`, `pow 4` | none |
| `5` | `add 2`, `mul 3`, `pow 4` | 5 |
| `)` | `add 2`, `mul 3` | 1024 |
| `)` | `add 2` | 3072 |
| `)` | no open frame | 3074 |

**Why it is optimal:** Take nested inputs such as `add(d, add(d, add(d, d)))` in which every `d` is one digit. If an algorithm skips one digit, we can change that digit, and the true value changes while the algorithm's answer does not. Such inputs hold a number of digits proportional to $n$, so every correct algorithm needs $\Omega(n)$ time. The scan reaches this bound.

**Complexity:** Let $n$ be the length of the text and $d$ the deepest nesting. The time is $O(n)$, because the index only moves forward and each call is pushed and popped once. The extra space is $O(d)$ for the frames, plus the digits of one integer while it is read. These bounds count one arithmetic operation as $O(1)$. The 64-bit check makes that fair, because without it a product could grow to a number with $O(n)$ digits.

**Variants:**

1. **Exact values:** `evaluate_exact` runs the same parser on Python's `Fraction` type, with its own functions for `div` and `pow`. The parser does not change, because the operator table and the number type are parameters. A fractional exponent such as `pow(4, div(1, 2))` raises `ValueError`, since most such results are not fractions.

**Follow-ups:**

1. **Any number of arguments:** The frame already counts its arguments, so only the table changes. Each operator lists its fewest and most arguments, and `None` means no upper limit. A comma after the last allowed argument is an error, and so is a `)` that comes too early. The code combines arguments as they arrive, so a list with 100,000 values does not need 100,000 stored numbers. I keep `pow` at two arguments until the interviewer says how to group three.
2. **Division:** C++ and Java round toward zero, and Python's `//` rounds down, so `-7` and `2` give `-3` or `-4`. I compute `abs(a) // abs(b)` and then set the sign. I do not use `int(a / b)`, because the float in the middle loses digits above $2^{53}$.
3. **Deep nesting:** The frames live in a normal list, so 100,000 levels work, and the tests run that depth. Raising Python's recursion limit would only move the problem, because the thread's own stack can still run out.
4. **Huge powers:** `pow(10, 10)` is $10^{10}$, so the outer call asks for a number with $10^{10} + 1$ digits. Computing it first and checking it afterward would use gigabytes of memory. The code checks first. When the base is not $-1$, 0 or 1 and the exponent is above 63, the result has a size of at least $2^{64}$, so it raises `OverflowError` without computing it.
5. **New operators and variables:** `max` is one new line in the table. For variables, a name that is not followed by `(` is looked up in a dictionary of values. If the same expression runs for many inputs, parse it once into a tree or a list of steps, and then evaluate that.

**Pitfalls:**

- Splitting at the first comma. It works for `add(1, sub(1, 0))` and fails for `sub(add(1, 2), 10)`.
- Index errors at the end of the text. `add(1,2` must raise a clear error. Check the length before you read a character, or read with a slice as the recursive version does.
- Testing a stored value with `if value`. A real 0 then looks like a missing argument.
- Returning as soon as the outer call closes. Without a check for leftover text, `add(1,2))` returns 3.
- Mixing the order of the arguments when values come off a stack. `sub` and `div` and `pow` all depend on it.
- Using `str.isdigit`, which accepts digits from other writing systems.
- Calling `eval`. It runs any Python code in the input, and the interviewer wants to see the parser.

**How to say it in the interview:**

1. "Let me fix the rules first: the names, two arguments each, negative integers, spaces, and how division rounds."
2. "The grammar is small. An expression is an integer, or a name with a list of expressions in brackets."
3. "I write one parse function that returns the value and the next index. It reads the name, then parses arguments until it sees the closing bracket."
4. "I collect a list until the closing bracket and combine it from left to right. So the follow-up only changes the check on the number of arguments."
5. "If the nesting can be very deep, I keep the open calls on my own stack. The logic stays the same."
6. Trace `add(2, mul(3, pow(4, 5)))` to 3074, and then test a missing bracket, an extra bracket, a zero argument and a division with a negative value.
7. "It reads every character once, so it takes linear time, and the space is proportional to the depth."
