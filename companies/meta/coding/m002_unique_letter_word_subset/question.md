# m002: Choose words with no repeated letters to cover the most characters

- **Kind:** coding
- **Topic:** backtracking and recursion
- **Difficulty:** medium
- **Roles:** Software Engineer, Machine Learning Engineer, Infrastructure Engineer, Research Scientist
- **Level:** E6 for the phone screen report. The other reports do not tag a level.
- **Round:** onsite coding, AI-enabled coding, 60 minutes. One report is a phone screen (Nov 2026).
- **Reported month:** Jun 2026, Aug 2026, Oct 2026, Nov 2026
- **Mentions:** 16
- **Source:** a reported Meta interview (Jun, Aug, Oct and Nov 2026)

## Problem

You receive a list of lowercase words. Pick some of them so that no letter is used twice in your whole selection. A letter may not repeat inside one chosen word, and two chosen words may not share a letter. Among all valid selections, find one with the largest total number of letters.

Return the chosen words, not only the total. The round has four parts, and each part builds on the one before it.

1. **Repair the starter code:** The given code returns a wrong count in some cases. The reported causes are an off-by-one error, an empty list, and words that repeat a letter.
2. **Solve short lists:** Write a correct search for about 12 words.
3. **Solve medium lists:** Make the search fast enough for 100 to 200 words.
4. **Solve long lists:** Handle tens of thousands of words.

## Examples

The source gives one partial input, a list that starts with `jan, feb, mar, apr`. It shows no expected output. Every output below is ours, and examples 2 to 4 are entirely ours.

| # | Words | Best total | One best selection |
|---|---|---|---|
| 1 | `jan, feb, mar, apr` | 6 | `jan, feb` |
| 2 | all twelve months: `jan, feb, mar, apr, may, jun, jul, aug, sep, oct, nov, dec` | 12 | `feb, may, jul, oct` |
| 3 | `abcd, aef, bgh, cij` | 9 | `aef, bgh, cij` |
| 4 | `noon, at` | 2 | `at` |

The alphabet variant (variant 5) has these examples. Example 5 comes from the source, and examples 6 and 7 are ours.

| # | Words | Alphabet | Result |
|---|---|---|---|
| 5 | `ab, bc, cd, de` | `abcde` | 4, for example with `ab` and `cd` |
| 6 | `ax, bx` | `ab` | 1 |
| 7 | `aab, c` | `abc` | 3 |

## Constraints

- One question card allows 1 to 20 words, and each word has 1 to 26 lowercase English letters.
- The staged round uses about 12 words, then 100 to 200 words, then tens of thousands of words. The listing mentions lists of around 10,000 words.
- The round lasts 60 minutes. The sources give no time or memory limit per test.
- Variant 5 states $1 \le n \le 1000$, an alphabet of at most 26 characters and words of at most 26 characters.

## Variants

1. **Size only:** Return only the largest total. One card asks for this, and some interviewers accept it in part 4.
2. **Text input:** Line 1 holds n, and line 2 holds n words separated by spaces. Print the largest total.
3. **Non-overlapping words:** A June 2026 report asks for words that do not overlap and that capture the most characters. It does not define "overlap". Another source treats it as this same problem.
4. **Partial answer:** Some candidates say that a valid but not optimal answer was accepted when part 4 did not finish. In one October 2026 onsite, a failed large test contributed to a rejection.
5. **Coverage over a given alphabet:** You receive `words` and a string `alphabet`. Choose words so that no two chosen words share a character. Return the largest number of distinct alphabet characters that the chosen words cover. Characters outside the alphabet do not count. The input can come as text: line 1 holds n, line 2 holds n words separated by spaces, and line 3 holds the alphabet. The output is one integer.

**Practice starter for part 1:** The source does not show the real starter code. We wrote this broken version so that you can practice the repair. It has three faults.

```python
def best_total(words):
    best = None
    def go(i, chosen, used):
        nonlocal best
        if i == len(words) - 1:
            if best is None or len(used) > len(set("".join(best))):
                best = chosen
            return
        go(i + 1, chosen, used)
        if not set(words[i]) & used:
            go(i + 1, chosen + [words[i]], used | set(words[i]))
    go(0, [], set())
    return len("".join(best))
```

## Follow-ups

1. Why does a bitmask help here?
2. Why can you drop a word that repeats one of its own letters?
3. What is the state of the dynamic program, and what is its transition?
4. What is the worst-case cost, and how does it compare with the cost after pruning?
5. How would you direct the AI assistant, and how would you check its code? (This one is ours. It is based on the reported failures.)
6. What would you return if the large case does not finish in time? (This one is ours. It is based on variant 4.)
7. In variant 5, do characters outside the alphabet still cause conflicts? How does your answer change the code? (This one is ours.)
8. In variant 5, what changes if a word with a repeated letter is not allowed? (This one is ours.)

## Assumptions

- **Overlap:** Two words overlap when they share at least one letter. One shared letter is a conflict.
- **Alphabet:** Words use only `a` to `z`, as the card states. Any other character, a non-string item or a bare string raises ValueError.
- **Ties:** Any best selection is accepted.
- **Order:** The chosen words come back in input order.
- **Duplicates and anagrams:** They share letters, so at most one of them can be chosen.
- **Empty words:** An empty word adds nothing, so it is never returned.
- **Nothing usable:** The answer is an empty list, and the total is 0.
- **Checker result:** The part 1 checker returns 0 for an empty selection and -1 for a selection that repeats a letter.
- **Text input:** The count must use the digits 0 to 9 and must match the number of words. We accept a count of 0 and counts above 20.
- **Size conflict:** The card says at most 20 words and the staged round says tens of thousands. We support both.
- **Step limit:** A limit of 0 returns an empty selection. The result also says whether it is proven optimal.
- **Outside characters (variant 5):** Two chosen words may not share any character, even one outside the alphabet. The source says "any character" and does not discuss this case further.
- **Repeats inside a word (variant 5):** The source does not say. We allow such a word and count each character once, because the rule is about two words. The code takes a flag, `drop_repeats=True`, that forbids such words. The base problem drops such a word, so ask in the interview.
- **Alphabet (variant 5):** The alphabet may hold any characters. A repeat in it counts once, and more than 26 distinct characters raises ValueError. In the text form, words and alphabet hold no spaces. The alphabet line cannot be empty there, so only the direct call accepts an empty alphabet.
- **Missing material:** Two of the four source records are short summaries, and a third gave no approach. The source for variant 5 gave no hint and no solution.
