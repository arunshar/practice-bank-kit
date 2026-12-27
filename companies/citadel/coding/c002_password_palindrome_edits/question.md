# c002: Fewest character changes that make a password follow a palindrome rule

**Metadata:** kind coding | topic two pointers and sliding window | roles SWE, quant SWE, SDE | level new grad and intern | round HackerRank online assessment, 75 minutes shared with c001, hidden tests | reported Aug 2026 and Sep 2026 | mentions 6

**Source:** a reported Citadel interview (Aug 2026, Sep 2026). The candidates gave only a one-sentence summary. The full statements below come from two later write-ups of that summary, and the two write-ups disagree on the rule. The base problem and Variant 1 cover one write-up each. Candidates said the problem is not very hard, but the hidden tests are strict about running time.

## Problem

You receive a password made of lowercase English letters and an integer $k$. The password length $n$ is a multiple of $k$.

Cut the password into consecutive blocks of exactly $k$ letters, starting at the first letter. The password is accepted when every block reads the same forwards and backwards. Different blocks may hold different text.

One change replaces the letter at one position with any other lowercase letter. Letters are never inserted, removed or moved. Return the fewest changes that make the password accepted.

Implement `min_block_changes(password, k)`.

## Examples

Example 1 comes from the source. The others are ours.

| # | password | k | answer | reason |
|---|---|---|---|---|
| 1 | `abca` | 4 | 1 | Changing `b` to `c` gives `acca`. |
| 2 | `aabb` | 2 | 0 | Both blocks, `aa` and `bb`, are already fine. |
| 3 | `abcdef` | 3 | 2 | Block `abc` needs one change and block `def` needs one change. |
| 4 | `xyz` | 1 | 0 | Every one-letter block is already a palindrome. |

## Constraints

- $1 \le k \le n \le 2 \cdot 10^5$
- $n \bmod k = 0$
- The password holds only the letters `a` to `z`.

## Variants

1. **Repeating password:** The password must also repeat with period $k$, so the letters at positions $i$ and $i + k$ are equal whenever both positions exist. Each block of length $k$ must still be a palindrome. All blocks therefore end up identical. The constraints do not change. Implement `min_periodic_changes(password, k)`.
   - The source example is `abcaabca` with $k = 4$, and the answer is 2.
   - Our example is `aabb` with $k = 2$, and the answer is 2. The base rule gives 0 on the same input.
2. **Every substring:** Every substring of length $k$ must be a palindrome, including the ones that overlap. Only a title was available for this version, so the statement is our reading of it. Here $n$ does not have to be a multiple of $k$. Implement `min_window_changes(password, k)`.
   - Our example is `abcab` with $k = 3$, and the answer is 3. One result is `ababa`.
   - Our example is `abab` with $k = 2$, and the answer is 2. One result is `aaaa`.

## Follow-ups

The source shows no follow-ups. These are ours.

1. Return an accepted password as well as the count, for the repeating rule. Among all results with the fewest changes, return the one that comes first alphabetically. Implement `repair_periodic_password(password, k)`.
2. What changes when $n$ is not a multiple of $k$ and the last block is shorter?
3. What changes when each position has its own cost of being changed?
4. The password is edited one letter at a time, and the answer is needed after each edit. How do you avoid a full recomputation?
5. Which input would tell you which rule the hidden tests use?

## Assumptions

- **Which rule is the base:** We take independent blocks as the base, because one full write-up and most of the listed titles say so. The candidates' own summary calls $k$ a period, so the repeating rule is Variant 1. The real rule is not confirmed.
- **Input format:** The two write-ups use different line orders, one with the password first and one with $n$ and $k$ first. We use plain function arguments.
- **Bad input:** An empty password, a letter outside `a` to `z`, or a $k$ that is not an integer from 1 to $n$ raises `ValueError`. Booleans are not accepted as $k$.
- **Length rule:** The base problem, Variant 1 and follow-up 1 raise `ValueError` when $n$ is not a multiple of $k$. Variant 2 accepts any $n \ge k$.
- **Single letters:** A one-letter string is a palindrome, so $k = 1$ costs 0 under the base rule and Variant 2. Under Variant 1, $k = 1$ makes every letter equal.
- **One full-length block:** When $k = n$, all three rules ask only that the whole password is a palindrome.
- **Ties:** The count does not depend on ties. Follow-up 1 breaks ties by alphabetical order.
