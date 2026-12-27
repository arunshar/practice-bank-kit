"""Tests for g026 Bookshelf. Run: practicebank test g026 --target solution"""

import dataclasses
import itertools
import random
import unittest
from typing import Dict, List, Optional

from solution import Book, Bookshelf


class TestExamples(unittest.TestCase):
    """Every example from question.md, in order."""

    def test_example_1_create_and_read(self):
        s = Bookshelf()
        self.assertEqual(s.add_book("Dune", "Herbert", 412), 1)
        self.assertEqual(s.get_book(1), Book(1, "Dune", "Herbert", 412))
        self.assertIsNone(s.get_bookmark(1))

    def test_examples_2_to_4(self):
        s = Bookshelf()
        b = s.add_book("Dune", "Herbert", 412)
        s.set_bookmark(b, 103)
        self.assertAlmostEqual(s.progress(b), 0.25)
        s.update_book(b, pages=100)
        self.assertEqual(s.get_bookmark(b), 100)
        s.delete_book(b)
        with self.assertRaises(KeyError):
            s.get_book(b)
        with self.assertRaises(KeyError):
            s.get_bookmark(b)
        self.assertEqual(s.add_book("Emma", "Austen", 300), 2)

    def test_example_5_page_edits(self):
        s = Bookshelf()
        b = s.add_book("T", "A", 50)
        for lab, p in (("x", 10), ("y", 20), ("z", 30)):
            s.add_named_bookmark(b, lab, p)
        s.insert_pages(b, at=15, count=5)
        self.assertEqual(s.list_bookmarks(b), [("x", 10), ("y", 25), ("z", 35)])
        self.assertEqual(s.get_book(b).pages, 55)
        s.delete_pages(b, start=20, count=10)
        self.assertEqual(s.list_bookmarks(b), [("x", 10), ("y", 20), ("z", 25)])
        self.assertEqual(s.get_book(b).pages, 45)

    def test_example_6_named(self):
        s = Bookshelf()
        b = s.add_book("T", "A", 300)
        s.add_named_bookmark(b, "map", 12)
        s.add_named_bookmark(b, "glossary", 290)
        self.assertEqual(s.list_bookmarks(b), [("map", 12), ("glossary", 290)])
        self.assertEqual(s.next_bookmark(b, 13), ("glossary", 290))
        self.assertEqual(s.next_bookmark(b, 12), ("map", 12))
        self.assertIsNone(s.next_bookmark(b, 291))


class TestEdgeCases(unittest.TestCase):
    def test_empty_shelf(self):
        s = Bookshelf()
        self.assertEqual(len(s), 0)
        self.assertEqual(s.list_books(), [])
        self.assertEqual(s.recently_read(3), [])
        self.assertEqual(s.top_progress(3), [])
        self.assertEqual(s.books_by_author("nobody"), [])
        with self.assertRaises(KeyError):
            s.delete_book(1)
        with self.assertRaises(KeyError):
            s.update_book(1, title="x")

    def test_single_page_book(self):
        s = Bookshelf()
        b = s.add_book("One", "A", 1)
        s.set_bookmark(b, 1)
        self.assertEqual(s.progress(b), 1.0)
        with self.assertRaises(ValueError):
            s.delete_pages(b, 1, 1)  # would leave zero pages
        s.insert_pages(b, 1, 3)  # insert before page 1
        self.assertEqual(s.get_bookmark(b), 4)

    def test_invalid_input(self):
        s = Bookshelf()
        for args in (("", "A", 10), ("T", "A", 0), ("T", "A", -5), ("T", None, 3), ("T", "A", True)):
            with self.assertRaises(ValueError):
                s.add_book(*args)
        b = s.add_book("T", "A", 10)
        for p in (0, 11, -1):
            with self.assertRaises(ValueError):
                s.set_bookmark(b, p)
        with self.assertRaises(ValueError):
            s.update_book(b, pages=0)
        self.assertEqual(s.get_book(b).pages, 10)  # failed update changed nothing
        with self.assertRaises(ValueError):
            s.insert_pages(b, 12, 1)
        with self.assertRaises(ValueError):
            s.insert_pages(b, 1, 0)
        with self.assertRaises(ValueError):
            s.delete_pages(b, 5, 7)
        with self.assertRaises(ValueError):
            s.add_named_bookmark(b, "", 3)
        with self.assertRaises(KeyError):
            s.remove_named_bookmark(b, "nope")
        with self.assertRaises(KeyError):
            s.get_named_bookmark(b, "nope")

    def test_snapshot_is_immutable(self):
        s = Bookshelf()
        b = s.add_book("T", "A", 10)
        snap = s.get_book(b)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            snap.pages = 1  # type: ignore[misc]
        self.assertEqual(s.get_book(b).pages, 10)

    def test_delete_pages_at_end_lands_on_last_page(self):
        s = Bookshelf()
        b = s.add_book("T", "A", 10)
        s.set_bookmark(b, 9)
        s.delete_pages(b, 8, 3)  # removes 8, 9, 10
        self.assertEqual(s.get_book(b).pages, 7)
        self.assertEqual(s.get_bookmark(b), 7)

    def test_ties_on_same_page_sort_by_label(self):
        s = Bookshelf()
        b = s.add_book("T", "A", 30)
        s.add_named_bookmark(b, "z", 11)
        s.add_named_bookmark(b, "a", 12)
        s.delete_pages(b, 10, 5)  # both collapse onto page 10
        self.assertEqual(s.list_bookmarks(b), [("a", 10), ("z", 10)])
        s.add_named_bookmark(b, "z", 2)  # moving an existing label
        self.assertEqual(s.list_bookmarks(b), [("z", 2), ("a", 10)])
        s.remove_named_bookmark(b, "a")
        self.assertEqual(s.list_bookmarks(b), [("z", 2)])

    def test_author_index_and_update(self):
        s = Bookshelf()
        a = s.add_book("A1", "Le Guin", 100)
        b = s.add_book("B1", "Le Guin", 100)
        c = s.add_book("C1", "Banks", 100)
        self.assertEqual([x.id for x in s.books_by_author("Le Guin")], [a, b])
        s.update_book(b, author="Banks")
        self.assertEqual([x.id for x in s.books_by_author("Banks")], [b, c])
        s.delete_book(a)
        self.assertEqual(s.books_by_author("Le Guin"), [])

    def test_recent_and_progress_ties(self):
        s = Bookshelf()
        ids = [s.add_book(f"T{i}", "A", 10) for i in range(4)]
        self.assertEqual(s.recently_read(10), ids[::-1])
        s.set_bookmark(ids[0], 5)
        s.set_bookmark(ids[2], 5)
        s.set_bookmark(ids[3], 9)
        self.assertEqual(s.recently_read(2), [ids[3], ids[2]])
        self.assertEqual(s.top_progress(3), [ids[3], ids[0], ids[2]])
        self.assertEqual(s.top_progress(0), [])
        s.delete_book(ids[3])
        self.assertEqual(s.recently_read(1), [ids[2]])

    def test_large_values(self):
        s = Bookshelf()
        big = 10**12
        b = s.add_book("Huge", "A", big)
        s.set_bookmark(b, big)
        s.insert_pages(b, 1, big)
        self.assertEqual(s.get_bookmark(b), 2 * big)
        s.delete_pages(b, 2, big)
        self.assertEqual(s.get_bookmark(b), big)  # after the range, shifts down by big
        self.assertEqual(s.get_book(b).pages, big)
        s.delete_pages(b, big // 2, big // 2)  # range covers the last page
        self.assertEqual(s.get_bookmark(b), big // 2)


class _BruteBook:
    """Reference model: a book is a list of unique page tokens.

    A bookmark stores the token it points at. Its page is the token's index
    plus 1, found by linear search. This tracks content directly, so it is
    independent of the shift arithmetic in the real code.
    """

    def __init__(self, pages: int, tokens) -> None:
        self.tokens = [next(tokens) for _ in range(pages)]
        self.reading: Optional[int] = None  # token
        self.named: Dict[str, int] = {}  # label -> token

    def page_of(self, tok: int) -> int:
        return self.tokens.index(tok) + 1

    def bookmarks(self):
        return sorted((self.page_of(t), lab) for lab, t in self.named.items())

    def _fix_lost(self, alive, landing_tok: int) -> None:
        if self.reading is not None and self.reading not in alive:
            self.reading = landing_tok
        for lab, t in self.named.items():
            if t not in alive:
                self.named[lab] = landing_tok


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(26)
        for _trial in range(60):
            tokens = itertools.count()
            shelf = Bookshelf()
            brute: Dict[int, _BruteBook] = {}
            recent: List[int] = []
            for _step in range(120):
                op = rng.random()
                ids = sorted(brute)
                if op < 0.12 or not ids:
                    n = rng.randint(1, 30)
                    bid = shelf.add_book("T", rng.choice("ABC"), n)
                    brute[bid] = _BruteBook(n, tokens)
                    recent = [x for x in recent if x != bid] + [bid]
                    continue
                bid = rng.choice(ids)
                bb = brute[bid]
                n = len(bb.tokens)
                if op < 0.17:
                    shelf.delete_book(bid)
                    del brute[bid]
                    recent.remove(bid)
                elif op < 0.32:
                    p = rng.randint(1, n)
                    shelf.set_bookmark(bid, p)
                    bb.reading = bb.tokens[p - 1]
                    recent = [x for x in recent if x != bid] + [bid]
                elif op < 0.50:
                    lab = rng.choice("abcde")
                    p = rng.randint(1, n)
                    shelf.add_named_bookmark(bid, lab, p)
                    bb.named[lab] = bb.tokens[p - 1]
                    recent = [x for x in recent if x != bid] + [bid]
                elif op < 0.55 and bb.named:
                    lab = rng.choice(sorted(bb.named))
                    shelf.remove_named_bookmark(bid, lab)
                    del bb.named[lab]
                elif op < 0.65:
                    new_n = rng.randint(1, 40)
                    shelf.update_book(bid, pages=new_n)
                    if new_n >= n:
                        bb.tokens += [next(tokens) for _ in range(new_n - n)]
                    else:
                        bb.tokens = bb.tokens[:new_n]
                        bb._fix_lost(set(bb.tokens), bb.tokens[-1])
                elif op < 0.80:
                    at = rng.randint(1, n + 1)
                    cnt = rng.randint(1, 6)
                    shelf.insert_pages(bid, at, cnt)
                    bb.tokens[at - 1:at - 1] = [next(tokens) for _ in range(cnt)]
                elif n >= 2:
                    start = rng.randint(1, n)
                    cnt = rng.randint(1, n - start + 1)
                    if cnt >= n:
                        with self.assertRaises(ValueError):
                            shelf.delete_pages(bid, start, cnt)
                        continue
                    shelf.delete_pages(bid, start, cnt)
                    del bb.tokens[start - 1:start - 1 + cnt]
                    landing = min(start, len(bb.tokens))
                    bb._fix_lost(set(bb.tokens), bb.tokens[landing - 1])

                # Compare full state after every step.
                self.assertEqual(sorted(brute), [b.id for b in shelf.list_books()])
                for i, ref in brute.items():
                    self.assertEqual(shelf.get_book(i).pages, len(ref.tokens))
                    exp_read = None if ref.reading is None else ref.page_of(ref.reading)
                    self.assertEqual(shelf.get_bookmark(i), exp_read)
                    exp = ref.bookmarks()
                    self.assertEqual(shelf.list_bookmarks(i), [(lab, p) for p, lab in exp])
                    q = rng.randint(1, len(ref.tokens) + 1)
                    nxt = next(((lab, p) for p, lab in exp if p >= q), None)
                    self.assertEqual(shelf.next_bookmark(i, q), nxt)
                k = rng.randint(0, 5)
                self.assertEqual(shelf.recently_read(k), recent[::-1][:k])

                def prog(i: int) -> float:
                    r = brute[i]
                    return 0.0 if r.reading is None else r.page_of(r.reading) / len(r.tokens)

                exp_top = sorted(brute, key=lambda i: (-prog(i), i))[:k]
                self.assertEqual(shelf.top_progress(k), exp_top)


class TestAdversarialReview(unittest.TestCase):
    """Added in the adversarial review pass."""

    def test_page_edit_arguments_reject_bool_and_non_int(self):
        shelf = Bookshelf()
        b = shelf.add_book("T", "A", 10)
        with self.assertRaises(ValueError):
            shelf.insert_pages(b, True, 2)
        with self.assertRaises(ValueError):
            shelf.insert_pages(b, 3, True)
        with self.assertRaises(ValueError):
            shelf.delete_pages(b, True, 2)
        with self.assertRaises(ValueError):
            shelf.delete_pages(b, "3", 2)
        self.assertEqual(shelf.get_book(b).pages, 10)

    def test_collapse_then_next_bookmark_and_append_insert(self):
        shelf = Bookshelf()
        b = shelf.add_book("T", "A", 20)
        for label, page in [("z", 5), ("m", 7), ("a", 9), ("q", 12)]:
            shelf.add_named_bookmark(b, label, page)
        shelf.set_bookmark(b, 8)
        shelf.delete_pages(b, 5, 6)  # pages 5..10 go, 14 pages remain
        self.assertEqual(shelf.list_bookmarks(b), [("a", 5), ("m", 5), ("z", 5), ("q", 6)])
        self.assertEqual(shelf.get_bookmark(b), 5)
        self.assertEqual(shelf.next_bookmark(b, 6), ("q", 6))
        self.assertIsNone(shelf.next_bookmark(b, 7))
        shelf.insert_pages(b, 15, 3)  # append after the last page
        self.assertEqual(shelf.get_book(b).pages, 17)
        self.assertEqual(shelf.list_bookmarks(b)[-1], ("q", 6))
        with self.assertRaises(ValueError):
            shelf.insert_pages(b, 19, 1)


if __name__ == "__main__":
    unittest.main()
