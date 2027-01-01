import random
import sqlite3
import unittest

from solution import (
    AccountSearchResolver,
    BlockingRoleResolver,
    CachedRoleResolver,
    LiveRoleResolver,
    PermissionResolver,
    RBACRoleResolver,
    UserTreeRoleResolver,
)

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


def tree(pairs, id_key="accountId"):
    """Turn (name, parent) pairs into the dictionaries that the constructors take."""
    return [{id_key: name, "parent": parent} for name, parent in pairs]


def given(triples):
    """Turn (user, account, role) triples into assignment dictionaries."""
    return [{"userId": u, "accountId": a, "role": r} for u, a, r in triples]


def make(cls, pairs, triples, *more):
    """Build a resolver from the short rows of this file."""
    if cls is BlockingRoleResolver:
        more = [given(more[0])]
    return cls(tree(pairs), given(triples), *more)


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
                self.assertEqual(resolver.getDirectRoles(user, account),
                                 [r for r in ROLES if (user, account, r) in grants])
                self.assertEqual(resolver.getUserRoles(user, account), held[user, account])
            everyone = [u for u in USERS if held[u, account]]
            self.assertEqual(resolver.getUsersForAccount(account), everyone)
            for required in ([], ["r1"], ["r2", "r3"], ROLES):
                want = [u for u in USERS
                        if held[u, account] and all(r in held[u, account] for r in required)]
                self.assertEqual(resolver.getUsersForAccountWithFilter(account, required), want)
        for user in USERS:
            for role in ROLES:
                self.assertEqual(resolver.getAccountsWithRole(user, role),
                                 sorted(a for a in parent if role in held[user, a]))


ORG = [("org_1", None), ("wksp_1", "org_1"), ("wksp_2", "org_1"), ("team_1", "wksp_1")]


class SourceTests(unittest.TestCase):
    """Every example that the source shows, with its own data."""

    def test_overview_and_part_1(self):
        accounts = [
            {"accountId": "org_1", "parent": None},
            {"accountId": "wksp_1", "parent": "org_1"},
            {"accountId": "wksp_2", "parent": "org_1"},
            {"accountId": "team_1", "parent": "wksp_1"},
        ]
        user_role_assignments = [
            {"userId": "usr_1", "accountId": "org_1", "role": "admin"},
            {"userId": "usr_2", "accountId": "wksp_1", "role": "editor"},
            {"userId": "usr_3", "accountId": "wksp_1", "role": "viewer"},
            {"userId": "usr_1", "accountId": "wksp_2", "role": "editor"},
        ]
        rbac = RBACRoleResolver(accounts, user_role_assignments)
        for user, account, direct, held in [
            ("usr_1", "org_1", ["admin"], ["admin"]),
            ("usr_1", "wksp_1", [], ["admin"]),
            ("usr_1", "wksp_2", ["editor"], ["admin", "editor"]),
            ("usr_2", "wksp_1", ["editor"], ["editor"]),
            ("usr_2", "org_1", [], []),
            ("usr_3", "org_1", [], []),
        ]:
            with self.subTest(user=user, account=account):
                self.assertEqual(rbac.getDirectRoles(user, account), direct)
                self.assertEqual(rbac.getUserRoles(user, account), held)

    def test_part_2(self):
        rbac = make(RBACRoleResolver, ORG, [("usr_1", "org_1", "admin"),
                                            ("usr_1", "wksp_1", "editor"),
                                            ("usr_2", "wksp_1", "viewer")])
        self.assertEqual(rbac.getUserRoles("usr_1", "org_1"), ["admin"])
        self.assertEqual(rbac.getUserRoles("usr_1", "wksp_1"), ["admin", "editor"])
        self.assertEqual(rbac.getUserRoles("usr_1", "team_1"), ["admin", "editor"])
        self.assertEqual(rbac.getUserRoles("usr_2", "team_1"), ["viewer"])
        self.assertEqual(rbac.getUserRoles("usr_2", "org_1"), [])

    def test_part_3(self):
        rbac = make(RBACRoleResolver, ORG[:3], [("usr_1", "org_1", "admin"),
                                                ("usr_2", "wksp_1", "editor"),
                                                ("usr_3", "wksp_1", "viewer")])
        self.assertEqual(rbac.getUsersForAccount("org_1"), ["usr_1"])
        self.assertEqual(rbac.getUsersForAccount("wksp_1"), ["usr_1", "usr_2", "usr_3"])
        self.assertEqual(rbac.getUsersForAccount("wksp_2"), ["usr_1"])

    def test_part_4(self):
        rbac = make(RBACRoleResolver, ORG[:2], [("usr_1", "org_1", "admin"),
                                                ("usr_1", "wksp_1", "editor"),
                                                ("usr_2", "wksp_1", "editor"),
                                                ("usr_3", "wksp_1", "viewer")])
        for filters, want in [([], ["usr_1", "usr_2", "usr_3"]), (["admin"], ["usr_1"]),
                              (["editor"], ["usr_1", "usr_2"]), (["admin", "editor"], ["usr_1"]),
                              (["superadmin"], [])]:
            with self.subTest(filters=filters):
                self.assertEqual(rbac.getUsersForAccountWithFilter("wksp_1", filters), want)

    def test_bad_rows(self):
        good = {"accountId": "a", "parent": None}
        for rows in ([{"accountId": "a"}], [{"parent": None}], [("a", None)], [None]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                RBACRoleResolver(rows, [])
        for row in ({"userId": "u", "accountId": "a"}, {"userId": "u", "role": "x"},
                    {"accountId": "a", "role": "x"}, ("u", "a", "x")):
            with self.subTest(row=row), self.assertRaises(ValueError):
                RBACRoleResolver([good], [row])
        extra = RBACRoleResolver([{**good, "name": "A"}], [])
        self.assertEqual(extra.getUsersForAccount("a"), [])


class UserTreeTests(unittest.TestCase):
    """Variant 1: the parent links connect users."""

    USERS = [("boss", None), ("lead", "boss"), ("dev", "lead"), ("ops", "boss"), ("solo", None)]
    GRANTS = [("boss", "shop", "viewer"), ("lead", "shop", "editor"), ("solo", "shop", "admin"),
              ("ops", "bank", "viewer")]

    def setUp(self):
        self.r = UserTreeRoleResolver(tree(self.USERS, "userId"), given(self.GRANTS))

    def test_examples(self):
        self.assertEqual(self.r.getUserRoles("dev", "shop"), ["editor", "viewer"])
        self.assertEqual(self.r.getUserRoles("boss", "shop"), ["viewer"])
        self.assertEqual(self.r.getUserRoles("boss", "bank"), [])
        self.assertEqual(self.r.getUsersForAccount("shop"), ["boss", "dev", "lead", "ops", "solo"])
        self.assertEqual(self.r.getUsersForAccountWithFilter("shop", ["editor", "viewer"]),
                         ["dev", "lead"])
        self.assertEqual(self.r.getUsersForAccountWithFilter("shop", ["admin", "viewer"]), [])
        self.assertEqual(self.r.getUsersForAccount("bank"), ["ops"])

    def test_unknown_names_are_empty(self):
        self.assertEqual(self.r.getUserRoles("eve", "shop"), [])
        self.assertEqual(self.r.getUserRoles("dev", "missing"), [])
        self.assertEqual(self.r.getUsersForAccount("missing"), [])
        self.assertEqual(self.r.getUsersForAccountWithFilter("missing", ["admin"]), [])
        self.assertEqual(self.r.getUsersForAccountWithFilter("shop", ["owner"]), [])

    def test_bad_input(self):
        for users, grants in (([("u", "v")], []), ([("u", "u")], []), ([("u", None)] * 2, []),
                              ([("u", None)], [("w", "shop", "x")]),
                              ([("u", None)], [("u", "", "x")]),
                              ([("u", None)], [("u", "shop", "")])):
            with self.subTest(users=users, grants=grants), self.assertRaises(ValueError):
                UserTreeRoleResolver(tree(users, "userId"), given(grants))
        for call in (lambda: self.r.getUserRoles("", "shop"), lambda: self.r.getUserRoles("dev", 5),
                     lambda: self.r.getUsersForAccount(""),
                     lambda: self.r.getUsersForAccountWithFilter("shop", "admin")):
            with self.assertRaises(ValueError):
                call()

    def test_deep_chain(self):
        n = 20000
        users = [(str(i), str(i - 1) if i else None) for i in range(n)]
        r = UserTreeRoleResolver(tree(users, "userId"), given([("0", "shop", "x")]))
        self.assertEqual(r.getUserRoles(str(n - 1), "shop"), ["x"])
        self.assertEqual(len(r.getUsersForAccount("shop")), n)

    def test_random_against_definition(self):
        rng = random.Random(31)
        for _ in range(250):
            rows = random_tree(rng, rng.randint(1, 8))
            parent, places = dict(rows), ["p", "q"]
            grants = [(rng.choice(rows)[0], rng.choice(places), rng.choice(ROLES))
                      for _ in range(rng.randint(0, 9))]
            r = UserTreeRoleResolver(tree(rows, "userId"), given(grants))
            for place in places:
                held = {}
                for user in parent:
                    line, cur = set(), user
                    while cur is not None:
                        line.add(cur)
                        cur = parent[cur]
                    held[user] = sorted({x for u, a, x in grants if u in line and a == place})
                    self.assertEqual(r.getUserRoles(user, place), held[user])
                self.assertEqual(r.getUsersForAccount(place), sorted(u for u in held if held[u]))
                for required in ([], ["r1"], ["r2", "r3"], ROLES):
                    self.assertEqual(
                        r.getUsersForAccountWithFilter(place, required),
                        sorted(u for u in held if held[u] and set(required) <= set(held[u])))


class CacheTests(unittest.TestCase):
    """Variant 3: remembered answers."""

    def test_example(self):
        r = make(CachedRoleResolver, ORG, [("usr_1", "wksp_1", "editor")])
        for user, account in [("usr_1", "org_1"), ("usr_1", "wksp_1"), ("usr_1", "team_1"),
                              ("usr_2", "team_1")]:
            r.getUserRoles(user, account)
        self.assertEqual(r.addRoleAssignment("usr_1", "wksp_1", "viewer"), 2)  # wksp_1, team_1
        self.assertEqual(r.getUserRoles("usr_1", "team_1"), ["editor", "viewer"])
        self.assertEqual(r.addRoleAssignment("usr_1", "org_1", "admin"), 2)    # org_1, team_1
        self.assertEqual(r.getUserRoles("usr_1", "org_1"), ["admin"])
        self.assertEqual(r.addRoleAssignment("usr_1", "org_1", "admin"), 0)    # nothing is new
        self.assertEqual(r.getUserRoles("usr_2", "team_1"), [])

    def test_answers_are_separate_lists(self):
        r = make(CachedRoleResolver, ORG, [("u", "org_1", "x")])
        r.getUserRoles("u", "org_1").append("hacked")
        self.assertEqual(r.getUserRoles("u", "org_1"), ["x"])

    def test_unknown_account(self):
        r = make(CachedRoleResolver, ORG, [])
        self.assertEqual(r.getUserRoles("u", "missing"), [])
        with self.assertRaises(ValueError):
            r.addRoleAssignment("u", "missing", "x")

    def test_random_against_definition(self):
        rng = random.Random(32)
        for _ in range(150):
            rows = random_tree(rng, rng.randint(1, 8))
            parent, names, grants, remembered = dict(rows), [a for a, _ in rows], set(), set()
            r = make(CachedRoleResolver, rows, [])
            for _ in range(30):
                user, account, role = random_triples(rng, names, 1)[0]
                if rng.random() < 0.3:
                    stale = set()
                    if (user, account, role) not in grants:
                        for u, a in remembered:
                            cur = a
                            while cur is not None and cur != account:
                                cur = parent[cur]
                            if u == user and cur == account:
                                stale.add((u, a))
                    self.assertEqual(r.addRoleAssignment(user, account, role), len(stale))
                    remembered -= stale
                    grants.add((user, account, role))
                else:
                    want = [x for x in ROLES
                            if brute_holds(parent, grants, set(), user, account, x)]
                    self.assertEqual(r.getUserRoles(user, account), want)
                    remembered.add((user, account))


class BaseTests(Checker):
    def setUp(self):
        self.r = make(AccountSearchResolver, ACCOUNTS, ASSIGNMENTS)

    def test_bank_examples_1(self):
        self.assertEqual(self.r.getDirectRoles("ann", "acme-fr"), ["analyst"])
        self.assertEqual(self.r.getDirectRoles("ann", "acme-de"), [])

    def test_bank_examples_2(self):
        self.assertEqual(self.r.getUserRoles("ann", "acme-fr"), ["admin", "analyst"])
        self.assertEqual(self.r.getUserRoles("bob", "acme-fr"), ["analyst", "support"])
        self.assertEqual(self.r.getUserRoles("bob", "acme"), [])
        self.assertEqual(self.r.getUserRoles("dan", "acme"), [])

    def test_bank_examples_3(self):
        self.assertEqual(self.r.getUsersForAccount("acme-fr"), ["ann", "bob"])
        self.assertEqual(self.r.getUsersForAccountWithFilter("acme-fr", ["admin", "analyst"]),
                         ["ann"])

    def test_bank_examples_4(self):
        self.assertEqual(self.r.getAccountsWithRole("bob", "analyst"),
                         ["acme-de", "acme-eu", "acme-fr"])
        self.assertEqual(self.r.getAccountsWithRole("ann", "analyst"), ["acme-fr"])

    def test_role_does_not_reach_a_sibling(self):
        self.assertEqual(self.r.getUserRoles("cat", "acme-eu"), [])

    def test_unknown_account_is_empty(self):
        self.assertEqual(self.r.getDirectRoles("ann", "missing"), [])
        self.assertEqual(self.r.getUserRoles("ann", "missing"), [])
        self.assertEqual(self.r.getUsersForAccount("missing"), [])
        self.assertEqual(self.r.getUsersForAccountWithFilter("missing", ["admin"]), [])

    def test_unknown_user_or_role_is_empty(self):
        self.assertEqual(self.r.getDirectRoles("eve", "acme"), [])
        self.assertEqual(self.r.getUserRoles("eve", "acme-fr"), [])
        self.assertEqual(self.r.getAccountsWithRole("eve", "admin"), [])
        self.assertEqual(self.r.getAccountsWithRole("ann", "owner"), [])
        self.assertEqual(self.r.getUsersForAccountWithFilter("acme", ["owner"]), [])
        # The queries above must not leave a trace.
        self.assertEqual(self.r.getUsersForAccount("acme"), ["ann"])

    def test_names_are_case_sensitive(self):
        self.assertEqual(self.r.getUserRoles("Ann", "acme"), [])

    def test_repeats_count_once(self):
        r = make(AccountSearchResolver, [("a", None), ("b", "a")],
                         [("u", "a", "x"), ("u", "a", "x"), ("u", "b", "x")])
        self.assertEqual(r.getDirectRoles("u", "a"), ["x"])
        self.assertEqual(r.getUserRoles("u", "b"), ["x"])
        self.assertEqual(r.getAccountsWithRole("u", "x"), ["a", "b"])

    def test_child_may_be_listed_first(self):
        r = make(AccountSearchResolver, [("c", "b"), ("b", "a"), ("a", None)], [("u", "a", "x")])
        self.assertEqual(r.getUserRoles("u", "c"), ["x"])

    def test_empty_input(self):
        r = make(AccountSearchResolver, [], [])
        self.assertEqual(r.getAccountsWithRole("u", "x"), [])
        self.assertEqual(r.getUserRoles("u", "a"), [])

    def test_inputs_and_results_are_separate(self):
        accounts, assignments = tree(ACCOUNTS), given(ASSIGNMENTS)
        r = AccountSearchResolver(accounts, assignments)
        r.getDirectRoles("ann", "acme").append("hacked")
        r.getUserRoles("ann", "acme").append("hacked")
        self.assertEqual(r.getUserRoles("ann", "acme"), ["admin"])
        self.assertEqual((accounts, assignments), (tree(ACCOUNTS), given(ASSIGNMENTS)))

    def test_bad_hierarchy(self):
        for rows in ([("a", None), ("a", None)],
                     [("a", "missing")],
                     [("a", "a")],
                     [("a", "b"), ("b", "a")],
                     [("top", None), ("a", "c"), ("b", "a"), ("c", "b")],
                     [("", None)], [(None, None)], [(1, None)],
                     [("a", None), ("b", "")], [("a", None), ("b", 0)]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                make(AccountSearchResolver, rows, [])

    def test_bad_assignments(self):
        for row in (("u", "missing", "x"), ("", "a", "x"), ("u", "a", ""),
                    (None, "a", "x"), ("u", None, "x"), ("u", "a", 7)):
            with self.subTest(row=row), self.assertRaises(ValueError):
                make(AccountSearchResolver, [("a", None)], [row])

    def test_bad_queries(self):
        calls = [lambda: self.r.getUserRoles("ann", None),
                 lambda: self.r.getUsersForAccount(""),
                 lambda: self.r.getUsersForAccountWithFilter(None, []),
                 lambda: self.r.getUsersForAccountWithFilter("acme", "admin"),
                 lambda: self.r.getUsersForAccountWithFilter("acme", [""]),
                 lambda: self.r.getDirectRoles("", "acme"),
                 lambda: self.r.getUserRoles(5, "acme"),
                 lambda: self.r.getAccountsWithRole("ann", ""),
                 lambda: self.r.getAccountsWithRole("", "admin")]
        for i, call in enumerate(calls):
            with self.subTest(i=i), self.assertRaises(ValueError):
                call()

    def test_deep_chain(self):
        n = 20000
        rows = [("0", None)] + [(str(i), str(i - 1)) for i in range(1, n)]
        r = make(AccountSearchResolver, rows, [("u", "0", "top"), ("u", str(n - 1), "leaf")])
        self.assertEqual(r.getUserRoles("u", str(n - 1)), ["leaf", "top"])
        self.assertEqual(r.getUsersForAccountWithFilter(str(n - 1), ["leaf", "top"]), ["u"])
        self.assertEqual(len(r.getAccountsWithRole("u", "top")), n)

    def test_nested_grants_stay_fast(self):
        # Walking the whole subtree again for each nested grant would take 200 million steps.
        n = 20000
        rows = [("0", None)] + [(str(i), str(i - 1)) for i in range(1, n)]
        r = make(AccountSearchResolver, rows, [("u", str(i), "x") for i in range(n)])
        self.assertEqual(len(r.getAccountsWithRole("u", "x")), n)

    def test_random_against_definition(self):
        rng = random.Random(27)
        for _ in range(250):
            rows = random_tree(rng, rng.randint(1, 10))
            grants = random_triples(rng, [a for a, _ in rows], rng.randint(0, 10))
            self.compare(make(AccountSearchResolver, rows, grants), dict(rows), grants)

    def test_sql_query_agrees(self):
        rng = random.Random(30)
        cases = [(ACCOUNTS, ASSIGNMENTS)]
        for _ in range(40):
            rows = random_tree(rng, 8)
            cases.append((rows, random_triples(rng, [a for a, _ in rows], 8)))
        for rows, triples in cases:
            r = make(AccountSearchResolver, rows, triples)
            db = sqlite3.connect(":memory:")
            db.execute("CREATE TABLE accounts (id TEXT, parent_id TEXT)")
            db.execute("CREATE TABLE role_assignments (user_id TEXT, account_id TEXT, role TEXT)")
            db.executemany("INSERT INTO accounts VALUES (?, ?)", rows)
            db.executemany("INSERT INTO role_assignments VALUES (?, ?, ?)", triples)
            for user in {triple[0] for triple in triples}:
                for account, _ in rows:
                    found = db.execute(PATH_QUERY, {"account_id": account, "user_id": user})
                    self.assertEqual([row[0] for row in found], r.getUserRoles(user, account))
            db.close()

    def test_inputs_may_be_generators(self):
        r = RBACRoleResolver((row for row in tree(ACCOUNTS)), (row for row in given(ASSIGNMENTS)))
        self.assertEqual(r.getUsersForAccountWithFilter("acme-fr", (x for x in ["admin"])), ["ann"])


class PermissionTests(Checker):
    MAP = {"admin": ["refund", "view"], "analyst": ["view"]}

    def test_examples(self):
        r = make(PermissionResolver, ACCOUNTS, ASSIGNMENTS, self.MAP)
        self.assertIs(r.can("ann", "acme-de", "refund"), True)
        self.assertIs(r.can("bob", "acme-de", "refund"), False)
        self.assertEqual(r.getPermissions("ann", "acme-fr"), ["refund", "view"])
        self.assertEqual(r.getPermissions("bob", "acme-fr"), ["view"])
        self.assertEqual(r.getPermissions("bob", "acme"), [])

    def test_unmapped_role_and_unknown_permission(self):
        r = make(PermissionResolver, [("a", None)], [("u", "a", "ghost")], self.MAP)
        self.assertEqual(r.getPermissions("u", "a"), [])
        self.assertIs(r.can("u", "a", "view"), False)
        r = make(PermissionResolver, ACCOUNTS, ASSIGNMENTS, self.MAP)
        self.assertIs(r.can("ann", "acme", "fly"), False)

    def test_bad_input(self):
        for mapping in ({"admin": "view"}, {"": ["view"]}, {"admin": [""]}):
            with self.subTest(mapping=mapping), self.assertRaises(ValueError):
                make(PermissionResolver, ACCOUNTS, ASSIGNMENTS, mapping)
        r = make(PermissionResolver, ACCOUNTS, ASSIGNMENTS, self.MAP)
        with self.assertRaises(ValueError):
            r.can("ann", "acme", "")
        self.assertIs(r.can("ann", "missing", "view"), False)


class BlockTests(Checker):
    def test_example(self):
        r = make(BlockingRoleResolver, ACCOUNTS, ASSIGNMENTS, [("ann", "acme-eu", "admin")])
        self.assertEqual(r.getAccountsWithRole("ann", "admin"), ["acme", "acme-us"])
        self.assertEqual(r.getUserRoles("ann", "acme-fr"), ["analyst"])
        self.assertEqual(r.getUsersForAccount("acme-de"), ["bob"])
        self.assertEqual(r.getUsersForAccountWithFilter("acme-fr", ["admin"]), [])

    def test_lower_grant_restores_the_role(self):
        chain = [("a", None), ("b", "a"), ("c", "b"), ("d", "c")]
        r = make(BlockingRoleResolver, chain, [("u", "a", "x"), ("u", "c", "x")], [("u", "b", "x")])
        self.assertEqual(r.getAccountsWithRole("u", "x"), ["a", "c", "d"])
        self.assertEqual(r.getUserRoles("u", "b"), [])
        self.assertEqual(r.getUserRoles("u", "d"), ["x"])

    def test_block_wins_on_the_same_account(self):
        r = make(BlockingRoleResolver, [("a", None), ("b", "a")],
                 [("u", "a", "x")], [("u", "a", "x")])
        self.assertEqual(r.getDirectRoles("u", "a"), ["x"])
        self.assertEqual(r.getUserRoles("u", "a"), [])
        self.assertEqual(r.getUserRoles("u", "b"), [])
        self.assertEqual(r.getUsersForAccount("a"), [])
        self.assertEqual(r.getAccountsWithRole("u", "x"), [])

    def test_filter_joins_levels_and_respects_one_users_block(self):
        chain = [("org", None), ("ws", "org"), ("team", "ws")]
        grants = [(u, a, x) for u in ("u", "v") for a, x in (("org", "x"), ("ws", "y"), ("team", "z"))]
        r = make(BlockingRoleResolver, chain, grants, [("u", "team", "x")])
        self.assertEqual(r.getUsersForAccountWithFilter("team", ["z", "x", "y"]), ["v"])
        self.assertEqual(r.getUsersForAccountWithFilter("team", ("y", "z")), ["u", "v"])
        self.assertEqual(r.getUsersForAccountWithFilter("ws", ["x", "y"]), ["u", "v"])
        self.assertEqual(r.getUsersForAccount("team"), ["u", "v"])

    def test_block_without_a_role_has_no_effect(self):
        r = make(BlockingRoleResolver, ACCOUNTS, ASSIGNMENTS, [("eve", "acme", "admin")])
        self.assertEqual(r.getUserRoles("ann", "acme"), ["admin"])
        self.assertEqual(r.getUsersForAccount("acme"), ["ann"])

    def test_deep_chain_with_a_block(self):
        n = 20000
        rows = [(str(i), str(i - 1) if i else None) for i in range(n)]
        r = make(BlockingRoleResolver, rows, [("u", "0", "x"), ("u", str(n - 5), "x")],
                                 [("u", "10", "x")])
        self.assertEqual(len(r.getAccountsWithRole("u", "x")), 10 + 5)
        self.assertEqual(r.getUserRoles("u", str(n - 6)), [])
        self.assertEqual(r.getUsersForAccountWithFilter(str(n - 5), (x for x in ["x"])), ["u"])

    def test_bad_blocks(self):
        for row in (("u", "missing", "x"), ("", "acme", "x"), ("u", "acme", "")):
            with self.subTest(row=row), self.assertRaises(ValueError):
                make(BlockingRoleResolver, ACCOUNTS, ASSIGNMENTS, [row])

    def test_random_against_definition(self):
        rng = random.Random(28)
        for _ in range(250):
            rows = random_tree(rng, rng.randint(1, 10))
            names = [a for a, _ in rows]
            grants = random_triples(rng, names, rng.randint(0, 12))
            blocks = random_triples(rng, names, rng.randint(0, 8))
            r = make(BlockingRoleResolver, rows, grants, blocks)
            self.compare(r, dict(rows), grants, blocks)


class LiveTests(Checker):
    def test_assign_and_revoke(self):
        r = make(LiveRoleResolver, [("a", None), ("b", "a")], [])
        self.assertIs(r.addRoleAssignment("u", "a", "x"), True)
        self.assertIs(r.addRoleAssignment("u", "a", "x"), False)
        self.assertEqual(r.getUserRoles("u", "b"), ["x"])
        self.assertIs(r.removeRoleAssignment("u", "b", "x"), False)       # only inherited on b
        self.assertEqual(r.getUserRoles("u", "b"), ["x"])
        self.assertIs(r.removeRoleAssignment("u", "a", "x"), True)
        self.assertIs(r.removeRoleAssignment("u", "a", "x"), False)
        self.assertEqual(r.getUsersForAccount("a"), [])
        self.assertEqual(r.getAccountsWithRole("u", "x"), [])

    def test_revoke_leaves_the_other_grants(self):
        r = make(LiveRoleResolver, [("a", None), ("b", "a")],
                             [("u", "a", "x"), ("u", "b", "x"), ("u", "a", "y")])
        self.assertIs(r.removeRoleAssignment("u", "a", "x"), True)
        self.assertEqual(r.getAccountsWithRole("u", "x"), ["b"])
        self.assertEqual(r.getUserRoles("u", "a"), ["y"])
        self.assertIs(r.removeRoleAssignment("u", "b", "x"), True)
        self.assertEqual(r.getAccountsWithRole("u", "x"), [])
        self.assertIs(r.addRoleAssignment("u", "a", "x"), True)
        self.assertEqual(r.getAccountsWithRole("u", "x"), ["a", "b"])

    def test_move_carries_the_subtree(self):
        r = make(LiveRoleResolver, ACCOUNTS, ASSIGNMENTS)
        r.moveAccount("acme-eu", "zeta")
        self.assertEqual(r.getUserRoles("dan", "acme-fr"), ["admin"])
        self.assertEqual(r.getUserRoles("ann", "acme-fr"), ["analyst"])
        self.assertEqual(r.getAccountsWithRole("ann", "admin"), ["acme", "acme-us"])
        r.moveAccount("acme-fr", None)
        self.assertEqual(r.getUserRoles("bob", "acme-fr"), ["support"])

    def test_move_away_and_back_restores_every_answer(self):
        r = make(LiveRoleResolver, ACCOUNTS, ASSIGNMENTS)
        names = [account for account, _ in ACCOUNTS]
        before = [r.getUsersForAccountWithFilter(a, ["analyst"]) for a in names]
        r.moveAccount("acme-eu", None)
        self.assertEqual(r.getUsersForAccount("acme-de"), ["bob"])
        r.moveAccount("acme", "acme-fr")  # the old top account now sits under its old descendant
        self.assertEqual(r.getUserRoles("bob", "acme-us"), ["analyst", "support"])
        r.moveAccount("acme", None)
        r.moveAccount("acme-eu", "acme")
        self.assertEqual([r.getUsersForAccountWithFilter(a, ["analyst"]) for a in names], before)

    def test_move_to_the_current_parent(self):
        r = make(LiveRoleResolver, ACCOUNTS, ASSIGNMENTS)
        r.moveAccount("acme-fr", "acme-eu")
        self.assertEqual(r.getAccountsWithRole("bob", "analyst"), ["acme-de", "acme-eu", "acme-fr"])

    def test_bad_moves_change_nothing(self):
        r = make(LiveRoleResolver, ACCOUNTS, ASSIGNMENTS)
        for account, parent in (("acme", "acme"), ("acme", "acme-eu"), ("acme", "acme-fr"),
                                ("acme", "missing"), ("missing", "acme"), ("acme-eu", "")):
            with self.subTest(account=account, parent=parent), self.assertRaises(ValueError):
                r.moveAccount(account, parent)
        self.assertEqual(r.getAccountsWithRole("ann", "admin"),
                         ["acme", "acme-de", "acme-eu", "acme-fr", "acme-us"])
        self.assertEqual(r.getUserRoles("ann", "acme-fr"), ["admin", "analyst"])

    def test_bad_changes(self):
        r = make(LiveRoleResolver, ACCOUNTS, ASSIGNMENTS)
        for change in (r.addRoleAssignment, r.removeRoleAssignment):
            for row in (("u", "missing", "x"), ("", "acme", "x"), ("u", "acme", "")):
                with self.subTest(row=row), self.assertRaises(ValueError):
                    change(*row)

    def test_random_changes_against_definition(self):
        rng = random.Random(29)
        for _ in range(60):
            rows = random_tree(rng, rng.randint(2, 8))
            parent, names = dict(rows), [a for a, _ in rows]
            grants = set(random_triples(rng, names, 4))
            r = make(LiveRoleResolver, rows, grants)
            for _ in range(15):
                step = rng.choice(["assign", "revoke", "move"])
                triple = random_triples(rng, names, 1)[0]
                if step == "assign":
                    self.assertEqual(r.addRoleAssignment(*triple), triple not in grants)
                    grants.add(triple)
                elif step == "revoke":
                    self.assertEqual(r.removeRoleAssignment(*triple), triple in grants)
                    grants.discard(triple)
                else:
                    account, target = rng.choice(names), rng.choice(names + [None])
                    above, cur = set(), target
                    while cur is not None:
                        above.add(cur)
                        cur = parent[cur]
                    if account in above:
                        with self.assertRaises(ValueError):
                            r.moveAccount(account, target)
                    else:
                        r.moveAccount(account, target)
                        parent[account] = target
                self.compare(r, parent, grants)


if __name__ == "__main__":
    unittest.main()
