# p024 solution: Anagram check with an imperfection score

**Clarifying questions:**

- Do case, spaces and punctuation count? I count every character as it is, and I offer a cleaning step for phrases.
- Which characters can appear? I assume any Unicode text, so I use a map and not an array of 26 counters.
- Does a wrong character cost one point or two? I charge one, because one replacement repairs it.
- What is the 10 in 9/10? It can be the length of the longer string or a fixed scale. I ask, and then I show both.
- What should two empty strings return? I return `True` and the top score.

**Brute force:** We can sort both strings and compare the results. This takes $O(n \log n + m \log m)$ time and $O(n + m)$ space in Python, where $n$ and $m$ are the two lengths. It is correct and short, but sorting puts the characters in an order that the question never asks for. For the score, a brute force can search over all add, remove and replace steps until the pair matches. The number of states grows very quickly, so the tests use this method on tiny strings only.

**Optimal approach:** An anagram ignores order, so the count of each character holds all the information we need.

For Part 1, return `False` when the lengths differ. Then count the characters of the first string and use up one count for each character of the second. If a character has no count left, return `False`. When every character finds a partner and the lengths are equal, nothing can be left over.

For Part 2, let $a_c$ and $b_c$ be the counts of character $c$ in the two strings. Three totals describe the pair:

- $S = \sum_c \min(a_c, b_c)$ is the number of characters that pair up.
- $M = n - S$ is the number of missing characters, which only the first string has.
- $X = m - S$ is the number of extra characters, which only the second string has.

The key insight is that one replacement repairs one missing and one extra character together. We make $\min(M, X)$ replacements, and then we add or remove what is left. The distance is

$$D = \max(M, X) = \max(n, m) - S.$$

With $L = \max(n, m)$, the score is

$$\text{score} = \frac{L - D}{L} = \frac{S}{L}.$$

The score is therefore the share of the longer string that found a partner. A pair with ten characters in the longer string and one missing gets 9/10, as in the source. The code returns a `Fraction`, so no rounding error can hide a small difference.

**Why it is optimal:** There are two claims.

1. **Smallest distance:** An added character lowers $M$ by at most 1, and a removed one lowers $X$ by at most 1. A replacement lowers each of them by at most 1. No step lowers $\max(M, X)$ by more than 1, so at least $\max(M, X)$ steps are needed. The method above uses exactly that many.
2. **Linear time when the answer is `True`:** Suppose that a correct program says `True` for some pair and never reads one of the characters. Change that character to one that differs from it. The counts no longer match, but the program sees the same input and still says `True`. This is a contradiction, so the program must read all $n + m$ characters.

**Complexity:** Let $k$ be the number of different characters in the two strings.

| Function | Time | Extra space |
|---|---|---|
| `is_anagram` | $O(n + m)$ expected, and $O(1)$ when the lengths differ | $O(k)$ |
| `anagram_distance` and the score functions | $O(n + m)$ expected | $O(k)$ |
| `compare` | $O(n + m + k \log k)$ expected, because it sorts the evidence | $O(k)$ |
| `AnagramTracker`, each call | $O(1)$ expected | $O(k)$ in total |

The time is expected because a Python dictionary uses hashing. The sort only puts the evidence in a stable order. A version that skips it drops the $k \log k$ term and takes $O(n + m)$ expected time.

**Variants:**

1. **Fixed ten-point scale:** `ten_point_score` returns $\max(0, 10 - D)$. It is easy to read, but it treats one error in 3 characters like one error in 3,000. It gives `abc` and `xyz` 7 out of 10, although they share nothing.
2. **Whole percent:** `percent_score` rounds down. With rounding to the nearest number, 999 matches out of 1,000 would show as 100, and a reader would think that the pair is perfect.
3. **Phrases:** `clean_text` folds the case, joins each letter with its accent where a joined form exists, and keeps letters and digits with their marks. A mark without a joined form, such as a Hindi vowel sign, stays as its own character. A filter that uses only `isalnum` would drop it, and then two different Hindi words could look equal. Then we run any of the other functions on the clean text.
4. **Different costs:** A replacement never needs to cost more than one removal plus one addition, so its real cost is $r = \min(\text{replace}, \text{missing} + \text{extra})$. We pay $r$ for each of the $\min(M, X)$ replacements and the single cost for the rest. The worst case has the same lengths and $S = 0$. Each shared character saves exactly $r$, so the score is $S \cdot r$ divided by the worst cost. It stays between 0 and 1.
5. **Live updates:** `AnagramTracker` stores the two count maps, the two lengths and $S$. A new character raises $S$ only when the other side has a spare copy. A removed character lowers $S$ only when that copy had a partner.

**Follow-ups:**

1. **Structure of the score:** I separate three layers. The first layer finds the evidence, which is the list of missing and extra characters. The second layer turns the evidence into a distance with a clear unit, which is one repair step. The third layer maps the distance to a scale for people. The team can then change the scale or the costs without touching the counting code. The report object returns all the evidence, so a tester can see why a pair scored 8/10.
2. **Choice of denominator:** The length of the longer string is the largest distance that a pair of these lengths can have, so 0 means that nothing matches. I rejected three other scores.
   - The Dice score divides twice the shared count by $n + m$. One missing character out of ten gives 18/19, which does not match the source.
   - The Jaccard score divides the shared count by the size of the union. It gives 9/10 for one missing character out of ten, but 9/11 for one wrong character. It charges more for a wrong character.
   - The cosine score compares only the direction of the two count vectors. It gives `ab` and `aabb` a perfect 1, although they are not anagrams.
3. **Use in QA:** I would keep the exact check as the pass rule when the product needs a true anagram. The score is useful for triage and for trends between two software versions. I would choose a threshold from labeled past cases, and I would store the evidence with each failure. An average can hide a few bad cases, so I would also report the lowest scores.
4. **Very long strings:** Counts can be added together. Each worker reads one part of a string and returns a small count map, and one step then adds the maps. The files are read as streams, so memory depends on $k$ and not on the length. The merge must finish before we take the minimum for each character, because taking it per part would miss partners in different parts.
5. **Testing:** I would check fixed examples, empty strings, repeated letters and non-English text. I would also check some general rules. The score is 1 only for true anagrams, swapping the strings changes nothing, and shuffling a string changes nothing. For random small strings, I would compare the distance with a search over real edits.

**Pitfalls:**

- Comparing the sets of characters is wrong. `aab` and `abb` have the same set and are not anagrams.
- Adding the missing and extra counts charges 2 for one wrong character. That can be a valid choice, but say it aloud.
- Walking over the characters of only one string misses the extra characters of the other.
- An array of 26 counters breaks on capital letters, spaces and accents.
- Dividing by the length fails for two empty strings.
- Dividing by the shorter length gives `abc` and `abcc` a perfect score.
- The same accented letter can be stored in two ways. The base check treats them as different, and `clean_text` joins them.

**How to say it in the interview:**

1. "I first want to confirm whether case and spaces count, and which characters can appear."
2. "Order does not matter, so I compare counts. Sorting works in $n \log n$ time, and a count map does it in linear time."
3. "I write the exact check now and test it on a match, a repeated letter, different lengths and empty strings."
4. "For the score, I define one step as adding, removing or replacing one character. The distance is the longer length minus the characters that pair up."
5. "I divide by the longer length, so one missing character out of ten gives 9/10. If you want a fixed ten-point scale, only the last line changes, but short strings then look better than they are."
6. "I return the missing and extra characters with the score, so a tester can see the reason. Next I would ask whether all errors should cost the same."
