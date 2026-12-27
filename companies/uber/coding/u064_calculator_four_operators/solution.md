# u064 solution: Evaluate an expression with four operators

The source gives the rules, one length limit, the 32-bit promise and one example. The variants and the follow-ups are mine. To match the reported input and output, call `print(calculate(input()))`.

**Clarifying questions:**

- Is the expression promised to be valid, or should I reject bad input?
- Can a number have a sign in front of it? Are parentheses possible?
- Does division round toward zero or down?
- Do all intermediate values fit in 32 bits, or only the final one?
- Can a divisor be zero?
- Are spaces the only whitespace, and can one appear inside a number?

**Brute force:** Split the text into a list of tokens. Find the first `*` or `/`, replace it and its two neighbors with the result, and scan again. When none remain, do the same for `+` and `-`. Each replacement can shift the whole list, so the time is $O(n^2)$ and the space is $O(n)$ for $n$ characters.

**Optimal approach:** Read the text once and keep two numbers. `total` is the sum of all finished terms, and it can no longer change. `term` is the current signed product, and a later `*` or `/` can still change it. The value of everything read so far is `total + term`.

Each new value $v$ is folded in with the operator that came before it:

| Operator before $v$ | New `total` | New `term` |
|---|---|---|
| `+` | `total + term` | $v$ |
| `-` | `total + term` | $-v$ |
| `*` | `total` | `term` $\cdot v$ |
| `/` | `total` | `term` $/ v$, rounded toward zero |

The key insight is that a `+` or `-` proves that the previous term is complete. The previous term can move into `total` at that moment, so no list of terms is needed. The code starts with `total = term = 0` and a pretend `+`, so the first number needs no special case.

This is a trace of `1-2*9/4`:

| Read | `total` | `term` |
|---|---|---|
| start | 0 | 0 |
| `1` after `+` | 0 | 1 |
| `2` after `-` | 1 | -2 |
| `9` after `*` | 1 | -18 |
| `4` after `/` | 1 | -4 |

The result is $1 + (-4) = -3$.

The sign is stored inside `term`, so the code divides -18 by 4. The grammar asks for $1 - (18 / 4)$. Both give the same answer because truncation is symmetric: $\mathrm{trunc}(-x) = -\mathrm{trunc}(x)$.

**Why it is optimal:** Take the valid expressions `d+d+...+d`, where each `d` is one digit. An expression of $n$ characters has $(n+1)/2$ digits. Suppose an algorithm skips one digit. Changing that digit changes the sum, but the algorithm would return the same answer for both strings, so one answer is wrong. It must therefore read all $(n+1)/2$ digits, and that is $\Omega(n)$ time. The single pass matches this bound. The extra space is a fixed number of variables, so its growth cannot be improved.

**Complexity:** The time is $O(n)$ and the extra space is $O(1)$, when each arithmetic step costs $O(1)$ and each value takes one unit of space. That holds for fixed-width integers. Python integers grow, so long values cost more. Building one number of $k$ digits with `number * 10 + digit` takes $O(k^2)$ time, and a long product grows in a similar way.

**Variants:**

1. **Parentheses and signs:** An open parenthesis starts a fresh calculation, so the code pushes `(total, term, operator, sign)` on a stack and resets them. A closing parenthesis turns the inner `total + term` into one value, restores the outer state and folds the value in. Signs flip a `sign` variable while a value is expected. The time is $O(n)$ and the space is $O(d)$ for nesting depth $d$. A recursive version would hit Python's default limit of 1000 frames.
2. **Input in pieces:** The scanner reads one character at a time and keeps the unfinished number between pieces. A piece boundary therefore has no effect. The state is the same few variables, and only the current piece is in memory.
3. **Exact division:** Only the division step changes, and it returns a `Fraction`. Numerators and denominators can grow long, so each step can cost more.
4. **Operators from the caller:** Two running numbers fit exactly two levels of precedence. A table can have any number of levels, so the code uses the shunting-yard method with a stack of values and a stack of waiting operators. Before an operator is pushed, it applies each waiting operator with higher precedence. It also applies one with equal precedence when the operators group from the left. Each operator is pushed once and applied once, so there are $O(n)$ operator calls, and the stacks use $O(n)$ space. Mixed grouping at one level has no clear meaning, so the table check rejects it.

**Follow-ups:**

1. **Extra memory:** The solution shown in the source pushes every signed term on a stack and sums the stack at the end, which uses $O(n)$ space. It is correct for this input, and it is a fine first version to write. Only the top of that stack ever changes. The rest can be one running sum, and that gives $O(1)$ space.
2. **32-bit values:** With the promise, a language with 32-bit integers needs no check. Without it, I would first ask what an overflow should do. If it is an error, I would compute in 64 bits and check after each step. The product of two 32-bit values fits in 64 bits, so the check runs before anything is lost. The digits need a check after each `number * 10 + digit` too. In the base problem a divisor is never negative, so a division cannot overflow. Once signs are allowed, $-2^{31} / -1$ does overflow. I would also ask whether only the final result must fit, because then a step in the middle may legally exceed the range.
3. **Rounding down:** The signed `term` would give wrong answers. For `0-7/2`, the grammar means $0 - \lfloor 3.5 \rfloor = -3$, but dividing -7 by 2 and rounding down gives -4. I would keep the term unsigned and store its sign separately. The sign is applied when the term moves into `total`.
4. **Error messages:** I would have the scanner return the position with each token. The error would then carry the position, the character found and what was expected, such as "position 5: expected a number, found `*`". The parser is always in one of two states, so the expected kind is known.
5. **Variables and millions of rows:** I would parse once into postfix form or a tree and reuse it, because parsing per row repeats the same work. For numeric columns, I would apply each operator to a whole column at a time. I would agree on what a zero divisor does in one row, since one bad row should probably not stop the batch.
6. **`eval`:** It runs arbitrary Python code, so untrusted text could read files or run commands. Its rules also differ here. Python's `/` returns a float, and `**` and `//` would be accepted.
7. **Testing:** I would cover each operator pair, equal operators in a row, spaces at both ends, a single number, zero divisors and each kind of invalid input. Then I would run seeded random expressions against a slow evaluator that splits at the last `+` or `-`, and then at the last `*` or `/`. Random short strings also check that exactly the valid shapes are accepted.

**Pitfalls:**

- The last number has no operator after it, so code that acts only on operators forgets it.
- In Python, `-7 // 2` is -4, but the answer here needs -3.
- `int(a / b)` goes through a float. The source's solution uses it, and it is safe under the 32-bit promise. When $a/b$ is not an integer, its relative distance to the next integer is at least $1/|a| \ge 2^{-31}$, and the rounding error of a float is only about $2^{-53}$. It can lose digits once values pass $2^{53}$, so integer division is the better habit.
- Computing `b * c` before `a / b` changes the result, because `7/2*2` is 6 and not 7.
- Deleting all spaces first turns the invalid `1 2` into 12.
- `str.isdigit` accepts characters such as `²`, and `int("²")` then fails.

**How to say it in the interview:**

1. "I will confirm the grammar first: non-negative integers, four operators, spaces, no parentheses, and division toward zero."
2. "The direct way collapses all multiplications and then all additions. It rescans the list, so it is quadratic."
3. "A plus or minus tells me that the previous term is finished. So I only need the sum of finished terms and the current term."
4. "I read each number and fold it in with the operator before it. I start with zero and a pretend plus, and the answer is `total + term`."
5. "The editor may not run code, so I will trace `1-2*9/4` by hand. I get 1 and -18, then -4, and the result is -3."
6. "This is linear time and constant extra space. With parentheses, I would save this small state on a stack at each open parenthesis."
