"""Tests for r013: resource access control with roles."""

import random
import unittest

from solution import AccessControl, DenyAccessControl, FolderAccessControl


def small_office(cls):
    """Two documents, an editor role and a viewer role, as in Example 1."""
    ac = cls()
    for name in ("budget", "handbook"):
        ac.add_resource(name)
    for role in ("editor", "viewer"):
        ac.create_role(role)
    ac.grant("editor", "read", "budget")
    ac.grant("editor", "write", "budget")
    ac.grant("viewer", "read", "budget")
    ac.assign_role("ana", "editor")
    ac.assign_role("bo", "viewer")
    return ac


def folder_tree(cls):
    """The tree of Example 3 with one role and one user."""
    ac = cls()
    ac.add_resource("finance")
    ac.add_resource("payroll", "finance")
    ac.add_resource("june.csv", "payroll")
    ac.add_resource("notes.txt", "finance")
    ac.add_resource("legal")
    ac.create_role("auditor")
    ac.assign_role("cy", "auditor")
    return ac


class BaseTests(unittest.TestCase):
    """The base rules. The subclasses below rerun them on every class."""

    cls = AccessControl

    def test_example_1_roles(self):
        ac = small_office(self.cls)
        self.assertIs(ac.is_allowed("ana", "write", "budget"), True)
        self.assertIs(ac.is_allowed("bo", "read", "budget"), True)
        self.assertIs(ac.is_allowed("bo", "write", "budget"), False)
        self.assertIs(ac.is_allowed("ana", "delete", "budget"), False)
        self.assertIs(ac.is_allowed("ana", "read", "handbook"), False)
        self.assertIs(ac.is_allowed("dee", "read", "budget"), False)

    def test_example_2_two_roles_overlap(self):
        ac = small_office(self.cls)
        ac.assign_role("ana", "viewer")
        ac.revoke("editor", "read", "budget")
        self.assertTrue(ac.is_allowed("ana", "read", "budget"))
        ac.unassign_role("ana", "viewer")
        self.assertFalse(ac.is_allowed("ana", "read", "budget"))
        self.assertTrue(ac.is_allowed("ana", "write", "budget"))

    def test_grant_after_assignment_reaches_current_users(self):
        ac = small_office(self.cls)
        ac.grant("viewer", "delete", "handbook")
        self.assertTrue(ac.is_allowed("bo", "delete", "handbook"))

    def test_repeated_calls_and_missing_facts_change_nothing(self):
        ac = small_office(self.cls)
        ac.grant("viewer", "read", "budget")
        ac.assign_role("bo", "viewer")
        ac.revoke("viewer", "write", "budget")
        ac.unassign_role("bo", "editor")
        ac.unassign_role("stranger", "editor")
        self.assertTrue(ac.is_allowed("bo", "read", "budget"))
        ac.revoke("viewer", "read", "budget")
        self.assertFalse(ac.is_allowed("bo", "read", "budget"))
        ac.grant("viewer", "read", "budget")
        ac.unassign_role("bo", "viewer")
        self.assertFalse(ac.is_allowed("bo", "read", "budget"))

    def test_listings(self):
        ac = small_office(self.cls)
        self.assertEqual(ac.allowed_operations("ana", "budget"), {"read", "write"})
        self.assertEqual(ac.allowed_operations("ana", "handbook"), set())
        self.assertEqual(ac.allowed_operations("dee", "budget"), set())
        self.assertEqual(ac.users_with_access("read", "budget"), {"ana", "bo"})
        self.assertEqual(ac.users_with_access("write", "budget"), {"ana"})
        self.assertEqual(ac.users_with_access("delete", "budget"), set())

    def test_listings_are_copies(self):
        ac = small_office(self.cls)
        ac.users_with_access("write", "budget").add("bo")
        ac.allowed_operations("bo", "budget").add("write")
        self.assertFalse(ac.is_allowed("bo", "write", "budget"))
        self.assertEqual(ac.users_with_access("write", "budget"), {"ana"})

    def test_delete_role_and_reuse_its_name(self):
        ac = small_office(self.cls)
        ac.delete_role("editor")
        self.assertFalse(ac.is_allowed("ana", "write", "budget"))
        with self.assertRaises(ValueError):
            ac.grant("editor", "read", "budget")
        ac.create_role("editor")
        ac.grant("editor", "delete", "budget")
        self.assertFalse(ac.is_allowed("ana", "delete", "budget"))
        ac.assign_role("ana", "editor")
        self.assertEqual(ac.allowed_operations("ana", "budget"), {"delete"})

    def test_remove_resource_and_reuse_its_name(self):
        ac = small_office(self.cls)
        ac.remove_resource("budget")
        with self.assertRaises(ValueError):
            ac.is_allowed("ana", "read", "budget")
        ac.add_resource("budget")
        self.assertEqual(ac.allowed_operations("ana", "budget"), set())
        ac.remove_resource("budget")
        ac.delete_role("editor")  # must not trip over the removed resource
        self.assertFalse(ac.is_allowed("ana", "read", "handbook"))

    def test_revoke_leaves_the_other_operations_and_roles(self):
        ac = small_office(self.cls)
        ac.revoke("editor", "read", "budget")
        self.assertEqual(ac.allowed_operations("ana", "budget"), {"write"})
        self.assertEqual(ac.users_with_access("read", "budget"), {"bo"})
        ac.delete_role("viewer")
        self.assertEqual(ac.users_with_access("read", "budget"), set())
        self.assertEqual(ac.allowed_operations("ana", "budget"), {"write"})

    def test_one_shared_role_among_many(self):
        # First the user has more roles than the resource, and then the reverse.
        for user_roles, resource_roles in ((50, 1), (1, 50), (50, 50)):
            ac = self.cls()
            ac.add_resource("doc")
            for i in range(100):
                ac.create_role(f"r{i}")
            for i in range(user_roles):
                ac.assign_role("u", f"r{i}")
            for i in range(resource_roles):
                ac.grant(f"r{99 - i}", "read", "doc")
            self.assertFalse(ac.is_allowed("u", "read", "doc"))
            ac.assign_role("u", "r99")
            self.assertTrue(ac.is_allowed("u", "read", "doc"))

    def test_custom_operations(self):
        ac = self.cls(["share"])
        ac.add_resource("doc")
        ac.create_role("owner")
        ac.assign_role("ana", "owner")
        ac.grant("owner", "share", "doc")
        self.assertTrue(ac.is_allowed("ana", "share", "doc"))
        with self.assertRaises(ValueError):
            ac.is_allowed("ana", "read", "doc")

    def test_names_are_case_sensitive_and_kinds_are_separate(self):
        ac = small_office(self.cls)
        self.assertFalse(ac.is_allowed("Ana", "write", "budget"))
        with self.assertRaises(ValueError):
            ac.is_allowed("ana", "Write", "budget")
        ac.add_resource("editor")  # a resource may share a name with a role
        self.assertFalse(ac.is_allowed("editor", "write", "budget"))

    def test_bad_operations(self):
        for bad in ([], "read", [""], ["read", 3], [None]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.cls(bad)

    def test_duplicates_raise(self):
        ac = small_office(self.cls)
        with self.assertRaises(ValueError):
            ac.create_role("editor")
        with self.assertRaises(ValueError):
            ac.add_resource("budget")
        self.assertTrue(ac.is_allowed("ana", "write", "budget"))

    def test_unknown_and_malformed_names_raise(self):
        ac = small_office(self.cls)
        for bad in ("nope", "", None, 0, -1, ["read"]):
            calls = [
                (ac.grant, (bad, "read", "budget")),
                (ac.grant, ("editor", bad, "budget")),
                (ac.grant, ("editor", "read", bad)),
                (ac.revoke, (bad, "read", "budget")),
                (ac.revoke, ("editor", bad, "budget")),
                (ac.revoke, ("editor", "read", bad)),
                (ac.is_allowed, ("ana", bad, "budget")),
                (ac.is_allowed, ("ana", "read", bad)),
                (ac.is_allowed, ("stranger", bad, "budget")),
                (ac.is_allowed, ("stranger", "read", bad)),
                (ac.assign_role, ("ana", bad)),
                (ac.unassign_role, ("ana", bad)),
                (ac.delete_role, (bad,)),
                (ac.remove_resource, (bad,)),
                (ac.allowed_operations, ("ana", bad)),
                (ac.users_with_access, (bad, "budget")),
                (ac.users_with_access, ("read", bad)),
            ]
            if bad != "nope":
                calls += [
                    (ac.assign_role, (bad, "editor")),
                    (ac.unassign_role, (bad, "editor")),
                    (ac.is_allowed, (bad, "read", "budget")),
                    (ac.allowed_operations, (bad, "budget")),
                    (ac.create_role, (bad,)),
                    (ac.add_resource, (bad,)),
                ]
            for method, args in calls:
                with self.subTest(method=method.__name__, args=args):
                    with self.assertRaises(ValueError):
                        method(*args)


class FolderTests(BaseTests):
    """The base rules again, plus inheritance from folders."""

    cls = FolderAccessControl

    def test_example_3_folder_covers_contents(self):
        ac = folder_tree(self.cls)
        ac.grant("auditor", "read", "finance")
        for name in ("finance", "payroll", "june.csv", "notes.txt"):
            self.assertTrue(ac.is_allowed("cy", "read", name), name)
        self.assertFalse(ac.is_allowed("cy", "read", "legal"))
        self.assertFalse(ac.is_allowed("cy", "write", "june.csv"))
        ac.add_resource("july.csv", "payroll")
        self.assertTrue(ac.is_allowed("cy", "read", "july.csv"))

    def test_grant_does_not_reach_parent_or_sibling(self):
        ac = folder_tree(self.cls)
        ac.grant("auditor", "read", "payroll")
        self.assertTrue(ac.is_allowed("cy", "read", "june.csv"))
        self.assertFalse(ac.is_allowed("cy", "read", "finance"))
        self.assertFalse(ac.is_allowed("cy", "read", "notes.txt"))

    def test_revoke_is_exact(self):
        ac = folder_tree(self.cls)
        ac.grant("auditor", "read", "finance")
        ac.revoke("auditor", "read", "june.csv")
        self.assertTrue(ac.is_allowed("cy", "read", "june.csv"))
        ac.grant("auditor", "read", "june.csv")
        ac.revoke("auditor", "read", "finance")
        self.assertTrue(ac.is_allowed("cy", "read", "june.csv"))
        self.assertFalse(ac.is_allowed("cy", "read", "payroll"))

    def test_listings_include_inherited_access(self):
        ac = folder_tree(self.cls)
        ac.create_role("clerk")
        ac.assign_role("di", "clerk")
        ac.grant("auditor", "read", "finance")
        ac.grant("clerk", "read", "june.csv")
        ac.grant("auditor", "write", "june.csv")
        self.assertEqual(ac.users_with_access("read", "june.csv"), {"cy", "di"})
        self.assertEqual(ac.users_with_access("read", "payroll"), {"cy"})
        self.assertEqual(ac.allowed_operations("cy", "june.csv"), {"read", "write"})

    def test_move(self):
        ac = folder_tree(self.cls)
        ac.grant("auditor", "read", "finance")
        ac.grant("auditor", "write", "june.csv")
        ac.move_resource("payroll", "legal")
        self.assertFalse(ac.is_allowed("cy", "read", "june.csv"))
        self.assertTrue(ac.is_allowed("cy", "write", "june.csv"))
        ac.move_resource("payroll", "finance")
        self.assertTrue(ac.is_allowed("cy", "read", "june.csv"))
        ac.move_resource("payroll", None)
        self.assertFalse(ac.is_allowed("cy", "read", "june.csv"))
        ac.move_resource("payroll", None)  # already at the top level
        ac.remove_resource("finance")  # payroll is no longer inside it
        self.assertTrue(ac.is_allowed("cy", "write", "june.csv"))

    def test_move_rejects_a_cycle_and_unknown_names(self):
        ac = folder_tree(self.cls)
        ac.grant("auditor", "read", "finance")
        for args in (
            ("finance", "finance"),
            ("finance", "payroll"),
            ("finance", "june.csv"),
            ("nope", None),
            ("finance", "nope"),
            ("finance", ""),
        ):
            with self.subTest(args=args), self.assertRaises(ValueError):
                ac.move_resource(*args)
        self.assertTrue(ac.is_allowed("cy", "read", "june.csv"))

    def test_remove_folder_removes_contents(self):
        ac = folder_tree(self.cls)
        ac.grant("auditor", "read", "june.csv")
        ac.remove_resource("payroll")
        with self.assertRaises(ValueError):
            ac.is_allowed("cy", "read", "june.csv")
        ac.add_resource("june.csv", "finance")
        self.assertFalse(ac.is_allowed("cy", "read", "june.csv"))
        ac.remove_resource("finance")
        with self.assertRaises(ValueError):
            ac.is_allowed("cy", "read", "notes.txt")
        self.assertFalse(ac.is_allowed("cy", "read", "legal"))

    def test_role_survives_the_removal_of_a_folder_with_its_rules(self):
        ac = folder_tree(self.cls)
        for name in ("finance", "june.csv", "legal"):
            ac.grant("auditor", "read", name)
        ac.remove_resource("finance")
        self.assertEqual(ac.users_with_access("read", "legal"), {"cy"})
        ac.delete_role("auditor")  # must skip the rules that are already gone
        self.assertFalse(ac.is_allowed("cy", "read", "legal"))

    def test_failed_add_leaves_no_trace(self):
        ac = folder_tree(self.cls)
        with self.assertRaises(ValueError):
            ac.add_resource("new", "nope")
        ac.add_resource("new", "legal")
        with self.assertRaises(ValueError):
            ac.add_resource("june.csv", "legal")  # the name is taken
        ac.grant("auditor", "read", "legal")
        self.assertFalse(ac.is_allowed("cy", "read", "june.csv"))
        self.assertTrue(ac.is_allowed("cy", "read", "new"))
        with self.assertRaises(ValueError):
            ac.add_resource("other", "")

    def test_deep_nesting(self):
        ac = self.cls()
        depth = 5000
        ac.add_resource("f0")
        for i in range(1, depth):
            ac.add_resource(f"f{i}", f"f{i - 1}")
        ac.create_role("r")
        ac.assign_role("u", "r")
        ac.grant("r", "read", "f0")
        self.assertTrue(ac.is_allowed("u", "read", f"f{depth - 1}"))
        ac.remove_resource("f0")
        with self.assertRaises(ValueError):
            ac.is_allowed("u", "read", f"f{depth - 1}")


class DenyTests(FolderTests):
    """Without denials the class behaves as before. Then the denial rules."""

    cls = DenyAccessControl

    def test_example_4_closest_rule_decides(self):
        ac = folder_tree(self.cls)
        ac.grant("auditor", "read", "finance")
        ac.deny("auditor", "read", "payroll")
        self.assertTrue(ac.is_allowed("cy", "read", "notes.txt"))
        self.assertFalse(ac.is_allowed("cy", "read", "payroll"))
        self.assertFalse(ac.is_allowed("cy", "read", "june.csv"))
        ac.grant("auditor", "read", "june.csv")
        self.assertTrue(ac.is_allowed("cy", "read", "june.csv"))

    def test_roles_that_disagree(self):
        ac = folder_tree(self.cls)
        ac.create_role("guest")
        ac.assign_role("cy", "guest")
        ac.assign_role("di", "auditor")
        ac.grant("auditor", "read", "payroll")
        ac.deny("guest", "read", "payroll")
        self.assertFalse(ac.is_allowed("cy", "read", "june.csv"))  # same place
        self.assertTrue(ac.is_allowed("di", "read", "june.csv"))
        self.assertEqual(ac.users_with_access("read", "june.csv"), {"di"})
        ac.undo_deny("guest", "read", "payroll")
        ac.deny("guest", "read", "finance")
        self.assertTrue(ac.is_allowed("cy", "read", "june.csv"))  # grant is closer

    def test_grant_and_deny_replace_each_other(self):
        ac = folder_tree(self.cls)
        ac.grant("auditor", "read", "legal")
        ac.deny("auditor", "read", "legal")
        self.assertFalse(ac.is_allowed("cy", "read", "legal"))
        ac.revoke("auditor", "read", "legal")  # there is no grant to undo
        ac.grant("auditor", "read", "legal")
        self.assertTrue(ac.is_allowed("cy", "read", "legal"))
        ac.undo_deny("auditor", "read", "legal")  # there is no denial to undo
        self.assertTrue(ac.is_allowed("cy", "read", "legal"))

    def test_revoke_keeps_a_denial_and_undo_restores_inheritance(self):
        ac = folder_tree(self.cls)
        ac.grant("auditor", "read", "finance")
        ac.deny("auditor", "read", "payroll")
        ac.revoke("auditor", "read", "payroll")
        self.assertFalse(ac.is_allowed("cy", "read", "june.csv"))
        ac.undo_deny("auditor", "read", "payroll")
        self.assertTrue(ac.is_allowed("cy", "read", "june.csv"))

    def test_delete_role_drops_its_denials(self):
        ac = folder_tree(self.cls)
        ac.create_role("blocked")
        ac.assign_role("cy", "blocked")
        ac.grant("auditor", "read", "finance")
        ac.deny("blocked", "read", "finance")
        self.assertFalse(ac.is_allowed("cy", "read", "notes.txt"))
        ac.delete_role("blocked")
        self.assertTrue(ac.is_allowed("cy", "read", "notes.txt"))

    def test_deny_validates_names(self):
        ac = folder_tree(self.cls)
        for args in (
            ("nope", "read", "legal"),
            ("auditor", "nope", "legal"),
            ("auditor", "read", "nope"),
        ):
            for method in (ac.deny, ac.undo_deny):
                with self.subTest(args=args), self.assertRaises(ValueError):
                    method(*args)


class NaiveModel:
    """Brute force: flat lists of facts that are scanned for every question."""

    def __init__(self):
        self.parent = {}
        self.assignments = []  # (user, role)
        self.rules = []  # (role, operation, resource, allowed)

    def chain(self, resource):
        up = self.parent[resource]
        return [resource] + (self.chain(up) if up is not None else [])

    def drop_rule(self, key):
        self.rules = [rule for rule in self.rules if rule[:3] != key]

    def set_rule(self, key, allowed):
        self.drop_rule(key)
        self.rules.append(key + (allowed,))

    def remove_resource(self, resource):
        gone = {r for r in self.parent if resource in self.chain(r)}
        self.parent = {r: p for r, p in self.parent.items() if r not in gone}
        self.rules = [rule for rule in self.rules if rule[2] not in gone]

    def is_allowed(self, user, operation, resource):
        for place in self.chain(resource):
            votes = [
                allowed
                for role, op, target, allowed in self.rules
                if (op, target) == (operation, place)
                and (user, role) in self.assignments
            ]
            if votes:
                return all(votes)
        return False


class RandomizedTests(unittest.TestCase):
    OPERATIONS = ("read", "write")
    USERS = ("u0", "u1", "u2")
    ROLES = ("r0", "r1", "r2", "r3")

    def run_one(self, cls, rng):
        nested = cls is not AccessControl
        with_deny = cls is DenyAccessControl
        real, model = cls(self.OPERATIONS), NaiveModel()
        for role in self.ROLES:
            real.create_role(role)
        actions = ["add", "assign", "assign", "unassign"]
        actions += ["grant"] * 4 + ["revoke", "remove", "delete_role"]
        actions += ["move"] * 2 if nested else []
        actions += ["deny"] * 3 + ["undo_deny"] if with_deny else []
        for _ in range(45):
            action = rng.choice(actions)
            user, role = rng.choice(self.USERS), rng.choice(self.ROLES)
            names = sorted(model.parent)
            if action == "add" or not names:
                name = rng.choice([f"x{i}" for i in range(7)])
                parent = rng.choice(names + [None]) if nested else None
                args = (name, parent) if nested else (name,)
                if name in model.parent:
                    with self.assertRaises(ValueError):
                        real.add_resource(*args)
                else:
                    real.add_resource(*args)
                    model.parent[name] = parent
                continue
            resource = rng.choice(names)
            key = (role, rng.choice(self.OPERATIONS), resource)
            if action == "assign":
                real.assign_role(user, role)
                model.assignments.append((user, role))
            elif action == "unassign":
                real.unassign_role(user, role)
                model.assignments = [
                    a for a in model.assignments if a != (user, role)
                ]
            elif action == "delete_role":
                if rng.random() < 0.5:
                    continue
                real.delete_role(role)
                real.create_role(role)
                model.assignments = [a for a in model.assignments if a[1] != role]
                model.rules = [r for r in model.rules if r[0] != role]
            elif action == "remove":
                if rng.random() < 0.5:
                    continue
                real.remove_resource(resource)
                model.remove_resource(resource)
            elif action == "move":
                target = rng.choice(names + [None])
                if target is not None and resource in model.chain(target):
                    with self.assertRaises(ValueError):
                        real.move_resource(resource, target)
                else:
                    real.move_resource(resource, target)
                    model.parent[resource] = target
            elif action in ("grant", "deny"):
                getattr(real, action)(*key)
                model.set_rule(key, action == "grant")
            else:
                getattr(real, action)(*key)
                if key + (action == "revoke",) in model.rules:
                    model.drop_rule(key)
            self.compare(real, model)

    def compare(self, real, model):
        for resource in model.parent:
            truth = {
                (user, op): model.is_allowed(user, op, resource)
                for user in self.USERS
                for op in self.OPERATIONS
            }
            for (user, op), expected in truth.items():
                self.assertIs(real.is_allowed(user, op, resource), expected)
            for op in self.OPERATIONS:
                self.assertEqual(
                    real.users_with_access(op, resource),
                    {user for user in self.USERS if truth[user, op]},
                )
            for user in self.USERS:
                self.assertEqual(
                    real.allowed_operations(user, resource),
                    {op for op in self.OPERATIONS if truth[user, op]},
                )

    def test_against_brute_force(self):
        rng = random.Random(13)
        for cls in (AccessControl, FolderAccessControl, DenyAccessControl):
            for trial in range(120):
                with self.subTest(cls=cls.__name__, trial=trial):
                    self.run_one(cls, rng)


if __name__ == "__main__":
    unittest.main()
