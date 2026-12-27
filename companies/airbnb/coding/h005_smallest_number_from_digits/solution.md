# Solution h005: Smallest number from given digits, at or above a lower bound

**Clarifying questions:**

- What do I return when nothing reaches the bound? I return an empty string, because every other result is a string too.
- What happens to zeros in part 1? I leave them out for a list and keep them for an integer.
- Can the result start with a zero? I assume that it cannot, except for the single digit `"0"`.
- Does the bound itself count? I assume "at least", so it does. The strict form is a small change.
- Can digits repeat? I assume that they can, and that each copy is used once.

**Brute force:** Generate every arrangement of the $D$ digits, drop those with a leading zero or a value below the bound, and keep the smallest. This costs $O(D \cdot D!)$ time. It is a good test oracle for up to about 6 digits.

**Optimal approach:** Part 1 for a list is the non-zero digits in ascending order. For an integer, start with the lowest digit above zero, and place all other digits after it in ascending order.

For part 2, first compare the number of digits $D$ with the number of digits in the bound $L$.

- If $D$ is smaller, no arrangement can reach the bound, so return the sentinel.
- If $D$ is larger, every arrangement without a leading zero is above the bound. Return the smallest one.
- If they are equal, compare the digits from left to right as described next.

The key insight for equal lengths is that the answer is either $L$ itself, or it copies a prefix of $L$ and then places one larger digit. After that larger digit the bound is already beaten, so the rest goes in ascending order. A longer shared prefix gives a smaller answer. So I want the last possible position at which to leave the bound.

1. Keep ten counts of the unused digits.
2. Walk along $L$. At each position, look for the smallest unused digit that is larger than the bound's digit. If one exists, save this position, the digit and the counts, and replace the earlier save.
3. If the bound's own digit is unused, take it and move on. If it is not, stop.
4. If the walk reaches the end, the digits spell $L$, so return $L$.
5. Otherwise, go back to the last saved position. Use the copied prefix, the larger digit, and the rest in ascending order. If nothing was saved, return the sentinel.

Here is a trace for digits `[7, 1, 8]` and bound 719. At position 0, the walk saves digit 8 and takes 7. At position 1, it saves digit 8 and takes 1. At position 2, only 8 is left. It is not above 9 and it is not equal to 9, so the walk stops. The last save is position 1 with digit 8, and the answer is `"78"` plus `"1"`, which is `"781"`.

This is the backtracking solution without recursion. Backtracking follows the same matched path and steps back to the last position where a larger digit fits.

**Why it is optimal:** Take two candidates that leave the bound at positions $p < q$. They agree before $p$. At $p$, the first one has a digit above $L_p$, and the second one has $L_p$. The second one is therefore smaller. This proves that the last feasible position is best. At that position, the smallest larger digit and then an ascending tail give the smallest completion.

For the running time, an answer with $D$ digits takes $\Omega(D)$ steps to write out. The method matches this, because it does a constant amount of work for each digit.

**Complexity:** Each position checks at most 10 digit values and copies at most 10 counts. The time is $O(10 \cdot D) = O(D)$ and the memory is $O(D)$ for the text of the bound and the answer. This counts digit steps and leaves out Python's own conversion between integers and text. The source page states $O(D^2)$ for the backtracking form. That figure fits a version that searches or removes from a list of unused digits at each level. Ten counts remove the extra factor.

**Variants:**

1. **Input form:** Convert the integer to its digits and share the same core. Only part 1 differs, because a list drops its zeros there.
2. **Strictly greater:** An integer above $L$ is an integer that is at least $L + 1$, so call the base method with $L + 1$. The source says that the algorithm is identical for this wording. The answers still differ when the digits can spell $L$ itself. For `[7, 1, 8]` and 718, "at least" gives 718 and "greater than" gives 781.
3. **Leading zeros allowed:** Pad the bound with zeros on the left to width $D$ and run the equal-length method. Texts of equal length compare in the same way as their values, so nothing else changes.

**Follow-ups:**

1. **Next larger integer with the same digits:** Scan from the right for the first digit that is below its right neighbor, and call it the pivot. If there is none, the number is already the largest arrangement. Otherwise, swap the pivot with the first larger digit from the right, and reverse the tail. The tail never increases, so the reversal sorts it. This takes $O(D)$ time. No leading zero can appear, because the first digit never gets smaller. The tests confirm that it agrees with the brute force for "greater than $n$".
2. **Exponential time:** It does not happen when each distinct digit is tried once per position. A digit above the bound's digit always leads to an answer, so only the equal digit goes deeper, and there is at most one such branch per level. A careless version loops over unused indices and retries equal copies. With $D$ ones and a bound of $1\dots12$, that version explores $D!$ index orders before it fails.
3. **Largest arrangement at most a bound:** Mirror the method. If $D$ is larger than the length of the bound, there is no answer without leading zeros. If $D$ is smaller, sort the digits in descending order, and reject the result when it is several zeros. For equal lengths, return the bound itself when the digits can spell it. Otherwise, save the last position where a smaller unused digit fits, and use the largest such digit. That digit cannot be 0 at the first position when $D > 1$. Finish with the rest in descending order. I describe this one here and did not code it.
4. **Testing:** I compare with the brute force on short random lists. I draw the digits from a small range so that repeats and zeros are common. I also pick many bounds within 2 of a real arrangement, because random bounds rarely reach the step back. Then I add an empty list, all zeros, a bound of 0, and bounds that are longer and shorter than the digits.

**Pitfalls:**

- A pure greedy choice of the smallest digit that is at least $L_i$ can get stuck. For `[7, 1, 8]` and 719, it takes 7 and 1 and then has nothing for 9.
- When the walk gets stuck, the position just before it may offer no larger digit either. For `[1, 9, 8, 2]` and 1983, the change goes all the way back to the first digit, and the answer is 2189.
- Once a digit is above the bound's digit, later digits must not be compared with the bound.
- A bound with fewer digits needs its own case. For `n = 100` and bound 10, the plain sorted text `"001"` is wrong.
- `if lower_bound:` treats a bound of 0 as no bound. Compare with `None`.
- A digit of -1 would silently count as a 9 in a Python list of counts, so check the range first.

**Source check:** All four source examples match the code. The source's requirements say that part 1 uses only non-zero digits, while its notes keep the zeros of an integer. The bank follows the notes for the integer form and records that choice in the Assumptions.

**Practice targets:** The source suggests writing part 1, with the zero rule for lists, in under 5 minutes. It also suggests checking the lengths of the bound and the digits before anything else.

**How to say it in the interview:**

1. "Let me fix the rules first: what I return on failure, whether zeros count in part 1, and whether the bound itself is allowed."
2. "Without a bound, I sort the digits. If zeros must stay, the smallest non-zero digit goes first."
3. "With a bound, I compare lengths. Fewer digits means no answer, and more digits means the smallest arrangement already wins."
4. "For equal lengths, I follow the bound as far as I can and remember the last place where a larger digit fits. Leaving the bound later gives a smaller number."
5. "I trace `[7, 1, 8]` with 719. I match 7 and 1, I get stuck at 9, and I go back one place to use 8. The answer is 781."
6. "With ten counts, this is linear in the number of digits. I would test it against all arrangements for short inputs, with bounds close to real arrangements."
