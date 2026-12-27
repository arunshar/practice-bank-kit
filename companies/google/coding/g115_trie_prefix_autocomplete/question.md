# g115: Trie prefix search and autocomplete (LC 208 plus LC 1268)

**Metadata:** kind coding, topic trees, tries and linked lists, roles SWE, level not stated in the source (one related report is about L4), round technical screen and onsite coding (40 minutes), last asked July 2026, mentions 4, difficulty medium.

**Source:** a reported Google question. The mention count is the number of related reports that the source lists. It is not a count of separate confirmed reports. Those reports date from March, April and July 2026 (two in July). By their titles, one covers a PhD early-career AI/ML role, one an L4 phone screen, one an onsite and one a Forward Deployed Engineer loop. The source rates the frequency as medium.

## Problem

You get a dictionary, which is a list of words. Build a trie from it.

Then support `searchPrefix(prefix)`. It returns every dictionary word that starts with `prefix`. The words come back in alphabetical order, unless the interviewer gives a different ranking.

The Python API here is the class `WordTrie(words=())` with the methods `insert(word)`, `contains(word)` and `search_prefix(prefix, limit=None)`.

**A point to clarify first:** Some interviewers describe the query as "a few letters" or as a "substring". Ask whether the letters must be at the start of the word, or may be anywhere inside it. The two versions need different data structures.

## Examples

**Example 1 (from the source):**

```
words  = ["apple", "app", "apricot", "banana"]
prefix = "ap"
output = ["app", "apple", "apricot"]
```

The word `app` comes before `apple`, because a word sorts before any longer word that starts with it.

**Example 2 (added for practice):** With the same words, the prefix `an` gives an empty list. A substring search for `an` gives `["banana"]`.

## Constraints

The source states no limits on the number of words, the word length or the alphabet.

## Variants

The first two come from the source.

1. **Substring search:** Return every word that contains the query anywhere. Write the class `SubstringIndex(words)` with the method `search(query)`.
2. **Suggestions while typing (LC 1268):** For each non-empty prefix of the typed text, return the first three matching words. Write `WordTrie.suggest_each_prefix(typed, limit=3)`.
3. **No trie (added for practice):** Answer the prefix query on a sorted list. Write `search_prefix_sorted(sorted_words, prefix)`.

## Follow-ups

All four come from the source, which names them without giving details.

1. **Deletion:** Remove a word. Write `WordTrie.delete(word)`, which returns whether the word was there. Also remove the nodes that no other word uses. The method `node_count()` returns the number of nodes besides the root, so the tests can check this. That method is my addition.
2. **Fuzzy match:** Accept a difference of one edited character. Write `WordTrie.search_fuzzy(query, prefix=False)`.
3. **Ranking by frequency:** Put the most frequent words first. Write the class `RankedTrie(limit=3)` with the methods `add(word, count=1)`, `remove(word)` and `complete(prefix, k=None)`.
4. **Best K only:** Return only the best K completions. The `limit` and `k` arguments do this.

The source also asks you to know two ways to collect the words, and to know when each is faster. The first walks the subtree below the prefix. The second stores the best K words at every node during insertion, and the source says that Google prefers it for autocomplete.

## Assumptions

- **Repeated words:** The dictionary is a set, so a repeated word appears once in the output.
- **Empty strings:** An empty word raises `ValueError`. An empty prefix matches every word.
- **Order:** Alphabetical order is by character code, as Python compares strings. Upper and lower case are different characters.
- **Limits:** A limit below 1 raises `ValueError`.
- **One edit:** An edit inserts, removes or replaces one character. Swapping two neighbors counts as two edits. An exact match also counts as a fuzzy match.
- **Fuzzy prefix:** With `prefix=True`, a word matches when any of its prefixes is within one edit of the query. A query of one character therefore matches every word, because removing that character leaves the empty prefix.
- **Frequency:** Counts are positive and only grow, except when `remove` drops a word with its whole count. Equal counts are ordered alphabetically.
- **Stored K:** `RankedTrie.complete` raises `ValueError` when `k` is above the stored limit, because the nodes do not hold enough words.
