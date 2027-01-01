# b032 solution: Longest palindromic substring, then Manacher's algorithm

**Clarifying questions:**

- Must the piece be contiguous? The report says yes. A subsequence would be a different problem.
- Do you want the text, the length or the indexes? I return the text.
- Which piece should I return on a tie? The report does not say, so I return the leftmost one.
- What is the answer for the empty string? I return the empty string.
- Which characters can appear, and how long is the string? The report gives neither. I accept any character, and the length decides whether a quadratic method is enough.

**Brute force:** Check every pair of start and end positions, and compare each piece with its reverse. There are $n(n+1)/2$ non-empty pieces and each check takes up to $O(n)$ time, so the total is $O(n^3)$.

**Optimal approach:** I present two steps, because the interview asks for them in this order.

*Step 1, expand around centers.* Every palindrome has a center. The center is a character when the length is odd, and it is the gap between two characters when the length is even. Start at each center and grow outward while the two end characters match. There are $2n-1$ centers for $n \ge 1$, and each one makes at most about $n/2$ comparisons. This takes $O(n^2)$ time and $O(1)$ extra space.

*Step 2, Manacher's algorithm.* The key insight is that a large palindrome is a mirror. When a new center lies inside a palindrome that we already know, the text around it repeats, in reverse, the text around its mirror position. We already know the answer at the mirror position, so we can start from it.

1. Pad the string with a separator before, between and after the characters. The string `abb` becomes `| a | b | b |`. Every palindrome now has a single position as its center, so odd and even lengths need no separate code.
2. Let `radii[i]` be the number of steps that we can grow from padded position $i$. This number equals the length of the palindrome in the original string.
3. Keep the palindrome that reaches farthest to the right. Store its `center` and its last position `edge`.
4. For a position $i$ inside the edge, the mirror is `2 * center - i`. Start with `min(edge - i, radii[mirror])`. The text beyond the edge is unknown, so the start value must stop at the edge.
5. Grow from that value while the two sides match. Update `center` and `edge` when the new palindrome reaches farther.
6. Take the largest radius $r$ at position $i$. The piece starts at index $(i - r)/2$ of the original string and has length $r$.

This is a trace of `aaa`, whose padded form has positions 0 to 6:

| $i$ | start value | radius after growing | `edge` after this step |
|---|---|---|---|
| 0 | 0 | 0 | 0 |
| 1 | 0 | 1 | 2 |
| 2 | $\min(0, 0) = 0$, because $i$ is at the edge | 2 | 4 |
| 3 | $\min(1, 1) = 1$ | 3 | 6 |
| 4 | $\min(2, 2) = 2$ | 2 | 6 |
| 5 | $\min(1, 1) = 1$ | 1 | 6 |
| 6 | 0 | 0 | 6 |

The largest radius is 3 at position 3. The start is $(3-3)/2 = 0$, so the answer is `aaa`.

**Why it is optimal:**

- **The start value is correct:** Let $m$ be the mirror of $i$, and let $d = \text{edge} - i$. When `radii[m]` is less than $d$, the palindrome at $m$ and the two characters that stop it all lie inside the known palindrome. The same characters appear in reverse around $i$, so `radii[i]` equals `radii[m]`. When `radii[m]` is at least $d$, the first $d$ steps around $i$ are certain, and the loop checks the rest.
- **The tie rule holds:** Among palindromes of equal length, a smaller start means a smaller center. Center expansion goes from left to right and accepts only a strictly longer piece. The Manacher version takes the first center that has the largest radius. Both therefore return the leftmost piece.
- **Linear time is needed in the worst case:** Take the input of $n$ copies of `a`, whose answer is the whole string. Suppose that a deterministic algorithm stops without reading some position $j$ that is not the exact middle. Change position $j$ to `b`. The algorithm sees the same characters and still returns all $n$ positions. The changed string is not a palindrome, because position $n-1-j$ still holds `a`. A correct algorithm must therefore read at least $n-1$ characters of this input, which gives a worst case of $\Omega(n)$. Manacher's algorithm matches this bound.

**Complexity:**

| Method | Time | Extra space |
|---|---|---|
| Expand around centers | $O(n^2)$ | $O(1)$ |
| Table of ranges | $O(n^2)$ | $O(n^2)$ |
| Manacher's algorithm | $O(n)$ | $O(n)$ |

The returned piece is not counted as extra space. No function uses recursion, so Python's default recursion limit of 1000 does not matter.

**Variants:** The sources show no variant. These five are mine.

- **Table version:** `is_pal[left][right]` is true when two conditions hold. The end characters are equal, and either the length is at most 2 or `is_pal[left+1][right-1]` is true. Fill the table by increasing length, because each entry needs a shorter one. This version is useful when the interviewer asks for the recurrence.
- **Every longest piece:** Compute all radii, take the maximum, and list the start of every center that reaches it. The time is $O(n)$, and the list can hold up to $n$ starts, as in `abcd`.
- **Count:** A center whose longest palindrome has length $r$ also holds lengths $r-2$, $r-4$ and so on. That gives $\lceil r/2 \rceil$ non-empty pieces. The sum over all centers is the answer in $O(n)$ time, even though the count itself can be $n(n+1)/2$.
- **Range queries:** The piece `s[left:right]` has its center at padded position `left + right`. It is a palindrome exactly when the radius there is at least `right - left`. The setup takes $O(n)$ time and each query takes $O(1)$ time. The code checks the range first, because a negative index in Python reads from the end of the list.
- **Text in chunks:** See follow-up 5.

**Follow-ups:** The first one comes from the sources, and the second comes from their practice advice. I wrote the other questions and all of the answers.

1. **Manacher's algorithm:** Step 2 above is the answer. State the radius definition and the index mapping before you write code, because most bugs come from mixing padded and original positions.
2. **Why the nested loop is linear:** I count comparisons. A failed comparison ends the inner loop, so there is at most one for each of the $2n+1$ positions. A successful comparison moves the edge to the right by at least one. The reason is that growth can succeed only from the edge or beyond it, since a mirror radius that stops strictly inside the edge is already final. The edge starts at 0 and never passes $2n$, so there are at most $2n$ successes. The total is at most $4n+1$. Two separators always match, so every failure is between two characters. At most $n$ of the successes are between characters, which gives at most $3n+1$ character comparisons. A test counts those and checks this smaller bound.
3. **The separator appears in the input:** The answer is still correct when both ends of the loop have an index check. Positions $i-k$ and $i+k$ are both even or both odd, so a separator is only compared with a separator. The code uses `None` as the separator to make this plain. End sentinels such as `^` and `$` are different. They replace the index checks, so they must not appear in the input.
4. **A method below quadratic time without Manacher:** Use a rolling hash of the string and of its reverse. If a center allows radius $r$, it allows every smaller radius, so I can use binary search at each center. The time is $O(n \log n)$. Two different pieces can share a hash, so a radius can come out too large. Equal pieces share a hash every time, so a radius never comes out too small. I therefore check the final piece directly. If it is a palindrome, the answer is correct, and if not, I repeat the search with a new random base.
5. **Characters arrive one at a time:** Keep the smallest center whose palindrome reaches the current end. That is the longest palindrome that ends at the end of the text. A new character either extends it, or its radius becomes final and I move to the next center with the same mirror rule. The center only moves right, so the total time is $O(n)$ for all $n$ characters. One single character can still take $O(n)$ time. The class `PalindromeStream` does this, and it stores the whole text and all radii in $O(n)$ space.
6. **Longest palindromic subsequence:** Skipping characters breaks the idea of a contiguous center, so neither method applies. I would use a table over ranges. When the two ends match, the value is 2 plus the value of the inner range. When they differ, it is the larger value after dropping one end. This takes $O(n^2)$ time, and two rows are enough when only the length is needed.
7. **Unicode:** Python compares code points. An accented letter can be one code point or a letter plus a combining mark, and an emoji can be a sequence of code points. I would normalize the text, split it into user-visible characters with a library, and run the same algorithm on that list. `palindrome_radii` already accepts any sequence.

**Pitfalls:**

- Checking only odd centers fails on `noon`, because the best piece found is a single character.
- The expansion loop stops one step too far on both sides. The piece is `s[left+1:right]`, and its length is `right - left - 1`.
- Using `>=` in the comparison of lengths returns a later piece on a tie. The input `abcd` then gives `d`.
- Leaving out the minimum with `edge - i` claims a match beyond the known text. The input `ababbb` then gives `babbb`, which is not a palindrome.
- Copying the mirror value and never growing is wrong when the mirror palindrome reaches the edge. In `aaa`, position 3 starts at 1 and must grow to 3.
- Finding the longest common substring of `s` and its reverse is not a correct method. For `abacdfgdcaba` the common piece is `abacd`, but the longest palindrome is `aba`.
- Filling the table row by row from the top reads inner entries before they are set.

The older solution in the legacy bank gave the same answers as this code on 20,000 random strings, for both the quadratic and the linear version.

**How to say it in the interview:**

1. "I will confirm the contract first. The piece is contiguous, the leftmost piece wins a tie, and the empty string gives the empty string."
2. "Checking all pieces takes cubic time. Every palindrome has a center, so I can grow from each of the $2n-1$ centers in quadratic time and constant extra space."
3. "I will write that version now and trace `noon` for the even case, `abcd` for the tie and a single character."
4. "For the linear version, I pad the string so that every palindrome has one center. The radius in the padded string equals the length in the original string, and the start is the center minus the radius, divided by two."
5. "Inside the palindrome that reaches farthest right, I copy the mirror radius, but only up to the edge. Then I grow and move the edge."
6. "Each success moves the edge to the right and each position fails at most once, so the time is linear. The space is linear as well. I will trace `aaa`, because it uses both the copy and the growth."
