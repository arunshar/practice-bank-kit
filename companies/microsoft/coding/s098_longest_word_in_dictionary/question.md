# s098: Longest word in dictionary

**Metadata:** kind coding | topic trees, tries and linked lists | difficulty untagged | roles Software Engineer or untagged | level not stated | round not stated | reported month not stated | mentions 1

**Source:** a reported Microsoft interview question. Only the title "Longest word in dictionary" was available, in a list of coding problems. The task below is the standard problem known by that title. The signature, the rules and every example are mine.

## Problem

You receive a list of words called `words`. A word is **buildable** when you can start with nothing and add one character at a time at the right end, and every string that you pass through is itself in the list. The word must be in the list too.

For example, `cat` is buildable only when `c`, `ca` and `cat` are all in the list.

Return the longest buildable word. When several buildable words share the greatest length, return the one that comes first in dictionary order. Return the empty string when no word is buildable.

Write `longest_buildable_word(words)`.

## Examples

The source shows no examples, so all of these are mine.

| `words` | Result | Reason |
|---|---|---|
| `["s", "st", "sta", "star", "stars"]` | `"stars"` | Every step is in the list. |
| `["b", "be", "bed", "bee", "beds", "bees", "cable"]` | `"beds"` | `beds` and `bees` tie on length, and `beds` comes first. `cable` has no `c`. |
| `["t", "to", "tone", "i", "in"]` | `"in"` | `ton` is missing, so `tone` fails. `in` comes before `to`. |
| `["ab", "abc"]` | `""` | `a` is missing, so nothing can start. |
| `[]` | `""` | There are no words. |

## Constraints

- The source states no limits. The tests use up to 200000 words and a single chain of 1500 words.
- The list can be in any order and can hold duplicates.
- A word can hold any characters, not only the letters a to z.
- State the cost in terms of $S$, the total number of characters in the list.

## Variants

The source shows no variants. Both of these are mine.

1. **Subsequence reading:** Another common problem has a very similar title. It gives a string `source` and a list `words`. Return the longest word that you can get from `source` by deleting zero or more characters without changing the order of the rest. Ties go to the word that comes first in dictionary order, and the result is `""` when no word fits. Write `longest_word_by_deleting(source, words)`. For example, `source = "xplaneyt"` and `words = ["plan", "plane", "plant", "planets"]` give `"plane"`.
2. **Words arrive one at a time:** Write a class `BuildableWordTracker` with `add(word)` and `best()`. After any sequence of calls to `add`, `best()` returns what `longest_buildable_word` would return for the words added so far.

## Follow-ups

The source shows no follow-ups. These are likely ones that I added.

1. How do you return every step of the build and not only the final word?
2. What changes when the new character may go at any position in the word?
3. Which other data structure could you use, and when would it be the better choice?
4. In the subsequence variant, what do you do when there is one long `source` and a very large number of words?
5. What do you do when the word list does not fit in memory?

## Assumptions

- **Which problem:** The base problem is the one that builds a word one character at a time. The title alone does not settle this, so ask the interviewer. Variant 1 covers the other reading.
- **Where characters go:** A new character goes only at the right end.
- **First step:** A word of one character is buildable whenever it is in the list.
- **Tie rule:** Among buildable words of equal length, the smallest one in Python string order wins. This compares code points, so `"B"` comes before `"a"`.
- **Case:** Upper and lower case letters are different characters.
- **Duplicates:** A repeated word counts once.
- **Empty strings:** An empty string in the list is allowed and changes nothing.
- **No answer:** The result is `""`.
- **Bad input:** A single string passed in place of the list raises `ValueError`, and so does an entry that is not a string. In variant 1, a `source` that is not a string also raises `ValueError`.
- **Input safety:** The functions do not change the input list.
- **Subsequence edge:** In variant 1, a word equal to `source` counts, because deleting zero characters is allowed.
