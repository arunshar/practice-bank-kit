# w079: Place the divider of a two-column table, solution

**Clarifying questions:**

1. Is the goal the taller column or the sum of both heights? The source says to ask this, and the two goals need different algorithms.
2. Is a word's width its number of characters, with one space between words and none after the last word?
3. Does the divider take any width? Are positions integers?
4. What do I return when the longest words do not fit side by side?
5. Which position do I return when several are equally good?
6. Can a column be empty?

**Brute force:** Try every legal position and wrap both columns each time. With $K$ words in total and $N$ legal positions, this costs $O(NK)$ time, where $N \le W + 1$. It is correct for both goals, and the test file uses it as the check.

**Optimal approach:** Let $L(w)$ be the height of the left column at position $w$, and let $R(w)$ be the height of the right column there.

- **Wrapping is monotone:** Greedy wrapping places at least as many words on the first $i$ lines as any other way to break the text. A wrap for a narrow column is also a legal wrap for a wider one. More width therefore never adds a line. So $L(w)$ never rises as $w$ grows, and $R(w)$ never falls.
- **Key insight:** The question "is the left column no taller than the right one?" is false for small $w$ and true from some point on. It changes at most once, so binary search finds the first true position, which I call the crossover $c$.
- **Only two heights matter:** From $c$ on, the table height is $R(w)$, which never falls, so $c$ is the best position on that side. Before $c$, the table height is $L(w)$, which never rises, so $c - 1$ is as good as any position on that side.
- **Ties:** If $c - 1$ gives a height no greater than $c$, the answer lies on the left side. A second binary search finds the smallest position whose left height equals $L(c - 1)$. If $c$ is strictly better, or if nothing lies before it, the answer is $c$.

In Example 1 the crossover is 15, where both columns have 3 lines. Position 14 has height 4, so 15 wins.

**Why not ternary search on the table height?** The height has flat parts, and equal probes on two flat parts do not say which side to drop. Take `aa aa a` against `b b bb` with $W = 13$. The heights at positions 2 to 11 are 3, 3, 2, 2, 2, 1, 2, 2, 2, 3. Probes at 5 and 8 both give 2. If the code keeps the left part, its next probes at 4 and 6 also give 2, and keeping the left part again loses the best position, 7. The crossover search compares the two columns with each other, so flat parts do not hurt it.

**Why it is optimal:** The two cases above cover every legal position, so the result is a true minimum. Any algorithm must look at each word, because an unread word could be longer than the whole table and change the answer to `None`. So $\Omega(K)$ is a lower bound. I do not claim that the extra $\log W$ factor is necessary.

**Complexity:** $K$ is the number of words in both columns, and a word's length is read in $O(1)$.

| Function | Time | Extra space |
|---|---|---|
| `wrap` | $O(K)$ for its own words | $O(K)$ for the lengths |
| `best_divider` | $O(K \log W)$ | $O(K)$ |
| `best_divider_sum` | $O(D \, K \log W)$ | $O(K)$ |
| `column_widths` | $O(K \log n \log T)$ | $O(K)$ |

Here $D$ is the number of different heights that the left column takes, $n$ is the number of words in the longest column, and $T$ is the largest number of characters that one column needs on a single line. The last row assumes that there are at most $K$ columns.

**Variants:**

1. **Sum of heights:** Binary and ternary search are not safe here. $L$ falls in steps and $R$ rises in steps, so their sum can go down and up several times. The sums 5, 6, 4 in the question show two separate low points.
   - Moving right can lower the sum only where $L$ drops. So the smallest best position is either the first legal one or a position where the left column loses a line.
   - The code visits only those positions. From each one, a binary search finds the next drop of $L$, and one wrap gives the right height.
   - If the left column has words, $D$ is at most their number. It is also at most the number of legal positions, and it is $O(\sqrt{T_L})$, where $T_L$ is the length of the left text on one line. Two neighboring lines and the space between them always need more than $w$ characters, so the height is at most $2T_L/(w+1) + 1$. Widths up to $\sqrt{T_L}$ give at most $\sqrt{T_L}$ heights, and larger widths give heights of at most $2\sqrt{T_L} + 1$.
   - Checking every position costs $O(WK)$ and needs less code. I would offer it first when $W$ is a terminal width such as 200.
2. **More than two columns:** There is no single crossover now, so I search over the height. For a height $h$, each column has a narrowest width that keeps it within $h$ lines, and a binary search finds it. The height $h$ is possible exactly when these widths add up to at most $W$. A larger $h$ never needs more width, so an outer binary search finds the smallest possible $h$.

**Follow-ups:**

1. **Trailing space:** "If a space also follows the last word, each word of length $x$ needs $x + 1$ units and a line holds $w$ units. That is the same as my rule with a column that is one unit narrower. If both columns hold words, I call `best_divider` with $W - 2$ and add 1 to the answer." A test checks this against a direct count.
2. **A word that is too long:** "I compute the legal range first, from the longest word on each side. If the range is empty, I report it and do not search. If the product wants a result anyway, I would agree on a rule such as breaking the word, and that changes `wrap`. The height stays monotone if a long word starts on a new line and is cut into full lines. It can rise if the long word first fills up the line before it, so the binary search is then unsafe. For the words `b caacca c`, that rule gives 2 lines at width 5 and 3 lines at width 6."
3. **Divider width:** "I subtract its width from $W$ and solve the same problem. For a divider such as ` | ` the subtraction is 3."
4. **Proportional font:** "I measure each word and the space once and pass numbers in place of character counts. Integer pixels need no other change. With fractions, I search over the widths at which a line can gain a word, or I stop at a small tolerance."
5. **One word changes:** "The search runs again, but the other column's lengths stay. I can cache the heights that the unchanged column had at the probed widths. With running totals of the lengths, a wrap with $H$ lines takes $O(H \log K)$ by finding each line end with binary search. That helps when lines are long, and an edit in the middle still updates the totals after it."

**Preparation notes from the source:**

- Write `wrap` as a separate function and test it first.
- Practice the two forms of binary search, first true position and last true position, until the boundaries need no thought.
- Keep these test inputs ready: a column with one word, words of equal width, and one column that is always the taller one.

**Pitfalls:**

- Do not count a space before the first word of a line. This shifts every width by one.
- The crossover may not exist. The left column can be taller at every legal position, so the search range must include one position past the end.
- Check $c - 1$ as well as $c$. In Example 2, $c$ is 8 with height 4, and position 7 has height 3.
- Validate the longest words first. A wrap at an illegal width gives a meaningless line count.
- Do not reuse the binary search for the sum without an argument. Say aloud why it fails.

**How to say it in the interview:**

1. "First, is the height the taller column or the sum? I will start with the taller column."
2. "I will write `wrap(words, width)` and test it at an exact fit."
3. "More width never adds lines. So the left height falls and the right height rises as the divider moves right."
4. "I search for the first position where the left column is no taller, and I compare it with the position just before it."
5. "That is $O(K)$ per wrap and $O(\log W)$ wraps."
6. "For the sum, the curve can dip twice, so I check every position, or only the positions where the left column loses a line."
