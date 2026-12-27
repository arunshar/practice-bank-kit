# s074: Find all words that are anagrams of a target, with a key design

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer | **Level:** 62 | **Round:** one technical round of a virtual onsite with four rounds | **Reported month:** Aug 2026 | **Difficulty:** untagged | **Mentions:** 1

**Source:** a reported Microsoft interview (Aug 2026). The candidate's own note is one line: find all anagrams of a target in a list of strings, with attention to the key design. The full statement, the limits and the example come from a question card attached to that report, and the candidate did not confirm those details. Parts of the answer are reused from the amazon bank (a023).

**Round context:** The round had about 15 minutes of behavioral questions and 30 minutes of coding with complexity analysis. The candidate also named the three-sum problem (s078) for the same round, so plan to finish this one quickly.

## Problem

You get a list of words and one target word. Return every word in the list that is an anagram of the target, in the order of the list.

Two words are anagrams when they hold exactly the same letters, each the same number of times. The interviewer also wants a good hash key, which means a value that tells you whether two words belong to the same anagram group.

Write three functions. The names are mine.

- `anagram_key(word)` returns a hashable value. Two words get equal values exactly when they are anagrams.
- `find_anagrams(words, target)` returns the list of matching words.
- `solve_text(data)` reads the whole input as text and returns the text to print.

The text input has the number `n` on the first line, then `n` words with one word per line, and then the target on the last line. The output has one matching word per line. When nothing matches, the output is one empty line.

## Examples

**Example 1 (from the source):**

```text
Input:
5
listen
silent
google
enlist
banana
listen

Output:
listen
silent
enlist
```

The last `listen` is the target. The first `listen` is in the list, and it counts as a match.

**More examples (mine):**

| `words` | `target` | Result |
|---|---|---|
| `["aab", "abb", "ab", "baa", "aab"]` | `"aba"` | `["aab", "baa", "aab"]` |
| `["cat", "dog"]` | `"bird"` | `[]` |
| `["a", "", "b", ""]` | `""` | `["", ""]` |

## Constraints

- The source gives $1 \le n \le 2 \cdot 10^5$.
- The source gives a total length of all strings of at most $2 \cdot 10^5$.
- The source says that strings hold only the lowercase English letters.

## Variants

1. **Matches inside one long text:** The keywords in a trend table of the source fit a second form of this question, and the card carries the name of the public problem about anagrams inside a string. That form gives one long `text` and one `target`. Return the start index of every contiguous piece of `text` that is an anagram of `target`, in increasing order. The bank's name is `find_anagram_starts(text, target)`. For `text = "cbaebabacd"` and `target = "abc"`, the answer is `[0, 6]`. For `text = "abab"` and `target = "ab"`, it is `[0, 1, 2]`. The statement and both examples are mine, because the source shows only the title and the keywords.
2. **Any characters (mine):** Words may hold any Unicode text. The bank's name is `find_anagrams_any(words, target)`.
3. **Many targets, one list (mine):** The word list is fixed, and many targets arrive later. The bank's name is `AnagramIndex(words)` with the method `find(target)`.

## Follow-ups

The source has one follow-up: the interviewer judged the key design. The questions below are mine, and they show how that discussion can go.

1. Which keys could you use, and what does each one cost?
2. Can the key be one integer? The bank's names are `integer_key(word, longest)`, where no word has more than `longest` letters, and `prime_product(word, modulus)`, where a to z stand for the primes 2 to 101 in order. Which of the two is safe?
3. There is only one target here. Do you need a hash map at all?
4. Can you skip work on words that cannot match?
5. The word list does not fit in memory. What do you do?
6. Should `Tea` match `eat`, and what about accents?

## Assumptions

- **The target itself:** A word equal to the target is an anagram of it, as the source example shows.
- **Duplicates:** Every matching copy is returned, in list order.
- **Empty words:** The functions accept them. The empty word is an anagram only of the empty word. An empty word list returns an empty list.
- **Letters:** `anagram_key`, `find_anagrams`, `integer_key`, `prime_product` and `AnagramIndex` accept only a to z. Any other character raises `ValueError`, even in a word that could not match.
- **Bad arguments:** A single string in place of the word list raises `ValueError`, and so does an item or a target that is not a string.
- **Size limits:** The code does not enforce the limits in the source.
- **Text input:** The first line holds only the ASCII digits 0 to 9, and its value is at least 1. A line may end with a line feed, with or without a carriage return before it. A blank line in a word position is an empty word. A missing line raises `ValueError`. After the target, extra blank lines are ignored, and other text raises `ValueError`.
- **Text output:** The lines are joined by line feeds, with no line feed after the last one. An input with no match therefore gives the empty string, and the caller prints it as an empty line. An empty target with one empty match prints the same thing, so the text format cannot tell these two cases apart.
- **Matches inside a text:** Matches may overlap or touch, and all of them are reported. Any characters are allowed there. An empty target raises `ValueError`, because it would match between all characters. A target longer than the text gives an empty list.
- **Any characters:** Characters are Python code points. Case, spaces and accents count, so `Tea` does not match `eat`.
- **Index:** `AnagramIndex` copies the words when it is built, so later changes to the caller's list have no effect. `find` returns a new list each time.
- **Integer key limits:** `longest` is an int of at least 0, and a bool is rejected. A word with exactly `longest` letters is fine, and a longer one raises `ValueError`. Compare two keys only when they use the same `longest`.
- **Prime product:** `modulus` is an int of at least 1, and a bool is rejected. The empty word has product 1 before the reduction.
