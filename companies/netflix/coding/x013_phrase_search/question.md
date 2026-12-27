# x013: Find documents that contain a word or a phrase

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer, Data Platform | **Level:** not stated | **Round:** onsite coding round, in Java | **Reported:** Mar 2026, about an interview in Oct to Dec 2025 | **Mentions:** 1 full report (a trend guide counts 3 for a row that this question shares with x012 and x014) | **Difficulty:** untagged

**Source:** a reported Netflix interview (Mar 2026). The task, the limits and four sample searches were available. The hints and the test cases were not.

## Problem

You get a list of text documents and a search phrase. Whitespace splits a document into words, and the id of a document is its index in the list. The phrase holds one or more words separated by spaces.

Build an inverted index over the documents, which is a map from each word to the places where it occurs. Use it to return the original text of every document that matches the phrase. The results may come in any order.

- A phrase of one word matches every document that contains that word.
- A longer phrase matches a document only when its words appear there in the same order and at consecutive positions.
- Upper and lower case count as equal.

The bank version uses these names:

```python
def search_documents(documents: Iterable[str], phrase: str) -> list[str]: ...

class DocumentSearch:
    def __init__(self, documents: Iterable[str] = ()) -> None: ...
    def search(self, phrase: str) -> list[str]: ...              # base problem, many searches
    def search_in_order(self, phrase: str) -> list[str]: ...     # variant 1
    def search_all_words(self, phrase: str) -> list[str]: ...    # variant 2
    def find_phrase(self, phrase: str) -> dict[int, list[int]]: ...  # variant 3
    def add(self, document: str) -> int: ...                     # variant 4
    def remove(self, doc_id: int) -> None: ...                   # variant 4
```

## Examples

The source gives these four documents. It numbers them from 1 in its examples, although its text says that ids are list indices.

```text
documents = [
  "the quick brown fox",                      # document 1, id 0
  "the slow brown cow",                       # document 2, id 1
  "to be or not to be that is the question",  # document 3, id 2
  "bar foo bar barfoo"                        # document 4, id 3
]
```

These four searches come from the source:

| Phrase | Source output | Result under the written rule |
|---|---|---|
| `brown` | documents 1 and 2 | documents 1 and 2 |
| `slow brown` | document 2 | document 2 |
| `the cow` | document 2 | no document, because `slow brown` stands between the words |
| `bar bar` | document 4 | no document, because `foo` stands between the words |

The last two outputs contradict the consecutive-position rule. This bank follows the written rule in `search`, and variants 1 and 2 cover the looser rules.

These searches are mine, under the written rule:

| Phrase | Result | Reason |
|---|---|---|
| `To BE` | document 3 | Case does not matter. |
| `brown slow` | no document | The order is wrong. |
| `foo` | document 4 | `foo` is a word there. The word `barfoo` would not count. |
| `zebra` | no document | No document has the word. |

## Constraints

- There are at most $10^4$ documents.
- The document length $L$ is at most $10^3$.
- The phrase length $Q$ is at most 20.

The source does not give the units of $L$ and $Q$.

## Variants

1. **Words in order with gaps (suggested by the two odd outputs):** Write `search_in_order(phrase)`. The words must appear in order, but other words may stand between them. Each repeated word needs its own occurrence.
2. **All words in any order (mine, and it also fits the odd outputs):** Write `search_all_words(phrase)`. A word that the phrase repeats $k$ times must occur at least $k$ times.
3. **Where the phrase starts (mine):** Write `find_phrase(phrase)`. It returns a map from each matching document id to the increasing list of word positions where the phrase starts. Overlapping matches all count.
4. **Changing collection (mine):** Write `add(document)`, which returns the new id, and `remove(doc_id)`.

## Follow-ups

The source lists no follow-ups. These are the ones that I would expect.

1. Only one search will ever run. Is the index still worth building?
2. How would you handle punctuation, and forms such as `run` and `running`?
3. At most $k$ extra words may stand between neighboring phrase words. What changes?
4. Some words, such as `the`, occur in almost every document. What do you do?
5. How would you rank the results?
6. The collection no longer fits on one machine. What do you change?
7. Many threads search while documents are added. How do you keep this safe?

## Assumptions

1. **Adjacency:** The written rule wins over the two printed outputs that contradict it. Ask the interviewer about `the cow` before coding.
2. **Words:** Any run of whitespace separates words, in documents and in the phrase. Punctuation belongs to its word, so `stop,` and `stop` differ.
3. **Whole words:** A word matches only a whole word. `bar` does not match `barfoo`.
4. **Case:** Comparison uses Python's `casefold`, so `STRASSE` also matches `Straße`.
5. **Order of results:** Any order is allowed. This bank returns increasing id order.
6. **Equal documents:** Two documents with the same text have different ids, so both are returned.
7. **Returned text:** The result is the exact input string, with its own case and spacing.
8. **Empty inputs:** An empty document is legal and never matches. A phrase without a word raises `ValueError`, even when there are no documents.
9. **Boundaries:** A match may touch the start or the end of a document. It never crosses from one document into the next. Matches may overlap in `find_phrase`.
10. **Types:** A document or phrase that is not a string raises `ValueError`. So does a single string passed as the list of documents.
11. **Ids:** Ids start at 0 and are never reused. `remove` raises `ValueError` for an id that is negative, unknown, already removed or not an `int`.
12. **Limits:** I read $L$ and $Q$ as word counts, which is the harder reading for $L$. The code does not enforce the limits.
