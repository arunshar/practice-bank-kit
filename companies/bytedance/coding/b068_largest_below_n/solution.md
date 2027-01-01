# Solution b068: Largest number below N from allowed digits

**Clarifying questions:**

- Must the answer be strictly smaller than `N`, and can it have fewer digits? I assume yes to both.
- What do I return when no such number exists? The source never stated it, and I return `-1`.
- Can a number start with 0? The source never stated this either, and I do not allow it.
- Is 0 itself a valid answer? I accept it when `A` contains 0 and `N` is at least 1.
- Is `N` a machine integer or a long digit string? I write the core on a digit string, so both cases work.
- Can `N` be zero or negative? I accept zero and reject negative values in the base problem.

**Brute force:** Count down from $N - 1$ and stop at the first number whose digits all belong to $A$. This checks up to $N$ numbers of at most $L$ digits each, so it takes $O(N \cdot L)$ time. Since $N$ can be close to $10^L$, this is exponential in the number of digits. It is still a good test oracle for small $N$.

**Optimal approach:** An answer with the same length as $N$ copies some prefix of $N$, then uses a smaller digit at one position, and is free after that. I call that position the drop. The key insight is that the drop should be as far to the right as possible.

1. Scan $N$ from the left. At each position, look for the largest allowed digit that is smaller than the digit of $N$. If one exists, remember this position and this digit, and overwrite the previous record.
2. Stop when the digit of $N$ is not allowed, because the answer cannot copy it and go further.
3. If a drop was recorded, output the prefix of $N$ before it, then the recorded digit, then the largest allowed digit in every later position.
4. If no drop was recorded, no answer of the same length exists. Output the largest allowed digit repeated $L - 1$ times.
5. If $L = 1$ in step 4, or if $A$ is empty, return `-1`. If the largest allowed digit is 0 in step 4, the answer is just `0`.

A digit 0 cannot be the drop digit at position 0 when $L > 1$, because that would create a leading zero.

Here is a trace on $N = 23415$ and $A = \{2, 4, 9\}$. The first digit 2 is allowed, but no allowed digit is below it. The second digit is 3, and the allowed digit 2 is below it, so the drop is recorded there. The digit 3 is not allowed, so the scan stops. The output is `2`, then `2`, then `999`, which gives `22999`.

**Why it is optimal:** First, the answer is correct.

- Any valid number with $L$ digits is larger than any valid number with fewer digits, because it has no leading zero. A shorter answer is needed only when no drop exists.
- Take two candidates whose drops are at positions $i < j$. Both agree with $N$ before $i$. At position $i$, the second one equals $N$ and the first one is smaller. The second one is therefore larger, so the rightmost drop wins.
- At the chosen drop, the largest allowed smaller digit is best. Every later position is free, so the largest allowed digit is best there.

Second, no algorithm can do better than linear time in the worst case. Let $A = \{1, 2\}$ and let $N$ be $L$ copies of 2. The correct output is $L - 1$ copies of 2 followed by 1. Suppose that a deterministic algorithm never reads position $i$ of $N$. Change that digit to 1, and the algorithm gives the same output.

- If $i$ is not the last position, the output has 2 at position $i$ where the new $N$ has 1, and all earlier digits agree. The output is now larger than $N$, so it is wrong.
- If $i$ is the last position, the output is now equal to $N$, so it is not strictly smaller.

The algorithm must read all $L$ digits on this input, so the worst case is $\Omega(L)$. The scan above matches this bound.

**Complexity:** Let $D$ be the number of different allowed digits, so $D \le 10$. The scan takes $O(L \cdot D)$ time, which is $O(L)$ because $D$ is bounded. The output uses $O(L)$ memory, and the record of the drop uses $O(1)$. The code uses loops only, so a long input cannot reach the recursion limit.

The integer version also converts between an integer and text. That conversion takes more than linear time in CPython for very long numbers. Python 3.11 and later also raise `ValueError` for a conversion of more than 4300 digits by default. Variant 1 avoids both problems.

**Second method:** This is a digit dynamic program, and the source names it next to the greedy method. It is the backtracking idea with a table, so that no state is solved twice.

- **State:** A state is a position $i$ and a flag. The flag says whether the prefix is still equal to the first $i$ digits of $N$ or is already smaller. There are at most $2(L + 1)$ states.
- **Smaller state:** The rest of the number is free, so this state can always be finished when $A$ is not empty. It needs no table.
- **Equal state:** It can be finished when some allowed digit is smaller than the digit of $N$ here, or when the digit of $N$ is allowed and the equal state at $i + 1$ can be finished. At the end, $i = L$, the whole number equals $N$, so the state fails.
- **Rebuild:** Fill the table from the right. Then walk from the left and take the largest allowed digit whose next state can be finished. The first digit cannot be 0 when $L > 1$.
- **Shorter answer:** If the equal state at position 0 fails, use the largest allowed digit $L - 1$ times, as in the first method.

On $N = 4422$ and $A = \{2, 4, 9\}$, the equal state fails at positions 4, 3 and 2, because neither 2 can go lower. It can be finished at position 1, where 2 is below 4. The rebuild writes 4, then 2, then 9 and 9, which gives `4299`.

The table costs $O(L \cdot D)$ time and $O(L)$ space, where $D$ is the number of different allowed digits. The greedy scan finds the same drop with one stored position, so I would write the scan in the interview and describe the table. The function `largest_below_second_way` fills the table with a loop. A memoized recursion has the same states, but it needs one frame per digit, so it fails near 1000 digits with Python's default limit.

**Variants:**

1. **Digit string:** This is the core function `largest_below_text`. It never builds an integer from the full string, so it handles 200,000 digits in the tests.
2. **At most N:** Return $N$ when all of its digits are allowed. Otherwise the answer is the same as in the base problem. The cost is $O(L)$ plus the conversion.
3. **Smallest number above N:** Mirror every choice. Record the rightmost position where a larger allowed digit exists, use the smallest such digit, and fill with the smallest allowed digit. If no position works, use $L + 1$ digits: the smallest nonzero digit, then the smallest digit $L$ times. The only failure is a set with no nonzero digit.
4. **Limited digits:** Keep a count of the remaining tiles. The same scan works, but copying a digit of $N$ uses one tile, and the scan stops when that tile is missing. After the drop, place the largest remaining tiles in descending order. A same-length answer needs at least $L$ tiles. Without a drop, use the largest $\min(L - 1, m)$ tiles in descending order, where $m$ is the number of tiles. The cost is $O(L + m \log m)$ with ten possible digits.
5. **Signed numbers:** For $N > 0$, try the base problem first. If it has no answer, or if $N \le 0$, the answer is negative. The largest negative number has the smallest magnitude, so it is the negative of the smallest valid number above $\max(0, -N)$. That reuses variant 3.
6. **Count them:** Let $b$ be the number of allowed digits and $z$ the number of nonzero ones. There are $b$ valid numbers with one digit and $z \cdot b^{k-1}$ with $k \ge 2$ digits. Add these for every length below $L$. For length $L$, walk along $N$ as before, and at position $i$ add (allowed smaller digits) $\cdot\, b^{L-i-1}$. Add nothing more after a digit of $N$ that is not allowed. The code multiplies a running count by $b$ at each position, so it never computes a power from scratch. This takes $O(L)$ big-integer steps.

**Follow-ups:**

1. **Why is one pass enough?** Backtracking tries to match $N$ digit by digit, and it steps back to the previous position when it gets stuck. On $N = 4422$ and $A = \{2, 4, 9\}$, it reaches the end and then steps back to the second digit. The only useful fact is the last position where a drop was possible, and I can store it on the way forward. The recursive version is also linear if it tries the exact match first and then the drop. It needs one stack frame per digit, so it fails in Python near the default limit of 1000 frames.
2. **The k largest, or the k-th one?** To list them, I call the function again on each answer, which costs $O(k \cdot L)$. To jump, I use variant 6. If $c$ valid numbers are below $N$, the $k$-th largest exists only when $1 \le k \le c$, and it has zero-based rank $c - k$. I find its length by subtracting the count for each length, and then choose each digit by dividing the rank by a power of $b$. That takes $O(L)$ big-integer steps for any such $k$ when I keep the powers from the count.
3. **What about base B?** Nothing in the argument uses ten. I take the digits of $N$ in base $B$ as a list and run the same scan. With a table of the largest allowed digit below each value, the time is $O(L + B)$.
4. **Many queries with the same set?** I build a table of ten entries once. Entry $c$ holds the largest allowed digit below $c$, or a mark for none. Position 0 needs a second lookup rule that ignores 0. Each query then does one table lookup per digit, but it still has to read the digits of its own $N$.
5. **How would you test it?** I compare the two methods with each other and with the countdown on every one of the 1024 digit sets for small $N$. I add random larger $N$ built mostly from allowed digits, because uniform random digits usually stop the scan early. I also test 0 in the set, a single digit, equality with $N$, an empty set and a very long string.
6. **What is the second way?** It is the digit dynamic program above. Both methods take $O(L \cdot D)$ time. The table needs $O(L)$ memory, while the scan stores one position and one digit. The table is easier to extend when the rule about the digits depends on more than the current position, because the extra rule becomes part of the state.

**Pitfalls:**

- Do not start the code before the three open points are settled. The leading zero, zero as an answer and the case with no answer each change the code.
- Taking the largest allowed digit that is less than or equal to $N$'s digit at each position can get stuck. On `2212` with $\{2, 4, 9\}$, it copies `22` and then has no digit for 1. The correct answer is `999`.
- Recording the first possible drop gives a valid number that is too small. On `4422` with $\{2, 4, 9\}$ it gives `2999`, and the correct answer is `4299`.
- A copy of all digits of $N$ is not an answer, because the result must be strictly smaller.
- Allowing 0 as the drop digit at position 0 turns the answer for `100` with $\{0, 1\}$ into `011`. An integer conversion hides this, because 0 followed by the largest digits has the same value as the shorter answer. The digit string is wrong, and the count in variant 6 would include the shorter numbers twice.
- The shorter answer for $A = \{0\}$ is `0`, not a string of zeros.
- `str.isdigit` accepts digits from other scripts and superscripts. The code compares with the ten ASCII digits.
- Returning `-1` for "no answer" is wrong in the signed variant, because `-1` can be a real answer there.

**Source check:** The source tags the question as greedy and backtracking. Its example is correct. The countdown, the scan and the table all give `22999` for $N = 23415$ and $A = \{2, 4, 9\}$. The other rows of the table in `question.md` were written for this bank, and the tests cover every row.

**How to say it in the interview:** In the report, less than 20 minutes were left after the resume talk. Plan for about 3 minutes of questions, 3 minutes of explanation, 8 minutes of code and 4 minutes of tests. This split is this bank's suggestion.

1. "Let me confirm three points that the task leaves open. A number cannot start with 0, the number 0 is valid if 0 is allowed, and I return -1 when nothing works. Is that what you want?"
2. "The simple way is to count down from N minus 1, but that is exponential in the number of digits."
3. "An answer of the same length copies a prefix of N, drops to a smaller digit once, and is free after that. The later the drop, the larger the number."
4. "So I scan once from the left, remember the last position where a smaller allowed digit exists, and stop at the first digit of N that is not allowed."
5. "I output the prefix, the largest smaller digit, and then the largest digit everywhere. If there was no drop, I use the largest digit with one position fewer."
6. "On 23415 with 2, 4 and 9, the drop is at the 3, so I get 22999. The time is linear in the number of digits. I would also test 0 in the set, N equal to a valid number, and one-digit N."
