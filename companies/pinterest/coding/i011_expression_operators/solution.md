# i011 solution: Insert operators between numbers to hit a target

**Clarifying questions:**

- Does evaluation go strictly left to right, or does `*` bind tighter? This choice changes the state, so ask it first.
- Is the input a digit string or a list of whole numbers?
- May digits join into one operand, and may an operand start with zero?
- Which operators are allowed? The list form uses only `+` and `*`.
- What should empty input return, and may list items be zero or negative?
- How long is the input, and how large can the values get?

**Brute force:** Fill each of the $n-1$ gaps with one of four choices, build the full text, and evaluate it from scratch. There are $4^{n-1}$ texts and each one costs $O(n)$, so the total is $O(n \cdot 4^n)$ time. The test file uses this method as its reference.

**Optimal approach:** Build the expression from left to right with backtracking, and carry its value along. Two texts that share a prefix then share the work for that prefix.

At position `start`, try every operand `num[start:end+1]`, and stop extending it when it begins with `0`. For each operand, try the three operators.

Under the left-to-right rule, the running value is the only number needed. A new operand $x$ turns the value $v$ into $v+x$, $v-x$ or $v \cdot x$. No earlier operand can matter again.

The pieces sit in one shared token list. The code pushes a piece, recurses and pops it. It joins the list into a string only when the value matches.

**Why it is optimal:** The output alone can be exponential. For `num` made of $n$ zeros and target 0, digits cannot join, and every choice of operators gives 0. The answer then has $3^{n-1}$ expressions with $2n-1$ characters each, so any algorithm that lists them needs $\Omega(n \cdot 3^n)$ time. The search visits $O(4^n)$ nodes, so a gap remains between this lower bound and the upper bound. I do not claim that $4^n$ is the best possible.

**Complexity:** Here $K$ is the number of matches, and arithmetic is treated as constant time.

| Version | Time | Extra space | Output |
|---|---|---|---|
| Digit string, either rule | $O(4^n + nK)$ | $O(n)$ | $O(nK)$ |
| Number list, yes or no | $O(\min(2^n,\ n(\lvert T\rvert + S)))$ | $O(\min(2^n,\ \lvert T\rvert + S))$ | one boolean |
| Number list, all expressions | $O(2^n + nK)$ | $O(n)$ | $O(nK)$ |

A prefix of $i$ digits has at most $4^{i-1}$ partial expressions, and the sum over all $i$ is $O(4^n)$. Copying an operand costs its length, but long operands are rare enough that the average cost per node is constant. In the list rows, $T$ is the target and $S$ is the sum of the absolute values of the numbers. The $O(nK)$ terms assume that each number has a bounded printed length.

**Variants:**

1. **Normal precedence on a digit string:** Keep `total` and `last_term`, where `last_term` is the final signed product inside `total`. Adding $x$ gives $(total + x,\ x)$. Subtracting gives $(total - x,\ -x)$. Multiplying gives $(total - last + last \cdot x,\ last \cdot x)$, because the last term must come out before it is multiplied. For `2+3*2`, the state after `2+3` is $(5, 3)$, and the next step gives $5 - 3 + 6 = 8$.

2. **Number list, yes or no:** The direct answer is a depth-first search that starts with the first number and branches into `+` and `*`. It takes $O(2^n)$ time and $O(n)$ stack, and it is a good first version to say aloud. The code works backward from the target instead. If the whole expression must equal $v$ and the last number is $x$, then the part before it must equal $v - x$ after a `+`. It must equal $v / x$ after a `*`, which needs $x \ne 0$ and $x$ dividing $v$. If $x = 0$ and $v = 0$, every prefix works, so the answer is yes at once. The code keeps the set of needed values, so equal values are handled once. At the end, it checks whether the first number is in the set.

   This set stays small when the numbers are small. A step changes $v$ to $v - x$ or to $v / x$, so its absolute value grows by at most $\lvert x\rvert$. Every needed value is an integer with absolute value at most $\lvert T\rvert + S$. That gives the second bound in the table. The cost is memory, because the plain search needs only $O(n)$ space.

3. **Number list, all expressions:** Use the same pair `(total, last_term)` as Variant 1, with only the `+` and `*` steps and with no joining. Keep this function separate from the boolean one, because the two use different evaluation rules. A target can pass one and fail the other, as `[2, 3, 2]` with target 10 shows.

**All fillings of `"123"`:** The source suggests checking these by hand under both rules. Only two of the sixteen differ.

| Expression | Left to right | Precedence |
|---|---|---|
| `123` | 123 | 123 |
| `12+3`, `12-3`, `12*3` | 15, 9, 36 | 15, 9, 36 |
| `1+23`, `1-23`, `1*23` | 24, -22, 23 | 24, -22, 23 |
| `1+2+3`, `1+2-3` | 6, 0 | 6, 0 |
| `1+2*3` | 9 | 7 |
| `1-2+3`, `1-2-3` | 2, -4 | 2, -4 |
| `1-2*3` | -3 | -5 |
| `1*2+3`, `1*2-3`, `1*2*3` | 5, -1, 6 | 5, -1, 6 |

**Follow-ups:**

1. **Costs:** Each gap in a digit string has four choices, so the search visits $O(4^n)$ nodes. Each gap in a number list has two choices, so there are $2^{n-1}$ assignments. Strings are joined only for matches, which adds $O(nK)$. The stack and the token list take $O(n)$ space beyond the output.
2. **Stopping early:** Passing the target is not a safe reason to stop. A later zero can bring the value back to 0, as in `9*9*0`. A later minus sign or a negative number can lower it too. A bound is safe only when it covers every value that the remaining input can still produce. For a list of numbers that are all at least 1, neither `+` nor `*` lowers the value, so stopping above the target is correct there.
3. **Extra state:** The precedence version must remember the last signed product. A later `*` changes that product and leaves the earlier terms alone. The left-to-right version multiplies the whole running value, so it needs nothing else.
4. **A thousand small numbers:** The plain search is too slow in the worst case, and a recursive one also reaches Python's default recursion limit of 1000. The backward set uses a loop. Its size is bounded by the target and the sum of the numbers, so the test with 1500 ones finishes quickly. Listing all expressions has no such rescue, because the list itself can be exponential.
5. **Fixed-width integers:** A ten-digit operand can exceed 32 bits, and products can exceed 64 bits. Use 64-bit values with overflow checks, or agree on bounds with the interviewer. Python integers are exact.

**Pitfalls:**

- Coding before the evaluation rule is settled gives a correct answer to the wrong question.
- Rejecting every operand that starts with `0` is wrong, because `0` alone is legal.
- The first operand has no operator before it. Treating it like the others produces texts such as `+1+2`.
- In the precedence version, a minus step must store $-x$ as the last term. Otherwise `1-2*3` gets the wrong value.
- The value must be compared with the target only after all input is used.
- In the backward method, division by zero needs its own case, and the divisibility check must be exact.
- The recursive functions go at most one level per operand. Inputs long enough to reach the recursion limit are already far too large to enumerate.

**Practice plan:** The time budgets come from the source.

- Write the left-to-right version for a digit string, with the zero check, in 20 minutes.
- Write the precedence version separately, and explain aloud why it needs one more number.
- Write both number-list functions in another 20 minutes.
- For short lists, compare both functions with a separate evaluator over all operator choices. Include one number, zeros, a target that cannot be reached, and negative numbers if they are allowed.

**How to say it in the interview:**

1. "First I want to confirm the evaluation rule. Is `2+3*2` equal to 10 or 8?" Then ask about joining digits, leading zeros and empty input.
2. "Each gap has four choices, so brute force builds $4^{n-1}$ strings and evaluates each one. I will carry the value along so that shared prefixes are computed once."
3. "For left to right, my state is the position, the value and the tokens. I extend the operand digit by digit and stop if it starts with zero."
4. Code it, then trace `"123"` with target 6 and `"105"` with target 5.
5. "For normal precedence I add one variable, the last signed product. A multiply takes it out of the total and puts the new product back."
6. "The time is $O(4^n + nK)$ with $O(n)$ extra space. For the list version that returns every expression it is $O(2^n + nK)$, and for the yes or no form I can work backward from the target with a set when the numbers are small."
