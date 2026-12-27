# f035: Document store with predicate queries

- **Kind:** coding
- **Topic:** stacks, queues and monotonic structures
- **Roles:** SWE
- **Level:** untagged
- **Round:** untagged, 55 minutes
- **Reported month:** untagged. A trend guide of May 2026 lists it among the new questions of January to April 2026.
- **Mentions:** 1
- **Difficulty:** untagged
- **Source:** a reported Snowflake interview (month untagged). Only a short summary was available, and its last sentence was cut off. The summary gives two method names, one sample predicate and the follow-up method. This bank wrote the exact rules below.

## Problem

You are writing the core of a small web server that holds text documents. Clients name a document by its file name. Write a class that supports two operations.

- `InsertDoc(filename)` adds the document with that name to the store.
- `CheckContains(filename, predicate)` returns whether the words of that document satisfy the predicate.

A predicate is a string that joins terms with `&&` (and) and `||` (or), for example `a && b || c`. A term is true for a document when the document contains that word. The operator `&&` binds tighter than `||`, so the example means "both a and b, or else c".

The Python version for this bank uses these names:

```python
class DocumentStore:
    def __init__(self, read_file: Callable[[str], str], allow_grouping: bool = False) -> None: ...
    def insert_doc(self, filename: str) -> None: ...
    def check_contains(self, filename: str, predicate: str) -> bool: ...
    def get_all_files(self, predicate: str) -> list[str]: ...   # Follow-up 1

def split_words(text: str) -> list[str]: ...
```

`read_file(filename)` returns the text of a file. The flag `allow_grouping` belongs to Variant 1, so leave it at `False` for the base problem.

## Examples

The source shows no worked example. It gives only the predicate `a && b || c`. The files and results below were written for this bank.

| File | Text |
|---|---|
| `f1.txt` | `a b` |
| `f2.txt` | `a` |
| `f3.txt` | `c d` |
| `f4.txt` | `b` |
| `f5.txt` | (empty) |

| Call | Result |
|---|---|
| `check_contains("f1.txt", "a && b \|\| c")` | `True` |
| `check_contains("f2.txt", "a && b \|\| c")` | `False` |
| `check_contains("f3.txt", "a && b \|\| c")` | `True` |
| `check_contains("f5.txt", "a && b \|\| c")` | `False` |
| `check_contains("f1.txt", "a &&")` | raises `ValueError` |

A document with the text `The Catalog, 2026!` contains the words `the`, `catalog` and `2026`. It does not contain the word `cat`.

## Constraints

The source gives no limits. This bank uses the following targets.

- A store holds up to about $10^5$ documents with a few hundred words each.
- A predicate may have tens of thousands of terms.
- Checks and queries are much more common than inserts.

## Variants

The source shows no variants. Both of these were added for this bank.

1. **Parentheses and negation:** With `allow_grouping=True`, a predicate may also use `(`, `)` and a prefix `!`. The operator `!` binds tighter than `&&`. For the files above, `a && (b || c)` matches only `f1.txt`, and `!a && !c` matches `f4.txt` and `f5.txt`.
2. **Sharded store:** Write `ShardedDocumentStore(read_file, shard_count, allow_grouping=False)` with the same three operations. It keeps each file in exactly one of `shard_count` separate stores. A method `shard_of(filename)` returns the number of that store, and the number must be the same in every process.

## Follow-ups

These follow-ups were reported:

1. Add `GetAllFiles(predicate)`, which returns every file that satisfies the predicate. For the files above, `a && b || c` returns `f1.txt` and `f3.txt`, and `a || b && c` returns `f1.txt` and `f2.txt`.
2. Discuss a distributed version of the store. The sentence in the source is cut off here. The trend guide adds only the keywords sharding and replica policy.

The trend guide names these as common follow-ups for Snowflake coding questions in general. It does not tie them to this question:

3. How do you make the store safe when many threads insert and query at once?
4. How do you insert a document that is too large to hold in memory, when its text arrives in pieces?

These probes were added for this bank:

5. How would you speed up a query that joins a very common word and a very rare word with `&&`?
6. What changes if the same predicates are sent again and again?

## Assumptions

1. **Content:** `InsertDoc` takes only a name, so the store reads the text through the `read_file` function that the caller supplies.
2. **Words:** A word is a longest run of letters, digits and underscores, as Python's `str.isalnum` defines letters and digits. Everything else separates words, so `don't` holds the words `don` and `t`.
3. **Case:** Matching ignores case through `str.casefold`. No other Unicode normalization is done.
4. **Whole words:** A term matches a whole word and never a part of one. How often a word occurs does not matter.
5. **Terms:** A term uses the same characters as a word. A predicate such as `a-b` is malformed.
6. **Precedence:** `&&` binds tighter than `||`. Spaces around operators are optional.
7. **Base grammar:** Parentheses and `!` are malformed unless `allow_grouping` is `True`.
8. **Malformed predicates:** An empty predicate, a missing term, a missing operator, a single `&` or `|`, and unbalanced parentheses all raise `ValueError`. The whole predicate is checked, even when its first terms already decide the answer.
9. **Unknown file:** `check_contains` raises `KeyError` for a file that was never inserted. When the predicate is malformed as well, `ValueError` comes first.
10. **Second insert:** Inserting a name again reads the file again and replaces the old version.
11. **Failed read:** When `read_file` raises, the error passes through and the store stays as it was. An empty file name raises `ValueError`.
12. **Empty document:** It is a stored document with no words. A plain term is false for it, and `!a` is true for it.
13. **Order of results:** `get_all_files` returns names in sorted order. It returns an empty list when nothing matches.
14. **Shard count:** A `shard_count` below 1 raises `ValueError`.
15. **Threads:** The base class serves one thread at a time. Follow-up 3 covers the rest.
