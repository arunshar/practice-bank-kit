# a095: Postfix notation calculator, solution

The source gives only a two-sentence summary and the tags "stack" and "parsing". It shows no examples, so there is no source example to check. The grammar below is the one from the Assumptions in `question.md`.

**Clarifying questions:**

1. Which operators exist? I assume `+`, `-`, `*` and `/`, and each takes two values.
2. Does the input arrive as a string or as a token list, and what separates the tokens? I assume a string with whitespace between tokens.
3. How does integer division round for negative results? I assume toward zero, so `-7 2 /` is -3.
4. Can a number be negative, and is there a separate negation operator? I assume that `-7` is a number and that there is no negation operator.
5. What should happen for an unknown token, too few values, leftover values, empty input or a zero divisor? I raise an error for each one.
6. Can the values overflow a fixed-width integer? I assume that the result must be exact.

**Brute force:** Scan the tokens for the first operator. The two items before it must be numbers, so replace the three items with their result and scan again from the start. There are up to $(n-1)/2$ replacements for $n$ tokens. Each one costs $O(n)$ for the scan and the list shift, so the time is $O(n^2)$. The space is $O(n)$ for the working list. The tests use this version as the check.

**Optimal approach:** The brute force scans the same numbers again after every replacement. The key insight is that an operator needs only the two most recent unused values. "Most recent first" is the order that a stack gives.

1. Read the tokens from left to right.
2. Push a number on the stack.
3. For an operator, check that the stack holds at least two values. Pop the right operand first, then the left operand, and push the result.
4. At the end, the stack must hold exactly one value, which is the answer.

This works because of one invariant: after each token, the stack holds the values of the finished subexpressions that no operator has used yet, in reading order. A number adds one finished subexpression. An operator joins the last two into one. So the invariant holds after every token.

Here is a trace of `5 1 2 + 4 * + 3 -`.

| Token | Stack after the token |
|---|---|
| `5` | 5 |
| `1` | 5, 1 |
| `2` | 5, 1, 2 |
| `+` | 5, 3 |
| `4` | 5, 3, 4 |
| `*` | 5, 12 |
| `+` | 17 |
| `3` | 17, 3 |
| `-` | 14 |

**Why it is optimal:** Consider valid expressions that only add numbers. Changing any one number changes the sum, so a correct algorithm must read every number. There are $(n+1)/2$ numbers among $n$ tokens, so any correct algorithm needs $\Omega(n)$ time in the worst case. The stack method meets that bound. I do not claim a matching lower bound on space.

**Complexity:** Let $n$ be the number of tokens and $d$ be the largest number of values that wait at once. The time is $O(n)$ arithmetic operations, because each token causes at most one push and two pops. The stack takes $O(d)$ space, and $d \le (n+1)/2$ for a valid expression. The function `evaluate_postfix` also splits the string first. If the string has $L$ characters, this adds $O(L)$ time and $O(L)$ space. These bounds count one arithmetic operation as constant time. That is true for fixed-width integers, but Python's large integers cost more as they grow.

**Variants:**

1. **Token list and rounding rule:** Python's `//` rounds down, so truncation divides the absolute values and then restores the sign. C++ and Java truncate by default. The two rules agree unless the exact quotient is negative and not whole.
2. **Exact division:** The stack holds `Fraction` values and the loop is the same. Numerators and denominators can grow with the length of the expression.
3. **New operators:** A table maps each name to an operand count $k$ and a function. The loop takes the last $k$ values in reading order. The table check rejects $k = 0$, because `stack[-0:]` is the whole list in Python. An operator with $k$ operands costs $O(k)$ plus its function, and all operand copies together cost at most $O(n)$. That holds because each token pushes one value, and each value is taken at most once.
4. **Interactive calculator:** The stack becomes the state of an object. `enter` computes the result before it changes the stack, so a zero divisor leaves both operands in place. Each `enter` costs one arithmetic operation.
5. **Ordinary notation:** The shunting-yard method keeps a second kind of stack, which holds operators that are waiting for their right operand. A new operator first writes out every waiting operator that binds at least as tightly, back to the nearest open parenthesis. A closing parenthesis writes out everything back to its match. A flag records whether a value must come next, and it rejects inputs such as `1 + * 2` and `2 ( 3 )`. Each token is pushed and popped at most once, so the time and space are $O(n)$.

**Follow-ups:**

1. **Negative number or subtraction:** In this grammar, the token decides. A minus sign joined to digits is part of a number, and a lone minus sign is a subtraction. So `5 -3 -` is $5 - (-3) = 8$. For negating a computed value, I would add a separate name such as `neg`, because a lone `-` with two meanings is ambiguous in postfix. For example, `5 3 -` could mean $5 - 3$, or it could leave 5 and $-3$ as two values.
2. **Signed 32-bit values:** I would ask whether overflow is an error, wraps around or saturates. In C++ or Java, I would compute each step in 64 bits and check the range before pushing. The product of two 32-bit values fits in 64 bits. Division has one overflow case, which is $-2^{31} / -1 = 2^{31}$. The literals need the same range check.
3. **Useful errors:** The code reports the position of the token and what was missing. A product would also keep character offsets, so the editor can mark the token. I would use separate error types for a bad token, too few values and leftover values, because a caller may handle them differently.
4. **A stream that does not fit in memory:** The method reads each token once, so it can read from a generator. `evaluate_tokens` already accepts an iterator. Memory then depends on $d$, the number of waiting values, and not on the length. An expression such as `1 1 + 1 + 1 +` never needs more than two values. If $d$ is also too large, the bottom of the stack can move to disk in blocks, because only the top is active.
5. **Variables and many inputs:** Parse and validate once, and store a compact list of instructions. The stack depth at each step does not depend on the values, so validation and the stack size can be fixed in advance. Then run each instruction on a whole batch of inputs with array operations. Shared subexpressions can be computed once if the profile shows that they matter. A division by zero must be reported for its own row, so that one bad row does not stop the batch.
6. **Testing:** I would test each error, operand order for `-` and `/`, all four sign combinations for division and a single number. Then I would generate random expression trees, write each one as postfix, and compare against a direct evaluation of the tree. Random token mixes check that the invalid inputs fail in the same way as the brute force. Long inputs check that there is no recursion limit.

**Pitfalls:**

- The first pop is the right operand. Swapping the two breaks `-` and `/`, while `+` and `*` still pass.
- `int(a / b)` uses floating point and loses digits for large values. `a // b` rounds down, so `-7 // 2` is -4.
- A check such as `token.isdigit()` rejects `-7` and accepts characters such as a superscript two. The code compares against the ten ASCII digits.
- `int(token)` in a try block accepts `+5` and `1_000`, which this grammar rejects.
- Returning the top value without checking the stack size hides the error in `1 2`.
- Testing for "starts with a minus sign" before checking the length treats the operator `-` as a number.
- A recursive evaluator can hit Python's default recursion limit of 1000 on a long expression.

**How to say it in the interview:**

1. "Postfix puts the operator after its operands. Before I code, I want to agree on the operators, the rounding of division, negative numbers and invalid input."
2. "A simple method keeps replacing the first number, number, operator group. It rescans the list, so it takes quadratic time."
3. "An operator only needs the two most recent unused values, so I will keep the unused values on a stack and read the tokens once."
4. "I will write the number check first, then the loop. The first pop is the right operand, and I will say that aloud because subtraction and division depend on it."
5. "Now I will trace `5 1 2 + 4 * + 3 -` by hand and get 14. Then I will check `-7 2 /`, `1 +`, `1 2` and `4 0 /`."
6. "The time is linear in the number of tokens, and the space is the largest number of waiting values. If we have time, I can add new operators through a table or accept ordinary notation."
