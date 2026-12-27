# q024: Closest palindrome to a number, solution

**Clarifying questions:**

- If two palindromes are equally near, which one do I return? I assume the smaller one, as in the standard problem.
- If `n` is already a palindrome, does it count? The task asks for a different integer, so it does not.
- Can the input have leading zeros, a sign or spaces? I assume not, and I reject them.
- How long can the string be? I assume 18 digits, but I would like a method that does not depend on it.
- Do single digits and 0 count as palindromes? I assume that they do.

**Brute force:** Check $n - d$ and $n + d$ for $d = 1, 2, 3, \ldots$ until one of them equals its own reverse. The smaller side goes first, so ties come out right. Two neighboring palindromes with $L$ digits can be about $10^{\lfloor L/2 \rfloor}$ apart, and each check costs $O(L)$. The time is therefore $O(L \cdot 10^{L/2})$. For 18 digits that is up to about $10^9$ checks, which is too slow. The scan is still a good reference for small tests.

**Optimal approach:** The left half of a palindrome fixes the whole number. Here the left half means the first $\lceil L/2 \rceil$ digits, so it includes the middle digit when $L$ is odd. Only two palindromes can be the answer: the nearest one below `n` and the nearest one above `n`.

1. Mirror the left half of `n` onto the right side. This gives the only palindrome of length $L$ that shares the left half of `n`.
2. To find the neighbor above, use the mirror if it is larger than `n`. Otherwise add 1 to the left half and mirror again. If the left half is all nines at that point, `n` is all nines too, and the neighbor is 1, $L-1$ zeros and 1.
3. To find the neighbor below, use the mirror if it is smaller than `n`. Otherwise subtract 1 from the left half and mirror again. If that leaves a leading zero and $L > 1$, no palindrome with $L$ digits is left, so the neighbor is $L-1$ nines.
4. Compare the two distances and return the nearer palindrome. The lower one wins a tie. The input `"0"` has no lower neighbor.

This is correct because palindromes of one length are ordered in the same way as their left halves. No palindrome lies between two mirrors whose left halves differ by 1.

| `n` | Mirror | Below | Above | Distances | Answer |
|---|---|---|---|---|---|
| `123` | `121` | `121` | `131` | 2 and 8 | `121` |
| `128` | `121` | `121` | `131` | 7 and 3 | `131` |
| `33` | `33` | `22` | `44` | 11 and 11 | `22` |
| `1000` | `1001` | `999` | `1001` | 1 and 1 | `999` |
| `999` | `999` | `989` | `1001` | 10 and 2 | `1001` |

**A shorter version for the interview:** With integers, you can put five candidates in a set and take the best one. They are the mirrors of the left half minus 1, plus 0 and plus 1, together with $10^{L-1} - 1$ and $10^L + 1$. The two extra values cover the answers with a different number of digits.

```python
def closest_palindrome(n: str) -> str:
    length, value = len(n), int(n)
    half = int(n[: (length + 1) // 2])
    candidates = {10 ** (length - 1) - 1, 10 ** length + 1}
    for left in (half - 1, half, half + 1):
        if left >= 0:
            part = str(left)
            candidates.add(int(part + part[: length // 2][::-1]))
    candidates.discard(value)
    return str(min(candidates, key=lambda c: (abs(c - value), c)))
```

The key `(abs(c - value), c)` holds both the distance and the tie rule. This version has no input checks. The code in `solution.py` does the same work on strings, so it has no limit on the length.

**Why it is optimal:** Take the input of $L \ge 2$ nines. Its answer is $10^L + 1$, at distance 2. Suppose an algorithm answers without reading some digit. Change that digit to 8. The new number is $10^j$ below the all-nines palindrome for some $j$, and it is $10^j + 2$ below $10^L + 1$. The all-nines number is now nearer, but the algorithm would still return $10^L + 1$. A correct algorithm must therefore read all $L$ digits of this input, so the worst case is $\Omega(L)$. The string method matches this bound.

**Complexity:** The string method takes $O(L)$ time for a few mirrors, one increment, one decrement and two subtractions. It uses $O(L)$ extra space for the new strings. For the 18-digit limit, the integer version costs about the same.

**Variants:**

1. **Strictly larger:** `next_palindrome` is step 2 alone, in $O(L)$ time.
2. **Strictly smaller:** `previous_palindrome` is step 3 alone, in $O(L)$ time. It returns `None` for `"0"`.
3. **At or above:** `smallest_palindrome_at_least` returns `n` when it is a palindrome, and otherwise it returns the next palindrome. This version never needs an extra digit, because the all-nines number of the same length is itself a palindrome.
4. **Report ties:** `closest_palindromes` compares the two distances and returns both neighbors when they are equal. The base function returns the first item of this list.

**Follow-ups:**

1. **Testing it:** I would start with one input for each branch: a mirror below `n` (`123`), a mirror above `n` (`1000`), a palindrome (`33`), all nines (`999`) and `0`. I would add odd and even lengths, single digits, and `10`, `11`, `100` and `101`. Then I would compare the function with the outward scan for every number up to 20,000. That comparison finds most errors in the middle index and in the tie rule.
2. **A different number of digits:** This needs at least two digits, and it happens in three cases. All nines gives a longer answer, such as `99` to `101`. A power of ten gives a shorter one, such as `100` to `99`. A power of ten plus 1 also gives a shorter one, such as `101` to `99`.
3. **Fixed-width numbers and long strings:** The largest candidate for 18 digits is $10^{18} + 1$, which fits in a signed 64-bit integer. JavaScript numbers are exact only up to $2^{53}$, so I would use `BigInt` or strings there. For 10,000 digits, Python integers do not overflow, but recent versions refuse by default to convert strings longer than 4300 digits. The string method has neither problem.
4. **The `k` nearest palindromes:** I keep one pointer below `n` and one above it. At each step I take the nearer one, prefer the lower one on a tie, and move that pointer with `previous_palindrome` or `next_palindrome`. The cost is $O(k \cdot L)$ when the results stay near $L$ digits. When the lower side reaches 0, only the upper side continues.
5. **Another base:** The argument does not use base 10. In base $b$ the carry happens at digit $b - 1$, and the two extra candidates become $b^{L-1} - 1$ and $b^L + 1$.
6. **Negative input:** I would first ask whether a minus sign can be part of a palindrome. If only numbers from 0 up count, every negative input has the answer `"0"`. If the sign is ignored, `-121` counts as a palindrome. I would then list the neighbors on both sides of zero and apply the same distance rule.

**Pitfalls:**

- Checking only the mirror misses nearer palindromes. The mirror of `128` is `121`, but the answer is `131`.
- The function must leave out `n` itself. Otherwise every palindromic input returns itself at distance 0.
- The left half ends after `(L + 1) // 2` digits. Using `L // 2` loses the middle digit for odd lengths.
- Subtracting 1 can shorten the left half. The inputs `10`, `11`, `100` and `1001` test this.
- Adding 1 can lengthen the left half. The inputs `99` and `999` test this.
- Comparing strings of different lengths gives a wrong order, because `"99" > "101"` is true for strings.
- Floating-point powers such as `math.pow(10, 18)` can lose exact digits near this size. Integer powers are exact.
- Python's `str.isdigit` accepts digits from other scripts, so the code checks against the ten ASCII digits.

**How to say it in the interview:**

1. "First I want to confirm two rules. A tie goes to the smaller number, and the input itself does not count."
2. "Scanning outward works, but for 18 digits it can take about a billion checks."
3. "The left half fixes a palindrome. So near `n`, I only need the left half, the left half plus 1 and the left half minus 1, each mirrored."
4. "The number of digits can also change. I cover that with a run of nines and with 1, zeros and 1."
5. "I drop `n` itself, and then I take the smallest pair of distance and value. That pair also settles ties."
6. "Let me trace `123`, `33`, `1000`, `999` and `1`. The work is linear in the number of digits."
