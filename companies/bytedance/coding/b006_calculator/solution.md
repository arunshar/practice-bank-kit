# b006 solution: integer expression calculator

**Clarifying questions:**

- Does this round need brackets in code, or only the four operators? The answer decides the parsing structure.
- Does division round toward zero or down? The two rules differ on `-3/2`, which gives `-1` or `-2`.
- Can a sign follow another operator, as in `3+ -2`, or appear only at the start and after `(`?
- Is the text always valid? If it is not, should the function raise an error?
- Do intermediate values fit in 64 bits? The usual promise covers only the inputs and the final answer.

**Brute force:** Copy the procedure used on paper. Find an innermost bracket, work out its contents one operator at a time, and write the result back into the text. Each step rewrites a list of up to $n$ tokens, and there are $O(n)$ steps. The time is $O(n^2)$ and the space is $O(n)$. The test file uses this method as one of its checks.

**Optimal approach:** Scan once and keep two numbers, `total` and `term`. The key insight is that a later `*` or `/` can change only the most recent term. Everything before that term is already settled, so one number can hold it. The value read so far is `total + term`.

A waiting operator says how the next operand joins the pair.

| Waiting operator | New `total` | New `term` |
|---|---|---|
| `+` | `total + term` | `value` |
| `-` | `total + term` | `-value` |
| `*` | `total` | `term * value` |
| `/` | `total` | `term / value`, rounded toward zero |

Brackets need one more idea, because a bracket is just an operand whose value is not known yet. At `(`, push the unfinished state and start a fresh pair. At `)`, compute `total + term`, pop the saved state, and join the value as if it were a plain number.

The saved state has four parts: `total`, `term`, the waiting operator and the waiting sign. The source suggests saving only the result so far and the sign before the bracket. That pair is enough when only `+` and `-` can stand before a bracket. It fails on `2*(3+4)`, because the `2` and the `*` must also be saved.

A flag named `need_operand` separates the two meanings of `-`. When the flag is true, `-` is a sign. When the flag is false, `-` is subtraction. The same flag catches malformed text such as `1 2` and `()`.

Here is the trace for `2*(3+4)-5/2`.

| Text read | `total`, `term` | Waiting | Saved frames |
|---|---|---|---|
| `2` | 0, 2 | none | none |
| `2*(` | 0, 0 | `+` | (0, 2, `*`, no sign) |
| `2*(3+4` | 3, 4 | none | (0, 2, `*`, no sign) |
| `2*(3+4)` | 0, 14 | none | none |
| `2*(3+4)-5` | 14, -5 | none | none |
| `2*(3+4)-5/2` | 14, -2 | none | none |

The answer is $14 + (-2) = 12$, which matches the source.

The term `-5` already carries its minus sign when the division happens. This is safe because rounding toward zero is symmetric, so $\mathrm{trunc}(-a/b) = -\mathrm{trunc}(a/b)$. With floor division the code would get $-3$ here and return 11.

**Why it is optimal:** Take an expression such as `1+1+...+1`. If an algorithm skips one of the digits, changing that digit changes the correct answer but not the algorithm's output. A correct algorithm therefore reads every digit here, and digits are more than half of the characters. So the worst-case time is $\Omega(n)$, and one scan meets this bound. I make no such claim about space.

**Complexity:** The time is $O(n)$ when each arithmetic operation counts as one step. The extra space is $O(d)$, where $d$ is the nesting depth. The version without brackets uses $O(1)$ extra space. Python integers grow without limit, so a long chain of multiplications costs more than one step per operation.

**Variants:**

1. **No parentheses:** `calculate_no_parentheses` keeps the same pair and drops the saved frames. A common alternative pushes signed terms on a stack and sums the stack at the end. It is also correct, but it uses $O(n)$ space.
2. **Parentheses:** `calculate` adds the saved frames. The sign is part of the frame, so `-(2+3)*2` works.
3. **Full infix:** `calculate` covers this form too. The difficulty is in the edge cases, so say them aloud first: signs, spaces inside numbers, several digits, rounding, nesting and empty brackets.

**Follow-ups:**

1. **Add unary minus:** Decide by position. A `-` is a sign when an operand is expected, which means at the start, after an operator, or after `(`. Flip a `negative` flag and apply it to the next number or bracket. This also handles `3+ -2` and `--4`. Rewriting `-x` as `0-x` is a common shortcut, but it breaks on `2*-3`, because `2*0-3` is `-3`.
2. **Add `^` as a right-associative exponent:** The pair is no longer enough, because `^` binds tighter than `*` and waits for the operand on its right. Switch to two stacks, one for values and one for operators (the shunting-yard method). Before pushing a binary operator, apply every waiting operator of higher rank. Also apply one of equal rank, unless the operator is `^`. That exception gives `2^3^2 = 2^9 = 512`. Unary minus becomes a prefix operator with a rank between `*` and `^`, so `-2^2` is `-4`. Each operator is pushed once and popped once, so there are $O(n)$ stack steps. Ask about negative exponents and size limits, because `9^9^9` has hundreds of millions of digits. My size limit covers one power at a time, so a long product of large powers can still be slow.
3. **Explain brackets without code:** Say that a bracket is an operand whose value arrives later. Push `total`, `term`, the operator and the sign at `(`. Restore them at `)` and join the bracket's value like a number. The time stays $O(n)$ and the space becomes $O(d)$. Recursion does the same job with the call stack, but an input of $10^5$ characters can nest about 50,000 levels. Python's default recursion limit is 1000, so the explicit stack is safer.
4. **Report malformed text:** The `need_operand` flag rejects a missing operand, a missing operator and empty brackets. A `)` with no saved frame is unmatched, and a frame left at the end means an unmatched `(`. The code raises `ValueError`, and most messages give the index.
5. **Fixed-width integers:** In C++ or Java, the `/` operator already rounds toward zero. Use 64-bit integers, because the product of two 32-bit values fits in 64 bits. The product of three such values may not fit, so ask for a bound on intermediate values or add overflow checks.

**The method in the source:** The question page keeps a stack of signed terms, and the experience report keeps a number stack and an operator stack. In the second method, each new operator first applies every waiting operator of equal or higher rank. A closing bracket applies operators back to its opening bracket. Both methods take $O(n)$ time and $O(n)$ space. The report's code does not handle a leading minus sign, so ask whether one can appear.

**Practice plan:** The source suggests writing the version without brackets in 10 minutes with full tests, and then adding brackets. The tests should include one per operator, one nested case and one rounding case.

**Pitfalls:**

- Python's `//` rounds down, so `-7//2` is `-4`. Divide the absolute values and then fix the sign.
- `int(a / b)` goes through floating point. It is off by one for $(2^{31}-1)^2 / 1$, and an intermediate value can reach that size. The source's suggested code divides this way, so I use integer division.
- A last number that is never joined to the pair is a classic bug. Here the join happens as soon as the number is read, so no final flush is needed.
- The waiting sign must be cleared after a bracket closes. Otherwise `-(2)+3` gives `-5`.
- `str.isdigit` accepts characters such as a superscript two. The code compares against the ten ASCII digits.
- The source says that some candidates who began with two stacks got stuck on `3+ -2` or on empty brackets. It finds the single stack more forgiving. The `need_operand` flag handles both cases in either design.
- Removing all spaces first turns the malformed `1 2` into `12`. The scan skips spaces between tokens only.

**How to say it in the interview:**

1. "First I will confirm the form: do you want brackets in code, does division round toward zero, and can a sign follow an operator?"
2. "Here are the cases I will test: `3+5/2`, `3+ -2`, `-7/2`, `2*(3+4)-5/2` and a nested bracket."
3. "I keep a settled total and one open term, because only the latest term can still change. That gives one scan and constant space without brackets."
4. "I write that version first and trace `3+5/2` by hand: the total is 3, the term goes from 5 to 2, and the answer is 5."
5. "For brackets, I push the total, the term, the operator and the sign, and I restore them at the closing bracket. The operator must be saved, or `2*(3+4)` fails."
6. "The time is linear and the space is the nesting depth. If you want an exponent operator, I would move to two stacks with ranks, because `^` is right-associative."
