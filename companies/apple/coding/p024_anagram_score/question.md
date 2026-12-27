# p024: Anagram check with an imperfection score

**Metadata:** kind coding | topic arrays, hashing and prefix sums | role Software QA Engineer (Accessories) | level not tagged | round: algorithm round, probably the next-day round with two San Diego team members | reported Sep 2026 | mentions 1

**Source:** A reported Apple interview (Sep 2026). The report also carries a "2026 (Jan - Mar)" tag, so the interview may have taken place earlier in the year. Only a short summary was available. It names the task, the scoring discussion and two scores. The function signatures, the limits and most of the examples below were written for this bank.

## Problem

**Part 1, exact check:** You receive two strings. Return `True` when they are anagrams, and `False` otherwise. Two strings are anagrams when they use the same characters and each character appears the same number of times in both. The order of the characters does not matter.

**Part 2, imperfection score:** Many pairs are almost anagrams. Design a score that says how close a pair is, and then write the code for it. A perfect anagram gets the top score, and each character that is off lowers the score. The report says that this discussion took most of the time.

Your design should answer these questions:

1. What counts as one character being off?
2. What is the score measured out of, and what happens when the strings are short or very long?
3. What evidence does the score return, so that a reader can see why a pair lost points?
4. Which score do two empty strings get?

## Examples

**From the source:** The report gives scores and no strings.

| Situation | Score |
|---|---|
| The pair is one character short of an anagram | 9/10 |
| The pair is two characters short of an anagram | 8/10 |
| The pair is further away | the score keeps falling in the same way |

**Part 1, written for this bank:**

| First | Second | Result |
|---|---|---|
| `listen` | `silent` | `True` |
| `aab` | `abb` | `False` |
| `abc` | `abcc` | `False` |
| `Ab` | `ab` | `False` |
| (empty) | (empty) | `True` |

**Part 2, written for this bank:** These numbers follow the two scoring rules in the Assumptions section. Another rule that you can defend may give other numbers.

| First | Second | Steps away | Score relative to length | Score out of ten |
|---|---|---|---|---|
| `abcdefghij` | `ihgfedcba` | 1 | 9/10 | 9 |
| `abcdefghij` | `hgfedcba` | 2 | 8/10 | 8 |
| `listen` | `silent` | 0 | 1 | 10 |
| `abcd` | `abc` | 1 | 3/4 | 9 |
| `abcd` | `abce` | 1 | 3/4 | 9 |
| `aab` | `abb` | 1 | 2/3 | 9 |
| `abc` | `xyz` | 3 | 0 | 7 |
| (empty) | (empty) | 0 | 1 | 10 |

## Constraints

The source states no limits. This bank uses the following ones.

- Each string has from 0 to 1,000,000 characters.
- The strings may hold any Unicode characters, so do not assume the letters a to z.
- The two strings may have different lengths.

## Variants

The source describes no variant beyond the score itself. All five variants below were written for this bank.

1. **Fixed ten-point scale:** Every step away costs one point out of ten, whatever the length is.
2. **Whole percent:** Return a whole number from 0 to 100. A pair that is not an anagram must never show 100.
3. **Phrases:** Ignore case, spaces and punctuation, so that `Dormitory` and `Dirty room!` match.
4. **Different costs:** A missing character, an extra character and a replaced character each have their own cost.
5. **Live updates:** Characters are added to or removed from either string one at a time. Give the current score after each change.

## Follow-ups

1. How would you structure the score for a pair that is not a perfect anagram? This one comes from the source, and the rest were written for this bank.
2. Why did you choose that denominator, and which other scores did you reject?
3. How would a QA team use the score to pass or fail a test?
4. What changes when the strings are too long for one machine's memory?
5. How would you test the scorer?

## Assumptions

- **Exact characters:** Case, spaces and punctuation all count in the base problem. A character is one Unicode code point. Only the phrase variant cleans the text.
- **One step:** One step adds, removes or replaces one character. Moving a character is free, because order does not matter in an anagram. A replaced character is therefore one step.
- **Meaning of "short":** The source says only that the pair is one character short. We count a missing, an extra and a wrong character in the same way.
- **Score relative to length:** The score is $(L - D)/L$. $L$ is the length of the longer string, and $D$ is the smallest number of steps. This matches the source when the longer string has ten characters.
- **Score out of ten:** The score is $10 - D$, and it stops at 0. This matches the source at every length. The source does not say which rule was meant, so the bank builds both.
- **Order of the arguments:** Swapping the two strings does not change either score. The variant with different costs is the exception. There the second string is the one under repair.
- **Empty strings:** Two empty strings are anagrams and get the top score. An empty string against a non-empty one gets 0 on the relative scale.
- **Rounding:** The relative score is an exact fraction. The whole percent rounds down.
- **Phrase cleaning:** Only letters and digits stay, in any script, together with the marks attached to them. Accented letters keep their accents, so `é` and `e` are different. Number signs such as `²` count as digits.
- **Costs:** Each cost is a positive whole number. The score is 1 minus the cheapest repair cost, divided by the repair cost of two strings with the same lengths and nothing in common.
- **Bad input:** A bad cost, an unknown side, text that is not exactly one character, and the removal of an absent character all raise `ValueError`.
- **The round:** Another report from the same team mentions a map problem in its next-day round. It may be this question, but no page confirms that.
