# g024: Best anagram selection (findBestAnagram)

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE (also useful for Research Scientist and Research Engineer loops), level L5 target that was down-leveled to L4 after this round, round tech phone screen (Round 1), reported Jul to Sep 2026 (a reported Google interview, Sep 2026), mentions 1.

## What the source says

The report names the coding question only as findBestAnagram and tags it as string and hashmap. The full statement, the examples and the meaning of "best" were not visible. Everything below is a reconstruction that fits the name and the tags, and an interviewer may well pose a different version.

## Problem (reconstructed)

You receive a dictionary of words and, for some words, a weight such as a usage frequency. You also receive a query word. Return the best word in the dictionary that is an anagram of the query. An anagram uses exactly the same letters with the same counts, and it must be a different word from the query. The best anagram is the one with the highest weight, and a tie goes to the word that comes first alphabetically. Return nothing (null or None) when no anagram exists.

You may be asked to answer one query or many queries against the same dictionary.

## Examples

Dictionary: `["enlist", "google", "inlets", "banana", "silent", "tinsel", "listen", "gogole"]`.
Weights: `{"enlist": 5, "inlets": 3, "silent": 40, "tinsel": 8, "listen": 90, "google": 99}`. Missing words weigh 0.

| Query | Weights used | Answer | Reason |
|---|---|---|---|
| `inlets` | yes | `listen` | Its four other anagrams weigh 5, 40, 8 and 90, and 90 is the highest. |
| `listen` | yes | `silent` | The query itself is excluded, so 40 is the best remaining weight. |
| `listen` | no | `enlist` | All weights tie at 0, so the alphabetically first anagram wins. |
| `banana` | no | none | No other word has the same letters. |
| `google` | no | `gogole` | This is the only other word with the same letters. |
| `nlesit` | yes | `listen` | The query does not need to be in the dictionary. |

## Variants

1. **Variant A, best sub-anagram:** You receive a rack of letters, as in Scrabble. Return the highest scoring dictionary word that you can spell using each rack letter at most once. The score is the sum of standard Scrabble letter values. A tie goes to the longer word, and then to the alphabetically first word. Example: with words `["quiz", "zap", "pa", "apt", "tap", "pat", "a", "zzz"]` and rack `pazt`, the answer is `zap` (score 14). With rack `tap` the answer is `apt` because `apt`, `pat` and `tap` all score 5.
2. **Variant B, blanks:** The rack may hold `?` tiles that stand for any letter and score 0. Example: rack `quz?` spells `quiz` with the blank as `i`. With words `["zap", "quiz"]` and rack `qui?ap`, the answer is `quiz` (12 points with a blank `z`), which beats `zap` (4 points with a blank `z`).
3. **Variant C, largest anagram group:** Return the largest set of distinct dictionary words that are all anagrams of each other. With the dictionary above, the answer is `["enlist", "inlets", "listen", "silent", "tinsel"]`.

## Follow-ups

1. How do you serve millions of queries against a fixed dictionary?
2. The alphabet is Unicode, or the words have mixed case. What changes?
3. The dictionary does not fit in memory on one machine. How do you shard it?
4. Words are added and removed while queries run. How do you keep the index current?
5. How would you make the sub-anagram search fast when the rack has 15 or more letters?

## Assumptions

**Assumptions:**

- Comparison ignores case, so `Listen` and `silent` are anagrams, and the answer comes back in lowercase.
- The query never counts as its own anagram, even when it appears in the dictionary.
- A word missing from the weight map has weight 0, and weights may be negative or very large.
- Duplicate dictionary entries count once and keep their highest weight.
- Empty strings in the dictionary are ignored, and an empty query has no anagram.
- In Variant B, real tiles are used before blanks, because that choice gives the highest score.
- In Variant C, ties between groups of equal size go to the group whose first word sorts earliest.
