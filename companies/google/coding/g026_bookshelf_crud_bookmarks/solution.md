# g026 solution: Bookshelf CRUD with bookmark tracking

The report gave only a one-line statement, so the interviewer is testing two things. The first is whether you scope an open design question with good questions. The second is whether you produce clean classes with correct invariants and sensible complexity.

## Clarifying questions:

1. Does a book have one bookmark (a reading position) or several named bookmarks? I build one first and add named bookmarks as a variant.
2. Are pages numbered from 1, and can a book have zero pages? I use pages 1 to `pages`, with at least one page.
3. What should happen to a bookmark when an update shortens the book? I move it to the new last page.
4. Can pages be inserted or removed in the middle of a book? If so, bookmarks after the edit must shift so they keep pointing at the same content.
5. Who assigns ids, and can a deleted id come back? The shelf assigns increasing ids and never reuses one.
6. How should errors surface? I raise `KeyError` for an unknown id and `ValueError` for a bad page or field.
7. Do callers get a live object or a copy? I return an immutable snapshot so no caller can break an invariant.
8. Which queries matter beyond CRUD? Typical ones are books by author, recently read books and top reading progress.

## Brute force:

Store books in a plain list and find a book by scanning for its id. Each CRUD call then costs $O(n)$ for $n$ books.

For page edits, a literal model stores every page as a list element and stores each bookmark as a reference to a page element. An insert or delete splices the page list, and finding a bookmark's page number needs a linear search. That costs $O(P)$ per edit and $O(P)$ per lookup, where $P$ is the page count. The test file uses exactly this model as its reference, because it tracks content directly and is easy to trust.

## Optimal approach:

**Key insight:** A bookmark only needs its page number, and every page edit is a non-decreasing map on page numbers. So each edit becomes one pass that rewrites each bookmark's number, and the shelf never stores pages at all.

The design has three parts.

- **Storage:** A hash map from id to an internal `_BookRecord` gives $O(1)$ create, read, update and delete. A counter hands out ids. Callers only see a frozen `Book` dataclass, so the internal record stays private.
- **Bookmarks:** Each record holds an optional reading page for the base problem. For variant A it also holds a dict from label to page plus a list of `(page, label)` pairs kept sorted. The dict answers "where is label x" in $O(1)$, and the sorted list answers "next bookmark at or after page p" with one binary search.
- **Indexes for queries:** A dict from author to a set of ids serves `books_by_author`. An `OrderedDict` keyed by id serves recency, because moving a key to the end is $O(1)$. `top_progress` uses `heapq.nsmallest` with key $(-\text{progress}, \text{id})$.

Every change to page numbers goes through one helper, `_remap(rec, fn)`. Here is the map `fn` for each edit.

- **Shrink by update to $N'$ pages:** $p \mapsto \min(p, N')$.
- **Insert $c$ pages before page $a$:** $p \mapsto p + c$ when $p \ge a$, else $p$.
- **Delete pages $s$ to $e = s + c - 1$:** $p \mapsto p$ when $p < s$. $p \mapsto \min(s, N - c)$ when $s \le p \le e$. $p \mapsto p - c$ when $p > e$.

All three maps are non-decreasing, so the sorted bookmark list stays sorted by page. The delete map can collapse several pages onto one page, which can break the label tie-break. One final sort fixes that, and Python's sort runs in near-linear time on nearly sorted input.

## Why it is optimal:

- CRUD by id cannot beat $O(1)$, and a hash map achieves it.
- A page edit can change the page number of every one of the book's $m$ bookmarks. The example with bookmarks at 10, 20 and 30 shows this, since an insert at page 1 changes all three. Any design that stores explicit page numbers must therefore write $\Omega(m)$ values in the worst case, so $O(m)$ per edit is tight for that representation. Follow-up 6 shows how to drop below it by storing numbers implicitly.
- "Next bookmark after page p" over $m$ sorted items needs $\Omega(\log m)$ comparisons in the comparison model, and binary search meets that bound.
- Without a maintained progress index, top $k$ by progress must look at all $n$ books once, since any of them could be the best. That costs $\Omega(n)$, and the heap adds only a $\log k$ factor.

## Complexity:

Let $n$ be the number of books, $m$ the bookmarks on one book and $k$ the size of a query result.

| Operation | Time | Notes |
|---|---|---|
| `add_book`, `get_book`, `delete_book` | $O(1)$ | Deleting also frees the book's $m$ bookmarks. |
| `update_book` | $O(1)$, or $O(m \log m)$ when it shrinks the book | The sort is near-linear in practice. |
| `set_bookmark`, `get_bookmark`, `progress` | $O(1)$ | |
| `add_named_bookmark`, `remove_named_bookmark` | $O(m)$ | The cost is the list insert or delete. A balanced tree makes it $O(\log m)$. |
| `next_bookmark` | $O(\log m)$ | Binary search. |
| `list_bookmarks` | $O(m)$ | Already sorted. |
| `insert_pages` | $O(m)$ | |
| `delete_pages` | $O(m \log m)$ worst case | Near-linear because the list is nearly sorted. |
| `books_by_author` | $O(r \log r)$ for $r$ results | Sorted by id for a stable answer. |
| `recently_read(k)` | $O(k)$ | |
| `top_progress(k)` | $O(n \log k)$ | |

Space is $O(n + B)$, where $B$ is the total number of bookmarks on the shelf.

## Variants:

- **Variant A, named bookmarks:** The base design keeps one optional integer. Variant A adds the label dict and the sorted list. Moving an existing label first removes its old pair from the list, which keeps one entry per label. Ties on the same page sort by label, so the order is deterministic.
- **Variant B, middle edits:** The base design needs only the shrink map. Variant B adds the insert and delete maps above. Both reuse `_remap`, so the reading bookmark and the named bookmarks can never disagree. The delete case sends a bookmark inside the removed range to `start`, because that page now holds the first content after the cut. If `start` is past the new end, the bookmark goes to the new last page.
- **Variant C, queries:** The author index must change on `update_book` when the author changes, and it must drop empty sets on delete. The recency list touches a book on create and whenever the reader sets or moves a bookmark. Clearing or removing a bookmark is not reading, so it does not touch the book.

## Follow-ups:

1. **Complexity and data structures:** See the table above. The main choices are a hash map for $O(1)$ id lookups, a sorted list for ordered bookmark queries, an `OrderedDict` for recency and a heap for top $k$.
2. **Encapsulation:** Callers get a frozen `Book` snapshot. The mutable `_BookRecord` stays private, and all writes go through shelf methods that validate first and mutate second. `update_book` checks every new field before it changes anything, so a failed update leaves the book unchanged. The tests check this.
3. **Thread safety:** The simplest safe answer is one `threading.Lock` around every public method. Every operation is short, so contention stays low. For more concurrency, use a lock per book for bookmark and page operations, and keep a shelf-level lock only for create, delete and the shared indexes. Always take the shelf lock before a book lock to avoid deadlock. A read-mostly workload can use a reader-writer lock instead.
4. **Undo:** Use the command pattern. Each mutating call pushes an inverse command onto a stack. An insert of $c$ pages at $a$ has the inverse "delete $c$ pages at $a$", but a delete is not exactly invertible, because several bookmarks may have collapsed onto one page. So a delete stores a small snapshot of the old pages and bookmarks for that one book. `delete_book` stores the whole record, and undo puts it back under the same id. That is safe because ids are never reused.
5. **Persistence and many users:** Write each mutation to an append-only log and take periodic snapshots, then rebuild state by loading the snapshot and replaying the log. For many users, move to a database with tables for books and for bookmarks, keyed by (user, book) and (user, book, label). An index on (user, book, page) then serves "next bookmark". Apply a middle edit with one `UPDATE ... SET page = page + c WHERE book = ? AND page >= ?` statement inside a transaction.
6. **Faster middle edits with many bookmarks:** Store bookmarks in a balanced tree or a treap keyed by page, with a lazy "add $\delta$" tag on each subtree. An insert splits the tree at page $a$ and tags the right part with $+c$. A delete splits into three parts, sets the middle part's pages to the landing page, tags the right part with $-c$ and merges them back. Each edit then costs $O(\log m)$ plus $O(d)$ for the $d$ bookmarks inside a deleted range. A Fenwick tree of shifts can handle inserts alone, but the collapse that a delete causes breaks it, so the lazy tree is the cleaner answer.

## Pitfalls:

- **Off-by-one at the ends:** `insert_pages` must accept `at = pages + 1` to append. `delete_pages` must reject a range that ends past the last page.
- **Deleting the whole book's content:** A delete that would leave zero pages must fail. Otherwise a bookmark has no valid page to land on.
- **Landing page past the end:** When the deleted range reaches the end, `start` no longer exists. Land on the new last page.
- **Validate before mutating:** Checking fields after changing some of them leaves a half-updated book when the call fails.
- **Stale indexes:** A changed author must move between author sets. A deleted book must leave the author index and the recency list.
- **Reused ids:** Reusing an id after delete lets a stale caller edit the wrong book. Use a monotone counter.
- **Tie-break after collapse:** Several bookmarks can land on one page after a delete, so re-sort by `(page, label)`.
- **Leaking mutable state:** Returning the internal record lets callers set `pages = 0` and break every invariant.
- **Booleans as integers:** In Python `True` is an `int`, so the validators reject `bool` explicitly.

## How to say it in the interview:

1. "The prompt is open, so let me pin the rules first." Then ask about one versus many bookmarks, page numbering, what shortening does, middle edits, ids and error handling, and write the answers as a short list.
2. "I will use a `Book` value object that callers see and a private record inside a `Bookshelf` class. A hash map from id to record gives O(1) CRUD, and a counter gives ids that are never reused."
3. "The invariant is that every bookmark points at a real page of its book. Every page change is a non-decreasing map on page numbers, so one helper applies the map to all bookmarks." Then write the three maps for shrink, insert and delete.
4. Write the code for CRUD and the single bookmark first, then add named bookmarks with a dict and a sorted list for the "next bookmark" query.
5. Walk through the example with bookmarks at 10, 20 and 30, using an insert at 15 and then a delete of pages 20 to 29. Then state the complexity of each operation.
6. Close with the follow-ups you would expect: locking, undo through the command pattern, persistence, and a lazy-propagation tree when middle edits must be faster than linear.

## Note on the source

The report gave no examples, method names or follow-ups. Every example in `question.md` is constructed to match the stated assumptions, so none of them disagrees with the source.
