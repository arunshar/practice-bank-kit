# g151: Solution

**Clarifying questions:**

1. Do both pieces need the same number of `D`s as each other and the same number of `R`s as each other? I assume yes. The other reading asks for as many `D`s as `R`s inside each piece, and that is an easier question.
2. Is the place where the string starts already open? For `"DRDR"` the source says that one cut is enough, so I assume yes.
3. What should I return when no split exists, and which answer do you want when several exist?
4. Is the input valid, with only `D` and `R` and with equal totals?

**Brute force:** Try every pair of cut positions and count the letters of both pieces. There are $O(n^2)$ pairs and each count costs $O(n)$, so the time is $O(n^3)$. Running counts of `D` lower this to $O(n^2)$ with $O(n)$ extra space. The test file uses the first version as its reference.

**Optimal approach:** Start with the argument, because it leads straight to the code. Let $m$ be the number of `D`s, which is also the number of `R`s, so $n = 2m$.

1. **Length:** Each piece needs $m/2$ `D`s and $m/2$ `R`s. So $m$ must be even, and each piece has exactly $m$ letters. If $m$ is odd, no number of cuts helps, because half a letter does not exist.
2. **One number to check:** A piece of $m$ letters with $m/2$ `D`s has $m/2$ `R`s as well. The other piece gets the rest, which is also $m/2$ of each.
3. **Two cuts are enough:** Let $f(i)$ be the number of `D`s in the $m$ letters that start at position $i$. The piece that starts at 0 and the piece that starts at $m$ cover the whole necklace, so $f(0) + f(m) = m$. If $f(0) = m/2$, one cut in the middle works. Otherwise one of $f(0)$ and $f(m)$ is below $m/2$ and the other is above it. Moving the start by one position drops one letter and adds one, so $f$ changes by at most 1. An integer that moves in steps of at most 1 cannot jump over $m/2$. So $f(i) = m/2$ for some $i$ between 0 and $m$.
4. **One cut is sometimes not enough:** In `"DDRR"` a single cut must be in the middle, and it gives `"DD"` and `"RR"`.

The code follows the proof. Count the `D`s in the first $m$ letters, then slide this window one step at a time and stop when the count is $m/2$. The starts $0, 1, \dots, m - 1$ are enough. The window $[i, i + m)$ then never wraps around, so the string does not have to be doubled.

Trace of `"DDRR"`, with $m = 2$ and the goal of 1 `D`:

| Start | Window | `D`s inside | Action |
|---|---|---|---|
| 0 | `DD` | 2 | Slide, because 2 is not 1. |
| 1 | `DR` | 1 | Return `[1, 3]`. |

**Why it is optimal:** The input check alone must look at every letter, so a function that validates needs $\Omega(n)$ time. The bound also holds when equal totals are promised. Suppose the algorithm returns a split for an even $m > 0$ while both pieces still hold unread letters, and the unread letters include a `D` and an `R`. Rearranging the unread letters can change the number of `D`s in the first piece without changing anything that was read, so the answer is wrong for some input. To avoid this, the algorithm must read one whole piece, all `D`s, or all `R`s. Each of these is $n/2$ letters.

**Complexity:** The time is $O(n)$ and the extra space is $O(1)$.

**Variants:**

1. **Different totals:** Let the totals be $a$ and $b$. A split exists exactly when both are even. Each piece then has $n/2$ letters, and it needs $a/2$ `D`s. The same argument works with $f(0) + f(n/2) = a$. `find_cuts_any_counts` holds the real scan, and `find_cuts` only adds the check for equal totals.
2. **Balance inside each piece:** Count `D` as $+1$ and `R` as $-1$, and keep the running sum before each position. A piece between two positions is balanced exactly when the sums before them are equal. The full necklace sums to 0, so the other piece is then balanced too. A sum of 0 inside the string means that one cut is enough. Otherwise the first repeated sum gives the pair, and a dictionary stores where each sum appeared first. The time and the space are $O(n)$. A split exists for every length of 4 or more. The sums at the $n$ positions change by 1 each time and return to the start, so they take at most $n/2 + 1$ different values. For $n \ge 4$ that is fewer than $n$, and two positions must share a value.

**Follow-ups:**

1. **Why two cuts, and when is it impossible:** This is the argument above. In short, the window count starts on one side of the goal, ends on the other side, and moves by at most one. It is impossible exactly when $m$ is odd.
2. **Stored counts:** With `d_before`, the value $f(i) = d\_before[i + m] - d\_before[i]$ costs $O(1)$. At 0 and at $m$, the difference from the goal has opposite signs. Look at the middle start, and keep the half whose ends still have opposite signs. Steps of at most 1 guarantee that this range holds an exact hit. `find_cuts_from_counts` reads $O(\log n)$ entries. Building the list still costs $O(n)$, so this helps only when many questions use the same list or when the counts already exist.
3. **Three or more letters:** Two cuts are no longer enough in general. In `"AABBCC"` each piece needs one of each letter, so every pair of equal letters must be separated, and that takes three cuts. Each person may then receive more than one part of the string. The necklace splitting theorem says that for $t$ kinds of letters with even totals, $t$ cuts in an open string are always enough to share between two people. With $t = 2$ this agrees with our bound. The sliding window does not extend to this case, because one moving window cannot control several counts at once.
4. **More than one answer:** The answer is not unique. For `"DRDR"`, both `[2]` and `[1, 3]` are fair. The scan returns the smallest start, and start 0 is the case with one cut.

**Pitfalls:**

- Coding before noticing that an odd $m$ has no answer. `"DDDRRR"` and even `"DR"` return `None`.
- Testing only the cut in the middle, or only windows that start at 0.
- Searching for both ends of the piece with two free indices. The length is fixed at $m$, so one index is enough.
- Comparing `D`s with `R`s inside one piece while allowing any length. `"DR"` and `"RRDD"` are balanced pieces of `"DDDRRR"`, but they do not match each other.
- Mixing positions and letters. `[1, 3]` on `"DDRR"` takes the letters at indexes 1 and 2.

**How to say it in the interview:**

1. "Each piece must hold half of the `D`s and half of the `R`s, so each piece has exactly half of the letters. If the number of `D`s is odd, no split exists."
2. "So I only look at windows of half the length, and I only count `D`s."
3. "Compare the first half with the second half. If one has too many `D`s, the other has too few. Sliding by one changes the count by at most one, so some window in between is exact. That is why two cuts are enough."
4. Write the loop, and trace `"DDRR"` to get positions 1 and 3.
5. "It takes linear time and constant space. If the running counts were stored already, I could find a split in logarithmic time by halving the range."
6. Test `""`, `"DR"`, `"DRDR"`, `"DDRR"` and `"DDDRRR"`.
