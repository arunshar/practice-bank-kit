"""Tests for x002. The reference answers are computed inside this file."""

import random
import threading
import time
import unittest

from solution import (
    ScrollSession,
    UniquePage,
    ViewportPage,
    dedupe,
    dedupe_by_device,
    dedupe_by_shelf_width,
    dedupe_everywhere,
    dedupe_text,
)


def slow_everywhere(shelves):
    """Part 1 from the definition: look back at every earlier input position."""
    out = []
    for r, shelf in enumerate(shelves):
        before = [t for earlier in shelves[:r] for t in earlier]
        out.append(
            [t for c, t in enumerate(shelf) if t not in before and t not in shelf[:c]]
        )
    return out


def slow_viewport(shelves, widths):
    """Part 2 with list scans over the visible slices of the earlier output."""
    out = []
    for shelf, width in zip(shelves, widths):
        visible_above = [t for kept, w in zip(out, widths) for t in kept[:w]]
        kept = []
        for t in shelf:
            if t in kept:
                continue
            if len(kept) < width and t in visible_above:
                continue
            kept.append(t)
        out.append(kept)
    return out


def random_page(rng, max_shelves=6, max_length=9, labels=9):
    return [
        [rng.randint(1, labels) for _ in range(rng.randint(0, max_length))]
        for _ in range(rng.randint(0, max_shelves))
    ]


class EverywhereTest(unittest.TestCase):
    def test_source_examples(self):
        cases = [
            (["A B C A", "B D E", "E F A"], ["A B C", "D E", "F"]),
            (["X X X", "X Y X Z"], ["X", "Y Z"]),
            (["", "A", "A A A", "B A C"], ["", "A", "", "B C"]),
            (["A B C"], ["A B C"]),
            (["A", "", "A"], ["A", "", ""]),
        ]
        for given, expected in cases:
            with self.subTest(given=given):
                self.assertEqual(
                    dedupe_everywhere([line.split() for line in given]),
                    [line.split() for line in expected],
                )
                text = "\n".join([str(len(given))] + given)
                self.assertEqual(dedupe_text(text), "\n".join(expected))

    def test_edges(self):
        self.assertEqual(dedupe_everywhere([]), [])
        self.assertEqual(dedupe_everywhere([[], []]), [[], []])
        self.assertEqual(dedupe_everywhere([["a", "A"]]), [["a", "A"]])

    def test_input_is_unchanged(self):
        page = [[1, 1, 2], [2, 3]]
        dedupe_everywhere(page)
        self.assertEqual(page, [[1, 1, 2], [2, 3]])

    def test_random_against_slow(self):
        rng = random.Random(2002)
        for _ in range(1500):
            page = random_page(rng)
            self.assertEqual(dedupe_everywhere(page), slow_everywhere(page), page)

    def test_large_page(self):
        page = [[(r * 7 + c) % 5000 for c in range(500)] for r in range(400)]
        result = dedupe_everywhere(page)
        flat = [t for shelf in result for t in shelf]
        self.assertEqual(len(flat), len(set(flat)))
        self.assertEqual(set(flat), {t for shelf in page for t in shelf})


class TextTest(unittest.TestCase):
    def test_trimmed_blank_lines_are_empty_shelves(self):
        self.assertEqual(dedupe_text("3\nA"), "A\n\n")
        self.assertEqual(dedupe_text("1"), "")

    def test_final_newline_windows_lines_and_extra_spaces(self):
        self.assertEqual(dedupe_text("2\nA B\nB C\n"), "A B\nC")
        self.assertEqual(dedupe_text("2\r\nA B\r\nB C\r\n"), "A B\nC")
        self.assertEqual(dedupe_text("1\n  A   A  B "), "A B")

    def test_visible_ascii_bounds(self):
        self.assertEqual(dedupe_text("1\n! ~ !"), "! ~")

    def test_shelf_count_bounds(self):
        self.assertEqual(dedupe_text("2000").count("\n"), 1999)
        for text in ("0", "2001", "9" * 5000):
            with self.subTest(text=text[:10]), self.assertRaises(ValueError):
                dedupe_text(text)

    def test_bad_text(self):
        bad = [
            "", "\nA", "-1\nA", "+1\nA", "x\nA", "1 2\nA",
            "\u0663\nA\nB\nC",  # an Arabic-Indic digit three
            "\u00b2\nA\nB",  # a superscript two
            "1\nA\nB",  # one shelf too many
            "1\nA\tB", "1\n\u00e9", "1\nA\x7f", "1\nA\x0bB",
        ]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                dedupe_text(text)


class ViewportTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(
            dedupe([[1, 2, 2, 3, 4], [1, 2, 5, 6, 4]], 3), [[1, 2, 3, 4], [5, 6, 4]]
        )

    def test_source_example_under_the_stated_rules(self):
        # The source prints [[5], [1, 2, 3]]. See solution.md.
        self.assertEqual(
            dedupe([[5, 5, 1, 2], [1, 1, 1, 2, 3]], 1), [[5, 1, 2], [1, 2, 3]]
        )

    def test_hidden_title_does_not_block_a_later_shelf(self):
        self.assertEqual(dedupe([[1, 2, 3], [3, 1, 4]], 2), [[1, 2, 3], [3, 4]])

    def test_visible_title_may_return_in_a_hidden_part(self):
        # The first 1 in shelf 2 is skipped. The second one comes after two
        # titles are visible, so it stays.
        self.assertEqual(dedupe([[1], [1, 5, 6, 1, 1]], 2), [[1], [5, 6, 1]])

    def test_hidden_part_does_not_repeat_the_visible_part(self):
        self.assertEqual(dedupe([[1, 2, 1, 2, 3, 3]], 2), [[1, 2, 3]])

    def test_short_shelf(self):
        self.assertEqual(dedupe([[1, 2], [2, 1], [3]], 2), [[1, 2], [], [3]])

    def test_edges(self):
        self.assertEqual(dedupe([], 1), [])
        self.assertEqual(dedupe([[], [7]], 5), [[], [7]])
        self.assertEqual(dedupe([["B", "A"], ["A", "C"]], 1), [["B", "A"], ["A", "C"]])

    def test_bad_width(self):
        for x in (0, -1, 1.0, "1", None, True):
            with self.subTest(x=x), self.assertRaises(ValueError):
                dedupe([[1]], x)

    def test_input_is_unchanged(self):
        page = [[1, 1, 2], [1, 3]]
        dedupe(page, 1)
        self.assertEqual(page, [[1, 1, 2], [1, 3]])

    def test_random_against_slow(self):
        rng = random.Random(73)
        for _ in range(3000):
            page = random_page(rng)
            x = rng.randint(1, 6)
            result = dedupe(page, x)
            self.assertEqual(result, slow_viewport(page, [x] * len(page)), (page, x))
            visible = [t for shelf in result for t in shelf[:x]]
            self.assertEqual(len(visible), len(set(visible)))

    def test_wide_screen_equals_part_one(self):
        rng = random.Random(5)
        for _ in range(300):
            page = random_page(rng)
            self.assertEqual(dedupe(page, 9), dedupe_everywhere(page))


class WidthTest(unittest.TestCase):
    PAGE = [[1, 2, 3], [2, 3, 4]]

    def test_devices(self):
        self.assertEqual(
            dedupe_by_device(self.PAGE, {"phone": 1, "tv": 3}),
            {"phone": [[1, 2, 3], [2, 3, 4]], "tv": [[1, 2, 3], [4]]},
        )
        self.assertEqual(dedupe_by_device(self.PAGE, {}), {})
        with self.assertRaises(ValueError):
            dedupe_by_device(self.PAGE, {"watch": 0})

    def test_shelf_widths(self):
        self.assertEqual(dedupe_by_shelf_width(self.PAGE, [2, 1]), [[1, 2, 3], [3, 4]])
        self.assertEqual(dedupe_by_shelf_width([], []), [])

    def test_bad_shelf_widths(self):
        for widths in ([1], [1, 1, 1], [1, 0], [True, 1]):
            with self.subTest(widths=widths), self.assertRaises(ValueError):
                dedupe_by_shelf_width(self.PAGE, widths)

    def test_random_shelf_widths(self):
        rng = random.Random(11)
        for _ in range(1500):
            page = random_page(rng)
            widths = [rng.randint(1, 5) for _ in page]
            self.assertEqual(
                dedupe_by_shelf_width(page, widths), slow_viewport(page, widths)
            )

    def test_widest_answer_is_safe_on_narrow_screens(self):
        rng = random.Random(12)
        for _ in range(500):
            result = dedupe(random_page(rng), 5)
            for narrow in range(1, 6):
                visible = [t for shelf in result for t in shelf[:narrow]]
                self.assertEqual(len(visible), len(set(visible)))


class InsertTest(unittest.TestCase):
    def test_unique_page_example(self):
        page = UniquePage([["A", "B"], ["C", "D"], ["E"]])
        page.insert(1, ["D", "A", "D", "F"])
        self.assertEqual(page.shelves(), [["A", "B"], ["D", "F"], ["C"], ["E"]])

    def test_viewport_page_change_reaches_the_bottom(self):
        page = ViewportPage([[1, 2], [2, 3], [3, 4]], 1)
        self.assertEqual(page.shelves(), [[1, 2], [2, 3], [3, 4]])
        page.insert(0, [1])
        self.assertEqual(page.shelves(), [[1], [2], [3], [4]])

    def test_top_bottom_and_empty(self):
        page = UniquePage()
        self.assertEqual(page.shelves(), [])
        page.insert(0, [2, 1])
        page.insert(1, [1, 3])
        page.insert(0, [1])
        page.insert(2, [])
        self.assertEqual(page.shelves(), [[1], [2], [], [3]])

    def test_bad_position_changes_nothing(self):
        for page in (UniquePage([[1], [2]]), ViewportPage([[1], [2]], 1)):
            for position in (-1, 3, 1.0, True, None):
                with self.subTest(position=position), self.assertRaises(ValueError):
                    page.insert(position, [9])
            self.assertEqual(page.shelves(), [[1], [2]])

    def test_bad_width(self):
        with self.assertRaises(ValueError):
            ViewportPage([], 0)

    def test_pages_do_not_share_lists_with_the_caller(self):
        for make in (UniquePage, lambda shelves: ViewportPage(shelves, 1)):
            first, second = [1], [2]
            page = make([first])
            page.insert(1, second)
            first.append(8)
            second.append(9)
            page.shelves()[0].append(7)
            page.insert(2, [3])
            page.insert(0, [])
            self.assertEqual(page.shelves(), [[], [1], [2], [3]])

    def test_random_against_full_rebuild(self):
        rng = random.Random(404)
        for _ in range(400):
            raw = random_page(rng, max_shelves=4)
            x = rng.randint(1, 4)
            unique, viewport = UniquePage(raw), ViewportPage(raw, x)
            for _ in range(5):
                shelf = [rng.randint(1, 9) for _ in range(rng.randint(0, 6))]
                position = rng.randint(0, len(raw))
                raw.insert(position, shelf)
                unique.insert(position, shelf)
                viewport.insert(position, shelf)
                self.assertEqual(unique.shelves(), slow_everywhere(raw))
                self.assertEqual(viewport.shelves(), slow_viewport(raw, [x] * len(raw)))


class ScrollTest(unittest.TestCase):
    def test_refill_and_exhaustion(self):
        session = ScrollSession()
        self.assertEqual(session.load("p1", [1, 2, 2, 3, 4], 3), [1, 2, 3])
        self.assertEqual(session.load("p2", [3, 1, 4, 5, 6], 2), [4, 5])
        self.assertEqual(session.load("p3", [5, 6, 1], 2), [6])
        self.assertEqual(session.load("p4", [], 2), [])

    def test_retry_returns_the_same_answer(self):
        session = ScrollSession()
        first = session.load("p1", [1, 2, 3], 2)
        first.append(99)
        self.assertEqual(session.load("p1", [3, 4], 2), [1, 2])
        self.assertEqual(session.load("p2", [3, 4], 2), [3, 4])
        self.assertEqual(session.load("empty", [1], 1), [])
        self.assertEqual(session.load("empty", [7], 1), [])
        self.assertEqual(session.load("p3", [7], 1), [7])

    def test_same_show_with_different_episodes(self):
        session = ScrollSession(identity=lambda item: item[0])
        self.assertEqual(
            session.load("p1", [("show", 1), ("show", 2), ("film", 0)], 5),
            [("show", 1), ("film", 0)],
        )
        self.assertEqual(session.load("p2", [("show", 3), ("new", 1)], 5), [("new", 1)])

    def test_failed_source_serves_nothing(self):
        def broken():
            yield 1
            raise RuntimeError("source is down")

        session = ScrollSession()
        with self.assertRaises(RuntimeError):
            session.load("p1", broken(), 3)
        self.assertEqual(session.load("p1", [1, 2], 3), [1, 2])

    def test_stops_reading_when_full(self):
        source = iter([1, 2, 3, 4])
        self.assertEqual(ScrollSession().load("p1", source, 2), [1, 2])
        self.assertEqual(list(source), [3, 4])

    def test_bad_size(self):
        for size in (0, -2, True, 1.5):
            with self.subTest(size=size), self.assertRaises(ValueError):
                ScrollSession().load("p1", [1], size)

    def test_threads_never_share_a_title(self):
        # Each candidate arrives slowly, so unsafe calls would overlap.
        def slow_source():
            for title in range(40):
                time.sleep(0.001)
                yield title

        session = ScrollSession()
        answers = [None] * 6
        start = threading.Barrier(6)

        def work(i):
            start.wait()
            answers[i] = session.load(i, slow_source(), 3)

        threads = [threading.Thread(target=work, args=(i,)) for i in range(6)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        flat = [title for answer in answers for title in answer]
        self.assertEqual(sorted(flat), list(range(18)))


class AdversarialTest(unittest.TestCase):
    def test_failed_insert_leaves_the_page_usable(self):
        for page in (UniquePage([[1, 2], [2, 3]]), ViewportPage([[1, 2], [2, 3]], 2)):
            before = page.shelves()
            with self.assertRaises(TypeError):
                page.insert(1, [4, ["not hashable"]])
            self.assertEqual(page.shelves(), before)
            page.insert(0, [2])
            self.assertEqual(page.shelves(), [[2], [1], [3]])

    def test_zero_and_negative_titles(self):
        page = [[0, -1, 0, -1], [-1, 0, -2]]
        self.assertEqual(dedupe_everywhere(page), [[0, -1], [-2]])
        self.assertEqual(dedupe(page, 1), [[0, -1], [-1, 0, -2]])

    def test_boundary_title_is_visible_and_the_next_is_hidden(self):
        # Shelf 1 shows 1 and 2 and hides 3. Only 2 is blocked at the top of shelf 2.
        self.assertEqual(dedupe([[1, 2, 3], [2, 3, 4, 2]], 2), [[1, 2, 3], [3, 4, 2]])


if __name__ == "__main__":
    unittest.main()
