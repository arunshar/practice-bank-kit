import random
import sqlite3
import unittest

from solution import BlockingRoleResolver, LiveRoleResolver, PermissionResolver, RoleResolver

ACCOUNTS = [("acme", None), ("acme-eu", "acme"), ("acme-fr", "acme-eu"),
            ("acme-de", "acme-eu"), ("acme-us", "acme"), ("zeta", None)]
ASSIGNMENTS = [("ann", "acme", "admin"), ("ann", "acme-fr", "analyst"),
               ("bob", "acme-eu", "analyst"), ("bob", "acme-fr", "support"),
               ("cat", "acme-us", "analyst"), ("dan", "zeta", "admin")]
PATH_QUERY = """
WITH RECURSIVE path(id, parent_id) AS (
    SELECT id, parent_id FROM accounts WHERE id = :account_id
    UNION ALL
    SELECT a.id, a.parent_id FROM accounts a JOIN path p ON a.id = p.parent_id
)
SELECT DISTINCT r.role
FROM role_assignments r JOIN path p ON r.account_id = p.id
WHERE r.user_id = :user_id
ORDER BY r.role;
"""
USERS = ["u1", "u2", "u3"]
ROLES = ["r1", "r2", "r3"]


def brute_holds(parent, grants, blocks, user, account, role):
    """Apply the definition on one account at a time, from this account upward."""
    while account is not None:
        if (user, account, role) in blocks:
            return False
        if (user, account, role) in grants:
            return True
        account = parent[account]
    return False


def random_tree(rng, size):
    names = [f"a{i}" for i in range(size)]
    rng.shuffle(names)
    rows = [(name, rng.choice(names[:i]) if i and rng.random() < 0.85 else None)
            for i, name in enumerate(names)]
    rng.shuffle(rows)
    return rows


def random_triples(rng, names, count):
    return [(rng.choice(USERS), rng.choice(names), rng.choice(ROLES)) for _ in range(count)]


class Checker(unittest.TestCase):
    def compare(self, resolver, parent, grants, blocks=frozenset()):
        """Compare every query of the resolver with the definition."""
        grants, blocks = set(grants), set(blocks)
        held = {(u, a): [r for r in ROLES if brute_holds(parent, grants, blocks, u, a, r)]
                for u in USERS for a in parent}
        for account in parent:
            for user in USERS:
                self.assertEqual(resolver.direct_roles(user, account),
                                 [r for r in ROLES if (user, account, r) in grants])
                self.assertEqual(resolver.effective_roles(user, account), held[user, account])
            for required in ([], ["r1"], ["r2", "r3"], ROLES):
                want = [u for u in USERS
                        if held[u, account] and all(r in held[u, account] for r in required)]
                self.assertEqual(resolver.users_with_access(account, required), want)
        for user in USERS:
            for role in ROLES:
                self.assertEqual(resolver.accounts_with_role(user, role),
                                 sorted(a for a in parent if role in held[user, a]))


class BaseTests(Checker):
    def setUp(self):
        self.r = RoleResolver(ACCOUNTS, ASSIGNMENTS)

    def test_phase_1_examples(self):
        self.assertEqual(self.r.direct_roles("ann", "acme-fr"), ["analyst"])
        self.assertEqual(self.r.direct_roles("ann", "acme-de"), [])

    def test_phase_2_examples(self):
        self.assertEqual(self.r.effective_roles("ann", "acme-fr"), ["admin", "analyst"])
        self.assertEqual(self.r.effective_roles("bob", "acme-fr"), ["analyst", "support"])
        self.assertEqual(self.r.effective_roles("bob", "acme"), [])
        self.assertEqual(self.r.effective_roles("dan", "acme"), [])

    def test_phase_3_examples(self):
        self.assertEqual(self.r.users_with_access("acme-fr"), ["ann", "bob"])
        self.assertEqual(self.r.users_with_access("acme-fr", ["admin", "analyst"]), ["ann"])

    def test_phase_4_examples(self):
        self.assertEqual(self.r.accounts_with_role("bob", "analyst"),
                         ["acme-de", "acme-eu", "acme-fr"])
        self.assertEqual(self.r.accounts_with_role("ann", "analyst"), ["acme-fr"])

    def test_role_does_not_reach_a_sibling(self):
        self.assertEqual(self.r.effective_roles("cat", "acme-eu"), [])

    def test_unknown_user_or_role_is_empty(self):
        self.assertEqual(self.r.direct_roles("eve", "acme"), [])
        self.assertEqual(self.r.effective_roles("eve", "acme-fr"), [])
        self.assertEqual(self.r.accounts_with_role("eve", "admin"), [])
        self.assertEqual(self.r.accounts_with_role("ann", "owner"), [])
        self.assertEqual(self.r.users_with_access("acme", ["owner"]), [])
        # The queries above must not leave a trace.
        self.assertEqual(self.r.users_with_access("acme"), ["ann"])

    def test_names_are_case_sensitive(self):
        self.assertEqual(self.r.effective_roles("Ann", "acme"), [])

    def test_repeats_count_once(self):
        r = RoleResolver([("a", None), ("b", "a")],
                         [("u", "a", "x"), ("u", "a", "x"), ("u", "b", "x")])
        self.assertEqual(r.direct_roles("u", "a"), ["x"])
        self.assertEqual(r.effective_roles("u", "b"), ["x"])
        self.assertEqual(r.accounts_with_role("u", "x"), ["a", "b"])

    def test_child_may_be_listed_first(self):
        r = RoleResolver([("c", "b"), ("b", "a"), ("a", None)], [("u", "a", "x")])
        self.assertEqual(r.effective_roles("u", "c"), ["x"])

    def test_empty_input(self):
        r = RoleResolver([], [])
        self.assertEqual(r.accounts_with_role("u", "x"), [])
        with self.assertRaises(ValueError):
            r.effective_roles("u", "a")

    def test_inputs_and_results_are_separate(self):
        accounts, assignments = list(ACCOUNTS), list(ASSIGNMENTS)
        r = RoleResolver(accounts, assignments)
        r.direct_roles("ann", "acme").append("hacked")
        r.effective_roles("ann", "acme").append("hacked")
        self.assertEqual(r.effective_roles("ann", "acme"), ["admin"])
        self.assertEqual((accounts, assignments), (ACCOUNTS, ASSIGNMENTS))

    def test_bad_hierarchy(self):
        for rows in ([("a", None), ("a", None)],
                     [("a", "missing")],
                     [("a", "a")],
                     [("a", "b"), ("b", "a")],
                     [("top", None), ("a", "c"), ("b", "a"), ("c", "b")],
                     [("", None)], [(None, None)], [(1, None)],
                     [("a", None), ("b", "")], [("a", None), ("b", 0)]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                RoleResolver(rows, [])

    def test_bad_assignments(self):
        for row in (("u", "missing", "x"), ("", "a", "x"), ("u", "a", ""),
                    (None, "a", "x"), ("u", None, "x"), ("u", "a", 7)):
            with self.subTest(row=row), self.assertRaises(ValueError):
                RoleResolver([("a", None)], [row])

    def test_bad_queries(self):
        calls = [lambda: self.r.direct_roles("ann", "missing"),
                 lambda: self.r.effective_roles("ann", "missing"),
                 lambda: self.r.effective_roles("ann", None),
                 lambda: self.r.users_with_access("missing"),
                 lambda: self.r.users_with_access("acme", "admin"),
                 lambda: self.r.users_with_access("acme", [""]),
                 lambda: self.r.direct_roles("", "acme"),
                 lambda: self.r.effective_roles(5, "acme"),
                 lambda: self.r.accounts_with_role("ann", ""),
                 lambda: self.r.accounts_with_role("", "admin")]
        for i, call in enumerate(calls):
            with self.subTest(i=i), self.assertRaises(ValueError):
                call()

    def test_deep_chain(self):
        n = 20000
        rows = [("0", None)] + [(str(i), str(i - 1)) for i in range(1, n)]
        r = RoleResolver(rows, [("u", "0", "top"), ("u", str(n - 1), "leaf")])
        self.assertEqual(r.effective_roles("u", str(n - 1)), ["leaf", "top"])
        self.assertEqual(r.users_with_access(str(n - 1), ["leaf", "top"]), ["u"])
        self.assertEqual(len(r.accounts_with_role("u", "top")), n)

    def test_nested_grants_stay_fast(self):
        # Walking the whole subtree again for each nested grant would take 200 million steps.
        n = 20000
        rows = [("0", None)] + [(str(i), str(i - 1)) for i in range(1, n)]
        r = RoleResolver(rows, [("u", str(i), "x") for i in range(n)])
        self.assertEqual(len(r.accounts_with_role("u", "x")), n)

    def test_random_against_definition(self):
        rng = random.Random(27)
        for _ in range(250):
            rows = random_tree(rng, rng.randint(1, 10))
            grants = random_triples(rng, [a for a, _ in rows], rng.randint(0, 10))
            self.compare(RoleResolver(rows, grants), dict(rows), grants)


    def test_sql_query_agrees(self):
        rng = random.Random(30)
        cases = [(ACCOUNTS, ASSIGNMENTS)]
        for _ in range(40):
            rows = random_tree(rng, 8)
            cases.append((rows, random_triples(rng, [a for a, _ in rows], 8)))
        for rows, triples in cases:
            r = RoleResolver(rows, triples)
            db = sqlite3.connect(":memory:")
            db.execute("CREATE TABLE accounts (id TEXT, parent_id TEXT)")
            db.execute("CREATE TABLE role_assignments (user_id TEXT, account_id TEXT, role TEXT)")
            db.executemany("INSERT INTO accounts VALUES (?, ?)", rows)
            db.executemany("INSERT INTO role_assignments VALUES (?, ?, ?)", triples)
            for user in {triple[0] for triple in triples}:
                for account, _ in rows:
                    found = db.execute(PATH_QUERY, {"account_id": account, "user_id": user})
                    self.assertEqual([row[0] for row in found], r.effective_roles(user, account))
            db.close()

    def test_inputs_may_be_generators(self):
        r = RoleResolver((row for row in ACCOUNTS), (row for row in ASSIGNMENTS))
        self.assertEqual(r.users_with_access("acme-fr", (x for x in ["admin"])), ["ann"])


class PermissionTests(Checker):
    MAP = {"admin": ["refund", "view"], "analyst": ["view"]}

    def test_examples(self):
        r = PermissionResolver(ACCOUNTS, ASSIGNMENTS, self.MAP)
        self.assertIs(r.can("ann", "acme-de", "refund"), True)
        self.assertIs(r.can("bob", "acme-de", "refund"), False)
        self.assertEqual(r.permissions("ann", "acme-fr"), ["refund", "view"])
        self.assertEqual(r.permissions("bob", "acme-fr"), ["view"])
        self.assertEqual(r.permissions("bob", "acme"), [])

    def test_unmapped_role_and_unknown_permission(self):
        r = PermissionResolver([("a", None)], [("u", "a", "ghost")], self.MAP)
        self.assertEqual(r.permissions("u", "a"), [])
        self.assertIs(r.can("u", "a", "view"), False)
        r = PermissionResolver(ACCOUNTS, ASSIGNMENTS, self.MAP)
        self.assertIs(r.can("ann", "acme", "fly"), False)

    def test_bad_input(self):
        for mapping in ({"admin": "view"}, {"": ["view"]}, {"admin": [""]}):
            with self.subTest(mapping=mapping), self.assertRaises(ValueError):
                PermissionResolver(ACCOUNTS, ASSIGNMENTS, mapping)
        r = PermissionResolver(ACCOUNTS, ASSIGNMENTS, self.MAP)
        with self.assertRaises(ValueError):
            r.can("ann", "missing", "view")
        with self.assertRaises(ValueError):
            r.can("ann", "acme", "")


class BlockTests(Checker):
    def test_example(self):
        r = BlockingRoleResolver(ACCOUNTS, ASSIGNMENTS, [("ann", "acme-eu", "admin")])
        self.assertEqual(r.accounts_with_role("ann", "admin"), ["acme", "acme-us"])
        self.assertEqual(r.effective_roles("ann", "acme-fr"), ["analyst"])
        self.assertEqual(r.users_with_access("acme-de"), ["bob"])
        self.assertEqual(r.users_with_access("acme-fr", ["admin"]), [])

    def test_lower_grant_restores_the_role(self):
        chain = [("a", None), ("b", "a"), ("c", "b"), ("d", "c")]
        r = BlockingRoleResolver(chain, [("u", "a", "x"), ("u", "c", "x")], [("u", "b", "x")])
        self.assertEqual(r.accounts_with_role("u", "x"), ["a", "c", "d"])
        self.assertEqual(r.effective_roles("u", "b"), [])
        self.assertEqual(r.effective_roles("u", "d"), ["x"])

    def test_block_wins_on_the_same_account(self):
        r = BlockingRoleResolver([("a", None), ("b", "a")], [("u", "a", "x")], [("u", "a", "x")])
        self.assertEqual(r.direct_roles("u", "a"), ["x"])
        self.assertEqual(r.effective_roles("u", "a"), [])
        self.assertEqual(r.effective_roles("u", "b"), [])
        self.assertEqual(r.users_with_access("a"), [])
        self.assertEqual(r.accounts_with_role("u", "x"), [])

    def test_block_without_a_role_has_no_effect(self):
        r = BlockingRoleResolver(ACCOUNTS, ASSIGNMENTS, [("eve", "acme", "admin")])
        self.assertEqual(r.effective_roles("ann", "acme"), ["admin"])
        self.assertEqual(r.users_with_access("acme"), ["ann"])

    def test_deep_chain_with_a_block(self):
        n = 20000
        rows = [(str(i), str(i - 1) if i else None) for i in range(n)]
        r = BlockingRoleResolver(rows, [("u", "0", "x"), ("u", str(n - 5), "x")],
                                 [("u", "10", "x")])
        self.assertEqual(len(r.accounts_with_role("u", "x")), 10 + 5)
        self.assertEqual(r.effective_roles("u", str(n - 6)), [])
        self.assertEqual(r.users_with_access(str(n - 5), (x for x in ["x"])), ["u"])

    def test_bad_blocks(self):
        for row in (("u", "missing", "x"), ("", "acme", "x"), ("u", "acme", "")):
            with self.subTest(row=row), self.assertRaises(ValueError):
                BlockingRoleResolver(ACCOUNTS, ASSIGNMENTS, [row])

    def test_random_against_definition(self):
        rng = random.Random(28)
        for _ in range(250):
            rows = random_tree(rng, rng.randint(1, 10))
            names = [a for a, _ in rows]
            grants = random_triples(rng, names, rng.randint(0, 12))
            blocks = random_triples(rng, names, rng.randint(0, 8))
            self.compare(BlockingRoleResolver(rows, grants, blocks), dict(rows), grants, blocks)


class LiveTests(Checker):
    def test_assign_and_revoke(self):
        r = LiveRoleResolver([("a", None), ("b", "a")], [])
        self.assertIs(r.assign("u", "a", "x"), True)
        self.assertIs(r.assign("u", "a", "x"), False)
        self.assertEqual(r.effective_roles("u", "b"), ["x"])
        self.assertIs(r.revoke("u", "b", "x"), False)       # only inherited on b
        self.assertEqual(r.effective_roles("u", "b"), ["x"])
        self.assertIs(r.revoke("u", "a", "x"), True)
        self.assertIs(r.revoke("u", "a", "x"), False)
        self.assertEqual(r.users_with_access("a"), [])
        self.assertEqual(r.accounts_with_role("u", "x"), [])

    def test_revoke_leaves_the_other_grants(self):
        r = LiveRoleResolver([("a", None), ("b", "a")],
                             [("u", "a", "x"), ("u", "b", "x"), ("u", "a", "y")])
        self.assertIs(r.revoke("u", "a", "x"), True)
        self.assertEqual(r.accounts_with_role("u", "x"), ["b"])
        self.assertEqual(r.effective_roles("u", "a"), ["y"])
        self.assertIs(r.revoke("u", "b", "x"), True)
        self.assertEqual(r.accounts_with_role("u", "x"), [])
        self.assertIs(r.assign("u", "a", "x"), True)
        self.assertEqual(r.accounts_with_role("u", "x"), ["a", "b"])

    def test_move_carries_the_subtree(self):
        r = LiveRoleResolver(ACCOUNTS, ASSIGNMENTS)
        r.move_account("acme-eu", "zeta")
        self.assertEqual(r.effective_roles("dan", "acme-fr"), ["admin"])
        self.assertEqual(r.effective_roles("ann", "acme-fr"), ["analyst"])
        self.assertEqual(r.accounts_with_role("ann", "admin"), ["acme", "acme-us"])
        r.move_account("acme-fr", None)
        self.assertEqual(r.effective_roles("bob", "acme-fr"), ["support"])

    def test_move_to_the_current_parent(self):
        r = LiveRoleResolver(ACCOUNTS, ASSIGNMENTS)
        r.move_account("acme-fr", "acme-eu")
        self.assertEqual(r.accounts_with_role("bob", "analyst"), ["acme-de", "acme-eu", "acme-fr"])

    def test_bad_moves_change_nothing(self):
        r = LiveRoleResolver(ACCOUNTS, ASSIGNMENTS)
        for account, parent in (("acme", "acme"), ("acme", "acme-eu"), ("acme", "acme-fr"),
                                ("acme", "missing"), ("missing", "acme"), ("acme-eu", "")):
            with self.subTest(account=account, parent=parent), self.assertRaises(ValueError):
                r.move_account(account, parent)
        self.assertEqual(r.accounts_with_role("ann", "admin"),
                         ["acme", "acme-de", "acme-eu", "acme-fr", "acme-us"])
        self.assertEqual(r.effective_roles("ann", "acme-fr"), ["admin", "analyst"])

    def test_bad_changes(self):
        r = LiveRoleResolver(ACCOUNTS, ASSIGNMENTS)
        for change in (r.assign, r.revoke):
            for row in (("u", "missing", "x"), ("", "acme", "x"), ("u", "acme", "")):
                with self.subTest(row=row), self.assertRaises(ValueError):
                    change(*row)

    def test_random_changes_against_definition(self):
        rng = random.Random(29)
        for _ in range(60):
            rows = random_tree(rng, rng.randint(2, 8))
            parent, names = dict(rows), [a for a, _ in rows]
            grants = set(random_triples(rng, names, 4))
            r = LiveRoleResolver(rows, grants)
            for _ in range(15):
                step = rng.choice(["assign", "revoke", "move"])
                triple = random_triples(rng, names, 1)[0]
                if step == "assign":
                    self.assertEqual(r.assign(*triple), triple not in grants)
                    grants.add(triple)
                elif step == "revoke":
                    self.assertEqual(r.revoke(*triple), triple in grants)
                    grants.discard(triple)
                else:
                    account, target = rng.choice(names), rng.choice(names + [None])
                    above, cur = set(), target
                    while cur is not None:
                        above.add(cur)
                        cur = parent[cur]
                    if account in above:
                        with self.assertRaises(ValueError):
                            r.move_account(account, target)
                    else:
                        r.move_account(account, target)
                        parent[account] = target
                self.compare(r, parent, grants)


if __name__ == "__main__":
    unittest.main()
