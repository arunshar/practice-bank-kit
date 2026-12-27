import random
import unittest

from solution import (
    SORT_FIELDS,
    PostFeed,
    button_states,
    drop_in_gap,
    move_down,
    move_item,
    move_up,
    next_sort,
    parse_posts,
    sort_posts,
)


def post(post_id, title="t", author="a", day="2026-01-01"):
    return {"id": post_id, "title": title, "author": author, "published_at": day}


def ids(posts):
    return [p["id"] for p in posts]


THREE = [
    post(1, "Wallets", "Mia", "2026-03-02"),
    post(2, "custody", "Leo", "2026-04-10"),
    post(3, "Staking", "Mia", "2026-03-02"),
]


def brute_move(items, start, end):
    """Swap neighbours until the item arrives."""
    out = list(items)
    step = 1 if end > start else -1
    while start != end:
        out[start], out[start + step] = out[start + step], out[start]
        start += step
    return out


def brute_drop(items, start, gap):
    """Rebuild the list gap by gap, skipping the lifted row."""
    out = []
    for g in range(len(items) + 1):
        if g == gap:
            out.append(items[start])
        if g < len(items) and g != start:
            out.append(items[g])
    return out


def brute_sort(posts, field, descending):
    """Repeatedly pick the post that must come next."""
    left, out = list(posts), []
    while left:
        best = left[0]
        for p in left[1:]:
            a, b = p[field].casefold(), best[field].casefold()
            wins = a > b if descending else a < b
            if wins or (a == b and p["id"] < best["id"]):
                best = p
        left.remove(best)
        out.append(best)
    return out


class ListTests(unittest.TestCase):
    def test_example_moves(self):
        items = ["BTC", "ETH", "SOL"]
        self.assertEqual(move_up(items, 2), ["BTC", "SOL", "ETH"])
        self.assertEqual(move_down(items, 0), ["ETH", "BTC", "SOL"])
        self.assertEqual(items, ["BTC", "ETH", "SOL"])

    def test_ends_do_not_wrap_and_return_a_copy(self):
        items = ["BTC", "ETH", "SOL"]
        for result in (move_up(items, 0), move_down(items, 2), move_item(items, 1, 1)):
            self.assertEqual(result, items)
            self.assertIsNot(result, items)

    def test_button_states(self):
        self.assertEqual(button_states(["a", "b", "c"]), [(False, True), (True, True), (True, False)])
        self.assertEqual(button_states(["a"]), [(False, False)])
        self.assertEqual(button_states([]), [])

    def test_repeated_labels_move_by_position(self):
        self.assertEqual(move_up(["x", "y", "x"], 2), ["x", "x", "y"])

    def test_move_item_lands_on_target(self):
        items = ["a", "b", "c", "d"]
        self.assertEqual(move_item(items, 0, 3), ["b", "c", "d", "a"])
        self.assertEqual(move_item(items, 3, 0), ["d", "a", "b", "c"])
        self.assertEqual(move_item(items, 0, 2), ["b", "c", "a", "d"])

    def test_drop_in_gap(self):
        items = ["a", "b", "c", "d"]
        self.assertEqual(drop_in_gap(items, 0, 2), ["b", "a", "c", "d"])
        self.assertEqual(drop_in_gap(items, 0, 4), ["b", "c", "d", "a"])
        self.assertEqual(drop_in_gap(items, 3, 0), ["d", "a", "b", "c"])
        # Both gaps that touch the lifted row leave the order alone.
        self.assertEqual(drop_in_gap(items, 1, 1), items)
        self.assertEqual(drop_in_gap(items, 1, 2), items)
        self.assertEqual(items, ["a", "b", "c", "d"])

    def test_bad_positions(self):
        for bad in (-1, 3, True, 1.0, "1", None):
            with self.subTest(bad=bad):
                for call in (
                    lambda: move_up(["a", "b", "c"], bad),
                    lambda: move_down(["a", "b", "c"], bad),
                    lambda: move_item(["a", "b", "c"], bad, 0),
                    lambda: move_item(["a", "b", "c"], 0, bad),
                    lambda: drop_in_gap(["a", "b", "c"], bad, 0),
                ):
                    self.assertRaises(ValueError, call)
        for gap in (-1, 4, True):
            self.assertRaises(ValueError, drop_in_gap, ["a", "b", "c"], 0, gap)
        self.assertRaises(ValueError, move_up, [], 0)
        self.assertRaises(ValueError, move_down, [], 0)

    def test_random_moves_match_brute_force(self):
        rng = random.Random(9)
        for _ in range(1500):
            n = rng.randint(1, 8)
            items = [rng.choice("abcd") for _ in range(n)]
            start, end, gap = rng.randrange(n), rng.randrange(n), rng.randint(0, n)
            self.assertEqual(move_item(items, start, end), brute_move(items, start, end))
            self.assertEqual(drop_in_gap(items, start, gap), brute_drop(items, start, gap))
            self.assertEqual(move_up(items, start), brute_move(items, start, max(0, start - 1)))
            self.assertEqual(move_down(items, start), brute_move(items, start, min(n - 1, start + 1)))


class ParseTests(unittest.TestCase):
    def test_keeps_order_and_drops_extra_keys(self):
        raw = [dict(post(7, "", ""), likes=3), post(2)]
        self.assertEqual(parse_posts(raw), [post(7, "", ""), post(2)])
        self.assertEqual(parse_posts([]), [])
        self.assertIn("likes", raw[0])

    def test_bad_payloads(self):
        missing = post(1)
        del missing["author"]
        bad = [
            None, {}, "[]", [None], [[1]], [missing],
            [post(0)], [post(-1)], [post(True)], [post("1")], [post(None)],
            [post(1), post(1)], [post(1, title=5)], [post(1, author=None)],
        ]
        for payload in bad:
            with self.subTest(payload=payload):
                self.assertRaises(ValueError, parse_posts, payload)

    def test_dates(self):
        self.assertEqual(ids(parse_posts([post(1, day="2024-02-29")])), [1])
        bad = [
            "2026-02-29", "2026-13-01", "2026-3-02", "20260302", "2026-W10-1",
            "2026-03-02T00:00:00", "2026-03-02\n", "", None, 20260302,
            "\u0662\u0660\u0662\u0666-03-02",
        ]
        for day in bad:
            with self.subTest(day=day):
                self.assertRaises(ValueError, parse_posts, [post(1, day=day)])


class SortTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(ids(sort_posts(THREE, "title")), [2, 3, 1])
        self.assertEqual(ids(sort_posts(THREE, "published_at", True)), [2, 1, 3])
        self.assertEqual(ids(sort_posts(THREE, "author", True)), [1, 3, 2])
        self.assertEqual(ids(THREE), [1, 2, 3])

    def test_ties_use_ascending_id_in_both_directions(self):
        posts = [post(10, "Gas"), post(9, "gas"), post(2, "GAS")]
        self.assertEqual(ids(sort_posts(posts, "title")), [2, 9, 10])
        self.assertEqual(ids(sort_posts(posts, "title", True)), [2, 9, 10])
        self.assertEqual(ids(posts), [10, 9, 2])

    def test_empty_and_unknown_field(self):
        self.assertEqual(sort_posts([], "title"), [])
        for field in ("id", "Title", "", None):
            self.assertRaises(ValueError, sort_posts, THREE, field)

    def test_random_sorts_match_brute_force(self):
        rng = random.Random(2026)
        for _ in range(400):
            n = rng.randint(0, 9)
            posts = [
                post(i, rng.choice(["a", "A", "b", "B", "ab", ""]), rng.choice("xXy"),
                     f"2026-0{rng.randint(1, 3)}-0{rng.randint(1, 2)}")
                for i in rng.sample(range(1, 30), n)
            ]
            for field in SORT_FIELDS:
                for descending in (False, True):
                    self.assertEqual(sort_posts(posts, field, descending),
                                     brute_sort(posts, field, descending))

    def test_next_sort(self):
        self.assertEqual(next_sort("published_at", True, "published_at"), ("published_at", False))
        self.assertEqual(next_sort("title", False, "title"), ("title", True))
        self.assertEqual(next_sort("published_at", True, "title"), ("title", False))
        self.assertRaises(ValueError, next_sort, "title", False, "likes")
        self.assertRaises(ValueError, next_sort, "likes", False, "title")


class FeedTests(unittest.TestCase):
    def test_happy_path(self):
        feed = PostFeed()
        self.assertEqual((feed.status, feed.error, feed.visible_posts()), ("idle", None, []))
        self.assertEqual(feed.sort, ("published_at", True))
        request = feed.start_request()
        self.assertEqual((request, feed.status), (1, "loading"))
        self.assertIs(feed.receive(request, THREE), True)
        self.assertEqual(feed.status, "ready")
        self.assertEqual(ids(feed.visible_posts()), [2, 1, 3])
        feed.click_header("title")
        self.assertEqual(ids(feed.visible_posts()), [2, 3, 1])
        feed.click_header("title")
        self.assertEqual(ids(feed.visible_posts()), [1, 3, 2])

    def test_empty_answer_is_ready(self):
        feed = PostFeed()
        feed.receive(feed.start_request(), [])
        self.assertEqual((feed.status, feed.visible_posts()), ("ready", []))

    def test_older_answer_is_ignored_before_and_after_the_latest(self):
        feed = PostFeed()
        first, second = feed.start_request(), feed.start_request()
        self.assertIs(feed.receive(first, [post(8)]), False)
        self.assertIs(feed.fail(first, "late"), False)
        self.assertEqual((feed.status, feed.error, feed.visible_posts()), ("loading", None, []))
        self.assertIs(feed.receive(second, [post(9)]), True)
        self.assertIs(feed.receive(first, [post(8)]), False)
        self.assertEqual(ids(feed.visible_posts()), [9])

    def test_a_request_is_answered_once(self):
        feed = PostFeed()
        request = feed.start_request()
        feed.receive(request, [post(1)])
        self.assertIs(feed.receive(request, [post(2)]), False)
        self.assertIs(feed.fail(request, "no"), False)
        self.assertEqual((feed.status, ids(feed.visible_posts())), ("ready", [1]))

    def test_failure_keeps_old_posts_and_retry_clears_error(self):
        feed = PostFeed()
        feed.receive(feed.start_request(), [post(1)])
        self.assertIs(feed.fail(feed.start_request(), "offline"), True)
        self.assertEqual((feed.status, feed.error), ("error", "offline"))
        self.assertEqual(ids(feed.visible_posts()), [1])
        retry = feed.start_request()
        self.assertEqual((feed.status, feed.error), ("loading", None))
        self.assertEqual(ids(feed.visible_posts()), [1])
        feed.receive(retry, [post(4)])
        self.assertEqual((feed.status, ids(feed.visible_posts())), ("ready", [4]))

    def test_malformed_answer(self):
        feed = PostFeed()
        feed.receive(feed.start_request(), [post(1)])
        self.assertIs(feed.receive(feed.start_request(), {"oops": 1}), True)
        self.assertEqual(feed.status, "error")
        self.assertTrue(feed.error)
        self.assertEqual(ids(feed.visible_posts()), [1])

    def test_unknown_request_and_header(self):
        feed = PostFeed()
        for bad in (0, 1, -1):
            self.assertRaises(ValueError, feed.receive, bad, [])
        feed.start_request()
        for bad in (0, 2, True, "1"):
            self.assertRaises(ValueError, feed.receive, bad, [])
            self.assertRaises(ValueError, feed.fail, bad, "x")
        self.assertRaises(ValueError, feed.click_header, "likes")
        self.assertEqual(feed.sort, ("published_at", True))

    def test_sort_choice_survives_a_reload(self):
        feed = PostFeed()
        feed.click_header("title")
        feed.receive(feed.start_request(), THREE)
        self.assertEqual(ids(feed.visible_posts()), [2, 3, 1])


class AdversarialTests(unittest.TestCase):
    def test_returned_and_received_posts_do_not_share_state(self):
        payload = [post(1, "one"), post(2, "two")]
        feed = PostFeed()
        feed.receive(feed.start_request(), payload)
        payload[0]["title"] = "changed"
        payload.pop()
        shown = feed.visible_posts()
        shown[0]["title"] = "changed"
        shown.clear()
        self.assertEqual([p["title"] for p in feed.visible_posts()], ["one", "two"])

    def test_answers_after_a_failure_or_a_malformed_payload_are_ignored(self):
        feed = PostFeed()
        failed = feed.start_request()
        feed.fail(failed, "timeout")
        self.assertIs(feed.receive(failed, [post(1)]), False)
        broken = feed.start_request()
        self.assertIs(feed.receive(broken, None), True)
        self.assertIs(feed.receive(broken, [post(1)]), False)
        self.assertEqual((feed.status, feed.visible_posts()), ("error", []))

    def test_casefold_goes_beyond_lower(self):
        # Sharp s folds to ss, so the two titles tie and the ids decide.
        posts = [post(5, "STRASSE"), post(4, "stra\u00dfe"), post(3, "strast")]
        self.assertEqual(ids(sort_posts(posts, "title")), [4, 5, 3])
        self.assertEqual(ids(sort_posts(posts, "title", True)), [3, 4, 5])


if __name__ == "__main__":
    unittest.main()
