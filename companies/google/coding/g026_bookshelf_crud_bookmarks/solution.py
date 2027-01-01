"""g026: Bookshelf CRUD with bookmark tracking.

One class, ``Bookshelf``, covers the base problem and all three variants.

Base problem: create, read, update and delete books, plus one reading
bookmark per book that always points at a real page.

Variant A: several named bookmarks per book, listed in page order, with a
"next bookmark at or after page p" query.

Variant B: insert or delete pages in the middle of a book, and shift every
bookmark so it keeps pointing at the same content.

Variant C: books by author, the k most recently read books, and the k books
with the highest reading progress.

Pages are numbered from 1. Unknown ids raise KeyError. Bad arguments raise
ValueError.
"""

from __future__ import annotations

import bisect
import heapq
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Set, Tuple


@dataclass(frozen=True)
class Book:
    """Immutable snapshot of a book that the shelf hands to callers."""

    id: int
    title: str
    author: str
    pages: int


@dataclass
class _BookRecord:
    """Mutable internal state for one book. Callers never see this object."""

    id: int
    title: str
    author: str
    pages: int
    reading: Optional[int] = None  # the single reading bookmark (base problem)
    named: Dict[str, int] = field(default_factory=dict)  # label -> page
    order: List[Tuple[int, str]] = field(default_factory=list)  # sorted (page, label)

    def snapshot(self) -> Book:
        return Book(self.id, self.title, self.author, self.pages)


class Bookshelf:
    """In-memory bookshelf with CRUD on books and self-correcting bookmarks."""

    def __init__(self) -> None:
        self._books: Dict[int, _BookRecord] = {}
        self._next_id = 1
        self._by_author: Dict[str, Set[int]] = {}
        # Keys are book ids, ordered from least to most recently read.
        self._recent: "OrderedDict[int, None]" = OrderedDict()

    # ------------------------------------------------------------------
    # Validation helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _check_fields(title: str, author: str, pages: int) -> None:
        if not isinstance(title, str) or not title:
            raise ValueError("title must be a non-empty string")
        if not isinstance(author, str):
            raise ValueError("author must be a string")
        if not isinstance(pages, int) or isinstance(pages, bool) or pages < 1:
            raise ValueError("pages must be an integer >= 1")

    @staticmethod
    def _is_int(x: object) -> bool:
        """True for a real int. ``bool`` is rejected even though it subclasses int."""
        return isinstance(x, int) and not isinstance(x, bool)

    def _get(self, book_id: int) -> _BookRecord:
        try:
            return self._books[book_id]
        except KeyError:
            raise KeyError(f"no book with id {book_id}") from None

    @staticmethod
    def _check_page(rec: _BookRecord, page: int) -> None:
        if not isinstance(page, int) or isinstance(page, bool) or not 1 <= page <= rec.pages:
            raise ValueError(f"page {page} is outside 1..{rec.pages}")

    def _touch(self, book_id: int) -> None:
        self._recent[book_id] = None
        self._recent.move_to_end(book_id)

    # ------------------------------------------------------------------
    # Base problem: CRUD
    # ------------------------------------------------------------------
    def add_book(self, title: str, author: str, pages: int) -> int:
        """Create a book and return its new id. O(1)."""
        self._check_fields(title, author, pages)
        book_id = self._next_id
        self._next_id += 1
        self._books[book_id] = _BookRecord(book_id, title, author, pages)
        self._by_author.setdefault(author, set()).add(book_id)
        self._touch(book_id)
        return book_id

    def get_book(self, book_id: int) -> Book:
        """Return an immutable snapshot of the book. O(1)."""
        return self._get(book_id).snapshot()

    def update_book(
        self,
        book_id: int,
        title: Optional[str] = None,
        author: Optional[str] = None,
        pages: Optional[int] = None,
    ) -> Book:
        """Change any subset of fields. Shrinking clamps bookmarks.

        The cost is O(1), or O(m log m) when the book shrinks.
        """
        rec = self._get(book_id)
        new_title = rec.title if title is None else title
        new_author = rec.author if author is None else author
        new_pages = rec.pages if pages is None else pages
        self._check_fields(new_title, new_author, new_pages)  # validate before mutating

        if new_author != rec.author:
            ids = self._by_author[rec.author]
            ids.discard(book_id)
            if not ids:
                del self._by_author[rec.author]
            self._by_author.setdefault(new_author, set()).add(book_id)

        rec.title, rec.author = new_title, new_author
        if new_pages < rec.pages:
            # Pages are cut from the end, so clamp anything past the new end.
            self._remap(rec, lambda p: min(p, new_pages))
        rec.pages = new_pages
        return rec.snapshot()

    def delete_book(self, book_id: int) -> None:
        """Remove the book and all its bookmarks. O(1) plus freeing them."""
        rec = self._get(book_id)
        del self._books[book_id]
        ids = self._by_author[rec.author]
        ids.discard(book_id)
        if not ids:
            del self._by_author[rec.author]
        self._recent.pop(book_id, None)

    def __len__(self) -> int:
        return len(self._books)

    def __contains__(self, book_id: object) -> bool:
        return book_id in self._books

    def list_books(self) -> List[Book]:
        """All books in id order."""
        return [self._books[i].snapshot() for i in sorted(self._books)]

    # ------------------------------------------------------------------
    # Base problem: the single reading bookmark
    # ------------------------------------------------------------------
    def set_bookmark(self, book_id: int, page: int) -> None:
        rec = self._get(book_id)
        self._check_page(rec, page)
        rec.reading = page
        self._touch(book_id)

    def get_bookmark(self, book_id: int) -> Optional[int]:
        return self._get(book_id).reading

    def clear_bookmark(self, book_id: int) -> None:
        self._get(book_id).reading = None

    def progress(self, book_id: int) -> float:
        rec = self._get(book_id)
        return 0.0 if rec.reading is None else rec.reading / rec.pages

    # ------------------------------------------------------------------
    # Variant A: named bookmarks
    # ------------------------------------------------------------------
    def add_named_bookmark(self, book_id: int, label: str, page: int) -> None:
        """Add or move a labeled bookmark. O(m) for the sorted-list insert."""
        rec = self._get(book_id)
        self._check_page(rec, page)
        if not isinstance(label, str) or not label:
            raise ValueError("label must be a non-empty string")
        if label in rec.named:
            self._drop_from_order(rec, label)
        rec.named[label] = page
        bisect.insort(rec.order, (page, label))
        self._touch(book_id)

    def remove_named_bookmark(self, book_id: int, label: str) -> None:
        rec = self._get(book_id)
        if label not in rec.named:
            raise KeyError(f"book {book_id} has no bookmark {label!r}")
        self._drop_from_order(rec, label)
        del rec.named[label]

    def get_named_bookmark(self, book_id: int, label: str) -> int:
        rec = self._get(book_id)
        if label not in rec.named:
            raise KeyError(f"book {book_id} has no bookmark {label!r}")
        return rec.named[label]

    def list_bookmarks(self, book_id: int) -> List[Tuple[str, int]]:
        """Named bookmarks sorted by (page, label). O(m)."""
        return [(label, page) for page, label in self._get(book_id).order]

    def next_bookmark(self, book_id: int, page: int) -> Optional[Tuple[str, int]]:
        """First named bookmark at page >= ``page``, or None. O(log m)."""
        rec = self._get(book_id)
        i = bisect.bisect_left(rec.order, (page, ""))
        if i == len(rec.order):
            return None
        p, label = rec.order[i]
        return (label, p)

    @staticmethod
    def _drop_from_order(rec: _BookRecord, label: str) -> None:
        key = (rec.named[label], label)
        i = bisect.bisect_left(rec.order, key)
        del rec.order[i]

    # ------------------------------------------------------------------
    # Variant B: edits in the middle of a book
    # ------------------------------------------------------------------
    def insert_pages(self, book_id: int, at: int, count: int) -> None:
        """Insert ``count`` pages before page ``at``. O(m)."""
        rec = self._get(book_id)
        if not self._is_int(count) or count < 1:
            raise ValueError("count must be >= 1")
        if not self._is_int(at) or not 1 <= at <= rec.pages + 1:
            raise ValueError(f"at must be in 1..{rec.pages + 1}")
        rec.pages += count
        self._remap(rec, lambda p: p + count if p >= at else p)

    def delete_pages(self, book_id: int, start: int, count: int) -> None:
        """Delete pages start..start+count-1. O(m log m) because of re-sorting."""
        rec = self._get(book_id)
        if not self._is_int(count) or count < 1:
            raise ValueError("count must be >= 1")
        if not self._is_int(start) or start < 1:
            raise ValueError("the deleted range must lie inside the book")
        end = start + count - 1
        if end > rec.pages:
            raise ValueError("the deleted range must lie inside the book")
        if count >= rec.pages:
            raise ValueError("a book must keep at least one page")
        new_pages = rec.pages - count
        landing = min(start, new_pages)  # where bookmarks inside the range go

        def move(p: int) -> int:
            if p < start:
                return p
            if p <= end:
                return landing
            return p - count

        rec.pages = new_pages
        self._remap(rec, move)

    @staticmethod
    def _remap(rec: _BookRecord, fn: Callable[[int], int]) -> None:
        """Apply a non-decreasing page map to every bookmark of one book.

        A non-decreasing map keeps the (page, label) list sorted except where
        several pages collapse onto one, so a final sort restores the label
        tie-break. Python's sort is linear on nearly sorted input.
        """
        if rec.reading is not None:
            rec.reading = fn(rec.reading)
        if rec.named:
            rec.order = sorted((fn(p), label) for p, label in rec.order)
            rec.named = {label: p for p, label in rec.order}

    # ------------------------------------------------------------------
    # Variant C: query helpers
    # ------------------------------------------------------------------
    def books_by_author(self, author: str) -> List[Book]:
        """All books by ``author`` in id order. O(r log r) for r results."""
        return [self._books[i].snapshot() for i in sorted(self._by_author.get(author, ()))]

    def recently_read(self, k: int) -> List[int]:
        """Up to k book ids, most recently read first. O(k)."""
        out: List[int] = []
        for book_id in reversed(self._recent):
            if len(out) >= k:
                break
            out.append(book_id)
        return out

    def top_progress(self, k: int) -> List[int]:
        """Up to k book ids with the highest progress, ties by smaller id. O(n log k)."""
        if k <= 0:
            return []
        best = heapq.nsmallest(
            k, self._books, key=lambda i: (-self.progress(i), i)
        )
        return list(best)
