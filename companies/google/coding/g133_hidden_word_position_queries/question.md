# g133: Identify a hidden five-letter word with the fewest position-and-letter questions

**Metadata:** kind coding, topic binary search on index and on answer, roles SWE, level not stated on the page, round phone screen or onsite coding (45 minutes), last asked Dec 2025, mentions 1, difficulty hard.

**Source:** a reported Google interview (Dec 2025). The page marks the frequency as a single report. Its summary calls the round a phone screen, and its stage field lists both rounds. Its tags are algorithm design and greedy.

## Problem

A program hides a word of five letters, each from `a` to `z`. You cannot see the word. You can only call this function.

- `query(position, letter) -> bool` tells whether the hidden word has this letter at this position. Positions start at 0.

Return the hidden word. Your score is the number of calls, and it should be as small as possible.

The source counts $5 \times 26 = 130$ calls for a program that asks every question.

Write `identify_word(query) -> str`. The name is mine. In this part, the hidden word can be any five letters, so it need not be a real word.

## Examples

**Example 1 (from the source):** The hidden word is `grape`.

```text
query(0, 'a') -> False
query(0, 'g') -> True      the first letter is known now
...
```

**Example 2 (mine, for the follow-up):** The candidates are `["grape", "graph", "grasp", "great"]` and the hidden word is `great`. The result is `great`. Two calls are enough for every word of this list.

## Constraints

- The word always has five letters.
- Only the number of calls counts. The time of your own code is not the score, but it should be reasonable for a list of about $10^4$ words.

## Variants

1. **Typical words without a promise (mine):** You get sample words of the same language, but the hidden word may be missing from them. Write `identify_word_with_samples(query, samples)`.

## Follow-ups

The first one comes from the source. The others are mine.

1. You get a dictionary of candidate words, and the hidden word is one of them. Use what you know about letters and letter pairs to lower the expected number of calls. Write `identify_from_candidates(candidates, query)`.
2. What is the smallest number of calls that any strategy needs, with and without the dictionary?
3. The dictionary is good, but the hidden word may be missing from it. Write `identify_word_maybe_listed(candidates, query)`, which must return the right word in every case.
4. Some words are far more common than others. What changes?

## Assumptions

- **Letters:** The source writes the rules with lower case letters and the example with upper case letters. This bank uses lower case only.
- **Honest answers:** `query` always tells the truth, and the hidden word does not change.
- **Calls:** Only calls of `query` count. The tests count them. They fail when a method asks far more than it needs, or when it asks the same question twice.
- **No final call:** The word may be returned as soon as it is certain. There is no need to confirm a letter that follows from earlier answers.
- **Candidate lists:** They may have any order and repeated words. In `identify_from_candidates`, an empty list raises `ValueError`. In the other two functions, an empty list is legal.
- **Bad words:** A listed word that does not have exactly five letters from `a` to `z` raises `ValueError`. A single string in place of a list also raises `ValueError`.
- **Missing word:** If the hidden word is not a candidate, `identify_from_candidates` returns some wrong candidate without a warning.
