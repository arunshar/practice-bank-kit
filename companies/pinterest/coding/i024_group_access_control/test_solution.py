"""Tests for i024: access control over a group hierarchy."""

import random
import unittest

from solution import DENY_WINS, LATEST, NEAREST, AccessControl, DenyAccessControl


def small_tree():
    return {
        "world": None,
        "country/us": "world",
        "country/fr": "world",
        "city/sf": "country/us",
        "city/nyc": "country/us",
        "city/paris": "country/fr",
    }


def random_tree(rng, size):
    """Build a random tree whose dictionary order is shuffled."""
    items = [("g0", None)]
    items += [(f"g{i}", f"g{rng.randrange(i)}") for i in range(1, size)]
    rng.shuffle(items)
    return dict(items)


def subtree(parents, top):
    """Return every group at or below top by repeated scanning."""
    found = {top}
    grew = True
    while grew:
        grew = False
        for group, parent in parents.items():
            if parent in found and group not in found:
                found.add(group)
                grew = True
    return found


def distance_up(parents, low, high):
    """Return the number of links from low up to high."""
    steps = 0
    while low != high:
        low = parents[low]
        steps += 1
    return steps


BAD_NAMES = ("", None, 7, ["world"], ("world",))
BAD_TREES = (
    {},
    {"a": None, "b": None},
    {"a": "b", "b": "a"},
    {"root": None, "a": "a"},
    {"root": None, "a": "b", "b": "c", "c": "a", "d": "a"},
    {"root": None, "a": "missing"},
    {"root": None, "": "root"},
    {"root": None, "a": ""},
    {"root": None, 5: "root"},
    {"root": None, "a": 5},
    None,
    5,
    [("root", None)],
)


class ExampleTests(unittest.TestCase):
    def setUp(self):
        self.acl = AccessControl(small_tree())

    def test_example_1_from_source(self):
        self.acl.grant_access("adv1", "country/us")
        self.assertIs(self.acl.check_access("adv1", "city/sf"), True)

    def test_example_2_scope_of_a_grant(self):
        self.acl.grant_access("adv1", "country/us")
        self.assertIs(self.acl.check_access("adv1", "country/us"), True)
        self.assertIs(self.acl.check_access("adv1", "world"), False)
        self.assertIs(self.acl.check_access("adv1", "city/paris"), False)
        self.assertIs(self.acl.check_access("adv2", "city/sf"), False)

    def test_example_3_lower_grant_survives(self):
        self.acl.grant_access("adv1", "country/us")
        self.acl.grant_access("adv1", "city/sf")
        self.acl.revoke_access("adv1", "country/us")
        self.assertTrue(self.acl.check_access("adv1", "city/sf"))
        self.assertFalse(self.acl.check_access("adv1", "city/nyc"))

    def test_example_4_revoke_below_a_grant(self):
        self.acl.grant_access("adv1", "country/us")
        self.acl.revoke_access("adv1", "city/sf")
        self.assertTrue(self.acl.check_access("adv1", "city/sf"))


class AccessControlTests(unittest.TestCase):
    def setUp(self):
        self.acl = AccessControl(small_tree())

    def test_root_grant_covers_every_group(self):
        self.acl.grant_access("a", "world")
        for group in small_tree():
            self.assertTrue(self.acl.check_access("a", group), group)

    def test_leaf_grant_does_not_reach_siblings_or_parent(self):
        self.acl.grant_access("a", "city/sf")
        allowed = {g for g in small_tree() if self.acl.check_access("a", g)}
        self.assertEqual(allowed, {"city/sf"})

    def test_revoke_restores_no_access(self):
        self.acl.grant_access("a", "country/us")
        self.acl.revoke_access("a", "country/us")
        for group in small_tree():
            self.assertFalse(self.acl.check_access("a", group), group)

    def test_higher_grant_survives_lower_revoke(self):
        self.acl.grant_access("a", "world")
        self.acl.grant_access("a", "country/us")
        self.acl.revoke_access("a", "country/us")
        self.assertTrue(self.acl.check_access("a", "city/sf"))

    def test_repeated_grant_needs_one_revoke(self):
        self.acl.grant_access("a", "city/sf")
        self.acl.grant_access("a", "city/sf")
        self.acl.revoke_access("a", "city/sf")
        self.assertFalse(self.acl.check_access("a", "city/sf"))

    def test_revoke_without_any_grant_is_harmless(self):
        self.assertIsNone(self.acl.revoke_access("a", "world"))
        self.acl.grant_access("b", "world")
        self.acl.revoke_access("a", "world")
        self.assertTrue(self.acl.check_access("b", "world"))
        self.assertEqual(self.acl.list_entities("world"), {"b"})

    def test_revoke_affects_one_entity(self):
        self.acl.grant_access("a", "country/us")
        self.acl.grant_access("b", "country/us")
        self.acl.revoke_access("a", "country/us")
        self.assertFalse(self.acl.check_access("a", "city/sf"))
        self.assertTrue(self.acl.check_access("b", "city/sf"))

    def test_grant_again_after_revoke(self):
        self.acl.grant_access("a", "city/sf")
        self.acl.revoke_access("a", "city/sf")
        self.acl.grant_access("a", "city/sf")
        self.assertTrue(self.acl.check_access("a", "city/sf"))
        self.assertEqual(self.acl.list_entities("city/sf"), {"a"})

    def test_names_are_case_sensitive(self):
        self.acl.grant_access("Adv", "world")
        self.assertFalse(self.acl.check_access("adv", "world"))
        with self.assertRaises(ValueError):
            self.acl.check_access("Adv", "World")

    def test_list_entities_direct_and_inherited(self):
        self.acl.grant_access("a", "world")
        self.acl.grant_access("b", "country/us")
        self.acl.grant_access("c", "city/sf")
        self.acl.grant_access("d", "city/paris")
        self.assertEqual(self.acl.list_entities("city/sf"), {"a", "b", "c"})
        self.assertEqual(self.acl.list_entities("country/us"), {"a", "b"})
        self.assertEqual(self.acl.list_entities("city/sf", direct_only=True), {"c"})
        self.assertEqual(self.acl.list_entities("city/nyc", direct_only=True), set())

    def test_list_entities_returns_a_new_set(self):
        self.acl.grant_access("a", "world")
        for direct_only in (False, True):
            self.acl.list_entities("world", direct_only).add("intruder")
            self.assertEqual(self.acl.list_entities("world", direct_only), {"a"})

    def test_bad_entity_and_group(self):
        for name in BAD_NAMES:
            for method in ("grant_access", "revoke_access", "check_access"):
                with self.subTest(method=method, name=name):
                    with self.assertRaises(ValueError):
                        getattr(self.acl, method)(name, "world")
                    with self.assertRaises(ValueError):
                        getattr(self.acl, method)("a", name)
            with self.assertRaises(ValueError):
                self.acl.list_entities(name)

    def test_unknown_group(self):
        for method in ("grant_access", "revoke_access", "check_access"):
            with self.subTest(method=method), self.assertRaises(ValueError):
                getattr(self.acl, method)("a", "city/atlantis")
        for direct_only in (False, True):
            with self.assertRaises(ValueError):
                self.acl.list_entities("city/atlantis", direct_only)

    def test_failed_grant_leaves_no_trace(self):
        with self.assertRaises(ValueError):
            self.acl.grant_access("a", "city/atlantis")
        for group in small_tree():
            self.assertEqual(self.acl.list_entities(group), set())

    def test_bad_trees(self):
        for parents in BAD_TREES:
            with self.subTest(parents=parents):
                with self.assertRaises(ValueError):
                    AccessControl(parents)
                with self.assertRaises(ValueError):
                    DenyAccessControl(parents, NEAREST)

    def test_single_group_tree(self):
        acl = AccessControl({"only": None})
        self.assertFalse(acl.check_access("a", "only"))
        acl.grant_access("a", "only")
        self.assertTrue(acl.check_access("a", "only"))

    def test_tree_is_copied(self):
        parents = small_tree()
        acl = AccessControl(parents)
        acl.grant_access("a", "country/us")
        parents["city/sf"] = "country/fr"
        self.assertTrue(acl.check_access("a", "city/sf"))

    def test_very_deep_tree(self):
        depth = 50_000
        parents = {"n0": None}
        parents.update({f"n{i}": f"n{i - 1}" for i in range(1, depth)})
        acl = AccessControl(parents)
        acl.grant_access("a", "n0")
        self.assertTrue(acl.check_access("a", f"n{depth - 1}"))
        self.assertEqual(acl.list_entities(f"n{depth - 1}"), {"a"})

    def test_many_writes_at_the_root_of_a_wide_tree(self):
        # Work that touches every group on each write would need 2 billion steps.
        parents = {"root": None}
        parents.update({f"c{i}": "root" for i in range(50_000)})
        acl = AccessControl(parents)
        for _ in range(20_000):
            acl.grant_access("a", "root")
            acl.revoke_access("a", "root")
        self.assertFalse(acl.check_access("a", "c49999"))

    def test_random_against_brute_force(self):
        rng = random.Random(24)
        for _ in range(60):
            parents = random_tree(rng, rng.randint(1, 12))
            groups = sorted(parents)
            entities = ["a", "b", "c"]
            below = {g: subtree(parents, g) for g in groups}
            acl = AccessControl(parents)
            grants = set()
            for _ in range(40):
                pair = (rng.choice(entities), rng.choice(groups))
                if rng.random() < 0.5:
                    acl.grant_access(*pair)
                    grants.add(pair)
                else:
                    acl.revoke_access(*pair)
                    grants.discard(pair)
                for group in groups:
                    want = {e for e, g in grants if group in below[g]}
                    got = {e for e in entities if acl.check_access(e, group)}
                    self.assertEqual(got, want)
                    self.assertEqual(acl.list_entities(group), want)
                    direct = {e for e, g in grants if g == group}
                    self.assertEqual(acl.list_entities(group, True), direct)


class DenyAccessControlTests(unittest.TestCase):
    def test_example_of_the_three_rules(self):
        for rule, want in ((NEAREST, False), (LATEST, True), (DENY_WINS, False)):
            with self.subTest(rule=rule):
                acl = DenyAccessControl(small_tree(), rule)
                acl.grant_access("adv1", "country/us")
                acl.deny_access("adv1", "city/sf")
                acl.grant_access("adv1", "world")
                self.assertIs(acl.check_access("adv1", "city/sf"), want)
                self.assertIs(acl.check_access("adv1", "city/nyc"), True)

    def test_lower_grant_under_a_later_denial(self):
        for rule, want in ((NEAREST, True), (LATEST, False), (DENY_WINS, False)):
            with self.subTest(rule=rule):
                acl = DenyAccessControl(small_tree(), rule)
                acl.grant_access("a", "city/sf")
                acl.deny_access("a", "world")
                self.assertIs(acl.check_access("a", "city/sf"), want)
                self.assertIs(acl.check_access("a", "city/nyc"), False)

    def test_same_group_later_call_replaces(self):
        for rule in (NEAREST, LATEST, DENY_WINS):
            with self.subTest(rule=rule):
                acl = DenyAccessControl(small_tree(), rule)
                acl.deny_access("a", "country/us")
                acl.grant_access("a", "country/us")
                self.assertTrue(acl.check_access("a", "city/sf"))
                acl.deny_access("a", "country/us")
                self.assertFalse(acl.check_access("a", "city/sf"))

    def test_repeated_call_becomes_the_latest(self):
        acl = DenyAccessControl(small_tree(), LATEST)
        acl.grant_access("a", "world")
        acl.deny_access("a", "country/us")
        self.assertFalse(acl.check_access("a", "city/sf"))
        acl.grant_access("a", "world")
        self.assertTrue(acl.check_access("a", "city/sf"))

    def test_default_is_no_access_and_entities_are_separate(self):
        for rule in (NEAREST, LATEST, DENY_WINS):
            with self.subTest(rule=rule):
                acl = DenyAccessControl(small_tree(), rule)
                self.assertIs(acl.check_access("a", "city/sf"), False)
                acl.grant_access("a", "world")
                acl.deny_access("b", "world")
                self.assertTrue(acl.check_access("a", "city/sf"))
                self.assertFalse(acl.check_access("b", "city/sf"))

    def test_default_rule_is_nearest(self):
        acl = DenyAccessControl(small_tree())
        acl.deny_access("a", "country/us")
        acl.grant_access("a", "city/sf")
        acl.deny_access("a", "world")
        self.assertTrue(acl.check_access("a", "city/sf"))

    def test_bad_input(self):
        for rule in ("", "closest", None, 1):
            with self.subTest(rule=rule), self.assertRaises(ValueError):
                DenyAccessControl(small_tree(), rule)
        acl = DenyAccessControl(small_tree(), NEAREST)
        for method in ("grant_access", "deny_access", "check_access"):
            for name in BAD_NAMES:
                with self.subTest(method=method, name=name):
                    with self.assertRaises(ValueError):
                        getattr(acl, method)(name, "world")
                    with self.assertRaises(ValueError):
                        getattr(acl, method)("a", name)
            with self.assertRaises(ValueError):
                getattr(acl, method)("a", "city/atlantis")

    def test_names_shared_by_an_entity_and_a_group(self):
        acl = DenyAccessControl(small_tree(), DENY_WINS)
        acl.grant_access("world", "world")
        acl.deny_access("city/sf", "world")
        self.assertTrue(acl.check_access("world", "city/sf"))
        self.assertFalse(acl.check_access("city/sf", "city/sf"))

    def test_denials_on_deep_and_wide_trees(self):
        depth = 20_000
        deep = {"n0": None}
        deep.update({f"n{i}": f"n{i - 1}" for i in range(1, depth)})
        wide = {"root": None}
        wide.update({f"c{i}": "root" for i in range(50_000)})
        for rule in (NEAREST, LATEST, DENY_WINS):
            with self.subTest(rule=rule):
                acl = DenyAccessControl(deep, rule)
                acl.grant_access("a", "n0")
                self.assertTrue(acl.check_access("a", f"n{depth - 1}"))
                acl.deny_access("a", "n1")
                self.assertFalse(acl.check_access("a", f"n{depth - 1}"))
                self.assertTrue(acl.check_access("a", "n0"))
                # Writes that touched every group would need a billion steps.
                acl = DenyAccessControl(wide, rule)
                for _ in range(10_000):
                    acl.grant_access("a", "root")
                    acl.deny_access("a", "root")
                self.assertFalse(acl.check_access("a", "c49999"))

    def test_random_against_call_log(self):
        rng = random.Random(2024)
        for _ in range(90):
            parents = random_tree(rng, rng.randint(1, 12))
            groups = sorted(parents)
            below = {g: subtree(parents, g) for g in groups}
            acls = {r: DenyAccessControl(parents, r) for r in (NEAREST, LATEST, DENY_WINS)}
            # For LATEST, the brute force writes the answer into every covered group.
            pushed = {}
            log = {}
            for _ in range(30):
                entity, group = rng.choice("ab"), rng.choice(groups)
                allowed = rng.random() < 0.5
                for acl in acls.values():
                    (acl.grant_access if allowed else acl.deny_access)(entity, group)
                log[entity, group] = allowed
                for covered in below[group]:
                    pushed[entity, covered] = allowed
                for who in "ab":
                    for target in groups:
                        cover = [
                            (distance_up(parents, target, g), ok)
                            for (e, g), ok in log.items()
                            if e == who and target in below[g]
                        ]
                        want = {
                            NEAREST: min(cover)[1] if cover else False,
                            LATEST: pushed.get((who, target), False),
                            DENY_WINS: bool(cover) and all(ok for _, ok in cover),
                        }
                        got = {r: acl.check_access(who, target) for r, acl in acls.items()}
                        self.assertEqual(got, want)


if __name__ == "__main__":
    unittest.main()
