import json
import random
import time
import tracemalloc
import unittest

from solution import (
    affected_exact,
    affected_in_tree,
    affected_with_chain,
    impact_chains,
    impact_per_path,
    parse_manifest,
    repair_order,
    tree_view,
)


def svc(reads=(), writes=()):
    return {"read_from": list(reads), "write_to": list(writes)}


PIPELINE = {
    "ingest": svc(["/raw/events"], ["/clean/events"]),
    "report": svc(["/clean/events/daily"], ["/reports/daily"]),
    "mailer": svc(["/reports/daily"]),
    "backup": svc(["/raw"], ["/backup/raw"]),
    "audit": svc(["/raw/events-old"], ["/audit"]),
}

# The manifest shown by the source, with one path string under each key.
SOURCE = {
    "svcA": {"read_from": "/data/raw/orders", "write_to": "/data/clean/orders"},
    "svcB": {"read_from": "/data/clean/orders", "write_to": "/reports/daily"},
    "svcC": {"read_from": "/data/raw/logs", "write_to": "/data/clean/logs"},
}

ALL_QUERIES = (
    affected_exact,
    affected_in_tree,
    affected_with_chain,
    impact_chains,
    repair_order,
    impact_per_path,
    tree_view,
)


# ---------------------------------------------------------------- brute force

def parts(path):
    return [p for p in path.split("/") if p]


def harms(bad, listed, either):
    a, b = parts(bad), parts(listed)
    if b[: len(a)] == a:
        return True
    return either and a[: len(b)] == b


def brute_direct(manifest, deleted, either):
    return {
        name
        for name, e in manifest.items()
        if any(harms(d, p, either) for d in deleted for p in e["read_from"] + e["write_to"])
    }


def feeds(manifest, writer, reader, either):
    return any(
        harms(w, r, either)
        for w in manifest[writer]["write_to"]
        for r in manifest[reader]["read_from"]
    )


def brute_distances(manifest, deleted, either):
    """Relax distances until nothing changes."""
    dist = {name: 0 for name in brute_direct(manifest, deleted, either)}
    changed = True
    while changed:
        changed = False
        for w in list(dist):
            for r in manifest:
                if feeds(manifest, w, r, either) and dist[w] + 1 < dist.get(r, 10**9):
                    dist[r] = dist[w] + 1
                    changed = True
    return dist


def brute_order(manifest, names, either):
    """Pick the smallest name with no unfinished producer, or None on a cycle."""
    left, order = set(names), []
    while left:
        free = [
            r for r in left
            if not any(w != r and feeds(manifest, w, r, either) for w in left)
        ]
        if not free:
            return None
        order.append(min(free))
        left.remove(min(free))
    return order


def random_path(rng):
    depth = rng.choice([0, 1, 1, 2, 2, 2, 3, 3, 3, 3])
    text = "/" + "/".join(rng.choice(["a", "b", "ab", "é"]) for _ in range(depth))
    return text + "/" if depth and rng.random() < 0.2 else text


def random_case(rng):
    manifest = {
        f"s{i}": svc(
            [random_path(rng) for _ in range(rng.randint(0, 2))],
            [random_path(rng) for _ in range(rng.randint(0, 2))],
        )
        for i in range(rng.randint(0, 7))
    }
    return manifest, [random_path(rng) for _ in range(rng.randint(0, 2))]


# ---------------------------------------------------------------------- tests

class Examples(unittest.TestCase):
    def test_source_manifest(self):
        gone = ["/data/raw/orders"]
        self.assertEqual(affected_exact(SOURCE, gone), ["svcA"])
        self.assertEqual(affected_in_tree(SOURCE, gone), ["svcA"])
        self.assertEqual(affected_with_chain(SOURCE, gone), ["svcA", "svcB"])
        self.assertEqual(impact_per_path(SOURCE, gone), {"/data/raw/orders": ["svcA", "svcB"]})

    def test_source_manifest_overlapping_deletions(self):
        gone = ["/data/raw", "/data/raw/logs"]
        self.assertEqual(affected_exact(SOURCE, gone), ["svcC"])
        self.assertEqual(affected_in_tree(SOURCE, gone), ["svcA", "svcC"])
        self.assertEqual(affected_with_chain(SOURCE, gone), ["svcA", "svcB", "svcC"])
        self.assertEqual(
            impact_per_path(SOURCE, gone),
            {"/data/raw": ["svcA", "svcB", "svcC"], "/data/raw/logs": ["svcC"]},
        )

    def test_per_path_on_the_second_manifest(self):
        self.assertEqual(
            impact_per_path(PIPELINE, ["/raw/events", "/raw"]),
            {
                "/raw/events": ["ingest", "report", "mailer"],
                "/raw": ["audit", "backup", "ingest", "report", "mailer"],
            },
        )
        self.assertEqual(
            impact_per_path(PIPELINE, ["/raw/events"], either_direction=True),
            {"/raw/events": ["backup", "ingest", "report", "mailer"]},
        )

    def test_directory_deleted(self):
        gone = ["/raw"]
        self.assertEqual(affected_exact(PIPELINE, gone), ["backup"])
        self.assertEqual(affected_in_tree(PIPELINE, gone), ["audit", "backup", "ingest"])
        self.assertEqual(
            affected_with_chain(PIPELINE, gone),
            ["audit", "backup", "ingest", "mailer", "report"],
        )
        self.assertEqual(
            repair_order(PIPELINE, gone),
            ["audit", "backup", "ingest", "report", "mailer"],
        )

    def test_one_path_deleted(self):
        gone = ["/raw/events"]
        self.assertEqual(affected_exact(PIPELINE, gone), ["ingest"])
        self.assertEqual(affected_in_tree(PIPELINE, gone), ["ingest"])
        self.assertEqual(affected_with_chain(PIPELINE, gone), ["ingest", "mailer", "report"])
        self.assertEqual(
            impact_chains(PIPELINE, gone),
            {
                "ingest": ["ingest"],
                "report": ["ingest", "report"],
                "mailer": ["ingest", "report", "mailer"],
            },
        )

    def test_either_direction(self):
        gone = ["/raw/events"]
        self.assertEqual(affected_in_tree(PIPELINE, gone, True), ["backup", "ingest"])
        self.assertEqual(
            affected_with_chain(PIPELINE, gone, either_direction=True),
            ["backup", "ingest", "mailer", "report"],
        )

    def test_tree_view(self):
        manifest = {
            "ingest": svc(["/raw/events"], ["/clean/events"]),
            "audit": svc(["/raw/events-old"]),
        }
        self.assertEqual(
            tree_view(manifest, ["/raw/events"]),
            [
                "/",
                "  clean",
                "    events",
                "  raw",
                "    events [deleted]",
                "    events-old",
            ],
        )


class EdgeCases(unittest.TestCase):
    def test_siblings_under_one_parent_are_separate(self):
        self.assertEqual(affected_in_tree(SOURCE, ["/data/raw/orders"]), ["svcA"])
        m = {"p": svc(["/d"]), "a": svc(["/d/a"]), "b": svc(["/d/b"]), "c": svc(["/d/c"])}
        self.assertEqual(affected_in_tree(m, ["/d/a", "/d/b"]), ["a", "b"])

    def test_per_path_keys_and_order(self):
        self.assertEqual(impact_per_path(SOURCE, []), {})
        self.assertEqual(impact_per_path({}, ["/a"]), {"/a": []})
        got = impact_per_path(SOURCE, ["/x", "/data/raw/logs/", "/data/raw/logs", "/x"])
        self.assertEqual(list(got), ["/x", "/data/raw/logs/", "/data/raw/logs"])
        self.assertEqual(list(got.values()), [[], ["svcC"], ["svcC"]])
        self.assertEqual(impact_per_path(SOURCE, {"/x"}), {"/x": []})
        # The producer comes first even though its name sorts last.
        m = {"z": svc(["/in"], ["/m"]), "a": svc(["/m"])}
        self.assertEqual(impact_per_path(m, ["/in"]), {"/in": ["z", "a"]})

    def test_per_path_cycle(self):
        m = {"a": svc(["/in", "/two"], ["/one"]), "b": svc(["/one"], ["/two"])}
        with self.assertRaises(ValueError):
            impact_per_path(m, ["/elsewhere", "/in"])
        self.assertEqual(impact_per_path(m, ["/elsewhere"]), {"/elsewhere": []})

    def test_cycle_only_when_both_paths_go(self):
        # Each path alone affects one service of an unrelated pair.
        m = {"a": svc(["/x"]), "b": svc(["/y"])}
        self.assertEqual(impact_per_path(m, ["/x", "/y"]), {"/x": ["a"], "/y": ["b"]})

    def test_single_path_string_is_one_path(self):
        m = {"s": {"read_from": "/a/b", "write_to": "/c"}, "t": {"read_from": "/c"}}
        self.assertEqual(affected_exact(m, ["/a/b"]), ["s"])
        self.assertEqual(affected_exact(m, ["/a"]), [])
        self.assertEqual(affected_with_chain(m, ["/a"]), ["s", "t"])
        self.assertEqual(tree_view(m, []), ["/", "  a", "    b", "  c"])

    def test_empty_inputs(self):
        for f in (affected_exact, affected_in_tree, affected_with_chain, repair_order):
            self.assertEqual(f({}, ["/a"]), [])
            self.assertEqual(f(PIPELINE, []), [])
            self.assertEqual(f({"idle": {}}, ["/"]), [])
        self.assertEqual(impact_chains({}, ["/a"]), {})
        self.assertEqual(tree_view({}, ["/a"]), ["/"])

    def test_writer_of_deleted_path_counts(self):
        m = {"w": svc([], ["/a/b"])}
        self.assertEqual(affected_exact(m, ["/a/b"]), ["w"])
        self.assertEqual(affected_in_tree(m, ["/a"]), ["w"])

    def test_shared_letters_are_not_a_parent(self):
        m = {"s": svc(["/data/logs"])}
        self.assertEqual(affected_in_tree(m, ["/data/log"]), [])
        self.assertEqual(affected_in_tree(m, ["/data/log"], True), [])

    def test_trailing_slash_is_the_same_path(self):
        self.assertEqual(affected_exact({"s": svc(["/a/b/"])}, ["/a/b"]), ["s"])
        self.assertEqual(affected_in_tree({"s": svc(["/a/b"])}, ["/a/"]), ["s"])

    def test_case_matters(self):
        self.assertEqual(affected_in_tree({"s": svc(["/A"])}, ["/a"]), [])

    def test_root(self):
        m = {"a": svc(["/x"]), "b": svc([], ["/"]), "c": svc()}
        self.assertEqual(affected_exact(m, ["/"]), ["b"])
        self.assertEqual(affected_in_tree(m, ["/"]), ["a", "b"])
        self.assertEqual(affected_in_tree(m, ["/q"]), [])
        self.assertEqual(affected_in_tree(m, ["/q"], True), ["b"])
        self.assertEqual(tree_view(m, ["/"]), ["/ [deleted]", "  x [deleted]"])

    def test_nested_and_repeated_deletions(self):
        m = {"a": svc(["/x/y/z"]), "b": svc(["/x/w"])}
        for gone in (["/x/y", "/x", "/x"], ["/x", "/x/y"]):
            self.assertEqual(affected_in_tree(m, gone), ["a", "b"])
            self.assertEqual(affected_in_tree(m, gone, True), ["a", "b"])

    def test_other_writers_of_a_bad_output_are_fine(self):
        m = {"a": svc(["/in"], ["/out"]), "b": svc([], ["/out"]), "c": svc(["/out"])}
        self.assertEqual(affected_with_chain(m, ["/in"]), ["a", "c"])

    def test_chain_does_not_run_backward(self):
        m = {"a": svc([], ["/mid"]), "b": svc(["/mid", "/gone"], ["/end"])}
        self.assertEqual(affected_with_chain(m, ["/gone"]), ["b"])

    def test_reader_above_an_output(self):
        m = {"a": svc(["/in"], ["/out/x"]), "b": svc(["/out"])}
        self.assertEqual(affected_with_chain(m, ["/in"]), ["a"])
        self.assertEqual(affected_with_chain(m, ["/in"], True), ["a", "b"])

    def test_cycle(self):
        m = {
            "a": svc(["/in", "/two"], ["/one"]),
            "b": svc(["/one"], ["/two"]),
        }
        self.assertEqual(affected_with_chain(m, ["/in"]), ["a", "b"])
        self.assertEqual(impact_chains(m, ["/in"])["b"], ["a", "b"])
        with self.assertRaises(ValueError):
            repair_order(m, ["/in"])
        self.assertEqual(repair_order(m, ["/elsewhere"]), [])

    def test_service_that_reads_its_own_output(self):
        m = {"a": svc(["/in", "/state"], ["/state"])}
        self.assertEqual(repair_order(m, ["/in"]), ["a"])

    def test_one_producer_feeds_a_reader_through_several_paths(self):
        # a feeds z three times, and b feeds it once. z must still wait for both.
        m = {
            "a": svc(["/in"], ["/o", "/o/x", "/o/x/", "/p"]),
            "b": svc(["/p"], ["/q"]),
            "z": svc(["/o/x/1", "/p", "/q"]),
            "c": svc(["/z"], ["/w"]),
        }
        self.assertEqual(repair_order(m, ["/in"]), ["a", "b", "z"])

    def test_shared_state_of_two_services_is_a_cycle(self):
        m = {n: svc(["/in", "/state"], ["/state"]) for n in "ab"}
        self.assertEqual(affected_with_chain(m, ["/in"]), ["a", "b"])
        with self.assertRaises(ValueError):
            repair_order(m, ["/in"])

    def test_deletion_inside_an_already_cut_subtree(self):
        # The first deletion removes the subtree. The chain must still reach c.
        m = {
            "a": svc(["/x/y"], ["/x/y/z"]),
            "b": svc(["/x/y/z"], ["/out"]),
            "c": svc(["/out/deep/file"]),
        }
        for gone in (["/x", "/x/y/z"], ["/x/y/z", "/x"]):
            self.assertEqual(affected_with_chain(m, gone), ["a", "b", "c"])

    def test_output_at_the_root_reaches_every_reader(self):
        m = {"a": svc(["/in"], ["/"]), "b": svc(["/x/y"]), "c": svc(["/"])}
        self.assertEqual(affected_with_chain(m, ["/in"]), ["a", "b", "c"])
        self.assertEqual(repair_order(m, ["/in"]), ["a", "b", "c"])
        # A reader of the root is above an ordinary output, so only the flag adds it.
        m = {"a": svc(["/in"], ["/o"]), "c": svc(["/"])}
        self.assertEqual(affected_with_chain(m, ["/in"]), ["a"])

    def test_one_part_short_of_a_deleted_path(self):
        # The deleted path goes one level below what the manifest lists.
        m = {"s": svc(["/a"]), "t": svc(["/a/c"])}
        self.assertEqual(affected_in_tree(m, ["/a/b"]), [])
        self.assertEqual(affected_in_tree(m, ["/a/b"], True), ["s"])
        self.assertEqual(impact_per_path(m, ["/a/b"]), {"/a/b": []})

    def test_tree_view_deleted_path_outside_manifest(self):
        self.assertEqual(tree_view({"s": svc(["/a"])}, ["/b", "/a/c"]), ["/", "  a"])

    def test_inputs_are_not_changed(self):
        before = json.dumps(PIPELINE)
        gone = ["/raw"]
        for f in ALL_QUERIES:
            f(PIPELINE, gone)
        self.assertEqual(json.dumps(PIPELINE), before)
        self.assertEqual(gone, ["/raw"])


class BadInput(unittest.TestCase):
    def test_bad_paths(self):
        for bad in ("", "a/b", "//", "/a//b", "/a//", "/a/./b", "/a/..", None, 3):
            for f in ALL_QUERIES:
                with self.subTest(bad=bad, f=f.__name__):
                    with self.assertRaises(ValueError):
                        f(PIPELINE, [bad])
                    with self.assertRaises(ValueError):
                        f({"s": {"write_to": [bad]}}, [])

    def test_bad_shapes(self):
        for bad in (
            [],
            {"": svc()},
            {3: svc()},
            {"s": ["/a"]},
            {"s": {"read_from": "a"}},
            {"s": {"read_from": ""}},
            {"s": {"read_from": None}},
            {"s": {"write_to": 3}},
            {"s": {"write_to": {"/a": 1}}},
            {"s": {"read_form": ["/a"]}},
        ):
            for f in ALL_QUERIES:
                with self.subTest(bad=bad, f=f.__name__), self.assertRaises(ValueError):
                    f(bad, ["/a"])
        for f in ALL_QUERIES:
            with self.assertRaises(ValueError):
                f(PIPELINE, "/raw")

    def test_parse_manifest(self):
        self.assertEqual(parse_manifest(json.dumps(PIPELINE)), PIPELINE)
        self.assertEqual(parse_manifest('{"s": {"read_from": ["/a/"]}}'), {"s": svc(["/a/"])})
        parsed = parse_manifest(json.dumps(SOURCE))
        self.assertEqual(parsed["svcA"], svc(["/data/raw/orders"], ["/data/clean/orders"]))
        for bad in (
            "{",
            "[]",
            '{"s": {}, "s": {}}',
            '{"s": {"read_from": [], "read_from": ["/a"]}}',
            '{"s": {"reads": []}}',
            '{"s": {"read_from": ["a"]}}',
            '{"s": {"read_from": null}}',
            '{"s": ' + '[' * 200_000 + ']' * 200_000 + '}',
            None,
            5,
        ):
            with self.subTest(bad=str(bad)[:40]), self.assertRaises(ValueError):
                parse_manifest(bad)


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(33)
        cycles = orders = 0
        for _ in range(3000):
            m, gone = random_case(rng)
            gone_parts = [parts(d) for d in gone]
            self.assertEqual(
                affected_exact(m, gone),
                sorted(
                    n for n, e in m.items()
                    if any(parts(p) in gone_parts for p in e["read_from"] + e["write_to"])
                ),
            )
            for either in (False, True):
                self.assertEqual(
                    affected_in_tree(m, gone, either), sorted(brute_direct(m, gone, either))
                )
                dist = brute_distances(m, gone, either)
                self.assertEqual(affected_with_chain(m, gone, either), sorted(dist))
                chains = impact_chains(m, gone, either)
                self.assertEqual({n: len(c) - 1 for n, c in chains.items()}, dist)
                for name, chain in chains.items():
                    self.assertEqual(chain[-1], name)
                    self.assertEqual(dist[chain[0]], 0)
                    for w, r in zip(chain, chain[1:]):
                        self.assertTrue(feeds(m, w, r, either))
                alone = {d: brute_order(m, brute_distances(m, [d], either), either) for d in gone}
                if None in alone.values():
                    with self.assertRaises(ValueError):
                        impact_per_path(m, gone, either)
                else:
                    self.assertEqual(impact_per_path(m, gone, either), alone)
                short = {
                    n: {k: v[0] if len(v) == 1 else v for k, v in e.items()}
                    for n, e in m.items()
                }
                self.assertEqual(affected_with_chain(short, gone, either), sorted(dist))
                want = brute_order(m, dist, either)
                if want is None:
                    cycles += 1
                    with self.assertRaises(ValueError):
                        repair_order(m, gone, either)
                else:
                    orders += len(want) > 2
                    self.assertEqual(repair_order(m, gone, either), want)
        self.assertGreater(cycles, 50)
        self.assertGreater(orders, 50)

    def test_tree_view_against_brute_force(self):
        rng = random.Random(34)
        for _ in range(500):
            m, gone = random_case(rng)
            nodes = {()}
            for e in m.values():
                for p in e["read_from"] + e["write_to"]:
                    for i in range(len(parts(p)) + 1):
                        nodes.add(tuple(parts(p)[:i]))
            want = []
            for node in sorted(nodes):
                hit = any(harms(d, "/" + "/".join(node), False) for d in gone)
                name = node[-1] if node else "/"
                want.append("  " * len(node) + name + (" [deleted]" if hit else ""))
            self.assertEqual(tree_view(m, gone), want)


class Large(unittest.TestCase):
    def test_long_chain_and_deep_path(self):
        n = 3000
        m = {f"s{i:05d}": svc([f"/p/{i}"], [f"/p/{i + 1}"]) for i in range(n)}
        names = sorted(m)
        self.assertEqual(affected_with_chain(m, ["/p/0"]), names)
        self.assertEqual(repair_order(m, ["/p/0"]), names)
        deep = "/d" * 5000
        self.assertEqual(affected_with_chain({"s": svc([deep])}, ["/d"]), ["s"])

    def test_repair_order_with_a_shared_directory(self):
        # 1,000 writers and 1,000 readers give a million edges, but one reader set.
        n = 1000
        m = {f"a{i:04d}": svc(["/in"], ["/hub"]) for i in range(n)}
        m.update({f"b{i:04d}": svc([f"/hub/{i}"]) for i in range(n)})
        tracemalloc.start()
        try:
            order = repair_order(m, ["/in"])
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual(order, sorted(m))
        self.assertLess(peak, 20_000_000)

    def test_very_deep_path(self):
        deep = "/d" * 100_000
        m = {"s": svc([deep], ["/out"]), "t": svc(["/out"])}
        self.assertEqual(affected_with_chain(m, ["/d/d"]), ["s", "t"])
        self.assertEqual(affected_with_chain(m, [deep + "/d"]), [])
        self.assertEqual(affected_with_chain(m, [deep + "/d"], True), ["s", "t"])

    def test_many_services_share_one_directory(self):
        # Each service writes the directory that all of them read from.
        n = 10000
        m = {f"s{i:05d}": svc([f"/hub/{i}"], ["/hub"]) for i in range(n)}
        start = time.perf_counter()
        self.assertEqual(affected_with_chain(m, ["/hub/7"]), sorted(m))
        self.assertLess(time.perf_counter() - start, 3.0)


if __name__ == "__main__":
    unittest.main()
