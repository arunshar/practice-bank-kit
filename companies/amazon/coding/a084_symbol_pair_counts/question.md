# a084: Count adjacent symbol pairs for byte pair encoding

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** RS | **Level:** PhD Research Intern | **Round:** round 1 technical screen | **Reported:** Nov 2026 | **Mentions:** 1 | **Difficulty:** easy

**Source:** a reported Amazon interview (Nov 2026). It gives the task, the input shape, the end-of-word marker and four follow-up questions. This coding question came after two behavioral questions in the same round. The source shows no example, no limits and no function signature, so those parts below are mine and are marked.

## Problem

Byte pair encoding (BPE) builds a tokenizer by joining neighboring symbols step by step. Each step starts by measuring how often every two symbols stand next to each other. You write that measuring step.

The input is a vocabulary that maps each word to its frequency, which is how many times the word occurs in the training text. A word is stored as a sequence of symbols. At the start, the symbols are the single characters of the word, followed by the end-of-word marker `</w>`.

Write `count_pairs(vocabulary)`. For each ordered pair of symbols that stand side by side inside some word, return the number of times that pair occurs in the whole training text.

For example, the word `low` with frequency 5 is stored as `("l", "o", "w", "</w>"): 5`.

## Examples

The source shows no examples. All three examples below are mine.

**Example 1:** This is a small teaching vocabulary.

| Word as symbols | Frequency |
|---|---|
| `l o w </w>` | 5 |
| `l o w e r </w>` | 2 |
| `n e w e s t </w>` | 6 |
| `w i d e s t </w>` | 3 |

The result has these 14 pairs.

| Pair | Count | Pair | Count |
|---|---|---|---|
| `(e, s)` | 9 | `(n, e)` | 6 |
| `(s, t)` | 9 | `(e, w)` | 6 |
| `(t, </w>)` | 9 | `(w, </w>)` | 5 |
| `(w, e)` | 8 | `(w, i)` | 3 |
| `(l, o)` | 7 | `(i, d)` | 3 |
| `(o, w)` | 7 | `(d, e)` | 3 |
| `(e, r)` | 2 | `(r, </w>)` | 2 |

**Example 2:** The vocabulary is `{("a", "a", "a", "</w>"): 2}`. The result is `{("a", "a"): 4, ("a", "</w>"): 2}`.

**Example 3:** The vocabulary is `{("</w>",): 4}`. The result is `{}`.

## Constraints

The source states no limits. These are my working limits for practice.

- The total number of symbols over all distinct words is at most $10^6$.
- Each frequency is a whole number and is at least 1.
- A symbol is a non-empty string of any length, because earlier steps may already have joined some characters.

## Variants

The source shows no variants. These practice variants are mine, and the code covers all of them.

1. **Start from plain words:** `build_vocabulary(word_counts)` turns `{"low": 5}` into `{("l", "o", "w", "</w>"): 5}`.
2. **Read records one at a time:** `count_pairs_from_records(records)` receives `(symbols, frequency)` records from any iterable. The same word may appear in several records.
3. **Combine partial results:** `combine_counts(parts)` joins the results that several workers computed on separate parts of the vocabulary.
4. **Pick the winner:** `most_frequent_pair(pair_counts)` returns the pair with the highest count.
5. **Apply one merge:** `merge_pair(vocabulary, pair)` joins the chosen pair in every word.
6. **Run the whole training:** `learn_merges(word_counts, num_merges)` returns the ordered list of merged pairs.
7. **Train on a large vocabulary:** `learn_merges_large(word_counts, num_merges)` returns the same list, but it must stay practical for thousands of merges.
8. **Encode a new word:** `encode_word(word, merges)` splits a word into symbols with a learned merge list.

## Follow-ups

The interviewer questioned the finished code at length.

Questions 1 to 4 come from the source, restated in my own words.

1. Explain what every line of your code does, and why you chose each data structure.
2. Which key type holds a pair, and why did you choose it?
3. What is the time complexity in terms of the total number of symbols in the vocabulary?
4. How does the `</w>` marker affect which pairs are counted?

Questions 5 to 13 are my own practice questions.

5. How do you turn this counting step into a full BPE trainer?
6. Recounting everything after each merge is slow. How do you avoid it?
7. The corpus does not fit on one machine. How do you count the pairs?
8. Why does a word carry an end-of-word marker?
9. Two pairs have the same count. Which one do you merge, and why does the choice matter?
10. How do you encode a word that was never in the training text?
11. What changes when the symbols are bytes and not characters?
12. How does BPE differ from WordPiece and Unigram?
13. How do you choose the vocabulary size?

## Assumptions

- **Input type:** The vocabulary is a dictionary. The source describes each word as a list of symbols. The keys here are tuples of strings, because a Python list cannot be a dictionary key. `count_pairs_from_records` accepts lists as well.
- **Return value:** The source fixes no return type. `count_pairs` returns a dictionary from each pair to its total count, without zero entries.
- **Order:** A pair is ordered, so `(a, b)` and `(b, a)` are different pairs.
- **Word boundary:** A pair never crosses from one word to the next.
- **Repeated symbols:** Every adjacent position counts, even when positions overlap. The word `a a a` holds the pair `(a, a)` twice.
- **Marker:** `</w>` is one symbol and it takes part in pairs like any other symbol. `count_pairs` does not require it, because a later step may have joined it to a character.
- **Short words:** A word with zero symbols or one symbol adds no pairs. An empty vocabulary gives an empty result.
- **Frequency:** A frequency must be an `int` of at least 1. A zero, a negative number, a float or a boolean raises `ValueError`.
- **Symbols:** An empty symbol or a symbol that is not a string raises `ValueError`. A word given as one plain string also raises `ValueError`, because it was not split into symbols. So does a word that is not a list or a tuple, such as a set, because a set has no order.
- **Plain words:** `build_vocabulary` rejects an empty word and any word that contains the text `</w>`, because that text is reserved. Characters are Python code points, case is kept, and no alphabet is assumed.
- **Tie rule:** When several pairs share the highest count, the smallest pair in Python tuple order wins. Without any pair, the function returns `None`.
- **Merge rule:** A merge scans each word from left to right and never reuses a symbol. Merging `(a, a)` in `a a a` gives `aa a`. If two words become equal after a merge, their frequencies are added.
- **Stopping:** Training stops after `num_merges` merges, or earlier when no pair is left. A negative or non-integer `num_merges` raises `ValueError`.
- **Encoding:** `encode_word` applies each learned merge once, in the learned order. Unknown characters stay as single symbols.
