import random
import unittest
from decimal import Decimal

from solution import (
    ObservableValue,
    PickupItem,
    PickupRow,
    PickupScreen,
    PickupState,
    PickupViewModel,
    convert_money,
    format_money,
    localized_text,
    render_rows,
    rows_to_redraw,
)

NB = "\u00a0"
NNB = "\u202f"


def item(item_id="a", title="Door", eta=4, fare=1250, currency="USD"):
    return PickupItem(item_id, title, eta, fare, currency)


def row(item_id, title="t", selected=False):
    return PickupRow(item_id, title, "4 min", "$1.00", selected)


def two_items():
    return [item("a", "Main St door", 4, 1250), item("b", "North garage", 0, 990)]


class ObservableValueTest(unittest.TestCase):
    def test_active_observer_gets_current_value_at_once(self):
        seen = []
        ObservableValue(7).observe(seen.append)
        self.assertEqual(seen, [7])

    def test_none_is_a_real_value(self):
        seen = []
        ObservableValue(None).observe(seen.append)
        self.assertEqual(seen, [None])

    def test_set_reports_change_and_skips_equal_values(self):
        live, seen = ObservableValue([1]), []
        live.observe(seen.append)
        self.assertIs(live.set([1]), False)
        self.assertIs(live.set([2]), True)
        self.assertEqual(live.value, [2])
        self.assertEqual(seen, [[1], [2]])

    def test_paused_observer_gets_only_the_newest_value(self):
        live, seen = ObservableValue(0), []
        sub = live.observe(seen.append, active=False)
        live.set(1)
        live.set(2)
        self.assertEqual(seen, [])
        sub.set_active(True)
        sub.set_active(True)
        self.assertEqual(seen, [2])

    def test_value_that_changed_back_is_not_repeated(self):
        live, seen = ObservableValue(0), []
        sub = live.observe(seen.append)
        sub.set_active(False)
        live.set(1)
        live.set(0)
        sub.set_active(True)
        self.assertEqual(seen, [0])

    def test_cancel_is_final(self):
        live, seen = ObservableValue(0), []
        sub = live.observe(seen.append)
        sub.cancel()
        sub.cancel()
        sub.set_active(True)
        live.set(1)
        self.assertEqual(seen, [0])

    def test_cancel_during_delivery_stops_a_later_observer(self):
        live, seen, subs = ObservableValue(0), [], []

        def first(value):
            if value == 1:
                subs[0].cancel()

        live.observe(first)
        subs.append(live.observe(seen.append))
        live.set(1)
        self.assertEqual(seen, [0])

    def test_call_order(self):
        live, log = ObservableValue(0), []
        live.observe(lambda v: log.append(("x", v)))
        live.observe(lambda v: log.append(("y", v)))
        live.set(1)
        self.assertEqual(log, [("x", 0), ("y", 0), ("x", 1), ("y", 1)])

    def test_nested_set_never_delivers_old_after_new(self):
        live, first, last = ObservableValue(0), [], []
        live.observe(first.append)
        live.observe(lambda v: live.set(2) if v == 1 else None)
        live.observe(last.append)
        live.set(1)
        self.assertEqual(first, [0, 1, 2])
        self.assertEqual(last, [0, 2])

    def test_long_chain_of_nested_sets(self):
        live = ObservableValue(0)
        live.observe(lambda v: live.set(v + 1) if v < 5000 else None)
        self.assertEqual(live.value, 5000)

    def test_observe_inside_a_callback(self):
        live, seen, added = ObservableValue(0), [], []

        def add_once(value):
            # Register only once, so that a wrong solution fails instead of looping.
            if value == 1 and not added:
                added.append(live.observe(seen.append))

        live.observe(add_once)
        live.set(1)
        self.assertEqual(seen, [1])

    def test_failing_callback_does_not_block_later_updates(self):
        live, seen = ObservableValue(0), []

        def fail_on_one(value):
            if value == 1:
                raise RuntimeError("boom")

        live.observe(fail_on_one)
        live.observe(seen.append)
        with self.assertRaises(RuntimeError):
            live.set(1)
        self.assertEqual(live.value, 1)
        live.set(2)
        self.assertEqual(seen, [0, 2])

    def test_observer_that_fails_at_once_is_not_registered(self):
        live, calls = ObservableValue(0), []

        def fail(value):
            calls.append(value)
            raise RuntimeError("boom")

        with self.assertRaises(RuntimeError):
            live.observe(fail)
        self.assertIs(live.set(1), True)
        self.assertEqual(calls, [0])

    def test_observer_can_cancel_itself_and_pause_another(self):
        live, first, second, subs = ObservableValue(0), [], [], []

        def once(value):
            first.append(value)
            if value == 1:
                subs[0].cancel()
                subs[1].set_active(False)

        subs.append(live.observe(once))
        subs.append(live.observe(second.append))
        live.set(1)
        live.set(2)
        self.assertEqual((first, second), ([0, 1], [0]))
        subs[1].set_active(True)
        self.assertEqual(second, [0, 2])

    def test_random_against_simple_model(self):
        rng = random.Random(32)
        for _ in range(200):
            live = ObservableValue(0)
            current = 0
            subs, seen, expected, active = [], [], [], []
            for _ in range(40):
                action = rng.randrange(3)
                if action == 0:
                    log = []
                    flag = rng.random() < 0.7
                    subs.append(live.observe(log.append, flag))
                    seen.append(log)
                    expected.append([])
                    active.append(flag)
                elif action == 1:
                    new = rng.randrange(3)
                    self.assertIs(live.set(new), new != current)
                    current = new
                elif subs:
                    k = rng.randrange(len(subs))
                    active[k] = not active[k]
                    subs[k].set_active(active[k])
                for k, log in enumerate(expected):
                    if active[k] and log[-1:] != [current]:
                        log.append(current)
                self.assertEqual(seen, expected)


class RejectedChangeTest(unittest.TestCase):
    def test_a_rejected_change_leaves_state_and_screen_alone(self):
        model = PickupViewModel("en-US", two_items())
        screen = PickupScreen(model)
        model.select("b")
        before, counts = model.state, dict(screen.draw_counts)
        for change in (
            lambda: model.replace_items([item("z"), item("z")]),
            lambda: model.update_item(item("z")),
            lambda: model.select("z"),
            lambda: model.change_locale("xx-XX"),
        ):
            with self.assertRaises(ValueError):
                change()
        self.assertEqual(model.state, before)
        self.assertEqual(screen.draw_counts, counts)

    def test_negative_amount_with_indian_groups_and_non_ascii_ids(self):
        self.assertEqual(format_money(-10000000, "INR", "en-IN"), "-\u20b91,00,000.00")
        model = PickupViewModel("ja-JP", [item("\u99c5", "\u5317\u53e3", 0, -1, "JPY")])
        screen = PickupScreen(model)
        self.assertEqual(screen.rows[0].fare_text, "-\u00a51")
        self.assertEqual(screen.draw_counts, {"\u99c5": 1})


class MoneyTest(unittest.TestCase):
    def test_question_examples(self):
        cases = [
            (123450, "USD", "en-US", "$1,234.50"),
            (123450, "EUR", "de-DE", f"1.234,50{NB}€"),
            (123450, "EUR", "fr-FR", f"1{NNB}234,50{NB}€"),
            (1235, "JPY", "ja-JP", "¥1,235"),
            (12345678, "INR", "en-IN", "₹1,23,456.78"),
            (1500, "KWD", "en-US", f"KWD{NB}1.500"),
            (-5, "USD", "en-US", "-$0.05"),
        ]
        for amount, currency, locale, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(format_money(amount, currency, locale), expected)

    def test_group_edges(self):
        cases = [
            (0, "USD", "en-US", "$0.00"),
            (99999, "USD", "en-US", "$999.99"),
            (100000, "USD", "en-US", "$1,000.00"),
            (99999999, "GBP", "en-GB", "£999,999.99"),
            (100000000, "GBP", "en-GB", "£1,000,000.00"),
            (9999999, "INR", "hi-IN", "₹99,999.99"),
            (10000000, "INR", "hi-IN", "₹1,00,000.00"),
            (1000000000, "INR", "hi-IN", "₹1,00,00,000.00"),
            (0, "JPY", "en-US", "¥0"),
            (-1500, "KWD", "de-DE", f"-1,500{NB}KWD"),
        ]
        for amount, currency, locale, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(format_money(amount, currency, locale), expected)

    def test_longest_allowed_amount(self):
        text = format_money(-(10**4000 - 1), "JPY", "en-US")
        self.assertEqual(text, "-¥9" + ",999" * 1333)

    def test_large_amount_keeps_every_digit(self):
        self.assertEqual(format_money(9007199254740993, "USD", "en-US"), "$90,071,992,547,409.93")

    def test_random_against_python_grouping(self):
        rng = random.Random(7)
        for _ in range(2000):
            amount = rng.randrange(-(10 ** rng.randrange(1, 15)), 10 ** rng.randrange(1, 15))
            sign = "-" if amount < 0 else ""
            cents = str(abs(amount)).rjust(3, "0")
            plain = f"{int(cents[:-2]):,}.{cents[-2:]}"
            self.assertEqual(format_money(amount, "USD", "en-US"), f"{sign}${plain}")
            german = plain.replace(",", "x").replace(".", ",").replace("x", ".")
            self.assertEqual(format_money(amount, "EUR", "de-DE"), f"{sign}{german}{NB}€")

    def test_bad_input(self):
        for args in [
            (1.5, "USD", "en-US"),
            (True, "USD", "en-US"),
            ("1", "USD", "en-US"),
            (1, "XXX", "en-US"),
            (1, "usd", "en-US"),
            (1, "USD", "xx-XX"),
            (1, "USD", ""),
        ]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                format_money(*args)


class ConvertTest(unittest.TestCase):
    def test_different_digit_counts(self):
        self.assertEqual(convert_money(1000, "USD", "JPY", Decimal("150")), 1500)
        self.assertEqual(convert_money(1500, "JPY", "USD", Decimal("0.01")), 1500)
        self.assertEqual(convert_money(1000, "USD", "KWD", Decimal("0.3")), 3000)

    def test_ties_go_to_even(self):
        half = Decimal("0.5")
        for amount, expected in [(1, 0), (3, 2), (5, 2), (7, 4), (-1, 0), (-3, -2), (-5, -2)]:
            with self.subTest(amount=amount):
                self.assertEqual(convert_money(amount, "USD", "EUR", half), expected)

    def test_long_rate_is_rounded_once(self):
        rate = Decimal("0.5" + "0" * 40 + "1")
        self.assertEqual(convert_money(1, "USD", "EUR", rate), 1)

    def test_random_against_integer_arithmetic(self):
        rng = random.Random(5)
        for _ in range(2000):
            amount, thousandths = rng.randrange(0, 5000), rng.randrange(1, 3000)
            low, rest = divmod(amount * thousandths, 1000)
            up = rest > 500 or (rest == 500 and low % 2 == 1)
            rate = Decimal(thousandths) / 1000
            self.assertEqual(convert_money(amount, "USD", "EUR", rate), low + up)

    def test_bad_input(self):
        for rate in [Decimal(0), Decimal(-1), Decimal("NaN"), Decimal("Infinity"), 1.1, 1]:
            with self.subTest(rate=rate), self.assertRaises(ValueError):
                convert_money(1, "USD", "EUR", rate)
        with self.assertRaises(ValueError):
            convert_money(1, "USD", "USD", Decimal("1.1"))
        with self.assertRaises(ValueError):
            convert_money(1.0, "USD", "EUR", Decimal(1))
        with self.assertRaises(ValueError):
            convert_money(1, "USD", "XXX", Decimal(1))
        self.assertEqual(convert_money(7, "USD", "USD", Decimal("1.0")), 7)


class RowsTest(unittest.TestCase):
    def test_labels_and_fallback(self):
        self.assertEqual(localized_text("arriving", "de-DE"), "Kommt jetzt an")
        self.assertEqual(localized_text("arriving", "fr"), "Arrive maintenant")
        self.assertEqual(localized_text("arriving", "hi-IN"), "Arriving now")
        self.assertEqual(localized_text("eta", "ja-JP"), "{minutes}分")
        with self.assertRaises(ValueError):
            localized_text("missing", "en-US")
        with self.assertRaises(ValueError):
            localized_text("eta", "")

    def test_render_rows(self):
        self.assertEqual(
            render_rows(PickupState("en-US", tuple(two_items()), "b")),
            [
                PickupRow("a", "Main St door", "4 min", "$12.50", False),
                PickupRow("b", "North garage", "Arriving now", "$9.90", True),
            ],
        )
        self.assertEqual(render_rows(PickupState("en-US")), [])

    def test_one_minute_uses_the_pattern(self):
        rows = render_rows(PickupState("de-DE", (item(eta=1),)))
        self.assertEqual(rows[0].eta_text, "1 Min.")

    def test_braces_in_a_title_stay(self):
        rows = render_rows(PickupState("en-US", (item(title="{minutes}"),)))
        self.assertEqual(rows[0].title, "{minutes}")

    def test_redraw_cases(self):
        old = [row("a"), row("b"), row("c")]
        self.assertEqual(rows_to_redraw([], old), ["a", "b", "c"])
        self.assertEqual(rows_to_redraw(old, old), [])
        self.assertEqual(rows_to_redraw(old, []), [])
        self.assertEqual(rows_to_redraw(old, old[::-1]), [])
        self.assertEqual(rows_to_redraw(old, [row("z"), *old]), ["z"])
        self.assertEqual(rows_to_redraw(old, [row("c", "new"), row("a", selected=True)]), ["c", "a"])

    def test_duplicate_row_ids(self):
        with self.assertRaises(ValueError):
            rows_to_redraw([row("a"), row("a")], [])
        with self.assertRaises(ValueError):
            rows_to_redraw([], [row("a"), row("a")])

    def test_redraw_random_against_nested_loops(self):
        rng = random.Random(11)
        for _ in range(1000):
            lists = []
            for _ in range(2):
                ids = rng.sample("abcdefg", rng.randrange(8))
                lists.append([row(i, rng.choice("xy"), rng.random() < 0.3) for i in ids])
            old, new = lists
            expected = [r.item_id for r in new if not any(r == other for other in old)]
            self.assertEqual(rows_to_redraw(old, new), expected)

    def test_bad_items(self):
        for change in [
            {"item_id": ""},
            {"item_id": 3},
            {"eta": -1},
            {"eta": 1.5},
            {"eta": True},
            {"fare": 9.9},
            {"currency": "ABC"},
        ]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                item(**change)


class ScreenTest(unittest.TestCase):
    def setUp(self):
        self.model = PickupViewModel("en-US", two_items())
        self.screen = PickupScreen(self.model)

    def test_question_example(self):
        self.assertEqual(self.screen.draw_counts, {"a": 1, "b": 1})
        self.model.update_item(item("b", "North garage", 0, 1090))
        self.assertEqual(self.screen.draw_counts, {"a": 1, "b": 2})
        self.assertEqual([r.fare_text for r in self.screen.rows], ["$12.50", "$10.90"])
        self.model.select("a")
        self.assertEqual(self.screen.draw_counts, {"a": 2, "b": 2})
        self.model.select("a")
        self.assertEqual(self.screen.draw_counts, {"a": 2, "b": 2})

    def test_moving_the_selection_draws_two_rows(self):
        self.model.select("a")
        self.model.select("b")
        self.assertEqual(self.screen.draw_counts, {"a": 3, "b": 2})
        self.model.select(None)
        self.assertFalse(any(r.selected for r in self.screen.rows))

    def test_reorder_moves_without_drawing(self):
        self.model.replace_items(two_items()[::-1])
        self.assertEqual([r.item_id for r in self.screen.rows], ["b", "a"])
        self.assertEqual(self.screen.draw_counts, {"a": 1, "b": 1})

    def test_locale_changes_text_and_keeps_currency(self):
        self.model.change_locale("de-DE")
        self.assertEqual(self.screen.rows[0].fare_text, f"12,50{NB}$")
        self.assertEqual(self.screen.rows[1].eta_text, "Kommt jetzt an")
        self.assertEqual(self.model.state.items, tuple(two_items()))

    def test_selection_after_replace(self):
        self.model.select("b")
        self.model.replace_items(two_items()[1:])
        self.assertEqual(self.model.state.selected_id, "b")
        self.model.replace_items(two_items()[:1])
        self.assertIsNone(self.model.state.selected_id)

    def test_returning_row_is_drawn_again(self):
        self.model.replace_items(two_items()[:1])
        self.assertEqual(self.screen.draw_counts, {"a": 1, "b": 1})
        self.model.replace_items(two_items())
        self.assertEqual(self.screen.draw_counts, {"a": 1, "b": 2})

    def test_hidden_screen_catches_up_once(self):
        self.screen.set_visible(False)
        self.model.update_item(item("a", "Main St door", 3, 1250))
        self.model.update_item(item("a", "Main St door", 2, 1250))
        self.assertEqual(self.screen.rows[0].eta_text, "4 min")
        self.screen.set_visible(True)
        self.assertEqual(self.screen.rows[0].eta_text, "2 min")
        self.assertEqual(self.screen.draw_counts, {"a": 2, "b": 1})

    def test_closed_screen_stays_still_and_state_survives(self):
        self.model.select("b")
        self.screen.close()
        self.model.update_item(item("a", "Main St door", 1, 1250))
        self.assertEqual(self.screen.rows[0].eta_text, "4 min")
        fresh = PickupScreen(self.model)
        self.assertEqual(fresh.rows[0].eta_text, "1 min")
        self.assertTrue(fresh.rows[1].selected)

    def test_caller_list_is_copied(self):
        source = two_items()
        model = PickupViewModel("en-US", source)
        source.clear()
        self.assertEqual(len(model.state.items), 2)

    def test_errors_leave_the_state_alone(self):
        before = self.model.state
        for action in [
            lambda: self.model.select("zzz"),
            lambda: self.model.update_item(item("zzz")),
            lambda: self.model.replace_items([item("a"), item("a")]),
            lambda: self.model.change_locale("xx-XX"),
            lambda: PickupViewModel("xx-XX"),
            lambda: PickupViewModel("en-US", [item("a"), item("a")]),
        ]:
            with self.assertRaises(ValueError):
                action()
        self.assertEqual(self.model.state, before)


if __name__ == "__main__":
    unittest.main()
