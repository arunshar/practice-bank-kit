# m009: solution

**Clarifying questions:**

- Does the input have parentheses or unary signs? The reports describe forms with and without parentheses.
- Does division truncate toward zero, or is it real division? The reports disagree.
- Can the input be invalid? If it can, should I return `None`, raise an error or print a message?
- Is a division by zero possible, and is `1 2` an error?
- How large can the numbers and partial values get?

**Brute force:** Find the last `+` or `-`, evaluate both sides, and combine them. When there is none, split at the last `*` or `/`. The last operator of the lowest precedence is the one that runs last, so the split is correct. Each split scans its text again, so a chain of $n$ operators costs $O(n^2)$ time. The recursion depth is $O(n)$, which passes Python's default limit of 1000 on long input. The tests use this method as their reference.

**Optimal approach:** A sum of products needs only two saved values during one scan.

1. `finished` is the sum of all terms that no later character can change.
2. `term` is the signed product that is still open. A later `*` or `/` may still change it.
3. A number after `*` or `/` updates `term` at once. This gives multiplication and division their higher precedence.
4. A number after `+` or `-` closes the old term. The code adds `term` to `finished` and starts a new term with the right sign.
5. A flag records whether a number or an operator must come next. Every invalid order fails this check, and the input may not end while a number is expected.

The answer is `finished + term`. The common version keeps all terms on a stack and sums them at the end. Only the top of that stack ever changes, so the rest can be folded into one sum.

**Why it is optimal:** Take the valid input `1+1+...+1`. An algorithm that skips one digit returns the same answer when that digit becomes 2, and one of the two answers is wrong. So every correct algorithm must read a number of characters proportional to $n$ on this input. The scan takes $O(n)$ time, which matches that bound.

**Complexity:** The base form takes $O(n)$ time and $O(1)$ extra space, because the constraints keep every value within 32 bits. The variants differ as follows.

| Function | Time | Extra space |
|---|---|---|
| `calculate` | $O(n)$ | $O(1)$ |
| `evaluate_line` | $O(n)$ arithmetic steps | $O(1)$ numbers, which can grow to $O(n)$ digits |
| `calculate_with_parentheses` | $O(n)$ arithmetic steps | $O(n)$ |
| `calculate_with_power` | $O(n)$ operator steps | $O(n)$ |
| `evaluate_with_operators` | $O(n)$ operator steps | $O(n)$ |

Exact fractions can grow with the input, so one arithmetic step in `evaluate_line` can cost more than constant time.

**Variants:**

- **Strict line with real division:** The same scan runs with a different division function. I use `Fraction`, so `1/3*3` is exactly 1. The solution shown by the source uses floats and treats a value within $10^{-12}$ of an integer as whole. Floats would print 9007199254740993 as 9007199254740992, and exact fractions avoid that error. The printed decimals can also differ, because the source prints the default float text and this bank prints at most 12 places.
- **Parentheses and unary minus:** Keep one stack of values and one stack of waiting operators. Before a new operator is pushed, run every waiting operator that binds tighter, and also those of equal precedence that group from the left. An opening parenthesis blocks this process. A closing parenthesis runs everything back to its opening one. The method is known as the shunting-yard algorithm, and it uses no recursion. A test covers 49000 nested parentheses.
- **Exponent:** `^` gets a higher precedence and groups from the right, so an equal operator on the stack waits. This gives $2^{3^2} = 512$.
- **Changed evaluation order:** Only the precedence table changes. The scan stays the same.

**Follow-ups:**

1. **Support `^`:** Add one table row with precedence 4 and right grouping. Then settle three rules with the interviewer. I choose $-2^2 = -4$, I reject negative exponents, and I limit the size because `9^9^9` has more than 369 million digits.
2. **Support a double minus:** The flag from the base solution already tells the two meanings apart. A minus is unary when a number is expected, and it is binary otherwise. Each unary minus goes on the operator stack as its own symbol, so `1--2` is 3 and `--5` is 5.
3. **Support custom operators:** Pass a table from symbol to precedence, function and grouping direction. The loop reads only the table, so a new operator needs no new branch. I validate the symbols first, because a digit or a parenthesis as an operator would make the text ambiguous. A multi-character symbol would need a tokenizer that tries the longest match first.
4. **Explain precedence:** Trace `10/2+1*3+5`. The open term goes from 10 to 5. The `+` moves 5 into the finished sum and opens 1, and `*3` makes that term 3. The next `+` makes the sum 8 and opens 5. The result is 13. Say the invariant before the code: the value so far equals `finished + term`.

**Pitfalls:**

- Python's `//` rounds down, so `-7 // 2` is -4. Divide the absolute values and then set the sign.
- `int(a / b)` goes through a float. It is exact for 32-bit values, but it can be wrong for larger integers.
- The signed term is safe only because truncation treats $-x$ and $x$ the same way. With floor division, `1-7/2` would need the sign applied after the division.
- A loop that acts only on operators forgets the last number.
- A number must grow digit by digit until the first character that is not a digit.
- `str.isdigit` accepts characters such as a superscript two and Arabic-Indic digits. The code compares against the ten ASCII digits.
- Deleting all spaces first turns `1 2` into 12 and hides an invalid input.
- Python refuses to convert an integer above 4300 digits with `str` by default. The output code goes through `Decimal`, which has no such limit.
- In C++ or Java, use a 64-bit type unless the 32-bit promise on partial values is explicit.

**How to say it in the interview:**

1. "I will first confirm three rules: truncating division, no parentheses, and what to do with invalid input."
2. "The expression is a sum of products, so I keep a finished sum and one open term."
3. "Multiplication and division change the open term at once. Plus and minus close it and start a new one, and that is how precedence works."
4. "A flag says whether I expect a number or an operator, which catches `1++2`, a leading operator and a trailing operator."
5. "I will trace `10/2+1*3+5` and get 13, and then I will test one number, spaces and a division by zero. The time is linear and the extra space is constant."
6. "If you want parentheses, unary minus or powers, I will move to an operator stack with a precedence table."

**Round shape and practice plan:** The E6 candidate described about 25 minutes of behavioral and project talk, two short coding tasks, and about 10 minutes of questions at the end. The second task was a binary search similar to LeetCode 33. Coding time is short in such a round, so plan time to explain the code. The guide suggests writing the version without parentheses from memory in less than 10 minutes, and then adding parentheses.
