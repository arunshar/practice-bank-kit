# p008: Palindrome check and a 0 to 100 closeness score

**Metadata:** kind coding | topic two pointers and sliding window | roles Software QA Engineer (Accessories) for Parts 1 and 2, and Software Engineer for the clean check | level not tagged | rounds: onsite team round with two team members (Parts 1 and 2), and phone screen (clean check) | difficulty easy for the clean check, and not tagged for Parts 1 and 2 | frequency single report for the clean check | reported Apr and Sep 2026 | mentions 3

**Source:** Three reported Apple interviews.

- **Parts 1 and 2 (two reports, Sep 2026):** Both reports also carry a "2026 (Jan - Mar)" tag, so the interviews may have taken place earlier in the year. They may describe the same opening.
- **Clean check (one report, Apr 2026):** This question was asked in a software engineer phone screen, outside the Accessories QA loop. The source gives the full statement, two examples and the limits. It has no scoring part.

## Problem

The Accessories QA question has two parts. The clean check is a separate question.

**Part 1, exact check:** You read one string `s` from one line of input. Print `true` when the string reads the same from left to right and from right to left. Print `false` otherwise. Upper and lower case are different characters here, and spaces and punctuation count like any other character.

**Part 2, closeness score:** Many strings are almost palindromes. Design and build a scorer that accepts any string and returns a number from 0 to 100.

- A score of 100 means that the string fully meets your definition of a palindrome.
- A score of 0 means that the string shows no useful palindrome structure.
- A score in between means that the string is an imperfect palindrome.

You must also defend the design. Cover these points:

1. State your definition of a palindrome. Say what happens to case, spaces and punctuation.
2. Name the aspects that you measure. Candidates include how many mirrored characters agree, how many replacements, insertions or deletions a repair needs, the effect of length, and a penalty for noise.
3. Give each aspect a weight and explain why that weight makes sense.
4. Say how you treat odd and even lengths, the empty string, special characters and very long strings.
5. Show how a QA team can read the score, set a pass threshold on it, and compare it between two software versions.
6. Give the time and space cost, and explain your choices for strings of millions of characters.
7. Show the scores of at least three strings of different types.

**Clean check (software engineer phone screen):** You receive a string `s`, and you decide whether it is a palindrome under a looser rule than Part 1. Only letters (A to Z and a to z) and digits (0 to 9) count here. Skip every other character, and treat an upper case letter as equal to its lower case form. The answer is `true` or `false`.

The source gives no function name, so this bank uses `is_clean_palindrome(s)`.

## Examples

**Part 1, from the source:**

| Input | Output |
|---|---|
| `racecar` | `true` |
| `apple` | `false` |

**Part 2, from the source:** The source ignores case and keeps only letters and digits. It describes the last two results in words and gives no exact number.

| Input | Expected result |
|---|---|
| `RaceCar` | 100 |
| `abca` | a middle score, because one of the two mirrored pairs differs |
| `abcdef` | a score near 0, because every mirrored pair differs |

**Part 2, written for this bank:** These numbers follow the scoring rule in the Assumptions section. Another rule that you can defend may give other numbers.

| Input | Score |
|---|---|
| `abca` | 50 |
| `abcdef` | 0 |
| `A man, a plan, a canal: Panama` | 100 |
| `xabcba` | 20 |
| `kayakk` | 43 |
| `ab` | 0 |
| (empty string) | 100 |
| `?!` | 100 |

**Clean check:** The first two rows come from the source, and the others were written for this bank.

| Input | Output | Reason |
|---|---|---|
| `Was it a car or a cat I saw?` | `true` | The letters that count are `wasitacaroracatisaw`. |
| `tab a cat` | `false` | The letters are `tabacat`, and `b` does not match `c`. |
| `RaceCar` | `true` | Case does not count. |
| `0P` | `false` | Both characters count, and they differ. |
| `1a2!` | `false` | The characters that count are `1a2`. |
| `?!` | `true` | Nothing is left to compare. |

## Constraints

- In Part 1, the length of `s` is from 0 to 100,000, and all characters are printable ASCII.
- In Part 2, the string is arbitrary, and it can hold millions of characters.
- The Part 2 score must stay between 0 and 100, and a person must be able to explain it.
- In the clean check, the length of `s` is from 1 to 1000, and all characters are printable ASCII. These limits come from the source.

## Variants

These belong to Part 2.

1. **Percentage of palindromic content:** One report describes the task as grading a string by the percentage of it that is palindromic. Under this reading, return the share of the cleaned text that lies inside its longest contiguous palindromic block.
2. **Edits divided by length:** The source suggests a blend of 70 percent mirrored pair score and 30 percent edit score. Its edit score is $100 \cdot (1 - \text{edits} / \max(1, n))$ for a cleaned text of length $n$. Compute this blend and check it against the `abcdef` example.
3. **Insertions and deletions only:** Count edits without allowing a replacement.

## Follow-ups

The first two come from the reports. The third and fourth come from the points that the source asks a candidate to cover. The last three were added for this bank.

1. A string is an imperfect palindrome. How would you score it?
2. From which aspects would you judge the match, and what weight would each one get?
3. How do you keep the scorer fast on strings of millions of characters?
4. How would a QA team set thresholds and compare scores between two versions?
5. How would you test the scorer itself?
6. How would you choose the weights with data?
7. In the clean check, can you avoid a second copy of the string? What changes when the text may hold letters outside ASCII?

## Assumptions

1. **Wording of Part 1:** The source rewrote the interview question, so the exact spoken wording is not confirmed. This bank keeps the case-sensitive version that uses every character. The source labels Part 1 with the name of the classic problem that ignores case and punctuation, and that problem is the clean check above. Ask which rule applies.
2. **Input line:** One line ending (`\n` or `\r\n`) is not part of the string. Leading and trailing spaces are part of it. An empty line gives `true`.
3. **Cleanup in Part 2:** Case is ignored, and only letters and digits of any script are kept. An accented letter counts as one letter when Unicode has a single character for it, and otherwise the accent is removed. The rule follows Python's `isalnum`, so number signs such as ½ also stay. The number of removed characters is reported and does not change the score. A switch turns the cleanup off.
4. **Pairs:** A cleaned text of length $n$ has $P = \lfloor n / 2 \rfloor$ mirrored pairs. The middle character of an odd length belongs to no pair, and it never costs anything.
5. **Two aspects:** $M$ is the number of pairs that differ. $E$ is the fewest single-character insertions, deletions or replacements that turn the cleaned text into some palindrome. The pair score is $100(1 - M/P)$, and the edit score is $100(1 - E/P)$.
6. **Weights:** The final score is 70 percent pair score and 30 percent edit score by default. The pair weight is a whole number from 0 to 100, and the edit weight is the rest. Any other weight raises `ValueError`.
7. **Rounding:** The score is a whole number, and an exact half rounds up. A text with any differing pair scores at most 99. A text whose exact score is above 0 scores at least 1.
8. **No pairs:** A cleaned text with zero or one character scores 100. The report shows a pair count of 0, so a caller can treat the case separately.
9. **Edit budget:** The scorer looks for at most 200 edits by default. When the text needs more, the report shows no edit count, and $M$ takes the place of $E$. A negative budget raises `ValueError`.
10. **Mismatch list:** The report lists the first 20 differing pairs, from the outside in. Positions refer to the cleaned text and start at 0.
11. **Longest block:** The leftmost block wins a tie. The percentage rounds a half up, it is 100 only for a full palindrome, and an empty cleaned text gives 100.
12. **Clean check:** The source does not say what to return when no letter or digit is left. This bank returns `true`. The code also accepts an empty string and longer strings. A character outside ASCII is skipped, even when it is a letter or digit of another script. This rule is stricter than the cleanup of Part 2, and both rules agree on ASCII text.
