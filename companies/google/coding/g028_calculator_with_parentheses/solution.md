# g028: Calculator with parentheses (solution)

## Clarifying questions

**Clarifying questions:**

1. Which operators can appear? I will assume `+`, `-`, `*`, `/` and round brackets.
2. Can a minus sign be unary, as in `-(2+3)` or `2*-3`? I will assume yes.
3. Are literals integers only, and how should division round? I will assume integers and truncation toward zero.
4. Can I assume the input is well formed, or should I report errors? I will validate anyway, because it costs only a flag.
5. How long can the string be, and how deep can the brackets nest? Deep nesting rules out a recursive parser in Python.
6. Is a built-in evaluator allowed? I will assume no.

## Brute force

**Brute force:** Find the innermost bracket pair, evaluate the flat expression inside it, and splice the value back into the string. Repeat until no brackets remain, and then evaluate the last flat string. A flat segment takes two scans, the first for `*` and `/` and the second for `+` and `-`. Each splice rebuilds a string of length up to $n$, and there can be about $n/2$ bracket pairs, so the cost is $O(n^2)$ time and $O(n)$ space. The test file uses this method as its brute-force reference.

## Optimal approach

**Optimal approach:** Read the string once from left to right and keep a stack of signed terms for the current bracket level. The value of a level is the sum of its terms.

The code tracks the operator that is waiting for its right operand. When an operand finishes, the code folds it into the stack. A pending `+` pushes the operand, and a pending `-` pushes its negative. A pending `*` or `/` changes the last term in place, so multiplication and division happen before the terms are added. That one rule gives the correct precedence with no second pass.

An opening bracket saves the outer state (its stack, its pending operator and any pending unary sign) on a frame stack and starts a fresh level. A closing bracket sums the inner stack, restores the outer state, and treats the sum as a finished operand. Because the frames live on an explicit list, the code never recurses, so a depth of 100,000 works.

**Key insight:** Addition and subtraction can wait until the end of a level, but multiplication and division must bind to the term just before them. Storing signed terms and editing only the last term captures exactly that difference.

Unary signs use a flag called `expect_operand`. It is true at the start, after `(`, and after an operator. A `-` that appears while the flag is true flips a pending sign, which applies to the next number or bracket. The same flag also catches errors, such as an operator with no left operand or a string that ends with an operator.

The extended variants use a separate recursive-descent parser in `evaluate()`. Its grammar has one function per precedence level, which makes new operators easy to add.

## Why it is optimal

**Why it is optimal:** Every character can change the answer. Changing one digit, one operator or one bracket changes the value, so any correct algorithm must read all $n$ characters. That gives a lower bound of $\Omega(n)$ time, and the single pass meets it. For space, consider an input that starts `1-(1+(1-(...`, where each new level is opened by either a plus or a minus. The value of a term that follows a closing bracket depends on the signs of the levels that are still open. A single left-to-right pass must therefore remember $\Theta(n)$ pending signs in the worst case.

## Complexity

**Complexity:** The time is $O(n)$ for a string of length $n$. Each character is handled once, and each term is pushed and summed once. The space is $O(n)$ in the worst case for the term stacks and the frame stack. Python integers grow as needed, so arithmetic on huge results costs more than $O(1)$ per step, and this is the usual caveat for big numbers.

## Variants

**Variants:**

1. **Add and subtract only:** The base `calculate()` handles it directly. A lighter version keeps only a running total, a sign and a stack of (total, sign) pairs for brackets, which drops the term stack.
2. **No brackets:** The base code handles it, and the frame stack simply stays empty. Interviewers often ask for $O(1)$ extra space here. Keep two numbers, the sum of finished terms and the last term, instead of a full stack, because only the last term can still change.
3. **Full calculator:** This is the base problem.
4. **Exponent operator:** Add a precedence level above `*` and `/`. In `evaluate()`, `power := atom ('^' unary)?` calls itself through `unary` for the exponent, which makes `^` group from right to left. Placing `unary` above `power` makes `-2^2` equal $-4$, which matches the usual mathematical convention.
5. **Variables:** The tokenizer reads names, and `atom` looks each name up in a dictionary. An unknown name raises `KeyError`.
6. **Exact arithmetic:** Use `fractions.Fraction` for every value and real division in place of truncation. Decimal literals such as `1.5` convert exactly through `Fraction("1.5")`. Floats would give rounding errors such as `0.1+0.2` not equal to `0.3`.

## Follow-ups

**Follow-ups:**

1. **Better than linear time:** This is not possible for a single evaluation, because every character matters, as the lower bound shows. If many evaluations share one expression, parse it once and reuse the result (see follow-up 6).
2. **Invalid input:** Track `expect_operand` and the frame depth. An operator other than unary `-` or `+` while an operand is expected is an error. A `)` while an operand is expected, a `)` with no open frame, an unclosed `(` at the end, two numbers separated by a space, and an operand directly before `(` are all errors. A production version would also report the character position.
3. **Very deep nesting:** A recursive parser in Python hits the default recursion limit of about 1,000 frames. The base solution keeps its frames in a list, so its depth is limited only by memory. The shunting-yard conversion in `to_rpn()` is also iterative. Raising the recursion limit is a fragile fix, because it can crash the interpreter with a C stack overflow.
4. **Division by zero:** Check the divisor before dividing and raise `ZeroDivisionError`. Agree with the interviewer whether the function should raise, return an error value, or return a special result.
5. **New operators without a rewrite:** Use a precedence table. The shunting-yard algorithm and precedence climbing both read the precedence and associativity of each operator from a table, so a new binary operator needs one table entry and one line of evaluation code.
6. **Many evaluations with different variables:** Parse once into reverse Polish notation or an expression tree, then evaluate that structure for each set of values. `compile_expression()` does this, and each later call costs $O(m)$ for $m$ tokens with no parsing. Constant folding can also precompute every subtree that has no variables.

## Pitfalls

**Pitfalls:**

1. Python's `//` rounds toward negative infinity, so `-7 // 2` is $-4$. The question usually expects $-3$, so write a truncating helper.
2. The last number has no operator after it. Remember to fold it in after the loop.
3. Spaces must not end a number by accident, and `"1 2"` must not silently become `12`.
4. Unary minus before a bracket, as in `-(2+3)`, must apply to the whole bracket value. Saving the pending sign in the frame handles this.
5. Equal-precedence operators group from left to right, so `10-3-2` is $5$ and `100/10/5` is $2$.
6. A closing bracket must restore the outer pending operator. Forgetting to restore it makes `2*(3+4)` come out as `2+7`.
7. Multi-digit numbers need `num = num*10 + digit`, and the value resets after each operator.
8. A recursive solution passes small tests and then fails on deep nesting in Python.

## How to say it in the interview

**How to say it in the interview:**

1. "I will confirm the operators, unary minus, integer division rounding, and whether I should validate the input. I am assuming truncation toward zero and no `eval`."
2. "The brute force reduces the innermost bracket again and again, and that costs $O(n^2)$. I can do one pass in $O(n)$ instead."
3. "I keep a stack of signed terms per bracket level. A plus or minus pushes a new term, and a times or divide edits the last term, so precedence comes for free. The level's value is the sum of its terms."
4. "An opening bracket saves the outer stack, the pending operator and the pending sign, and a closing bracket sums the inner level and hands the sum back as an operand. I keep the frames in a list, so deep nesting cannot overflow the call stack."
5. "I will trace `2*(5+5*2)/3+(6/2+8)` to show the stacks, and then test unary minus, truncation with negatives, and a trailing number."
6. "For extensions such as powers, variables or exact fractions, I would switch to a precedence-climbing parser with one function per level, or a shunting-yard table, and I would compile the expression once if it is evaluated many times."

## Note on the source

The report gave only a one-line prompt and no examples. The examples in `question.md` are standard cases chosen to cover precedence, nesting, unary minus and truncation, so none of them conflicts with the report.
