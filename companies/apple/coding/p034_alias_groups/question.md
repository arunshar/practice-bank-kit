# p034: Alias group mapping

**Kind:** coding. **Topic:** graph traversal, topological order and union-find. **Roles:** Software Engineer. **Level:** not stated. **Round:** phone screen. **Reported month:** Jul 2026. **Mentions:** 1. **Difficulty in the source:** medium.

**Source:** This is a reported Apple interview (Jul 2026). The source gives a short summary, five requirements and one example. It shows no follow-up, no size limits and no written solution.

## Problem

You receive a list called `pairs`. Each entry holds two words, and it says that these two words are aliases, which means they name the same thing.

The relation works in both directions, so `["a","b"]` and `["b","a"]` say the same thing. It also carries through a shared word. If `a` is an alias of `b`, and `b` is an alias of `c`, then `a` is an alias of `c`.

Split the words into groups so that two words share a group exactly when they are aliases. Return a map with one entry for each group:

- The key is the word of the group that comes first in lexicographic order.
- The value is the list of all words in the group, including the key, in ascending lexicographic order.

## Examples

This example comes from the source.

| Input | Output |
|---|---|
| `[["a","b"],["b","c"],["d","e"]]` | `{"a":["a","b","c"],"d":["d","e"]}` |

These examples are mine.

| Input | Output | Reason |
|---|---|---|
| `[["d","c"],["b","a"],["c","b"]]` | `{"a":["a","b","c","d"]}` | The last pair joins two groups that already exist. |
| `[["x","y"],["y","x"],["x","y"]]` | `{"x":["x","y"]}` | Repeated and reversed pairs add nothing. |
| `[["m","m"]]` | `{"m":["m"]}` | A word paired with itself forms a group of one. |
| `[["b","B"],["item10","item9"]]` | `{"B":["B","b"],"item10":["item10","item9"]}` | Case matters, and digits compare as characters. |
| `[]` | `{}` | There are no words. |

## Constraints

The source states no limits. I use these for practice.

- `0 <= len(pairs) <= 10^5`
- Each entry holds exactly two words, and each word is a non-empty string.
- A word has at most 50 characters.

## Variants

The source shows no variant. I added these for practice, and each one has a name in the module.

1. **Word to main name:** Return a map from every word to the smallest word of its group (`canonical_names`).
2. **Pairs arrive over time:** Support adding one pair at a time, with questions in between (`AliasIndex`). The questions are the smallest alias of a word, the whole group of a word, whether two words are aliases, and the full map.
3. **Explain a match:** Return a shortest chain of words that links two aliases, where neighbors in the chain come from an input pair (`alias_chain`). For pairs `[["a","b"],["b","c"],["c","d"],["a","c"]]`, the chain from `a` to `d` is `["a","c","d"]`.
4. **Known different words:** A second list holds pairs of words that must not be aliases. Return the index of the first pair in that list that the alias pairs contradict, or `-1` (`first_conflict`). For aliases `[["a","b"],["b","c"]]` and different pairs `[["a","z"],["c","a"]]`, the answer is `1`.

## Follow-ups

The source shows no follow-up. I expect these from an interviewer.

1. Would a graph search work as well, and which method would you choose?
2. What changes if a pair can be removed later?
3. What if the pairs do not fit in the memory of one machine?
4. One wrong pair can merge two large groups. How would you limit the damage?
5. How should the code treat upper case, accents and other Unicode details?
6. Many threads read the groups while one thread adds pairs. How do you keep the answers consistent?

## Assumptions

1. **Empty input:** The source does not cover it. I return an empty map.
2. **A word paired with itself:** The source does not cover it. The word belongs to the output, so it forms a group of one unless another pair links it.
3. **Order of words:** I compare strings by Unicode code point, as Python does. So `"B"` comes before `"b"`, `"item10"` comes before `"item9"`, and a prefix comes before the longer word.
4. **Equality:** Two words are equal only when their characters match exactly. I do not trim spaces or change case.
5. **Order of the map:** The source does not fix it. I return the keys in ascending order so that the output is stable.
6. **Bad input:** An entry that is not a list or tuple of exactly two non-empty strings raises `ValueError`. The two-letter string `"ab"` is not a pair.
7. **Unknown words:** `AliasIndex` questions and `alias_chain` raise `KeyError` for a word that no pair contains.
8. **Ties between chains:** If several shortest chains exist, `alias_chain` returns the lexicographically smallest one. The chain from a word to itself is that single word. Two known words that are not aliases give an empty list.
9. **New words in the different list:** `first_conflict` treats a word that no alias pair contains as a group of one. A word listed as different from itself is a conflict.
10. **Result of adding a pair:** `AliasIndex.add` returns `True` only when the two words were not aliases before the call. A bad pair raises `ValueError` and changes nothing.
