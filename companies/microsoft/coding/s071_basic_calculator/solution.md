# s071: Evaluate an expression with four operators and parentheses (solution)

**Clarifying questions:**

1. Which operators can appear, and can a minus sign stand in front of a number or a bracket? The source allows only operators between two operands.
2. How does division round for a negative result? The source rounds toward zero.
3. Can I trust that the input is valid, and what should happen on a division by zero?
4. Do all the values on the way fit in 32 bits? The source says yes, and this matters in C++ and C#.
5. How long is the string, and how deep can the brackets go? A length of $10^4$ allows almost 5,000 levels.
6. Is a built-in evaluator off limits? I assume that it is.

**Brute force:** Find the first closing bracket and the opening bracket that matches it. Evaluate the flat part between them with one scan for `*` and `/` and a second scan for `+` and `-`. Put the value back in place of the bracket, and repeat until no bracket is left. Each round can touch the whole string, and there can be about $n/2$ rounds, so the time is $O(n^2)$ and the space is $O(n)$. The test file uses this method as its reference.

**Optimal approach:** Read the string once and keep only a few values for the current bracket level.

The key insight is that only the last term of a level can still change. In `2+3*4`, the 2 is settled as soon as the `+` is followed by a new term, but the 3 must wait because a `*` may follow it. So each level needs two numbers. The variable `total` is the sum of the settled terms, and `term` is the last term with its sign. The level is worth `total + term`.

The code also remembers the operator that waits for its right operand. When that operand is complete, one of these steps runs:

| Waiting operator | New `total` | New `term` |
|---|---|---|
| `+` | `total + term` | `value` |
| `-` | `total + term` | `-value` |
| `*` | `total` | `term * value` |
| `/` | `total` | `term / value`, rounded toward zero |

An opening bracket saves the outer level on a stack and starts a new level at zero. A closing bracket finishes the inner level, brings the outer level back, and hands over the inner value as one operand. The stack is a plain list, so the code does not recurse.

This trace shows `2*(5+5*2)/3`. Each row shows the state after the step.

| Step | `total` | `term` | Waiting operator | Saved levels |
|---|---|---|---|---|
| read `2*` | 0 | 2 | `*` | none |
| read `(` | 0 | 0 | `+` | (0, 2, `*`) |
| read `5+` | 0 | 5 | `+` | (0, 2, `*`) |
| read `5*` | 5 | 5 | `*` | (0, 2, `*`) |
| read `2)` | 0 | 2 | `*`, with operand 15 | none |
| read `/` | 0 | 30 | `/` | none |
| read `3` and stop | 0 | 10 | none | none |

**Why it is optimal:** Take the valid input `1+1+...+1`. Suppose a correct algorithm skips one of the digits on this input. Changing that digit to 2 changes the value, but the algorithm would still give the old answer. So it must read all the digits, which are about half of the characters. This gives a lower bound of $\Omega(n)$ time, and one pass meets it. I do not claim a matching lower bound for space.

**Complexity:** The time is $O(n)$, because each character causes a fixed number of steps and each bracket level is saved and restored once. This counts one arithmetic step as $O(1)$, which holds for 32-bit values. The extra space is $O(d)$, where $d$ is the deepest nesting, and $d$ is less than $n/2$. An expression with no brackets needs $O(1)$ extra space.

**Variants:**

1. **Signs in front of an operand:** The flag `need_operand` is true at the start, after `(` and after an operator. A `-` seen at such a point is a sign, so it flips `sign`, and the sign multiplies the next number or bracket. The sign is saved with the outer level, so `-(2+3)` works. The sign binds tighter than `/` here. With rounding toward zero, `-7/2` is $-3$ under either grouping.

**A second way to write it:** The source suggests three functions that share one index. The first handles `+` and `-`, the second handles `*` and `/`, and the third reads a number or a bracket. Many people find this version easier to explain, and it extends well. It also takes $O(n)$ time. This code assumes valid input.

```python
def calculate(s: str) -> int:
    i = 0

    def peek() -> str:                  # next character that is not a space
        nonlocal i
        while i < len(s) and s[i] == " ":
            i += 1
        return s[i] if i < len(s) else ""

    def factor() -> int:                # number or bracket
        nonlocal i
        if peek() == "(":
            i += 1
            value = expression()
            peek()
            i += 1                      # skip ")"
            return value
        value = 0
        while i < len(s) and "0" <= s[i] <= "9":
            value = value * 10 + int(s[i])
            i += 1
        return value

    def term() -> int:                  # factors joined by * and /
        nonlocal i
        value = factor()
        while (op := peek()) and op in "*/":
            i += 1
            right = factor()
            if op == "*":
                value *= right
            else:
                q = abs(value) // abs(right)
                value = q if (value < 0) == (right < 0) else -q
        return value

    def expression() -> int:            # terms joined by + and -
        nonlocal i
        value = term()
        while (op := peek()) and op in "+-":
            i += 1
            right = term()
            value = value + right if op == "+" else value - right
        return value

    return expression()
```

I ran this version on all eight examples and on the 4,000 random strings that the test file builds with seed 71. In 3,411 of those strings nothing divides by zero, and the answer matched the brute force each time. It uses three calls per bracket level. With Python's default recursion limit of 1000, it failed at 332 nested brackets in my run on Python 3.14. The input limit allows almost 5,000 levels, so `solution.py` keeps its own stack.

**Follow-ups:**

1. **Deep nesting:** The three-function version raises `RecursionError` at a few hundred levels in Python. The version in `solution.py` keeps the saved levels in a list, so memory is the only limit. Raising the recursion limit is a weaker fix, because very deep recursion can use up the thread's call stack in some environments.
2. **Invalid input:** The flag `need_operand` catches most errors. An operator, a `)` or the end of the string is an error when an operand is still needed. A digit or a `(` is an error when an operand has just ended. The stack of levels catches unbalanced brackets. A production version would also report the position of the bad character, which needs only the loop index.
3. **A new operator:** I would switch to a table that gives each operator a rank and a grouping direction, and run the shunting-yard method on it. That method keeps one stack of operands and one stack of operators. A power operator then needs one table row and one line of arithmetic. It groups from right to left, so `2^3^2` is $2^9 = 512$. The team must also agree on whether `-2^2` is $-4$ or $4$.
4. **32-bit integers:** The source promises that the values of the expression fit, but the code can create one that does not. The step for `-` stores `-value`, and negating $-2^{31}$ overflows a signed 32-bit integer even when the subtraction itself fits. For example, $-1 - (-2^{31})$ is $2^{31}-1$, which fits. Using 64-bit variables avoids this. Division in C++ and C# already rounds toward zero.
5. **Many evaluations with variables:** Parse the string once into postfix order or a tree, and then evaluate that form for each set of values. Parsing costs $O(n)$ once, and each evaluation costs time linear in the number of tokens. Any part that has no variables can be computed once in advance.
6. **Testing:** I would check the examples, rounding with each sign pattern, equal ranks, spaces, deep nesting and invalid strings. Then I would create random expressions and compare the result with a slow, simple evaluator. The test file does both.

**Pitfalls:**

1. Python's `//` rounds down, so `-7 // 2` is $-4$. The question wants $-3$.
2. The source divides with `int(value / rhs)`. That is safe for 32-bit values, but a float cannot hold every integer above $2^{53}$. For example, `int(9007199254740993 / 1)` gives `9007199254740992`.
3. The last operand has no operator after it, so the code must fold it in after the loop.
4. A closing bracket must bring back the outer operator. Without that step, `2*(3+4)` loses its multiplication.
5. Equal ranks go from left to right, so `14/3*2` is 8 and `10-3-2` is 5.
6. Removing all spaces first turns the invalid `1 2` into 12.
7. `str.isdigit` accepts characters such as a superscript two, so the code compares with `"0"` and `"9"`.

**How to say it in the interview:**

1. "I will confirm the rules first. Operators sit between operands, division rounds toward zero, the input is valid, and I will not use a built-in evaluator."
2. "A simple method reduces the innermost bracket again and again, and it costs $O(n^2)$. I can do it in one pass."
3. "Only the last term can still change, because a `*` or `/` may follow it. So each level keeps a settled total, the last term, and the operator that waits for its right side."
4. "An opening bracket saves that state on a stack. A closing bracket computes the inner value and gives it to the outer level as one operand."
5. "I will trace `2*(5+5*2)/3`, and then I will test `(1-8)/2` for rounding and a single number with spaces around it."
6. "The time is $O(n)$ and the space is the nesting depth. I use my own stack because recursion in Python fails at a few hundred levels."
