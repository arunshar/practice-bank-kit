# a102 solution: Fewest bills and coins for an amount

**Clarifying questions:**

- Does the amount arrive as text, a float or whole cents? I assume text such as `"6.35"`.
- Must the payment be exact, or may I round or overpay? I assume exact.
- Is there an unlimited supply of every bill and coin? I assume yes for the base problem, and Follow-up 2 removes that assumption.
- Do you want only the count, or the pieces too? The code returns both.
- Are the eight values fixed? The simple method depends on them, so this question matters most.

**Brute force:** Work in cents and try every value as the next piece, then recurse on what is left. Without stored results the number of calls grows exponentially with the amount. Storing the best answer for every total from 0 to $A$ cents brings this down to $O(8A)$ time and $O(A)$ space. That is correct for any set of values, but it is slow for large amounts.

**Optimal approach:** Convert the amount to whole cents. Go through the values from 2000 down to 1. At each value, take as many pieces as fit and continue with the remainder.

The key insight is that these eight values leave no real choice. If you hold back a large piece, the smaller pieces that replace it can be swapped for fewer pieces. One `divmod` per value gives both the count and the new remainder.

For 635 cents, the steps are:

| Value | Count | Remaining |
|---|---|---|
| 2000 | 0 | 635 |
| 1000 | 0 | 635 |
| 500 | 1 | 135 |
| 100 | 1 | 35 |
| 25 | 1 | 10 |
| 10 | 1 | 0 |

The total is 4 pieces, and the loop stops before it looks at 5 and 1.

**Why it is optimal:** Take any smallest set of pieces. It must obey these limits, because each swap below keeps the total and removes at least one piece.

1. It has at most 4 pieces of 1 cent, because five of them become one 5.
2. It has at most 1 piece of 5, because two of them become one 10.
3. It has at most 2 pieces of 10, because three of them (30 cents) become one 25 and one 5.
4. It does not have two 10s together with a 5, because those three pieces become one 25.
5. It has at most 3 pieces of 25, at most 4 of 100, at most 1 of 500 and at most 1 of 1000, by the same kind of swap.

Now add up the most that the smaller pieces can be worth below each value.

| Value | Largest total of all smaller pieces |
|---|---|
| 5 | 4 |
| 10 | 5 + 4 = 9 |
| 25 | 20 + 4 = 24 |
| 100 | 75 + 24 = 99 |
| 500 | 400 + 99 = 499 |
| 1000 | 500 + 499 = 999 |
| 2000 | 1000 + 999 = 1999 |

The smaller pieces are worth less than one piece of the value in every row. So the number of 2000s must be the whole-number quotient $\lfloor A / 2000 \rfloor$, and the same argument on the remainder fixes the next count. Every smallest set therefore equals the set that the loop builds. This also proves that the smallest set is unique.

Rows 3 and 4 need care because 10 does not divide 25. The common shortcut "each value divides the next one" is false for these values.

**Complexity:** There are $k = 8$ values, so the loop does at most 8 divisions. That is $O(k)$ time and $O(k)$ space for the breakdown. The running time does not grow with the amount as long as the cents fit in a machine word. Parsing reads each character once.

**Variants:**

- **Variant A, any set of values:** Taking the largest piece first can fail. For 6 with values 4, 3 and 1, it gives 4 + 1 + 1 (three pieces), but 3 + 3 uses two. It can also get stuck. For 6 with values 4 and 3, it takes the 4 and cannot finish. The code uses dynamic programming instead. Let $best[t]$ be the fewest pieces that total $t$. The last piece has some value $v$, so $best[t] = 1 + \min_v best[t - v]$ with $best[0] = 0$. This takes $O(Ak)$ time and $O(A)$ space for $A$ cents.
- **Variant B, limited stock with any values:** This is Follow-up 2 for a set of values that is an input, and it returns only the count. The swaps in the proof need pieces that the drawer may not have. The code splits a stock of $c$ pieces into bundles of 1, 2, 4 and so on, plus a remainder. These bundles can form every count from 0 to $c$. Each bundle is then used at most once, so the inner loop runs over the totals from high to low. The time is $O(A \sum_v \log(1 + c_v))$, where $c_v$ is the usable stock of value $v$, and the space is $O(A)$.

**Follow-ups:**

1. **Early exit:** Check `remaining == 0` at the top of the loop and `break`. Execution then continues at the first statement after the loop, which is `return used` in `pieces_used`. It does not go on to the next pass, which is what `continue` would do. In nested loops, `break` leaves only the innermost one. A Python `else` clause on the loop is skipped when `break` runs. The result does not change, because every later count would be 0. The saving is small. An amount such as 20.00 examines 1 value, but an amount that needs a 1 cent coin still examines all 8. The test must use integer cents, because a float remainder may never equal 0.
2. **Limited drawer:** The quick change is to take `min(remaining // value, stock)` at each value and to report failure if money is left. The source suggests this and warns that it can fail. It fails in two ways. With one 25 and three 10s, it takes the 25 for 30 cents and reports `cannot make change`, although three 10s pay it. With one 25, four 10s and fifteen 1s, it pays 40 cents with seven pieces (25, 10 and five 1s), although four 10s are enough. I would say this out loud and then write the exact method. Let $best_i[t]$ be the fewest pieces that total $t$ using the values from position $i$ to the smallest. Then $best_i[t] = \min_{0 \le c \le s_i} (c + best_{i+1}[t - c v_i])$, where $v_i$ is the value and $s_i$ is its stock. `make_change` fills one table per value, using the bundles of Variant B. It then walks from the largest value down and takes the largest count that still reaches the best total. That walk settles ties as the question states. The time is $O(A \sum_i \log(1 + s_i) + \sum_i s_i)$, with $s_i$ capped at $A / v_i$. The space is $O(8A)$ for $A$ cents. If the drawer holds less money than the amount, the code reports failure without building a table.
3. **Floating point:** Values such as 6.35 and 0.10 have no exact binary form. I ran the same loop with floats on 6.35. After the 5, the 1 and the 0.25, the remainder was 0.09999999999999964, so the loop skipped the 0.10. It returned one 0.05 and four 0.01 coins and left almost one cent unpaid. Truncating is also unsafe, because `int(4.35 * 100)` is 434 in Python. Parse the text into integer cents, or use a decimal type.
4. **Correctness and what it depends on:** Give the swap argument above. The property is that, in every smallest set, the pieces below each value total less than that value. It holds when each value divides the next larger one, and it holds here although 10 does not divide 25. For an unknown set of values I would use Variant A, or compare both methods over a range of amounts before trusting the simple one.
5. **No 0.05 coin:** The proof loses the swap of three 10s for a 25 and a 5. For 30 cents, the simple loop takes 25 and five 1s, which is six pieces, but three 10s are enough. Variant A solves it directly. For a very large amount, a smallest set now has at most three 25s, four 10s and nine 1s, so its coins total at most 124 cents. The coins therefore cover either $A \bmod 100$ or, when the amount is large enough, 100 cents more than that. Try each with Variant A, pay the rest in bills with the simple loop, and keep the better result.

**Pitfalls:**

- Using floats for money gives wrong counts.
- Reading `"6.3"` as 6 dollars and 3 cents is a parsing bug. The fraction must be padded on the right.
- Subtracting one piece at a time is slow for large amounts. Use division.
- Saying that the largest-first rule works for any set of coins is false.
- In Variant B and `make_change`, running the totals from low to high reuses the same bundle and breaks the stock limit.
- Capping the largest-first loop with the stock is not a correct answer to the drawer follow-up.
- `str.isdigit` accepts digits from other scripts, so the code matches `[0-9]` only.

**How to say it in the interview:**

1. "I will convert the amount to integer cents first, because floats cannot hold 0.10 exactly."
2. "I go from the largest value to the smallest, take the quotient, and keep the remainder."
3. "Here is 6.35: one 5, one 1, one 0.25 and one 0.10, so four pieces. I stop as soon as the remainder is 0."
4. "This is optimal for these values. In a smallest set, the pieces below each value total less than that value, so every count is forced. The step to check is 25, because 10 does not divide it."
5. "It takes at most eight divisions. The early exit saves steps on round amounts but does not change the worst case."
6. "With limited stock, capping each count can miss an answer, as with 30 cents from one 25 and three 10s. I would switch to dynamic programming over the amount, and I would do the same for arbitrary values."
