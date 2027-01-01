# b045: List every valid IPv4 address in a digit string, solution

The source confirms the rules and the general-k follow-up. The examples, the second variant and follow-ups 2 to 5 are practice material written for this bank, and `question.md` labels them.

**Clarifying questions:**

1. Can a segment have a leading zero, such as `01`? The question says no, and only `0` itself is allowed.
2. Can the string hold characters that are not digits? I assume that it can, and then the answer is an empty list.
3. Does the output order matter? I return shorter first segments first, which is the natural order of the search.
4. How long can the string be? Any length above 12 gives an empty list at once.
5. For the general version, does the limit of 255 still apply? I assume yes, and I make it a parameter.

**Brute force:** Choose 3 cut positions among the $n - 1$ gaps, and then check the four pieces. There are $\binom{n-1}{3}$ choices and each check costs $O(n)$, so the time is $O(n^4)$ without any length check. With the length check, $n \le 12$ and there are at most $\binom{11}{3} = 165$ choices. For general $k$, the number of choices is $\binom{n-1}{k-1}$, which grows exponentially when $k$ is near $n/2$.

**Optimal approach:** Build the address from left to right with backtracking. The key insight is that a bad segment stays bad when it gets longer, so the search can stop early in two ways.

1. At each position, try a segment of 1, 2 or 3 characters.
2. Stop trying longer segments at the first invalid one. If `0x` is invalid because of its leading zero, then `0xy` has the same problem. If a number is above 255, then one more digit makes it larger.
3. Before going deeper, compare the characters left with the segments left. With $r$ segments left, the number of characters left must be between $r$ and $3r$.
4. When no segment is left, the same check shows that no character is left, so the address is complete.

This trace shows the main branches for `"10203"`:

| Chosen so far | Rest | What happens |
|---|---|---|
| `1.0.2` | `03` | `0` leaves one character unused, and `03` has a leading zero. |
| `1.0.20` | `3` | The search records `1.0.20.3`. |
| `10.2.0` | `3` | The search records `10.2.0.3`. |
| `10.20` | `3` | Two segments are left for one character, so the search stops. |
| `102` | `03` | Three segments are left for two characters, so the search stops. |

Two different cuts cannot give the same address. Both addresses give `digits` when the dots are removed, so they can differ only in the dot positions. The code therefore needs no set to remove duplicates.

**Why it is optimal:**

- **Base problem:** Each of the first three segments has at most 3 lengths, and the last segment takes the rest. So there are at most $3^3 = 27$ candidates, and the work is bounded by a constant. No algorithm can improve on $O(1)$ except in the constant.
- **Largest answer:** The number of results is at most the number of ways to write $n$ as an ordered sum of four parts from 1 to 3. For $n = 4, \ldots, 12$ these numbers are 1, 4, 10, 16, 19, 16, 10, 4 and 1. So an answer has at most 19 addresses, and `"11111111"` reaches 19.
- **General version:** Writing $R$ results takes $\Omega(Rn)$ time, because each result holds all $n$ digits. The version with the table in follow-up 2 spends $O(n)$ time per result, which matches this bound. It also spends $O(nk)$ time to build the table. I do not claim that the table cost is the smallest possible.

**Complexity:**

| Function | Time | Extra space |
|---|---|---|
| `restore_ip_addresses` | $O(1)$ after the length check, with at most 27 candidates | $O(1)$, with a recursion depth of at most 4 below the first call |
| `split_into_segments` | $O(nw + nk + Rn)$ | $O(nk)$ plus the output |
| `iter_splits` | $O(nw + nk)$ before the first result, then $O(n)$ per result | $O(nk)$ |
| `count_splits` | $O(nw + nk)$ | $O(n)$ |

Here $w$ is the number of digits in `max_value`, which is 3 for IPv4. Without a limit, the $nw$ term becomes $n$. These bounds apply when $k \le n$, because a larger $k$ returns at once. The count in `count_splits` can be a very large integer, and the table treats one addition as one step.

**Variants:**

1. **General k:** The search state already holds the number of segments left, so the 4 becomes `k` and nothing else changes in the recursive version. `split_into_segments` is iterative because the recursion depth would be $k$, and Python stops at a depth of 1000 by default. It uses a list of segment starts as its own stack.
2. **Another limit or no limit:** For each start `i`, the code computes the longest valid segment once. All shorter segments from `i` are valid too, because removing the last digit keeps the first digit and does not increase the value. So the valid ends form one unbroken range. A `0` allows only a segment of length 1. Without a limit, any other digit allows every length up to the end of the string.

The limit check compares strings of equal length and never calls `int`. That avoids Python's default error for converting a text of more than 4300 digits. The code does turn `max_value` into text once. It first drops a limit of $16^n$ or more, because no text of $n$ digits can exceed it. The same error can therefore appear only when `max_value` has more than 4300 digits and `digits` has more than 3500.

**Follow-ups:**

1. **General k:** Pass `k` and use `segments_left = k - len(parts)`. The length check becomes `segments_left <= chars_left <= 3 * segments_left`. I would first ask about the limit of 255, because the 3 in this check comes from it. With no limit, only the lower bound remains. The lower bound alone does not prove that the string is used up, so the recursive version must also test that no character is left before it records a result.
2. **Dead ends:** Yes, the length check is necessary but not sufficient. Take 20 ones followed by 20 zeros with `k = 22`. The length check passes, but no split exists. A search with only the length check entered 1,613,268 states that passed the check on this input in my run, and it found nothing. The fix is a table that says whether the rest of the string from position $j$ can be cut into $r$ valid segments. The code stores the next position at or after $j$ where this works, so it also skips over bad positions in one step. Then every branch that the search enters leads to at least one result.
3. **Counting:** Use dynamic programming from the right. Let $W_r(i)$ be the number of ways to cut `digits[i:]` into $r$ segments. It is the sum of $W_{r-1}(j)$ over the valid ends $j$ of a segment that starts at $i$. These ends form one range, so a running suffix sum gives each value with one subtraction. Only the previous row is needed, so the space is $O(n)$.
4. **Too many results:** Turn the search into a generator. The memory then holds the table and one partial split. The arguments should be checked in a normal function that returns the generator. A check inside a generator body runs only when the first item is requested, so the error would appear late.
5. **Testing:** I would run these groups of cases:
   - Lengths 0, 3, 4, 12 and 13 cover both sides of the length check.
   - The values 255 and 256 in each of the four positions cover the range check.
   - `"0000"`, `"00000"` and `"10203"` cover the zero rule.
   - `"11111111"` must give 19 results, which catches a missing branch.
   - A letter and a non-ASCII digit cover the character check.
   - Small random strings against the brute force cover the cases that I did not think of.

**Pitfalls:**

- `int("01")` is 1, so a range check alone accepts a leading zero. Test the first character separately.
- The test for a leading zero must allow the single character `0`.
- `str.isdigit` accepts digits of other scripts and also characters such as `²`. Compare with the ten ASCII digits.
- Forgetting `parts.pop()` leaves old segments in the list for the next branch.
- Accepting four segments while characters remain breaks the rule that every character is used.
- Using `continue` where `break` is right still gives correct results, but it repeats checks that must fail.
- A recursive version for general `k` fails near `k = 1000` in Python.
- The number of results can grow exponentially with $n$ in the general version, so say this before you promise a fast listing.

**How to say it in the interview:**

1. "I need all the ways to place three dots. Each segment has 1 to 3 digits, no leading zero, and a value of at most 255."
2. "I will backtrack from left to right. At each step I try a segment of 1, 2 or 3 digits and stop at the first invalid one, because a longer one is invalid too."
3. "I also compare the characters left with the segments left. This check removes hopeless branches, and it proves that the string is used up at the end."
4. "There are at most 27 candidates, so the base problem takes constant time."
5. "I will trace `10203` by hand, and then run zeros, 255 against 256, and lengths that cannot work."
6. "For general `k`, the segment count is already in the state, so I pass it in. For a large `k` I add a table of reachable positions, so that the search never enters a dead end."

The screen also had a project deep dive, so write the short recursive version first and keep time for the follow-up. One reported senior screen paired this question with a substring problem. That candidate passed the supplied tests and was still rejected. Explain the pruning and the complexity aloud, because passing the tests may not be enough.
