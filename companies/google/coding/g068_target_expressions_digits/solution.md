# g068 solution: Target expressions from ordered digits

## Clarifying questions

**Clarifying questions:**

1. Must every digit be used, and must the order stay fixed? (Assume yes for the base problem.)
2. May neighboring digits join into a multi-digit number? (Assume no, and treat it as a variant.)
3. Which operators are allowed? Is there subtraction or division? (Assume only `+` and `*`.)
4. Do `(2 + 3) + 4` and `2 + (3 + 4)` count as one answer or two? (Assume one, judged by the minimal-parentheses string.)
5. Should I return the strings, a count, or a yes or no answer? In what format and order?
6. How large can N get? The answer list can be exponential, so this decides whether we enumerate or only count.

## Brute force

**Brute force:** Enumerate every full binary tree over the N digits, label each internal node with `+` or `*`, and evaluate each tree. Print each matching tree in minimal-parentheses form and put the strings in a set to remove duplicates. There are $C_{N-1} \cdot 2^{N-1}$ labeled trees, where $C_k$ is the $k$-th Catalan number. That is roughly $\Theta(8^N / N^{1.5})$ trees, each costing $O(N)$ to print, and the same subtree is rebuilt and re-evaluated many times.

For three digits this is fine and matches the warm-up. There are only six distinct shapes: `a + b + c`, `a * b * c`, `a + b * c`, `a * b + c`, `(a + b) * c` and `a * (b + c)`. The function `three_digit_expressions` checks those six directly.

## Optimal approach

**Optimal approach:** Use an interval DP. Every expression over digits $[l, r)$ has a top-level split point $m$ where the last operator applies, so it combines one expression over $[l, m)$ with one over $[m, r)$. The memo for interval $[l, r)$ maps each reachable value to the set of expressions that cover exactly that interval.

Each stored expression carries its kind: `atom`, `sum` or `prod`. The kind is the top-level operator, and it tells us when parentheses are needed:

- Joining $L$ and $R$ with `+` never needs parentheses, because `+` has the lowest precedence and is associative.
- Joining $L$ and $R$ with `*` wraps an operand in parentheses only when its kind is `sum`.

This printing rule always produces the minimal-parentheses string. Different split trees that mean the same thing, such as both groupings of `2 + 3 + 4`, print the same string, and the per-value set removes the duplicate. The answer is the target bucket of the full interval $[0, N)$.

**Key insight:** Building and evaluating an expression can be separated. The value of a combined expression depends only on the values of its two halves, so we can group sub-expressions by value and combine whole groups at once. Every pair $(L, R)$ still has to be printed, because every distinct string is part of the answer.

## Why it is optimal

**Why it is optimal:** Any algorithm that lists the answers must write each one, so $\Omega(K \cdot N)$ is a lower bound, where $K$ is the number of answers and each string has length $\Theta(N)$. The DP never rebuilds a sub-interval, because each of the $O(N^2)$ intervals is solved once. When N is large and K is small, this DP is far from that bound, because it builds the expressions of every value, including those of the full interval that miss the target. The value-only DP (`reachable_values`) shows that the value sets stay far smaller than the expression sets. For digits 1 through 9 in order, the full interval reaches 8,907 distinct values, while it holds 41,586 distinct expressions. So the value layer is the right place to prune when only one target matters.

## Complexity

**Complexity:** Let $E(l, r)$ be the number of distinct expressions over interval $[l, r)$. The work is $\sum_{l<m<r} E(l,m)\,E(m,r) \cdot O(N)$ for string building, and the space is $\sum_{l<r} E(l,r) \cdot O(N)$. Both are exponential in N in the worst case, because the output itself can be exponential. This is still far below the brute force, because shared sub-intervals are built once. The count-only version replaces strings with integers. Its time is $O(N^3 \cdot V^2)$ and its space is $O(N^2 V)$, where $V$ bounds the number of distinct values per interval.

## Variants

**Variants:**

1. **Three digits:** Check the six shapes directly. The function is `three_digit_expressions(a, b, c, target)`, and it runs in $O(1)$.
2. **N digits:** This is the base DP in `target_expressions(digits, target)`.
3. **Concatenation allowed:** Only the leaves change. Interval $[l, r)$ also offers the atom formed by its digits read as one number, unless it starts with 0. Call `target_expressions(digits, target, allow_concat=True)`. The rest of the DP is unchanged.
4. **Skipping allowed:** Run the base routine on every nonempty order-preserving subsequence and union the strings. The function is `target_expressions_with_skips`. This costs a factor of $2^N$. The output itself is exponential, so the extra factor matters less than it seems.
5. **Existence only:** Keep value sets per interval and ignore strings. The functions are `reachable_values` and `can_reach`.
6. **Count only:** Count distinct canonical expressions without building them, in `count_target_expressions`. A minimal-parentheses expression is an ordered tree where a sum node has two or more non-sum children and a product node has two or more non-product children. Split each chain at its first part:

   $S(l,r)[v] = \sum_m \sum_{a+b=v} (A+P)(l,m)[a] \cdot (A+P+S)(m,r)[b]$

   $P(l,r)[v] = \sum_m \sum_{a \cdot b=v} (A+S)(l,m)[a] \cdot (A+S+P)(m,r)[b]$

   Here $A$ counts atoms, $S$ counts sums and $P$ counts products. The tail term $(A+P+S)$ for a sum means "one or more non-sum parts", which is $A+P$ for one part plus $S$ for two or more parts. Each canonical expression has exactly one first part, so nothing is double counted. The tests check this count against the enumerated list.

## Follow-ups

**Follow-ups:**

1. **The DP state:** The state is the interval $[l, r)$, and its value is a map from reachable value to expressions. It is correct because every expression with two or more digits has a last-applied operator, and that operator splits the digits into two contiguous pieces. Those pieces are themselves expressions over smaller intervals, so the recursion covers every expression.
2. **Must every digit be used:** In the base problem, yes. If skips are allowed, the answer is the union over subsequences, as in variant 4. I would confirm this before coding, because it changes both the output and the cost.
3. **Distinct parenthesizations:** I treat two expressions as the same when their minimal-parentheses strings match. If the interviewer wants every binary tree counted separately, I drop the dedup set and print fully parenthesized strings. The count then becomes $C_{N-1} \cdot 2^{N-1}$ trees filtered by value, and the same interval DP with lists in place of sets handles it.
4. **Duplicates:** Duplicate values are expected and are the point of the grouping. Duplicate strings arise from associativity, such as both groupings of `1 + 2 + 3`. A set per value bucket removes them. Repeated digits can also produce the same string from different positions in the skip variant, and the final union removes those too.
5. **Running time:** The output can be exponential, so no algorithm is polynomial in N for the enumeration task. The reference DP is not output-sensitive, because it builds every expression of every interval, including the full one, and only then picks the target bucket. If only a count or a yes or no answer is needed, the value-only DPs avoid strings entirely.

## Pitfalls

**Pitfalls:**

- Printing `2 * 3 + 4` as `(2 * 3) + 4` creates a false duplicate. Only sums inside a product need parentheses.
- Forgetting associativity dedup lists `1 + 2 + 3` twice, once per split point.
- Using Python `eval` inside the search is slow and hides the structure. Use it only to check answers in tests.
- Zeros and ones create many ties. For example, `0 * x` is 0 for every x, so buckets for 0 can grow large.
- With concatenation, `05` must not become an operand. A lone `0` is still fine.
- Empty input should return an empty list, and a single digit is an expression by itself.
- Multiplying nine 9s gives $9^9 = 387{,}420{,}489$. This value still fits in a signed 32-bit integer. Ten 9s can reach $9^{10} = 3{,}486{,}784{,}401$, which does not fit, so a fixed-width language needs 64-bit values for longer inputs.

## How to say it in the interview

**How to say it in the interview:**

1. I confirm the contract: every digit once, fixed order, only `+` and `*`, no concatenation, and minimal-parentheses strings decide distinctness.
2. I solve three digits by listing the six shapes and checking the example, where [2, 3, 4] with target 14 gives `2 + 3 * 4` and `2 * (3 + 4)`.
3. I point out that every expression has a last operator that splits the digits into two contiguous intervals. That gives an interval recursion, and memoizing it by $(l, r)$ removes the repeated work.
4. I store, per interval, a map from value to expressions with a kind tag. I explain that the tag decides when `*` needs parentheses, and that a set removes associativity duplicates.
5. I state the cost honestly. The output can be exponential, and this DP also builds the expressions that miss the target. A count or yes or no version drops to value maps.
6. I test with the example, a single digit, all ones, a case with zeros, and a randomized check against a brute force that enumerates trees.
