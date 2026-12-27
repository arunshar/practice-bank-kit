# w022 solution: Expression from three numbers that hits a target

**Clarifying questions:**

1. Must I use every number exactly once? I assume yes.
2. Must the numbers stay in the given order? I assume yes, and I offer the free-order version next.
3. Are two equal inputs separate numbers? I assume yes.
4. Are the inputs integers, and is the comparison exact? I assume yes to both.
5. Can a minus sign stand in front of a number or a group? I assume no, so minus only joins two operands.
6. Do you want any one expression, or all of them? I assume any one, and `None` when there is none.

**Brute force:** Write out every expression and evaluate it. Three numbers in a fixed order have two shapes, `(a op b) op c` and `a op (b op c)`. Two operator positions give $3^2 = 9$ choices, so there are 18 expressions. Free order multiplies this by $3! = 6$, which gives 108.

For $n$ numbers in a fixed order, the number of shapes is the Catalan number $C_{n-1}$, so the count is $E(n) = C_{n-1} \cdot 3^{n-1}$. This grows like $12^n / n^{1.5}$. The brute force takes $O(n \cdot E(n))$ time, because each expression has length $O(n)$. For exactly three numbers, listing the 18 expressions is a fine answer.

**Optimal approach:** Every expression has a last operator. It splits the numbers into a left range and a right range, and each side is a smaller copy of the same problem.

The key insight is that only the value of a side matters to the rest of the expression. If a range can make 6 in five ways, one of those ways is enough. The steps are as follows.

1. For each range, keep a dictionary from a reachable value to one expression for it. A single number reaches only itself.
2. Fill the ranges from short to long. For each split, combine every left value with every right value under the three operators.
3. Do not list all values of the full range. For each left value $x$, compute the right value that the target needs and look it up. The needed value is $t - x$ for addition and $x - t$ for subtraction. For multiplication it is $t / x$ when $x \neq 0$ divides $t$.
4. Handle $x = 0$ separately. The product is 0 for every right value, so it works exactly when $t = 0$.

For `[1, 2, 3]` and target 9, the split after 1 fails. The next split has left values $\{3, -1, 2\}$ and right value 3. With $x = 3$, multiplication needs $9 / 3 = 3$, which is present. The answer is `(1 + 2) * 3`.

**Why it is optimal:** The method is correct by induction on the range length. Every expression has one last operator, the loop tries every split, and each side's table holds every value that the side can reach.

For three numbers the work is constant, so no method is better by more than a constant factor. For general $n$, I can show a limit on this family of methods only. Take the numbers $1, 3, 9, \dots, 3^{n-1}$ and use only plus and minus from left to right. The $2^{n-1}$ sign choices give $2^{n-1}$ different values, because sums of signed powers of three are unique. Any method that lists every reachable value therefore needs exponential time on this input. I do not claim that every possible algorithm does.

**Complexity:**

- Fixed order: a range of length $L$ has at most $E(L)$ values. The longest stored ranges have length $n-1$, so there are $O(E(n-1))$ dictionary operations. Building strings adds a factor of $O(n)$, so time is $O(n \cdot E(n-1))$ and space is $O(n \cdot E(n-1))$.
- The lookup in the last step avoids the full range, whose bound $E(n)$ is almost 12 times $E(n-1)$ for large $n$.
- Free order: $F(k) = k! \cdot E(k)$ bounds the number of expressions on $k$ chosen numbers. There are $O(n \cdot F(n-1))$ dictionary operations, with the same $O(n)$ factor for strings.
- These are upper bounds. Repeated values usually make the real tables smaller.
- These counts treat each integer operation as one step. Products can grow long, so very large inputs cost more.

I timed both functions with distinct primes between 100 and 1,000 and an unreachable target. In one local run, fixed order took about 0.1 seconds for 9 numbers, and free order took about 0.3 seconds for 7 numbers.

**Variants:**

- **Fixed order:** `find_expression` implements the range table above.
- **Free order:** `find_expression_any_order` replaces ranges with subsets. Each group of numbers is split into two non-empty parts in every way. Each split is seen twice with its sides swapped, so both `x - y` and `y - x` are tried. The table key is the sorted tuple of values, so `[4, 1, 4, 1]` solves the group `(1, 4)` once.
- **Pick two and combine:** The source suggests this method for free order. It replaces any two values with their result and recurses until one value is left. It is shorter to code and it is correct, but it reaches the same state through many merge orders. The tests use it as the brute force. If you code it, store each visited state as a sorted tuple.

**Follow-ups:**

1. **From three numbers to $n$:** The code already accepts any $n \ge 1$. The recursion on the last operator does not depend on $n$. The loop is bottom-up, so it does not use the call stack.
2. **Complexity and repeated work:** State the Catalan count times $3^{n-1}$ first. Then name three savings. Each range is solved once, each value in a range keeps one expression, and the last step uses a lookup. To save memory, store the split, the operator and the two operand values instead of a string, and build one string at the end.
3. **Numbers that are not integers:** Use exact fractions when the inputs are decimals or ratios. With `Fraction`, the multiplication lookup uses `t / x` for any nonzero `x`, and the remainder test goes away. With floats, equal values can differ by rounding, so dictionary keys and exact lookups are not safe. I would then compare the final value with a stated tolerance and accept that close values may not merge.

**Pitfalls:**

- Subtraction depends on grouping and on order. `10 - (4 - 3)` is 9, and `(10 - 4) - 3` is 3.
- A product lookup with $x = 0$ must not divide by zero, and it must still find a target of 0.
- Integer division rounds, so check the remainder before the lookup.
- Do not discard negative or large intermediate values. A later operator can bring them back to the target.
- Reusing one stored value for two positions breaks the rule that each number is used once. Ranges and subsets prevent this.
- Without parentheses around each combined part, `1 + 2` times 3 would print as `1 + 2 * 3`, which equals 7.
- The source advises drilling the $n$-number version with repeated inputs, negative intermediate values and unreachable targets. `[2, 5, 5, 2]` with target $-9$ is `(2 - 5) * (5 - 2)`. `[2, 2, 2, 2]` cannot reach 100 in any order, because its largest value is $2 \cdot 2 \cdot 2 \cdot 2 = 16$.
- A test should evaluate the returned text and check which numbers it uses. Comparing it with one fixed string rejects other correct answers.

**How to say it in the interview:** The source advises you to state the rules on number use, order and precision within the first two minutes.

1. "I will first confirm that each number is used once, that the order is fixed, and that we compare integers exactly."
2. "With three numbers there are two groupings and nine operator choices, so 18 expressions. I could list them, but I will write it so that it extends to $n$."
3. "Every expression has a last operator that splits the range in two. For each range I keep one expression per reachable value."
4. "For the full range I only need the target, so for each left value I look up the right value that completes it. Zero needs its own case."
5. "I will test a case that needs parentheses, a negative intermediate value, repeated numbers, a zero and an unreachable target."
6. "The bound is Catalan times a power of three, so this is exponential in $n$. If the order is free, I switch from ranges to subsets and use the same combine step."
