# b007: Shortest chain of one-letter word changes

**Metadata:** kind: coding | topic: shortest paths and grid search | roles: SWE (TikTok Search) | level: new grad | round: first coding interview (technical screen) | reported: Oct 2026 | mentions: 1 | difficulty: hard | source: a reported ByteDance interview (Oct 2026)

The source gave a short summary of the question and one worked chain. The candidate confirmed that the problem is LeetCode 127. The full wording below is a restatement, and the Assumptions section lists each point that the summary left open.

## Problem

You get a start word `begin_word`, a goal word `end_word` and a list of words `word_list`. You want to turn the start word into the goal word through a chain of words.

- One step changes exactly one letter of the current word. The other letters stay the same, and so does the length.
- Every word that you reach by a step must be in `word_list`. The start word itself does not have to be in the list.

Return the number of words in the shortest such chain. The count includes both the start word and the goal word. Return `0` when no chain exists.

```python
def ladder_length(begin_word: str, end_word: str, word_list: Iterable[str]) -> int: ...
```

## Examples

**From the source:** The source gives only the chain and its count. The word list here is the smallest list that allows that chain.

| begin_word | end_word | word_list | answer | chain |
|---|---|---|---|---|
| `hit` | `cog` | `hot, dot, dog, cog` | `5` | `hit -> hot -> dot -> dog -> cog` |

**Added for this bank:** These examples are not from the source.

| begin_word | end_word | word_list | answer | reason |
|---|---|---|---|---|
| `hit` | `cog` | `hot, dot, dog, lot, log, cog` | `5` | Two chains have the shortest length. |
| `hit` | `cog` | `hot, dot, dog, lot, log` | `0` | The goal word is not in the list. |
| `cat` | `dog` | `cot, dog` | `0` | The goal word is in the list, but no chain reaches it. |
| `a` | `c` | `a, b, c` | `2` | One step is enough, and the chain has two words. |

## Constraints

- The source says that all words are distinct, have the same length and use lowercase English letters.
- The source gives no limits on the number of words or on their length. Ask for them, because they decide which way of finding neighbours is best.

## Variants

The source shows no variant. These two are practice variants added for this bank.

1. **Return the chain:** `shortest_ladder` returns one shortest chain as a list of words, or `[]` when none exists.
2. **Visit fewer words:** `ladder_length_large` returns the same number as the base problem. It should be able to visit far fewer words on a large list, and the source suggests this version as practice.

## Follow-ups

1. **All shortest chains:** `all_shortest_ladders` returns every shortest chain, in any order. The source calls this a natural extension (LeetCode 126), and it does not say that the interviewer asked it.
2. **Many queries:** The dictionary is fixed, and many pairs of start and goal words arrive. What do you compute once? (Added for this bank.)
3. **Insertions and deletions:** A step may also insert or delete one letter. What changes? (Added for this bank.)
4. **Why not depth-first search:** Could a depth-first search give the shortest chain? (Added for this bank.)

**Round context:** The source suggests practising two approaches in order, and the solution file describes both. A trend report says that this problem often appears together with the course prerequisites problem (b002), and some interviews use it as the follow-up there.

## Assumptions

1. **Return value:** The answer counts words, not steps, and includes both ends. The source confirms this with the value `5`.
2. **Missing goal word:** The answer is `0` (or `[]`) when `end_word` is not in the list. The source asks candidates to confirm this point, and `0` is the usual choice.
3. **Unreachable goal word:** The answer is also `0` (or `[]`).
4. **Equal start and goal words:** The missing-goal check comes first. When the word is in the list, the chain has zero steps and one word, so the answer is `1`. When the word is not in the list, the answer is `0`.
5. **Start word in the list:** This is allowed, and it changes nothing.
6. **Duplicates in the list:** The source says that the words are distinct. The code still accepts duplicates and treats them as one word.
7. **Invalid words:** An empty start word, or any word of a different length, raises `ValueError`. This check runs before every other rule.
8. **Alphabet:** The source states lowercase English letters. The code compares characters exactly and does not depend on an alphabet, so it does not reject other characters.
9. **Ties:** Several chains can share the shortest length. The base answer is the same for all of them, and `shortest_ladder` may return any one of them.
