# s021: Palindrome number, then the next greater palindrome, solution

Only a listing summary was available in the source. The examples, variants and follow-ups are my own additions. The digit-string variant and parts of the argument are adapted from the Uber bank (u039), which returns a palindromic input unchanged. This question asks for a strictly greater number.

**Clarifying questions:**

- Is a negative number a palindrome? I assume that it is not.
- In part 2, does a palindromic input return itself? The task says strictly greater, so it does not.
- What should part 2 return for a negative input? I assume `0`, the smallest palindrome.
- How large can the number be, and can the answer overflow the integer type?
- Does the ban on strings also apply to part 2? I assume that it covers only part 1, but my integer code avoids strings in both.

**Brute force:** For part 1, build the full reversed number with `% 10` and `// 10` and compare it with `x`. This takes $O(L)$ digit steps for $L$ digits, so it is already fast. Its weakness is that the reversed number can overflow a 32-bit integer.

For part 2, count up from $x + 1$ and run part 1 on every number. Neighboring palindromes with $L$ digits can be about $10^{\lfloor L/2 \rfloor}$ apart, so the time is $O(L \cdot 10^{L/2})$. That is about a billion checks for 19 digits.

**Optimal approach:**

Part 1 reverses only the back half of the number.

1. Reject negative numbers, and reject positive numbers that end in 0.
2. Move the last digit of `front` onto the end of `back` while `front > back`.
3. The number is a palindrome when `front == back` (even length) or `front == back // 10` (odd length). The division drops the middle digit, which has no partner.

Part 2 uses one insight: the first $\lceil L/2 \rceil$ digits of a palindrome fix the whole number. I call these digits the half.

1. Mirror the half of $x$ onto the right side. If the result is greater than $x$, return it.
2. Otherwise add 1 to the half and mirror again.
3. If the half was all nines in step 2, then $x$ itself is all nines. The answer is then $x + 2$, which is a 1, some zeros and a 1.

This is correct for the following reason. A palindrome of length $L$ with a smaller half is below $x$. Only one palindrome has the same half, and step 1 tests it. If it is not greater than $x$, the answer needs a larger half, and the smallest one is the half plus 1. A palindrome with more digits is larger than all of these, so it matters only when no larger half exists.

In that last case the mirror is all nines and is not greater than $x$, so $x$ is all nines. The next number, $10^L$, ends in 0 and is not a palindrome. The number after it is $10^L + 1$, which is one.

| `x` | Half | Mirror | Greater than `x`? | Half plus 1 | Answer |
|---|---|---|---|---|---|
| `123` | `12` | `121` | no | `13` | `131` |
| `121` | `12` | `121` | no | `13` | `131` |
| `1000` | `10` | `1001` | yes | not needed | `1001` |
| `1992` | `19` | `1991` | no | `20` | `2002` |
| `999` | `99` | `999` | no | overflow | `1001` |

**Why it is optimal:** Count the digits that an algorithm reads. For part 1, take $x = 55\ldots5$. If an algorithm answers `True` without reading some digit away from the middle, I can change that digit to 6. The algorithm still answers `True`, and that is now wrong. It must therefore read at least $L - 1$ digits, so the worst case is $\Omega(L)$.

For part 2, the answer itself has at least $L$ digits, so writing it takes $\Omega(L)$ digit steps. Both methods match these bounds.

**Complexity:** Each part takes $O(L) = O(\log x)$ arithmetic steps and $O(1)$ extra integers when $x$ fits in a machine word. Python integers have no fixed size, and one division of an $L$-digit integer by 10 costs $O(L)$. The integer code therefore takes about quadratic time on huge inputs, and variant 1 is the better tool there.

**Variants:**

1. **Very long numbers:** `next_greater_palindrome_digits` runs the same steps on the string. The mirror and the input have equal lengths, so string order is numeric order. The increment turns trailing nines into zeros and raises the digit before them. The time and space are $O(L)$.
2. **The other direction:** `previous_smaller_palindrome` accepts the mirror when it is below $x$. Otherwise it subtracts 1 from the half and mirrors again. When the half is $10\ldots0$, no smaller positive palindrome has $L$ digits, so the answer is $10^{L-1} - 1$. That is $L - 1$ nines, or 0 for $x = 1$.

**Follow-ups:**

1. **What goes wrong with fixed-size integers?** In part 1, a full reversal can overflow. For example, 1999999999 fits in 32 bits, but its reverse 9999999991 does not. The half reversal has no such problem, because `back` never has more than one digit beyond half the length. In part 2, the answer itself may not fit. The largest 32-bit value is 2147483647, and the next palindrome is 2147557412. The largest 64-bit value is 9223372036854775807, and the next palindrome is 9223372037302733229. I would use a wider type for 32-bit input, and I would agree on an error for the top of the 64-bit range.
2. **When does the answer have more digits?** This happens only when $x$ is all nines. Otherwise the all-nines number of the same length is a palindrome above $x$.
3. **How do you find the closest palindrome?** I compute `previous_smaller_palindrome(x)` and `next_greater_palindrome(x)` and compare the two distances. I would ask whether $x$ itself counts and which side wins a tie.
4. **How do you list every palindrome in a range?** I start with `next_greater_palindrome(low - 1)` and repeat the call until the value passes `high`. For $k$ results the cost is $O((k + 1) \cdot L)$ steps.
5. **What changes in another base?** I replace 10 with the base $b$, and the carry happens at the digit $b - 1$. The argument stays the same. An input whose digits are all $b - 1$ still gives $x + 2$. In binary, the next palindrome after `111` is `1001`.
6. **How would you test part 2?** I pick one input per branch: a mirror that is large enough (`1000`), a plain increment (`123`), a carry (`1992`), a palindrome (`121`) and all nines (`999`). I cover odd and even lengths, `0`, `9` and a negative number. Then I compare with the counting scan for every number up to 20,000.

**Pitfalls:**

- Without the check for a trailing zero, the half reversal calls `10` a palindrome. The loop ends with `front = 0` and `back = 1`, and `back // 10` is 0.
- The trailing-zero check must let `0` itself through.
- Using `>=` in step 1 of part 2 returns `x` itself when `x` is a palindrome.
- Adding 1 to the half before testing the mirror skips valid answers. It turns `1000` into `1111`, but the answer is `1001`.
- The mirror must be rebuilt after the increment, because the old right side is out of date.
- An odd length uses the middle digit once. Copying it twice makes the number one digit too long.
- Computing the length with `math.log10` can be off by one near powers of ten, because it uses floating point. The code compares with integer powers.

**How to say it in the interview:**

1. "Let me confirm two rules. Negative numbers are not palindromes, and part 2 wants a strictly greater number even when the input is a palindrome."
2. "For part 1, I peel digits off the end and rebuild them in reverse. I stop at the middle, so the reversed half cannot overflow."
3. "For part 2, counting up works, but the gaps between palindromes grow like the square root of the number."
4. "The first half of the digits fixes a palindrome. I mirror the half, and I return the result if it is greater than the input."
5. "Otherwise I add 1 to the half and mirror again. The only special case is all nines, where the answer is the input plus 2."
6. "I will trace `123`, `1000`, `1992` and `999`. Both parts take time linear in the number of digits."
