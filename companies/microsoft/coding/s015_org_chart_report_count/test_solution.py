import random
import unittest

from solution import BusyOrgChart, OrgChart, UserClient

# 1 manages 2 and 3, 2 manages 4 and 5, and 5 manages 6.
EDGES = [(1, 2), (1, 3), (2, 4), (2, 5), (5, 6)]
BOTH = (OrgChart, BusyOrgChart)


class BruteChart:
    """Keep only the manager of each person and recount from nothing on every query."""

    def __init__(self):
        self.boss = {}

    def is_under(self, person, top):
        person = self.boss.get(person)
        while person is not None:
            if person == top:
                return True
            person = self.boss.get(person)
        return False

    def count(self, top):
        return sum(self.is_under(p, top) for p in self.boss)

    def can_add(self, m, e):
        return m != e and self.boss.get(e) is None and not self.is_under(m, e)

    def add(self, m, e):
        self.boss.setdefault(m, None)
        self.boss[e] = m

    def can_move(self, e, m):
        return (e in self.boss and m in self.boss and self.boss[e] is not None
                and m != e and not self.is_under(m, e))


def counts(chart, people):
    return [chart.count_reports(p) for p in people]


class TestCharts(unittest.TestCase):
    def each(self):
        for cls in BOTH:
            with self.subTest(cls=cls.__name__):
                yield cls

    def test_example_1_counts(self):
        for cls in self.each():
            self.assertEqual(counts(cls(EDGES), range(1, 7)), [5, 3, 0, 0, 1, 0])

    def test_example_2_add_edge(self):
        for cls in self.each():
            chart = cls(EDGES)
            self.assertIsNone(chart.add_edge(3, 7))
            self.assertEqual(counts(chart, range(1, 8)), [6, 3, 1, 0, 1, 0, 0])

    def test_example_3_move(self):
        for cls in self.each():
            chart = cls(EDGES)
            self.assertIsNone(chart.move(5, 3))
            self.assertEqual(counts(chart, range(1, 7)), [5, 1, 2, 0, 1, 0])

    def test_example_4_cycle_is_rejected(self):
        for cls in self.each():
            chart = cls(EDGES)
            for target in (2, 4, 6):  # self, direct report, indirect report
                with self.assertRaises(ValueError):
                    chart.move(2, target)
            self.assertEqual(counts(chart, range(1, 7)), [5, 3, 0, 0, 1, 0])

    def test_example_5_join_two_organizations(self):
        for cls in self.each():
            chart = cls([(1, 2), (8, 9)])
            self.assertEqual(counts(chart, (1, 2, 8, 9)), [1, 0, 1, 0])
            chart.add_edge(2, 8)
            self.assertEqual(counts(chart, (1, 2, 8, 9)), [3, 2, 1, 0])

    def test_edges_in_any_order(self):
        for cls in self.each():
            self.assertEqual(counts(cls(EDGES[::-1]), range(1, 7)), [5, 3, 0, 0, 1, 0])

    def test_empty_chart_then_add(self):
        for cls in self.each():
            chart = cls([])
            with self.assertRaises(ValueError):
                chart.count_reports(0)
            chart.add_edge(0, 5)  # 0 is a valid id
            self.assertEqual(counts(chart, (0, 5)), [1, 0])

    def test_new_manager_above_the_top(self):
        for cls in self.each():
            chart = cls(EDGES)
            chart.add_edge(10, 1)
            self.assertEqual(counts(chart, (10, 1)), [6, 5])

    def test_move_up_and_down_one_chain(self):
        for cls in self.each():
            chart = cls([(1, 2), (2, 3), (3, 4)])
            chart.move(4, 1)
            self.assertEqual(counts(chart, (1, 2, 3, 4)), [3, 1, 0, 0])
            chart.move(4, 3)
            self.assertEqual(counts(chart, (1, 2, 3, 4)), [3, 2, 1, 0])

    def test_move_between_separate_organizations(self):
        for cls in self.each():
            chart = cls([(1, 2), (2, 3), (8, 9)])
            chart.move(2, 9)
            self.assertEqual(counts(chart, (1, 2, 3, 8, 9)), [0, 1, 0, 3, 2])

    def test_move_to_same_manager_changes_nothing(self):
        for cls in self.each():
            chart = cls(EDGES)
            chart.move(2, 1)
            self.assertEqual(counts(chart, range(1, 7)), [5, 3, 0, 0, 1, 0])

    def test_failed_move_across_trees_then_valid_moves(self):
        for cls in self.each():
            chart = cls([(0, 1), (1, 2), (2, 3), (7, 8)])
            chart.move(1, 8)  # 0 keeps no reports but stays in the chart
            self.assertEqual(counts(chart, (0, 1, 2, 3, 7, 8)), [0, 2, 1, 0, 4, 3])
            with self.assertRaises(ValueError):
                chart.move(8, 3)
            chart.add_edge(3, 0)  # the old top person joins at the very bottom
            self.assertEqual(counts(chart, (0, 1, 2, 3, 7, 8)), [0, 3, 2, 1, 5, 4])
            with self.assertRaises(ValueError):
                chart.add_edge(0, 7)

    def test_bad_input_edges(self):
        bad = [
            [(1, 2), (2, 1)],                  # cycle with no top person
            [(1, 2), (3, 4), (4, 5), (5, 3)],  # cycle beside a valid tree
            [(1, 1)],
            [(1, 3), (2, 3)],                  # two managers
            [(1, 2), (1, 2)],                  # repeated edge
            [(-1, 2)], [(1, -2)], [(True, 2)], [("1", 2)], [(None, 2)],
        ]
        for cls in self.each():
            for edges in bad:
                with self.assertRaises(ValueError, msg=str(edges)):
                    cls(edges)

    def test_bad_calls_change_nothing(self):
        calls = [
            ("add_edge", 3, 4),    # 4 already has a manager
            ("add_edge", 99, 4),   # and 99 must not be created
            ("add_edge", 2, 4),    # repeated edge
            ("add_edge", 6, 1),    # the top person below an indirect report
            ("add_edge", 50, 50), ("add_edge", -1, 7), ("add_edge", 7, -1),
            ("add_edge", True, 7), ("add_edge", 7, "8"),
            ("move", 1, 3),        # the top person has no manager
            ("move", 77, 1), ("move", 2, 77), ("move", -1, 1), ("move", 2, -1),
            ("move", 2, 2),
        ]
        for cls in self.each():
            chart = cls(EDGES)
            for name, a, b in calls:
                with self.assertRaises(ValueError, msg=f"{name} {a} {b}"):
                    getattr(chart, name)(a, b)
            self.assertEqual(counts(chart, range(1, 7)), [5, 3, 0, 0, 1, 0])
            for unknown in (99, 50, 7, 77, 8, -1, True, "1", None):
                with self.assertRaises(ValueError):
                    chart.count_reports(unknown)

    def test_long_chain_and_many_reads(self):
        n = 20000
        for cls in self.each():
            chart = cls([(i, i + 1) for i in range(n)])
            for i in range(n + 1):
                self.assertEqual(chart.count_reports(i), n - i)
            chart.move(n // 2, 0)
            self.assertEqual(counts(chart, (0, 1, n // 2)), [n, n // 2 - 2, n // 2])

    def test_random_against_brute_force(self):
        rng = random.Random(2026)
        for _ in range(60):
            size = rng.randint(2, 14)
            brute = BruteChart()
            start = []
            for _ in range(rng.randint(0, size)):
                m, e = rng.randrange(size), rng.randrange(size)
                if brute.can_add(m, e):
                    brute.add(m, e)
                    start.append((m, e))
            rng.shuffle(start)
            charts = [cls(start) for cls in BOTH]
            for _ in range(60):
                a, b = rng.randrange(size), rng.randrange(size)
                if rng.random() < 0.3:
                    name, allowed = "add_edge", brute.can_add(a, b)
                    if allowed:
                        brute.add(a, b)
                else:
                    name, allowed = "move", brute.can_move(a, b)
                    if allowed:
                        brute.boss[a] = b
                for chart in charts:
                    if allowed:
                        getattr(chart, name)(a, b)
                    else:
                        with self.assertRaises(ValueError):
                            getattr(chart, name)(a, b)
                    for p in brute.boss:
                        self.assertEqual(chart.count_reports(p), brute.count(p))
                for p in brute.boss:
                    listed = charts[0].list_reports(p)
                    self.assertEqual(len(listed), len(set(listed)))
                    self.assertEqual(set(listed), {q for q in brute.boss if brute.is_under(q, p)})
                self.assertEqual(charts[0].top_people(),
                                 sorted(p for p, m in brute.boss.items() if m is None))


class TestLists(unittest.TestCase):
    def test_example_1_list(self):
        chart = OrgChart(EDGES)
        self.assertEqual(chart.list_reports(1), [2, 3, 4, 5, 6])
        self.assertEqual(chart.list_reports(2), [4, 5, 6])
        self.assertEqual(chart.list_reports(6), [])

    def test_order_is_joining_order_within_a_level(self):
        chart = OrgChart([(1, 9), (1, 3), (3, 2), (9, 7)])
        self.assertEqual(chart.list_reports(1), [9, 3, 7, 2])
        chart.move(9, 1)  # the same manager, so the order stays
        self.assertEqual(chart.list_reports(1), [9, 3, 7, 2])
        chart.move(7, 1)  # a real move joins at the end
        self.assertEqual(chart.list_reports(1), [9, 3, 7, 2])
        chart.move(9, 3)
        self.assertEqual(chart.list_reports(1), [3, 7, 2, 9])

    def test_result_is_a_copy(self):
        chart = OrgChart(EDGES)
        chart.list_reports(1).clear()
        self.assertEqual(chart.list_reports(1), [2, 3, 4, 5, 6])

    def test_unknown_person(self):
        for bad in (99, -1, True):
            with self.assertRaises(ValueError):
                OrgChart(EDGES).list_reports(bad)

    def test_top_people(self):
        self.assertEqual(OrgChart([]).top_people(), [])
        self.assertEqual(OrgChart([(8, 9), (1, 2)]).top_people(), [1, 8])


class TestUserClient(unittest.TestCase):
    def setUp(self):
        self.client = UserClient()
        for uid, name, boss in [(1, "Ana", None), (2, "Bo", 1), (3, "Cy", 1), (4, "Di", 2)]:
            r = self.client.post("/user/", json={"id": uid, "name": name, "manager_id": boss})
            self.assertEqual(r.status_code, 201)
            self.assertEqual(r.json(), {"id": uid, "name": name, "manager_id": boss})

    def ids(self, uid):
        r = self.client.get(f"/user/{uid}/reports")
        self.assertEqual(r.status_code, 200)
        return [user["id"] for user in r.json()]

    def test_example_6_reports(self):
        self.assertEqual(self.ids(1), [2, 3, 4])
        self.assertEqual(self.ids(4), [])
        self.assertEqual(self.client.get("/user/2/reports").json(),
                         [{"id": 4, "name": "Di", "manager_id": 2}])

    def test_get(self):
        self.assertEqual(self.client.get("/user/2").json(),
                         {"id": 2, "name": "Bo", "manager_id": 1})
        for path in ("/user/9", "/user/9/reports", "/user/", "/user/-1", "/user/x",
                     "/user/\u0662", "/user/1/other", "/team/1", "/user/1/reports/2"):
            self.assertEqual(self.client.get(path).status_code, 404, path)

    def test_very_long_id_in_a_path(self):
        path = "/user/" + "9" * 5000
        self.assertEqual(self.client.get(path).status_code, 404)
        self.assertEqual(self.client.get(path + "/reports").status_code, 404)
        self.assertEqual(self.client.put(path, json={"name": "N"}).status_code, 404)
        self.assertEqual(self.client.delete(path).status_code, 404)

    def test_missing_manager_key_means_no_manager(self):
        r = self.client.post("/user/", json={"id": 0, "name": "Zed"})
        self.assertEqual((r.status_code, r.json()["manager_id"]), (201, None))
        self.assertEqual(self.client.get("/user/0").status_code, 200)

    def test_post_errors(self):
        cases = [
            ({"id": 1, "name": "Again"}, 409),
            ({"id": 7, "name": "X", "manager_id": 99}, 409),
            ({"id": 7, "name": "X", "manager_id": 7}, 409),
            ({"name": "X"}, 422), ({"id": 7}, 422), ({"id": -7, "name": "X"}, 422),
            ({"id": True, "name": "X"}, 422), ({"id": 7, "name": ""}, 422),
            ({"id": 7, "name": "X", "manager_id": "1"}, 422), ([], 422),
        ]
        for body, status in cases:
            self.assertEqual(self.client.post("/user/", json=body).status_code, status, body)
        self.assertEqual(self.client.get("/user/7").status_code, 404)
        self.assertEqual(self.client.post("/users/", json={"id": 7, "name": "X"}).status_code, 404)

    def test_put_moves_and_renames(self):
        r = self.client.put("/user/2", json={"name": "Bob", "manager_id": 3})
        self.assertEqual((r.status_code, r.json()), (200, {"id": 2, "name": "Bob", "manager_id": 3}))
        self.assertEqual(self.ids(1), [3, 2, 4])
        self.client.put("/user/2", json={"name": "Bob", "manager_id": None})
        self.assertEqual((self.ids(1), self.ids(2)), ([3], [4]))

    def test_put_errors_change_nothing(self):
        for path, body, status in [
            ("/user/1", {"name": "A", "manager_id": 4}, 409),
            ("/user/2", {"name": "B", "manager_id": 2}, 409),
            ("/user/2", {"name": "B", "manager_id": 99}, 409),
            ("/user/2", {"manager_id": 3}, 422),
            ("/user/9", {"name": "N"}, 404),
            ("/user/2/reports", {"name": "N"}, 404),
        ]:
            self.assertEqual(self.client.put(path, json=body).status_code, status, (path, body))
        self.assertEqual(self.ids(1), [2, 3, 4])
        self.assertEqual(self.client.get("/user/2").json()["name"], "Bo")

    def test_delete(self):
        self.assertEqual(self.client.delete("/user/2").status_code, 409)
        r = self.client.delete("/user/4")
        self.assertEqual((r.status_code, r.json()["id"]), (200, 4))
        self.assertEqual(self.client.get("/user/4").status_code, 404)
        self.assertEqual(self.client.delete("/user/4").status_code, 404)
        self.assertEqual(self.client.delete("/user/2").status_code, 200)
        self.assertEqual(self.ids(1), [3])

    def test_responses_are_copies(self):
        self.client.get("/user/1").json()["name"] = "changed"
        self.client.get("/user/1/reports").json()[0]["name"] = "changed"
        self.assertEqual(self.client.get("/user/1").json()["name"], "Ana")
        self.assertEqual(self.client.get("/user/2").json()["name"], "Bo")


if __name__ == "__main__":
    unittest.main()
