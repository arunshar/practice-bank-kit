# p135: Solution

The task, the first four examples and the limits come from the source. The variants and the follow-ups are mine. The edit distance table behind variant 3 comes from the edit distance entry of the amazon bank (a093).

**Clarifying questions:**

- Do equal strings count? The source says no, because zero edits are not one edit.
- Is the comparison case-sensitive?
- Can either string be empty?
- Does exchanging two neighboring characters count as one edit? I assume no.
- Do you want only yes or no, or also the edit?

**Brute force:** Make every string that is one edit away from `s`, and check whether `t` is one of them. For length $n$ and an alphabet of $a$ characters, there are about $2an$ such strings, and building and comparing each one takes $O(n)$. The total is $O(an^2)$ time. A second simple way is the full edit distance table, which takes $O(nm)$ time for lengths $n$ and $m$.

**Optimal approach:** Let `s` be the shorter string. Swapping the two strings is safe, because a delete in one direction is an insert in the other direction.

1. If the lengths differ by more than 1, return `False`.
2. Walk from the left to the first index `i` where the characters differ. If there is none, `i` is the length of `s`.
3. If the lengths are equal, the edit must be a replace at `i`. So `i` must be inside the string, and everything after `i` must match.
4. If `t` is one character longer, the edit must be an insert. So `s` from `i` on must equal `t` from `i + 1` on.

The key insight is that the first difference leaves only one edit to test for each pair of lengths.

This is the trace for `s = "ab"` and `t = "acb"`. The first difference is at `i = 1`, where `b` meets `c`. The rest of `s` is `"b"`, and the rest of `t` after the extra character is `"b"`. They match, so the answer is `True`.

**Why the first difference is enough:** For a replace, every other position must already match, so the replace can only be at the first difference. For an insert, suppose that an insert in front of some index $p$ works. Then the first $p$ characters match, so $p \le i$. The characters from $p$ on satisfy `s[x] == t[x + 1]` for every later `x`, and this includes all `x` from $i$ on. The insert in front of $i$ therefore works too. So testing $i$ alone gives the right answer, and $i$ is also the largest index that works.

**Why it is optimal:** In the worst case every character of `s` must be read. Let `s` be $n$ copies of `a`, and let `t` be the same string with one `a` changed to `b`. The answer is `True`. Suppose an algorithm does not read `s[p]`. If `t[p]` is `a`, changing `s[p]` to `c` makes two differences. If `t[p]` is `b`, changing `s[p]` to `b` makes the strings equal. The right answer becomes `False` in both cases, but the algorithm still says `True`. So $\Omega(n)$ time is needed, and the method above takes $O(n)$.

**Complexity:** Let $n$ be the length of the shorter string. The lengths are known, so a large difference is rejected in $O(1)$. Otherwise the time is $O(n + 1)$ and the extra memory is $O(1)$.

**Variants:**

| Function | Time | Extra memory |
|---|---|---|
| `is_one_edit_apart` | $O(n + 1)$ | $O(1)$ |
| `at_most_one_edit` | $O(n + 1)$ | $O(1)$ |
| `find_single_edit` | $O(n + 1)$ | $O(1)$ |
| `within_k_edits` | $O((k + 1)(n + 1))$ | $O(k + 1)$ |
| `one_edit_apart_streams` | linear in the characters read | $O(1)$ |

- **At most one edit:** Return `True` for equal strings, and use the base function for the rest.
- **Name the edit:** Keep the original order of the arguments, and use the three length cases directly. The first difference `i` is the index of the edit. The argument above shows that it is the largest index that works for an insert. The same argument with the two strings exchanged covers a delete.
- **At most `k` edits:** Use the usual distance table. Cell $(i, j)$ is the distance between the first $i$ characters of `s` and the first $j$ characters of `t`. A cell with $|i - j| > k$ has a distance above $k$, so only $2k + 1$ cells in each row matter. Cap each value at $k + 1$. Stop when a whole row is above $k$, because a later row never has a smaller minimum.
- **Two streams:** Without lengths, the first difference leaves three explanations. Each one predicts how the rest of the streams must line up.
  - A replace means that the next characters are equal at the same position.
  - An extra character in the first stream means that its next character equals the previous character of the second stream.
  - An extra character in the second stream is the mirror case.

  Keep one flag for each explanation, and keep only the last character of each stream. Return `False` when no flag is left, and `True` when both streams end and a flag is still set.

**Follow-ups:**

1. **The full distance:** With two strings of 10,000 characters, the full table has about $10^8$ cells. The direct check reads about 20,000 characters. The table also answers a harder question than the one that was asked.
2. **No valid edit is missed:** The method tests one edit only, at the first difference, and the argument above shows that this is enough. Before the first difference, all characters match already. An insert or a delete earlier than that point gives the same string as one at that point, if it works at all.
3. **Exchange of two neighbors as one edit:** Add one test for equal lengths. At the first difference `i`, check that `s[i] == t[i + 1]` and `s[i + 1] == t[i]`, and that everything from `i + 2` on matches. The index `i + 1` must be inside the strings. The time does not change.
4. **Large word list:** Store each word under several keys: the word itself, and the word with each single character removed. Make the same keys for the typed word and collect all words that share a key. Two words within one edit always share a key. For an insert or a delete, the shorter word is a key of the longer one. For a replace, removing the changed position from both words gives the same key. The opposite is not true. `"ab"` and `"ba"` share the key `"a"`, so check each candidate with `at_most_one_edit`. A word of length $L$ has up to $L + 1$ keys, which take $O(L^2)$ characters.
5. **Accents and emoji:** Python compares code points. One visible letter with an accent can be stored as one code point or as two. Normalize both strings to one form first. Some emoji still consist of several code points, so a visible change of one symbol can need several edits.

**Pitfalls:**

- Returning `True` for equal strings is wrong. The equal-length case must check that a difference was found.
- The only extra character can be at the end, as in `"abc"` and `"abcx"`. The walk then finds no difference, and the answer is still `True`.
- Checking only that the lengths differ by 1 is not enough. `"cab"` and `"ad"` differ by one in length and still need more than one edit.
- When the lengths are not equal, moving both indexes past the difference compares the wrong characters.
- Counting the differing positions works only for equal lengths.

**How to say it in the interview:**

1. "I will confirm that equal strings give false, that case matters, and that either string can be empty."
2. "The full edit distance is quadratic, and I need to know only whether it equals 1."
3. "I make `s` the shorter one. If the lengths differ by more than 1, the answer is false."
4. "I walk to the first difference. With equal lengths, I skip one character in both strings. Otherwise I skip one character in the longer string. The rest must match exactly."
5. "I will trace `ab` and `acb`, then test equal strings, an empty string, and an extra character at the end."
6. "This takes linear time and constant extra memory."
