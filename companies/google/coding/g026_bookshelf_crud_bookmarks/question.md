# g026: Bookshelf CRUD with bookmark tracking (object-oriented design)

**Metadata:** kind coding, topic arrays, hashing and prefix sums, roles SWE, level an L4 loop that the hiring committee down-leveled to L3, round onsite round 2 coding 1 (in person), reported Jul to Sep 2026 (a reported Google interview, Sep 2026), mentions 1. The source tagged it as object-oriented design and CRUD, with no difficulty tag.

## Problem

Design a small in-memory bookshelf as a set of classes. The shelf stores books, and each book can carry bookmarks that record where the reader is.

The shelf must support the four CRUD operations on books. You can create a book, read it back by id, update its fields, and delete it. Deleting a book also deletes every bookmark it owns.

The shelf must also keep every bookmark position valid while the book changes. A bookmark always points at a real page of its book. When a book loses pages, a bookmark that pointed past the new end must move to a page that still exists. When pages are inserted or removed in the middle of a book, the bookmarks after that spot must shift so they still point at the same content.

The source report gave only this one-line statement. The method names, the bookmark rules and the follow-ups were not reported, so the assumptions below fix them. An interviewer will expect you to ask these questions yourself and pick sensible answers.

## Examples (as data)

The examples below use the API from the assumptions. Pages are numbered from 1.

1. Create and read.
   - `add_book("Dune", "Herbert", 412)` returns id `1`.
   - `get_book(1)` returns `Book(id=1, title="Dune", author="Herbert", pages=412)`.
   - `get_bookmark(1)` returns `None` because the reader has not started.
2. Bookmark and progress.
   - `set_bookmark(1, 103)` stores page 103.
   - `progress(1)` returns `103 / 412 = 0.25`.
3. Update that shortens a book.
   - `update_book(1, pages=100)` shrinks the book to 100 pages.
   - `get_bookmark(1)` now returns `100`, because page 103 no longer exists.
4. Delete.
   - `delete_book(1)` removes the book.
   - `get_book(1)` and `get_bookmark(1)` now raise `KeyError`.
   - The next `add_book(...)` returns id `2`. Ids are never reused.
5. Page edits shift bookmarks (variant B).
   - A book has 50 pages and bookmarks at pages 10, 20 and 30.
   - `insert_pages(book, at=15, count=5)` gives bookmarks at 10, 25 and 35, and the book has 55 pages.
   - `delete_pages(book, start=20, count=10)` removes pages 20 through 29. The bookmark at 25 falls inside the removed range, so it moves to page 20. The bookmark at 35 shifts to 25. The book has 45 pages, and the bookmarks are 10, 20 and 25.
6. Named bookmarks (variant A).
   - On a 300-page book, `add_named_bookmark(b, "map", 12)` and `add_named_bookmark(b, "glossary", 290)`.
   - `list_bookmarks(b)` returns `[("map", 12), ("glossary", 290)]`, sorted by page.
   - `next_bookmark(b, 13)` returns `("glossary", 290)`, the first bookmark at page 13 or later.

## Variants

- **Variant A, several named bookmarks per book:** A book may hold many labeled bookmarks instead of one reading position. List them in page order and answer "which bookmark comes next after page p".
- **Variant B, edits in the middle of a book:** Support inserting `count` pages before page `at` and deleting `count` pages starting at page `start`. Every bookmark, named or not, must keep pointing at the same content.
- **Variant C, query helpers:** List every book by one author, list the `k` most recently read books, and list the `k` books with the highest reading progress.

## Follow-ups

1. What is the time complexity of each operation, and which data structures give it?
2. How do you stop a caller from changing a book behind the shelf's back, for example by editing a returned object?
3. How would you make the shelf safe for several threads at once?
4. How would you add undo for the last operation?
5. How would you persist the shelf so it survives a restart, and how would the design change for many users?
6. A book has millions of bookmarks and receives many middle edits. How do you make page edits faster than linear in the number of bookmarks?

## Assumptions:

- Book ids are positive integers that the shelf assigns in increasing order, starting at 1. A deleted id is never reused.
- A book has a non-empty title, an author string and a page count of at least 1. Invalid input raises `ValueError`.
- An unknown book id raises `KeyError` for every operation.
- Pages are numbered from 1 to `pages`. A bookmark page must lie in that range, or the call raises `ValueError`.
- In the base problem each book has at most one reading bookmark. `None` means "not started". `set_bookmark` overwrites it and `clear_bookmark` removes it.
- `progress` is `bookmark / pages`, and it is `0.0` when there is no reading bookmark.
- When an update shortens a book, every bookmark beyond the new last page moves to the new last page. Lengthening a book leaves bookmarks where they are.
- `get_book` returns an immutable snapshot. Editing it cannot change the shelf.
- In variant A, a label is unique within its book. Adding an existing label moves that bookmark. Two labels may share a page, and ties in page order break by label.
- In variant B, `insert_pages(at, count)` needs `1 <= at <= pages + 1` and `count >= 1`. Bookmarks at page `at` or later shift up by `count`.
- In variant B, `delete_pages(start, count)` removes pages `start` to `start + count - 1`. That range must exist and must leave at least one page. A bookmark inside the range moves to `start`, or to the new last page if `start` is now past the end. Bookmarks after the range shift down by `count`.
- In variant C, a book counts as "read" when one of its bookmarks is set or moved by the reader. Creating a book also counts, so new books appear in the recent list. Ties in progress break by smaller id.
- The shelf is single-threaded and in memory. Follow-ups 3 and 5 discuss the other cases.
