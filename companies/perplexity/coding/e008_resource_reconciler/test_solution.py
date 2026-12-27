import itertools
import random
import unittest

from solution import (Action, ApplyReport, Change, CycleError, RemoteError, ResourceBinding,
                      ResourceSpec, StalePlanError, apply_creates, apply_plan, plan,
                      plan_creates, plan_deletes, plan_updates)

C, U, D = Action.CREATE, Action.UPDATE, Action.DELETE


class FakeClient:
    """An in-memory remote. broken holds (operation, key) pairs that raise RemoteError.

    The key is the "name" attribute for create and the remote id for the other calls."""

    def __init__(self, live=None, broken=()):
        self.live = {k: dict(v) for k, v in (live or {}).items()}
        self.broken = set(broken)
        self.log = []
        self.next_id = 1

    def _call(self, op, key):
        self.log.append((op, key))
        if (op, key) in self.broken:
            raise RemoteError(f"{op} {key}")

    def create(self, spec):
        self._call("create", spec.attributes.get("name"))
        remote_id = f"new-{self.next_id}"
        self.next_id += 1
        self.live[remote_id] = dict(spec.attributes)
        return remote_id

    def read(self, remote_id):
        self._call("read", remote_id)
        found = self.live.get(remote_id)
        return None if found is None else dict(found)

    def update(self, remote_id, changed):
        self._call("update", remote_id)
        self.live[remote_id].update(changed)

    def delete(self, remote_id):
        self._call("delete", remote_id)
        self.live.pop(remote_id, None)

    def ops(self, *names):
        return [entry for entry in self.log if entry[0] in names]


def spec(name, deps=(), **attrs):
    return ResourceSpec("vm", {"name": name, **attrs}, tuple(deps))


def bind(remote_id, deps=(), type_="vm"):
    return ResourceBinding(type_, remote_id, tuple(deps))


def steps(changes):
    return [(c.action, c.address) for c in changes]


class Part1PlanCreates(unittest.TestCase):
    def test_example_mixed(self):
        desired = {"web": spec("web"), "db": spec("db"), "cache": spec("cache")}
        state = {"db": bind("r-1"), "cache": bind("r-2")}
        client = FakeClient({"r-1": {"name": "db"}})
        got = plan_creates(desired, state, client)
        self.assertEqual(got, [Change(C, "cache", desired["cache"], "r-2"),
                               Change(C, "web", desired["web"], None)])
        self.assertEqual(sorted(client.log), [("read", "r-1"), ("read", "r-2")])

    def test_example_code_point_order(self):
        desired = {a: spec(a) for a in ("vm.2", "vm.10", "Vm.3")}
        self.assertEqual([c.address for c in plan_creates(desired, {}, FakeClient())],
                         ["Vm.3", "vm.10", "vm.2"])

    def test_no_binding_means_no_read(self):
        client = FakeClient()
        plan_creates({"a": spec("a")}, {}, client)
        self.assertEqual(client.log, [])

    def test_empty(self):
        self.assertEqual(plan_creates({}, {}, FakeClient()), [])

    def test_live_with_no_attributes_is_not_missing(self):
        self.assertEqual(plan_creates({"a": spec("a")}, {"a": bind("r")}, FakeClient({"r": {}})), [])

    def test_ignores_drift_and_removed_addresses(self):
        client = FakeClient({"r": {"name": "other"}})
        self.assertEqual(plan_creates({"a": spec("a")}, {"a": bind("r"), "z": bind("gone")}, client), [])
        self.assertEqual(client.log, [("read", "r")])

    def test_read_failure_is_not_a_create(self):
        client = FakeClient({"r": {}}, {("read", "r")})
        with self.assertRaises(RemoteError):
            plan_creates({"a": spec("a")}, {"a": bind("r")}, client)

    def test_plan_changes_nothing(self):
        state = {"a": bind("gone")}
        client = FakeClient()
        plan_creates({"a": spec("a"), "b": spec("b")}, state, client)
        self.assertEqual(state, {"a": bind("gone")})
        self.assertEqual(client.live, {})

    def test_bad_address(self):
        for bad in ("", 3, None):
            with self.assertRaises(ValueError):
                plan_creates({bad: spec("a")}, {}, FakeClient())


class Part2ApplyCreates(unittest.TestCase):
    def test_example_apply(self):
        desired = {"web": spec("web", ["db"]), "db": spec("db")}
        state = {"db": bind("gone")}
        client = FakeClient()
        apply_creates(plan_creates(desired, state, client), state, client)
        self.assertEqual(state, {"db": bind("new-1"), "web": bind("new-2", ["db"])})
        self.assertEqual(client.ops("create"), [("create", "db"), ("create", "web")])
        self.assertEqual(plan_creates(desired, state, client), [])

    def test_failure_keeps_earlier_bindings(self):
        desired = {a: spec(a) for a in "abc"}
        state = {"b": bind("gone")}
        client = FakeClient(broken={("create", "b")})
        changes = plan_creates(desired, state, client)
        with self.assertRaises(RemoteError):
            apply_creates(changes, state, client)
        self.assertEqual(state, {"a": bind("new-1"), "b": bind("gone")})
        client.broken.clear()
        apply_creates(plan_creates(desired, state, client), state, client)
        self.assertEqual(len(client.live), 3)

    def test_same_plan_twice_is_stale(self):
        for start in ({}, {"a": bind("gone")}):
            state, client = dict(start), FakeClient()
            changes = plan_creates({"a": spec("a")}, state, client)
            apply_creates(changes, state, client)
            with self.assertRaises(StalePlanError):
                apply_creates(changes, state, client)
            self.assertEqual(len(client.live), 1)

    def test_bad_plan_makes_no_remote_call(self):
        ok = Change(C, "a", spec("a"))
        state = {"z": bind("r")}
        for bad in (Change(D, "z", None, "r"), Change(U, "z", spec("z"), "r"), ok, Change(C, "b")):
            client = FakeClient()
            with self.assertRaises(ValueError):
                apply_creates([ok, bad], state, client)
            self.assertEqual(client.log, [])
        self.assertEqual(state, {"z": bind("r")})

    def test_empty_remote_id_rejected(self):
        for bad in ("", None):
            with self.assertRaises(ValueError):
                ResourceBinding("vm", bad)


class Part3PlanUpdates(unittest.TestCase):
    def test_example_drift(self):
        desired = {"b": spec("b", size="2", zone="x"), "a": spec("a"), "n": spec("n"), "g": spec("g")}
        state = {"b": bind("r-b"), "a": bind("r-a"), "g": bind("gone")}
        client = FakeClient({"r-b": {"name": "b", "size": "1", "arn": "q"}, "r-a": {"name": "a", "arn": "p"}})
        self.assertEqual(plan_updates(desired, state, client),
                         [Change(U, "b", desired["b"], "r-b", {"size": "2", "zone": "x"})])

    def test_live_with_no_attributes_needs_an_update(self):
        got = plan_updates({"a": spec("a")}, {"a": bind("r")}, FakeClient({"r": {}}))
        self.assertEqual(got, [Change(U, "a", spec("a"), "r", {"name": "a"})])

    def test_dependency_only_change(self):
        client = FakeClient({"r": {"name": "a"}})
        want = spec("a", ["b"])
        self.assertEqual(plan_updates({"a": want}, {"a": bind("r")}, client), [Change(U, "a", want, "r", {})])

    def test_dependency_order_and_repeats_do_not_matter(self):
        client = FakeClient({"r": {"name": "a"}})
        self.assertEqual(plan_updates({"a": spec("a", ["c", "b", "c"])}, {"a": bind("r", ["b", "c"])}, client), [])

    def test_type_change(self):
        state = {"a": bind("r", type_="disk")}
        with self.assertRaises(ValueError):
            plan_updates({"a": spec("a")}, state, FakeClient({"r": {"name": "a"}}))
        # The old resource is gone, so a plain CREATE is enough.
        self.assertEqual(steps(plan({"a": spec("a")}, state, FakeClient())), [(C, "a")])


class Part4PlanDeletes(unittest.TestCase):
    def test_example_removed(self):
        state = {"z": bind("r-z"), "b": bind("r-b"), "a": bind("r-a")}
        self.assertEqual(plan_deletes({"b": spec("b")}, state),
                         [Change(D, "a", None, "r-a"), Change(D, "z", None, "r-z")])


class Part5Plan(unittest.TestCase):
    def test_example_order(self):
        desired = {"app": spec("app", ["db", "net"]), "db": spec("db", ["net"]), "net": spec("net"),
                   "bucket": spec("bucket")}
        state = {"old-disk": bind("r-1"), "old-vm": bind("r-2", ["old-disk"])}
        client = FakeClient({"r-1": {}, "r-2": {}})
        self.assertEqual(steps(plan(desired, state, client)),
                         [(C, "bucket"), (C, "net"), (C, "db"), (C, "app"), (D, "old-vm"), (D, "old-disk")])

    def test_order_passes_through_unchanged_resource(self):
        desired = {"a": spec("a", ["m"]), "m": spec("m", ["z"]), "z": spec("z")}
        client = FakeClient({"r": {"name": "m"}})
        self.assertEqual(steps(plan(desired, {"m": bind("r", ["z"])}, client)), [(C, "z"), (C, "a")])

    def test_config_errors_come_before_reads(self):
        state = {"a": bind("r")}
        cases = [({"a": spec("a", ["a"])}, CycleError),
                 ({"a": spec("a", ["b"]), "b": spec("b", ["a"]), "c": spec("c")}, CycleError),
                 ({"a": spec("a", ["nope"])}, ValueError),
                 ({"": spec("a")}, ValueError)]
        for desired, error in cases:
            client = FakeClient({"r": {}})
            with self.assertRaises(error):
                plan(desired, state, client)
            self.assertEqual(client.log, [])

    def test_live_with_no_attributes_is_an_update(self):
        got = plan({"a": spec("a")}, {"a": bind("r")}, FakeClient({"r": {}}))
        self.assertEqual(got, [Change(U, "a", spec("a"), "r", {"name": "a"})])

    def test_recorded_cycle(self):
        with self.assertRaises(CycleError):
            plan({}, {"a": bind("1", ["b"]), "b": bind("2", ["a"])}, FakeClient())

    def test_dependency_on_removed_address_is_an_error(self):
        with self.assertRaises(ValueError):
            plan({"a": spec("a", ["b"])}, {"b": bind("r")}, FakeClient({"r": {}}))

    def test_deep_chain(self):
        n = 5000
        names = [f"r{i:05d}" for i in range(n)]
        desired = {names[i]: spec(names[i], names[i + 1:i + 2]) for i in range(n)}
        state, client = {}, FakeClient()
        changes = plan(desired, state, client)
        self.assertEqual([c.address for c in changes], names[::-1])
        self.assertEqual(len(apply_plan(changes, state, client).applied), n)
        self.assertEqual([c.address for c in plan({}, state, client)], names)


class Part6Apply(unittest.TestCase):
    def test_example_partial_failure(self):
        desired = {"net": spec("net"), "db": spec("db", ["net"]), "app": spec("app", ["db"]),
                   "log": spec("log")}
        state, client = {}, FakeClient(broken={("create", "db")})
        report = apply_plan(plan(desired, state, client), state, client)
        self.assertEqual(report, ApplyReport(["log", "net"], {"db": "create db"}, ["app"]))
        self.assertEqual(set(state), {"log", "net"})
        client.broken.clear()
        self.assertEqual(steps(plan(desired, state, client)), [(C, "db"), (C, "app")])

    def test_failed_delete_protects_what_it_uses(self):
        state = {"disk": bind("d"), "vm": bind("v", ["disk"]), "x": bind("x")}
        client = FakeClient({"d": {}, "v": {}, "x": {}}, {("delete", "v")})
        report = apply_plan(plan({}, state, client), state, client)
        self.assertEqual(report, ApplyReport(["x"], {"vm": "delete v"}, ["disk"]))
        self.assertEqual(set(client.live), {"d", "v"})
        self.assertEqual(set(state), {"disk", "vm"})

    def test_failed_update_protects_the_old_dependency(self):
        desired = {"vm": spec("vm", size="2")}
        start = {"vm": bind("v", ["disk"]), "disk": bind("d")}
        client = FakeClient({"v": {"name": "vm", "size": "1"}, "d": {}}, {("update", "v")})
        state = dict(start)
        report = apply_plan(plan(desired, state, client), state, client)
        self.assertEqual(report, ApplyReport([], {"vm": "update v"}, ["disk"]))
        self.assertEqual(state, start)
        client.broken.clear()
        report = apply_plan(plan(desired, state, client), state, client)
        self.assertEqual(report.applied, ["vm", "disk"])
        self.assertEqual(state, {"vm": bind("v")})
        self.assertEqual(set(client.live), {"v"})

    def test_dependency_only_update_makes_no_remote_call(self):
        desired = {"a": spec("a", ["b"]), "b": spec("b")}
        state = {"a": bind("1"), "b": bind("2")}
        client = FakeClient({"1": {"name": "a"}, "2": {"name": "b"}})
        report = apply_plan(plan(desired, state, client), state, client)
        self.assertEqual(report.applied, ["a"])
        self.assertEqual(client.ops("create", "update", "delete"), [])
        self.assertEqual(state["a"], bind("1", ["b"]))

    def test_deleting_an_already_missing_resource_drops_the_binding(self):
        state = {"a": bind("gone")}
        client = FakeClient()
        apply_plan(plan({}, state, client), state, client)
        self.assertEqual(state, {})

    def test_delete_ignores_a_link_to_itself(self):
        state = {"a": bind("r", ["a"])}
        report = apply_plan([Change(D, "a", None, "r")], state, FakeClient({"r": {}}))
        self.assertEqual((report.applied, state), (["a"], {}))

    def test_stale_or_malformed_plan_makes_no_remote_call(self):
        state = {"a": bind("r")}
        first = Change(C, "n", spec("n"))
        for bad in (Change(D, "a", None, "old"), Change(D, "q", None, "r"), Change(C, "a", spec("a")),
                    Change(U, "a", spec("a"), "old", {"k": "v"}), Change(U, "a", None, "r"),
                    Change(D, "n"), Change(D, "q"), Change(U, "q", spec("q"))):
            client = FakeClient({"r": {}})
            with self.assertRaises(ValueError):
                apply_plan([first, bad], state, client)
            self.assertEqual(client.log, [])

    def test_failed_recreate_keeps_the_old_dependency(self):
        # vm is gone and its new version no longer uses disk, but the create fails.
        start = {"vm": bind("gone", ["disk", "disk"]), "disk": bind("d")}
        state, client = dict(start), FakeClient({"d": {}}, {("create", "vm")})
        report = apply_plan(plan({"vm": spec("vm")}, state, client), state, client)
        self.assertEqual(report, ApplyReport([], {"vm": "create vm"}, ["disk"]))
        self.assertEqual((state, set(client.live)), (start, {"d"}))

    def test_skip_passes_down_a_long_chain(self):
        n = 3000
        names = [f"r{i:04d}" for i in range(n)]
        desired = {a: spec(a, names[i - 1:i] if i else ()) for i, a in enumerate(names)}
        state, client = {}, FakeClient(broken={("create", names[0])})
        report = apply_plan(plan(desired, state, client), state, client)
        self.assertEqual((report.applied, list(report.failed)), ([], names[:1]))
        self.assertEqual((report.skipped, state), (names[1:], {}))

    def test_unexpected_error_propagates(self):
        class Buggy(FakeClient):
            def create(self, spec):
                raise TypeError("a bug, not a remote failure")
        with self.assertRaises(TypeError):
            apply_plan([Change(C, "a", spec("a"))], {}, Buggy())


def random_world(rng):
    """Desired config, recorded state and live resources over at most six addresses."""
    names = rng.sample("abcdef", rng.randint(0, 6))
    # Two shuffles give the desired and the recorded side different acyclic graphs.
    kept = [a for a in names if rng.random() < 0.7]
    recorded = [a for a in names if rng.random() < 0.7]
    rng.shuffle(recorded)
    desired = {a: spec(a, [b for b in kept[:i] if rng.random() < 0.4], size=rng.choice("12"))
               for i, a in enumerate(kept)}
    state = {a: bind("r-" + a, [b for b in recorded[:i] if rng.random() < 0.4])
             for i, a in enumerate(recorded)}
    live = {"r-" + a: {"name": a, "size": rng.choice("12")} for a in recorded if rng.random() < 0.75}
    return desired, state, live


def first_valid_order(nodes, before):
    """Try the permutations in ascending order and return the first one that is valid."""
    for order in itertools.permutations(sorted(nodes)):
        place = {a: i for i, a in enumerate(order)}
        if all(place[b] < place[a] for a in nodes for b in before(a) if b in place):
            return list(order)
    raise AssertionError("no valid order")


class Randomized(unittest.TestCase):
    def test_plans_match_brute_force(self):
        rng = random.Random(8)
        for _ in range(400):
            desired, state, live = random_world(rng)

            def action(a):
                if a not in desired:
                    return D
                if a not in state or state[a].remote_id not in live:
                    return C
                same = (live[state[a].remote_id]["size"] == desired[a].attributes["size"]
                        and sorted(desired[a].depends_on) == sorted(state[a].depends_on))
                return None if same else U

            everything = sorted(set(desired) | set(state))
            by_action = {x: [a for a in everything if action(a) is x] for x in (C, U, D)}
            client = FakeClient(live)
            self.assertEqual(steps(plan_creates(desired, state, client)), [(C, a) for a in by_action[C]])
            self.assertEqual(steps(plan_updates(desired, state, client)), [(U, a) for a in by_action[U]])
            self.assertEqual(steps(plan_deletes(desired, state)), [(D, a) for a in by_action[D]])

            keep = first_valid_order(desired, lambda a: desired[a].depends_on)
            gone = first_valid_order(by_action[D],
                                     lambda a: [b for b in by_action[D] if a in state[b].depends_on])
            client = FakeClient(live)
            self.assertEqual(steps(plan(desired, state, client)),
                             [(action(a), a) for a in keep + gone if action(a)])
            self.assertEqual(sorted(client.log),
                             sorted(("read", state[a].remote_id) for a in desired if a in state))

    def test_failures_are_contained_and_the_next_run_converges(self):
        rng = random.Random(80)
        for _ in range(1500):
            desired, state, live = random_world(rng)
            before = dict(state)
            broken = {("create", a) for a in desired if rng.random() < 0.25}
            broken |= {(op, "r-" + a) for a in state for op in ("update", "delete") if rng.random() < 0.25}
            client = FakeClient(live, broken)
            changes = plan(desired, state, client)
            report = apply_plan(changes, state, client)

            # Work out each result from its definition, by recursion on the dependencies.
            by_address = {c.address: c for c in changes}

            def breaks(c):
                if c.action is C:
                    return ("create", c.address) in broken
                if c.action is U:
                    return bool(c.changed) and ("update", c.remote_id) in broken
                return ("delete", c.remote_id) in broken

            def result(a):
                c = by_address.get(a)
                if c is None:
                    return "unchanged"
                if c.action is D:
                    waits_for = [b for b in before if a in before[b].depends_on]
                else:
                    waits_for = c.spec.depends_on
                if any(result(b) in ("failed", "skipped") for b in waits_for):
                    return "skipped"
                return "failed" if breaks(c) else "applied"

            order = [c.address for c in changes]
            self.assertEqual(report.applied, [a for a in order if result(a) == "applied"])
            self.assertEqual(list(report.failed), [a for a in order if result(a) == "failed"])
            self.assertEqual(report.skipped, [a for a in order if result(a) == "skipped"])
            for a in list(report.failed) + report.skipped:
                self.assertEqual(state.get(a), before.get(a))

            client.broken.clear()
            second = apply_plan(plan(desired, state, client), state, client)
            self.assertEqual((second.failed, second.skipped), ({}, []))
            self.assertEqual(plan(desired, state, client), [])
            self.assertEqual({a: client.live[b.remote_id] for a, b in state.items()},
                             {a: dict(s.attributes) for a, s in desired.items()})
            self.assertEqual(len(client.live), len(desired))


if __name__ == "__main__":
    unittest.main()
