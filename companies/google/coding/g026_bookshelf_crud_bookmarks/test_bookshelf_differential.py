"""Replays random shelf operations against a model that stores each book as a list of page tokens with bookmarks that hold tokens."""
from __future__ import annotations

import random
import unittest
from fractions import Fraction

SEED = 20261211

LABELS = ("a", "b", "c")
AUTHORS = ("A", "B", "")


class ModelShelf:
    """A slow reference shelf written from question.md.

    Each book keeps a list of unique page tokens. A bookmark stores the token
    of the page it points at, so its page number is the token's position plus
    one. Inserting or deleting pages splices the token list, which keeps every
    bookmark on its content without any page arithmetic.
    """

    def __init__(self):
        self.books = {}  # id -> {"title", "author", "tokens", "reading", "named"}
        self.created = 0
        self.recent = []  # ids, least recently read first
        self.next_token = 0

    def _tokens(self, count):
        out = list(range(self.next_token, self.next_token + count))
        self.next_token += count
        return out

    def _book(self, book_id):
        if book_id not in self.books:
            raise KeyError(book_id)
        return self.books[book_id]

    def _touch(self, book_id):
        if book_id in self.recent:
            self.recent.remove(book_id)
        self.recent.append(book_id)

    @staticmethod
    def _page(book, token):
        return book["tokens"].index(token) + 1

    @staticmethod
    def _valid(title, author, pages):
        return (isinstance(title, str) and title != "" and isinstance(author, str)
                and type(pages) is int and pages >= 1)

    def _rescue(self, book, landing_page):
        """Send every bookmark whose page no longer exists to landing_page."""
        alive = set(book["tokens"])
        landing = book["tokens"][landing_page - 1]
        if book["reading"] is not None and book["reading"] not in alive:
            book["reading"] = landing
        for label, token in book["named"].items():
            if token not in alive:
                book["named"][label] = landing

    def page_count(self, book_id):
        return len(self.books[book_id]["tokens"])

    # CRUD
    def add_book(self, title, author, pages):
        if not self._valid(title, author, pages):
            raise ValueError("bad fields")
        self.created += 1
        book_id = self.created
        self.books[book_id] = {"title": title, "author": author, "tokens": self._tokens(pages),
                               "reading": None, "named": {}}
        self._touch(book_id)
        return book_id

    def get_book(self, book_id):
        book = self._book(book_id)
        return ("Book", book_id, book["title"], book["author"], len(book["tokens"]))

    def update_book(self, book_id, title=None, author=None, pages=None):
        book = self._book(book_id)
        new_title = book["title"] if title is None else title
        new_author = book["author"] if author is None else author
        new_pages = len(book["tokens"]) if pages is None else pages
        if not self._valid(new_title, new_author, new_pages):
            raise ValueError("bad fields")
        book["title"], book["author"] = new_title, new_author
        old = len(book["tokens"])
        if new_pages > old:
            book["tokens"] += self._tokens(new_pages - old)
        elif new_pages < old:
            book["tokens"] = book["tokens"][:new_pages]
            self._rescue(book, new_pages)
        return self.get_book(book_id)

    def delete_book(self, book_id):
        self._book(book_id)
        del self.books[book_id]
        self.recent.remove(book_id)

    def __len__(self):
        return len(self.books)

    def __contains__(self, book_id):
        return book_id in self.books

    def list_books(self):
        return [self.get_book(i) for i in sorted(self.books)]

    # The single reading bookmark
    def set_bookmark(self, book_id, page):
        book = self._book(book_id)
        if not 1 <= page <= len(book["tokens"]):
            raise ValueError("page out of range")
        book["reading"] = book["tokens"][page - 1]
        self._touch(book_id)

    def get_bookmark(self, book_id):
        book = self._book(book_id)
        return None if book["reading"] is None else self._page(book, book["reading"])

    def clear_bookmark(self, book_id):
        self._book(book_id)["reading"] = None

    def progress(self, book_id):
        book = self._book(book_id)
        if book["reading"] is None:
            return 0.0
        return self._page(book, book["reading"]) / len(book["tokens"])

    # Variant A: named bookmarks
    def add_named_bookmark(self, book_id, label, page):
        book = self._book(book_id)
        if not 1 <= page <= len(book["tokens"]) or label == "":
            raise ValueError("bad bookmark")
        book["named"][label] = book["tokens"][page - 1]
        self._touch(book_id)

    def remove_named_bookmark(self, book_id, label):
        book = self._book(book_id)
        if label not in book["named"]:
            raise KeyError(label)
        del book["named"][label]

    def get_named_bookmark(self, book_id, label):
        book = self._book(book_id)
        if label not in book["named"]:
            raise KeyError(label)
        return self._page(book, book["named"][label])

    def list_bookmarks(self, book_id):
        book = self._book(book_id)
        pairs = sorted((self._page(book, t), label) for label, t in book["named"].items())
        return [(label, page) for page, label in pairs]

    def next_bookmark(self, book_id, page):
        for label, p in self.list_bookmarks(book_id):
            if p >= page:
                return (label, p)
        return None

    # Variant B: edits in the middle of a book
    def insert_pages(self, book_id, at, count):
        book = self._book(book_id)
        if type(count) is not int or count < 1:
            raise ValueError("bad count")
        if type(at) is not int or not 1 <= at <= len(book["tokens"]) + 1:
            raise ValueError("bad at")
        book["tokens"][at - 1:at - 1] = self._tokens(count)

    def delete_pages(self, book_id, start, count):
        book = self._book(book_id)
        n = len(book["tokens"])
        if type(count) is not int or type(start) is not int:
            raise ValueError("bad type")
        if count < 1 or start < 1 or start + count - 1 > n or n - count < 1:
            raise ValueError("bad range")
        del book["tokens"][start - 1:start - 1 + count]
        self._rescue(book, min(start, n - count))

    # Variant C: queries
    def books_by_author(self, author):
        return [self.get_book(i) for i in sorted(self.books) if self.books[i]["author"] == author]

    def recently_read(self, k):
        return list(reversed(self.recent))[:k]

    def top_progress(self, k):
        def exact(i):
            book = self.books[i]
            if book["reading"] is None:
                return Fraction(0)
            return Fraction(self._page(book, book["reading"]), len(book["tokens"]))

        return sorted(self.books, key=lambda i: (-exact(i), i))[:k]


def tamper(target, book_id):
    """Try to edit a returned snapshot. The shelf must not change either way."""
    snap = target.get_book(book_id)
    for field, value in (("pages", 0), ("title", "changed"), ("author", "changed")):
        try:
            setattr(snap, field, value)
        except AttributeError:
            pass


def call(target, book_cls, name, args, kwargs):
    """Run one operation and return ("ok", value) or ("raise", error kind)."""
    try:
        if name == "tamper":
            value = tamper(target, *args)
        else:
            value = getattr(target, name)(*args, **kwargs)
    except KeyError:
        return ("raise", "KeyError")
    except ValueError:
        return ("raise", "ValueError")
    except NotImplementedError:
        raise
    except Exception as exc:  # any other error type is a mismatch, reported with the input
        return ("raise", type(exc).__name__)
    return ("ok", normalize(value, book_cls))


def normalize(value, book_cls):
    if book_cls is not None and isinstance(value, book_cls):
        return ("Book", value.id, value.title, value.author, value.pages)
    if isinstance(value, list):
        return [normalize(v, book_cls) for v in value]
    return value


def probe_plan(model):
    """Return every public read of the shelf, with arguments taken from the model's state."""
    plan = [("__len__", (), {}), ("list_books", (), {})]
    for i in range(-1, model.created + 2):
        plan.append(("__contains__", (i,), {}))
    for i in sorted(model.books):
        plan += [("get_book", (i,), {}), ("get_bookmark", (i,), {}),
                 ("progress", (i,), {}), ("list_bookmarks", (i,), {})]
        for q in range(1, model.page_count(i) + 2):
            plan.append(("next_bookmark", (i, q), {}))
        for label in LABELS + ("zz",):
            plan.append(("get_named_bookmark", (i, label), {}))
    for author in AUTHORS + ("nobody",):
        plan.append(("books_by_author", (author,), {}))
    for k in range(len(model.books) + 2):
        plan.append(("recently_read", (k,), {}))
        plan.append(("top_progress", (k,), {}))
    return plan


def random_op(rng, model):
    ids = sorted(model.books)
    unknown = [i for i in range(-1, model.created + 2) if i not in model.books]

    def pick_id():
        if ids and rng.random() < 0.9:
            return rng.choice(ids)
        return rng.choice(unknown)

    def page_for(n):
        if rng.random() < 0.85:
            return rng.randint(1, n)
        return rng.choice((0, -1, n + 1))

    r = rng.random()
    if not ids or r < 0.12:
        title = "" if rng.random() < 0.08 else rng.choice(("T", "U"))
        author = None if rng.random() < 0.05 else rng.choice(AUTHORS)
        pages = rng.choice((0, -2)) if rng.random() < 0.08 else rng.randint(1, 10)
        return "add_book", (title, author, pages), {}
    book_id = pick_id()
    n = model.page_count(book_id) if book_id in model.books else 5
    if r < 0.17:
        return "delete_book", (book_id,), {}
    if r < 0.30:
        return "set_bookmark", (book_id, page_for(n)), {}
    if r < 0.34:
        if book_id in model.books and model.books[book_id]["reading"] is None:
            return "get_bookmark", (book_id,), {}
        return "clear_bookmark", (book_id,), {}
    if r < 0.49:
        label = "" if rng.random() < 0.05 else rng.choice(LABELS)
        return "add_named_bookmark", (book_id, label, page_for(n)), {}
    if r < 0.54:
        return "remove_named_bookmark", (book_id, rng.choice(LABELS)), {}
    if r < 0.64:
        kwargs = {}
        if rng.random() < 0.4:
            kwargs["title"] = "" if rng.random() < 0.1 else rng.choice(("T", "U", "V"))
        if rng.random() < 0.4:
            kwargs["author"] = rng.choice(AUTHORS)
        if rng.random() < 0.6:
            kwargs["pages"] = 0 if rng.random() < 0.1 else rng.randint(1, 14)
        return "update_book", (book_id,), kwargs
    if r < 0.78:
        at = rng.randint(1, n + 1) if rng.random() < 0.9 else rng.choice((0, n + 2))
        count = rng.randint(1, 4) if rng.random() < 0.9 else rng.choice((0, -1))
        if rng.random() < 0.5:
            return "insert_pages", (book_id,), {"at": at, "count": count}
        return "insert_pages", (book_id, at, count), {}
    if r < 0.92:
        start = rng.randint(1, n)
        count = rng.randint(1, n - start + 1)
        if rng.random() < 0.15:
            start, count = rng.choice(((0, 1), (n + 1, 1), (start, n - start + 2), (start, 0)))
        if rng.random() < 0.5:
            return "delete_pages", (book_id,), {"start": start, "count": count}
        return "delete_pages", (book_id, start, count), {}
    if r < 0.96 and book_id in model.books:
        return "tamper", (book_id,), {}
    reader = rng.choice(("get_book", "get_bookmark", "progress", "list_bookmarks",
                         "next_bookmark", "get_named_bookmark"))
    if reader == "next_bookmark":
        return reader, (book_id, rng.randint(1, n + 1)), {}
    if reader == "get_named_bookmark":
        return reader, (book_id, rng.choice(LABELS)), {}
    return reader, (book_id,), {}


def edge_scripts():
    """Return hand-picked operation sequences. Each one runs on a fresh shelf."""
    unknown_ops = [
        ("__len__", (), {}), ("list_books", (), {}), ("recently_read", (3,), {}),
        ("top_progress", (3,), {}), ("books_by_author", ("nobody",), {}),
    ]
    for bad in (1, 0, -1):
        unknown_ops += [
            ("get_book", (bad,), {}), ("update_book", (bad,), {"title": "x"}),
            ("update_book", (bad,), {"pages": 0}), ("delete_book", (bad,), {}),
            ("set_bookmark", (bad, 1), {}), ("get_bookmark", (bad,), {}),
            ("clear_bookmark", (bad,), {}), ("progress", (bad,), {}),
            ("add_named_bookmark", (bad, "a", 1), {}), ("remove_named_bookmark", (bad, "a"), {}),
            ("get_named_bookmark", (bad, "a"), {}), ("list_bookmarks", (bad,), {}),
            ("next_bookmark", (bad, 1), {}), ("insert_pages", (bad, 1, 1), {}),
            ("insert_pages", (bad, 0, 0), {}), ("delete_pages", (bad, 1, 1), {}),
        ]
    return [
        # These are examples 1 to 4 of question.md.
        [("add_book", ("Dune", "Herbert", 412), {}), ("get_book", (1,), {}),
         ("get_bookmark", (1,), {}), ("set_bookmark", (1, 103), {}), ("progress", (1,), {}),
         ("update_book", (1,), {"pages": 100}), ("get_bookmark", (1,), {}),
         ("delete_book", (1,), {}), ("get_book", (1,), {}), ("get_bookmark", (1,), {}),
         ("add_book", ("Emma", "Austen", 300), {})],
        # This is example 5, plus a reading bookmark that falls inside the deleted range.
        [("add_book", ("T", "A", 50), {}), ("add_named_bookmark", (1, "x", 10), {}),
         ("add_named_bookmark", (1, "y", 20), {}), ("add_named_bookmark", (1, "z", 30), {}),
         ("set_bookmark", (1, 25), {}), ("insert_pages", (1,), {"at": 15, "count": 5}),
         ("delete_pages", (1,), {"start": 20, "count": 10})],
        # This is example 6.
        [("add_book", ("T", "A", 300), {}), ("add_named_bookmark", (1, "map", 12), {}),
         ("add_named_bookmark", (1, "glossary", 290), {}), ("next_bookmark", (1, 13), {}),
         ("next_bookmark", (1, 12), {}), ("next_bookmark", (1, 291), {})],
        # This script reads an empty shelf and then calls every operation on unknown ids.
        unknown_ops,
        # This script edits a one-page book.
        [("add_book", ("One", "A", 1), {}), ("set_bookmark", (1, 1), {}), ("progress", (1,), {}),
         ("delete_pages", (1, 1, 1), {}), ("insert_pages", (1, 1, 3), {}),
         ("add_named_bookmark", (1, "a", 4), {}), ("delete_pages", (1, 1, 3), {}),
         ("insert_pages", (1, 2, 1), {}), ("delete_pages", (1, 2, 1), {})],
        # This script sends invalid input, including the booleans that the tests reject.
        [("add_book", ("", "A", 10), {}), ("add_book", ("T", "A", 0), {}),
         ("add_book", ("T", "A", -5), {}), ("add_book", ("T", None, 3), {}),
         ("add_book", ("T", "A", True), {}), ("add_book", ("T", "A", 10), {}),
         ("set_bookmark", (1, 0), {}), ("set_bookmark", (1, 11), {}), ("set_bookmark", (1, -1), {}),
         ("set_bookmark", (1, 4), {}), ("add_named_bookmark", (1, "a", 7), {}),
         ("update_book", (1,), {"pages": 0}), ("update_book", (1,), {"title": "", "pages": 3}),
         ("update_book", (1,), {"title": "New", "author": "B", "pages": 0}),
         ("insert_pages", (1, 12, 1), {}), ("insert_pages", (1, 1, 0), {}),
         ("insert_pages", (1, 0, 1), {}), ("insert_pages", (1, 1, -2), {}),
         ("insert_pages", (1, True, 2), {}), ("insert_pages", (1, 3, True), {}),
         ("delete_pages", (1, 5, 7), {}), ("delete_pages", (1, 0, 2), {}),
         ("delete_pages", (1, 1, 10), {}), ("delete_pages", (1, 11, 1), {}),
         ("delete_pages", (1, 3, 0), {}), ("delete_pages", (1, True, 2), {}),
         ("delete_pages", (1, "3", 2), {}), ("add_named_bookmark", (1, "", 3), {}),
         ("add_named_bookmark", (1, "b", 0), {}), ("add_named_bookmark", (1, "b", 11), {}),
         ("remove_named_bookmark", (1, "nope"), {}), ("get_named_bookmark", (1, "nope"), {}),
         ("tamper", (1,), {})],
        # Bookmarks collapse onto one page, and then labels tie, move and get removed.
        [("add_book", ("T", "A", 30), {}), ("add_named_bookmark", (1, "z", 11), {}),
         ("add_named_bookmark", (1, "a", 12), {}), ("delete_pages", (1, 10, 5), {}),
         ("add_named_bookmark", (1, "z", 2), {}), ("add_named_bookmark", (1, "b", 2), {}),
         ("remove_named_bookmark", (1, "a"), {}), ("add_named_bookmark", (1, "z", 2), {})],
        [("add_book", ("T", "A", 20), {}), ("add_named_bookmark", (1, "z", 5), {}),
         ("add_named_bookmark", (1, "m", 7), {}), ("add_named_bookmark", (1, "a", 9), {}),
         ("add_named_bookmark", (1, "q", 12), {}), ("set_bookmark", (1, 8), {}),
         ("delete_pages", (1, 5, 6), {}), ("next_bookmark", (1, 6), {}),
         ("next_bookmark", (1, 7), {}), ("insert_pages", (1, 15, 3), {}),
         ("insert_pages", (1, 19, 1), {})],
        # This script deletes a range that reaches the last page, then shrinks and lengthens the book.
        [("add_book", ("T", "A", 10), {}), ("set_bookmark", (1, 9), {}),
         ("add_named_bookmark", (1, "a", 10), {}), ("add_named_bookmark", (1, "b", 2), {}),
         ("delete_pages", (1, 8, 3), {}), ("update_book", (1,), {"pages": 3}),
         ("update_book", (1,), {"pages": 12}), ("update_book", (1,), {"pages": 1}),
         ("update_book", (1,), {"title": "Same"})],
        # This script checks the author index, duplicate titles and an empty author.
        [("add_book", ("A1", "Le Guin", 100), {}), ("add_book", ("B1", "Le Guin", 100), {}),
         ("add_book", ("C1", "Banks", 100), {}), ("add_book", ("C1", "Banks", 100), {}),
         ("add_book", ("E", "", 3), {}), ("books_by_author", ("Le Guin",), {}),
         ("update_book", (2,), {"author": "Banks"}), ("books_by_author", ("Banks",), {}),
         ("delete_book", (1,), {}), ("books_by_author", ("Le Guin",), {}),
         ("books_by_author", ("",), {}), ("update_book", (5,), {"author": "Banks"}),
         ("books_by_author", ("",), {}), ("books_by_author", ("Banks",), {})],
        # This script checks recency and progress ties. Clearing, removing, updating and page edits are not reading.
        [("add_book", ("T0", "A", 10), {}), ("add_book", ("T1", "A", 10), {}),
         ("add_book", ("T2", "A", 10), {}), ("add_book", ("T3", "A", 20), {}),
         ("set_bookmark", (1, 5), {}), ("set_bookmark", (3, 5), {}), ("set_bookmark", (4, 10), {}),
         ("set_bookmark", (2, 9), {}), ("set_bookmark", (1, 5), {}), ("clear_bookmark", (2,), {}),
         ("add_named_bookmark", (2, "a", 3), {}), ("set_bookmark", (4, 10), {}),
         ("remove_named_bookmark", (2, "a"), {}), ("get_bookmark", (2,), {}),
         ("update_book", (1,), {"pages": 8}), ("update_book", (2,), {"title": "New"}),
         ("insert_pages", (3, 1, 2), {}), ("delete_pages", (1, 1, 2), {}),
         ("tamper", (2,), {}), ("set_bookmark", (3, 7), {}),
         ("set_bookmark", (3, 7), {}), ("delete_book", (3,), {}), ("add_book", ("T4", "B", 5), {}),
         ("top_progress", (10,), {}), ("recently_read", (10,), {})],
    ]


class BookshelfDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        book_cls = getattr(solution, "Book", None)
        rng = random.Random(SEED)
        checked = 0

        def step(shelf, model, op, history):
            name, args, kwargs = op
            history.append(op)
            want = call(model, None, name, args, kwargs)
            got = call(shelf, book_cls, name, args, kwargs)
            if got != want:
                self.fail(f"{name} gave {got!r}, expected {want!r}, seed {SEED} {history!r}")
            for probe in probe_plan(model):
                p_name, p_args, p_kwargs = probe
                want = call(model, None, p_name, p_args, p_kwargs)
                got = call(shelf, book_cls, p_name, p_args, p_kwargs)
                if got != want:
                    self.fail(f"after {name}, {p_name}{p_args} gave {got!r}, expected {want!r}, "
                              f"seed {SEED} {history!r}")

        for script in edge_scripts():
            shelf, model, history = solution.Bookshelf(), ModelShelf(), []
            for op in script:
                step(shelf, model, op, history)
                checked += 1
        while checked < 500:
            shelf, model, history = solution.Bookshelf(), ModelShelf(), []
            for _ in range(rng.randint(1, 30)):
                step(shelf, model, random_op(rng, model), history)
                checked += 1


if __name__ == "__main__":
    unittest.main()
