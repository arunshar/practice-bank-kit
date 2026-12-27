import json
import random
import unittest

from solution import (
    DEFAULT_PAGE_SIZE,
    MAX_PAGE_SIZE,
    MAX_TOP_PROBLEMS,
    STATUSES,
    Service,
    ServiceCatalog,
    UnknownServiceError,
    all_of,
    any_of,
    attribute_in,
    call_tool,
    negate,
    parse_services,
    status_in,
)

SHOP = """[
 {"id":"web","status":"healthy","attributes":{"namespace":"shop","tier":"front"},"dependencies":["cart","auth"]},
 {"id":"cart","status":"degraded","attributes":{"namespace":"shop","tier":"back"},"dependencies":["db","cache"]},
 {"id":"auth","status":"healthy","attributes":{"namespace":"core","tier":"back"},"dependencies":["db"]},
 {"id":"db","status":"down","attributes":{"namespace":"core"},"dependencies":[]},
 {"id":"jobs","status":"unknown","attributes":{"namespace":"shop","tier":"back"},"dependencies":["mail"]},
 {"id":"mail","status":"healthy","attributes":{"namespace":"core","tier":"back"},"dependencies":["jobs"]}
]"""


def shop():
    return ServiceCatalog(parse_services(SHOP))


def graph(edges, statuses=None):
    """Build a catalog from {id: [dependencies]}; statuses default to healthy."""
    statuses = statuses or {}
    return ServiceCatalog(
        [Service(i, statuses.get(i, "healthy"), {}, deps) for i, deps in edges.items()]
    )


def diamonds(count):
    """Return a stack of diamonds, which has 2**count separate paths."""
    edges = {f"n{count:02d}": []}
    for i in range(count):
        edges[f"n{i:02d}"] = [f"l{i:02d}", f"r{i:02d}"]
        edges[f"l{i:02d}"] = edges[f"r{i:02d}"] = [f"n{i + 1:02d}"]
    return edges


def rows(chain):
    return [(n.id, n.depth, n.status) for n in chain]


class ParseAndValidate(unittest.TestCase):
    def test_defaults_and_extra_keys(self):
        (service,) = parse_services('[{"id":"a","status":"healthy","zone":3}]')
        self.assertEqual(service.id, "a")
        self.assertEqual(dict(service.attributes), {})
        self.assertEqual(list(service.dependencies), [])

    def test_bad_json_input(self):
        for text in (
            "{",
            "{}",
            "[1]",
            '[{"id":"a"}]',
            '[{"status":"healthy"}]',
            '[{"id":"","status":"healthy"}]',
            '[{"id":7,"status":"healthy"}]',
            '[{"id":"a","status":"Healthy"}]',
            '[{"id":"a","status":"missing"}]',
            '[{"id":"a","status":["healthy"]}]',
            '[{"id":"a","status":"healthy","attributes":[]}]',
            '[{"id":"a","status":"healthy","attributes":{"n":1}}]',
            '[{"id":"a","status":"healthy","dependencies":"api"}]',
            '[{"id":"a","status":"healthy","dependencies":[""]}]',
            '[{"id":"a","status":"healthy","dependencies":[1]}]',
            '[{"id":"a","status":"healthy","dependencies":null}]',
        ):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_services(text)

    def test_deeply_nested_json(self):
        with self.assertRaises(ValueError):
            parse_services("[" * 200_000)

    def test_duplicate_id(self):
        with self.assertRaises(ValueError):
            ServiceCatalog([Service("a", "healthy"), Service("a", "down")])

    def test_caller_changes_do_not_leak_in(self):
        attributes, dependencies = {"tier": "back"}, ["b"]
        service = Service("a", "healthy", attributes, dependencies)
        attributes["tier"] = "front"
        dependencies.append("c")
        self.assertEqual(service.attributes["tier"], "back")
        self.assertEqual(list(service.dependencies), ["b"])


class Filters(unittest.TestCase):
    def test_examples(self):
        c = shop()
        back = attribute_in("tier", ["back"])
        in_shop = attribute_in("namespace", ["shop"])
        self.assertEqual(c.filter_services(all_of(in_shop, back)), ["cart", "jobs"])
        self.assertEqual(c.filter_services(status_in(["down", "degraded"])), ["cart", "db"])
        self.assertEqual(c.filter_services(negate(back)), ["web", "db"])
        self.assertEqual(
            c.filter_services(any_of(attribute_in("tier", ["front"]), status_in(["unknown"]))),
            ["web", "jobs"],
        )

    def test_absent_attribute_never_matches(self):
        c = shop()
        self.assertEqual(c.filter_services(attribute_in("zone", ["a", ""])), [])
        self.assertEqual(c.filter_services(attribute_in("tier", [])), [])
        self.assertEqual(c.filter_services(attribute_in("zone", [None])), [])
        with self.assertRaises(ValueError):
            attribute_in("tier", "back")

    def test_empty_attribute_value_is_a_value(self):
        c = ServiceCatalog([Service("a", "healthy", {"x": ""}), Service("b", "healthy")])
        self.assertEqual(c.filter_services(attribute_in("x", [""])), ["a"])

    def test_empty_combinations(self):
        c = shop()
        self.assertEqual(len(c.filter_services(all_of())), 6)
        self.assertEqual(c.filter_services(any_of()), [])

    def test_one_shot_iterables_and_bad_status(self):
        c = shop()
        self.assertEqual(c.filter_services(attribute_in("tier", iter(["back"]))),
                         ["cart", "auth", "jobs", "mail"])
        self.assertEqual(c.filter_services(status_in(iter(["healthy"]))), ["web", "auth", "mail"])
        for bad in (["fine"], "down", ""):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                status_in(bad)

    def test_empty_catalog(self):
        self.assertEqual(ServiceCatalog([]).filter_services(all_of()), [])


class Chains(unittest.TestCase):
    def test_example_dependencies(self):
        self.assertEqual(
            rows(shop().dependency_chain("web")),
            [("web", 0, "healthy"), ("auth", 1, "healthy"), ("cart", 1, "degraded"),
             ("cache", 2, "missing"), ("db", 2, "down")],
        )

    def test_example_dependents(self):
        self.assertEqual(
            rows(shop().dependency_chain("db", "dependents")),
            [("db", 0, "down"), ("auth", 1, "healthy"), ("cart", 1, "degraded"),
             ("web", 2, "healthy")],
        )

    def test_example_cycle(self):
        c = shop()
        self.assertEqual(rows(c.dependency_chain("jobs")),
                         [("jobs", 0, "unknown"), ("mail", 1, "healthy")])
        self.assertEqual(sorted(c.find_cycle("jobs")), ["jobs", "mail"])
        self.assertEqual(c.find_cycle("web"), [])

    def test_max_depth_boundaries(self):
        c = graph({"a": ["b"], "b": ["c"], "c": []})
        ids = lambda d: [n.id for n in c.dependency_chain("a", max_depth=d)]
        self.assertEqual(ids(0), ["a"])
        self.assertEqual(ids(1), ["a", "b"])
        self.assertEqual(ids(2), ["a", "b", "c"])
        self.assertEqual(ids(9), ["a", "b", "c"])
        for bad in (-1, True, 1.0, "1"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                c.dependency_chain("a", max_depth=bad)

    def test_shortest_depth_wins(self):
        c = graph({"a": ["b", "d"], "b": ["c"], "c": ["d"], "d": []})
        self.assertIn(("d", 1, "healthy"), rows(c.dependency_chain("a")))

    def test_diamond_is_not_a_cycle(self):
        c = graph({"a": ["b", "c"], "b": ["d"], "c": ["d"], "d": []})
        self.assertEqual(c.find_cycle("a"), [])
        self.assertEqual(len(c.dependency_chain("a")), 4)

    def test_self_dependency_and_duplicates(self):
        c = graph({"a": ["a", "b", "b"], "b": []})
        self.assertEqual(c.find_cycle("a"), ["a"])
        self.assertEqual([n.id for n in c.dependency_chain("a")], ["a", "b"])
        self.assertEqual([n.id for n in c.dependency_chain("b", "dependents")], ["b", "a"])

    def test_cycle_excludes_the_lead_in_and_keeps_edge_direction(self):
        c = graph({"s": ["x"], "x": ["y"], "y": ["z"], "z": ["x"]})
        cycle = c.find_cycle("s")
        self.assertIn(cycle, (["x", "y", "z"], ["y", "z", "x"], ["z", "x", "y"]))
        self.assertIn(c.find_cycle("x", "dependents"),
                      (["x", "y", "z"], ["y", "z", "x"], ["z", "x", "y"]))

    def test_cycle_behind_a_finished_branch(self):
        # "b" is finished before the cycle c-d is met, and d also points at b.
        c = graph({"a": ["b", "c"], "b": [], "c": ["d"], "d": ["b", "c"]})
        self.assertIn(c.find_cycle("a"), (["c", "d"], ["d", "c"]))
        self.assertEqual(c.find_cycle("b"), [])

    def test_ties_sort_ids_as_strings(self):
        # "s10" sorts before "s2", and an upper-case or accented id is only text.
        c = graph({"a": ["s2", "s10", "Z", "\u00e9"], "s2": [], "s10": [], "Z": []})
        self.assertEqual([n.id for n in c.dependency_chain("a")],
                         ["a", "Z", "s10", "s2", "\u00e9"])

    def test_bad_start_and_direction(self):
        c = shop()
        for call in (c.dependency_chain, c.find_cycle, c.summarize_status,
                     c.list_paths, c.path_to_nearest_problem):
            for start in ("nope", "cache", None, 0):
                with self.subTest(call=call.__name__, start=start):
                    with self.assertRaises(UnknownServiceError):
                        call(start)
        for call in (c.dependency_chain, c.find_cycle, c.summarize_status):
            with self.assertRaises(ValueError):
                call("web", "upstream")

    def test_deep_chain(self):
        n = 20000
        edges = {f"s{i:05d}": [f"s{i + 1:05d}"] for i in range(n)}
        edges[f"s{n:05d}"] = []
        c = graph(edges, {f"s{n:05d}": "down"})
        self.assertEqual(c.dependency_chain("s00000")[-1].depth, n)
        self.assertEqual(c.find_cycle("s00000"), [])
        self.assertEqual(c.effective_statuses()["s00000"], "down")
        self.assertEqual(len(c.path_to_nearest_problem("s00000")), n + 1)
        self.assertEqual(len(c.list_paths("s00000")[0][0][0]), n + 1)


class Adversarial(unittest.TestCase):
    def test_one_very_long_cycle(self):
        n = 20000
        edges = {f"s{i:05d}": [f"s{(i + 1) % n:05d}"] for i in range(n)}
        c = graph(edges, {f"s{n - 1:05d}": "down"})
        self.assertEqual(len(c.find_cycle("s00000")), n)
        self.assertEqual(len(c.find_cycle("s00000", "dependents")), n)
        self.assertEqual(c.dependency_chain("s00000")[-1].depth, n - 1)
        self.assertEqual(set(c.effective_statuses().values()), {"down"})
        self.assertEqual(c.list_paths("s00000", 1)[0][0][1], "cycle")

    def test_wrong_types_from_an_agent_do_not_raise(self):
        c = shop()
        for arguments in (
            {"service_id": ["web"]},
            {"service_id": {"id": "web"}},
            {"service_id": 0},
            {"service_id": "web", "direction": ["dependencies"]},
        ):
            for tool in ("get_dependency_chain", "summarize_status"):
                with self.subTest(tool=tool, arguments=arguments):
                    self.assertFalse(call_tool(c, tool, arguments)["ok"])
        for arguments in ({"statuses": [["down"]]}, {"limit": "5"}, {"cursor": -(10 ** 30)}):
            with self.subTest(arguments=arguments):
                answer = call_tool(c, "filter_services", arguments)
                self.assertEqual(answer["error"]["code"], "invalid_argument")
        far = call_tool(c, "filter_services", {"cursor": 10 ** 30})
        self.assertEqual((far["items"], far["truncated"], far["next_cursor"]), ([], False, None))

    def test_non_ascii_digit_ids_stay_distinct(self):
        c = graph({"s1": ["s\u0661", "s\uff11"], "s\u0661": []})
        self.assertEqual(rows(c.dependency_chain("s1")),
                         [("s1", 0, "healthy"), ("s\u0661", 1, "healthy"), ("s\uff11", 1, "missing")])


class Summaries(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            shop().summarize_status("web"),
            {
                "total": 5,
                "counts": {"healthy": 2, "unknown": 0, "degraded": 1, "down": 1, "missing": 1},
                "worst": "missing",
                "problems": ["cart", "cache", "db"],
                "missing": ["cache"],
                "has_cycle": False,
            },
        )

    def test_cycle_and_single_service(self):
        self.assertTrue(shop().summarize_status("mail")["has_cycle"])
        report = graph({"a": []}).summarize_status("a")
        self.assertEqual((report["total"], report["worst"], report["problems"]), (1, "healthy", []))

    def test_worst_follows_the_stated_order(self):
        for worse in range(1, 4):
            c = graph({"a": ["b"], "b": []}, {"a": STATUSES[worse - 1], "b": STATUSES[worse]})
            self.assertEqual(c.summarize_status("a")["worst"], STATUSES[worse])


class Variants(unittest.TestCase):
    def test_paths_example(self):
        self.assertEqual(
            shop().list_paths("web"),
            ([(("web", "auth", "db"), "leaf"),
              (("web", "cart", "cache"), "missing"),
              (("web", "cart", "db"), "leaf")], False),
        )
        self.assertEqual(shop().list_paths("jobs"), ([(("jobs", "mail", "jobs"), "cycle")], False))
        self.assertEqual(shop().list_paths("db"), ([(("db",), "leaf")], False))

    def test_path_limit(self):
        c = shop()
        full, _ = c.list_paths("web")
        self.assertEqual(c.list_paths("web", 3), (full, False))
        self.assertEqual(c.list_paths("web", 2), (full[:2], True))
        self.assertEqual(c.list_paths("db", 1), ([(("db",), "leaf")], False))
        for bad in (0, -1, True, 2.0):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                c.list_paths("db", bad)

    def test_exponential_paths_stop_at_the_limit(self):
        paths, truncated = graph(diamonds(60)).list_paths("n00", 50)
        self.assertEqual((len(paths), truncated), (50, True))

    def test_other_queries_do_not_follow_every_path(self):
        # Code that follows all 2**60 paths would never finish here.
        c = graph(diamonds(60))
        self.assertEqual(c.find_cycle("n00"), [])
        self.assertEqual(len(c.dependency_chain("n00")), 181)
        self.assertEqual(c.path_to_nearest_problem("n00"), [])

    def test_nearest_problem(self):
        c = shop()
        self.assertEqual(c.path_to_nearest_problem("web"), ["web", "cart"])
        self.assertEqual(c.path_to_nearest_problem("web", "down"), ["web", "cart", "cache"])
        self.assertEqual(c.path_to_nearest_problem("auth"), ["auth", "db"])
        self.assertEqual(c.path_to_nearest_problem("db"), [])  # the start does not count
        self.assertEqual(c.path_to_nearest_problem("mail"), [])
        self.assertEqual(c.path_to_nearest_problem("mail", "unknown"), ["mail", "jobs"])
        with self.assertRaises(ValueError):
            c.path_to_nearest_problem("web", "bad")

    def test_nearest_problem_never_returns_to_the_start(self):
        c = graph({"a": ["b"], "b": ["a"]}, {"a": "down"})
        self.assertEqual(c.path_to_nearest_problem("a"), [])

    def test_effective_and_missing(self):
        c = shop()
        self.assertEqual(
            c.effective_statuses(),
            {"web": "missing", "cart": "missing", "auth": "down", "db": "down",
             "jobs": "unknown", "mail": "unknown"},
        )
        self.assertEqual(list(c.effective_statuses()),
                         ["web", "cart", "auth", "db", "jobs", "mail"])
        self.assertEqual(c.missing_dependencies(), {"cache": ["cart"]})


class Tools(unittest.TestCase):
    def test_filter_tool(self):
        c = shop()
        self.assertEqual(
            call_tool(c, "filter_services",
                      {"attributes": {"namespace": "shop"}, "statuses": ["healthy", "degraded"]}),
            {"ok": True, "items": [{"id": "web", "status": "healthy"},
                                   {"id": "cart", "status": "degraded"}],
             "total": 2, "truncated": False, "next_cursor": None},
        )
        self.assertEqual(call_tool(c, "filter_services", {})["total"], 6)
        self.assertEqual(call_tool(c, "filter_services", {"statuses": []})["total"], 0)

    def test_chain_tool(self):
        self.assertEqual(
            call_tool(shop(), "get_dependency_chain",
                      {"service_id": "web", "min_status": "degraded", "limit": 2}),
            {"ok": True, "items": [{"id": "cart", "depth": 1, "status": "degraded"},
                                   {"id": "cache", "depth": 2, "status": "missing"}],
             "total": 3, "truncated": True, "next_cursor": 2, "hidden_by_status": 2,
             "confidence": {"level": "partial", "missing_records": 1, "unknown_statuses": 0}},
        )

    def test_pages_join_to_the_full_answer(self):
        c = graph({f"s{i:03d}": [] for i in range(45)})
        for limit in (1, 9, 44, 45, 46):
            seen, cursor = [], 0
            while cursor is not None:
                page = call_tool(c, "filter_services", {"limit": limit, "cursor": cursor})
                self.assertLessEqual(len(page["items"]), limit)
                self.assertEqual(page["truncated"], page["next_cursor"] is not None)
                self.assertTrue(page["items"])
                seen += [item["id"] for item in page["items"]]
                cursor = page["next_cursor"]
            self.assertEqual(seen, [f"s{i:03d}" for i in range(45)])
        self.assertEqual(len(call_tool(c, "filter_services", {})["items"]), DEFAULT_PAGE_SIZE)
        self.assertEqual(call_tool(c, "filter_services", {"cursor": 99})["items"], [])

    def test_summary_tool(self):
        edges = {"r": [f"d{i}" for i in range(7)] + ["gone"]}
        statuses = {"d6": "down", "r": "healthy"}
        for i in range(7):
            edges[f"d{i}"] = []
            statuses.setdefault(f"d{i}", "degraded")
        answer = call_tool(graph(edges, statuses), "summarize_status", {"service_id": "r"})
        self.assertEqual([p["id"] for p in answer["top_problems"]],
                         ["gone", "d6", "d0", "d1", "d2"])
        self.assertEqual(len(answer["top_problems"]), MAX_TOP_PROBLEMS)
        self.assertEqual(answer["more_problems"], 3)
        self.assertEqual((answer["total"], answer["worst"], answer["complete"],
                          answer["has_cycle"]), (9, "missing", False, False))
        self.assertTrue(call_tool(shop(), "summarize_status", {"service_id": "auth"})["complete"])
        self.assertEqual(json.loads(json.dumps(answer)), answer)

    def test_confidence(self):
        def both(catalog, start, **extra):
            chain = call_tool(catalog, "get_dependency_chain", {"service_id": start, **extra})
            summary = call_tool(catalog, "summarize_status", {"service_id": start})
            self.assertEqual(chain["confidence"], summary["confidence"])
            return chain["confidence"]

        def confidence(level, missing, unknown):
            return {"level": level, "missing_records": missing, "unknown_statuses": unknown}

        # A down service with all its records is bad news, but it is not a gap.
        self.assertEqual(both(shop(), "auth"), confidence("high", 0, 0))
        # A cycle does not lower confidence, and an unknown status does.
        self.assertEqual(both(shop(), "jobs"), confidence("partial", 0, 1))
        self.assertEqual(both(shop(), "mail"), confidence("partial", 0, 1))
        self.assertEqual(both(graph({"a": ["x", "y"]}), "a"), confidence("partial", 2, 0))
        # A threshold or a page that hides the gap must not hide it from confidence.
        c = graph({"a": ["b"], "b": []}, {"a": "down", "b": "unknown"})
        for extra in ({}, {"min_status": "down"}, {"limit": 1}, {"cursor": 9}):
            with self.subTest(extra=extra):
                self.assertEqual(both(c, "a", **extra), confidence("partial", 0, 1))

    def test_errors(self):
        c = shop()
        cases = [
            ("delete_service", {}, "unknown_tool"),
            (None, {}, "unknown_tool"),
            ("filter_services", [], "invalid_argument"),
            ("filter_services", {"status": ["down"]}, "invalid_argument"),
            ("filter_services", {"statuses": "down"}, "invalid_argument"),
            ("filter_services", {"statuses": ["bad"]}, "invalid_argument"),
            ("filter_services", {"attributes": ["tier"]}, "invalid_argument"),
            ("filter_services", {"attributes": {"tier": ["back"]}}, "invalid_argument"),
            ("filter_services", {"limit": 0}, "invalid_argument"),
            ("filter_services", {"limit": MAX_PAGE_SIZE + 1}, "invalid_argument"),
            ("filter_services", {"limit": True}, "invalid_argument"),
            ("filter_services", {"cursor": -1}, "invalid_argument"),
            ("get_dependency_chain", {}, "unknown_service"),
            ("get_dependency_chain", {"service_id": "nope"}, "unknown_service"),
            ("get_dependency_chain", {"service_id": "web", "direction": "up"}, "invalid_argument"),
            ("get_dependency_chain", {"service_id": "web", "min_status": "x"}, "invalid_argument"),
            ("summarize_status", {"service_id": "cache"}, "unknown_service"),
            ("summarize_status", {"service_id": "web", "limit": 5}, "invalid_argument"),
        ]
        for name, arguments, code in cases:
            with self.subTest(name=name, arguments=arguments):
                answer = call_tool(c, name, arguments)
                self.assertFalse(answer["ok"])
                self.assertEqual(answer["error"]["code"], code)
                self.assertIsInstance(answer["error"]["message"], str)
        self.assertTrue(call_tool(c, "filter_services", {"limit": MAX_PAGE_SIZE})["ok"])


class Randomized(unittest.TestCase):
    """Compare with slow reference answers on small random graphs."""

    def test_against_brute_force(self):
        rng = random.Random(55)
        rank = {s: i for i, s in enumerate(STATUSES)}
        for _ in range(400):
            n = rng.randint(1, 6)
            recorded = [f"s{i}" for i in range(n)]
            rng.shuffle(recorded)
            everything = recorded + ["m0", "m1"]
            edges = {s: rng.choices(everything, k=rng.randint(0, 3)) for s in recorded}
            statuses = {s: rng.choice(STATUSES[:-1]) for s in recorded}
            catalog = graph(edges, statuses)
            status = lambda s: statuses.get(s, "missing")

            # All-pairs step counts by trying every middle point.
            inf = 10 ** 9
            dist = {(a, b): 0 if a == b else (1 if b in edges.get(a, []) else inf)
                    for a in everything for b in everything}
            for k in everything:
                for a in everything:
                    for b in everything:
                        dist[a, b] = min(dist[a, b], dist[a, k] + dist[k, b])
            on_cycle = {s for s in recorded if any(dist[d, s] < inf for d in edges[s])}

            def paths_from(path):
                last = path[-1]
                if last in path[:-1]:
                    return [(path, "cycle")]
                if last not in edges:
                    return [(path, "missing")]
                if not edges[last]:
                    return [(path, "leaf")]
                return [p for d in sorted(set(edges[last])) for p in paths_from(path + (d,))]

            effective = catalog.effective_statuses()
            for start in recorded:
                for direction in ("dependencies", "dependents"):
                    def steps(b):
                        return dist[start, b] if direction == "dependencies" else dist[b, start]
                    reach = sorted((steps(b), b) for b in everything if steps(b) < inf)
                    want = [(b, d, status(b)) for d, b in reach]
                    self.assertEqual(rows(catalog.dependency_chain(start, direction)), want)
                    self.assertEqual(rows(catalog.dependency_chain(start, direction, 1)),
                                     [r for r in want if r[1] <= 1])
                    cycle = catalog.find_cycle(start, direction)
                    has_cycle = any(b in on_cycle for _, b in reach)
                    self.assertEqual(bool(cycle), has_cycle)
                    self.assertEqual(len(cycle), len(set(cycle)))
                    for here, there in zip(cycle, cycle[1:] + cycle[:1]):
                        self.assertIn(there, edges[here])
                        self.assertIn(here, {b for _, b in reach})
                    report = catalog.summarize_status(start, direction)
                    self.assertEqual(report["worst"], max((r[2] for r in want), key=rank.get))
                    self.assertEqual(report["has_cycle"], has_cycle)
                    self.assertEqual(sum(report["counts"].values()), len(want))
                    answer = call_tool(catalog, "get_dependency_chain",
                                       {"service_id": start, "direction": direction,
                                        "min_status": "down", "limit": 1})
                    missing = sum(r[2] == "missing" for r in want)
                    unknown = sum(r[2] == "unknown" for r in want)
                    self.assertEqual(answer["confidence"], {
                        "level": "partial" if missing + unknown else "high",
                        "missing_records": missing, "unknown_statuses": unknown})

                self.assertEqual(
                    effective[start],
                    max((status(b) for b in everything if dist[start, b] < inf), key=rank.get))

                every_path = paths_from((start,))
                limit = rng.randint(1, 8)
                self.assertEqual(catalog.list_paths(start, limit),
                                 (every_path[:limit], len(every_path) > limit))

                floor = rng.choice(STATUSES)
                bad = sorted((dist[start, b], b) for b in everything
                             if b != start and dist[start, b] < inf
                             and rank[status(b)] >= rank[floor])
                path = catalog.path_to_nearest_problem(start, floor)
                if not bad:
                    self.assertEqual(path, [])
                else:
                    self.assertEqual((len(path) - 1, path[-1]), bad[0])
                    self.assertEqual(path[0], start)
                    for here, there in zip(path, path[1:]):
                        self.assertIn(there, edges[here])


if __name__ == "__main__":
    unittest.main()
