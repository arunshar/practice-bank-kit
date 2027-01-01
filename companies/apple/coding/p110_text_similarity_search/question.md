# p110: Rank a small text corpus against a query using word counts

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** MLE | **Level:** not stated | **Round:** phone screen | **Reported:** May 2026 | **Mentions:** 1 | **Difficulty:** medium | **Frequency:** single report

**Source:** a reported Apple interview (May 2026). The source gives the five function signatures, one example and a discussion of the next steps. I restated all of it.

## Problem

Build a very small search engine for text, using only the standard library. The interviewer hands you five signatures and says what each function should do. You fill them in.

- `tokenize(text)` splits a text into words and returns them in one standard form.
- `build_vocab(corpus)` takes a list of texts. It returns a dictionary that gives each distinct token a column number.
- `vectorize(text, vocab)` returns a list of floats with one entry per column. Each entry says how often that token occurs in the text.
- `cosine_similarity(a, b)` returns the cosine similarity of two vectors of equal length.
- `similarity_search(query, corpus, top_k=5)` returns the `top_k` best documents as `(doc_index, score)` pairs, with the highest cosine similarity first.

The cosine similarity of two vectors is their dot product divided by the product of their lengths.

## Examples

**Example 1 (from the source):**

```text
corpus = [
    "the cat sat on the mat",
    "a dog chased the cat",
    "dogs and cats are pets",
    "the weather is nice today",
]
similarity_search("cat and dog", corpus, top_k=3)
->  [(1, 0.516...), (2, 0.258...), (0, 0.204...)]
```

Document 1 contains both `cat` and `dog`. Document 2 shares only the token `and`, because `dogs` and `cats` are different tokens from `dog` and `cat`.

**More examples (mine):**

| Call | Result |
|---|---|
| `tokenize("The cat, the DOG.")` | `["the", "cat", "the", "dog"]` |
| `build_vocab(["b a", "C a"])` | `{"a": 0, "b": 1, "c": 2}` |
| `vectorize("c a C zebra", {"a": 0, "b": 1, "c": 2})` | `[1.0, 0.0, 2.0]` |
| `cosine_similarity([0, 0], [1, 2])` | `0.0` |
| `similarity_search("weather", ["a", "weather", "b", ""], 3)` | `[(1, 1.0), (0, 0.0), (2, 0.0)]` |

## Constraints

The source states no limits. It asks you to clarify the scale, and it names 100 documents and 10 million documents as two very different cases. For practice, the basic functions should handle a few hundred short documents, and variant 3 should handle 5,000.

## Variants

Variants 1 and 2 come from the source. Variant 3 is mine, and it joins several ideas that the source mentions.

1. **Only the tokens that occur:** Write `vectorize_sparse(text)`, which returns a dictionary from token to count. Write `cosine_sparse(a, b)` for two such dictionaries.
2. **Common words count less:** Write `compute_idf(corpus_tokens)`, which takes one token list per document. For a token in $d$ of $N$ documents it returns $\ln\frac{1 + N}{1 + d} + 1$. Write `tfidf_vector(tokens, idf)`, which returns the count times this value for each token that `idf` knows.
3. **Many queries on one corpus:** Write a class `TextIndex(corpus, use_idf=False)` with the method `search(query, top_k=5)`. Without the weights of variant 2 it returns the same documents and scores as `similarity_search`. Only the last rounded digit of a score may differ. Take the corpus `["the the the lamp", "the blue router manual page", "the the desk"]` and the query `"the router"`. The best document is 0 with plain counts, and it is 1 with `use_idf=True`.

## Follow-ups

The source raises the first five points. The others are mine.

1. Why do you use cosine similarity, and what do Euclidean distance and Jaccard similarity do differently?
2. What should happen to a query word that is not in the corpus?
3. How would you make the ranking better?
4. What changes at 10 million documents?
5. What can word counts never capture, and what would you use then?
6. Documents are added and deleted all the time. What changes?
7. How would you measure whether the search results are good?

## Assumptions

The source asks you to settle these points first. Each choice is mine unless it says otherwise.

- **Tokens:** A token is a longest run of the letters `a` to `z` and the digits `0` to `9` after the text is put in lower case (source). Every other character separates tokens, so `don't` gives `don` and `t`, and `é` is not part of a token. No word is removed and no ending is cut off.
- **Vocabulary:** It comes from the corpus only, and the columns follow the alphabetical order of the tokens (source).
- **Unknown query words:** They are left out (source).
- **Zero vectors:** The similarity is 0 when a vector has only zeros (source).
- **Unequal lengths:** `cosine_similarity` raises `ValueError` (source). It expects finite numbers whose squares fit in a float.
- **Score and ties:** The search functions round each score to 12 decimal places. Equal scores go by the lower document index.
- **Documents with score 0:** They still appear in the result when `top_k` is large enough (source).
- **Large `top_k`:** A value above the number of documents returns every document (source).
- **Bad `top_k`:** A value below 1, a Boolean or a value that is not an integer raises `ValueError`, even for an empty corpus.
- **Empty corpus:** The result is an empty list.
- **Stored index:** `TextIndex` does not notice later changes to the corpus list.
