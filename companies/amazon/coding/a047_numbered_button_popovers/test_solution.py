import random
import unittest

from solution import (
    ABOVE,
    BELOW,
    FAILED,
    IDLE,
    LOADED,
    LOADING,
    PanelView,
    Placement,
    PopoverController,
    Rect,
    place_panel,
    run_events,
)


def oracle(events, allow_multiple, reuse_loaded):
    """Rebuild every snapshot from a log of requests that is never pruned."""
    log = []  # one dict per request: panel, live, answer
    order = []  # open panels, in opening order
    shown = {}  # open panel -> index in log, or ("saved", data)
    snapshots = []

    def ask(panel):
        log.append({"panel": panel, "live": True, "answer": None})
        shown[panel] = len(log) - 1

    def leave(panel):
        order.remove(panel)
        for entry in log:
            if entry["panel"] == panel:
                entry["live"] = False

    for event in events:
        name = event[0]
        if name == "click":
            panel = event[1]
            if panel in order:
                leave(panel)
            else:
                if not allow_multiple:
                    for other in list(order):
                        leave(other)
                order.append(panel)
                good = [
                    entry["answer"][1]
                    for entry in log
                    if entry["panel"] == panel
                    and entry["answer"]
                    and entry["answer"][0] == "loaded"
                ]
                if reuse_loaded and good:
                    shown[panel] = ("saved", good[-1])
                else:
                    ask(panel)
        elif name == "close":
            if event[1] in order:
                leave(event[1])
        elif name == "escape":
            if order:
                leave(order[-1])
        elif name == "retry":
            panel = event[1]
            if panel in order and isinstance(shown[panel], int):
                answer = log[shown[panel]]["answer"]
                if answer and answer[0] == "failed":
                    ask(panel)
        else:
            entry = log[event[1] - 1]
            if entry["live"] and entry["answer"] is None:
                status = "loaded" if name == "resolve" else "failed"
                entry["answer"] = (status, event[2])
        snapshot = []
        for panel in order:
            source = shown[panel]
            if isinstance(source, tuple):
                snapshot.append([panel, "loaded", source[1]])
            else:
                answer = log[source]["answer"] or ("loading", None)
                snapshot.append([panel, answer[0], answer[1]])
        snapshots.append(snapshot)
    return snapshots, len(log)


def brute_place(button, panel, viewport, gap):
    """Search every on-screen position for the one closest to the ideal."""
    lefts = range(0, max(0, viewport[0] - panel[0]) + 1)
    tops = range(0, max(0, viewport[1] - panel[1]) + 1)
    ideal_left = button.left + (button.width - panel[0]) // 2
    below = button.top + button.height + gap
    above = button.top - gap - panel[1]
    if below + panel[1] <= viewport[1]:
        side, ideal_top = BELOW, below
    elif above >= 0:
        side, ideal_top = ABOVE, above
    elif viewport[1] - below >= button.top - gap:
        side, ideal_top = BELOW, below
    else:
        side, ideal_top = ABOVE, above
    return Placement(
        min(lefts, key=lambda x: abs(x - ideal_left)),
        min(tops, key=lambda y: abs(y - ideal_top)),
        side,
    )


class ExampleTests(unittest.TestCase):
    def test_example_1_open_load_close(self):
        self.assertEqual(
            run_events([["click", 1], ["resolve", 1, "A"], ["close", 1]]),
            [[[1, "loading", None]], [[1, "loaded", "A"]], []],
        )

    def test_example_2_late_answer_after_switch(self):
        self.assertEqual(
            run_events(
                [["click", 1], ["click", 2], ["resolve", 2, "B"], ["resolve", 1, "A"]]
            ),
            [
                [[1, "loading", None]],
                [[2, "loading", None]],
                [[2, "loaded", "B"]],
                [[2, "loaded", "B"]],
            ],
        )

    def test_example_3_failure_and_retry(self):
        self.assertEqual(
            run_events(
                [["click", 3], ["reject", 1, "timeout"], ["retry", 3], ["resolve", 2, "C"]]
            ),
            [
                [[3, "loading", None]],
                [[3, "failed", "timeout"]],
                [[3, "loading", None]],
                [[3, "loaded", "C"]],
            ],
        )

    def test_example_4_placement(self):
        view = (400, 300)
        self.assertEqual(
            place_panel(Rect(180, 40, 40, 40), (200, 120), view), Placement(100, 88, BELOW)
        )
        self.assertEqual(
            place_panel(Rect(180, 250, 40, 40), (200, 120), view), Placement(100, 122, ABOVE)
        )


class ControllerTests(unittest.TestCase):
    def test_starts_idle(self):
        page = PopoverController()
        self.assertEqual(page.open_panels(), [])
        self.assertEqual(page.pending_requests(), [])
        for panel in (1, 2, 3):
            self.assertEqual(page.view(panel), PanelView(IDLE))

    def test_views_and_return_values(self):
        page = PopoverController()
        self.assertEqual(page.click(2), 1)
        self.assertEqual(page.view(2), PanelView(LOADING))
        self.assertIs(page.resolve(1, {"title": "Two"}), True)
        self.assertEqual(page.view(2), PanelView(LOADED, {"title": "Two"}))
        self.assertEqual(page.click(3), 2)
        self.assertIs(page.reject(2, "down"), True)
        self.assertEqual(page.view(3), PanelView(FAILED, None, "down"))
        self.assertEqual(page.view(2), PanelView(IDLE))

    def test_same_button_closes(self):
        page = PopoverController()
        page.click(1)
        self.assertIsNone(page.click(1))
        self.assertEqual(page.open_panels(), [])
        self.assertIs(page.resolve(1, "late"), False)
        self.assertEqual(page.view(1), PanelView(IDLE))

    def test_same_panel_reopened_ignores_first_answer(self):
        page = PopoverController()
        self.assertEqual([page.click(1), page.click(1), page.click(1)], [1, None, 2])
        self.assertIs(page.resolve(1, "old"), False)
        self.assertEqual(page.view(1), PanelView(LOADING))
        self.assertIs(page.resolve(2, "new"), True)
        self.assertEqual(page.view(1).data, "new")

    def test_late_failure_is_ignored(self):
        page = PopoverController()
        page.click(1)
        page.click(2)
        self.assertIs(page.reject(1, "late"), False)
        self.assertEqual(page.view(2), PanelView(LOADING))

    def test_second_answer_to_one_request_is_ignored(self):
        page = PopoverController()
        page.click(1)
        page.resolve(1, "first")
        self.assertIs(page.resolve(1, "second"), False)
        self.assertIs(page.reject(1, "error"), False)
        self.assertEqual(page.view(1), PanelView(LOADED, "first"))

    def test_none_is_valid_data(self):
        page = PopoverController(reuse_loaded=True)
        page.click(1)
        page.resolve(1, None)
        self.assertEqual(page.view(1).status, LOADED)
        page.close(1)
        self.assertIsNone(page.click(1))
        self.assertEqual(page.view(1).status, LOADED)

    def test_close_twice(self):
        page = PopoverController()
        page.click(1)
        self.assertIs(page.close(1), True)
        self.assertIs(page.close(1), False)
        self.assertIs(page.close(2), False)

    def test_retry_only_after_failure(self):
        page = PopoverController()
        self.assertIsNone(page.retry(1))
        page.click(1)
        self.assertIsNone(page.retry(1))
        page.reject(1, "x")
        self.assertEqual(page.retry(1), 2)
        self.assertIs(page.reject(1, "again"), False)
        page.resolve(2, "ok")
        self.assertIsNone(page.retry(1))
        self.assertEqual(page.view(1), PanelView(LOADED, "ok"))

    def test_retry_after_close_does_nothing(self):
        page = PopoverController()
        page.click(1)
        page.reject(1, "x")
        page.close(1)
        self.assertIsNone(page.retry(1))
        self.assertEqual(page.open_panels(), [])

    def test_pending_requests(self):
        page = PopoverController(allow_multiple=True)
        page.click(3)
        page.click(1)
        page.click(2)
        self.assertEqual(page.pending_requests(), [1, 2, 3])
        page.close(1)
        page.resolve(1, "x")
        self.assertEqual(page.pending_requests(), [3])

    def test_switching_leaves_one_pending_request(self):
        page = PopoverController()
        for step in range(3000):
            page.click(step % 3 + 1)
            self.assertEqual(page.pending_requests(), [step + 1])

    def test_escape_single(self):
        page = PopoverController()
        self.assertIsNone(page.escape())
        page.click(2)
        self.assertEqual(page.escape(), 2)
        self.assertIsNone(page.escape())

    def test_bad_ids(self):
        page = PopoverController()
        page.click(1)
        for bad in (0, -1, 4, "1", None, True, 1.0):
            for action in (page.click, page.close, page.retry, page.view):
                with self.subTest(bad=bad, action=action.__name__):
                    with self.assertRaises(ValueError):
                        action(bad)
        for bad in (0, -1, 2, "1", None, True, 1.0):
            with self.subTest(request=bad):
                with self.assertRaises(ValueError):
                    page.resolve(bad, "x")
                with self.assertRaises(ValueError):
                    page.reject(bad, "x")
        self.assertEqual(page.view(1), PanelView(LOADING))

    def test_bad_panel_lists(self):
        for bad in ([], [1, 1], [0, 1], [-1], ["1"], [True]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    PopoverController(bad)

    def test_bad_events(self):
        for bad in (
            [], ["open", 1], ["click"], ["escape", 1], ["resolve", 1],
            None, 5, "click", {"click": 1}, [["click"], 1], [None, 1],
        ):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    run_events([["click", 1], bad])


class VariantTests(unittest.TestCase):
    def test_many_escapes_drop_every_request(self):
        size = 20_000
        page = PopoverController(range(1, size + 1), allow_multiple=True)
        for panel in range(1, size + 1):
            page.click(panel)
        page.close(size - 1)
        closed = [page.escape() for _ in range(size - 1)]
        self.assertEqual(closed, [size] + list(range(size - 2, 0, -1)))
        self.assertEqual(page.pending_requests(), [])
        self.assertIs(page.resolve(size, "late"), False)
        self.assertEqual(page.open_panels(), [])

    def test_escape_makes_the_late_answer_stale_and_unsaved(self):
        page = PopoverController(reuse_loaded=True)
        page.click(1)
        page.escape()
        self.assertIs(page.resolve(1, "late"), False)
        self.assertEqual(page.click(1), 2)
        self.assertEqual(page.view(1), PanelView(LOADING))

    def test_multiple_panels_do_not_mix_answers(self):
        self.assertEqual(
            run_events(
                [["click", 2], ["click", 1], ["resolve", 2, "A"], ["resolve", 1, "B"]],
                allow_multiple=True,
            )[-1],
            [[2, "loaded", "B"], [1, "loaded", "A"]],
        )

    def test_multiple_escape_closes_newest(self):
        page = PopoverController(allow_multiple=True)
        for panel in (3, 1, 2):
            page.click(panel)
        page.close(1)
        page.click(1)
        self.assertEqual([page.escape() for _ in range(4)], [1, 2, 3, None])

    def test_retry_keeps_opening_order(self):
        page = PopoverController(allow_multiple=True)
        page.click(1)
        page.click(2)
        page.reject(1, "x")
        page.retry(1)
        self.assertEqual(page.open_panels(), [1, 2])

    def test_reuse_loaded(self):
        page = PopoverController(reuse_loaded=True)
        page.click(1)
        page.resolve(1, "A")
        self.assertEqual(page.click(2), 2)
        self.assertIsNone(page.click(1))
        self.assertEqual(page.view(1), PanelView(LOADED, "A"))
        # Panel 2 was left before it loaded, so it has nothing to reuse.
        self.assertIs(page.resolve(2, "B"), False)
        self.assertEqual(page.click(2), 3)

    def test_failure_is_not_reused(self):
        page = PopoverController(reuse_loaded=True)
        page.click(1)
        page.reject(1, "x")
        page.close(1)
        self.assertEqual(page.click(1), 2)

    def test_base_fetches_on_every_opening(self):
        page = PopoverController()
        page.click(1)
        page.resolve(1, "A")
        page.close(1)
        self.assertEqual(page.click(1), 2)
        self.assertEqual(page.view(1), PanelView(LOADING))

    def test_other_panel_ids(self):
        page = PopoverController([10, 20])
        self.assertEqual(page.click(20), 1)
        with self.assertRaises(ValueError):
            page.click(1)


class PlacementTests(unittest.TestCase):
    def test_touching_the_edge_fits_below(self):
        # The button ends at 52, the gap ends at 60, and 60 + 40 == 100.
        self.assertEqual(
            place_panel(Rect(40, 32, 20, 20), (20, 40), (100, 100)), Placement(40, 60, BELOW)
        )

    def test_one_pixel_over_flips(self):
        self.assertEqual(
            place_panel(Rect(40, 53, 20, 20), (20, 40), (100, 100)), Placement(40, 5, ABOVE)
        )

    def test_touching_the_top_fits_above(self):
        self.assertEqual(
            place_panel(Rect(40, 48, 20, 20), (20, 40), (100, 100)), Placement(40, 0, ABOVE)
        )

    def test_neither_side_fits(self):
        # Equal room of 32 on both sides goes below.
        self.assertEqual(
            place_panel(Rect(40, 40, 20, 20), (20, 50), (100, 100)), Placement(40, 50, BELOW)
        )
        self.assertEqual(
            place_panel(Rect(40, 41, 20, 20), (20, 50), (100, 100)), Placement(40, 0, ABOVE)
        )

    def test_horizontal_limits(self):
        self.assertEqual(place_panel(Rect(0, 0, 20, 20), (60, 20), (100, 100)).left, 0)
        self.assertEqual(place_panel(Rect(80, 0, 20, 20), (60, 20), (100, 100)).left, 40)

    def test_half_pixel_rounds_left(self):
        self.assertEqual(place_panel(Rect(50, 0, 20, 20), (15, 20), (100, 100)).left, 52)
        self.assertEqual(place_panel(Rect(50, 0, 20, 20), (25, 20), (100, 100)).left, 47)

    def test_panel_larger_than_viewport(self):
        self.assertEqual(
            place_panel(Rect(40, 10, 20, 20), (150, 150), (100, 100)), Placement(0, 0, BELOW)
        )

    def test_zero_gap_and_bad_sizes(self):
        self.assertEqual(place_panel(Rect(0, 0, 10, 10), (10, 10), (50, 50), gap=0).top, 10)
        good = (Rect(0, 0, 10, 10), (10, 10), (50, 50))
        with self.assertRaises(ValueError):
            place_panel(*good, gap=-1)
        for bad in (0, -5):
            with self.assertRaises(ValueError):
                place_panel(Rect(0, 0, bad, 10), good[1], good[2])
            with self.assertRaises(ValueError):
                place_panel(Rect(0, 0, 10, bad), good[1], good[2])
            for pair in ((bad, 10), (10, bad)):
                with self.assertRaises(ValueError):
                    place_panel(good[0], pair, good[2])
                with self.assertRaises(ValueError):
                    place_panel(good[0], good[1], pair)


class RandomizedTests(unittest.TestCase):
    def test_events_against_full_log(self):
        rng = random.Random(47)
        for trial in range(800):
            multiple = rng.random() < 0.5
            reuse = rng.random() < 0.5
            events = []
            started = 0
            for step in range(rng.randint(1, 30)):
                names = ["click"] * 4 + ["close", "escape", "retry", "retry"]
                if started:
                    names += ["resolve"] * 3 + ["reject"] * 3
                name = rng.choice(names)
                if name == "escape":
                    events.append([name])
                elif name in ("resolve", "reject"):
                    oldest = max(1, started - 4)
                    events.append([name, rng.randint(oldest, started), f"v{step}"])
                else:
                    events.append([name, rng.randint(1, 3)])
                expected, started = oracle(events, multiple, reuse)
            with self.subTest(trial=trial):
                self.assertEqual(
                    run_events(events, allow_multiple=multiple, reuse_loaded=reuse),
                    expected,
                )

    def test_placement_against_search(self):
        rng = random.Random(48)
        for _ in range(3000):
            button = Rect(
                rng.randint(-5, 40), rng.randint(-5, 40), rng.randint(1, 12), rng.randint(1, 12)
            )
            panel = (rng.randint(1, 45), rng.randint(1, 45))
            viewport = (rng.randint(5, 40), rng.randint(5, 40))
            gap = rng.randint(0, 4)
            self.assertEqual(
                place_panel(button, panel, viewport, gap),
                brute_place(button, panel, viewport, gap),
                (button, panel, viewport, gap),
            )


if __name__ == "__main__":
    unittest.main()
