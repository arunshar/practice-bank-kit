"""Tests for e009. They import only from the module `solution`."""

import random
import unittest

from solution import (
    Article,
    CardSlot,
    FeedLoader,
    LoadRequest,
    Page,
    card_slot,
    grid_columns,
    page_after,
    should_load_more,
    visible_rows,
)


def art(name):
    return Article(name, "Title " + name)


def arts(names):
    return tuple(art(name) for name in names)


def ids(articles):
    return [article.id for article in articles]


class PageAfterTest(unittest.TestCase):
    def test_example_pages(self):
        feed = arts("abcde")
        self.assertEqual(page_after(feed, None, 2), Page(arts("ab"), "b"))
        self.assertEqual(page_after(feed, "b", 2), Page(arts("cd"), "d"))
        self.assertEqual(page_after(feed, "d", 2), Page(arts("e"), None))

    def test_exact_last_page_has_no_cursor(self):
        self.assertEqual(page_after(arts("abcd"), "b", 2), Page(arts("cd"), None))

    def test_empty_feed_and_last_cursor(self):
        self.assertEqual(page_after((), None, 3), Page((), None))
        self.assertEqual(page_after(arts("ab"), "b", 3), Page((), None))

    def test_story_added_on_top_does_not_shift_the_next_page(self):
        first = page_after(arts("abcd"), None, 2)
        second = page_after(arts("zabcd"), first.next_cursor, 2)
        self.assertEqual(ids(second.articles), ["c", "d"])

    def test_bad_input(self):
        for limit in (0, -1, True, 1.5):
            with self.assertRaises(ValueError):
                page_after(arts("ab"), None, limit)
        with self.assertRaises(ValueError):
            page_after(arts("ab"), "x", 1)
        with self.assertRaises(ValueError):
            page_after(arts("aa"), None, 1)


class FeedLoaderTest(unittest.TestCase):
    def test_new_feed(self):
        feed = FeedLoader(2)
        self.assertEqual((feed.status, feed.articles, feed.error), ("idle", [], None))

    def test_example_overlapping_pages(self):
        feed = FeedLoader(3)
        first = feed.start_load()
        self.assertEqual((first.cursor, first.limit), (None, 3))
        self.assertEqual(feed.status, "loading")
        self.assertEqual(feed.resolve(first.token, Page(arts("abc"), "p2")), 3)
        self.assertEqual(feed.status, "idle")
        second = feed.start_load()
        self.assertEqual(second.cursor, "p2")
        self.assertEqual(feed.resolve(second.token, Page(arts("cde"), None)), 2)
        self.assertEqual(ids(feed.articles), list("abcde"))
        self.assertEqual(feed.status, "done")
        self.assertIsNone(feed.start_load())
        self.assertIsNone(feed.retry())

    def test_only_one_load_at_a_time(self):
        feed = FeedLoader(2)
        self.assertIsInstance(feed.start_load(), LoadRequest)
        self.assertIsNone(feed.start_load())
        self.assertIsNone(feed.retry())
        self.assertEqual(feed.status, "loading")

    def test_failure_waits_for_retry_and_keeps_articles(self):
        feed = FeedLoader(2)
        feed.resolve(feed.start_load().token, Page(arts("ab"), "p2"))
        failed = feed.start_load()
        self.assertTrue(feed.reject(failed.token, "offline"))
        self.assertEqual((feed.status, feed.error), ("error", "offline"))
        self.assertEqual(ids(feed.articles), ["a", "b"])
        self.assertIsNone(feed.start_load())
        again = feed.retry()
        self.assertEqual((again.cursor, feed.status, feed.error), ("p2", "loading", None))
        self.assertNotEqual(again.token, failed.token)
        # The answer to the failed request arrives late.
        self.assertEqual(feed.resolve(failed.token, Page(arts("xy"), None)), 0)
        self.assertFalse(feed.reject(failed.token, "late"))
        self.assertEqual(feed.status, "loading")
        self.assertEqual(feed.resolve(again.token, Page(arts("c"), None)), 1)
        self.assertEqual(ids(feed.articles), ["a", "b", "c"])

    def test_answer_applies_once(self):
        feed = FeedLoader(2)
        request = feed.start_load()
        feed.resolve(request.token, Page(arts("a"), "p2"))
        self.assertEqual(feed.resolve(request.token, Page(arts("b"), None)), 0)
        self.assertFalse(feed.reject(request.token, "late"))
        self.assertEqual((ids(feed.articles), feed.status), (["a"], "idle"))

    def test_reset_drops_the_old_answer(self):
        feed = FeedLoader(2)
        old = feed.start_load()
        feed.reset()
        self.assertEqual(feed.resolve(old.token, Page(arts("a"), None)), 0)
        self.assertEqual((feed.status, feed.articles), ("idle", []))
        new = feed.start_load()
        self.assertEqual(feed.resolve(old.token, Page(arts("a"), None)), 0)
        self.assertEqual(new.cursor, None)
        self.assertEqual(feed.resolve(new.token, Page(arts("b"), "p2")), 1)

    def test_reset_forgets_articles_and_cursors(self):
        feed = FeedLoader(2)
        for _ in range(2):
            feed.resolve(feed.start_load().token, Page(arts("ab"), "p2"))
            self.assertEqual(feed.resolve(feed.start_load().token, Page((), None)), 0)
            self.assertEqual(ids(feed.articles), ["a", "b"])
            feed.reset()

    def test_repeats_inside_one_page_and_first_copy_wins(self):
        feed = FeedLoader(3)
        page = Page((art("a"), Article("a", "changed"), art("b")), None)
        self.assertEqual(feed.resolve(feed.start_load().token, page), 2)
        self.assertEqual(feed.articles, [art("a"), art("b")])

    def test_empty_page_with_a_cursor_is_not_the_end(self):
        feed = FeedLoader(2)
        self.assertEqual(feed.resolve(feed.start_load().token, Page((), "p2")), 0)
        self.assertEqual(feed.status, "idle")

    def test_empty_string_is_a_real_cursor(self):
        feed = FeedLoader(2)
        feed.resolve(feed.start_load().token, Page(arts("a"), ""))
        self.assertEqual(feed.status, "idle")
        self.assertEqual(feed.start_load().cursor, "")

    def test_repeated_cursor_is_an_error(self):
        feed = FeedLoader(1)
        feed.resolve(feed.start_load().token, Page(arts("a"), "p2"))
        feed.resolve(feed.start_load().token, Page(arts("b"), "p3"))
        third = feed.start_load()
        self.assertEqual(feed.resolve(third.token, Page(arts("c"), "p2")), 0)
        self.assertEqual((feed.status, ids(feed.articles)), ("error", ["a", "b"]))
        self.assertIsNotNone(feed.error)
        again = feed.retry()
        self.assertEqual(again.cursor, "p3")
        self.assertEqual(feed.resolve(again.token, Page(arts("c"), "p3")), 0)
        self.assertEqual(feed.status, "error")
        self.assertEqual(feed.resolve(feed.retry().token, Page(arts("c"), "p4")), 1)

    def test_repeated_first_cursor_and_ids_of_a_rejected_page(self):
        feed = FeedLoader(2)
        feed.resolve(feed.start_load().token, Page(arts("a"), ""))
        # The empty cursor is active, so an answer that names it again would loop.
        self.assertEqual(feed.resolve(feed.start_load().token, Page(arts("b"), "")), 0)
        self.assertEqual(feed.status, "error")
        # Story b was not shown, so the retry must still be able to add it.
        self.assertEqual(feed.resolve(feed.retry().token, Page(arts("ab"), None)), 1)
        self.assertEqual(ids(feed.articles), ["a", "b"])

    def test_server_and_loader_together(self):
        for count in range(8):
            stories = arts("abcdefg"[:count])
            for size in range(1, 9):
                feed, calls = FeedLoader(size), 0
                while (request := feed.start_load()) is not None:
                    calls += 1
                    feed.resolve(request.token, page_after(stories, request.cursor, request.limit))
                self.assertEqual((feed.status, tuple(feed.articles)), ("done", stories))
                self.assertEqual(calls, max(1, -(-count // size)))

    def test_articles_is_a_copy(self):
        feed = FeedLoader(2)
        feed.resolve(feed.start_load().token, Page(arts("a"), None))
        feed.articles.clear()
        self.assertEqual(ids(feed.articles), ["a"])

    def test_bad_page_size(self):
        for size in (0, -3, True, 2.0):
            with self.assertRaises(ValueError):
                FeedLoader(size)

    def test_random_sessions(self):
        """Random events must match a plain list model of the whole session."""
        rng = random.Random(9)
        for _ in range(300):
            count, size = rng.randint(0, 14), rng.randint(1, 5)
            names = [str(rng.randint(0, 9)) for _ in range(count)]
            pages = [names[i : i + size] for i in range(0, count, size)] or [[]]
            feed = FeedLoader(size)
            done_pages, old_tokens, active = 0, [], None
            for _ in range(60):
                event = rng.choice(["start", "retry", "ok", "ok", "fail", "stale"])
                if event in ("start", "retry"):
                    wanted = "idle" if event == "start" else "error"
                    allowed = feed.status == wanted
                    call = feed.start_load if event == "start" else feed.retry
                    request = call()
                    self.assertEqual(request is not None, allowed)
                    if request:
                        cursor = "c%d" % done_pages if done_pages else None
                        self.assertEqual(request.cursor, cursor)
                        active = request.token
                elif event == "stale" and old_tokens:
                    token = rng.choice(old_tokens)
                    self.assertEqual(feed.resolve(token, Page(arts(["no"]), None)), 0)
                elif event == "fail" and active is not None:
                    self.assertTrue(feed.reject(active, "x"))
                    old_tokens.append(active)
                    active = None
                elif event == "ok" and active is not None:
                    last = done_pages + 1 == len(pages)
                    cursor = None if last else "c%d" % (done_pages + 1)
                    feed.resolve(active, Page(arts(pages[done_pages]), cursor))
                    old_tokens.append(active)
                    active = None
                    done_pages += 1
                shown = []
                for page in pages[:done_pages]:
                    for name in page:
                        if name not in shown:
                            shown.append(name)
                self.assertEqual(ids(feed.articles), shown)
                self.assertEqual(feed.status == "loading", active is not None)
                self.assertEqual(feed.status == "done", done_pages == len(pages))


class ScrollTest(unittest.TestCase):
    def test_example_and_tie(self):
        self.assertFalse(should_load_more(0, 800, 3000, 600))
        self.assertTrue(should_load_more(1600, 800, 3000, 600))
        self.assertFalse(should_load_more(1599, 800, 3000, 600))

    def test_short_content_and_bounce(self):
        self.assertTrue(should_load_more(0, 800, 300, 0))
        self.assertTrue(should_load_more(0, 800, 800, 0))
        self.assertFalse(should_load_more(-1, 800, 800, 0))
        self.assertTrue(should_load_more(50, 800, 800, 0))

    def test_bad_numbers(self):
        for args in ((0, -1, 5, 0), (0, 1, -5, 0), (0, 1, 5, -1)):
            with self.assertRaises(ValueError):
                should_load_more(*args)
        with self.assertRaises(ValueError):
            should_load_more(float("nan"), 1, 5, 0)


class LayoutTest(unittest.TestCase):
    def test_example_one_then_three(self):
        expected = [(0, 0, 3), (1, 0, 1), (1, 1, 1), (1, 2, 1), (2, 0, 3), (3, 0, 1)]
        self.assertEqual(
            [card_slot(i) for i in range(6)], [CardSlot(*slot) for slot in expected]
        )

    def test_example_mixed_rows(self):
        self.assertEqual(grid_columns((2, 3)), 6)
        self.assertEqual(card_slot(1, (2, 3)), CardSlot(0, 3, 3))
        self.assertEqual(card_slot(4, (2, 3)), CardSlot(1, 4, 2))
        self.assertEqual(card_slot(5, (2, 3)), CardSlot(2, 0, 3))

    def test_bad_input(self):
        for index in (-1, True, 1.0):
            with self.assertRaises(ValueError):
                card_slot(index)
        for pattern in ((), (0,), (2, -1), (True,)):
            with self.assertRaises(ValueError):
                card_slot(0, pattern)
            with self.assertRaises(ValueError):
                grid_columns(pattern)

    def test_random_against_row_by_row_filling(self):
        rng = random.Random(1)
        for _ in range(200):
            pattern = tuple(rng.randint(1, 5) for _ in range(rng.randint(1, 4)))
            columns = 1
            while any(columns % size for size in pattern):
                columns += 1
            self.assertEqual(grid_columns(pattern), columns)
            slots, row = [], 0
            while len(slots) < 40:
                span = columns // pattern[row % len(pattern)]
                slots += [CardSlot(row, c, span) for c in range(0, columns, span)]
                row += 1
            self.assertEqual([card_slot(i, pattern) for i in range(len(slots))], slots)


class VisibleRowsTest(unittest.TestCase):
    def test_example(self):
        # Rows cover 0-400, 400-600, 600-1000, 1000-1200 and so on.
        self.assertEqual(visible_rows(10, (400, 200), 450, 500), (1, 3))
        self.assertEqual(visible_rows(10, (400, 200), 450, 500, 1), (0, 4))

    def test_touching_rows_are_hidden(self):
        self.assertEqual(visible_rows(10, (400, 200), 400, 200), (1, 2))
        self.assertEqual(visible_rows(10, (400, 200), 399, 202), (0, 3))

    def test_nothing_visible(self):
        self.assertEqual(visible_rows(0, (10,), 0, 50, 2), (0, 0))
        self.assertEqual(visible_rows(3, (10,), 30, 50, 2), (0, 0))
        self.assertEqual(visible_rows(3, (10,), -50, 50, 2), (0, 0))
        self.assertEqual(visible_rows(3, (10,), 5, 0, 2), (0, 0))

    def test_bad_input(self):
        for args in ((-1, (5,), 0, 5), (1, (), 0, 5), (1, (0,), 0, 5),
                     (1, (5,), 0, -5), (1, (5,), 0, 5, -1), (1, (5,), float("inf"), 5)):
            with self.assertRaises(ValueError):
                visible_rows(*args)

    def test_random_against_checking_every_row(self):
        rng = random.Random(2)
        for _ in range(3000):
            heights = tuple(rng.randint(1, 6) for _ in range(rng.randint(1, 4)))
            count, over = rng.randint(0, 12), rng.randint(0, 3)
            top = rng.randint(-20, 100) / rng.choice([1, 2])
            view = rng.randint(0, 20)
            hits, y = [], 0
            for row in range(count):
                bottom = y + heights[row % len(heights)]
                if min(bottom, top + view) > max(y, top):
                    hits.append(row)
                y = bottom
            expected = (0, 0)
            if hits:
                expected = (max(0, hits[0] - over), min(count, hits[-1] + 1 + over))
            self.assertEqual(visible_rows(count, heights, top, view, over), expected)


if __name__ == "__main__":
    unittest.main()
