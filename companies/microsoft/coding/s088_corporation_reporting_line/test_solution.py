import json
import random
import unittest

from solution import Corporation, TeamLedCorporation, run_json, run_operations


def closure(boss):
    """Return all (person, ancestor) pairs by joining pairs until nothing is new."""
    pairs = {(a, b) for a, b in boss.items() if b is not None}
    while True:
        extra = {(a, d) for a, b in pairs for c, d in pairs if b == c} - pairs
        if not extra:
            return pairs
        pairs |= extra


def has_cycle(boss):
    return any(a == b for a, b in closure(boss))


def make(people, links=()):
    corp = Corporation()
    for person in people:
        corp.setTeam(person, "T")
    for employee, manager in links:
        corp.setManager(employee, manager)
    return corp


class SourceExample(unittest.TestCase):
    TEXT = (
        '{"operations":[["setteam","Alice","Engineering"],["setteam","Bob","Sales"],'
        '["setmanager","Alice","Bob"],["checkreportingline","Alice","Bob"],'
        '["checkreportingline","Bob","Alice"]]}'
    )

    def test_json(self):
        self.assertEqual(run_json(self.TEXT), "[null,null,null,true,false]")

    def test_operations(self):
        self.assertEqual(
            run_operations(json.loads(self.TEXT)["operations"]),
            [None, None, None, True, False],
        )


class CorporationTests(unittest.TestCase):
    def test_indirect_manager_across_teams(self):
        corp = Corporation()
        for person, team in (("Ana", "Web"), ("Ben", "Web"), ("Cy", "Ops")):
            corp.setTeam(person, team)
        corp.setManager("Ana", "Ben")
        corp.setManager("Ben", "Cy")
        self.assertIs(corp.checkReportingLine("Ana", "Cy"), True)
        self.assertIs(corp.checkReportingLine("Cy", "Ana"), False)

    def test_peers_do_not_report_to_each_other(self):
        corp = make("ABC", [("A", "C"), ("B", "C")])
        self.assertFalse(corp.checkReportingLine("A", "B"))

    def test_self_query_is_false(self):
        corp = make("AB", [("A", "B")])
        self.assertIs(corp.checkReportingLine("A", "A"), False)
        self.assertIs(corp.checkReportingLine("B", "B"), False)

    def test_team_change_keeps_manager_and_reports(self):
        corp = make("ABC", [("A", "B"), ("B", "C")])
        corp.setTeam("B", "New")
        self.assertEqual(corp.getTeam("B"), "New")
        self.assertEqual(corp.getManager("B"), "C")
        self.assertTrue(corp.checkReportingLine("A", "C"))

    def test_new_person_has_no_manager(self):
        self.assertIsNone(make("A").getManager("A"))

    def test_replacing_a_manager_moves_the_whole_branch(self):
        corp = make("ABCD", [("A", "B"), ("B", "C")])
        corp.setManager("B", "D")
        self.assertTrue(corp.checkReportingLine("A", "D"))
        self.assertFalse(corp.checkReportingLine("A", "C"))

    def test_same_manager_twice_is_fine(self):
        corp = make("AB", [("A", "B"), ("A", "B")])
        self.assertEqual(corp.getManager("A"), "B")

    def test_remove_manager(self):
        corp = make("ABC", [("A", "B"), ("B", "C")])
        corp.setManager("B", None)
        corp.setManager("B", None)  # Removing nothing is still a success.
        self.assertFalse(corp.checkReportingLine("A", "C"))
        self.assertTrue(corp.checkReportingLine("A", "B"))

    def test_cycles_are_rejected_without_a_change(self):
        corp = make("ABCD", [("A", "B"), ("B", "C"), ("C", "D")])
        for employee, manager in (("A", "A"), ("D", "D"), ("D", "C"), ("D", "A"), ("C", "A")):
            before = corp.getManager(employee)
            with self.assertRaises(ValueError):
                corp.setManager(employee, manager)
            self.assertEqual(corp.getManager(employee), before)

    def test_reversal_works_after_the_link_is_removed(self):
        corp = make("AB", [("A", "B")])
        corp.setManager("A", None)
        corp.setManager("B", "A")
        self.assertTrue(corp.checkReportingLine("B", "A"))

    def test_moving_to_a_higher_manager_is_not_a_cycle(self):
        corp = make("ABC", [("A", "B"), ("B", "C")])
        corp.setManager("A", "C")
        self.assertFalse(corp.checkReportingLine("A", "B"))

    def test_unknown_people(self):
        corp = make("AB", [("A", "B")])
        for call in (
            lambda: corp.setManager("X", "A"),
            lambda: corp.setManager("A", "X"),
            lambda: corp.setManager("X", None),
            lambda: corp.checkReportingLine("X", "A"),
            lambda: corp.checkReportingLine("A", "X"),
            lambda: corp.checkReportingLine("X", "X"),
            lambda: corp.getTeam("X"),
            lambda: corp.getManager("X"),
        ):
            with self.assertRaises(ValueError):
                call()
        self.assertEqual(corp.getManager("A"), "B")
        with self.assertRaises(ValueError):
            corp.setTeam("Y", "")  # A rejected call must not create the person.
        with self.assertRaises(ValueError):
            corp.getTeam("Y")

    def test_bad_names(self):
        corp = make("A")
        for bad in ("", None, 0, ["A"]):
            with self.assertRaises(ValueError):
                corp.setTeam(bad, "T")
            with self.assertRaises(ValueError):
                corp.setTeam("A", bad)
            with self.assertRaises(ValueError):
                corp.checkReportingLine("A", bad)
        with self.assertRaises(ValueError):
            corp.setManager("A", "")
        self.assertEqual(corp.getTeam("A"), "T")

    def test_names_are_case_sensitive_and_separate_from_teams(self):
        corp = Corporation()
        corp.setTeam("ann", "Ann")
        with self.assertRaises(ValueError):
            corp.setManager("ann", "Ann")

    def test_deep_chain(self):
        size = 10_000
        corp = make([str(i) for i in range(size)])
        for i in range(size - 1):
            corp.setManager(str(i), str(i + 1))
        self.assertTrue(corp.checkReportingLine("0", str(size - 1)))
        with self.assertRaises(ValueError):
            corp.setManager(str(size - 1), "0")

    def test_random_against_closure(self):
        rng = random.Random(88)
        for _ in range(150):
            people = "ABCDEF"[: rng.randint(1, 6)]
            boss, team, script, expected = {}, {}, [], []
            for _ in range(40):
                first = rng.choice(people)
                kind = rng.choice(["setteam", "setmanager", "setmanager", "checkreportingline"])
                if kind == "setteam":
                    second = rng.choice(["red", "blue"])
                    team[first] = second
                    boss.setdefault(first, None)
                    answer = None
                elif kind == "setmanager":
                    second = rng.choice(list(people) + [None])
                    trial = {**boss, first: second}
                    bad = first not in team or (second is not None and second not in team)
                    if bad or has_cycle(trial):
                        answer = "error"
                    else:
                        boss, answer = trial, None
                else:
                    second = rng.choice(people)
                    if first not in team or second not in team:
                        answer = "error"
                    else:
                        answer = (first, second) in closure(boss)
                script.append([kind, first, second])
                expected.append(answer)
            self.assertEqual(run_operations(script), expected, script)


class RunnerTests(unittest.TestCase):
    def test_continues_after_errors(self):
        script = [
            ["setmanager", "A", "B"],
            ["setteam", "A", "T"],
            ["setteam", "B", "T"],
            ["setmanager", "A", "B"],
            ["setmanager", "B", "A"],
            ["checkreportingline", "A", "B"],
            ["checkreportingline", "A", "C"],
            ["setmanager", "A", None],
            ["checkreportingline", "A", "B"],
        ]
        self.assertEqual(
            run_operations(script),
            ["error", None, None, None, "error", True, "error", None, False],
        )

    def test_empty(self):
        self.assertEqual(run_operations([]), [])
        self.assertEqual(run_json('{"operations":[]}'), "[]")

    def test_malformed_script(self):
        for bad in (["fire", "A", "B"], ["setteam", "A"], ["setteam", "A", "B", "C"], []):
            with self.assertRaises(ValueError):
                run_operations([bad])


class TeamLedTests(unittest.TestCase):
    def build(self):
        corp = TeamLedCorporation()
        for person, team in (("Ana", "Web"), ("Ben", "Web"), ("Cy", "Exec")):
            corp.setTeam(person, team)
        corp.setManager("Web", "Ben")
        return corp

    def test_member_reports_to_team_manager(self):
        corp = self.build()
        self.assertTrue(corp.checkReportingLine("Ana", "Ben"))
        self.assertFalse(corp.checkReportingLine("Ben", "Ana"))
        self.assertFalse(corp.checkReportingLine("Ben", "Ben"))

    def test_chain_through_the_managers_own_team(self):
        corp = self.build()
        corp.setTeam("Ben", "Leads")
        corp.setManager("Leads", "Cy")
        self.assertTrue(corp.checkReportingLine("Ana", "Cy"))
        corp.setManager("Leads", None)
        self.assertFalse(corp.checkReportingLine("Ana", "Cy"))
        self.assertTrue(corp.checkReportingLine("Ana", "Ben"))

    def test_cycles_from_both_updates(self):
        corp = self.build()
        corp.setTeam("Ben", "Exec")  # Ana -> Ben, and Exec has no manager yet.
        with self.assertRaises(ValueError):
            corp.setManager("Exec", "Ana")
        self.assertFalse(corp.checkReportingLine("Ben", "Ana"))
        corp.setManager("Ops", "Ana")
        with self.assertRaises(ValueError):
            corp.setTeam("Ben", "Ops")
        corp.setManager("Exec", "Cy")
        self.assertTrue(corp.checkReportingLine("Ana", "Cy"))  # Ben never moved.

    def test_bad_input(self):
        corp = self.build()
        for call in (
            lambda: corp.setManager("Web", "Nobody"),
            lambda: corp.setManager("", "Ana"),
            lambda: corp.setTeam("", "Web"),
            lambda: corp.setTeam("Ana", ""),
            lambda: corp.checkReportingLine("Nobody", "Ana"),
            lambda: corp.checkReportingLine("Ana", "Nobody"),
        ):
            with self.assertRaises(ValueError):
                call()
        self.assertTrue(corp.checkReportingLine("Ana", "Ben"))

    def test_random_against_closure(self):
        rng = random.Random(880)

        def derive(team, lead):
            return {p: (None if lead.get(t) == p else lead.get(t)) for p, t in team.items()}

        for _ in range(150):
            corp, team, lead = TeamLedCorporation(), {}, {}
            for _ in range(40):
                person, group = rng.choice("ABCDE"), rng.choice("xyz")
                new_team, new_lead = dict(team), dict(lead)
                if rng.random() < 0.5:
                    new_team[person] = group
                    ok = True
                    call = lambda: corp.setTeam(person, group)
                elif rng.random() < 0.2:
                    new_lead.pop(group, None)
                    ok = True
                    call = lambda: corp.setManager(group, None)
                else:
                    new_lead[group] = person
                    ok = person in team
                    call = lambda: corp.setManager(group, person)
                if ok and not has_cycle(derive(new_team, new_lead)):
                    call()
                    team, lead = new_team, new_lead
                else:
                    with self.assertRaises(ValueError):
                        call()
                pairs = closure(derive(team, lead))
                for a in team:
                    for b in team:
                        self.assertEqual(corp.checkReportingLine(a, b), (a, b) in pairs)



class AdversarialTests(unittest.TestCase):
    def test_script_items_of_the_wrong_type(self):
        for bad in ([["setteam"], "A", "B"], [None, "A", "B"], 5, None, "abc"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                run_operations([bad])

    def test_rejected_middle_link_keeps_the_old_line(self):
        corp = make("ABCDE", [("A", "B"), ("B", "C"), ("D", "A"), ("C", "E")])
        with self.assertRaises(ValueError):
            corp.setManager("B", "D")  # D -> A -> B, so this closes a loop.
        self.assertEqual(corp.getManager("B"), "C")
        self.assertTrue(corp.checkReportingLine("D", "E"))

    def test_names_that_look_alike_are_different_people(self):
        corp = make(["1", "\u0661", "e\u0301", "\u00e9"], [("1", "\u0661")])
        self.assertTrue(corp.checkReportingLine("1", "\u0661"))
        self.assertFalse(corp.checkReportingLine("e\u0301", "\u00e9"))
        with self.assertRaises(ValueError):
            corp.setManager("\u0661", "1")

    def test_team_variant_deep_chain(self):
        corp, size = TeamLedCorporation(), 3000
        for i in range(size):
            corp.setTeam(str(i), f"t{i}")
        for i in range(size - 1):
            corp.setManager(f"t{i}", str(i + 1))
        self.assertTrue(corp.checkReportingLine("0", str(size - 1)))
        with self.assertRaises(ValueError):
            corp.setManager(f"t{size - 1}", "0")


if __name__ == "__main__":
    unittest.main()
