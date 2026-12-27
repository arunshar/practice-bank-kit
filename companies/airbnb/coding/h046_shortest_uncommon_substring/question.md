# h046: Shortest uncommon substring

**Metadata:** kind coding | topic arrays, hashing and prefix sums | role untagged | level untagged | round not shown | reported month not shown | mentions 1 | difficulty untagged

**Source:** This is a reported Airbnb interview. Only the title was available. The task below is the standard published problem with the same title, restated in new words. The interview version may differ, so confirm the task with the interviewer first.

## Problem

You receive a list of strings called `words`. For each word, find its shortest non-empty substring that does not occur inside any other word of the list. A substring is a block of neighboring characters.

If several substrings of a word share the shortest length, take the lexicographically smallest one. If no substring of the word qualifies, the answer for that word is the empty string `""`.

Return one answer per word, in the same order as the input.

Write `shortest_uncommon_substrings(words)`.

## Examples

The source page shows no examples. The first two rows are the usual examples of the standard problem. The other rows were written for this bank.

| `words` | Result | Reason |
|---|---|---|
| `["cab", "ad", "bad", "c"]` | `["ab", "", "ba", ""]` | For `cab`, both `ab` and `ca` qualify, and `ab` is smaller. Both `ad` and `c` lie inside another word. |
| `["abc", "bcd", "abcd"]` | `["", "", "abcd"]` | The word `abcd` contains the other two, and only its full text is new. |
| `["abab", "ba"]` | `["ab", ""]` | `ab` occurs twice in its own word, and that is allowed. |
| `["xzxa", "x"]` | `["a", ""]` | Both `z` and `a` qualify, and `a` is smaller although it comes later. |
| `["ab", "ab"]` | `["", ""]` | Equal words block each other. |

## Constraints

The source page shows no limits. The standard problem uses these:

- The list has 2 to 100 words.
- Each word has 1 to 20 lowercase English letters.

## Variants

The source shows no variants. These three were written for this bank.

1. **Allow a few others:** Write `shortest_rare_substrings(words, max_others)`. A substring now qualifies when at most `max_others` other words contain it. For the first example and `max_others = 1`, the result is `["b", "d", "b", "c"]`.
2. **Two strings:** Write `shortest_uncommon_between(first, second)`. Return one string, which is the shortest substring found in exactly one of the two inputs. For `"abc"` and `"abd"`, the result is `"c"`.
3. **Changing collection:** Write a class `WordCollection` with `add(word)`, `remove(word_id)` and `shortest_uncommon(word_id)`. The method `add` returns an id. The last method answers for the words that are stored at that moment.

## Follow-ups

The source shows no follow-ups. These were written for this bank.

1. The words can now have thousands of characters, with up to 100,000 characters in total. Write `shortest_uncommon_substrings_long(words)` with the same result.
2. When exactly is the answer for a word empty?
3. How would you use less memory when most answers are short?
4. What changes if the words contain any Unicode text?
5. How would you test this function?

## Assumptions

- **Task:** The title alone does not fix the task, so this entry uses the standard problem.
- **Other word:** "Other" means another position in the list. Two equal words therefore block each other.
- **Repeats:** A substring may occur several times inside its own word.
- **Ties:** Length decides first. Python string order decides between equal lengths, so it compares code points and `"B"` comes before `"a"`. The position inside the word does not matter.
- **Whole word:** The whole word is a valid substring of itself.
- **Small inputs:** An empty list returns `[]`. A single word returns its smallest character, because no other word exists. An empty word has the answer `""` and blocks nothing.
- **Alphabet:** Any characters are accepted. Case matters, and spaces count as characters.
- **Bad input:** `words` must be a list or a tuple of strings. Anything else raises `ValueError`, and that includes one plain string.
- **Limit in variant 1:** `max_others` must be an integer that is at least 0, and a boolean is rejected. The value 0 gives the base problem. Several copies inside one word count as one word.
- **Equal strings in variant 2:** The result is `""`. The same tie rule applies across both strings.
- **Ids in variant 3:** Ids are 0, 1, 2 and so on, and a removed id is not used again. An unknown, removed or negative id raises `ValueError`.
