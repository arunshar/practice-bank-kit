import copy
import random
import unittest

from solution import (
    EMPTY_MESSAGE,
    FILTER_ALL,
    FILTER_ANY,
    FILTER_IGNORE,
    LOADING_MESSAGE,
    SEE_MORE,
    SHOW_LESS,
    STATUS_ERROR,
    STATUS_IDLE,
    STATUS_LOADING,
    STATUS_READY,
    Category,
    MenuPage,
    build_sections,
    field_labels,
    filter_by_field,
    filter_tags,
    format_price,
    grid_columns,
    is_open,
    parse_menu,
)


def item(item_id, category_id, name="Dish", price=100, tags=()):
    return {
        "id": item_id,
        "category_id": category_id,
        "name": name,
        "price_cents": price,
        "tags": list(tags),
    }


def sample():
    return {
        "categories": [
            {"id": "starters", "name": "Starters"},
            {"id": "mains", "name": "Mains", "hours": None},
            {"id": "breakfast", "name": "Breakfast", "hours": [420, 660]},
        ],
        "items": [
            item("s1", "starters", "Spring rolls", 650, ["vegan"]),
            item("s2", "starters", "Wings", 1100, ["spicy"]),
            item("s3", "starters", "Edamame", 500, ["vegan", "gluten-free"]),
            item("m1", "mains", "Mapo tofu", 1450, ["vegan", "spicy"]),
            item("m2", "mains", "Beef noodles", 1625),
            item("b1", "breakfast", "Congee", 800, ["gluten-free"]),
        ],
    }


def shape(sections):
    """Reduce sections to plain tuples that are easy to compare."""
    return [
        (s.category_id, [i.id for i in s.items], s.hidden_count, s.control)
        for s in sections
    ]


def with_mode(category_id, mode):
    payload = sample()
    for record in payload["categories"]:
        if record["id"] == category_id:
            record["filter_mode"] = mode
    return payload


def records():
    return [
        {"name": "Soup", "course": "starter", "tags": ["vegan", "hot"]},
        {"name": "Cake", "course": "dessert", "tags": []},
        {"name": "Tea", "tags": ["hot"]},
        {"name": "Roll", "course": "starter"},
        {"name": "Odd", "course": 7, "tags": [3, "", "new"]},
    ]


class FieldFilterTest(unittest.TestCase):
    def names(self, rows):
        return [r["name"] for r in rows]

    def test_labels(self):
        self.assertEqual(field_labels(records(), "course"), ["starter", "dessert"])
        self.assertEqual(field_labels(records(), "tags"), ["vegan", "hot", "new"])
        self.assertEqual(field_labels(records(), "nope"), [])
        self.assertEqual(field_labels([], "tags"), [])

    def test_filter_on_a_single_value_and_on_a_list(self):
        rows = records()
        self.assertEqual(self.names(filter_by_field(rows, "course", "starter")),
                         ["Soup", "Roll"])
        self.assertEqual(self.names(filter_by_field(rows, "tags", "hot")), ["Soup", "Tea"])
        # A part of a string is not a match.
        self.assertEqual(filter_by_field(rows, "course", "start"), [])
        self.assertEqual(filter_by_field(rows, "course", "7"), [])

    def test_no_value_keeps_everything_in_a_new_list(self):
        rows = records()
        kept = filter_by_field(rows, "course")
        self.assertEqual(kept, rows)
        self.assertIsNot(kept, rows)
        self.assertIs(kept[0], rows[0])

    def test_invalid(self):
        for bad in (None, {}, "x", [1]):
            with self.subTest(records=bad):
                with self.assertRaises(ValueError):
                    field_labels(bad, "tags")
                with self.assertRaises(ValueError):
                    filter_by_field(bad, "tags", "hot")
        for bad in ("", None, 1):
            with self.subTest(field=bad):
                with self.assertRaises(ValueError):
                    field_labels(records(), bad)
                with self.assertRaises(ValueError):
                    filter_by_field(records(), bad, "hot")
        for bad in ("", 7, True):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                filter_by_field(records(), "course", bad)


class FilterModeTest(unittest.TestCase):
    def test_parse(self):
        self.assertEqual({c.filter_mode for c in parse_menu(sample()).categories},
                         {FILTER_ALL})
        for mode, expected in ((None, FILTER_ALL), ("all", FILTER_ALL),
                               ("any", FILTER_ANY), ("ignore", FILTER_IGNORE)):
            with self.subTest(mode=mode):
                menu = parse_menu(with_mode("starters", mode))
                self.assertEqual(menu.categories[0].filter_mode, expected)
        for bad in ("", "ANY", "none", 1, []):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_menu(with_mode("starters", bad))

    def test_any_mode(self):
        menu = parse_menu(with_mode("starters", "any"))
        got = build_sections(menu, ["vegan", "spicy"], [], 720, 2)
        self.assertEqual(shape(got), [("starters", ["s1", "s2"], 1, SEE_MORE),
                                      ("mains", ["m1"], 0, None)])
        # One pressed tag behaves as before, and an unknown tag matches nothing.
        self.assertEqual(shape(build_sections(menu, ["spicy"], [], 720, 2))[0],
                         ("starters", ["s2"], 0, None))
        self.assertEqual(build_sections(menu, ["halal"], [], 720, 2), [])
        self.assertEqual(len(build_sections(menu, [], [], 720, 2)[0].items), 2)

    def test_ignore_mode(self):
        menu = parse_menu(with_mode("starters", "ignore"))
        got = build_sections(menu, ["gluten-free"], [], 720, 2)
        self.assertEqual(shape(got), [("starters", ["s1", "s2"], 1, SEE_MORE)])
        self.assertEqual(shape(build_sections(menu, ["halal"], ["starters"], 720, 2)),
                         [("starters", ["s1", "s2", "s3"], 0, SHOW_LESS)])

    def test_ignore_mode_still_obeys_the_hours(self):
        menu = parse_menu(with_mode("breakfast", "ignore"))
        self.assertEqual(build_sections(menu, ["halal"], [], 720), [])
        self.assertEqual(shape(build_sections(menu, ["halal"], [], 420)),
                         [("breakfast", ["b1"], 0, None)])


class FormatPriceTest(unittest.TestCase):
    def test_values(self):
        cases = {0: "$0.00", 5: "$0.05", 99: "$0.99", 100: "$1.00", 650: "$6.50",
                 123405: "$1,234.05", 1299: "$12.99", 123456: "$1,234.56",
                 100000000: "$1,000,000.00"}
        for cents, text in cases.items():
            with self.subTest(cents=cents):
                self.assertEqual(format_price(cents), text)

    def test_invalid(self):
        for bad in (-1, 1.5, "100", None, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                format_price(bad)


class ParseMenuTest(unittest.TestCase):
    def test_sample(self):
        menu = parse_menu(sample())
        self.assertEqual([c.id for c in menu.categories],
                         ["starters", "mains", "breakfast"])
        self.assertEqual(menu.categories[2].hours, (420, 660))
        self.assertIsNone(menu.categories[0].hours)
        first = menu.items[0]
        self.assertEqual((first.id, first.name, first.price_cents, first.tags),
                         ("s1", "Spring rolls", 650, ("vegan",)))

    def test_empty_menu_and_missing_tags(self):
        self.assertEqual(parse_menu({"categories": [], "items": []}).items, ())
        payload = sample()
        del payload["items"][0]["tags"]
        self.assertEqual(parse_menu(payload).items[0].tags, ())

    def test_repeated_tag_counts_once(self):
        payload = sample()
        payload["items"][0]["tags"] = ["b", "a", "b"]
        self.assertEqual(parse_menu(payload).items[0].tags, ("b", "a"))

    def test_input_is_not_changed(self):
        payload = sample()
        before = copy.deepcopy(payload)
        parse_menu(payload)
        self.assertEqual(payload, before)

    def test_bad_top_level(self):
        for bad in (None, [], "x", {}, {"categories": []}, {"items": []},
                    {"categories": {}, "items": []}, {"categories": [1], "items": []}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_menu(bad)

    def test_bad_fields(self):
        changes = [
            ("categories", "id", ""), ("categories", "id", 0),
            ("categories", "id", "mains"), ("categories", "name", None),
            ("categories", "hours", [1]), ("categories", "hours", "09"),
            ("categories", "hours", [-1, 5]), ("categories", "hours", [1440, 5]),
            ("categories", "hours", [0, 1441]), ("categories", "hours", [0, -1]),
            ("categories", "hours", [True, 5]),
            ("items", "id", ""), ("items", "id", "s2"), ("items", "id", -1),
            ("items", "category_id", "nope"), ("items", "category_id", -1),
            ("items", "name", ""), ("items", "price_cents", -1),
            ("items", "price_cents", 6.5), ("items", "price_cents", True),
            ("items", "tags", "vegan"), ("items", "tags", [""]),
            ("items", "tags", [3]), ("items", "tags", None),
        ]
        for group, field, value in changes:
            payload = sample()
            payload[group][0][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                parse_menu(payload)

    def test_edge_hours_are_valid(self):
        payload = sample()
        payload["categories"][0]["hours"] = [1439, 1440]
        self.assertEqual(parse_menu(payload).categories[0].hours, (1439, 1440))


class FilterTagsTest(unittest.TestCase):
    def test_order_of_first_appearance(self):
        self.assertEqual(filter_tags(parse_menu(sample())),
                         ["vegan", "spicy", "gluten-free"])

    def test_no_tags(self):
        self.assertEqual(filter_tags(parse_menu({"categories": [], "items": []})), [])


class IsOpenTest(unittest.TestCase):
    def check(self, hours, expected):
        category = Category("c", "C", hours)
        for minute, answer in expected.items():
            with self.subTest(hours=hours, minute=minute):
                self.assertIs(is_open(category, minute), answer)

    def test_windows(self):
        self.check(None, {0: True, 1439: True})
        self.check((420, 660), {419: False, 420: True, 659: True, 660: False})
        self.check((1320, 120), {1319: False, 1320: True, 1439: True, 0: True,
                                 119: True, 120: False})
        self.check((0, 1440), {0: True, 1439: True})
        self.check((1320, 0), {1320: True, 1439: True, 0: False})
        self.check((600, 600), {599: False, 600: False, 601: False})
        self.check((0, 0), {0: False, 1439: False})

    def test_invalid_minute(self):
        for hours in (None, (0, 10)):
            for bad in (-1, 1440, 1.0, None, True):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    is_open(Category("c", "C", hours), bad)


class BuildSectionsTest(unittest.TestCase):
    def setUp(self):
        self.menu = parse_menu(sample())

    def test_examples(self):
        mains = ("mains", ["m1", "m2"], 0, None)
        cases = [
            ([], [], 720, [("starters", ["s1", "s2"], 1, SEE_MORE), mains]),
            ([], ["starters"], 720,
             [("starters", ["s1", "s2", "s3"], 0, SHOW_LESS), mains]),
            (["vegan", "spicy"], [], 720, [("mains", ["m1"], 0, None)]),
            (["gluten-free"], [], 420,
             [("starters", ["s3"], 0, None), ("breakfast", ["b1"], 0, None)]),
            (["gluten-free"], [], 660, [("starters", ["s3"], 0, None)]),
        ]
        for tags, expanded, minute, expected in cases:
            with self.subTest(tags=tags, expanded=expanded, minute=minute):
                got = build_sections(self.menu, tags, expanded, minute, 2)
                self.assertEqual(shape(got), expected)

    def test_title_is_the_category_name(self):
        got = build_sections(self.menu, now_minute=500)
        self.assertEqual([s.title for s in got], ["Starters", "Mains", "Breakfast"])

    def test_default_limit_is_three(self):
        payload = {"categories": [{"id": "a", "name": "A"}],
                   "items": [item(str(i), "a") for i in range(4)]}
        self.assertEqual(shape(build_sections(parse_menu(payload))),
                         [("a", ["0", "1", "2"], 1, SEE_MORE)])

    def test_exactly_limit_has_no_control_even_when_expanded(self):
        got = build_sections(self.menu, [], ["mains"], 720, 2)
        self.assertEqual(shape(got)[1], ("mains", ["m1", "m2"], 0, None))

    def test_unknown_tag_and_unknown_expanded_id(self):
        self.assertEqual(build_sections(self.menu, ["halal"]), [])
        self.assertEqual(build_sections(self.menu, ["Vegan"]), [])
        self.assertEqual(build_sections(self.menu, [], ["nope"], 720, 2),
                         build_sections(self.menu, [], [], 720, 2))

    def test_category_order_wins_over_item_order(self):
        payload = {"categories": [{"id": "a", "name": "A"}, {"id": "b", "name": "B"}],
                   "items": [item("1", "b"), item("2", "a"), item("3", "b")]}
        self.assertEqual(shape(build_sections(parse_menu(payload))),
                         [("a", ["2"], 0, None), ("b", ["1", "3"], 0, None)])

    def test_invalid_arguments(self):
        for bad in (0, -1, 1.5, True, None):
            with self.subTest(limit=bad), self.assertRaises(ValueError):
                build_sections(self.menu, limit=bad)
        empty = parse_menu({"categories": [], "items": []})
        for bad in (-1, 1440):
            with self.subTest(minute=bad), self.assertRaises(ValueError):
                build_sections(empty, now_minute=bad)

    def test_single_string_is_not_a_collection_of_tags(self):
        with self.assertRaises(ValueError):
            build_sections(self.menu, "vegan")
        with self.assertRaises(ValueError):
            build_sections(self.menu, [], "mains")

    def test_match_beyond_the_limit_is_still_found(self):
        payload = {"categories": [{"id": "a", "name": "A"}],
                   "items": [item(str(i), "a", tags=["hot"] if i >= 5 else [])
                             for i in range(9)]}
        got = build_sections(parse_menu(payload), ["hot", "hot"], limit=2)
        self.assertEqual(shape(got), [("a", ["5", "6"], 2, SEE_MORE)])

    def test_random_against_brute_force(self):
        rng = random.Random(6)
        tags = ["t0", "t1", "t2"]
        for _ in range(600):
            ids = [f"c{i}" for i in range(rng.randint(0, 4))]
            categories = []
            for cid in ids:
                hours = None
                if rng.random() < 0.6:
                    hours = [rng.randint(0, 1439), rng.randint(0, 1440)]
                categories.append({"id": cid, "name": cid.upper(), "hours": hours,
                                   "filter_mode": rng.choice(["all", "any", "ignore"])})
            items = [
                item(f"i{i}", rng.choice(ids), tags=[t for t in tags if rng.random() < 0.6])
                for i in range(rng.randint(0, 14) if ids else 0)
            ]
            active = [t for t in tags if rng.random() < 0.3]
            expanded = [cid for cid in ids if rng.random() < 0.4]
            edges = [h for c in categories if c["hours"] for h in c["hours"] if h < 1440]
            now = rng.choice(edges + [rng.randint(0, 1439)])
            limit = rng.randint(1, 4)
            expected = []
            for c in categories:
                if c["hours"] is not None:
                    # Walk the clock from start to end, one minute at a time.
                    minute, end = c["hours"]
                    seen = set()
                    while minute != end:
                        if minute == 1440:
                            minute = 0
                            continue
                        seen.add(minute)
                        minute += 1
                    if now not in seen:
                        continue
                found = []
                for i in items:
                    hits = sum(t in i["tags"] for t in active)
                    need = {"all": len(active), "any": min(1, len(active)),
                            "ignore": 0}[c["filter_mode"]]
                    if i["category_id"] == c["id"] and hits >= need:
                        found.append(i["id"])
                if not found:
                    continue
                if len(found) <= limit:
                    expected.append((c["id"], found, 0, None))
                elif c["id"] in expanded:
                    expected.append((c["id"], found, 0, SHOW_LESS))
                else:
                    expected.append((c["id"], found[:limit], len(found) - limit, SEE_MORE))
            menu = parse_menu({"categories": categories, "items": items})
            got = build_sections(menu, active, expanded, now, limit)
            self.assertEqual(shape(got), expected)


class GridColumnsTest(unittest.TestCase):
    def test_values(self):
        for args, expected in [((664, 200, 32), 3), ((663, 200, 32), 2),
                               ((200, 200, 32), 1), ((0, 200, 32), 1),
                               ((432, 200, 32), 2), ((431, 200, 32), 1),
                               ((600, 200, 0), 3)]:
            with self.subTest(args=args):
                self.assertEqual(grid_columns(*args), expected)

    def test_invalid(self):
        for args in [(-1, 200, 0), (100, 0, 0), (100, -5, 0), (100, 10, -1),
                     (100.0, 10, 0), (100, True, 0)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                grid_columns(*args)

    def test_random_against_adding_cards(self):
        rng = random.Random(66)
        for _ in range(500):
            width, card, gap = rng.randint(0, 300), rng.randint(1, 60), rng.randint(0, 20)
            count, used = 1, card
            while used + gap + card <= width:
                used += gap + card
                count += 1
            self.assertEqual(grid_columns(width, card, gap), count)


class MenuPageTest(unittest.TestCase):
    def ready_page(self):
        page = MenuPage(limit=2)
        self.assertTrue(page.finish_load(page.start_load(), sample()))
        return page

    def test_first_load(self):
        page = MenuPage()
        self.assertEqual((page.view().status, page.view().message), (STATUS_IDLE, ""))
        request = page.start_load()
        view = page.view()
        self.assertEqual((view.status, view.message, view.sections),
                         (STATUS_LOADING, LOADING_MESSAGE, ()))
        self.assertTrue(page.finish_load(request, sample()))
        view = page.view(720)
        self.assertEqual((view.status, view.message), (STATUS_READY, ""))
        self.assertEqual(view.filters,
                         (("vegan", False), ("spicy", False), ("gluten-free", False)))
        self.assertEqual([s.category_id for s in view.sections], ["starters", "mains"])

    def test_filters(self):
        page = self.ready_page()
        page.toggle_filter("vegan")
        page.toggle_filter("spicy")
        view = page.view(720)
        self.assertEqual(shape(view.sections), [("mains", ["m1"], 0, None)])
        self.assertEqual(view.filters,
                         (("vegan", True), ("spicy", True), ("gluten-free", False)))
        page.toggle_filter("vegan")
        self.assertEqual(shape(page.view(720).sections),
                         [("starters", ["s2"], 0, None), ("mains", ["m1"], 0, None)])
        page.clear_filters()
        self.assertFalse(any(on for _, on in page.view(720).filters))
        with self.assertRaises(ValueError):
            page.toggle_filter("halal")

    def test_no_match_message(self):
        page = self.ready_page()
        page.toggle_filter("spicy")
        page.toggle_filter("gluten-free")
        view = page.view(720)
        self.assertEqual((view.status, view.message, view.sections),
                         (STATUS_READY, EMPTY_MESSAGE, ()))

    def test_expand_survives_a_filter_change(self):
        page = self.ready_page()
        page.toggle_category("starters")
        self.assertEqual(page.view(720).sections[0].control, SHOW_LESS)
        page.toggle_filter("vegan")
        self.assertIsNone(page.view(720).sections[0].control)
        page.toggle_filter("vegan")
        self.assertEqual(page.view(720).sections[0].control, SHOW_LESS)
        page.toggle_category("starters")
        self.assertEqual(page.view(720).sections[0].control, SEE_MORE)
        with self.assertRaises(ValueError):
            page.toggle_category("nope")

    def test_old_response_is_ignored(self):
        page = MenuPage()
        first, second = page.start_load(), page.start_load()
        self.assertNotEqual(first, second)
        newer = {"categories": [{"id": "x", "name": "X"}], "items": [item("1", "x")]}
        self.assertFalse(page.fail_load(first, "timeout"))
        self.assertEqual(page.view().status, STATUS_LOADING)
        self.assertTrue(page.finish_load(second, newer))
        self.assertFalse(page.finish_load(first, sample()))
        self.assertFalse(page.finish_load(second, sample()))
        self.assertFalse(page.fail_load(second, "late"))
        view = page.view()
        self.assertEqual(view.status, STATUS_READY)
        self.assertEqual([s.category_id for s in view.sections], ["x"])

    def test_failed_reload_keeps_the_menu(self):
        page = self.ready_page()
        before = page.view(720).sections
        request = page.start_load()
        self.assertEqual(page.view(720).sections, before)
        self.assertTrue(page.fail_load(request, "Network error"))
        view = page.view(720)
        self.assertEqual((view.status, view.message, view.sections),
                         (STATUS_ERROR, "Network error", before))
        page.start_load()
        self.assertEqual(page.view(720).message, LOADING_MESSAGE)

    def test_bad_payload_is_an_error(self):
        page = self.ready_page()
        before = page.view(720).sections
        self.assertTrue(page.finish_load(page.start_load(), {"categories": []}))
        view = page.view(720)
        self.assertEqual((view.status, view.sections), (STATUS_ERROR, before))
        self.assertTrue(view.message)

    def test_reload_drops_state_that_no_longer_exists(self):
        page = self.ready_page()
        for tag in ("vegan", "spicy"):
            page.toggle_filter(tag)
        page.toggle_category("starters")
        page.toggle_category("mains")
        smaller = {"categories": [{"id": "mains", "name": "Mains"}],
                   "items": [item(str(i), "mains", tags=["spicy"]) for i in range(3)]}
        page.finish_load(page.start_load(), smaller)
        view = page.view()
        self.assertEqual(view.filters, (("spicy", True),))
        self.assertEqual(shape(view.sections), [("mains", ["0", "1", "2"], 0, SHOW_LESS)])
        # The old choices must not come back when the full menu returns.
        page.finish_load(page.start_load(), sample())
        page.clear_filters()
        self.assertEqual(page.view(720).sections[0].control, SEE_MORE)

    def test_invalid_limit(self):
        for bad in (0, -1, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                MenuPage(limit=bad)


class AdversarialTest(unittest.TestCase):
    def test_non_ascii_tags_match_exactly(self):
        composed, decomposed = "caf\u00e9", "cafe\u0301"
        menu = parse_menu({"categories": [{"id": "a", "name": "A"}],
                           "items": [item("a", "a", tags=[composed]), item("b", "a", tags=[decomposed])]})
        self.assertEqual(filter_tags(menu), [composed, decomposed])
        self.assertEqual(shape(build_sections(menu, [composed])), [("a", ["a"], 0, None)])

    def test_repeated_arguments_and_digit_strings(self):
        menu = parse_menu(sample())
        self.assertEqual(build_sections(menu, ["vegan", "vegan"], ["starters", "starters"], 720, 1),
                         build_sections(menu, ["vegan"], ["starters"], 720, 1))
        for price in ("\uff11\uff12", "12"):
            payload = sample()
            payload["items"][0]["price_cents"] = price
            with self.subTest(price=price), self.assertRaises(ValueError):
                parse_menu(payload)


if __name__ == "__main__":
    unittest.main()
