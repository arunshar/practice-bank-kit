# w006 solution: regular expression matching with dot and star

The Jun 2026 report describes this round as string dynamic programming with pattern matching. The reporter had practiced graph problems and little dynamic programming, and said that this part went poorly. The Jul 2026 question page tags the problem with dynamic programming and recursion. It solves the problem by storing results for pairs of positions, which the top-down form below shows.

**Clarifying questions:**

- Must the pattern cover the whole text, or may it match a piece? The source says the whole text.
- Does the star repeat the element before it, or does it stand alone as in file names? The source says that it repeats the element before it, zero or more times.
- May the copies under `.*` be different characters? They may, because each copy of the dot is chosen separately.
- Can the text or the pattern be empty? I assume that both can.
- Can the pattern be malformed, for example `*a` or `a**`? The source does not say, and I raise `ValueError`.
- How long are the inputs? The answer decides whether a plain recursive solution is acceptable.

**Brute force:** Recurse on the first pattern element. If the element has no star, it must fit the first character, and the rest must match the rest. If it has a star, try zero copies, then one copy, then two, until a character does not fit. This is correct, but it solves the same subproblem many times. For the text $a^n$ and the pattern `a*` repeated $k$ times followed by `b`, it tries every way to split up to $n$ characters among $k$ stars. That is $\binom{n+k}{k}$ ways, which is exponential when $k$ grows in proportion to $n$.

**Optimal approach:** First split the pattern into elements, where each element is a symbol plus a flag that says whether it is starred. The key insight is that the future depends on only two numbers: how many characters are used and how many elements are used. It does not matter how the earlier elements shared the earlier characters.

Let $D[i][j]$ be true when the first $j$ elements can produce exactly the first $i$ characters. Let "fits" mean that element $j$ is a dot or equals character $i$.

- The base value is $D[0][0] = \text{true}$. For $i > 0$, $D[i][0]$ is false.
- If element $j$ has no star, then $D[i][j] = \text{fits} \land D[i-1][j-1]$.
- If element $j$ has a star, then $D[i][j] = D[i][j-1] \lor (\text{fits} \land D[i-1][j])$.

The starred case has two choices. The first choice uses zero copies, so element $j$ disappears. The second choice lets one copy take character $i$, and $j$ stays the same because the element may take more. For $i = 0$, only the zero-copies choice exists. An element without a star needs one character, so $D[0][j]$ is false for it.

Here is the table for the text `goo` and the pattern `go*o`. Its elements are `g`, `o*` and `o`.

| Characters used | no elements | `g` | `o*` | `o` |
|---|---|---|---|---|
| none | T | F | F | F |
| `g` | F | T | T | F |
| `go` | F | F | T | T |
| `goo` | F | F | T | T |

The bottom right cell is true, so the text matches. Each row needs only the row above it, so the code keeps one old row and one new row.

**Top-down form:** The source works from the other end. Let `rest(i, j)` be true when the pattern from index `j` onward describes all of the text from index `i` onward. Here `j` counts raw pattern symbols, so a starred element moves `j` by two.

```python
from functools import lru_cache

def match_by_suffixes(s: str, p: str) -> bool:
    """Return True when p describes all of s. Assumes that every "*" has an element before it."""

    @lru_cache(maxsize=None)
    def rest(i: int, j: int) -> bool:
        # rest(i, j) is True when p[j:] describes all of s[i:].
        if j == len(p):
            return i == len(s)
        fits = i < len(s) and p[j] in (".", s[i])
        if j + 1 < len(p) and p[j + 1] == "*":
            return rest(i, j + 2) or (fits and rest(i + 1, j))
        return fits and rest(i + 1, j + 1)

    return rest(0, 0)
```

I ran this version against `is_full_match` on 20,000 random short inputs, and the two agreed on all of them. It stores up to $(n+1)(p+1)$ results, where $p$ is the raw pattern length, so it takes $O((n+1)(p+1))$ time and space. The source gives the same cost as the product of the two lengths. Each character or element that it passes adds one nested call. On Python 3.14 with the default limit of 1,000 frames, it raised `RecursionError` for a text of 1,000 copies of `a` with the pattern `a*`. It is quick to write on a whiteboard. I prefer the two-row table for the final code, because the table uses less memory and does not recurse.

**Why it is optimal:** The table is correct by induction on $i + j$, because the two starred choices cover every way the last element can act. Any correct method must read all input in the worst case. When the pattern has no special symbols and equals the text, changing one unread character changes the answer, so $\Omega(n + m)$ is a lower bound. The table takes $O(nm)$, which is above that bound. I do not claim that $nm$ is the best possible, and Follow-up 5 shows a word-level speedup. The $O(nm)$ table is the standard answer to give in the interview.

**Complexity:** Let $n$ be the text length and $m$ the number of pattern elements. The raw pattern has at most $2m$ symbols, so parsing takes $O(m)$ time. The table has $n+1$ rows of $m+1$ cells, and each cell takes constant time. The total is $O((n+1)(m+1))$ time, which is $O(nm)$ when neither input is empty. The two rows and the parsed pattern take $O(m+1)$ space. No function in `solution.py` recurses, so long inputs do not reach Python's recursion limit.

**Variants:**

1. **More marks:** For `+`, the element takes its first copy from $D[i-1][j-1]$ or another copy from $D[i-1][j]$, and zero copies are not allowed. For `?`, it takes zero copies from $D[i][j-1]$ or its only copy from $D[i-1][j-1]$. The cost stays the same.
2. **Match anywhere:** A piece may start at any position, so set $D[i][0]$ to true for every $i$. A piece may end at any position, so return True as soon as the last cell of any row is true. Under these rules, this equals a full match with `.*` added on both sides, because a dot here matches a newline too. Testing every start separately can add a factor of up to $n$.
3. **File-name patterns:** The same table works, but a greedy method needs only $O(1)$ extra space for its indexes. The last line of my code slices off the unread end of the pattern, and that copy can take $O(m)$ space. An index loop over the same symbols avoids the copy. Match symbols from left to right and remember the latest `*`. On a mismatch, let that star cover one more character and retry the part after it. Earlier stars never need another try. The greedy method placed the part before the latest star as early as it can go, and the latest star can absorb any extra characters. The worst case is still $O(nm)$, for example the text $a^n$ with the pattern `*` followed by many copies of `a` and one `b`. This shortcut does not carry over to the base problem, because `a*` can absorb only copies of `a`.

**Follow-ups:**

1. **Memory:** A full table takes $O(nm)$. Each row depends only on itself and the row above, so two rows are enough and memory falls to $O(m)$. A single row also works if you save the old diagonal value before you overwrite it. I prefer two rows in an interview, because they are easier to check.
2. **Try-every-choice cost:** It explores $\binom{n+k}{k}$ splits, as computed above. This matters in real systems, because a user-supplied pattern can freeze a backtracking engine. Storing results per $(i, j)$ fixes the time, but a recursive version can still exceed the recursion limit. The bottom-up table fixes both.
3. **Reporting coverage:** Keep the full table. Start at $D[n][m]$ and step backward through true cells. For an unstarred element, move to $(i-1, j-1)$. For a starred element, move to $(i-1, j)$ if the character fits and that cell is true, and otherwise move to $(i, j-1)$. When $i = 0$, only the move to $(i, j-1)$ exists, so test $i > 0$ before you read row $i-1$. The first choice gives the later elements as many characters as possible, so ask which split the caller wants when several exist. The backward pass takes $O(n + m)$ steps, and the table needs $O(nm)$ space.
4. **Streams and many texts:** The current row is the complete state. For a stream, keep one row, update it in $O(m)$ per character, and read the last cell whenever an answer is needed. For many texts, parse the pattern once. You can also cache the step from one row and character to the next row, which builds a deterministic automaton as needed. A cached step takes about constant time, but there can be up to $2^{m+1}$ different rows, so the cache needs a size limit.
5. **Long patterns:** Store the row as bits of an integer. Build one mask per character that marks the elements it fits. One step is then a few shifts and bitwise operations, plus an addition whose carry passes through runs of starred elements. With $w$-bit machine words, the time is $O(n \lceil m / w \rceil)$ after the masks are built. I have not coded this version here.
6. **Testing:** I start with hand-made cases. The preparation advice in the source names four kinds: empty strings, zero copies, repeated starred elements such as `a*a*`, and patterns that describe only a prefix of the text. I add a star that must give characters back, `.*` in the middle, and a malformed star. Then I compare random short inputs over a two-letter alphabet with a small recursive matcher. A small alphabet makes matches common. Python's `re.fullmatch` with `re.DOTALL` is a second reference for these symbols. Last, I run the many-stars input as a speed test.
7. **Meaning of each state:** I say the sentence first and write the code second. In the table, $D[i][j]$ means "the first $j$ elements can produce exactly the first $i$ characters", and the answer is $D[n][m]$. In the top-down form, `rest(i, j)` means "the pattern from $j$ onward describes all of the text from $i$ onward", and the answer is `rest(0, 0)`. Each case then follows from the sentence. The star case asks whether the element takes no more characters or takes this one. The base case of `rest` is the end of the pattern, which succeeds only when the text has also ended. The end of the text is not a base case, because a remaining `a*b*` can still cover nothing.

**Pitfalls:**

- Many people treat `*` as a stand-alone wildcard. In the base problem, it changes the element before it.
- The first row is easy to get wrong. The empty text can match `a*b*`, so that row is not all false after the first cell.
- In the starred case, the "one more copy" choice reads $D[i-1][j]$. Reading $D[i-1][j-1]$ allows at most one copy.
- The zero-copies choice must apply even when the character fits. The text `a` with `aa*` needs it, because the plain `a` takes the only character.
- A text can contain `*` or `.`. Compare against pattern symbols only, and never treat a text character as special.
- If you index the raw pattern instead of parsing it first, the starred case looks two positions back. A pattern that starts with a star then gives the index $-1$, and Python reads the end of the list without an error.
- In the top-down form, check both indexes before you read them. Read `p[j + 1]` only when `j + 1 < len(p)`, and read `s[i]` only when `i < len(s)`.
- Do not return False as soon as the text ends. The text `a` matches `ab*`, because the rest of the pattern can cover nothing.
- A match of a prefix is not enough. The text `aab` does not match `a*`, so read the last cell of the last row only.
- `a*` must not take the greedy maximum, because `aaa` matches `a*a` only when the star leaves one character.

**How to say it in the interview:**

1. "Let me confirm the rules. The star repeats the element right before it, and the pattern must cover the whole text."
2. "The direct solution tries every number of copies for each star. It is correct, but it repeats work and can take exponential time."
3. "The rest of the match depends only on how many characters and how many elements are used. So I define $D[i][j]$ as whether the first $j$ elements can produce exactly the first $i$ characters."
4. "Without a star, I need a fit and the diagonal cell. With a star, I either skip the element, which is the cell to the left, or let it take this character, which is the cell above."
5. "I will trace `goo` against `go*o`. The first row shows what can match the empty text, and the bottom right cell is the answer."
6. "This takes $O(nm)$ time. Each row needs only the previous one, so space is $O(m)$. I would test empty inputs, zero copies, repeated starred elements, a pattern that describes only a prefix, a star that gives a character back, and a pattern with many stars."
